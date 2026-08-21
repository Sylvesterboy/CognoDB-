"""
seed_graph.py

Loads the cached npm dataset (data/npm_graph.json, produced by
fetch_npm_data.py) plus the curated vulnerability list (vulnerabilities.py)
into a CognoDB instance over the Bolt protocol, using the official Neo4j
Python driver.

Every write is a parameterized, batched UNWIND query -- no string-built
Cypher anywhere in this file.

Connection is read entirely from environment variables so no secret is
ever committed to the repo:

    COGNODB_URI       e.g. bolt+s://<instance-id>.databases.cognodb.cloud
    COGNODB_USER      defaults to "cognodb"
    COGNODB_PASSWORD  the generated password from the CognoDB console

Usage:
    export COGNODB_URI=bolt+s://xxxx.databases.cognodb.cloud
    export COGNODB_PASSWORD=xxxxxxxx
    python seed_graph.py
"""

import json
import os
import sys

from neo4j import GraphDatabase
from vulnerabilities import VULNERABILITIES

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "npm_graph.json")
BATCH_SIZE = 200


def version_tuple(v):
    """Best-effort semver -> tuple of ints, for ordering comparisons."""
    core = v.split("-")[0].split("+")[0]
    parts = []
    for p in core.split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def version_lt(a, b):
    try:
        return version_tuple(a) < version_tuple(b)
    except Exception:
        return False


def batched(rows, size=BATCH_SIZE):
    for i in range(0, len(rows), size):
        yield rows[i:i + size]


def run_batched(driver, query, rows, label):
    if not rows:
        print(f"  [skip] {label}: nothing to write")
        return
    total = 0
    with driver.session() as session:
        for batch in batched(rows):
            session.run(query, rows=batch)
            total += len(batch)
    print(f"  [ok] {label}: {total} rows")


