# Auditable ML Network Intrusion Detection on UNSW-NB15

Diploma project, School of Cybersecurity, Astana IT University — *Development and Evaluation of a
Network Intrusion Detection System Using Machine Learning*.
Authors: Abylay Tabayev, Nurali Kuzhagaliev. Supervisor: Indira Orman.

> **Results are generated after running the experiment.**
> Every number in `results/` is computed by `python -m nids experiment` from the data files; nothing
> is typed in by hand. The tables in this README are a snapshot of one verified run (see
> [Results](#results)); re-run the experiment to regenerate them.

## Abstract

The project turns the evaluation protocol of our research article
([`docs/research/Article_Tabayev_Kuzhagaliev.pdf`](docs/research/Article_Tabayev_Kuzhagaliev.pdf))
into a runnable, tested prototype: recorded network-flow records enter a pipeline that validates
them, applies a training-fitted preprocessing + random-forest detector, raises JSON alerts under
either the default decision rule or a validation-selected false-positive budget, and evaluates the
alerts against ground truth. The prototype reproduces **all 55 numbers** (exact counts; scores within the article's 4-decimal rounding) we compared against the
article (model scores, input-audit counts and frozen-threshold results) and shows the article's
central finding end to end: a 1 % validation false-positive budget cuts false alerts on normal
flows from 22.59 % to 3.93 % but lowers attack recall from 97.94 % to 89.70 % and detection of the
Fuzzers family from 85.09 % to 39.36 %. The system is an **offline benchmark prototype**, not a
deployable detector.

## Problem statement

A supervised traffic classifier is useful only if its missed attacks and false alerts are
acceptable in the monitoring context. High benchmark accuracy does not establish that. In
UNSW-NB15 the original validation rule picks a random forest that detects 97.94 % of attacks but
flags 22.59 % of normal records; ten-class macro F1 is only 0.4832; and 10.37 % of the test flows
have a predictor vector that also occurs in training. The practical question is how much a
conclusion depends on the evaluation protocol, and what an analyst loses when the alert volume is
cut.

## Research background

This repository is the *implementation* part of the diploma project; the article is its scientific
basis. The article audits supervised UNSW-NB15 pipelines (logistic regression, random forest,
histogram gradient boosting, majority baseline; 42 predictors) and reports: original selection
results, an input audit of repeated predictor vectors, corrected group-stratified validation, a
TTL-feature ablation, and frozen operating points under a 1 % validation FPR budget. It claims no
new algorithm and no performance on independent traffic. The code here implements those
procedures as reusable modules, adds the missing system layers (collection, alerting, end-to-end
pipeline) and tests them. Mapping: [`docs/methodology/article-to-implementation.md`](docs/methodology/article-to-implementation.md).

## Objectives

1. Provide a reproducible implementation of the article's protocol (audit, model selection,
   grouped splits, frozen thresholds).
2. Build a working prototype of the detection path *event → preprocessing → detection → alert → evaluation*.
3. Verify it with automated tests, including reproduction of the article's numbers.
4. Report trade-offs (recall vs. false alerts, per-family coverage) with honest limits.

## System architecture

Dashed boxes are **not implemented** (live capture, SIEM, dashboard). Four diagrams (system, data
flow, detection pipeline, deployment) are in [`docs/architecture/`](docs/architecture/), sources
in [`diagrams/`](diagrams/) together with rendered PNG/SVG images for slides.

![System architecture](diagrams/system-architecture.png)

Repository map (GitDiagram): https://gitdiagram.com/NuraliKuzhagaliev/predef

```mermaid
flowchart LR
    DS[("UNSW-NB15 CSV /<br/>sample flows")] --> RP["Collection<br/>CsvFlowSource (replay)"]
    EP[["Endpoints + flow exporter"]] -.-> RP
    RP --> SV["Validation<br/>42-predictor schema"]
    SV --> PP["Preprocessing pipeline<br/>(fitted on training only)"]
    PP --> BIN["Detector<br/>random forest score"]
    TH["Frozen threshold<br/>validation FPR budget"] --> BIN
    BIN -->|"score >= threshold"| FAM["Family classifier"]
    BIN --> AL["Alert + severity"]
    FAM --> AL
    AL --> JL[("alerts.jsonl")]
    JL -.-> SIEM[["SIEM / analyst dashboard"]]
    JL --> EV["Evaluation<br/>recall, FPR, precision, F1,<br/>per-family recall"]
    GT[("ground truth")] --> EV
    EV --> RS[("results/")]
    classDef future stroke-dasharray: 5 5,fill:#f6f6f6,color:#666;
    class EP,SIEM future;
```

## Technology stack

Python 3.11+ (verified on 3.13.2), scikit-learn 1.7.0, pandas 2.3.0, NumPy 2.3.0, SciPy 1.16.0,
joblib 1.5.1, matplotlib; pytest; Docker (optional). Choices follow the article: the same library
versions are pinned so its serialised models load unchanged. No SIEM product is used or claimed.

## Project structure

```
.
├── README.md
├── pyproject.toml / requirements*.txt     pinned dependencies, `nids` entry point
├── config/
│   ├── config.toml                        seeds, split size, FPR budget, alert severity
│   └── article_reference.json             numbers printed in the article (for comparison only)
├── src/nids/
│   ├── schema.py                          the 42 predictors, validation
│   ├── data/            loader.py, audit.py         load files; repeated rows & train/test overlap
│   ├── preprocessing/   pipelines.py, groups.py     4 model pipelines; corrected grouped folds
│   ├── collection/      replay.py                   batch replay of flow records
│   ├── detection/       detector.py, threshold.py, alerts.py
│   ├── pipeline.py                        event -> detection -> alert -> result table
│   ├── training.py                        original model-selection protocol
│   ├── evaluation/      metrics.py, plots.py
│   ├── experiment.py                      full experiment + results writer + article comparison
│   └── cli.py                             `python -m nids ...`
├── tests/                                 pytest suite (62 tests)
├── docs/
│   ├── architecture/    system-architecture, data-flow, detection-pipeline, deployment
│   ├── methodology/     article-to-implementation.md
│   ├── experiments/     experimental-methodology.md, testing-plan.md
│   ├── results/         how results are produced and read
│   ├── defense/         explanations, Q&A, slide content, checklist, remaining work
│   └── research/        the source article (PDF) and its two key figures
├── diagrams/                              Mermaid sources (.mmd)
├── datasets/                              sample flows; UNSW-NB15 CSVs go in unsw-nb15/ (git-ignored)
├── models/                                *.joblib (git-ignored); pretrained/ = article models
├── results/                               generated by the experiment
├── scripts/                               setup / demo / experiment / tests (PowerShell, sh)
├── docker/ + docker-compose.yml
└── legacy/                                original scripts of the article's prototype (kept unchanged)
```

## Prototype

Flow records → validation → detector → alerts → (optional) ground-truth evaluation.

```powershell
.\scripts\run_prototype.ps1          # = python -m nids demo
python -m nids detect --input flows.csv --binary-model models\frozen_random_forest_42.joblib `
                      --family-model models\multiclass_selected.joblib --alerts results\my_alerts.jsonl
```

The frozen model and alert files are created by the experiment (they are git-ignored), so run
`python -m nids experiment` once before using `models\frozen_*.joblib`.

`demo` scores the 100-row `datasets/sample_flows.csv` with the article's saved forests and writes
`results/alerts_demo.jsonl`. One alert line looks like:

```json
{"alert_id": "e04c64de6f6048b5a866df47fdbac3b1", "timestamp": "2026-12-14T19:56:07.367+00:00",
 "flow_id": 2, "score": 0.9886, "threshold": 0.5, "severity": "high",
 "detector": "nids-prototype:Random forest", "predicted_family": "Analysis",
 "family_confidence": 0.3203, "ground_truth": null}
```

Input must contain the 42 UNSW-NB15 predictors; raw packet captures need flow-feature extraction
first (not provided).

## Implementation

* **Schema first** (`schema.py`): one source of truth for the 42 predictors; wrong or incomplete
  input is rejected before any prediction.
* **Leak-free preprocessing** (`preprocessing/pipelines.py`): imputation, scaling and encoding live
  inside scikit-learn pipelines and are fitted on fitting rows only.
* **Corrected grouped validation** (`preprocessing/groups.py`): works around the
  scikit-learn 1.7.0 `StratifiedGroupKFold(shuffle=True)` defect without patching the library.
* **Operating point** (`detection/threshold.py`): maximum recall subject to validation FPR ≤ budget,
  frozen before test scoring.
* **Detector bundle** (`detection/detector.py`): estimator + feature list + threshold; compatible
  with the article's own `.joblib` files.
* **Pipeline** (`pipeline.py`): per-batch scoring, family naming for flagged flows, JSONL alerts,
  stage timings.

## Experimental methodology

Full text: [`docs/experiments/experimental-methodology.md`](docs/experiments/experimental-methodology.md).
Research question, hypotheses H1–H4, setup, scenarios (the nine UNSW-NB15 attack families + Normal),
procedure, outputs and threats to validity. Steps: load/validate → input audit → original
protocol (80/20, seed 42, four models, two tasks) → frozen 1 % FPR budget on 39-predictor groups →
end-to-end replay of the test file → metrics → comparison with the article.

## Testing

```powershell
.\scripts\run_tests.ps1             # python -m pytest
```

62 tests: components, preprocessing, metrics against hand-computed values, threshold properties,
end-to-end alerts vs. ground truth, error handling, and (with data present) reproduction of the
article's audit counts and saved-model scores. Plan: [`docs/experiments/testing-plan.md`](docs/experiments/testing-plan.md).

## Evaluation metrics

Attack recall (detection rate), false-positive rate, false-negative rate, precision, macro F1,
confusion matrix, ROC AUC / average precision, per-family recall; ten-class macro F1, macro recall,
weighted F1. Why these and not only accuracy: [`docs/defense/metrics-explanation.md`](docs/defense/metrics-explanation.md).

## Results

Snapshot of the verified run (`results/experiment-results.md`, `results/metrics.json`;
scikit-learn 1.7.0, Python 3.13.2, Windows 11, seed 42). **Results are generated after running the experiment.**

| Binary test (published file) | Macro F1 | Precision | Recall | FPR |
|---|---|---|---|---|
| Majority baseline | 0.3551 | 0.5506 | 1.0000 | 1.0000 |
| Logistic regression | 0.8292 | 0.8020 | 0.9306 | 0.2814 |
| **Random forest** (selected by validation) | 0.8829 | 0.8416 | 0.9794 | 0.2259 |
| Histogram gradient boosting | 0.9079 | 0.8811 | 0.9673 | 0.1599 |

| End-to-end pipeline, random forest (42 predictors) | Alerts | Recall | FPR | Precision |
|---|---|---|---|---|
| default threshold 0.5 | 52,757 | 0.9794 | 0.2259 | 0.8416 |
| frozen 1 % validation-FPR budget (t = 0.8088) | 42,118 | 0.8970 | 0.0393 | 0.9655 |

Fuzzers recall: 0.8509 → 0.3936 under the budget. Ten-class macro F1 (random forest): 0.4832.
Input audit: 8,541 of 82,332 test flows (10.37 %) share a predictor vector with training.
Comparison with the article: **55 / 55 values match** (`results/article_comparison.csv`).
Confusion matrix: `results/confusion_matrix.png`; more figures in `results/figures/`.

These are within-benchmark results on one cyber-range dataset. They are not evidence of performance
on other networks.

## Reproducibility

```powershell
git clone <repo> ; cd <repo>
.\scripts\setup.ps1                  # venv + pinned dependencies
# copy the two UNSW-NB15 CSV files to datasets\unsw-nb15\   (see datasets\unsw-nb15\README.md)
.\scripts\run_tests.ps1              # tests
.\scripts\run_prototype.ps1          # prototype demo (needs models\pretrained)
.\scripts\run_experiment.ps1         # full experiment, ~3-4 min on a laptop CPU
```

Seeds, library versions, OS and the SHA-256 of both input files are written into
`results/metrics.json`. Configuration: `config/config.toml`, paths: `.env.example`.
Docker: `docker compose run --rm nids experiment` (image definition in `docker/`; see
[`docs/defense/final-checklist.md`](docs/defense/final-checklist.md) for whether it was built and run).
The dataset and `*.joblib` models are not stored in git (licence / size); the experiment re-creates
the models.

## Limitations

Single synthetic cyber-range benchmark; repeated predictor vectors; possible TTL artefacts; fixed,
untuned baselines; one split seed for the budget experiment; scores are not calibrated; no live
capture, no SIEM integration, no analyst dashboard, no independent-traffic validation. Full list:
[`docs/defense/limitations.md`](docs/defense/limitations.md).

## Future work

Independent labelled traffic and a second dataset; compatible online flow extraction; streaming
ingest with latency/memory measurement; SIEM shipper for `alerts.jsonl`; analyst view; calibration;
robustness checks. Details and status: [`docs/defense/remaining-work.md`](docs/defense/remaining-work.md).

## Conclusion

The repository provides a verified, reproducible implementation of the article's protocol and a
working offline prototype of the detection path. It reproduces the article's numbers (counts exactly, scores to printed precision) and
makes the alert-volume vs. missed-family trade-off observable end to end. It does not claim a
deployable intrusion detection system.

## References

1. Tabayev A., Kuzhagaliev N., Orman I. *An Empirical Audit of Supervised Network Intrusion Detection and Attack Classification.* Astana IT University (this project's source article, `docs/research/`).
2. Moustafa N., Slay J. UNSW-NB15: a comprehensive data set for network intrusion detection systems. MilCIS 2015. https://doi.org/10.1109/milcis.2015.7348942
3. UNSW Canberra. The UNSW-NB15 dataset. https://research.unsw.edu.au/projects/unsw-nb15-dataset
4. Arp D. et al. Dos and don'ts of machine learning in computer security. USENIX Security 2022. https://www.usenix.org/conference/usenixsecurity22/presentation/arp
5. Cantone M., Marrocco C., Bria A. Machine learning in network intrusion detection: a cross-dataset generalization study. IEEE Access 12, 2024. https://doi.org/10.1109/access.2024.3472907
6. Sarhan M., Layeghy S., Moustafa N., Portmann M. NetFlow datasets for machine learning-based NIDS. 2021. https://doi.org/10.1007/978-3-030-72802-1_9
7. scikit-learn 1.7 documentation: Pipeline, RandomForestClassifier, HistGradientBoostingClassifier, StratifiedGroupKFold. https://scikit-learn.org/1.7/
8. scikit-learn PR 32540, *Fix stratification in StratifiedGroupKFold when shuffle=True.* https://github.com/scikit-learn/scikit-learn/pull/32540

The full reference list (23 items) is in the article.

## Web prototype

A React + FastAPI dashboard (CSV upload, validation, alerts, replay, experiment results) is described in
[`docs/web-prototype.md`](docs/web-prototype.md): run instructions, API, supported schema, implemented vs planned
features, verification record, manual checklist and unresolved limitations. It supports UNSW-NB15 only;
CICIDS2017 is planned, not implemented.
