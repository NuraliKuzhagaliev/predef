import { Activity, ArrowRight, Crosshair, FileSearch, Flame, Gauge, History, Layers, Radar, ScanSearch, ShieldCheck, Siren, Target } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Bars, ConfusionMatrix, Histogram } from "../components/charts";
import { RunPicker, useSelectedRun } from "../components/RunPicker";
import { Banner, Empty, ErrorBox, Kpi, Loading, ReplayNotice, Ring, StatusBadge, TextKpi } from "../components/ui";
import { int, num, pct, when } from "../format";
import { useAsync } from "../hooks";
import type { Run } from "../types";

export default function Dashboard() {
  const { runs, id, select } = useSelectedRun();
  const run = useAsync(() => (id ? api.run(id) : Promise.resolve(null)), [id], (r) => (r?.status === "running" ? 1000 : 0));
  return (
    <>
      <h1>Dashboard</h1>
      <p className="sub">What the model predicted for an analysed file and, when the file carries labels, how that compares with ground truth.</p>
      {runs.error && <ErrorBox error={runs.error} retry={runs.reload} />}
      {runs.loading && !runs.data && <Loading />}
      {runs.data?.length === 0 && (
        <Empty icon={Radar}><b>No analysis yet</b><p className="muted">Upload a flow CSV to see alerts, scores and metrics here.</p>
          <Link to="/analyze"><button className="primary">Analyze a CSV file <ArrowRight size={16} /></button></Link></Empty>)}
      {runs.data && runs.data.length > 0 && (
        <>
          <div style={{ maxWidth: 520, marginBottom: 18 }}><RunPicker runs={runs.data} value={id} onChange={select} /></div>
          {run.error && <ErrorBox error={run.error} retry={run.reload} />}
          {run.data && <RunView key={run.data.id} run={run.data} />}
        </>)}
    </>
  );
}

