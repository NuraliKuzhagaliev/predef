import { AlertTriangle, CheckCircle2, Info, ShieldAlert, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { ApiError } from "../api";
import { useCountUp } from "../hooks";
import type { Run } from "../types";

export const Logo = () => (
  <svg className="logo" viewBox="0 0 40 40" aria-hidden="true">
    <defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#2dd4bf" /><stop offset="1" stopColor="#0d9488" /></linearGradient></defs>
    <path d="M20 3 34 8v11c0 9-6 15.5-14 18C12 34.500 6 28 6 19V8z" fill="url(#lg)" opacity=".16" stroke="url(#lg)" strokeWidth="1.6" />
    <path d="M10 21h5l2.500-6 4 11 2.500-5H30" fill="none" stroke="#2dd4bf" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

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

export function Ring({ value, label, color = "var(--accent)", format }: { value: number; label: string; color?: string; format?: (n: number) => string }) {
  const r = 54, c = 2 * Math.PI * r;
  const shown = useCountUp(value, 1000);
  return (
    <div className="ring" role="img" aria-label={`${label}: ${(value * 100).toFixed(1)}%`}>
      <svg viewBox="0 0 132 132" width="100%" height="100%">
        <circle className="trk" cx="66" cy="66" r={r} fill="none" strokeWidth="10" />
        <circle className="val" cx="66" cy="66" r={r} fill="none" strokeWidth="10" strokeLinecap="round" stroke={color} style={{ color }}
          strokeDasharray={c} strokeDashoffset={c * (1 - Math.max(0, Math.min(1, shown)))} />
      </svg>
      <div className="in"><b>{format ? format(shown) : `${(shown * 100).toFixed(1)}%`}</b><span>{label}</span></div>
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
