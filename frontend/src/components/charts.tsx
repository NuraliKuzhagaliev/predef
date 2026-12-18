import { int } from "../format";

export function Histogram({ edges, all, alerts }: { edges: number[]; all: number[]; alerts: number[] }) {
  const w = 640, h = 220, pad = { l: 46, r: 8, t: 10, b: 28 };
  const max = Math.max(1, ...all);
  const bw = (w - pad.l - pad.r) / all.length;
  const y = (v: number) => pad.t + (h - pad.t - pad.b) * (1 - v / max);
  return (
    <svg className="hist" viewBox={`0 0 ${w} ${h}`} width="100%" role="img" aria-label="Distribution of attack scores">
      {[0, 0.5, 1].map((f) => (
        <g key={f}><line x1={pad.l} x2={w - pad.r} y1={y(max * f)} y2={y(max * f)} stroke="var(--line)" strokeDasharray={f ? "3 4" : ""} />
          <text x={pad.l - 8} y={y(max * f) + 4} fill="var(--faint)" fontSize="10.5" textAnchor="end">{int(Math.round(max * f))}</text></g>
      ))}
      {all.map((v, i) => (
        <g key={i}>
          <rect className="b" style={{ animationDelay: `${i * 25}ms` }} x={pad.l + i * bw + 2} y={y(v)} width={bw - 4} height={Math.max(0, h - pad.b - y(v))} rx="3" fill="var(--surface-3)" stroke="var(--line-2)" strokeWidth=".5">
            <title>{`score ${edges[i].toFixed(2)}–${edges[i + 1].toFixed(2)}: ${int(v)} flows`}</title></rect>
          <rect className="b" style={{ animationDelay: `${i * 25 + 120}ms` }} x={pad.l + i * bw + 2} y={y(alerts[i])} width={bw - 4} height={Math.max(0, h - pad.b - y(alerts[i]))} rx="3" fill="var(--accent)">
            <title>{`${int(alerts[i])} alerts`}</title></rect>
        </g>
      ))}
      {[0, 0.25, 0.5, 0.75, 1].map((f) => (
        <text key={f} x={pad.l + f * (w - pad.l - pad.r)} y={h - 8} fill="var(--faint)" fontSize="10.5" textAnchor="middle">{f.toFixed(2)}</text>
      ))}
      <text x={(w + pad.l) / 2} y={h - 0} fill="var(--faint)" fontSize="9.5" textAnchor="middle" />
    </svg>
  );
}

export function Bars({ items, color = "var(--accent)" }: { items: { label: string; value: number }[]; color?: string }) {
  const max = Math.max(1, ...items.map((i) => i.value));
  if (!items.length) return <div className="muted">No data</div>;
  return (
    <div>{items.map((i, k) => (
      <div key={i.label} className="hbar">
        <span>{i.label}</span>
        <div className="bar"><i style={{ width: `${(i.value / max) * 100}%`, background: color, animationDelay: `${k * 60}ms` }} /></div>
        <span className="num mono" style={{ textAlign: "right" }}>{int(i.value)}</span>
      </div>))}
    </div>
  );
}

export function ConfusionMatrix({ tn, fp, fn, tp }: { tn: number; fp: number; fn: number; tp: number }) {
  const total = Math.max(1, tn + fp + fn + tp);
  const tile = (n: number, good: boolean, label: string, delay: number) => {
    const share = n / total, color = good ? "var(--ok)" : "var(--bad)";
    return (
      <div className="cell" style={{ animationDelay: `${delay}ms`, background: `color-mix(in oklab, ${color} ${Math.round(8 + share * 60)}%, var(--surface-2))` }}>
        <b>{int(n)}</b><span>{label}</span></div>
    );
  };
  return (
    <div className="cm" role="group" aria-label="Confusion matrix">
      <span /><span className="hd">Predicted normal</span><span className="hd">Predicted attack</span>
      <span className="hd vt">True normal</span>{tile(tn, true, "true negative", 0)}{tile(fp, false, "false alarm", 80)}
      <span className="hd vt">True attack</span>{tile(fn, false, "missed attack", 160)}{tile(tp, true, "true positive", 240)}
    </div>
  );
}
