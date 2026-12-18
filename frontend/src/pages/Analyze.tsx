import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, ApiError } from "../api";
import { ErrorBox } from "../components/ui";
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

  const pick = (f: File | null) => { setFile(f); setReport(null); setError(null); };
  const guard = async (label: string, fn: () => Promise<void>) => {
    setBusy(label); setError(null);
    try { await fn(); } catch (e) {
      const err = e as ApiError;
      setError(err);
      if (err.body?.report) setReport(err.body.report);
    } finally { setBusy(null); }
  };

  const validate = () => guard("Validating…", async () => { setReport(await api.validate(file!, datasetId)); });
  const analyze = () => guard("Analysing…", async () => { const r = await api.analyze(file!, datasetId); nav(`/?run=${r.id}`); });
  const replay = () => guard("Starting replay…", async () => {
    const r = await api.replay(datasetId, rps, 25, useSample ? undefined : file!);
    nav(`/alerts?run=${r.id}`);
  });
  const ready = !!dataset && dataset.status === "available" && !busy;

  return (
    <>
      <h1>Analyze Data</h1>
      <p className="sub">Upload a flow CSV. The file is validated against the chosen dataset format before the model sees it.</p>
      <div className="grid g2">
        <div className="card">
          <div className="field"><label htmlFor="ds">Dataset format</label>
            <select id="ds" value={datasetId} onChange={(e) => { setDatasetId(e.target.value); setReport(null); setError(null); }} style={{ width: "100%" }}>
              {datasets.data?.map((d) => (<option key={d.id} value={d.id}>{d.name}{d.status === "planned" ? " — planned, not available" : ""}</option>))}
            </select></div>
          {dataset?.status === "planned" && <div className="banner info" style={{ marginTop: 10 }}>{dataset.description}</div>}
          <div className={`drop mt${over ? " over" : ""}`} role="button" tabIndex={0}
            onClick={() => input.current?.click()} onKeyDown={(e) => e.key === "Enter" && input.current?.click()}
            onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
            onDrop={(e) => { e.preventDefault(); setOver(false); pick(e.dataTransfer.files[0] ?? null); setUseSample(false); }}>
            {file ? <><b style={{ color: "var(--text)" }}>{file.name}</b><br />{(file.size / 1024 / 1024).toFixed(2)} MB</> : "Drop a .csv file here or click to choose"}
            <input ref={input} type="file" accept=".csv,text/csv" hidden onChange={(e) => { pick(e.target.files?.[0] ?? null); setUseSample(false); }} />
          </div>
          <div className="row mt">
            <button disabled={!ready || !file} onClick={validate}>Validate only</button>
            <button className="primary" disabled={!ready || !file} onClick={analyze}>Run analysis</button>
            {busy && <span className="badge b-info">{busy}</span>}
          </div>
          {error && <div style={{ marginTop: 12 }}><ErrorBox error={error} /></div>}
        </div>

        <div className="card">
          <h2>Dataset replay</h2>
          <p className="sub" style={{ marginBottom: 10 }}>Feeds the rows to the model gradually so alerts appear over time.
            This is a replay of a recorded file, <b>not live network monitoring</b>.</p>
          <div className="row">
            <div className="field"><label htmlFor="rps">Rows per second</label>
              <input id="rps" type="number" min={1} max={5000} value={rps} onChange={(e) => setRps(Number(e.target.value))} style={{ width: 120 }} /></div>
            <label className="row" style={{ marginTop: 18 }}><input type="checkbox" checked={useSample} onChange={(e) => setUseSample(e.target.checked)} />
              Use bundled labelled sample (500 UNSW-NB15 test flows)</label>
          </div>
          <div className="row mt"><button disabled={!ready || (!file && !useSample)} onClick={replay}>Start replay</button></div>
        </div>
      </div>

      {report && <Report report={report} />}

      {dataset && (
        <div className="card mt"><h2>Expected format: {dataset.name}</h2>
          <ul className="plain">{dataset.notes.map((n) => <li key={n}>{n}</li>)}</ul>
          {dataset.required_columns.length > 0 && (
            <details style={{ marginTop: 10 }}><summary>{dataset.required_columns.length} required columns</summary>
              <p className="mono" style={{ color: "var(--muted)" }}>{dataset.required_columns.join(", ")}</p></details>)}
        </div>)}
    </>
  );
}

function Report({ report }: { report: InputReport }) {
  return (
    <div className="card mt"><h2>Validation result{" "}
      <span className={`badge ${report.ok ? "b-ok" : "b-high"}`}>{report.ok ? "accepted" : "rejected"}</span></h2>
      <p className="sub" style={{ marginBottom: 8 }}>{int(report.n_rows)} rows × {report.n_columns} columns</p>
      {report.errors.map((e) => <div key={e} className="banner err">{e}</div>)}
      {report.warnings.map((w) => <div key={w} className="banner">{w}</div>)}
      {report.ok && <div className={`banner ${report.has_ground_truth ? "ok" : "info"}`}>{report.evaluation}</div>}
      {report.context_columns.length > 0 && <p className="sub">Context columns shown in alerts: {report.context_columns.join(", ")}</p>}
    </div>
  );
}
