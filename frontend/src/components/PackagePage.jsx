import { useEffect, useState } from "react";
import { api } from "../api";
import { Loading, Empty } from "./States";
import DependencyGraph from "./DependencyGraph";
import VulnerabilityPanel from "./VulnerabilityPanel";
import DependencyLists from "./DependencyLists";
import BlastRadiusPanel from "./BlastRadiusPanel";
import BusFactorPanel from "./BusFactorPanel";
import PathFinder from "./PathFinder";

export default function PackagePage({ name, onSelect, onBack }) {
  const [pkg, setPkg] = useState(null);
  const [error, setError] = useState(null);
  const [deps, setDeps] = useState(null);
  const [dependents, setDependents] = useState(null);
  const [vulns, setVulns] = useState(null);
  const [tree, setTree] = useState(null);
  const [busFactor, setBusFactor] = useState(null);
  const [selectedVuln, setSelectedVuln] = useState(null);
  const [blastRadius, setBlastRadius] = useState(null);
  const [blastLoading, setBlastLoading] = useState(false);

  useEffect(() => {
    setPkg(null);
    setError(null);
    setDeps(null);
    setDependents(null);
    setVulns(null);
    setTree(null);
    setBusFactor(null);
    setSelectedVuln(null);
    setBlastRadius(null);

    api.getPackage(name).then(setPkg).catch((e) => setError(e.message));
    api.dependencies(name).then(setDeps).catch(() => setDeps([]));
    api.dependents(name).then(setDependents).catch(() => setDependents([]));
    api.vulnerabilities(name).then(setVulns).catch(() => setVulns([]));
    api.tree(name, 3).then(setTree).catch(() => setTree(null));
    api.busFactor(name).then(setBusFactor).catch(() => setBusFactor(null));
  }, [name]);

  async function handleSelectVuln(v) {
    if (selectedVuln && selectedVuln.id === v.id) {
      setSelectedVuln(null);
      setBlastRadius(null);
      return;
    }
    setSelectedVuln(v);
    setBlastLoading(true);
    try {
      const r = await api.blastRadius(name, 5);
      setBlastRadius(r);
    } finally {
      setBlastLoading(false);
    }
  }

  const highlighted = blastRadius ? new Set(blastRadius.exposed.map((e) => e.name)) : null;

  if (error) {
    return (
      <div className="main">
        <button className="nav-back" onClick={onBack}>
          ← back
        </button>
        <div className="status-banner" style={{ marginTop: 16 }}>
          <span>⚠</span>
          <span>{error}</span>
        </div>
      </div>
    );
  }

  return (
    <div className="main">
      <div className="nav-row">
        <button className="nav-back" onClick={onBack}>
          ← back to overview
        </button>
      </div>

      {!pkg && <Loading label="Loading package…" />}

      {pkg && (
        <>
          <div className="package-header">
            <h1>{pkg.name}</h1>
            {pkg.latest_version && <span className="badge">v{pkg.latest_version}</span>}
            {pkg.license && <span className="badge">{pkg.license}</span>}
            {!pkg.crawled && <span className="badge">referenced only, not crawled</span>}
          </div>
          {pkg.description && <p className="package-desc">{pkg.description}</p>}
          <div className="meta-row">
            {pkg.maintainers && pkg.maintainers.length > 0 && (
              <span>
                <b>Maintainers:</b> {pkg.maintainers.join(", ")}
              </span>
            )}
            {pkg.homepage && (
              <span>
                <a href={pkg.homepage} target="_blank" rel="noreferrer">
                  homepage ↗
                </a>
              </span>
            )}
          </div>

          <div className="panel">
            <div className="panel-title">Dependency graph (3 hops)</div>
            {tree ? (
              <DependencyGraph data={tree} onNodeClick={onSelect} highlighted={highlighted} />
            ) : (
              <Loading label="Laying out the graph…" />
            )}
            <div className="graph-legend">
              <span>
                <span className="legend-dot" style={{ background: "var(--signal-cyan)" }} />
                this package
              </span>
              <span>
                <span className="legend-dot" style={{ background: "#3a4552" }} />
                dependency
              </span>
              <span>
                <span className="legend-dot" style={{ background: "var(--signal-red)" }} />
                exposed if selected vulnerability hits
              </span>
              <span className="landing-hint">drag nodes · scroll to zoom · click a node to open it</span>
            </div>
          </div>

          <div className="panel">
            <div className="panel-title">Known vulnerabilities</div>
            <VulnerabilityPanel vulns={vulns} onSelect={handleSelectVuln} selectedId={selectedVuln?.id} />
            {selectedVuln && (
              <div style={{ marginTop: 16, borderTop: "1px solid var(--hairline)", paddingTop: 16 }}>
                <div className="panel-title" style={{ marginBottom: 8 }}>
                  Blast radius of {selectedVuln.id}
                </div>
                <BlastRadiusPanel result={blastRadius} loading={blastLoading} onSelect={onSelect} />
              </div>
            )}
          </div>

          <div className="panel">
            <div className="panel-title">Dependencies</div>
            <DependencyLists dependencies={deps} dependents={dependents} onSelect={onSelect} />
          </div>

          <div className="panel">
            <div className="panel-title">Maintainer bus factor</div>
            <BusFactorPanel data={busFactor} onSelect={onSelect} />
          </div>

          <div className="panel">
            <div className="panel-title">Find a connection to another package</div>
            <PathFinder defaultFrom={pkg.name} onSelect={onSelect} />
          </div>
        </>
      )}
    </div>
  );
}
