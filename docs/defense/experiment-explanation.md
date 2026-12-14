# Experiment: how it is conducted and what it shows

## The question

How well do the supplied supervised models detect attacks and name their category on the published
UNSW-NB15 split, and how much does the "best model" and its alert burden depend on the evaluation
protocol? (Full protocol: `docs/experiments/experimental-methodology.md`.)

## The four parts

| Part | What is done | Why |
|---|---|---|
| **E2 Audit** | count repeated predictor vectors, label conflicts, and test rows whose vector also occurs in training | a held-out score means less if many test rows have a twin in training |
| **E1 Original protocol** | split training file 80/20 (seed 42), fit 4 models, pick by validation macro F1, refit on all training data, score test once | reproduces the historical selection |
| **E3 Frozen budget** | group identical 39-predictor vectors, `StratifiedGroupKFold` fold 0, fit on 140,272 rows, set the threshold on 35,069 validation rows for FPR ≤ 1 %, freeze, score test | asks "what if we limit false alarms?" without touching test data |
| **E4 Pipeline** | replay the test file as events through the whole system with both operating points | shows the trade-off on the full path, with alerts as the unit |

## Key safeguards (say these if asked about leakage)

* preprocessing fitted inside the pipeline on fitting rows only;
* the test file never selects a model or a threshold;
* grouped splits keep identical vectors on one side;
* file hashes and library versions recorded in `results/metrics.json`.

## What came out (verified run)

* Audit: 10.37 % of test flows (8,541) have a training twin; 26,387 test rows repeat an earlier
  row once `id` is ignored.
* Validation selects random forest in both tasks (validation macro F1 0.9507 binary, 0.5875 ten-class). On the test file
  boosting has the best binary macro F1 (0.9079 vs 0.8829) — model preference depends on protocol.
* Default threshold: recall 0.9794 but FPR 0.2259. Frozen budget: FPR 0.0393, recall 0.8970,
  Fuzzers recall 0.8509 → 0.3936.
* All 55 compared numbers equal the article's.

## How to rerun

```powershell
.\scripts\run_experiment.ps1     # writes results\
```
Then open `results/experiment-results.md`. If a row in `article_comparison.csv` says `DIFFERENT`,
investigate before presenting.

## What the experiment does not show

Performance on other networks, on new attack types, on live traffic; statistical significance (one
seed for the budget part; no confidence intervals — the article makes the same limit explicit).
