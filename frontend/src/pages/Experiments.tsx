import { api } from "../api";
import { ErrorBox, Loading } from "../components/ui";
import { num, pct, int } from "../format";
import { useAsync } from "../hooks";
import type { Row } from "../types";

const MODEL_NAMES: Record<string, string> = { majority: "Majority class", logistic_regression: "Logistic regression",
  random_forest: "Random forest (60 trees)", hist_gradient_boosting: "HistGradientBoosting" };
const f = (r: Row, k: string) => Number(r[k]);

export default function Experiments() {
  const e = useAsync(api.experiments, []);
  const d = e.data;
  const long = (exp: string, task: string, split: string) => {
    const by: Record<string, Record<string, number>> = {};
    for (const r of d?.model_comparison ?? []) {
      if (r.experiment === exp && r.task === task && r.split === split) (by[r.model] ??= {})[r.metric] = f(r, "value");
    }
    return by;
  };
  const test = long("original_protocol", "binary", "test");
  const val = long("original_protocol", "binary", "validation");
  const multi = long("original_protocol", "multiclass", "test");
  return (
    <>
      <h1>Experiments</h1>
      <p className="sub">Saved results of the experiment run by this repository. Nothing on this page is computed in the browser or typed in by hand.</p>
      {e.error && <ErrorBox error={e.error} retry={e.reload} />}
      {e.loading && !d && <Loading />}
      {d && !d.available && <div className="banner"><div>{d.message}</div></div>}
      {d?.available && (<>
        <div className="banner info"><div>{(d.scope ?? "").replaceAll("`", "")}<br />Generated {d.generated_utc} · Python {d.environment?.python} · scikit-learn {d.environment?.scikit_learn}.
          <b> Cross-dataset (UNSW-NB15 ↔ CICIDS2017) results do not exist yet</b>: CICIDS2017 is not part of the project so far.</div></div>

        <div className="card"><h2>Model comparison on the published UNSW-NB15 test set (selected on validation, default threshold)</h2>
          <div className="scroll"><table><thead><tr><th>Model</th><th className="num">Validation macro-F1</th><th className="num">Test macro-F1</th>
            <th className="num">Attack precision</th><th className="num">Attack recall</th><th className="num">False-positive rate</th></tr></thead><tbody>
            {Object.keys(test).map((m) => (<tr key={m}><td>{MODEL_NAMES[m] ?? m}</td><td className="num">{num(val[m]?.macro_f1)}</td>
              <td className="num">{num(test[m].macro_f1)}</td><td className="num">{pct(test[m].attack_precision)}</td>
              <td className="num">{pct(test[m].attack_recall)}</td><td className="num">{pct(test[m].false_positive_rate)}</td></tr>))}</tbody></table></div>
          <p className="sub" style={{ margin: "10px 0 0" }}>Ten-class (family) macro-F1 on the test set: {Object.keys(multi).map((m) => `${MODEL_NAMES[m] ?? m} ${num(multi[m].macro_f1)}`).join(" · ")}. Majority class is a reference floor.</p></div>

        <div className="card mt"><h2>Frozen false-positive budget (threshold chosen on validation, applied once to the test set)</h2>
          <div className="scroll"><table><thead><tr><th>Configuration</th><th>Split</th><th>Rule</th><th className="num">Threshold</th><th className="num">Recall</th>
            <th className="num">FPR</th><th className="num">Precision</th><th className="num">Macro-F1</th></tr></thead><tbody>
            {d.frozen_budget.filter((r) => r.split !== "test_without_train_matches_39").map((r, i) => (
              <tr key={i}><td>{r.config}</td><td>{r.split}</td><td>{r.rule}</td><td className="num mono">{num(f(r, "threshold"), 3)}</td>
                <td className="num">{pct(f(r, "attack_recall"))}</td><td className="num">{pct(f(r, "false_positive_rate"))}</td>
                <td className="num">{pct(f(r, "attack_precision"))}</td><td className="num">{num(f(r, "macro_f1"))}</td></tr>))}</tbody></table></div></div>

        <div className="card mt"><h2>Per-family recall: default threshold vs frozen budget (published test set, random forest, 42 features)</h2>
          <div className="scroll"><table><thead><tr><th>Family</th><th className="num">Flows</th><th className="num">Recall @ 0.5</th><th className="num">Recall @ frozen threshold</th></tr></thead><tbody>
            {d.family_recall.filter((r) => r.config === "random_forest_42" && r.rule === "default_0.5" && r.split === "published_test").map((r) => {
              const fr = d.family_recall.find((x) => x.config === r.config && x.split === r.split && x.family === r.family && x.rule === "validation_fpr_budget");
              return <tr key={r.family}><td>{r.family}</td><td className="num">{int(f(r, "support"))}</td><td className="num">{pct(f(r, "recall"))}</td><td className="num">{fr ? pct(f(fr, "recall")) : "–"}</td></tr>;
            })}</tbody></table></div></div>

        <div className="card mt"><h2>Preliminary article results vs this repository's re-run</h2>
          <p className="sub">Values reported in the article (kept separate from the new results above) against numbers recomputed by this code:
            <b> {d.article_comparison_summary?.match} of {d.article_comparison.length} compared values agree</b> within rounding.</p>
          <details><summary>Show all compared values</summary><div className="scroll"><table><thead><tr><th>Group</th><th>Item</th><th>Metric</th>
            <th className="num">Article</th><th className="num">This run</th><th>Status</th></tr></thead><tbody>
            {d.article_comparison.map((r, i) => (<tr key={i}><td>{r.group}</td><td>{r.item}</td><td>{r.metric}</td><td className="num">{r.article}</td>
              <td className="num">{num(f(r, "this_run"), 4)}</td><td>{r.status}</td></tr>))}</tbody></table></div></details></div>
      </>)}
    </>
  );
}
