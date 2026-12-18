import { CheckCircle2, FileSpreadsheet, Loader2, Play, Radio, ScanLine, UploadCloud } from "lucide-react";
import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, ApiError } from "../api";
import { Banner, ErrorBox } from "../components/ui";
import { int } from "../format";
import { useAsync } from "../hooks";
import type { InputReport } from "../types";

export default function Analyze() {
  const nav = useNavigate();
  const datasets = useAsync(api.datasets, []);
  const [datasetId, setDatasetId] = useState("unsw-nb15");
  const [file, setFile] = useState<File | null>(null);
  const [useSample, setUseSample] = useState(false);
  const [report, setReport] = useState<InputReport | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [rps, setRps] = useState(50);
  const [over, setOver] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const dataset = datasets.data?.find((d) => d.id === datasetId);

  const pick = (f: File | null) => { setFile(f); setReport(null); setError(null); if (f) setUseSample(false); };
  const guard = async (label: string, fn: () => Promise<void>) => {
    setBusy(label); setError(null);
    try { await fn(); } catch (e) {
      const err = e as ApiError; setError(err);
      if (err.body?.report) setReport(err.body.report);
    } finally { setBusy(null); }
  };
  const validate = () => guard("Validating file…", async () => { setReport(await api.validate(file!, datasetId)); });
  const analyze = () => guard("Scoring flows…", async () => { const r = await api.analyze(file!, datasetId); nav(`/?run=${r.id}`); });
  const replay = () => guard("Starting replay…", async () => {
    const r = await api.replay(datasetId, rps, 25, useSample ? undefined : file!); nav(`/alerts?run=${r.id}`);
  });
  const ready = !!dataset && dataset.status === "available" && !busy;
  const Spin = busy ? <Loader2 size={16} className="spin" /> : null;

  return (
    <>
      <h1>Analyze Data</h1>
      <p className="sub">Upload a flow CSV. It is validated against the chosen dataset format before the model sees it; nothing is guessed or imputed.</p>
      <div className="grid g2 stagger">
        <div className="card">
          <div className="step"><i>1</i>Choose the dataset format</div>
          <div className="field"><select id="ds" aria-label="Dataset format" value={datasetId} onChange={(e) => { setDatasetId(e.target.value); setReport(null); setError(null); }}>
            {datasets.data?.map((d) => (<option key={d.id} value={d.id}>{d.name}{d.status === "planned" ? " — planned, not available" : ""}</option>))}
          </select></div>
          {dataset?.status === "planned" && <div style={{ marginTop: 12 }}><Banner tone="info">{dataset.description}</Banner></div>}
          <div className="step" style={{ marginTop: 22 }}><i>2</i>Add your file</div>
          <div className={`drop${over ? " over" : ""}${file ? " has" : ""}`} role="button" tabIndex={0}
            onClick={() => input.current?.click()} onKeyDown={(e) => e.key === "Enter" && input.current?.click()}
            onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
            onDrop={(e) => { e.preventDefault(); setOver(false); pick(e.dataTransfer.files[0] ?? null); }}>
            {file ? <><FileSpreadsheet size={30} /><div><b style={{ color: "var(--text)" }}>{file.name}</b></div><small>{(file.size / 1024 / 1024).toFixed(2)} MB · click to replace</small></>
              : <><UploadCloud size={30} /><div><b style={{ color: "var(--text)" }}>Drop a .csv file here</b></div><small>or click to browse</small></>}
            <input ref={input} type="file" accept=".csv,text/csv" hidden onChange={(e) => pick(e.target.files?.[0] ?? null)} />
          </div>
          <div className="step" style={{ marginTop: 22 }}><i>3</i>Check, then analyse</div>
          <div className="row">
            <button disabled={!ready || !file} onClick={validate}><ScanLine size={16} />Validate only</button>
            <button className="primary" disabled={!ready || !file} onClick={analyze}>{Spin ?? <Play size={16} />}Run analysis</button>
          </div>
          {busy && <p className="muted" style={{ marginBottom: 0 }}>{busy}</p>}
          {error && <div style={{ marginTop: 14 }}><ErrorBox error={error} /></div>}
        </div>

        <div className="card">
          <h2><Radio size={16} />Dataset replay</h2>
          <p className="muted" style={{ marginTop: 0 }}>Feeds rows to the model gradually so alerts appear over time. It replays a recorded file;
            it is <b style={{ color: "var(--text)" }}>not live network monitoring</b>.</p>
          <div className="field" style={{ maxWidth: 200 }}><label htmlFor="rps">Rows per second</label>
            <input id="rps" type="number" min={1} max={5000} value={rps} onChange={(e) => setRps(Number(e.target.value))} /></div>
          <label className="check" style={{ margin: "16px 0" }}><input type="checkbox" checked={useSample} onChange={(e) => setUseSample(e.target.checked)} />
            Use the bundled labelled sample (500 UNSW-NB15 test flows)</label>
          <button disabled={!ready || (!file && !useSample)} onClick={replay}><Radio size={16} />Start replay</button>
          {!file && !useSample && <p className="faint" style={{ marginBottom: 0 }}>Add a file in step 2 or tick the sample.</p>}
        </div>
      </div>

      {report && <Report report={report} />}

      {dataset && (
        <div className="card mt"><h2>Expected format: {dataset.name}</h2>
          <ul className="plain">{dataset.notes.map((n) => <li key={n}>{n}</li>)}</ul>
          {dataset.required_columns.length > 0 && (
            <details style={{ marginTop: 12 }}><summary>{dataset.required_columns.length} required columns</summary>
              <p className="mono muted">{dataset.required_columns.join(", ")}</p></details>)}
        </div>)}
    </>
  );
}

function Report({ report }: { report: InputReport }) {
  return (
    <div className="card mt" style={{ animation: "rise .4s var(--ease)" }}><h2><CheckCircle2 size={16} />Validation result{" "}
      <span className={`badge ${report.ok ? "b-ok" : "b-high"}`}>{report.ok ? "accepted" : "rejected"}</span>
      <span className="badge">{int(report.n_rows)} rows × {report.n_columns} columns</span></h2>
      {report.errors.map((e) => <Banner key={e} tone="err">{e}</Banner>)}
      {report.warnings.map((w) => <Banner key={w}>{w}</Banner>)}
      {report.ok && <Banner tone={report.has_ground_truth ? "ok" : "info"}>{report.evaluation}</Banner>}
      {report.context_columns.length > 0 && <p className="muted" style={{ marginBottom: 0 }}>Context columns shown in alerts: {report.context_columns.join(", ")}</p>}
    </div>
  );
}
