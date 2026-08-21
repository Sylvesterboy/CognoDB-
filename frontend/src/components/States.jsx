export function Loading({ label = "Loading…" }) {
  return <div className="loading-state">{label}</div>;
}

export function Empty({ label }) {
  return <div className="empty-state">{label}</div>;
}

export function StatusBanner({ message }) {
  if (!message) return null;
  return (
    <div className="status-banner">
      <span>⚠</span>
      <span>{message}</span>
    </div>
  );
}
