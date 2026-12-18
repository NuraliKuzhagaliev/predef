import { ArrowDown, ArrowRight, ArrowUp, ChevronLeft, ChevronRight, Radio, Search, ShieldOff, Square } from "lucide-react";
import { useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api";
import { RunPicker, useSelectedRun } from "../components/RunPicker";
import { Empty, ErrorBox, Loading, ReplayNotice, Severity } from "../components/ui";
import { int, num, whenShort } from "../format";
import { useAsync } from "../hooks";

const PAGE = 50;
const FAMILIES = ["Analysis", "Backdoor", "DoS", "Exploits", "Fuzzers", "Generic", "Reconnaissance", "Shellcode", "Worms"];

export default function Alerts() {
  const nav = useNavigate();
  const [params, setParams] = useSearchParams();
  const { runs, id, select } = useSelectedRun();
  const [q, setQ] = useState(params.get("q") ?? "");
  const seen = useRef<Set<number>>(new Set());
  const f = { q: params.get("q") ?? "", severity: params.get("severity") ?? "", family: params.get("family") ?? "",
    truth: params.get("truth") ?? "", sort: params.get("sort") ?? "score", desc: params.get("desc") !== "0",
    page: Number(params.get("page") ?? 0) };
  const set = (patch: Record<string, string>) => setParams((p) => {
    for (const [k, v] of Object.entries(patch)) { if (v) p.set(k, v); else p.delete(k); }
    if (!("page" in patch)) p.delete("page");
    return p;
  });

  const run = useAsync(() => (id ? api.run(id) : Promise.resolve(null)), [id], (r) => (r?.status === "running" ? 1500 : 0));
  const live = run.data?.status === "running";
  const page = useAsync(() => (id ? api.alerts(id, { q: f.q, severity: f.severity, family: f.family, truth: f.truth,
    sort: f.sort, desc: String(f.desc), offset: f.page * PAGE, limit: PAGE }) : Promise.resolve(null)),
  [id, f.q, f.severity, f.family, f.truth, f.sort, f.desc, f.page, run.data?.n_alerts], () => 0);
  const hasTruth = run.data?.has_ground_truth;
  const hasAddr = !!page.data?.items.some((a) => a.src_ip || a.dst_ip);
  const sortBy = (key: string) => set({ sort: key, desc: f.sort === key && f.desc ? "0" : "1" });
  const arrow = (key: string) => f.sort === key ? (f.desc ? <ArrowDown size={13} /> : <ArrowUp size={13} />) : null;
  const isNew = (aid: number) => { const fresh = live && !seen.current.has(aid); seen.current.add(aid); return fresh; };

  return (
    <>
      <h1>Alerts</h1>
      <p className="sub">Flows the model flagged as attacks. “Ground truth” comes from the dataset's labels and is shown for evaluation only.</p>
      {run.data?.mode === "replay" && <ReplayNotice />}
      {live && run.data && (
        <div className="card progress"><div className="row between"><span className="row"><Radio size={16} color="var(--signal)" />
          <b>Replaying</b><span className="muted">{int(run.data.n_processed)} of {int(run.data.n_rows)} rows · {int(run.data.n_alerts)} alerts so far</span></span>
          <button className="sm" onClick={() => api.cancel(run.data!.id).then(run.reload)}><Square size={13} />Stop replay</button></div>
          <div className="bar" style={{ marginTop: 12 }}><i style={{ width: `${(run.data.n_processed / run.data.n_rows) * 100}%` }} /></div></div>)}
      {runs.error && <ErrorBox error={runs.error} retry={runs.reload} />}
      {runs.data?.length === 0 && <Empty icon={ShieldOff}><b>No analysis yet</b><p className="muted">Alerts appear here after you analyse a file.</p><Link to="/analyze"><button className="primary">Analyze a CSV file <ArrowRight size={16} /></button></Link></Empty>}
      {runs.data && runs.data.length > 0 && (
        <div className="card">
          <div className="toolbar">
            <RunPicker runs={runs.data} value={id} onChange={select} />
            <form className="field search" onSubmit={(e) => { e.preventDefault(); set({ q }); }}>
              <label htmlFor="q">Search</label><Search size={16} />
              <input id="q" value={q} onChange={(e) => setQ(e.target.value)} placeholder="IP, port, protocol, family, flow id" /></form>
            <div className="field"><label htmlFor="sev">Severity</label>
              <select id="sev" value={f.severity} onChange={(e) => set({ severity: e.target.value })}><option value="">All</option><option>high</option><option>medium</option></select></div>
            <div className="field"><label htmlFor="fam">Predicted family</label>
              <select id="fam" value={f.family} onChange={(e) => set({ family: e.target.value })}><option value="">All</option>{FAMILIES.map((x) => <option key={x}>{x}</option>)}</select></div>
            {hasTruth && <div className="field"><label htmlFor="tr">Ground truth</label>
              <select id="tr" value={f.truth} onChange={(e) => set({ truth: e.target.value })}><option value="">All</option><option value="attack">Attack</option><option value="normal">Normal (false alarm)</option></select></div>}
          </div>
          {page.error && <div style={{ marginTop: 14 }}><ErrorBox error={page.error} retry={page.reload} /></div>}
          {page.loading && !page.data && <div style={{ marginTop: 14 }}><Loading /></div>}
          {page.data && page.data.items.length === 0 && <div className="empty">{live ? "Waiting for the first alert…" : "No alerts match these filters."}</div>}
          {page.data && page.data.items.length > 0 && (<>
            {!hasAddr && <p className="faint" style={{ margin: "14px 0 0", fontSize: 12.5 }}>Source and destination addresses are not present in this file, so those columns are hidden.</p>}
            <div className="scroll tall" style={{ marginTop: 12 }}><table><thead><tr>
              <th>Time</th>{hasAddr && <><th>Source</th><th>Destination</th></>}<th>Protocol</th>
              <th><a href="#" onClick={(e) => { e.preventDefault(); sortBy("family"); }}>Predicted class {arrow("family")}</a></th>
              <th className="num"><a href="#" onClick={(e) => { e.preventDefault(); sortBy("score"); }}>Score {arrow("score")}</a></th>
              <th>Severity</th>{hasTruth && <th>Ground truth</th>}<th /></tr></thead><tbody>
              {page.data.items.map((a) => (
                <tr key={a.id} className={`click${isNew(a.id) ? " enter" : ""}`} onClick={() => nav(`/alerts/${a.run_id}/${a.id}`)}>
                  <td style={{ whiteSpace: "nowrap" }}>{a.flow_time ? whenShort(a.flow_time) : <span title="Detection time; the file has no flow timestamp">{whenShort(a.detected_at)}</span>}</td>
                  {hasAddr && <>
                    <td className="mono">{a.src_ip ? `${a.src_ip}${a.src_port ? ":" + a.src_port : ""}` : <span className="faint">–</span>}</td>
                    <td className="mono">{a.dst_ip ? `${a.dst_ip}${a.dst_port ? ":" + a.dst_port : ""}` : <span className="faint">–</span>}</td></>}
                  <td className="mono" style={{ whiteSpace: "nowrap" }}>{a.protocol}</td><td><b>{a.predicted_family}</b></td>
                  <td className="num"><div className="scorebar"><i><b style={{ width: `${a.score * 100}%` }} /></i><span className="mono">{num(a.score, 3)}</span></div></td>
                  <td><Severity level={a.severity} /></td>
                  {hasTruth && <td>{a.ground_truth && (a.ground_truth.label === 1
                    ? <span className="badge b-truth">{a.ground_truth.family ?? "attack"}</span>
                    : <span className="badge b-high">False alarm</span>)}</td>}
                  <td><ChevronRight size={16} className="go" /></td>
                </tr>))}</tbody></table></div>
            <div className="pager"><span>{int(f.page * PAGE + 1)}–{int(Math.min((f.page + 1) * PAGE, page.data.total))} of {int(page.data.total)}</span>
              <span className="row"><button className="sm" disabled={f.page === 0} onClick={() => set({ page: String(f.page - 1) })}><ChevronLeft size={15} />Previous</button>
                <button className="sm" disabled={(f.page + 1) * PAGE >= page.data.total} onClick={() => set({ page: String(f.page + 1) })}>Next<ChevronRight size={15} /></button></span></div>
          </>)}
        </div>)}
    </>
  );
}
