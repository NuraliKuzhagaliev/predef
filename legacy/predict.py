"""Run the saved UNSW-NB15 model on a CSV containing predictor columns."""

from __future__ import annotations

import argparse
from pathlib import Path

import joblib
import pandas as pd


ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", choices=("binary", "multiclass"), default="binary")
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "sample_flows.csv")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    if args.output is None:
        args.output = ROOT / "outputs" / f"predictions_{args.task}.csv"

    model_path = ROOT / "models" / f"{args.task}_selected_model.joblib"
    bundle = joblib.load(model_path)
    model = bundle["estimator"]
    features = bundle["features"]
    frame = pd.read_csv(args.input, low_memory=False)
    missing = [column for column in features if column not in frame.columns]
    if missing:
        raise ValueError(
            "Input is missing model features: " + ", ".join(missing)
            + ". Supply the 42 UNSW-NB15 predictors; raw packet CSV files need feature extraction first."
        )

    # Extra columns such as id, label, and attack_cat are ignored. The model only
    # receives the feature columns it was trained on, in their original order.
    x = frame.loc[:, features]
    predicted = model.predict(x)
    result = frame.drop(columns=[c for c in ("label", "attack_cat") if c in frame.columns]).copy()

    if args.task == "binary":
        probability = model.predict_proba(x)
        class_order = list(model.classes_)
        attack_column = class_order.index(1)
        result["predicted_label"] = predicted.astype(int)
        result["predicted_status"] = pd.Series(predicted).map({0: "Normal", 1: "Attack"}).to_numpy()
        result["attack_probability"] = probability[:, attack_column]
    else:
        probabilities = model.predict_proba(x)
        result["predicted_attack_category"] = predicted
        for index, class_name in enumerate(model.classes_):
            result[f"probability_{class_name}"] = probabilities[:, index]

    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False)
    print(f"Task: {args.task}")
    print(f"Model: {bundle['display_name']}")
    print(f"Rows predicted: {len(result):,}")
    print(f"Predictions saved to: {args.output.resolve()}")
    print(result.tail(10).to_string(index=False))


if __name__ == "__main__":
    main()
