import { Bell, FlaskConical, Info, LayoutDashboard, Menu, UploadCloud } from "lucide-react";
import { useState } from "react";
import { NavLink, Route, Routes, useLocation } from "react-router-dom";
import { api } from "./api";
import { useAsync } from "./hooks";
import About from "./pages/About";
import AlertDetail from "./pages/AlertDetail";
import Alerts from "./pages/Alerts";
import Analyze from "./pages/Analyze";
import Dashboard from "./pages/Dashboard";
import Experiments from "./pages/Experiments";

const links = [["/", "Dashboard", LayoutDashboard], ["/analyze", "Analyze Data", UploadCloud], ["/alerts", "Alerts", Bell],
  ["/experiments", "Experiments", FlaskConical], ["/about", "About / Model", Info]] as const;

export default function App() {
  const health = useAsync(api.health, []);
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const ready = health.data?.model_loaded;
  const title = location.pathname.startsWith("/alerts/") ? "Alert Details" : (links.find(([to]) => to === location.pathname)?.[1] ?? "NIDS Console");
  const state = health.error ? "Backend unreachable" : !health.data ? "Connecting…" : ready ? "Model ready" : "Model not loaded";
  const burger = () => (window.matchMedia("(max-width: 800px)").matches ? setMobileOpen((o) => !o) : setCollapsed((c) => !c));
  return (
    <div className="shell">
      <header className="topbar">
        <button className="hamb" onClick={burger} aria-label="Toggle menu"><Menu size={22} /></button>
        <div className="word">NIDS <b>Console</b></div>
        <h1>{title}</h1><div className="sp" />
        <div className="st"><i className={`dot${health.data ? "" : " pulse"}`} style={{ color: ready ? "var(--ok)" : "var(--warn)" }} />{state}</div>
      </header>
      <div className={`body${collapsed ? " collapsed" : ""}${mobileOpen ? " mobile-open" : ""}`}>
        <aside className="side">
          <nav className="nav" aria-label="Main" onClick={() => setMobileOpen(false)}>
            {links.map(([to, label, Icon]) => <NavLink key={to} to={to} end={to === "/"} title={label}><Icon size={22} />{label}</NavLink>)}
          </nav>
        </aside>
        <div className="scrim" onClick={() => setMobileOpen(false)} />
        <main className="main">
          {health.data && !ready && <div className="banner err"><div>The saved model could not be loaded: {health.data.model_error}</div></div>}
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
      <footer className="footbar"><span>Version {health.data?.version ?? "–"}</span><span>Offline CSV analysis and dataset replay · no live capture, no SIEM</span></footer>
    </div>
  );
}
