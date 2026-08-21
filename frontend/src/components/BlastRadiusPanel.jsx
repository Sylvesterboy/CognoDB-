import { Empty, Loading } from "./States";

export default function BlastRadiusPanel({ result, loading, onSelect }) {
  if (loading) return <Loading label="Tracing transitive dependents…" />;
  if (!result) return null;
  if (result.exposed_count === 0) {
    return <Empty label="Nothing in this dataset transitively depends on it — low blast radius." />;
  }
  return (
    <div>
      <p className="landing-hint" style={{ marginBottom: 12 }}>
        {result.exposed_count} package{result.exposed_count === 1 ? "" : "s"} would be transitively
        exposed if <span className="mono">{result.package}</span> shipped a vulnerability today.
      </p>
      <div className="dep-list">
        {result.exposed.map((r) => (
          <div key={r.name} className="dep-row" onClick={() => onSelect(r.name)}>
            <span className="dep-name">{r.name}</span>
            <span className="dep-range">{r.hops} hop{r.hops === 1 ? "" : "s"} away</span>
          </div>
        ))}
      </div>
    </div>
  );
}
