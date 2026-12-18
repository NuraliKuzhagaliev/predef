import { Link } from "react-router-dom";
import { api } from "../api";
import { Bars, Histogram } from "../components/charts";
import { RunPicker, useSelectedRun } from "../components/RunPicker";
import { Empty, ErrorBox, Kpi, Loading, ReplayNotice, StatusBadge } from "../components/ui";
import { int, num, pct, when } from "../format";
import { useAsync } from "../hooks";
import type { Run } from "../types";

export default function Dashboard() {
  const { runs, id, select } = useSelectedRun();
  const run = useAsync(() => (id ? api.run(id) : Promise.resolve(null)), [id],
    (r) => (r?.status === "running" ? 1000 : 0));
  return (
    <>
      <h1>Dashboard</h1>
      <p className="sub">Summary of an analysis run: what the model predicted, and, when the file carries labels, how that compares with ground truth.</p>
      {runs.error && <ErrorBox error={runs.error} retry={runs.reload} />}
      {runs.loading && !runs.data && <Loading />}
      {runs.data && runs.data.length === 0 && (
        <Empty>No analysis has been run yet.<br /><br />
          <Link to="/analyze">Analyze a CSV file</Link></Empty>)}
      {runs.data && runs.data.length > 0 && (
        <>
          <div className="row" style={{ marginBottom: 16 }}>
            <div className="grow"><RunPicker runs={runs.data} value={id} onChange={select} /></div>
          </div>
          {run.error && <ErrorBox error={run.error} retry={run.reload} />}
          {run.data && <RunView run={run.data} />}
        </>)}
    </>
  );
}

function RunView({ run }: { run: Run }) {
  const s = run.summary;
  const m = run.metrics;
  const progress = run.n_rows ? run.n_processed / run.n_rows : 0;
  return (
    <>
      {run.mode === "replay" && <ReplayNotice />}
      {run.status === "failed" && <div className="banner err">Run failed: {run.error}</div>}
      {run.status === "interrupted" && <div className="banner">This run was interrupted when the server restarted.</div>}
      <div className="card" style={{ marginBottom: 14 }}>
        <div className="row" style={{ justifyContent: "space-between" }}>
          <div><b>{run.filename}</b> <StatusBadge status={run.status} /> <span className="badge b-mute">{run.mode}</span>
            <div className="sub" style={{ margin: 0 }}>{when(run.created_at)} · dataset format <span className="mono">{run.dataset_id}</span> ·
              model {run.model_name} <span className="mono">v{run.model_version}</span> · threshold <span className="mono">{num(run.threshold, 4)}</span></div></div>
          <Link to={`/alerts?run=${run.id}`}><button>View alerts</button></Link>
        </div>
        {run.status === "running" && (
          <div style={{ marginTop: 10 }}><div className="bar"><i style={{ width: `${progress * 100}%` }} /></div>
            <div className="sub" style={{ margin: "4px 0 0" }}>{int(run.n_processed)} of {int(run.n_rows)} rows replayed</div></div>)}
      </div>

      <div className="grid g4">
        <Kpi label="Flows analysed" value={int(run.n_processed)} hint={`of ${int(run.n_rows)} rows`} />
        <Kpi label="Alerts raised" value={int(run.n_alerts)} hint={run.n_processed ? `${pct(run.n_alerts / run.n_processed)} of flows` : undefined} />
        <Kpi label="High severity" value={int(s?.severity_counts.high ?? 0)} hint="score ≥ 0.95" />
        <Kpi label="Ground truth" value={run.has_ground_truth ? "available" : "none"}
          hint={run.has_ground_truth ? "metrics below are computed from it" : "inference only: no metrics"} />
      </div>

      {m ? (
        <div className="card mt">
          <h2>Evaluation against ground truth <span className="badge b-truth">computed from this file's labels</span></h2>
          <div className="grid g4">
            <Kpi label="Attack recall" value={pct(m.binary.attack_recall)} hint={`${int(m.binary.tp)} detected, ${int(m.binary.fn)} missed`} />
            <Kpi label="False-positive rate" value={pct(m.binary.false_positive_rate)} hint={`${int(m.binary.fp)} normal flows flagged`} />
            <Kpi label="Attack precision" value={pct(m.binary.attack_precision)} hint="share of alerts that are attacks" />
            <Kpi label="Macro-F1" value={num(m.binary.macro_f1)} hint={m.binary.roc_auc ? `ROC AUC ${num(m.binary.roc_auc)}` : undefined} />
          </div>
          {m.family_recall && (
            <div className="scroll mt"><table><thead><tr><th>True attack family (ground truth)</th><th className="num">Flows</th>
              <th className="num">Flagged</th><th className="num">Recall</th></tr></thead><tbody>
              {m.family_recall.map((f) => (
                <tr key={f.family}><td>{f.family}</td><td className="num">{int(f.support)}</td>
                  <td className="num">{int(f.detected)}</td><td className="num">{pct(f.recall)}</td></tr>))}
            </tbody></table></div>)}
        </div>
      ) : run.status === "completed" && (
        <div className="banner info mt">This file has no usable ground-truth label, so it was accepted for inference only and no metrics are computed.</div>)}

      {s && (
        <div className="grid g2 mt">
          <div className="card"><h2>Attack-score distribution</h2>
            <Histogram {...s.score_histogram} />
            <div className="legend"><span><i style={{ background: "#334a5e" }} />all flows</span><span><i style={{ background: "#2dd4bf" }} />alerts (score ≥ threshold)</span></div></div>
          <div className="card"><h2>Predicted family of alerts <span className="badge b-info">model prediction</span></h2>
            <Bars items={Object.entries(s.family_counts).map(([label, value]) => ({ label, value }))} />
            <h2 className="mt">Severity</h2>
            <Bars color="#f59e0b" items={Object.entries(s.severity_counts).map(([label, value]) => ({ label, value }))} /></div>
        </div>)}
      <RecentRuns />
    </>
  );
}

function RecentRuns() {
  const runs = useAsync(api.runs, []);
  if (!runs.data || runs.data.length < 2) return null;
  return (
    <div className="card mt"><h2>Analysis history</h2><div className="scroll"><table><thead><tr><th>Started</th><th>File</th><th>Mode</th>
      <th>Status</th><th className="num">Flows</th><th className="num">Alerts</th><th /></tr></thead><tbody>
      {runs.data.map((r) => (<tr key={r.id}><td>{when(r.created_at)}</td><td>{r.filename}</td><td>{r.mode}</td>
        <td><StatusBadge status={r.status} /></td><td className="num">{int(r.n_processed)}</td><td className="num">{int(r.n_alerts)}</td>
        <td><Link to={`/?run=${r.id}`}>open</Link></td></tr>))}</tbody></table></div></div>
  );
}
