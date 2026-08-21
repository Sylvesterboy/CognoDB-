import { useEffect, useState } from "react";
import { api } from "../api";
import SearchBox from "./SearchBox";
import { Loading, Empty } from "./States";

export default function Sidebar({ onSelect, dbUnavailable }) {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    api
      .leaderboard(12)
      .then((r) => !cancelled && setRows(r))
      .catch((e) => !cancelled && setError(e.message));
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark">
          DepGraph<span className="dot">.</span>
        </div>
        <div className="brand-tagline">
          Supply-chain risk explorer, built on CognoDB.
        </div>
      </div>

      <div>
        <div className="section-label">Find a package</div>
        <SearchBox onSelect={onSelect} />
      </div>

      <div style={{ flex: 1, minHeight: 0, display: "flex", flexDirection: "column" }}>
        <div className="section-label">Most depended on</div>
        {dbUnavailable && <Empty label="Database unreachable." />}
        {!dbUnavailable && rows === null && !error && <Loading label="Ranking packages…" />}
        {!dbUnavailable && error && <Empty label="Couldn't load rankings." />}
        {!dbUnavailable && rows && rows.length === 0 && <Empty label="No data yet — run the seed script." />}
        {!dbUnavailable && rows && rows.length > 0 && (
          <div className="leaderboard">
            {rows.map((r, i) => (
              <div key={r.name} className="leaderboard-row" onClick={() => onSelect(r.name)}>
                <span className="leaderboard-rank">{String(i + 1).padStart(2, "0")}</span>
                <span className="leaderboard-name" title={r.name}>
                  {r.name}
                </span>
                <span className="leaderboard-count">{r.dependent_count}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="sidebar-footer">
        Data: real npm registry metadata, crawled 3 hops from ~30 popular
        packages. Vulnerabilities: curated, real, publicly documented
        advisories.
      </div>
    </aside>
  );
}
