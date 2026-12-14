"""Alerts, detector persistence and the full event -> alert -> evaluation path."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from nids.collection.replay import CsvFlowSource
from nids.detection import Alert, Detector, JsonlAlertSink, severity_for
from nids.pipeline import DetectionPipeline
from nids.preprocessing import build_pipeline
from nids.schema import FEATURES, SchemaError

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def trained(synthetic_flows):
    x = synthetic_flows[list(FEATURES)]
    binary = Detector(build_pipeline("random_forest", n_jobs=1).fit(x, synthetic_flows["label"]),
                      list(FEATURES), "binary", "RF test")
    family = Detector(build_pipeline("random_forest", n_jobs=1).fit(x, synthetic_flows["attack_cat"]),
                      list(FEATURES), "multiclass", "RF family test")
    return binary, family


def test_alert_json_is_valid_and_strict():
    alert = Alert("a1", "2026-01-01T00:00:00Z", 5, 0.97, 0.8, "high", "d", "DoS", 0.9, "DoS")
    parsed = json.loads(alert.to_json())
    assert parsed["flow_id"] == 5 and parsed["severity"] == "high"
    bad = Alert("a2", "t", 1, float("nan"), 0.5, "medium", "d")
    with pytest.raises(ValueError):
        bad.to_json()


def test_severity_bands():
    assert severity_for(0.99, 0.8) == "high"
    assert severity_for(0.85, 0.8) == "medium"
    with pytest.raises(ValueError):
        severity_for(0.5, 0.8)


def test_sink_requires_open_context(tmp_path):
    sink = JsonlAlertSink(tmp_path / "a.jsonl")
    with pytest.raises(RuntimeError):
        sink.emit(Alert("a", "t", 1, 0.9, 0.5, "medium", "d"))


def test_detector_roundtrip_preserves_predictions(trained, synthetic_flows, tmp_path):
    binary, _ = trained
    binary.threshold = 0.61
    path = tmp_path / "m.joblib"
    binary.save(path)
    loaded = Detector.load(path)
    assert loaded.threshold == pytest.approx(0.61)
    assert np.allclose(binary.attack_score(synthetic_flows), loaded.attack_score(synthetic_flows))


def test_detector_errors(tmp_path, trained, synthetic_flows):
    with pytest.raises(FileNotFoundError, match="Model file not found"):
        Detector.load(tmp_path / "missing.joblib")
    import joblib
    joblib.dump({"not": "a model"}, tmp_path / "bad.joblib")
    with pytest.raises(ValueError, match="not a detector bundle"):
        Detector.load(tmp_path / "bad.joblib")
    binary, family = trained
    with pytest.raises(ValueError):
        family.attack_score(synthetic_flows)
    with pytest.raises(ValueError):
        binary.family(synthetic_flows)
    with pytest.raises(SchemaError):
        binary.attack_score(synthetic_flows.drop(columns=["dur"]))


def test_end_to_end_alerts_match_ground_truth_evaluation(trained, flows_csv, tmp_path):
    binary, family = trained
    alerts = tmp_path / "alerts.jsonl"
    run = DetectionPipeline(binary, 0.5, family).run(CsvFlowSource(flows_csv, batch_size=128), alerts)

    lines = [json.loads(line) for line in alerts.read_text().splitlines()]
    assert len(lines) == run.n_alerts == int(run.flows["alert"].sum())
    assert {a["flow_id"] for a in lines} == set(run.flows.loc[run.flows.alert == 1, "id"])
    assert all(a["score"] >= a["threshold"] for a in lines)
    assert all(a["predicted_family"] is not None for a in lines)
    assert len(run.flows) == 600
    metrics = run.evaluate()["binary"]
    assert metrics["tp"] + metrics["fn"] == int(run.flows["label"].sum())
    assert metrics["tp"] + metrics["fp"] == run.n_alerts
    assert set(run.timings) == {"collect", "detect", "family", "alert"}
    assert run.throughput_flows_per_s > 0


def test_higher_threshold_gives_fewer_alerts(trained, flows_csv):
    binary, _ = trained
    counts = [DetectionPipeline(binary, t).run(CsvFlowSource(flows_csv)).n_alerts
              for t in (0.1, 0.5, 0.9, 1.01)]
    assert counts == sorted(counts, reverse=True) and counts[-1] == 0


def test_unlabelled_run_cannot_be_evaluated(trained, synthetic_flows, tmp_path):
    binary, _ = trained
    path = tmp_path / "unlabelled.csv"
    synthetic_flows.drop(columns=["label", "attack_cat"]).to_csv(path, index=False)
    run = DetectionPipeline(binary, 0.5).run(CsvFlowSource(path))
    assert run.n_alerts > 0
    with pytest.raises(ValueError, match="unlabelled"):
        run.evaluate()


def test_pipeline_rejects_malformed_input_without_partial_alerts(trained, synthetic_flows, tmp_path):
    binary, _ = trained
    path = tmp_path / "broken.csv"
    synthetic_flows.drop(columns=["rate"]).to_csv(path, index=False)
    alerts = tmp_path / "alerts.jsonl"
    with pytest.raises(SchemaError, match="rate"):
        DetectionPipeline(binary, 0.5).run(CsvFlowSource(path), alerts)
    assert not alerts.exists()  # nothing is created when validation fails


def test_cli_returns_error_code_for_missing_model(flows_csv, capsys):
    from nids.cli import main
    code = main(["detect", "--input", str(flows_csv), "--binary-model", "nope.joblib"])
    assert code == 2 and "Model file not found" in capsys.readouterr().err


def test_cli_detect_runs(trained, flows_csv, tmp_path, capsys):
    from nids.cli import main
    binary, _ = trained
    model = tmp_path / "bin.joblib"
    binary.save(model)
    out = tmp_path / "out.jsonl"
    code = main(["detect", "--input", str(flows_csv), "--binary-model", str(model),
                 "--alerts", str(out)])
    assert code == 0 and out.is_file()
    assert "Alerts" in capsys.readouterr().out
    assert isinstance(Path(out).read_text(), str)


def test_alert_contents_map_to_the_right_flow(trained, synthetic_flows, tmp_path):
    """Shuffled ids and small batches: every alert must carry its own row's values."""
    binary, family = trained
    shuffled = synthetic_flows.sample(frac=1.0, random_state=3).reset_index(drop=True)
    shuffled["id"] = np.random.default_rng(5).permutation(len(shuffled)) + 1000
    path = tmp_path / "shuffled.csv"
    shuffled.to_csv(path, index=False)
    alerts = tmp_path / "a.jsonl"
    run = DetectionPipeline(binary, 0.5, family).run(CsvFlowSource(path, batch_size=7), alerts)
    by_id = shuffled.set_index("id")
    scores = dict(zip(run.flows["id"], run.flows["score"], strict=True))
    fams, confs = family.family(shuffled)
    expected_family = dict(zip(shuffled["id"], fams, strict=True))
    assert run.n_alerts > 10
    for line in alerts.read_text().splitlines():
        a = json.loads(line)
        assert a["ground_truth"] == by_id.loc[a["flow_id"], "attack_cat"]
        assert a["score"] == pytest.approx(scores[a["flow_id"]])
        assert a["predicted_family"] == expected_family[a["flow_id"]]
    # decision uses ">=": a flow scoring exactly the threshold must alert
    one = shuffled.head(1)
    s = float(binary.attack_score(one)[0])
    assert binary.decide(np.array([s]), s)[0] == 1


def test_failed_run_keeps_existing_alert_file(trained, synthetic_flows, tmp_path):
    binary, _ = trained
    bad = tmp_path / "broken.csv"
    synthetic_flows.drop(columns=["rate"]).to_csv(bad, index=False)
    alerts = tmp_path / "alerts.jsonl"
    alerts.write_text("PRIOR ALERT DATA")
    with pytest.raises(SchemaError):
        DetectionPipeline(binary, 0.5).run(CsvFlowSource(bad), alerts)
    assert alerts.read_text() == "PRIOR ALERT DATA"
