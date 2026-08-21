import { useEffect, useRef, useState } from "react";
import { api } from "../api";

export default function SearchBox({ onSelect }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const debounceRef = useRef(null);

  useEffect(() => {
    if (!q.trim()) {
      setResults([]);
      return;
    }
    setLoading(true);
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(async () => {
      try {
        const rows = await api.search(q.trim());
        setResults(rows);
      } catch (_) {
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 250);
    return () => clearTimeout(debounceRef.current);
  }, [q]);

  return (
    <div className="search-box">
      <input
        placeholder="Search packages (e.g. lodash, axios)…"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        aria-label="Search packages"
      />
      {q.trim() && (
        <div className="search-results">
          {loading && <div className="empty-state">Searching…</div>}
          {!loading && results.length === 0 && (
            <div className="empty-state">No packages match "{q}".</div>
          )}
          {!loading &&
            results.map((r) => (
              <div
                key={r.name}
                className="search-result-row"
                onClick={() => {
                  onSelect(r.name);
                  setQ("");
                  setResults([]);
                }}
              >
                <span className="search-result-name">{r.name}</span>
                <span className="search-result-desc">{r.description}</span>
              </div>
            ))}
        </div>
      )}
    </div>
  );
}
