import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { ErrorBox, Loading, Severity } from "../components/ui";
import { num, pct, when } from "../format";
import { useAsync } from "../hooks";

export default function AlertDetail() {
  const { runId = "", alertId = "" } = useParams();
  const a = useAsync(() => api.alert(runId, alertId), [runId, alertId]);
  const x = a.data;
  const outcome = x?.ground_truth ? (x.ground_truth.label === 1 ? "True positive: the flow really is an attack." : "False positive: the dataset labels this flow as normal.") : null;
  return (
    <>
      <p><Link to={`/alerts?run=${runId}`}>← Back to alerts</Link></p>
      <h1>Alert details</h1>
      {a.error && <ErrorBox error={a.error} retry={a.reload} />}
      {a.loading && !x && <Loading />}
      {x && (<>
        <div className="grid g2">
          <div className="card panel-pred"><h2>Model prediction <span className="badge b-info">produced by the model</span></h2>
            <dl className="kv"><dt>Decision</dt><dd><b>Attack</b> (score ≥ threshold {num(x.threshold)})</dd>
              <dt>Attack score</dt><dd className="mono">{num(x.score, 6)}</dd>
              <dt>Severity</dt><dd><Severity level={x.severity} /></dd>
              <dt>Predicted family</dt><dd>{x.predicted_family} <span className="badge b-mute">confidence {pct(x.family_confidence)}</span></dd>
              <dt>Detected at</dt><dd>{when(x.detected_at)}</dd>
              {x.flow_time && <><dt>Flow time (file)</dt><dd>{when(x.flow_time)}</dd></>}
              <dt>Flow id / row</dt><dd className="mono">{x.flow_id} / {x.row_index + 1}</dd></dl></div>
          <div className="card panel-truth"><h2>Ground truth <span className="badge b-truth">dataset label, for evaluation only</span></h2>
            {x.ground_truth ? (<><dl className="kv"><dt>Label</dt><dd><b>{x.ground_truth.label === 1 ? "Attack" : "Normal"}</b></dd>
              {x.ground_truth.family && <><dt>Attack category</dt><dd>{x.ground_truth.family}</dd></>}
              <dt>Model vs label</dt><dd>{outcome}</dd>
              {x.ground_truth.label === 1 && x.ground_truth.family && x.predicted_family && <><dt>Family</dt>
                <dd>{x.ground_truth.family === x.predicted_family ? "Predicted family matches the label." : `Predicted ${x.predicted_family}, label says ${x.ground_truth.family}.`}</dd></>}</dl></>)
              : <p className="sub">This file has no ground-truth labels, so the prediction cannot be checked.</p>}</div>
        </div>
        <div className="card mt"><h2>Network context</h2>
          <dl className="kv"><dt>Source</dt><dd className="mono">{x.src_ip ? `${x.src_ip}${x.src_port ? ":" + x.src_port : ""}` : "not present in this file"}</dd>
            <dt>Destination</dt><dd className="mono">{x.dst_ip ? `${x.dst_ip}${x.dst_port ? ":" + x.dst_port : ""}` : "not present in this file"}</dd>
            <dt>Protocol</dt><dd>{x.protocol ?? "–"}</dd></dl></div>
        <div className="card mt"><h2>Input fields (as uploaded)</h2>
          <div className="feat">{Object.entries(x.features ?? {}).map(([k, v]) => (
            <div key={k}><span>{k}</span><span className="mono">{v === null ? "–" : String(v)}</span></div>))}</div></div>
      </>)}
    </>
  );
}
