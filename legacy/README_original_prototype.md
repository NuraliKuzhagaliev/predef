# UNSW-NB15 model test project for PyCharm

This folder is a ready-to-open Windows project for Python 3.11. It contains the trained binary and multiclass models, the official UNSW-NB15 train/test CSV files, a 100-row unlabeled sample, prediction/evaluation scripts, and pinned package versions.

## 1. Open the project

In PyCharm, choose **Open** and select this `pycharm_test` folder. Set the project interpreter to Python 3.11. A local virtual environment is recommended.

In PyCharm's Terminal, run:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

The requirements pin scikit-learn 1.7.0 and its numerical dependencies to the versions used when these joblib models were trained. This avoids model deserialization/version mismatch warnings.

## 2. Evaluate the saved model

Run either command in the PyCharm Terminal, or create a Python Run Configuration for `evaluate_model.py` with the indicated script parameter:

```powershell
.\.venv\Scripts\python.exe .\evaluate_model.py --task binary
.\.venv\Scripts\python.exe .\evaluate_model.py --task multiclass
```

The evaluation uses `data/UNSW_NB15_testing-set.csv` and compares predictions with its ground-truth labels. Metrics, confusion matrices, class reports, and row-level predictions are written to `outputs/`.

## 3. Run predictions on unlabeled feature rows

The included `data/sample_flows.csv` contains 100 rows with all 42 required predictors and no labels. Run:

```powershell
.\.venv\Scripts\python.exe .\predict.py --task binary
.\.venv\Scripts\python.exe .\predict.py --task multiclass
```

To predict from another file:

```powershell
.\.venv\Scripts\python.exe .\predict.py --task binary --input 'C:\path\to\flows.csv' --output '.\outputs\my_predictions.csv'
```

The input must contain the 42 feature columns listed in `data/feature_schema.json`. Additional columns such as `id`, `label`, or `attack_cat` are ignored by the predictor. The four raw `UNSW-NB15_1.csv` to `_4.csv` files are not directly compatible: they require feature extraction and header mapping before prediction.

## 4. Retrain the experiment (optional)

Both official partitions are included, so the experiment can be rerun from PyCharm:

```powershell
.\.venv\Scripts\python.exe .\run_experiment.py --data-dir '.\data' --output-dir '.\results'
```

The script defaults to this project's `data/` and `results/` folders, so it can be started with the green Run button without adding script parameters. It retrains and evaluates four model configurations for both binary and multiclass tasks and takes longer than loading the supplied models. From the Terminal, the equivalent command is:

```powershell
.\.venv\Scripts\python.exe .\run_experiment.py
```

## Files

- `models/` — fitted Random Forest pipelines selected using validation macro-F1.
- `data/UNSW_NB15_training-set.csv`, `data/UNSW_NB15_testing-set.csv` — the supplied official split.
- `data/sample_flows.csv` — example predictor rows for inference.
- `data/feature_schema.json` — exact expected predictor names and count.
- `evaluate_model.py` — test-set metrics and error reports.
- `predict.py` — inference on unlabeled rows.
- `run_experiment.py` — complete training and comparison pipeline.
- `requirements.txt` — pinned Python dependencies.

These models are trained and ready for experimentation on this feature schema. The binary model's false-positive rate and the multiclass model's weaker results on rare attack classes mean further validation and threshold tuning are needed before operational use.