function RunView({ run }: { run: Run }) {
  const s = run.summary, m = run.metrics;
  const progress = run.n_rows ? run.n_processed / run.n_rows : 0;
  return (
    <div className="stagger col">
      {run.mode === "replay" && <ReplayNotice />}
      {run.status === "failed" && <Banner tone="err">Run failed: {run.error}</Banner>}
      {run.status === "interrupted" && <Banner>This run was interrupted when the server restarted.</Banner>}
      <div className="card hero">
        <div>
          <h1><FileSearch size={24} color="var(--accent)" />{run.filename} <StatusBadge status={run.status} /></h1>
          <div className="chips">
            <span className="chip"><Layers size={13} />{run.mode === "replay" ? "dataset replay" : "batch analysis"}</span>
            <span className="chip">format <b className="mono">{run.dataset_id}</b></span>
            <span className="chip">{run.model_name} · <span className="mono">v{run.model_version}</span></span>
            <span className="chip"><Crosshair size={13} />threshold <span className="mono">{num(run.threshold, 4)}</span></span>
            <span className="chip">{when(run.created_at)}</span>
          </div>
          {run.status === "running" && <div style={{ marginTop: 16, maxWidth: 420 }}><div className="bar"><i style={{ width: `${progress * 100}%` }} /></div>
            <small className="muted">{int(run.n_processed)} of {int(run.n_rows)} rows replayed</small></div>}
          <div style={{ marginTop: 18 }}><Link to={`/alerts?run=${run.id}`}><button className="primary">View alerts <ArrowRight size={16} /></button></Link></div>
        </div>
        {m && <div className="rings"><Ring value={m.binary.attack_recall} label="attack recall" /><Ring value={m.binary.false_positive_rate ?? 0} label="false-positive rate" color="bad" /></div>}
      </div>

      <div className="grid g4">
        <Kpi icon={Activity} label="Flows analysed" value={run.n_processed} hint={`of ${int(run.n_rows)} rows`} />
        <Kpi icon={Siren} tone="bad" label="Alerts raised" value={run.n_alerts} hint={run.n_processed ? `${pct(run.n_alerts / run.n_processed)} of flows` : undefined} />
        <Kpi icon={Flame} tone="warn" label="High severity" value={s?.severity_counts.high ?? 0} hint="score ≥ 0.95" />
        <TextKpi icon={ShieldCheck} tone="truth" label="Ground truth" value={run.has_ground_truth ? "available" : "none"}
          hint={run.has_ground_truth ? "metrics are computed from it" : "inference only: no metrics"} />
      </div>

      {m ? (
        <div className="grid g21 mt">
          <div className="card"><h2><Target size={16} />Evaluation against ground truth <span className="badge b-truth">from this file's labels</span></h2>
            <div className="grid g3">
              <TextKpi icon={Target} label="Attack precision" value={pct(m.binary.attack_precision)} hint="alerts that are real attacks" />
              <TextKpi icon={Gauge} label="Macro-F1" value={num(m.binary.macro_f1)} hint={m.binary.roc_auc ? `ROC AUC ${num(m.binary.roc_auc)}` : undefined} />
              <TextKpi icon={ScanSearch} label="Missed attacks" value={int(m.binary.fn)} hint={`${pct(m.binary.false_negative_rate)} of attacks`} tone="bad" />
            </div>
            {m.family_recall && (
              <div className="scroll mt"><table><thead><tr><th>True attack family (ground truth)</th><th className="num">Flows</th><th className="num">Flagged</th><th className="recall-h">Recall</th></tr></thead><tbody>
                {m.family_recall.map((f) => (
                  <tr key={f.family}><td>{f.family}</td><td className="num">{int(f.support)}</td><td className="num">{int(f.detected)}</td>
                    <td><div className="scorebar" style={{ justifyContent: "flex-start" }}><i style={{ width: 64 }}><b style={{ width: `${f.recall * 100}%`, background: f.recall < .5 ? "var(--signal)" : "var(--ink)" }} /></i><span className="num mono">{pct(f.recall)}</span></div></td></tr>))}
              </tbody></table></div>)}
          </div>
          <div className="card"><h2>Confusion matrix</h2><ConfusionMatrix tn={m.binary.tn} fp={m.binary.fp} fn={m.binary.fn} tp={m.binary.tp} /></div>
        </div>
      ) : run.status === "completed" && <div className="mt"><Banner tone="info">This file has no usable ground-truth label, so it was accepted for inference only and no metrics are computed.</Banner></div>}

      {s && (
        <div className="grid g21 mt">
          <div className="card"><h2><Activity size={16} />Attack-score distribution</h2>
            <Histogram {...s.score_histogram} />
            <div className="legend"><span><i style={{ background: "var(--paper-2)", border: "1px solid var(--ink)" }} />all flows</span><span><i style={{ background: "var(--signal)" }} />alerts (score ≥ threshold)</span></div></div>
          <div className="card"><h2>Predicted family <span className="badge b-info">model prediction</span></h2>
            <Bars items={Object.entries(s.family_counts).map(([label, value]) => ({ label, value }))} />
            <h2 style={{ marginTop: 22 }}>Severity</h2>
            <Bars color="var(--signal)" items={Object.entries(s.severity_counts).map(([label, value]) => ({ label, value }))} /></div>
        </div>)}
      <RecentRuns />
    </div>
  );
}

function RecentRuns() {
  const runs = useAsync(api.runs, []);
  if (!runs.data || runs.data.length < 2) return null;
  return (
    <div className="card mt"><h2><History size={16} />Analysis history</h2><div className="scroll"><table><thead><tr><th>Started</th><th>File</th><th>Mode</th>
      <th>Status</th><th className="num">Flows</th><th className="num">Alerts</th><th /></tr></thead><tbody>
      {runs.data.map((r) => (<tr key={r.id} className="click"><td>{when(r.created_at)}</td><td>{r.filename}</td><td>{r.mode}</td>
        <td><StatusBadge status={r.status} /></td><td className="num">{int(r.n_processed)}</td><td className="num">{int(r.n_alerts)}</td>
        <td><Link to={`/?run=${r.id}`}>open <ArrowRight size={13} style={{ verticalAlign: -2 }} /></Link></td></tr>))}</tbody></table></div></div>
  );
}
