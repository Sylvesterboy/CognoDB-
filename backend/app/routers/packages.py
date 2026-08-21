from fastapi import APIRouter, HTTPException, Query

from .. import queries
from ..db import DatabaseUnavailableError
from ..schemas import (
    DependencyEdgeOut,
    DependencyTreeOut,
    PackageDetail,
    PackageSummary,
    TreeEdge,
    TreeNode,
    VulnerabilityOut,
)

router = APIRouter(prefix="/api/packages", tags=["packages"])


def _guard(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/search", response_model=list[PackageSummary])
def search(q: str = Query(min_length=1, max_length=100), limit: int = 20):
    limit = max(1, min(limit, 50))
    return _guard(queries.search_packages, q, limit)


@router.get("/{name:path}/dependencies", response_model=list[DependencyEdgeOut])
def direct_dependencies(name: str):
    return _guard(queries.get_direct_dependencies, name)


@router.get("/{name:path}/dependents", response_model=list[DependencyEdgeOut])
def direct_dependents(name: str):
    rows = _guard(queries.get_direct_dependents, name)
    return [{"name": r["name"], "description": r["description"], "crawled": True, "range": r["range"]} for r in rows]


@router.get("/{name:path}/vulnerabilities", response_model=list[VulnerabilityOut])
def vulnerabilities(name: str):
    return _guard(queries.get_vulnerabilities, name)


@router.get("/{name:path}/tree", response_model=DependencyTreeOut)
def dependency_tree(name: str, depth: int = 3):
    # verify the root exists so a typo gives a 404, not an empty tree
    pkg = _guard(queries.get_package, name)
    if pkg is None:
        raise HTTPException(status_code=404, detail=f"Package '{name}' not found.")

    node_rows = _guard(queries.dependency_tree, name, depth)
    edge_rows = _guard(queries.dependency_edges, name, depth)

    nodes = [TreeNode(depth=0, name=name, description=pkg.get("description", ""), crawled=pkg.get("crawled", True))]
    nodes += [TreeNode(**row) for row in node_rows]
    edges = [TreeEdge(**row) for row in edge_rows]

    return DependencyTreeOut(root=name, nodes=nodes, edges=edges)


@router.get("/{name:path}", response_model=PackageDetail)
def get_package(name: str):
    pkg = _guard(queries.get_package, name)
    if pkg is None:
        raise HTTPException(status_code=404, detail=f"Package '{name}' not found.")
    maintainers = _guard(queries.get_maintainers, name)
    pkg["maintainers"] = [m["username"] for m in maintainers]
    return pkg
