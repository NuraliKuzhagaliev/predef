# From the article to the implementation

How each part of the article (`docs/research/Article_Tabayev_Kuzhagaliev.pdf`) maps to code, and
the pipeline *Research → Problem → Solution → Architecture → Implementation → Prototype →
Experiment → Testing → Metrics → Results → Conclusion*.

```mermaid
flowchart LR
    R["Article<br/>empirical audit of supervised NIDS"] --> P["Problem<br/>benchmark score hides false alerts,<br/>overlap, family losses"]
    P --> S["Solution<br/>auditable pipeline + frozen<br/>validation-FPR operating point"]
    S --> A["Architecture<br/>collection -> validation -> detection<br/>-> alert -> evaluation"]
    A --> I["Implementation<br/>package nids"]
    I --> PR["Prototype<br/>python -m nids demo / detect"]
    PR --> E["Experiment<br/>python -m nids experiment"]
    E --> T["Testing<br/>pytest (62 tests)"]
    T --> M["Metrics<br/>recall, FPR, precision, F1, per-family"]
    M --> RS["Results<br/>results/ (55/55 article values reproduced)"]
    RS --> C["Conclusion<br/>trade-off visible; no deployment claim"]
```

## Section-by-section mapping

| Article | Content | Implementation | Evidence |
|---|---|---|---|
| 4.1 | data, 42 predictors, targets, class counts | `nids.schema`, `nids.data.loader` | `tests/test_integration_real_data.py` (sizes, shares) |
| 4.2 | pipelines and fixed hyperparameters | `nids.preprocessing.pipelines` | `tests/test_preprocessing_and_groups.py` |
| 4.3 | 80/20 split, seed 42, selection by validation macro F1, default rule, metrics | `nids.training`, `nids.evaluation.metrics` | `results/original_*_test.csv`, `article_comparison.csv` |
| 4.3 | collapse of ten-class output to Normal/Attack; family used only for scoring | `nids.evaluation.metrics.family_recall`, `nids.pipeline` | `results/family_recall.csv` |
| 4.4 | repeated predictor vectors, many-to-one merge against unique training vectors | `nids.data.audit` | audit table in `experiment-results.md` |
| 4.4 | `StratifiedGroupKFold` defect in 1.7.0 and permutation fix | `nids.preprocessing.groups` | group-fold tests |
| 4.4 | 39-predictor groups, fold 0, seed 42, 140,272 / 35,069 rows | `nids.experiment.experiment_frozen_budget` | `frozen_budget_metrics.csv` |
| 4.4 | threshold: max recall s.t. validation FPR ≤ 1 %, frozen | `nids.detection.threshold` | threshold tests |
| 5.1 | 67,601 / 26,387 / 74,301 / 28,386 repeated rows, 8,541 matches | `nids.data.audit` | exact equality asserted in tests |
| 5.2 | Tables 2–3 | `nids.training` | match 55/55 |
| 5.5 | Table 8–9, Fuzzers recall 85.09 → 39.36 % | `nids.experiment` | `experiment-results.md` |
| 6 | "implemented artifact accepts a CSV with the same predictor schema" | `nids.cli demo / detect`, `nids.pipeline` | prototype run + e2e tests |
| 6 | out of scope: packet capture, online features, throughput, independent traffic | not implemented | [limitations](../defense/limitations.md) |

## What this project adds beyond the article

| Addition | Why |
|---|---|
| Collection / replay source, schema gate | the article has a CSV predictor; a system needs an ingest boundary |
| Alert model and JSON-Lines sink | makes the "alert burden" concrete and integration-ready |
| End-to-end pipeline run with ground-truth evaluation | demonstrates the operating-point trade-off on the whole path |
| Automated reproduction check against the article | turns "we report X" into a failing test if the code drifts |
| Tests, Docker, scripts, documentation | engineering criteria of the diploma |

## What is *not* new

No new learning algorithm; no new dataset; no claim of state-of-the-art detection (as in the
article). The contribution is an auditable implementation and its verified behaviour.
