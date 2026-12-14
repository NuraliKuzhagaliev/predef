# Metrics: what was chosen and why

The article's point is that a single benchmark score (accuracy) hides the trade-off between missed
attacks and false alerts. So the metrics are chosen to make that trade-off visible, and only those.

| Metric | Definition | Why it is here | Where |
|---|---|---|---|
| **Attack recall** (detection rate) | TP / (TP + FN) | how many attacks are found; FNR = 1 − recall | all binary results |
| **False-positive rate** | FP / (FP + TN) | share of normal flows that trigger an alert: the analyst's burden | all binary results; the budget is defined on it |
| **False-negative rate** | FN / (FN + TP) | missed attacks | binary results |
| **Precision** | TP / (TP + FP) | how trustworthy an alert is | binary results |
| **Macro F1** | unweighted mean of per-class F1 | not dominated by large classes; used for model selection (as in the article) | both tasks |
| **Confusion matrix** | TN/FP/FN/TP, or 10×10 | shows *which* errors | `results/confusion_matrix.png`, `figures/` |
| **Per-family recall** | detected / support for each true attack family | an average recall can hide a family that is lost (Fuzzers) | `family_recall.csv`, `family_recall_rf42.png` |
| ROC AUC, average precision | ranking quality of the attack score | threshold-independent view; show that the score separates classes even when the default rule is poor | binary results |
| Ten-class macro recall, weighted F1, accuracy | multiclass context | naming the family is harder than detecting an attack | ten-class table |

## Why not just accuracy

On the test file the majority baseline (always "attack") has recall 1.0000 and accuracy 0.5506; it
looks good on recall and is useless (FPR 1.0). Accuracy is also dominated by frequent classes (Generic,
Normal, Exploits) in the ten-class task. Reporting recall, FPR and precision together prevents that.

## Why false-positive rate and not "false-alarm count"

FPR conditions on normal traffic, so it does not change if attack prevalence changes; the count of
false alerts does. The article warns that a prevalence change alone is not a feature-distribution
change. Precision, which does depend on prevalence, is reported but labelled as such.

## Not used, and why

* *Accuracy as headline:* misleading under class imbalance and repeated vectors.
* *Calibration metrics (Brier, ECE):* scores are not claimed to be probabilities.
* *Confidence intervals / significance tests:* rows are not independent (repeated vectors, unknown
  sessions); the article claims none, so the project does not either.
* *Latency / memory:* only a one-time scoring-throughput measurement is reported; no load test.

## Reading the trade-off numbers

Recall 0.9794 with FPR 0.2259 means 8,358 of 37,000 normal flows are flagged. Moving to the frozen
threshold, FPR 0.0393 (1,453 flows) and precision rises to 0.9655, but recall falls to 0.8970
(4,667 missed attacks instead of 933), mostly Fuzzers.
