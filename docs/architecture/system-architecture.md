# System architecture

The system is an **offline, auditable ML intrusion-detection prototype** for flow records
in the UNSW-NB15 representation (42 predictors). It turns the article's evaluation protocol
into a runnable pipeline: *flow event → validation → preprocessing → detection → alert →
evaluation*.

Solid boxes are implemented and tested in this repository. **Dashed boxes are deliberately
not implemented** (live capture, SIEM, analyst dashboard); they mark where the prototype
would connect to a production environment. See [limitations](../defense/limitations.md).

```mermaid
flowchart LR
    subgraph SRC["Data sources"]
        DS1[("UNSW-NB15<br/>training / testing CSV<br/>datasets/unsw-nb15")]
        DS2[("sample_flows.csv<br/>100 unlabelled flows")]
        EP[["Endpoints / network sensors<br/>+ flow exporter"]]
    end

    subgraph COL["Collection"]
        RP["CsvFlowSource<br/>collection/replay.py<br/>batch replay"]
    end

    subgraph PROC["Data processing"]
        SV["Schema validation<br/>schema.py"]
        PP["Preprocessing pipeline<br/>impute / scale / encode<br/>preprocessing/pipelines.py"]
    end

    subgraph DET["Detection / ML"]
        BIN["Binary detector<br/>Random forest (60 trees)<br/>detection/detector.py"]
        TH["Frozen threshold<br/>FPR budget 1 %<br/>detection/threshold.py"]
        FAM["Family classifier<br/>10-class Random forest"]
    end

    subgraph ALR["Alerting"]
        AL["Alert + severity<br/>detection/alerts.py"]
        JL[("alerts.jsonl")]
    end

    subgraph EVAL["Evaluation"]
        EV["Metrics: recall, FPR, precision,<br/>macro F1, per-family recall<br/>evaluation/metrics.py"]
        GT[("Ground truth<br/>label, attack_cat")]
    end

    subgraph STO["Storage"]
        MD[("models/*.joblib")]
        RS[("results/<br/>metrics.json, csv, png, md")]
    end

    SIEM[["SIEM / log shipper"]]
    AN[["Analyst dashboard"]]

    DS1 --> RP
    DS2 --> RP
    EP -.-> RP
    RP --> SV --> PP --> BIN
    TH --> BIN
    BIN -->|score >= threshold| FAM
    BIN --> AL
    FAM --> AL
    AL --> JL
    JL -.-> SIEM -.-> AN
    JL --> EV
    GT --> EV
    EV --> RS
    BIN --- MD
    FAM --- MD

    classDef future stroke-dasharray: 5 5,fill:#f6f6f6,color:#666;
    class EP,SIEM,AN future;
```

## Components and where they live

| Layer | Component | Module | Status |
|---|---|---|---|
| Data source | Published UNSW-NB15 train/test CSV | `datasets/unsw-nb15/` (not in git) | implemented |
| Data source | 100-row unlabelled sample | `datasets/sample_flows.csv` | implemented |
| Data source | Endpoints / live flow exporter | – | **not implemented** |
| Collection | Batch replay of recorded flows | `nids.collection.replay` | implemented |
| Processing | Schema validation (42 predictors, finite numerics) | `nids.schema` | implemented |
| Processing | Training-only imputation + scaling / one-hot / ordinal coding | `nids.preprocessing.pipelines` | implemented |
| Processing | Input audit: repeated rows, train/test overlap | `nids.data.audit` | implemented |
| Detection | Binary detector, family classifier | `nids.detection.detector`, `nids.training` | implemented |
| Detection | Validation-constrained threshold | `nids.detection.threshold` | implemented |
| Alerting | Alert record, severity, JSON-Lines sink | `nids.detection.alerts` | implemented |
| SIEM | Log shipping, correlation, case management | – | **not implemented** |
| Analyst | Dashboard | – | **not implemented** (analyst reads JSONL and `results/`) |
| Storage | Models, results, hashes | `models/`, `results/` | implemented |
| Evaluation | Metrics, plots, article comparison | `nids.evaluation`, `nids.experiment` | implemented |

## Design decisions

* **Offline replay instead of live capture.** The article explicitly limits its claims to an
  offline comparison on one benchmark. A replay source makes every run reproducible and
  allows ground-truth evaluation.
* **One schema, one place.** All components use `nids.schema.FEATURES`; a model that does not
  receive exactly these columns is rejected before prediction.
* **Detector bundle = pipeline + feature list + threshold.** Preprocessing is inside the
  scikit-learn `Pipeline`, so it cannot be fitted on test data and cannot be forgotten at
  inference. The bundle format equals the article's, so the article's own models load unchanged.
* **Threshold is data, not code.** The operating point is chosen on validation data only and
  frozen before test scoring (article, Section 4.4).
* **JSON Lines as the integration seam.** One alert per line is the simplest format a log
  shipper can tail; no SIEM-specific behaviour is claimed.


## Rendered images

![system-architecture](../../diagrams/system-architecture.png)

SVG and Mermaid sources: `diagrams/`.
