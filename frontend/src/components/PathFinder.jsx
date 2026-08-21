import { useState } from "react";
import { api } from "../api";
import { Loading } from "./States";

export default function PathFinder({ defaultFrom, onSelect }) {
  const [from, setFrom] = useState(defaultFrom || "");
  const [to, setTo] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function run(e) {
    e.preventDefault();
    if (!from.trim() || !to.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const r = await api.path(from.trim(), to.trim());
      setResult(r);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <form className="path-finder-form" onSubmit={run}>
        <input placeholder="from package" value={from} onChange={(e) => setFrom(e.target.value)} />
        <span className="landing-hint">to</span>
        <input placeholder="to package" value={to} onChange={(e) => setTo(e.target.value)} />
        <button type="submit">Find connection</button>
      </form>

      {loading && <Loading label="Searching the dependency graph…" />}
      {error && <div className="empty-state">{error}</div>}
      {result && result.found && (
        <div className="path-result">
          {result.path.map((name, i) => (
            <span key={name + i} style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span className="path-node" onClick={() => onSelect(name)} style={{ cursor: "pointer" }}>
                {name}
              </span>
              {i < result.path.length - 1 && <span className="path-arrow">→</span>}
            </span>
          ))}
        </div>
      )}
      {result && !result.found && (
        <div className="empty-state" style={{ marginTop: 12 }}>
          No connection found within 7 dependency hops in either direction.
        </div>
      )}
    </div>
  );
}
