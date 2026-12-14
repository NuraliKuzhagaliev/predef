# Data flow

Two flows exist: the **training flow** (build and freeze a detector) and the **detection
flow** (score flow records, raise alerts, evaluate).

## Training and operating-point flow

```mermaid
flowchart TD
    A[("UNSW_NB15_training-set.csv<br/>175,341 flows")] --> B["Drop id, label, attack_cat<br/>-> 42 predictors"]
    B --> C{"Split"}
    C -->|"original protocol:<br/>stratified 80/20, seed 42"| D["Fit 4 configurations<br/>on 80 %"]
    D --> E["Validation macro F1<br/>select best per task"]
    E --> F["Refit selected on full training file"]
    F --> G[("models/binary_selected.joblib<br/>models/multiclass_selected.joblib")]
    C -->|"budget protocol:<br/>StratifiedGroupKFold on 39-predictor groups,<br/>fold 0, seed 42"| H["Fit on 140,272 rows"]
    H --> I["Score 35,069 validation rows"]
    I --> J["Threshold: max recall<br/>s.t. validation FPR <= 1 %"]
    J --> K[("models/frozen_*.joblib<br/>(estimator + threshold)")]
```

## Detection flow (prototype)

```mermaid
flowchart LR
    S[("Flow CSV")] -->|"batches of 5,000"| V["validate_features<br/>42 columns, finite numerics"]
    V -->|"SchemaError"| X["abort: no partial alerts"]
    V --> P["Pipeline.predict_proba<br/>(imputer, encoder, classifier)"]
    P --> SC["attack score"]
    SC --> D{"score >= threshold?"}
    D -->|no| N["flow recorded as Normal"]
    D -->|yes| F["family classifier<br/>(flagged flows only)"]
    F --> A["Alert<br/>id, time, score, severity, family"]
    A --> J[("alerts.jsonl")]
    N --> R["per-flow result table"]
    A --> R
    R --> E["Compare with ground truth<br/>TP FP TN FN, recall, FPR, F1"]
    E --> O[("results/metrics.json<br/>confusion_matrix.png")]
```

## What each stage consumes and produces

| Stage | Input | Output | Failure handling |
|---|---|---|---|
| Collect | CSV path | batch of rows (+ synthetic `id` if absent) | missing/empty/unparsable file → explicit error |
| Validate | batch | same batch | missing column, empty cell, NaN/inf → `SchemaError`, run aborted |
| Preprocess + score | 42 predictors | attack score ∈ [0,1] | unseen category → handled by encoder (ignored / code −1) |
| Decide | score, threshold | 0/1 | – |
| Family | flagged flows | category, confidence | only for flows already flagged |
| Alert | flagged flow | JSON line | invalid number (NaN) refused by the serialiser |
| Evaluate | decisions + labels | metrics, confusion matrix | unlabelled run → explicit error |

Scores are **not calibrated probabilities** (article, Section 6).


## Rendered images

![data-flow](../../diagrams/data-flow.png)
![data-flow-2](../../diagrams/data-flow-2.png)

SVG and Mermaid sources: `diagrams/`.
