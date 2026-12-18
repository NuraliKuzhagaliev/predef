"""FastAPI application: routes for the NIDS dashboard."""

from __future__ import annotations

import csv
import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.adapters import AdapterError, get_adapter, list_adapters
from app.analysis import Analyzer, UploadError, clean_tree, parse_csv
from app.model_service import ModelService
from app.settings import Settings
from app.store import Store

VERSION = "0.1.0"

LIMITATIONS = [
    "Offline CSV analysis and dataset replay only: there is no live packet capture, no flow exporter "
    "and no SIEM integration.",
    "The model was trained on UNSW-NB15 (2015, synthetic testbed traffic). Performance on other "
    "networks or datasets is unknown until it is measured; it is expected to drop.",
    "Inputs must already be flow records with the 42 UNSW-NB15 predictors. Zeek/other exporters "
    "use different fields and are not accepted.",
    "Scores are not calibrated probabilities. The threshold keeps a 1 % false-positive budget on "
    "the validation split; the achieved rate on other data differs (see Experiments).",
    "Attack-family prediction is applied only to flagged flows, and rare families (Analysis, "
    "Backdoor, Shellcode, Worms) have low recall.",
    "TTL features (sttl, dttl, ct_state_ttl) strongly influence the model and are dataset-specific.",
    "CICIDS2017 / CICIDS2018 support is planned, not implemented.",
]


def _err(status: int, code: str, message: str, **extra) -> HTTPException:
    return HTTPException(status, {"code": code, "message": message, **extra})


async def _read_upload(file: UploadFile, settings: Settings) -> bytes:
    data = bytearray()
    while chunk := await file.read(1 << 20):
        data += chunk
        if len(data) > settings.max_upload_bytes:
            raise _err(413, "file_too_large",
                       f"The file exceeds the {settings.max_upload_bytes // (1024 * 1024)} MB limit.")
    return bytes(data)


