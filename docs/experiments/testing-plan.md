# Testing plan

Framework: **pytest** (`tests/`). Run with `.\scripts\run_tests.ps1` or
`python -m pytest`. Tests that need the real UNSW-NB15 files are marked `integration` and are
skipped automatically when the files are absent. Unit tests use a small synthetic fixture
(`tests/conftest.py`) that only exercises code paths; no reported result comes from it.

## Scope and mapping

| Area | What is tested | Test file | Level |
|---|---|---|---|
| Individual components | schema (42/39 predictors), loader, replay source, alert model, JSONL sink, detector save/load, severity bands | `test_schema_and_data.py`, `test_pipeline_end_to_end.py` | unit |
| Data processing | all four pipelines fit/predict; unseen categories at inference; TTL ablation; early-stopping switch; predictor groups; corrected group folds (no group crosses, each row validated once, deterministic); overlap mask and duplicate counts on constructed data | `test_preprocessing_and_groups.py` | unit |
| Detection | threshold respects the FPR budget; recall maximal among admissible thresholds; monotone in budget; "no alert" choice; higher threshold → fewer alerts | `test_metrics_and_threshold.py`, `test_pipeline_end_to_end.py` | unit / property |
| Metrics | confusion counts, FPR/FNR/recall/precision against hand-computed values; majority baseline; NaN when a class is absent; macro F1 extremes; per-family recall | `test_metrics_and_threshold.py` | unit |
| End-to-end pipeline | CSV → alerts.jsonl → evaluation; alert ids equal flagged flows; alert counts equal TP+FP; unlabelled run | `test_pipeline_end_to_end.py` | integration (synthetic) |
| Error handling | missing file, empty file, header-only CSV, missing column, NaN/inf/text in numerics, bad batch size, missing/invalid model file, wrong-task detector, malformed input aborts without partial alerts, CLI exit code 2 | all | unit |
| Detection accuracy | audit counts equal the article; dataset sizes and class shares; the article's saved forest reproduces binary recall/precision/FPR/macro F1 and TP/FN/FP counts | `test_integration_real_data.py` | integration (real data) |

## Acceptance criteria

1. `python -m pytest` exits 0 (integration tests pass when data and `models/pretrained` exist).
2. The experiment's `article_comparison.csv` has **no `DIFFERENT` row**, or every difference is
   explained in `results/experiment-results.md` and `docs/defense/limitations.md`.
3. `python -m nids demo` produces valid JSON-Lines alerts.
4. A malformed input never produces partial alert output and never crashes with a stack trace in
   the CLI (exit code 2 with a readable message).

## Not tested (and why)

| Item | Reason |
|---|---|
| Live capture, flow export, SIEM ingestion | not implemented |
| Performance under load, memory limits | only measured once as throughput; no load test |
| Dependency / model-file supply-chain safety | joblib files are pickles; documented risk, not tested |
| Docker image | built and run only if the status in `docs/defense/final-checklist.md` says so |

## Test execution record

Latest verified run is recorded in `docs/defense/final-checklist.md` (command, counts, date).
