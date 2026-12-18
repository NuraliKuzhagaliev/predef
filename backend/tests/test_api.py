"""API tests on the real saved models and the bundled labelled sample (no mocks)."""

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import REPO, Settings

SAMPLE = REPO / "datasets" / "sample_flows_labelled.csv"
pytestmark = pytest.mark.skipif(
    not (REPO / "models" / "frozen_random_forest_42.joblib").is_file(),
    reason="saved models missing; run `python -m nids experiment`")


@pytest.fixture()
def client(tmp_path: Path):
    with TestClient(create_app(Settings(db_path=tmp_path / "t.sqlite"))) as c:
        yield c


def upload(client, name, data, dataset="unsw-nb15", path="/api/analyze"):
    return client.post(path, files={"file": (name, data, "text/csv")}, data={"dataset_id": dataset})


def test_health_and_datasets(client):
    assert client.get("/api/health").json()["model_loaded"] is True
    by_id = {d["id"]: d for d in client.get("/api/datasets").json()}
    assert by_id["unsw-nb15"]["status"] == "available" and len(by_id["unsw-nb15"]["required_columns"]) == 42
    assert by_id["cicids2017"]["status"] == "planned"


def test_analyze_labelled_sample_metrics_match_ground_truth(client):
    run = upload(client, "s.csv", SAMPLE.read_bytes()).json()
    assert run["status"] == "completed" and run["n_rows"] == 500 and run["has_ground_truth"]
    b = run["metrics"]["binary"]
    assert b["tp"] + b["fn"] == 275 and b["tn"] + b["fp"] == 225  # label counts of the sample
    assert run["n_alerts"] == b["tp"] + b["fp"]
    page = client.get(f"/api/runs/{run['id']}/alerts?limit=500").json()
    assert page["total"] == run["n_alerts"]
    item = page["items"][0]
    assert item["prediction"]["attack"] is True and item["ground_truth"]["label"] in (0, 1)
    detail = client.get(f"/api/runs/{run['id']}/alerts/{item['id']}").json()
    assert len(detail["features"]) >= 42 and "label" not in detail["features"]


def test_alert_filters(client):
    run = upload(client, "s.csv", SAMPLE.read_bytes()).json()
    rid = run["id"]
    normal = client.get(f"/api/runs/{rid}/alerts?truth=normal&limit=500").json()
    assert normal["total"] == run["metrics"]["binary"]["fp"]
    assert all(a["ground_truth"]["label"] == 0 for a in normal["items"])
    high = client.get(f"/api/runs/{rid}/alerts?severity=high&limit=500").json()
    assert all(a["score"] >= 0.95 for a in high["items"])


def test_without_labels_is_inference_only(client):
    text = SAMPLE.read_text().splitlines()
    cols = text[0].split(",")
    drop = {cols.index("label"), cols.index("attack_cat")}
    unlabeled = "\n".join(
        ",".join(v for i, v in enumerate(line.split(",")) if i not in drop) for line in text)
    run = upload(client, "u.csv", unlabeled.encode()).json()
    assert run["status"] == "completed" and run["has_ground_truth"] is False and run["metrics"] is None
    alert = client.get(f"/api/runs/{run['id']}/alerts?limit=1").json()["items"][0]
    assert alert["ground_truth"] is None


@pytest.mark.parametrize("name,data,code", [
    ("x.txt", b"a,b\n1,2\n", "invalid_file"),
    ("x.csv", b"", "invalid_file"),
    ("x.csv", b"a,b\n1,2\n", "validation_failed"),
])
def test_invalid_uploads_rejected(client, name, data, code):
    r = upload(client, name, data)
    assert r.status_code == 422 and r.json()["error"]["code"] == code


def test_missing_columns_are_named(client):
    header = SAMPLE.read_text().splitlines()[0].replace("sttl,", "")
    r = upload(client, "m.csv", (header + "\n").encode() + b"1\n")
    assert "sttl" in r.json()["error"]["report"]["missing_required"]


def test_malformed_value_is_rejected_not_imputed(client):
    lines = SAMPLE.read_text().splitlines()
    cols = lines[0].split(",")
    row = lines[1].split(",")
    row[cols.index("dur")] = "oops"
    r = upload(client, "b.csv", "\n".join([lines[0], ",".join(row)]).encode())
    assert r.status_code == 422 and r.json()["error"]["report"]["malformed"]["dur"] == 1


def test_planned_dataset_not_silently_scored(client):
    r = upload(client, "s.csv", SAMPLE.read_bytes(), dataset="cicids2017")
    assert r.status_code == 422 and "not implemented" in r.json()["error"]["message"]


def test_unknown_run_is_404(client):
    assert client.get("/api/runs/nope").status_code == 404


def test_replay_progresses_and_completes(client):
    r = client.post("/api/replay", data={"dataset_id": "unsw-nb15", "use_sample": "true",
                                         "rows_per_second": "2000", "batch_rows": "50"})
    rid = r.json()["id"]
    for _ in range(60):
        run = client.get(f"/api/runs/{rid}").json()
        if run["status"] != "running":
            break
        time.sleep(0.2)
    assert run["status"] == "completed" and run["n_processed"] == 500 and run["mode"] == "replay"
    assert run["metrics"]["binary"]["tp"] > 0


def test_experiments_endpoint_reads_saved_results(client):
    e = client.get("/api/experiments").json()
    if e["available"]:
        assert e["frozen_budget"] and "UNSW-NB15 only" in e["scope"]
