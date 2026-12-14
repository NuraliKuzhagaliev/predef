"""Command line interface: ``python -m nids <command>``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from nids.config import Paths, load_settings
from nids.schema import BINARY_TARGET, SchemaError


def _paths() -> Paths:
    return Paths()


def cmd_audit(args: argparse.Namespace) -> int:
    from nids.data.audit import audit_overlap_and_duplicates
    from nids.data.loader import load_unsw

    train, test = load_unsw(Path(args.data_dir) if args.data_dir else _paths().data_dir)
    result = audit_overlap_and_duplicates(train, test)
    out = _paths().results_dir / "data_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"\nSaved: {out}")
    return 0


def cmd_experiment(args: argparse.Namespace) -> int:
    from nids.experiment import run_experiment

    result = run_experiment(n_jobs=args.n_jobs)
    summary = result["comparison"].status.value_counts().to_dict()
    print(f"Comparison with article values: {summary}")
    return 0


def cmd_detect(args: argparse.Namespace) -> int:
    from nids.collection.replay import CsvFlowSource
    from nids.detection.detector import Detector
    from nids.pipeline import DetectionPipeline

    paths = _paths()
    settings = load_settings()
    binary = Detector.load(Path(args.binary_model))
    family = Detector.load(Path(args.family_model)) if args.family_model else None
    threshold = args.threshold if args.threshold is not None else binary.threshold
    pipeline = DetectionPipeline(binary, threshold, family, settings["alerting"]["high_score"])
    alerts = Path(args.alerts) if args.alerts else paths.results_dir / "alerts.jsonl"
    run = pipeline.run(CsvFlowSource(Path(args.input), settings["pipeline"]["batch_size"]), alerts)
    print(f"Detector : {binary.display_name} (threshold {threshold:.6f})")
    print(f"Flows    : {len(run.flows):,}")
    print(f"Alerts   : {run.n_alerts:,} -> {alerts}")
    print(f"Stage s  : { {k: round(v, 3) for k, v in run.timings.items()} }")
    if BINARY_TARGET in run.flows.columns:
        m = run.evaluate()["binary"]
        print(f"Ground truth present: recall={m['attack_recall']:.4f} FPR={m['false_positive_rate']:.4f} "
              f"precision={m['attack_precision']:.4f}")
    shown = run.flows[run.flows.alert == 1].head(args.show)
    if len(shown):
        print("\nFirst alerts:")
        print(shown[["id", "score", "predicted_family"]].to_string(index=False))
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    """Prototype demo: pre-trained article models + 100-row sample (no training needed)."""
    paths = _paths()
    pre = paths.models_dir / "pretrained"
    binary_path, family_path = pre / "binary_selected_model.joblib", pre / "multiclass_selected_model.joblib"
    if not binary_path.is_file():  # fall back to models trained by `nids experiment`
        binary_path = paths.models_dir / "binary_selected.joblib"
        family_path = paths.models_dir / "multiclass_selected.joblib"
    ns = argparse.Namespace(input=args.input or str(paths.sample_flows), binary_model=str(binary_path),
                            family_model=str(family_path), threshold=args.threshold,
                            alerts=str(paths.results_dir / "alerts_demo.jsonl"), show=10)
    return cmd_detect(ns)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nids", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("audit", help="count repeated rows and train/test overlap")
    p.add_argument("--data-dir")
    p.set_defaults(func=cmd_audit)

    p = sub.add_parser("experiment", help="run the full experiment and write results/")
    p.add_argument("--n-jobs", type=int, default=-1)
    p.set_defaults(func=cmd_experiment)

    p = sub.add_parser("detect", help="run the pipeline on a CSV of flow records")
    p.add_argument("--input", required=True)
    p.add_argument("--binary-model", required=True)
    p.add_argument("--family-model")
    p.add_argument("--threshold", type=float)
    p.add_argument("--alerts")
    p.add_argument("--show", type=int, default=10)
    p.set_defaults(func=cmd_detect)

    p = sub.add_parser("demo", help="quick prototype run on the 100-row sample")
    p.add_argument("--input")
    p.add_argument("--threshold", type=float)
    p.set_defaults(func=cmd_demo)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (FileNotFoundError, SchemaError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

