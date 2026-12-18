import { ExternalLink, X } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { ErrorBox, Severity } from "./ui";
import { num, pct, when } from "../format";
import { useAsync } from "../hooks";

export default function DetailPane({ runId, alertId, onClose }: { runId: string; alertId: string; onClose: () => void }) {
  const a = useAsync(() => api.alert(runId, alertId), [runId, alertId]);
  const x = a.data;
  const tp = x?.ground_truth?.label === 1;
  return (
    <aside className="card detail" aria-label="Alert details">
      <div className="panel-h"><span>Overview</span>
        <span className="row" style={{ gap: 4 }}><Link to={`/alerts/${runId}/${alertId}`} title="Open as full page"><button className="sm ghost" aria-label="Open full page"><ExternalLink size={16} /></button></Link>
          <button className="sm ghost" onClick={onClose} aria-label="Close details"><X size={18} /></button></span></div>
      {a.error && <ErrorBox error={a.error} retry={a.reload} />}
      {x && (<>
        <div className="sec"><h3>Model prediction <span className="badge b-info">model output</span></h3>
          <dl className="kv" style={{ gridTemplateColumns: "110px minmax(0,1fr)" }}>
            <dt>Decision</dt><dd><b>Attack</b></dd><dt>Score</dt><dd className="num">{num(x.score, 4)} <span className="faint">(threshold {num(x.threshold)})</span></dd>
            <dt>Severity</dt><dd><Severity level={x.severity} /></dd>
            <dt>Family</dt><dd><b>{x.predicted_family}</b> <span className="faint">{pct(x.family_confidence)}</span></dd>
            <dt>Detected</dt><dd>{when(x.detected_at)}</dd></dl></div>
        <div className="sec"><h3>Ground truth <span className="badge b-truth">dataset label</span></h3>
          {x.ground_truth ? (<>
            <div className="outcome" style={{ background: tp ? "rgba(76,195,138,.14)" : "rgba(240,82,79,.14)", color: tp ? "var(--ok)" : "#ff8a87", marginBottom: 10 }}>
              {tp ? "True positive: really an attack" : "False positive: labelled normal"}</div>
            <dl className="kv" style={{ gridTemplateColumns: "110px minmax(0,1fr)" }}><dt>Label</dt><dd>{tp ? "Attack" : "Normal"}</dd>
              {x.ground_truth.family && <><dt>Category</dt><dd>{x.ground_truth.family}</dd></>}</dl></>)
            : <p className="muted" style={{ margin: 0 }}>This file has no labels, so the prediction cannot be checked.</p>}</div>
        <div className="sec"><h3>Network context</h3>
          <dl className="kv" style={{ gridTemplateColumns: "110px minmax(0,1fr)" }}>
            <dt>Source</dt><dd className="mono">{x.src_ip ? `${x.src_ip}${x.src_port ? ":" + x.src_port : ""}` : "not in file"}</dd>
            <dt>Destination</dt><dd className="mono">{x.dst_ip ? `${x.dst_ip}${x.dst_port ? ":" + x.dst_port : ""}` : "not in file"}</dd>
            <dt>Protocol</dt><dd className="mono">{x.protocol ?? "–"}</dd></dl></div>
        <div className="sec"><h3>Input fields</h3>
          <div className="feat">{Object.entries(x.features ?? {}).map(([k, v]) => <div key={k}><span>{k}</span><span className="mono">{v === null ? "–" : String(v)}</span></div>)}</div></div>
      </>)}
    </aside>
  );
}
