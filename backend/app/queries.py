"""
Every Cypher statement the application runs, in one place, each wrapped in
a small function so routers never see raw Cypher.

A note on the two variable-length traversals (dependency_tree and
blast_radius): Cypher does not allow a variable-length relationship range
(the `*1..N` part) to be a bound parameter -- it must be a literal at parse
time. That's a documented limitation of the language itself, not something
we're working around. Every *value* that actually varies with user input
(the package name, the search term) is still passed as a real parameter;
only the depth bound -- an integer we clamp server-side to 1..5 before it
ever touches the query string -- is interpolated. It can never contain
anything other than a small int, so there's no injection surface.
"""

from .db import run_query

MAX_DEPTH = 5


def _clamp_depth(depth: int) -> int:
    return max(1, min(int(depth), MAX_DEPTH))


def search_packages(q: str, limit: int = 20):
    """Simple substring search over crawled packages, for the search box."""
    return run_query(
        """
        MATCH (p:Package)
        WHERE p.crawled = true AND toLower(p.name) CONTAINS toLower($q)
        RETURN p.name AS name, p.description AS description,
               p.latest_version AS latest_version
        ORDER BY size(p.name) ASC, p.name ASC
        LIMIT $limit
        """,
        {"q": q, "limit": limit},
    )


def get_package(name: str):
    rows = run_query(
        """
        MATCH (p:Package {name: $name})
        OPTIONAL MATCH (p)-[:LICENSED_UNDER]->(l:License)
        RETURN p.name AS name, p.description AS description,
               p.latest_version AS latest_version, p.homepage AS homepage,
               p.crawled AS crawled, l.id AS license
        """,
        {"name": name},
    )
    return rows[0] if rows else None


def get_maintainers(name: str):
    return run_query(
        """
        MATCH (m:Maintainer)-[:MAINTAINS]->(p:Package {name: $name})
        RETURN m.username AS username
        ORDER BY m.username
        """,
        {"name": name},
    )


def get_direct_dependencies(name: str):
    """What this package's latest version depends on -- a single hop."""
    return run_query(
        """
        MATCH (p:Package {name: $name})-[:HAS_VERSION]->
              (v:Version {number: p.latest_version})-[r:DEPENDS_ON]->(dep:Package)
        RETURN dep.name AS name, dep.description AS description,
               dep.crawled AS crawled, r.range AS range
        ORDER BY dep.name
        """,
        {"name": name},
    )


def get_direct_dependents(name: str):
    """Who directly depends on this package -- the reverse of above."""
    return run_query(
        """
        MATCH (p:Package {name: $name})<-[r:DEPENDS_ON]-
              (:Version)<-[:HAS_VERSION]-(dependent:Package)
        RETURN DISTINCT dependent.name AS name,
               dependent.description AS description, r.range AS range
        ORDER BY dependent.name
        """,
        {"name": name},
    )


def get_vulnerabilities(name: str):
    return run_query(
        """
        MATCH (p:Package {name: $name})-[:HAS_VERSION]->(v:Version)
              -[:AFFECTED_BY]->(vuln:Vulnerability)
        RETURN v.number AS version, vuln.id AS id, vuln.severity AS severity,
               vuln.summary AS summary, vuln.published_at AS published_at
        ORDER BY
          CASE vuln.severity WHEN 'CRITICAL' THEN 0 WHEN 'HIGH' THEN 1
               WHEN 'MEDIUM' THEN 2 ELSE 3 END
        """,
        {"name": name},
    )


def dependency_tree(name: str, depth: int = 3):
    """
    Multi-hop traversal #1: walk the *forward* dependency graph outward
    from `name` up to `depth` logical package-to-package hops.

    Each logical hop is really two graph hops (Package -HAS_VERSION-> Version
    -DEPENDS_ON-> Package), so we ask Cypher for `depth * 2` relationship
    hops of either type and let the real topology of the graph -- which only
    ever alternates those two relationship types -- keep the results correct.
    """
    depth = _clamp_depth(depth)
    rel_hops = depth * 2
    cypher = f"""
        MATCH path = (root:Package {{name: $name}})
              -[:HAS_VERSION|DEPENDS_ON*1..{rel_hops}]->(descendant:Package)
        WHERE descendant <> root
        WITH DISTINCT root, descendant, min(length(path)) AS hops
        RETURN descendant.name AS name, descendant.description AS description,
               descendant.crawled AS crawled, hops / 2 AS depth
        ORDER BY depth, name
    """
    return run_query(cypher, {"name": name})


