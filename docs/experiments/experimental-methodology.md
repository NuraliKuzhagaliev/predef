# Experimental methodology

Protocol of the diploma experiment. It re-implements, as a runnable pipeline, the evaluation
described in Section 4 of the source article (`docs/research/Article_Tabayev_Kuzhagaliev.pdf`).
All results are produced by `python -m nids experiment` and written to `results/`.

## Research question

> How well do supervised configurations detect attacks and assign traffic categories on the
> published UNSW-NB15 split, and how conditional is a validation-based model choice on the
> evaluation protocol?

Diploma-level sub-questions:

* **RQ1.** Does the implemented pipeline reproduce the article's reported scores?
* **RQ2.** How much do repeated predictor vectors overlap between training and test?
* **RQ3.** What does a fixed validation false-positive budget do to alert volume and to
  per-family detection when the detector runs end to end?

## Hypotheses

| | Hypothesis | Falsified if |
|---|---|---|
| H1 | The repository reproduces the article's original-protocol scores (Tables 2–3) and audit counts | any compared value differs by more than the stated tolerance (reported, not hidden) |
| H2 | A non-trivial share of test flows has a predictor vector that also occurs in training (article: 8,541) | the share is ≈ 0 |
| H3 | A 1 % validation FPR budget lowers test FPR substantially below the default-threshold FPR but loses recall, unevenly across families (article: Fuzzers most affected) | FPR does not fall, or recall loss is uniform |
| H4 | Model preference depends on the protocol (random forest chosen by the original validation rule; boosting best on test macro F1) | the same model wins every comparison |

These are expectations taken from the article's findings; the experiment tests them again, it
does not assume them.

## Experimental setup

| Item | Setting |
|---|---|
| Hardware / OS | whichever machine runs it; recorded in `results/metrics.json` (Python, OS, library versions) |
| Libraries | scikit-learn 1.7.0, pandas 2.3.0, numpy 2.3.0 (pinned) |
| Randomness | seed 42 everywhere (`config/config.toml`) |
| Models | majority baseline, logistic regression, random forest (60 trees), histogram gradient boosting; fixed hyperparameters, no tuning |
| Predictors | 42 UNSW-NB15 predictors (39 numeric, 3 categorical: `proto`, `service`, `state`); 39 without `sttl`, `dttl`, `ct_state_ttl` |
| Tasks | binary (`label`) and ten-class (`attack_cat`, includes Normal) |

## Dataset

Published UNSW-NB15 training/testing partition (UNSW Canberra): 175,341 training and 82,332 test
flow records, 45 columns (`id`, 42 predictors, `label`, `attack_cat`). Nine attack families plus
Normal. Attack share 68.06 % (train) and 55.06 % (test). SHA-256 of both files is stored in
`results/metrics.json` next to each run. The files are **not redistributed** in git (academic-use
licence of the provider); place them in `datasets/unsw-nb15/`.

## Event and attack scenarios

No traffic is generated. The "events" are the recorded flows of the benchmark; each carries a
ground-truth category. Scenarios therefore are the dataset's nine attack families, replayed in
file order: Analysis, Backdoor, DoS, Exploits, Fuzzers, Generic, Reconnaissance, Shellcode, Worms,
mixed with 37,000 Normal flows in the test file. Generating new attacks is out of scope
(see limitations).

## Procedure

| Step | Action | Code |
|---|---|---|
| 1 | Load and validate both files (columns, no missing values, label domain, same categories) | `nids.data.loader` |
| 2 | **Audit**: repeated rows under three equality definitions, label conflicts, test rows whose predictor vector occurs in training | `nids.data.audit` |
| 3 | **Original protocol** per task: stratified 80/20 split of the training file (seed 42); fit the four configurations; choose by validation macro F1 (tie-break: attack/macro recall); refit all on the full training file; score the test file once at the default rule | `nids.training` |
| 4 | **Frozen budget**: group rows by identical 39-predictor vectors; `StratifiedGroupKFold` (5 folds, corrected shuffling), fold 0, seed 42; fit random forest and boosting (fixed 120 iterations) with 42 and 39 predictors on the 140,272 fitting rows; choose the threshold maximising validation recall at FPR ≤ 1 %; freeze it; score the test file | `nids.experiment`, `nids.detection.threshold` |
| 5 | **End-to-end pipeline**: replay the test file as flow events through collection → validation → detection → family naming → alert; once at the default threshold, once with the frozen 42-feature forest | `nids.pipeline` |
| 6 | Compare alerts with ground truth; compute metrics; save tables, confusion matrices, figures | `nids.evaluation` |
| 7 | Compare every reproducible number with the value printed in the article (`config/article_reference.json`) | `nids.experiment.compare_with_article` |

Controls and safeguards:

* all preprocessing is inside the `Pipeline`, fitted on fitting rows only;
* the test file is never used for model or threshold selection;
* group splits guarantee identical predictor vectors do not straddle fit/validation;
* input hashes and library versions are written with every run.

## Metrics

Defined in [`docs/defense/metrics-explanation.md`](../defense/metrics-explanation.md):
attack recall (detection rate), false-positive rate, false-negative rate, precision, macro F1,
confusion matrix, ROC AUC / average precision, per-family recall, and (ten-class) macro F1,
macro recall, weighted F1.

## Outputs

| File | Content |
|---|---|
| `results/metrics.json` | everything above, machine readable, with environment and hashes |
| `results/metrics.csv` | long-format table (experiment, task, model, split, rule, metric, value) |
| `results/experiment-results.md` | human-readable report generated from the data |
| `results/article_comparison.csv` | each compared value: article, this run, difference, status |
| `results/confusion_matrix.png` | end-to-end pipeline, frozen budget |
| `results/figures/` | other confusion matrices, model comparison, family recall |
| `results/alerts_*.jsonl` | alerts produced by the two pipeline runs |

## Threats to validity

Summarised from the article and the implementation; details in
[limitations](../defense/limitations.md): single cyber-range benchmark; repeated predictor vectors
(10.37 % of test rows match training); TTL predictors may encode generator artefacts; fixed untuned
baselines; one split seed in the budget experiment; throughput is measured on one machine.

## Reproduction commands

```powershell
.\scripts\setup.ps1          # venv + dependencies
.\scripts\run_experiment.ps1 # full experiment (several minutes)
.\scripts\run_tests.ps1
```
