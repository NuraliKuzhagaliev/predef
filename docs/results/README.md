# Results

**Results are generated after running the experiment** (`python -m nids experiment`, ~3–4 min).
Nothing in `results/` is written by hand.

| File | What it is |
|---|---|
| `results/experiment-results.md` | readable report: environment, hashes, audit, model tables, budget, per-family recall, pipeline, article comparison |
| `results/metrics.json` | all numbers + environment + settings + hashes |
| `results/metrics.csv` | long format (experiment, task, model, split, rule, metric, value) |
| `results/article_comparison.csv` | each compared number: article value, this run, difference, `match`/`DIFFERENT` |
| `results/frozen_budget_metrics.csv`, `family_recall.csv` | budget experiment, per-family recall |
| `results/original_{binary,multiclass}_{validation,test}.csv` | original-protocol tables |
| `results/confusion_matrix.png` | end-to-end pipeline, frozen-budget detector |
| `results/figures/` | other confusion matrices, model comparison, family recall |
| `results/alerts_*.jsonl` | alerts from the two pipeline runs (git-ignored, regenerated) |

## How to read them

* *Original protocol* results answer "which configuration does the validation rule pick, and how
  does it score on the published test file at the default decision rule".
* *Frozen budget* results show the effect of a fixed validation false-positive budget. The test
  file does not choose between configurations.
* *Pipeline* results are the same detectors replayed as flow events; the confusion matrix counts
  alerts, so TP+FP equals the number of alert lines.
* `article_comparison.csv`: a `DIFFERENT` row means this run disagrees with the article; it must be
  explained before the defense.

Throughput figures in the report are measured once on the machine that ran the experiment; they
are not a capacity claim.