def dependency_edges(name: str, depth: int = 3):
    """
    The same traversal as dependency_tree, but returning edges (source,
    target, version range) instead of just the reached nodes -- this is
    what the frontend uses to actually draw the force-directed graph.
    """
    depth = _clamp_depth(depth)
    rel_hops = depth * 2
    cypher = f"""
        MATCH path = (root:Package {{name: $name}})
              -[:HAS_VERSION|DEPENDS_ON*1..{rel_hops}]->(descendant:Package)
        WHERE descendant <> root
        WITH nodes(path) AS path_nodes, relationships(path) AS path_rels
        UNWIND range(0, size(path_rels) - 2) AS i
        WITH path_nodes, path_rels, i
        WHERE type(path_rels[i]) = 'HAS_VERSION'
          AND type(path_rels[i + 1]) = 'DEPENDS_ON'
        RETURN DISTINCT path_nodes[i].name AS source,
                        path_nodes[i + 2].name AS target,
                        path_rels[i + 1].range AS range
    """
    return run_query(cypher, {"name": name})


def blast_radius(name: str, depth: int = 5):
    """
    Multi-hop traversal #2, and the query a relational schema handles badly:
    "if `name` turns out to have a vulnerability, which packages are
    transitively exposed because they depend on it, directly or through a
    chain of other dependencies?"

    In SQL this needs a recursive CTE over a self-referential join table,
    re-run per package, with manual cycle guards -- and it gets slower and
    more awkward the deeper the chain goes. Here it's a bounded variable-
    length reverse traversal.
    """
    depth = _clamp_depth(depth)
    rel_hops = depth * 2
    cypher = f"""
        MATCH (vulnerable:Package {{name: $name}})
        MATCH path = (exposed:Package)
              -[:HAS_VERSION|DEPENDS_ON*1..{rel_hops}]->(vulnerable)
        WHERE exposed <> vulnerable
        WITH DISTINCT exposed, min(length(path)) AS hops
        RETURN exposed.name AS name, exposed.description AS description,
               hops / 2 AS hops
        ORDER BY hops, name
    """
    return run_query(cypher, {"name": name})


def bus_factor(name: str):
    """
    Single-hop but high-signal: which maintainers of `name` also maintain
    other packages, i.e. what else is exposed if this one maintainer's
    account is compromised (the ua-parser-js / event-stream pattern).
    """
    return run_query(
        """
        MATCH (m:Maintainer)-[:MAINTAINS]->(:Package {name: $name})
        OPTIONAL MATCH (m)-[:MAINTAINS]->(other:Package)
        WHERE other.name <> $name
        RETURN m.username AS maintainer,
               collect(DISTINCT other.name) AS other_packages
        ORDER BY size(other_packages) DESC
        """,
        {"name": name},
    )


def shortest_path(from_name: str, to_name: str):
    """
    Cypher's built-in shortestPath() between two arbitrary packages via the
    undirected dependency graph -- finds how two unrelated-looking packages
    are actually connected through shared dependencies. Undirected because
    the connection can run "downstream" from one and "upstream" from the
    other, meeting at a shared dependency in the middle.
    """
    rows = run_query(
        """
        MATCH (a:Package {name: $from_name}), (b:Package {name: $to_name})
        MATCH path = shortestPath(
            (a)-[:HAS_VERSION|DEPENDS_ON*..14]-(b)
        )
        RETURN [n IN nodes(path) WHERE n:Package | n.name] AS packages_in_path,
               length(path) AS hops
        """,
        {"from_name": from_name, "to_name": to_name},
    )
    return rows[0] if rows else None


def top_depended_on(limit: int = 10):
    """Dashboard leaderboard: packages with the most direct dependents."""
    return run_query(
        """
        MATCH (dep:Package)<-[:DEPENDS_ON]-(:Version)<-[:HAS_VERSION]-(dependent:Package)
        WHERE dep.crawled = true
        WITH dep, count(DISTINCT dependent) AS dependent_count
        WHERE dependent_count > 0
        RETURN dep.name AS name, dep.description AS description, dependent_count
        ORDER BY dependent_count DESC
        LIMIT $limit
        """,
        {"limit": limit},
    )


def stats_overview():
    row = run_query(
        """
        MATCH (p:Package) WITH count(p) AS packages
        MATCH (v:Vulnerability) WITH packages, count(v) AS vulnerabilities
        MATCH (m:Maintainer) WITH packages, vulnerabilities, count(m) AS maintainers
        MATCH ()-[d:DEPENDS_ON]->() WITH packages, vulnerabilities, maintainers, count(d) AS edges
        RETURN packages, vulnerabilities, maintainers, edges
        """
    )
    return row[0] if row else {"packages": 0, "vulnerabilities": 0, "maintainers": 0, "edges": 0}
