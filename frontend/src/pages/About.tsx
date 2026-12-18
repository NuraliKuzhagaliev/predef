import { api } from "../api";
import { ErrorBox, Loading } from "../components/ui";
import { num } from "../format";
import { useAsync } from "../hooks";

export default function About() {
  const m = useAsync(api.model, []);
  const ds = useAsync(api.datasets, []);
  const x = m.data;
  return (
    <>
      <h1>About / Model</h1>
      <p className="sub">What is loaded, what it expects as input, and what it cannot do.</p>
      {m.error && <ErrorBox error={m.error} retry={m.reload} />}
      {m.loading && !x && <Loading />}
      {x && (<>
        <div className="grid g2">
          <div className="card"><h2>Attack detector (binary)</h2>
            <dl className="kv"><dt>Name</dt><dd>{x.binary_model.name}</dd><dt>Version</dt><dd className="mono">{x.binary_model.version} (file hash)</dd>
              <dt>Algorithm</dt><dd>{x.binary_model.algorithm}</dd><dt>Output</dt><dd>{x.binary_model.output}</dd>
              <dt>Threshold</dt><dd className="mono">{num(x.binary_model.threshold, 6)}</dd><dt>Threshold rule</dt><dd>{x.binary_model.threshold_rule}
                {x.binary_model.threshold_budget_fpr != null && <> (validation false-positive budget {x.binary_model.threshold_budget_fpr * 100}%)</>}</dd>
              <dt>Training</dt><dd>{x.training_data}</dd><dt>Preprocessing</dt><dd>{x.preprocessing}</dd></dl></div>
          <div className="card"><h2>Attack-family classifier</h2>
            <dl className="kv"><dt>Name</dt><dd>{x.family_model.name}</dd><dt>Version</dt><dd className="mono">{x.family_model.version} (file hash)</dd>
              <dt>Algorithm</dt><dd>{x.family_model.algorithm}</dd><dt>Selection</dt><dd>{x.family_model.selection}</dd>
              <dt>Applied to</dt><dd>{x.family_model.applied_to}</dd><dt>Classes</dt><dd>{x.family_model.classes.join(", ")}</dd></dl></div>
        </div>
        <div className="card mt"><h2>Current limitations</h2><ul className="plain">{x.limitations.map((l) => <li key={l}>{l}</li>)}</ul></div>
        <div className="card mt"><h2>Expected feature schema (UNSW-NB15, {x.features.length} predictors)</h2>
          <div className="feat">{x.features.map((f) => <div key={f.name}><span className="mono">{f.name}</span><span>{f.type}</span></div>)}</div></div>
      </>)}
      {ds.data && <div className="card mt"><h2>Dataset formats</h2><div className="scroll"><table><thead><tr><th>Format</th><th>Status</th><th>Notes</th></tr></thead><tbody>
        {ds.data.map((d) => <tr key={d.id}><td>{d.name}</td><td><span className={`badge ${d.status === "available" ? "b-ok" : "b-mute"}`}>{d.status}</span></td><td>{d.description}</td></tr>)}
      </tbody></table></div></div>}
      <div className="card mt"><h2>Implemented vs planned</h2>
        <table><tbody>
          <tr><td>CSV upload, validation, UNSW-NB15 adapter, binary + family prediction, alerts, metrics with labels</td><td><span className="badge b-ok">implemented</span></td></tr>
          <tr><td>Analysis history (SQLite), alert filtering and details, dataset replay</td><td><span className="badge b-ok">implemented</span></td></tr>
          <tr><td>CICIDS2017 adapter, cross-dataset models and evaluation</td><td><span className="badge b-mute">planned</span></td></tr>
          <tr><td>Zeek adapter / live capture / SIEM integration</td><td><span className="badge b-mute">planned, not started</span></td></tr>
        </tbody></table></div>
    </>
  );
}
