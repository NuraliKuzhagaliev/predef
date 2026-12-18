import { AlertTriangle, CheckCircle2, Info, ShieldAlert, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { ApiError } from "../api";
import { useCountUp } from "../hooks";
import type { Run } from "../types";

interface KpiProps { label: string; value: number; format?: (n: number) => string; hint?: ReactNode; icon: LucideIcon; tone?: string }
export function Kpi({ label, value, format = (n) => Math.round(n).toLocaleString("en-US"), hint, icon: Icon, tone = "" }: KpiProps) {
  const shown = useCountUp(value);
  return (
    <div className={`card kpi lift t-${tone}`}>
      <span className="ico"><Icon size={18} /></span>
      <div className="label">{label}</div><div className="value">{format(shown)}</div>
      {hint && <div className="hint">{hint}</div>}
    </div>
  );
}

export function TextKpi({ label, value, hint, icon: Icon, tone = "" }: { label: string; value: string; hint?: ReactNode; icon: LucideIcon; tone?: string }) {
  return (
    <div className={`card kpi lift t-${tone}`}>
      <span className="ico"><Icon size={18} /></span>
      <div className="label">{label}</div><div className="value" style={{ fontSize: 26 }}>{value}</div>
      {hint && <div className="hint">{hint}</div>}
    </div>
  );
}

export function Ring({ value, label, color, format }: { value: number; label: string; color?: string; format?: (n: number) => string }) {
  const shown = useCountUp(value, 1000);
  return (
    <div className={`ring${color ? " bad" : ""}`} role="img" aria-label={`${label}: ${(value * 100).toFixed(1)}%`}>
      <div className="in"><b>{format ? format(shown) : `${(shown * 100).toFixed(1)}%`}</b><span>{label}</span></div>
      <div className="meter"><i style={{ width: `${Math.max(0, Math.min(1, shown)) * 100}%` }} /></div>
    </div>
  );
}

export const Loading = () => <div className="grid g3"><div className="skeleton" /><div className="skeleton" /><div className="skeleton" /></div>;

export const ErrorBox = ({ error, retry }: { error: ApiError; retry?: () => void }) => (
  <div className="banner err" role="alert"><ShieldAlert size={18} /><div>{error.body.message}
    {retry && <button className="sm" onClick={retry} style={{ marginLeft: 10 }}>Retry</button>}</div></div>
);

type Tone = "warn" | "err" | "ok" | "info";
const toneIcon = { warn: AlertTriangle, err: ShieldAlert, ok: CheckCircle2, info: Info };
export function Banner({ tone = "warn", children }: { tone?: Tone; children: ReactNode }) {
  const Icon = toneIcon[tone];
  return <div className={`banner ${tone === "warn" ? "" : tone}`}><Icon size={18} /><div>{children}</div></div>;
}

export const Severity = ({ level }: { level: string }) => <span className={`badge b-${level}`}><i className="dot" />{level}</span>;

export const StatusBadge = ({ status }: { status: Run["status"] }) => {
  const cls = status === "completed" ? "b-ok" : status === "running" ? "b-info" : status === "failed" ? "b-high" : "b-mute";
  return <span className={`badge ${cls}`}><i className={`dot${status === "running" ? " pulse" : ""}`} />{status}</span>;
};

export const ReplayNotice = () => (
  <Banner>Dataset replay: rows from a CSV file are fed to the model gradually to demonstrate alerts appearing over time.
    This is <b>not</b> live network monitoring.</Banner>
);

export const Empty = ({ icon: Icon, children }: { icon: LucideIcon; children: ReactNode }) => (
  <div className="card empty"><Icon size={34} /><div>{children}</div></div>
);
