import { useEffect, useState } from "react";
import { api } from "../api";
import PathFinder from "./PathFinder";
import { Loading } from "./States";

export default function Dashboard({ onSelect }) {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    api.stats().then(setStats).catch(() => setStats(null));
  }, []);

  return (
    <div className="main">
      <div className="dashboard-hero">
        <h1>Trace exposure through your dependency graph.</h1>
        <p>
          DepGraph maps real npm package metadata as a graph in CognoDB: packages,
          versions, maintainers, licenses, and known vulnerabilities, connected by
          the dependency edges npm itself resolves at install time. Search a
          package on the left, or start from what everything else depends on.
        </p>
        {stats ? (
          <div className="stat-row">
            <div className="stat-chip">
              <span className="value">{stats.packages}</span>
              <span className="label">packages</span>
            </div>
            <div className="stat-chip">
              <span className="value">{stats.edges}</span>
              <span className="label">dependency edges</span>
            </div>
            <div className="stat-chip">
              <span className="value">{stats.maintainers}</span>
              <span className="label">maintainers</span>
            </div>
            <div className="stat-chip">
              <span className="value">{stats.vulnerabilities}</span>
              <span className="label">tracked advisories</span>
            </div>
          </div>
        ) : (
          <Loading label="Reading graph stats…" />
        )}
      </div>

      <div className="panel">
        <div className="panel-title">Find a connection between two packages</div>
        <PathFinder onSelect={onSelect} />
      </div>

      <div className="panel">
        <div className="panel-title">Try one of these</div>
        <div className="tag-list">
          {["lodash", "express", "axios", "moment", "ua-parser-js", "event-stream", "node-ipc", "minimist"].map(
            (n) => (
              <span key={n} className="tag" onClick={() => onSelect(n)}>
                {n}
              </span>
            )
          )}
        </div>
      </div>
    </div>
  );
}
