import { NavLink, Route, Routes, useLocation } from "react-router-dom";
import { api } from "./api";
import { useAsync, useTheme } from "./hooks";
import About from "./pages/About";
import AlertDetail from "./pages/AlertDetail";
import Alerts from "./pages/Alerts";
import Analyze from "./pages/Analyze";
import Dashboard from "./pages/Dashboard";
import Experiments from "./pages/Experiments";

const links = [["/", "Dashboard"], ["/analyze", "Analyze data"], ["/alerts", "Alerts"], ["/experiments", "Experiments"], ["/about", "About / model"]] as const;

export default function App() {
  const health = useAsync(api.health, []);
  const [theme, toggle] = useTheme();
  const location = useLocation();
  const ready = health.data?.model_loaded;
  const state = health.error ? "Backend unreachable" : !health.data ? "Connecting" : ready ? "Model ready" : "Model not loaded";
  return (
    <div className="shell">
      <header className="mast">
        <div className="mast-top">
          <div className="word"><b>NIDS</b><span>Flow audit console</span></div>
          <div className="mast-right">
            <span className="st"><i className={`dot${health.data ? "" : " pulse"}`} style={{ display: "inline-block", marginRight: 8, color: ready ? "var(--ok)" : "var(--signal)" }} />{state} · offline analysis, no live capture</span>
            <button className="sm ghost" onClick={toggle} aria-label="Toggle colour theme">{theme === "dark" ? "Paper" : "Ink"}</button>
          </div>
        </div>
        <nav className="nav" aria-label="Main">
          {links.map(([to, label], i) => <NavLink key={to} to={to} end={to === "/"}><i>{String(i + 1).padStart(2, "0")}</i>{label}</NavLink>)}
        </nav>
      </header>
      <main className="main">
        {health.data && !ready && <div className="banner err">The saved model could not be loaded: {health.data.model_error}</div>}
        <div className="page" key={location.pathname}>
          <Routes location={location}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/analyze" element={<Analyze />} />
            <Route path="/alerts" element={<Alerts />} />
            <Route path="/alerts/:runId/:alertId" element={<AlertDetail />} />
            <Route path="/experiments" element={<Experiments />} />
            <Route path="/about" element={<About />} />
            <Route path="*" element={<div className="empty">Page not found.</div>} />
          </Routes>
        </div>
      </main>
    </div>
  );
}
