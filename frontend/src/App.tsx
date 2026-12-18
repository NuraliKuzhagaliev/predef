import { NavLink, Route, Routes } from "react-router-dom";
import { api } from "./api";
import { useAsync } from "./hooks";
import About from "./pages/About";
import Alerts from "./pages/Alerts";
import AlertDetail from "./pages/AlertDetail";
import Analyze from "./pages/Analyze";
import Dashboard from "./pages/Dashboard";
import Experiments from "./pages/Experiments";

const links = [["/", "Dashboard"], ["/analyze", "Analyze Data"], ["/alerts", "Alerts"],
  ["/experiments", "Experiments"], ["/about", "About / Model"]] as const;

export default function App() {
  const health = useAsync(api.health, []);
  return (
    <div className="shell">
      <aside className="side">
        <div className="brand">NIDS Console<small>Flow-based intrusion detection</small></div>
        <nav className="nav" aria-label="Main">
          {links.map(([to, label]) => <NavLink key={to} to={to} end={to === "/"}>{label}</NavLink>)}
        </nav>
        <div className="foot">
          {health.error ? <span style={{ color: "var(--bad)" }}>Backend unreachable</span>
            : health.data ? (health.data.model_loaded ? "Backend and model ready" :
              <span style={{ color: "var(--bad)" }}>Model not loaded</span>) : "Connecting…"}
          <br />Offline analysis · no live capture
        </div>
      </aside>
      <main className="main">
        {health.data && !health.data.model_loaded && (
          <div className="banner err">The saved model could not be loaded: {health.data.model_error}</div>)}
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/analyze" element={<Analyze />} />
          <Route path="/alerts" element={<Alerts />} />
          <Route path="/alerts/:runId/:alertId" element={<AlertDetail />} />
          <Route path="/experiments" element={<Experiments />} />
          <Route path="/about" element={<About />} />
          <Route path="*" element={<div className="empty">Page not found.</div>} />
        </Routes>
      </main>
    </div>
  );
}
