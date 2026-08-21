from fastapi import APIRouter, HTTPException, Query

from .. import queries
from ..db import DatabaseUnavailableError
from ..schemas import BlastRadiusOut, BusFactorOut, LeaderboardEntry, ShortestPathOut, StatsOut

router = APIRouter(prefix="/api", tags=["risk"])


def _guard(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except DatabaseUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/packages/{name:path}/blast-radius", response_model=BlastRadiusOut)
def blast_radius(name: str, depth: int = 5):
    pkg = _guard(queries.get_package, name)
    if pkg is None:
        raise HTTPException(status_code=404, detail=f"Package '{name}' not found.")
    exposed = _guard(queries.blast_radius, name, depth)
    return BlastRadiusOut(package=name, exposed_count=len(exposed), exposed=exposed)


@router.get("/packages/{name:path}/bus-factor", response_model=BusFactorOut)
def bus_factor(name: str):
    pkg = _guard(queries.get_package, name)
    if pkg is None:
        raise HTTPException(status_code=404, detail=f"Package '{name}' not found.")
    rows = _guard(queries.bus_factor, name)
    return BusFactorOut(package=name, maintainers=rows)


@router.get("/path", response_model=ShortestPathOut)
def shortest_path(
    from_name: str = Query(alias="from"), to_name: str = Query(alias="to")
):
    for n in (from_name, to_name):
        if _guard(queries.get_package, n) is None:
            raise HTTPException(status_code=404, detail=f"Package '{n}' not found.")

    result = _guard(queries.shortest_path, from_name, to_name)
    if result is None:
        return ShortestPathOut(from_package=from_name, to_package=to_name, found=False)
    return ShortestPathOut(
        from_package=from_name,
        to_package=to_name,
        found=True,
        hops=result["hops"],
        path=result["packages_in_path"],
    )


@router.get("/leaderboard", response_model=list[LeaderboardEntry])
def leaderboard(limit: int = 10):
    limit = max(1, min(limit, 30))
    return _guard(queries.top_depended_on, limit)


@router.get("/stats", response_model=StatsOut)
def stats():
    return _guard(queries.stats_overview)
