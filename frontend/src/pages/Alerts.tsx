import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api";
import { RunPicker, useSelectedRun } from "../components/RunPicker";
import { Empty, ErrorBox, Loading, ReplayNotice, Severity } from "../components/ui";
import { int, num, when } from "../format";
import { useAsync } from "../hooks";

const PAGE = 50;
const FAMILIES = ["Analysis", "Backdoor", "DoS", "Exploits", "Fuzzers", "Generic", "Reconnaissance", "Shellcode", "Worms"];

export default function Alerts() {
  const nav = useNavigate();
  const [params, setParams] = useSearchParams();
  const { runs, id, select } = useSelectedRun();
  const [q, setQ] = useState(params.get("q") ?? "");
  const f = { q: params.get("q") ?? "", severity: params.get("severity") ?? "", family: params.get("family") ?? "",
    truth: params.get("truth") ?? "", sort: params.get("sort") ?? "score", desc: params.get("desc") !== "0",
    page: Number(params.get("page") ?? 0) };
  const set = (patch: Record<string, string>) => setParams((p) => {
    for (const [k, v] of Object.entries(patch)) v ? p.set(k, v) : p.delete(k);
    if (!("page" in patch)) p.delete("page");
    return p;
  });

  const run = useAsync(() => (id ? api.run(id) : Promise.resolve(null)), [id], (r) => (r?.status === "running" ? 1500 : 0));
  const live = run.data?.status === "running";
  const page = useAsync(() => (id ? api.alerts(id, { q: f.q, severity: f.severity, family: f.family, truth: f.truth,
    sort: f.sort, desc: String(f.desc), offset: f.page * PAGE, limit: PAGE }) : Promise.resolve(null)),
  [id, f.q, f.severity, f.family, f.truth, f.sort, f.desc, f.page, run.data?.n_alerts],
  () => 0);
  const hasTruth = run.data?.has_ground_truth;
  const sortBy = (key: string) => set({ sort: key, desc: f.sort === key && f.desc ? "0" : "1" });
  const arrow = (key: string) => (f.sort === key ? (f.desc ? " ↓" : " ↑") : "");

  return (
    <>
      <h1>Alerts</h1>
      <p className="sub">Flows the model flagged as attacks. “Ground truth” columns come from the dataset's labels and are shown for evaluation only.</p>
      {run.data?.mode === "replay" && <ReplayNotice />}
      {live && run.data && (<div className="card" style={{ marginBottom: 14 }}>
        <div className="bar"><i style={{ width: `${(run.data.n_processed / run.data.n_rows) * 100}%` }} /></div>
        <div className="row" style={{ justifyContent: "space-between", marginTop: 6 }}>
          <span className="sub" style={{ margin: 0 }}>Replaying: {int(run.data.n_processed)} of {int(run.data.n_rows)} rows, {int(run.data.n_alerts)} alerts so far</span>
          <button onClick={() => api.cancel(run.data!.id).then(run.reload)}>Stop replay</button></div></div>)}
      {runs.error && <ErrorBox error={runs.error} retry={runs.reload} />}
      {runs.data && runs.data.length === 0 && <Empty>No analysis has been run yet. <Link to="/analyze">Analyze a CSV file</Link></Empty>}
      {runs.data && runs.data.length > 0 && (
        <div className="card">
          <div className="row" style={{ alignItems: "flex-end" }}>
            <div className="grow" style={{ flexBasis: 320 }}><RunPicker runs={runs.data} value={id} onChange={select} /></div>
            <form className="field grow" onSubmit={(e) => { e.preventDefault(); set({ q }); }}>
              <label htmlFor="q">Search (IP, port, protocol, family, flow id)</label>
              <input id="q" value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. tcp, DoS, 10.40" style={{ width: "100%" }} /></form>
            <div className="field"><label htmlFor="sev">Severity</label>
              <select id="sev" value={f.severity} onChange={(e) => set({ severity: e.target.value })}><option value="">All</option><option>high</option><option>medium</option></select></div>
            <div className="field"><label htmlFor="fam">Predicted family</label>
              <select id="fam" value={f.family} onChange={(e) => set({ family: e.target.value })}><option value="">All</option>{FAMILIES.map((x) => <option key={x}>{x}</option>)}</select></div>
            {hasTruth && <div className="field"><label htmlFor="tr">Ground truth</label>
              <select id="tr" value={f.truth} onChange={(e) => set({ truth: e.target.value })}><option value="">All</option><option value="attack">Attack</option><option value="normal">Normal (false alarm)</option></select></div>}
          </div>
          {page.error && <div style={{ marginTop: 12 }}><ErrorBox error={page.error} retry={page.reload} /></div>}
          {page.loading && !page.data && <div style={{ marginTop: 12 }}><Loading /></div>}
          {page.data && page.data.items.length === 0 && <div className="empty">{live ? "No alerts yet…" : "No alerts match these filters."}</div>}
          {page.data && page.data.items.length > 0 && (<>
            <div className="scroll" style={{ marginTop: 12 }}><table><thead><tr>
              <th>Time</th><th>Source</th><th>Destination</th><th>Protocol</th>
              <th><a href="#" onClick={(e) => { e.preventDefault(); sortBy("family"); }}>Predicted class{arrow("family")}</a></th>
              <th className="num"><a href="#" onClick={(e) => { e.preventDefault(); sortBy("score"); }}>Score{arrow("score")}</a></th>
              <th>Severity</th>{hasTruth && <th>Ground truth (dataset)</th>}</tr></thead><tbody>
              {page.data.items.map((a) => (
                <tr key={a.id} className="click" onClick={() => nav(`/alerts/${a.run_id}/${a.id}`)}>
                  <td style={{ whiteSpace: "nowrap" }}>{a.flow_time ? when(a.flow_time) : <span title="Detection time; the file has no flow timestamp">{when(a.detected_at)}</span>}</td>
                  <td className="mono">{a.src_ip ? `${a.src_ip}${a.src_port ? ":" + a.src_port : ""}` : <span style={{ color: "var(--muted)" }} title="Not present in this file">–</span>}</td>
                  <td className="mono">{a.dst_ip ? `${a.dst_ip}${a.dst_port ? ":" + a.dst_port : ""}` : <span style={{ color: "var(--muted)" }} title="Not present in this file">–</span>}</td>
                  <td>{a.protocol}</td><td>{a.predicted_family}</td><td className="num mono">{num(a.score)}</td>
                  <td><Severity level={a.severity} /></td>
                  {hasTruth && <td>{a.ground_truth && (a.ground_truth.label === 1
                    ? <span className="badge b-truth">{a.ground_truth.family ?? "attack"}</span>
                    : <span className="badge b-mute">Normal</span>)}</td>}
                </tr>))}</tbody></table></div>
            <div className="pager"><span>{int(f.page * PAGE + 1)}–{int(Math.min((f.page + 1) * PAGE, page.data.total))} of {int(page.data.total)}</span>
              <span className="row"><button disabled={f.page === 0} onClick={() => set({ page: String(f.page - 1) })}>Previous</button>
                <button disabled={(f.page + 1) * PAGE >= page.data.total} onClick={() => set({ page: String(f.page + 1) })}>Next</button></span></div>
          </>)}
        </div>)}
    </>
  );
}
