# Detection pipeline

`Log/Event → Preprocessing → Detection → Alert → Evaluation`

```mermaid
flowchart LR
    E["1. Event<br/>flow record with 42 predictors<br/>CsvFlowSource"] -->
    P["2. Preprocessing<br/>validate schema; training-fitted<br/>imputation, scaling / encoding"] -->
    D["3. Detection<br/>Random forest attack score<br/>decision: score >= threshold"] -->
    A["4. Alert<br/>family label for flagged flows<br/>severity, JSON line"] -->
    V["5. Evaluation<br/>compare with label / attack_cat<br/>metrics + figures"]
```

## Stage details

1. **Event.** `CsvFlowSource` reads recorded flow records in batches. The published files carry
   `label` and `attack_cat`; the sample file does not (then no evaluation is possible).
2. **Preprocessing.** Inside the scikit-learn `Pipeline` of the saved model: median imputation
   of numerics, mode imputation of categoricals (no missing cell occurs in the data), then
   one-hot encoding (random forest / logistic regression) or ordinal coding declared
   categorical (boosting). Standardisation only for logistic regression.
3. **Detection.** Random forest, 60 trees, `min_samples_leaf=2`, `max_features=sqrt`,
   `class_weight=balanced_subsample`, seed 42. The attack score is the forest's mean
   attack-class probability. Two decision rules are evaluated:
   * *default* — `score >= 0.5`;
   * *frozen budget* — `score >= t`, where `t` maximises validation recall subject to
     validation FPR ≤ 1 % (selected once, never refitted).
4. **Alert.** For each flagged flow: UUID, UTC timestamp, flow id, score, threshold, severity,
   detector name, predicted traffic category and its probability. Severity is a heuristic of this
   prototype (`high` if score ≥ 0.95, otherwise `medium`); it is not a research result.
   Because the 10-class model also has a `Normal` class, a flagged flow can receive the
   family `Normal`; that is reported as is (it signals disagreement between the two models).
5. **Evaluation.** When ground truth is present: confusion counts, detection rate (attack
   recall), FPR, FNR, precision, macro F1, ROC AUC, average precision, and recall per true
   attack family. The family label is used only for scoring, never given to the detector.

## Two operating points compared

| Rule | Purpose | Trade-off shown |
|---|---|---|
| default 0.5 | historical protocol of the article | high recall, many false alerts |
| validation FPR budget | alert-burden scenario | fewer false alerts, lost recall for some families (Fuzzers) |

The numbers for both come from `results/experiment-results.md` after running the experiment.


## Rendered images

![detection-pipeline](../../diagrams/detection-pipeline.png)

SVG and Mermaid sources: `diagrams/`.
