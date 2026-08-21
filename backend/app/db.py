"""
Driver lifecycle + a small helper for running parameterized Cypher.

Every query in queries.py goes through run_query() below, so there is
exactly one place that talks to the socket, and exactly one place that
turns a database outage into a clean, catchable error instead of a raw
stack trace leaking out of the API.
"""

import logging

from neo4j import GraphDatabase
from neo4j.exceptions import AuthError, ServiceUnavailable

from . import config

logger = logging.getLogger("cognodb_app")

_driver = None


class DatabaseUnavailableError(Exception):
    """Raised whenever CognoDB can't be reached or rejects our credentials.

    Routers catch this and turn it into a 503 with a friendly message,
    rather than letting a raw driver exception become a 500.
    """


def get_driver():
    global _driver
    if _driver is None:
        if not config.COGNODB_URI or not config.COGNODB_PASSWORD:
            raise DatabaseUnavailableError(
                "COGNODB_URI / COGNODB_PASSWORD are not configured."
            )
        _driver = GraphDatabase.driver(
            config.COGNODB_URI,
            auth=(config.COGNODB_USER, config.COGNODB_PASSWORD),
        )
    return _driver


def close_driver():
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None


def run_query(cypher: str, parameters: dict | None = None) -> list[dict]:
    """Run one parameterized Cypher statement and return a list of dict rows.

    `parameters` is always a dict handed straight to the driver -- values
    from the outside world (search terms, package names, depths) are never
    spliced into the `cypher` string itself.
    """
    try:
        driver = get_driver()
        with driver.session() as session:
            result = session.run(cypher, parameters or {})
            return [record.data() for record in result]
    except (ServiceUnavailable, AuthError) as exc:
        logger.error("CognoDB unreachable: %s", exc)
        raise DatabaseUnavailableError(
            "Could not reach CognoDB. Check that your instance is running "
            "and COGNODB_URI / COGNODB_PASSWORD are correct."
        ) from exc


def health_check() -> bool:
    try:
        run_query("RETURN 1 AS ok")
        return True
    except DatabaseUnavailableError:
        return False
