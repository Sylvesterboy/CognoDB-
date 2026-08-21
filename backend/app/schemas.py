from typing import Optional

from pydantic import BaseModel


class PackageSummary(BaseModel):
    name: str
    description: Optional[str] = ""
    latest_version: Optional[str] = None
    crawled: Optional[bool] = True


class PackageDetail(BaseModel):
    name: str
    description: Optional[str] = ""
    latest_version: Optional[str] = None
    homepage: Optional[str] = ""
    crawled: bool = True
    license: Optional[str] = None
    maintainers: list[str] = []


class DependencyEdgeOut(BaseModel):
    name: str
    description: Optional[str] = ""
    crawled: bool = True
    range: Optional[str] = None


class VulnerabilityOut(BaseModel):
    version: str
    id: str
    severity: str
    summary: str
    published_at: Optional[str] = None


class TreeNode(BaseModel):
    name: str
    description: Optional[str] = ""
    crawled: bool = True
    depth: int


class TreeEdge(BaseModel):
    source: str
    target: str
    range: Optional[str] = None


class DependencyTreeOut(BaseModel):
    root: str
    nodes: list[TreeNode]
    edges: list[TreeEdge]


class ExposedPackage(BaseModel):
    name: str
    description: Optional[str] = ""
    hops: int


class BlastRadiusOut(BaseModel):
    package: str
    exposed_count: int
    exposed: list[ExposedPackage]


class MaintainerRisk(BaseModel):
    maintainer: str
    other_packages: list[str]


class BusFactorOut(BaseModel):
    package: str
    maintainers: list[MaintainerRisk]


class ShortestPathOut(BaseModel):
    from_package: str
    to_package: str
    found: bool
    hops: Optional[int] = None
    path: list[str] = []


class LeaderboardEntry(BaseModel):
    name: str
    description: Optional[str] = ""
    dependent_count: int


class StatsOut(BaseModel):
    packages: int
    vulnerabilities: int
    maintainers: int
    edges: int
