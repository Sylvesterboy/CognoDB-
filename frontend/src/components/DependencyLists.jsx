import { Empty } from "./States";

function List({ rows, onSelect, emptyLabel }) {
  if (!rows || rows.length === 0) return <Empty label={emptyLabel} />;
  return (
    <div className="dep-list">
      {rows.map((r) => (
        <div key={r.name} className="dep-row" onClick={() => onSelect(r.name)}>
          <span className="dep-name">{r.name}</span>
          <span className="dep-range">{r.range || ""}</span>
        </div>
      ))}
    </div>
  );
}

export default function DependencyLists({ dependencies, dependents, onSelect }) {
  return (
    <div className="dep-columns">
      <div>
        <div className="panel-title">Depends on ({dependencies ? dependencies.length : 0})</div>
        <List rows={dependencies} onSelect={onSelect} emptyLabel="No direct dependencies." />
      </div>
      <div>
        <div className="panel-title">Depended on by ({dependents ? dependents.length : 0})</div>
        <List rows={dependents} onSelect={onSelect} emptyLabel="Nothing in this dataset depends on it directly." />
      </div>
    </div>
  );
}
