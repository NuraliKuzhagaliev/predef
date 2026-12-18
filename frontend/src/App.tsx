import { FlaskConical, Info, LayoutDashboard, Moon, ShieldAlert, Sun, UploadCloud } from "lucide-react";
import { NavLink, Route, Routes, useLocation } from "react-router-dom";
import { api } from "./api";
import { Logo } from "./components/ui";
import { useAsync, useTheme } from "./hooks";
import About from "./pages/About";
import AlertDetail from "./pages/AlertDetail";
import Alerts from "./pages/Alerts";
import Analyze from "./pages/Analyze";
import Dashboard from "./pages/Dashboard";
import Experiments from "./pages/Experiments";

const links = [
  ["/", "Dashboard", LayoutDashboard], ["/analyze", "Analyze Data", UploadCloud], ["/alerts", "Alerts", ShieldAlert],
  ["/experiments", "Experiments", FlaskConical], ["/about", "About / Model", Info],
] as const;

export default function App() {
  const health = useAsync(api.health, []);
  const [theme, toggle] = useTheme();
  const location = useLocation();
  const ready = health.data?.model_loaded;
  const state = health.error ? ["var(--bad)", "Backend unreachable"] : !health.data ? ["var(--warn)", "Connecting…"]
    : ready ? ["var(--ok)", "Backend and model ready"] : ["var(--bad)", "Model not loaded"];
  const ThemeIcon = theme === "dark" ? Sun : Moon;
  return (
    <div className="shell">
      <aside className="side">
        <div className="brand"><Logo /><div><b>NIDS Console</b><small>Flow-based intrusion detection</small></div></div>
        <nav className="nav" aria-label="Main">
          {links.map(([to, label, Icon]) => <NavLink key={to} to={to} end={to === "/"}><Icon size={19} />{label}</NavLink>)}
        </nav>
        <div className="side-foot">
          <div className="status-chip"><i className="dot pulse" style={{ color: state[0] }} /><span>{state[1]}<br /><small className="faint">Offline analysis · no live capture</small></span></div>
          <button className="theme-btn ghost" onClick={toggle} aria-label="Toggle colour theme"><ThemeIcon size={16} />{theme === "dark" ? "Light theme" : "Dark theme"}</button>
        </div>
      </aside>
      <main className="main">
        <div className="topbar-m"><div className="row"><Logo /><b>NIDS Console</b></div>
          <button className="sm ghost" onClick={toggle} aria-label="Toggle colour theme"><ThemeIcon size={16} /></button></div>
        {health.data && !ready && <div className="banner err"><ShieldAlert size={18} /><div>The saved model could not be loaded: {health.data.model_error}</div></div>}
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
