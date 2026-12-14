# Models (git-ignored `*.joblib`)

* `pretrained/` - the two random-forest pipelines exported with the article (binary, ten-class).
* `binary_selected.joblib`, `multiclass_selected.joblib` - produced by `python -m nids experiment`.
* `frozen_<model>_<n>.joblib` - estimator plus validation-selected threshold (1 % FPR budget).

joblib files are Python pickles: **load only files you created or trust**. Use scikit-learn 1.7.0.
