import { Empty } from "./States";

export default function BusFactorPanel({ data, onSelect }) {
  if (!data || !data.maintainers || data.maintainers.length === 0) {
    return <Empty label="No maintainer data recorded for this package." />;
  }
  return (
    <div>
      {data.maintainers.map((m) => (
        <div key={m.maintainer} className="bus-row">
          <div className="bus-maintainer">{m.maintainer}</div>
          {m.other_packages.length > 0 ? (
            <div className="bus-also-maintains">
              {m.other_packages.map((p) => (
                <span key={p} className="tag" onClick={() => onSelect(p)}>
                  {p}
                </span>
              ))}
            </div>
          ) : (
            <div className="landing-hint" style={{ marginTop: 4 }}>
              Doesn't maintain any other package in this dataset.
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