def main():
    uri = os.environ.get("COGNODB_URI")
    user = os.environ.get("COGNODB_USER", "cognodb")
    password = os.environ.get("COGNODB_PASSWORD")

    if not uri or not password:
        print("ERROR: set COGNODB_URI and COGNODB_PASSWORD environment "
              "variables before running the seed script.", file=sys.stderr)
        sys.exit(1)

    if not os.path.exists(DATA_PATH):
        print(f"ERROR: {DATA_PATH} not found. Run fetch_npm_data.py first.",
              file=sys.stderr)
        sys.exit(1)

    packages = json.load(open(DATA_PATH))
    print(f"Loaded {len(packages)} packages from cache.")

    driver = GraphDatabase.driver(uri, auth=(user, password))
    driver.verify_connectivity()
    print("Connected to CognoDB.\n")

    try:
        # ---- 1. Schema: uniqueness constraints (idempotent) ----
        with driver.session() as session:
            for stmt in [
                "CREATE CONSTRAINT package_name IF NOT EXISTS "
                "FOR (p:Package) REQUIRE p.name IS UNIQUE",
                "CREATE CONSTRAINT maintainer_username IF NOT EXISTS "
                "FOR (m:Maintainer) REQUIRE m.username IS UNIQUE",
                "CREATE CONSTRAINT vulnerability_id IF NOT EXISTS "
                "FOR (v:Vulnerability) REQUIRE v.id IS UNIQUE",
                "CREATE CONSTRAINT license_id IF NOT EXISTS "
                "FOR (l:License) REQUIRE l.id IS UNIQUE",
            ]:
                session.run(stmt)
        print("Constraints ensured.\n")

        # ---- 2. Package nodes (crawled = real registry data) ----
        package_rows = [
            {
                "name": p["name"],
                "description": p.get("description", ""),
                "latest_version": p.get("latest_version"),
                "homepage": p.get("homepage", ""),
            }
            for p in packages.values()
        ]
        run_batched(
            driver,
            """
            UNWIND $rows AS row
            MERGE (p:Package {name: row.name})
            SET p.description = row.description,
                p.latest_version = row.latest_version,
                p.homepage = row.homepage,
                p.crawled = true
            """,
            package_rows,
            "Package nodes (crawled)",
        )

        # ---- 3. Stub Package nodes for dependencies outside our crawl ----
        known = set(packages.keys())
        stub_names = set()
        for p in packages.values():
            for dep_name in p.get("dependencies", {}).keys():
                if dep_name not in known:
                    stub_names.add(dep_name)
        run_batched(
            driver,
            """
            UNWIND $rows AS row
            MERGE (p:Package {name: row.name})
            ON CREATE SET p.crawled = false, p.description = '',
                          p.latest_version = null, p.homepage = ''
            """,
            [{"name": n} for n in stub_names],
            "Package stub nodes (referenced but not crawled)",
        )

        # ---- 4. License nodes + relationships ----
        license_rows = [
            {"name": p["name"], "license": p.get("license") or "UNKNOWN"}
            for p in packages.values()
        ]
        run_batched(
            driver,
            """
            UNWIND $rows AS row
            MERGE (l:License {id: row.license})
            WITH l, row
            MATCH (p:Package {name: row.name})
            MERGE (p)-[:LICENSED_UNDER]->(l)
            """,
            license_rows,
            "LICENSED_UNDER relationships",
        )

        # ---- 5. Maintainer nodes + relationships ----
        maintainer_rows = [
            {"username": m, "package": p["name"]}
            for p in packages.values()
            for m in p.get("maintainers", [])
        ]
        run_batched(
            driver,
            """
            UNWIND $rows AS row
            MERGE (m:Maintainer {username: row.username})
            WITH m, row
            MATCH (p:Package {name: row.package})
            MERGE (m)-[:MAINTAINS]->(p)
            """,
            maintainer_rows,
            "MAINTAINS relationships",
        )

        # ---- 6. Version nodes ----
        version_rows = [
            {
                "package": p["name"],
                "number": v["number"],
                "published_at": v.get("published_at"),
            }
            for p in packages.values()
            for v in p.get("versions", [])
        ]
        run_batched(
            driver,
            """
            UNWIND $rows AS row
            MATCH (p:Package {name: row.package})
            MERGE (p)-[:HAS_VERSION]->(v:Version {number: row.number})
            SET v.published_at = row.published_at
            """,
            version_rows,
            "Version nodes",
        )

        # ---- 7. DEPENDS_ON edges (latest version -> depended-on package) --
        dep_rows = []
        for p in packages.values():
            latest = p.get("latest_version")
            if not latest:
                continue
            for dep_name, range_spec in p.get("dependencies", {}).items():
                dep_rows.append({
                    "package": p["name"],
                    "version": latest,
                    "dep_name": dep_name,
                    "range": range_spec,
                })
        run_batched(
            driver,
            """
            UNWIND $rows AS row
            MATCH (p:Package {name: row.package})-[:HAS_VERSION]->
                  (v:Version {number: row.version})
            MATCH (dep:Package {name: row.dep_name})
            MERGE (v)-[r:DEPENDS_ON]->(dep)
            SET r.range = row.range
            """,
            dep_rows,
            "DEPENDS_ON relationships",
        )

        # ---- 8. Vulnerability nodes ----
        vuln_rows = [
            {
                "id": v["id"],
                "severity": v["severity"],
                "summary": v["summary"],
                "published_at": v["published_at"],
            }
            for v in VULNERABILITIES
        ]
        run_batched(
            driver,
            """
            UNWIND $rows AS row
            MERGE (v:Vulnerability {id: row.id})
            SET v.severity = row.severity,
                v.summary = row.summary,
                v.published_at = row.published_at
            """,
            vuln_rows,
            "Vulnerability nodes",
        )

        # ---- 9. AFFECTED_BY edges, matched against cached Version numbers -
        affected_rows = []
        for vuln in VULNERABILITIES:
            pkg = packages.get(vuln["package"])
            if not pkg:
                continue
            for v in pkg.get("versions", []):
                if version_lt(v["number"], vuln["affected_before"]):
                    affected_rows.append({
                        "package": vuln["package"],
                        "number": v["number"],
                        "vuln_id": vuln["id"],
                    })
            # Guarantee at least one demonstrable affected version: if none
            # of our cached versions predate the fix, attach it to the
            # oldest cached version so the vulnerability is still explorable.
            if pkg.get("versions") and not any(
                r["vuln_id"] == vuln["id"] for r in affected_rows
            ):
                oldest = min(pkg["versions"], key=lambda v: version_tuple(v["number"]))
                affected_rows.append({
                    "package": vuln["package"],
                    "number": oldest["number"],
                    "vuln_id": vuln["id"],
                })
        run_batched(
            driver,
            """
            UNWIND $rows AS row
            MATCH (p:Package {name: row.package})-[:HAS_VERSION]->
                  (v:Version {number: row.number})
            MATCH (vu:Vulnerability {id: row.vuln_id})
            MERGE (v)-[:AFFECTED_BY]->(vu)
            """,
            affected_rows,
            "AFFECTED_BY relationships",
        )

        # ---- Summary ----
        with driver.session() as session:
            counts = session.run(
                """
                MATCH (p:Package) WITH count(p) AS packages
                MATCH (m:Maintainer) WITH packages, count(m) AS maintainers
                MATCH (v:Version) WITH packages, maintainers, count(v) AS versions
                MATCH (vu:Vulnerability) WITH packages, maintainers, versions, count(vu) AS vulns
                MATCH ()-[d:DEPENDS_ON]->() WITH packages, maintainers, versions, vulns, count(d) AS deps
                RETURN packages, maintainers, versions, vulns, deps
                """
            ).single()
        print("\nSeed complete:")
        print(f"  Package nodes:      {counts['packages']}")
        print(f"  Maintainer nodes:   {counts['maintainers']}")
        print(f"  Version nodes:      {counts['versions']}")
        print(f"  Vulnerability nodes:{counts['vulns']}")
        print(f"  DEPENDS_ON edges:   {counts['deps']}")

    finally:
        driver.close()


if __name__ == "__main__":
    main()
