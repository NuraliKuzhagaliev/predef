# Web prototype (React + FastAPI)

A local dashboard around the existing `nids` package. It analyses uploaded flow CSVs with the
saved scikit-learn pipeline, stores runs and alerts in SQLite, and shows them in an English,
dark-themed UI. **It is an offline/replay tool: there is no live capture, no Zeek input and no
SIEM integration.**

## Run

```powershell
# one-time: Python deps (see requirements.txt) and the saved models
.venv\Scripts\python.exe -m pip install -r requirements.txt
python -m nids experiment            # creates models/*.joblib (needs datasets/unsw-nb15/*.csv)

# frontend build (Node 20+)
cd frontend; npm install; npm run build; cd ..

# backend serves API and the built UI on http://127.0.0.1:8000
cd backend; ..\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir . --port 8000
```

Development with hot reload: run the backend as above and `npm run dev` in `frontend/`
(http://localhost:5173, `/api` is proxied to port 8000).

Settings (environment variables): `NIDS_WEB_DB`, `NIDS_WEB_BINARY_MODEL`, `NIDS_WEB_FAMILY_MODEL`,
`NIDS_RESULTS_DIR`, `NIDS_WEB_MAX_UPLOAD_MB` (default 100), `NIDS_WEB_MAX_ROWS` (default 500000).

## Layout

| Path | Role |
|---|---|
| `backend/app/adapters/` | one adapter per dataset format: required columns, validation, ground-truth columns, mapping into the model frame |
| `backend/app/analysis.py` | parse → validate → adapt → score → alerts → metrics; replay thread |
| `backend/app/store.py` | SQLite tables `runs`, `alerts` |
| `backend/app/model_service.py` | loads the saved detectors, exposes name/version/features |
| `backend/app/main.py` | FastAPI routes; serves `frontend/dist` if built |
| `frontend/src/pages/` | Dashboard, Analyze Data, Alerts, Alert Details, Experiments, About / Model |
| `src/nids/` | unchanged core: schema, pipelines, detector, metrics, experiment |

Models used: binary = `models/frozen_random_forest_42.joblib` (random forest, 42 features, threshold
0.8088 frozen on validation for a 1 % FPR budget); family = `models/multiclass_selected.joblib`
(applied to flagged flows only). Both contain the fitted preprocessing inside the Pipeline.

## API

| Route | Purpose |
|---|---|
| `GET /api/health` | status, whether the model loaded |
| `GET /api/datasets` | supported formats, required/context/label columns, status (`available`/`planned`) |
| `GET /api/model` | model names, versions (file hash), threshold, feature schema, limitations |
| `POST /api/validate` | file + `dataset_id` → validation report (no scoring) |
| `POST /api/analyze` | file + `dataset_id` → completed run (422 with a report on invalid input) |
| `POST /api/replay` | file or `use_sample=true`, `rows_per_second`, `batch_rows` → run that fills in the background |
| `POST /api/runs/{id}/cancel` | stop a replay |
| `GET /api/runs`, `GET /api/runs/{id}` | history; summary, metrics, validation report |
| `GET /api/runs/{id}/alerts` | filters `q`, `severity`, `family`, `truth`, `min_score`; `sort`, `desc`, `offset`, `limit` |
| `GET /api/runs/{id}/alerts/{alert_id}` | one alert with the uploaded input fields |
| `GET /api/experiments` | saved results of `python -m nids experiment` (read from `results/`) |

## Supported schema

Only **UNSW-NB15** (training/testing-set CSV layout, 42 predictors) is implemented. Optional columns:
`label` (0/1) and `attack_cat` enable evaluation; `srcip, sport, dstip, dsport, stime, ltime` are shown in
the alert table when present (the published CSVs have none of them). Empty, non-numeric or non-finite
values in numeric predictors are rejected, never imputed. Without a valid `label` column the file
is accepted for inference only and no metrics are shown.

## Implemented vs planned

| Feature | Status |
|---|---|
| CSV upload, validation, UNSW-NB15 adapter, binary + family prediction, SQLite history | implemented |
| Alerts table (search/filter/sort), alert details, prediction vs ground truth separated | implemented |
| Dashboard metrics from the file's own labels; Experiments page from saved results | implemented |
| Dataset replay (server-side, gradual, cancellable) | implemented, labelled as replay |
| CICIDS2017 adapter, shared-feature cross-dataset models and evaluation | **planned**: dataset is not in the project; the adapter is a placeholder that rejects uploads |
| CICIDS2018 | optional, not started |
| Zeek / live capture / SIEM | not implemented (adapter interface only) |

## Verification record

Run on 2026-12-18, Windows 11, Python 3.13.2, Node 22:

* `python -m pytest` → 62 passed (core); `python -m pytest backend/tests` → 13 passed (API, real saved models, no mocks).
* `npm run build` → TypeScript strict check and Vite build pass.
* Uploading the full UNSW-NB15 testing set through `/api/analyze` reproduced the saved experiment
  exactly (TN 35,547, FP 1,453, FN 4,667, TP 40,665; 42,118 alerts).
* Browser check (built UI at port 8000): upload → validate → analyse → dashboard, alerts table,
  alert details, replay with live progress, Experiments, About.

## Manual verification checklist

1. `/api/health` shows `model_loaded: true`; the sidebar says "Backend and model ready".
2. Analyze Data → choose `datasets/sample_flows_labelled.csv` → *Validate only* → "accepted", labels detected.
3. *Run analysis* → Dashboard shows alerts, metrics labelled "computed from this file's labels".
4. Upload a CSV with a column removed → rejected, the missing column is named.
5. Upload a file without `label`/`attack_cat` → accepted, banner says inference only, no metrics, no ground-truth column.
6. Choose CICIDS2017 → option marked "planned"; an upload is refused with a clear message.
7. Alerts → filter by severity / family / "Normal (false alarm)", search, sort by score; open an alert and check that
   *Model prediction* and *Ground truth* are separate panels.
8. Start replay with the bundled sample → banner "not live monitoring", progress bar, alerts appear; *Stop replay* works.
9. Experiments → numbers equal `results/metrics.csv` / `frozen_budget_metrics.csv`; cross-dataset section states it does not exist.

## Unresolved limitations

* CICIDS2017/2018 absent, so no cross-dataset result exists; "expanded thesis" results cannot be reported yet.
  The Experiments page only shows UNSW-NB15 results already produced by this repo.
* Family prediction is weak for rare protocols and families; very rare protocol values (for example `irtp`, `gre`)
  are flagged with score 1.0 and often labelled "Backdoor": a property of the UNSW-NB15 model, not a verified finding.
* Analysis is synchronous: a 82k-row file takes about 20 s (the request stays open). Replay is threaded.
* All alerts are stored (42k rows for the full test set); no retention policy, no authentication, single local user.
* Upload limits: 100 MB / 500k rows by default; the whole file is held in memory.
* Frontend has no automated tests; only the manual checklist above and type checking.
* Not tested: Linux/macOS, browsers other than the in-app Chromium pane, screen readers.
