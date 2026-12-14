# Deployment architecture

The verified deployment is a **single workstation or container** running the Python package.
The target production context is shown only to explain where the prototype would be placed;
those parts are **not built or tested**.

```mermaid
flowchart TB
    subgraph NET["Monitored network (target context, NOT implemented)"]
        H1["Hosts / endpoints"] --> SW["Switch / TAP"] --> FE["Flow exporter<br/>(must emit the 42 UNSW-NB15 predictors)"]
    end

    subgraph HOST["Analysis host: Python tested; Docker written, not built"]
        direction TB
        subgraph PY["Python 3.11+ virtualenv (Docker: not built)"]
            CLI["python -m nids<br/>detect | demo | audit | experiment"]
            LIB["package nids<br/>collection, preprocessing,<br/>detection, evaluation"]
        end
        FS1[("datasets/<br/>UNSW-NB15 CSVs (not in git)")]
        FS2[("models/<br/>*.joblib (not in git)")]
        FS3[("results/<br/>metrics, figures, alerts.jsonl")]
        CLI --> LIB
        FS1 --> LIB
        LIB <--> FS2
        LIB --> FS3
    end

    subgraph SOC["Security operations (NOT implemented)"]
        SH["Log shipper / SIEM"] --> DB["Analyst dashboard"]
    end

    FE -.->|"flow CSV (future)"| FS1
    FS3 -.->|"alerts.jsonl (future)"| SH
```

## Runtime view

| Item | Value |
|---|---|
| Language / runtime | Python 3.11+ (tested only on 3.13.2, Windows 11; CI/Docker use 3.12, unverified) |
| Key libraries | scikit-learn 1.7.0, pandas 2.3.0, numpy 2.3.0, scipy 1.16.0, joblib 1.5.1 |
| Model files | joblib pickles; `models/` is git-ignored. **Load only model files you trained or trust**: unpickling executes code |
| Persistence | plain files; no database |
| Configuration | `config/config.toml`; paths via environment variables (`.env.example`) |
| Container | `docker/Dockerfile`, `docker-compose.yml` (data and results mounted as volumes) |

Pinned versions matter: models serialised with scikit-learn 1.7.0 should be loaded with the same
version.

## What would be needed for a live deployment

1. A flow exporter producing exactly the 42 UNSW-NB15 predictors with identical definitions,
   units and aggregation windows (article, Section 2).
2. A streaming or micro-batch ingest in place of `CsvFlowSource`; measured latency and memory.
3. A shipper from `alerts.jsonl` to a SIEM and an analyst workflow.
4. An independent labelled capture to validate transfer (the article claims none).

See [remaining work](../defense/remaining-work.md).


## Rendered images

![deployment](../../diagrams/deployment.png)

SVG and Mermaid sources: `diagrams/`.
