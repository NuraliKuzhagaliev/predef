import { ArrowLeft, BrainCircuit, Database, FileSearch, Network, Search } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { ErrorBox, Loading, Ring, Severity } from "../components/ui";
import { num, pct, when } from "../format";
import { useAsync } from "../hooks";

export default function AlertDetail() {
  const { runId = "", alertId = "" } = useParams();
  const [filter, setFilter] = useState("");
  const a = useAsync(() => api.alert(runId, alertId), [runId, alertId]);
  const x = a.data;
  const tp = x?.ground_truth?.label === 1;
  const fields = Object.entries(x?.features ?? {}).filter(([k]) => k.includes(filter.toLowerCase()));
  return (
    <>
      <p><Link to={`/alerts?run=${runId}`}><ArrowLeft size={14} style={{ verticalAlign: -2 }} /> Back to alerts</Link></p>
      <h1>Alert details</h1>
      <p className="sub">The model's prediction and the dataset's label are shown separately. The label never feeds the model.</p>
      {a.error && <ErrorBox error={a.error} retry={a.reload} />}
      {a.loading && !x && <Loading />}
      {x && (<div className="stagger col">
        {x.ground_truth && (
          <div className="outcome" style={{ marginBottom: 16, background: tp ? "var(--ok-soft)" : "var(--bad-soft)", color: tp ? "var(--ok)" : "var(--bad)" }}>
            {tp ? "True positive: the flow really is an attack." : "False positive: the dataset labels this flow as normal."}</div>)}
        <div className="grid g2">
          <div className="card panel-pred"><h2><BrainCircuit size={16} />Model prediction <span className="badge b-info">produced by the model</span></h2>
            <div className="row" style={{ alignItems: "flex-start", gap: 24 }}>
              <Ring value={x.score} label="attack score" format={(n) => n.toFixed(3)} />
              <dl className="kv grow" style={{ gridTemplateColumns: "120px minmax(0,1fr)" }}>
                <dt>Decision</dt><dd><b>Attack</b> <span className="muted">(score ≥ {num(x.threshold)})</span></dd>
                <dt>Severity</dt><dd><Severity level={x.severity} /></dd>
                <dt>Family</dt><dd><b>{x.predicted_family}</b> <span className="badge">confidence {pct(x.family_confidence)}</span></dd>
                <dt>Detected</dt><dd>{when(x.detected_at)}</dd>
                {x.flow_time && <><dt>Flow time</dt><dd>{when(x.flow_time)}</dd></>}
                <dt>Flow id / row</dt><dd className="mono">{x.flow_id} / {x.row_index + 1}</dd></dl></div></div>
          <div className="card panel-truth"><h2><Database size={16} />Ground truth <span className="badge b-truth">dataset label · evaluation only</span></h2>
            {x.ground_truth ? (<dl className="kv"><dt>Label</dt><dd><b>{tp ? "Attack" : "Normal"}</b></dd>
              {x.ground_truth.family && <><dt>Attack category</dt><dd>{x.ground_truth.family}</dd></>}
              {tp && x.ground_truth.family && x.predicted_family && <><dt>Family check</dt>
                <dd>{x.ground_truth.family === x.predicted_family ? "Predicted family matches the label." : `Predicted ${x.predicted_family}, label says ${x.ground_truth.family}.`}</dd></>}</dl>)
              : <p className="muted">This file has no ground-truth labels, so the prediction cannot be checked.</p>}</div>
        </div>
        <div className="card mt"><h2><Network size={16} />Network context</h2>
          <dl className="kv"><dt>Source</dt><dd className="mono">{x.src_ip ? `${x.src_ip}${x.src_port ? ":" + x.src_port : ""}` : "not present in this file"}</dd>
            <dt>Destination</dt><dd className="mono">{x.dst_ip ? `${x.dst_ip}${x.dst_port ? ":" + x.dst_port : ""}` : "not present in this file"}</dd>
            <dt>Protocol</dt><dd className="mono">{x.protocol ?? "–"}</dd></dl></div>
        <div className="card mt"><div className="row between" style={{ marginBottom: 12 }}><h2 style={{ margin: 0 }}><FileSearch size={16} />Input fields (as uploaded)</h2>
          <div className="field search" style={{ width: 240 }}><Search size={15} style={{ bottom: 12 }} /><input aria-label="Filter fields" placeholder="Filter fields" value={filter} onChange={(e) => setFilter(e.target.value)} /></div></div>
          <div className="feat">{fields.map(([k, v]) => <div key={k}><span>{k}</span><span className="mono">{v === null ? "–" : String(v)}</span></div>)}</div>
          {fields.length === 0 && <p className="muted">No field matches “{filter}”.</p>}</div>
      </div>)}
    </>
  );
}
