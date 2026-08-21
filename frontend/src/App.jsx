import { useEffect, useState } from "react";
import { api } from "./api";
import Sidebar from "./components/Sidebar";
import Dashboard from "./components/Dashboard";
import PackagePage from "./components/PackagePage";
import { StatusBanner } from "./components/States";

export default function App() {
  const [selected, setSelected] = useState(null);
  const [dbUnavailable, setDbUnavailable] = useState(false);

  useEffect(() => {
    let cancelled = false;
    api
      .health()
      .then((r) => !cancelled && setDbUnavailable(r.status !== "ok"))
      .catch(() => !cancelled && setDbUnavailable(true));
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="app-shell">
      <Sidebar onSelect={setSelected} dbUnavailable={dbUnavailable} />
      <div>
        {dbUnavailable && (
          <div style={{ padding: "20px 40px 0" }}>
            <StatusBanner message="Can't reach CognoDB right now. Check that your instance is running and COGNODB_URI / COGNODB_PASSWORD are set correctly on the backend." />
          </div>
        )}
        {selected ? (
          <PackagePage name={selected} onSelect={setSelected} onBack={() => setSelected(null)} />
        ) : (
          <Dashboard onSelect={setSelected} />
        )}
      </div>
    </div>
  );
}
