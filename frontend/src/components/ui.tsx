import type { ReactNode } from "react";
import { ApiError } from "../api";
import type { Run } from "../types";

export const Kpi = ({ label, value, hint }: { label: string; value: ReactNode; hint?: ReactNode }) => (
  <div className="card kpi"><div className="label">{label}</div><div className="value">{value}</div>
    {hint && <div className="hint">{hint}</div>}</div>
);

export const Loading = () => <div className="grid g3"><div className="skeleton" /><div className="skeleton" /><div className="skeleton" /></div>;

export const ErrorBox = ({ error, retry }: { error: ApiError; retry?: () => void }) => (
  <div className="banner err" role="alert">{error.body.message}{" "}
    {retry && <button onClick={retry} style={{ marginLeft: 8 }}>Retry</button>}</div>
);

export const Severity = ({ level }: { level: string }) => <span className={`badge b-${level}`}>{level}</span>;

export const StatusBadge = ({ status }: { status: Run["status"] }) => {
  const cls = status === "completed" ? "b-ok" : status === "running" ? "b-info" : status === "failed" ? "b-high" : "b-mute";
  return <span className={`badge ${cls}`}>{status}</span>;
};

export const ReplayNotice = () => (
  <div className="banner">Dataset replay: rows from a CSV file are fed to the model gradually to demonstrate
    alerts appearing over time. This is <b>not</b> live network monitoring.</div>
);

export const Empty = ({ children }: { children: ReactNode }) => <div className="card empty">{children}</div>;