def _prepare(analyzer: Analyzer, data: bytes, filename: str, dataset_id: str):
    try:
        adapter = get_adapter(dataset_id)
        frame = parse_csv(data, filename, analyzer.settings)
        return adapter, frame
    except UploadError as exc:
        raise _err(422, "invalid_file", str(exc)) from exc
    except AdapterError as exc:
        raise _err(422, "unsupported_dataset", str(exc)) from exc


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    state: dict = {}

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        store = Store(settings.db_path)
        try:
            models = ModelService.load(settings)
        except (FileNotFoundError, ValueError) as exc:
            state["model_error"] = str(exc)
            models = None
        state["store"] = store
        state["analyzer"] = Analyzer(store, models, settings) if models else None
        state["models"] = models
        yield

    app = FastAPI(title="NIDS web prototype", version=VERSION, lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                       allow_methods=["*"], allow_headers=["*"])

    def analyzer() -> Analyzer:
        if state.get("analyzer") is None:
            raise _err(503, "model_unavailable", "Saved model could not be loaded: "
                       + state.get("model_error", "unknown error")
                       + ". Run `python -m nids experiment` to create the model files.")
        return state["analyzer"]

    # ---- meta ---------------------------------------------------------------------
    @app.get("/api/health")
    def health():
        ok = state.get("models") is not None
        return {"status": "ok" if ok else "degraded", "version": VERSION, "model_loaded": ok,
                "model_error": state.get("model_error"), "database": str(settings.db_path.name)}

    @app.get("/api/datasets")
    def datasets():
        return [a.describe() for a in list_adapters()]

    @app.get("/api/model")
    def model():
        models = analyzer().models
        return {**models.info(), "limitations": LIMITATIONS, "app_version": VERSION}

    @app.get("/api/experiments")
    def experiments():
        return _load_experiments(settings.results_dir)

    # ---- analysis -----------------------------------------------------------------
    @app.post("/api/validate")
    async def validate(file: UploadFile = File(...), dataset_id: str = Form(...)):
        a = analyzer()
        adapter, frame = _prepare(a, await _read_upload(file, settings), file.filename or "", dataset_id)
        try:
            return a.validate(frame, adapter).to_dict()
        except AdapterError as exc:
            raise _err(422, "unsupported_dataset", str(exc)) from exc

    @app.post("/api/analyze")
    async def analyze(file: UploadFile = File(...), dataset_id: str = Form(...)):
        a = analyzer()
        adapter, frame = _prepare(a, await _read_upload(file, settings), file.filename or "", dataset_id)
        try:
            return a.analyze(frame, adapter, file.filename or "upload.csv")
        except AdapterError as exc:
            raise _err(422, "validation_failed", str(exc),
                       report=exc.report.to_dict() if exc.report else None) from exc

    @app.post("/api/replay")
    async def replay(file: UploadFile | None = File(None), dataset_id: str = Form(...),
                     rows_per_second: float = Form(50.0), batch_rows: int = Form(25),
                     use_sample: bool = Form(False)):
        a = analyzer()
        if not 1 <= rows_per_second <= 5000 or not 1 <= batch_rows <= 1000:
            raise _err(422, "bad_parameters", "rows_per_second must be 1-5000 and batch_rows 1-1000.")
        if use_sample:
            data, name = settings.sample_csv.read_bytes(), settings.sample_csv.name
        elif file is not None:
            data, name = await _read_upload(file, settings), file.filename or ""
        else:
            raise _err(422, "no_input", "Upload a CSV or set use_sample=true.")
        adapter, frame = _prepare(a, data, name, dataset_id)
        try:
            return a.start_replay(frame, adapter, name, rows_per_second, batch_rows)
        except AdapterError as exc:
            raise _err(422, "validation_failed", str(exc),
                       report=exc.report.to_dict() if exc.report else None) from exc

    @app.post("/api/runs/{run_id}/cancel")
    def cancel(run_id: str):
        if not analyzer().cancel(run_id):
            raise _err(404, "not_running", "No running replay with this id.")
        return {"cancelling": True}

    # ---- runs and alerts ----------------------------------------------------------
    @app.get("/api/runs")
    def runs(limit: int = Query(50, ge=1, le=200)):
        analyzer()
        return state["store"].list_runs(limit)

    @app.get("/api/runs/{run_id}")
    def run(run_id: str):
        analyzer()
        found = state["store"].get_run(run_id)
        if not found:
            raise _err(404, "run_not_found", f"Run '{run_id}' does not exist.")
        return found

    @app.get("/api/runs/{run_id}/alerts")
    def alerts(run_id: str, q: str | None = None, severity: str | None = None,
               family: str | None = None, truth: str | None = Query(None, pattern="^(attack|normal)$"),
               min_score: float | None = Query(None, ge=0, le=1),
               sort: str = "score", desc: bool = True,
               offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=500)):
        analyzer()
        if not state["store"].get_run(run_id):
            raise _err(404, "run_not_found", f"Run '{run_id}' does not exist.")
        total, items = state["store"].query_alerts(
            run_id, q=q, severity=severity, family=family, truth=truth, min_score=min_score,
            sort=sort, desc=desc, offset=offset, limit=limit)
        return {"total": total, "offset": offset, "limit": limit, "items": items}

    @app.get("/api/runs/{run_id}/alerts/{alert_id}")
    def alert(run_id: str, alert_id: int):
        analyzer()
        found = state["store"].get_alert(run_id, alert_id)
        if not found:
            raise _err(404, "alert_not_found", "Alert not found in this run.")
        return found

    @app.exception_handler(HTTPException)
    async def http_error(_, exc: HTTPException):
        detail = exc.detail if isinstance(exc.detail, dict) else {"code": "error", "message": str(exc.detail)}
        return JSONResponse(clean_tree({"error": detail}), status_code=exc.status_code)

    _mount_frontend(app, settings.frontend_dist)
    return app


def _mount_frontend(app: FastAPI, dist: Path) -> None:
    if not (dist / "index.html").is_file():
        return
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, {"code": "not_found", "message": "Unknown API route."})
        target = (dist / path).resolve()
        if path and dist.resolve() in target.parents and target.is_file():
            return FileResponse(target)
        return FileResponse(dist / "index.html")


def _read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _load_experiments(results: Path) -> dict:
    """Saved results of ``python -m nids experiment``; nothing is computed or invented here."""
    metrics_file = results / "metrics.json"
    if not metrics_file.is_file():
        return {"available": False,
                "message": "No saved results found. Run `python -m nids experiment` first."}
    meta = json.loads(metrics_file.read_text(encoding="utf-8"))
    out = {
        "available": True, "generated_utc": meta.get("generated_utc"),
        "environment": meta.get("environment"), "input_sha256": meta.get("input_sha256"),
        "audit": meta.get("audit"),
        "article_comparison_summary": meta.get("article_comparison_summary"),
        "scope": ("UNSW-NB15 only. These are the results of the article's protocol re-run by this "
                  "repository (`python -m nids experiment`); CICIDS2017 results do not exist yet."),
    }
    files = {"model_comparison": "metrics.csv", "frozen_budget": "frozen_budget_metrics.csv",
             "family_recall": "family_recall.csv", "article_comparison": "article_comparison.csv"}
    for key, name in files.items():
        path = results / name
        out[key] = _read_csv(path) if path.is_file() else []
    return out


app = create_app()
