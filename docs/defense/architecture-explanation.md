# Architecture: how to explain it (≈ 2 minutes)

Use the diagram from `docs/architecture/system-architecture.md` (or `diagrams/system-architecture.mmd`).

## One-sentence version

"The system takes recorded network-flow records, checks them against a fixed 42-column schema,
preprocesses them with a pipeline fitted only on training data, scores them with a random forest,
raises an alert when the score passes a threshold that was chosen on validation data, and then
compares the alerts with ground truth to measure missed attacks and false alarms."

## Walk through the diagram, left to right

1. **Data sources.** The published UNSW-NB15 training and testing files (175,341 and 82,332 flows)
   and a 100-row unlabelled sample. In a real network the source would be endpoints plus a flow
   exporter; I show that as a dashed box because it is *not* built.
2. **Collection.** `CsvFlowSource` replays the flows in batches. Replay makes experiments
   repeatable and lets me evaluate against labels.
3. **Processing.** First a schema gate: all 42 predictors must be present and finite, otherwise the
   run stops. Then the preprocessing pipeline: imputation, scaling or encoding. It lives inside the
   scikit-learn pipeline, so it can only be fitted on training rows.
4. **Detection.** A binary random forest gives an attack score. The decision rule is
   `score ≥ threshold`. Two thresholds are compared: the default 0.5, and a *frozen* threshold
   chosen on validation data so that false positives stay ≤ 1 %. Flagged flows also go to a
   ten-class random forest that names the likely attack family.
5. **Alerting.** Each flagged flow becomes one JSON line: id, time, score, threshold, severity,
   family. That file is the integration seam for a SIEM; the SIEM and dashboard are dashed boxes
   because they are future work.
6. **Evaluation.** Alerts are compared with the `label` and `attack_cat` columns: recall, false
   positive rate, precision, macro F1, per-family recall, confusion matrix. Results go to
   `results/`.
7. **Storage.** Models in `models/`, results in `results/`, input file hashes stored with every run.

## Why this architecture

* **It mirrors the article's protocol**, so the implementation can be checked against published
  numbers (it matches 55 of 55).
* **Few moving parts.** No database, queue or web service: the problem is evaluation quality, not
  throughput, and the article makes no operational claim.
* **Explicit boundaries.** Schema gate on input, threshold as data, evaluation separate from
  detection → each part can be tested alone (62 tests).

## What you must say honestly

Live capture, SIEM integration and an analyst dashboard are not implemented. The architecture shows
where they would attach (JSON Lines output and the flow-CSV input).
