# Prototype: what is implemented and how it works

## What exists and runs

| Capability | Command | Verified by |
|---|---|---|
| Score flow records and write alerts | `python -m nids detect --input … --binary-model … [--family-model …]` | `tests/test_pipeline_end_to_end.py` |
| Quick demo on 100 unlabelled flows | `python -m nids demo` | run recorded in `final-checklist.md` |
| Input audit | `python -m nids audit` | exact article counts asserted in tests |
| Whole experiment | `python -m nids experiment` | results + 55/55 article comparison |

## How a run works (step by step)

1. `CsvFlowSource.load()` reads the CSV and runs `validate_features`: 42 columns present, numeric
   columns finite. If `id` is missing it is added (events need an identifier).
2. Rows go through the pipeline in batches of 5,000.
3. `Detector.attack_score()` returns the forest's attack-class probability for each flow. The
   estimator is a scikit-learn `Pipeline`, so imputation/encoding happen inside it.
4. `score >= threshold` gives the decision. The threshold is stored in the model bundle (frozen
   models) or passed on the command line.
5. For flagged flows only, the ten-class model returns a family and its probability.
6. An `Alert` is written for every flagged flow to `alerts.jsonl`; severity is `high` when the
   score ≥ 0.95, otherwise `medium` (a heuristic of the prototype, configurable).
7. If the CSV has `label`/`attack_cat`, `RunResult.evaluate()` returns TP/FP/TN/FN, recall, FPR,
   precision, F1 and per-family recall.

## Real output (from the verified run)

Replay of the 82,332-flow test file:

| Detector | Alerts | Recall | FPR | Precision |
|---|---|---|---|---|
| Random forest, default threshold 0.5 | 52,757 | 0.9794 | 0.2259 | 0.8416 |
| Random forest, frozen threshold 0.8088 (1 % validation FPR) | 42,118 | 0.8970 | 0.0393 | 0.9655 |

So the budget removes 10,639 alerts (about 20 %): 6,905 of them false alerts (false positives fall
from 8,358 to 1,453) and 3,734 true detections (missed attacks rise from 933 to 4,667).

## Design choices worth defending

* **Detector bundle** = pipeline + feature list + threshold, same format as the article's files.
* **Fail closed:** a malformed batch raises `SchemaError`; the CLI returns exit code 2 and no
  partial alert file is left behind (tested).
* **Family model only on flagged flows:** naming a family is a separate question from detecting an
  attack (article, Section 1/5.2). The ten-class model also has a `Normal` class, so a flagged flow may
  be named `Normal`; this is reported unchanged and shows model disagreement.
* **Scores are not probabilities:** no calibration was done; do not read 0.9 as "90 % likely attack".

## Limits of the prototype

Reads CSV files only; the sample file has no labels so it cannot be evaluated; throughput numbers
(tens of thousands of flows/s) are one-machine measurements for the scoring step, not an
end-to-end capacity claim; no live capture, SIEM, dashboard.
