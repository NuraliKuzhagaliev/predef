import { int } from "../format";

export function Histogram({ edges, all, alerts }: { edges: number[]; all: number[]; alerts: number[] }) {
  const w = 560, h = 190, pad = { l: 44, r: 8, t: 8, b: 26 };
  const max = Math.max(1, ...all);
  const bw = (w - pad.l - pad.r) / all.length;
  const y = (v: number) => pad.t + (h - pad.t - pad.b) * (1 - v / max);
  return (
    <svg viewBox={`0 0 ${w} ${h}`} width="100%" role="img" aria-label="Distribution of attack scores">
      {[0, 0.5, 1].map((f) => (
        <g key={f}><line x1={pad.l} x2={w - pad.r} y1={y(max * f)} y2={y(max * f)} stroke="#22313f" />
          <text x={pad.l - 6} y={y(max * f) + 4} fill="#8396a8" fontSize="10" textAnchor="end">{int(Math.round(max * f))}</text></g>
      ))}
      {all.map((v, i) => (
        <g key={i}>
          <rect x={pad.l + i * bw + 1} y={y(v)} width={bw - 2} height={h - pad.b - y(v)} fill="#334a5e"><title>{`${edges[i].toFixed(2)}–${edges[i + 1].toFixed(2)}: ${int(v)} flows`}</title></rect>
          <rect x={pad.l + i * bw + 1} y={y(alerts[i])} width={bw - 2} height={h - pad.b - y(alerts[i])} fill="#2dd4bf"><title>{`${int(alerts[i])} alerts`}</title></rect>
        </g>
      ))}
      {[0, 0.25, 0.5, 0.75, 1].map((f) => (
        <text key={f} x={pad.l + f * (w - pad.l - pad.r)} y={h - 8} fill="#8396a8" fontSize="10" textAnchor="middle">{f.toFixed(2)}</text>
      ))}
    </svg>
  );
}

export function Bars({ items, color = "#2dd4bf" }: { items: { label: string; value: number }[]; color?: string }) {
  const max = Math.max(1, ...items.map((i) => i.value));
  if (!items.length) return <div className="empty">No data</div>;
  return (
    <div>{items.map((i) => (
      <div key={i.label} style={{ display: "grid", gridTemplateColumns: "120px 1fr 70px", gap: 10, alignItems: "center", marginBottom: 7 }}>
        <span>{i.label}</span>
        <div className="bar"><i style={{ width: `${(i.value / max) * 100}%`, background: color }} /></div>
        <span className="num mono" style={{ textAlign: "right" }}>{int(i.value)}</span>
      </div>))}
    </div>
  );
}
