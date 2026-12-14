# Experiment results (auto-generated)

Generated 2026-12-14T20:13:25+00:00 by `python -m nids experiment`. Do not edit by hand: re-run the experiment instead.

## Environment

- python: 3.13.2
- platform: Windows-11-10.0.26300-SP0
- scikit_learn: 1.7.0
- pandas: 2.3.0
- numpy: 2.3.0
- scipy: 1.16.0
- joblib: 1.5.1

Input file hashes (SHA-256):

- `UNSW_NB15_training-set.csv`: `bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa`
- `UNSW_NB15_testing-set.csv`: `734fe6642edf758f7c94d7d9149426b49d202fe8e7bf0bef47392489c3c0a559`

## E2. Input audit

| Quantity | Value |
|---|---|
| train_rows | 175,341 |
| test_rows | 82,332 |
| repeated_all_columns_train | 0 |
| repeated_all_columns_test | 0 |
| repeated_without_id_train | 67,601 |
| repeated_without_id_test | 26,387 |
| repeated_predictors_train | 74,301 |
| repeated_predictors_test | 28,386 |
| unique_predictor_vectors_train | 101,040 |
| unique_predictor_vectors_test | 53,946 |
| label_conflict_groups_train | 1,772 |
| label_conflict_groups_test | 575 |
| test_rows_matching_train_vector | 8,541 |
| test_rows_matching_train_vector_pct | 10.3739 |
| test_rows_without_match | 73,791 |
| attack_share_train | 0.6806 |
| attack_share_test | 0.5506 |

## E1. Original protocol: binary detection on the published test file

Selected by validation macro F1: **random_forest**.

| Model | Macro F1 | Precision | Recall | FPR | FNR | ROC AUC |
|---|---|---|---|---|---|---|
| Majority baseline | 0.3551 | 0.5506 | 1.0000 | 1.0000 | 0.0000 | 0.5000 |
| Logistic regression | 0.8292 | 0.8020 | 0.9306 | 0.2814 | 0.0694 | 0.9560 |
| Random forest | 0.8829 | 0.8416 | 0.9794 | 0.2259 | 0.0206 | 0.9830 |
| Histogram gradient boosting | 0.9079 | 0.8811 | 0.9673 | 0.1599 | 0.0327 | 0.9857 |

## E1. Original protocol: ten traffic categories

Selected by validation macro F1: **random_forest**.

| Model | Macro F1 | Macro recall | Weighted F1 | Accuracy |
|---|---|---|---|---|
| Majority baseline | 0.0620 | 0.1000 | 0.2787 | 0.4494 |
| Logistic regression | 0.3515 | 0.5491 | 0.6848 | 0.6203 |
| Random forest | 0.4832 | 0.5541 | 0.7582 | 0.7127 |
| Histogram gradient boosting | 0.4807 | 0.6399 | 0.7286 | 0.6714 |

## E3. Frozen validation-FPR budget (1%; fit 140,272 / validation 35,069 rows)

| Config | Rule | Threshold | Test recall | Test FPR | Precision | Macro F1 |
|---|---|---|---|---|---|---|
| random_forest_42 | default_0.5 | 0.500000 | 0.9785 | 0.2301 | 0.8390 | 0.8803 |
| random_forest_42 | validation_fpr_budget | 0.808843 | 0.8970 | 0.0393 | 0.9655 | 0.9254 |
| random_forest_39 | default_0.5 | 0.500000 | 0.9778 | 0.2313 | 0.8382 | 0.8794 |
| random_forest_39 | validation_fpr_budget | 0.807284 | 0.8965 | 0.0409 | 0.9641 | 0.9243 |
| hist_gradient_boosting_42 | default_0.5 | 0.500000 | 0.9680 | 0.1611 | 0.8804 | 0.9078 |
| hist_gradient_boosting_42 | validation_fpr_budget | 0.777046 | 0.9180 | 0.0431 | 0.9631 | 0.9352 |
| hist_gradient_boosting_39 | default_0.5 | 0.500000 | 0.9613 | 0.1613 | 0.8795 | 0.9040 |
| hist_gradient_boosting_39 | validation_fpr_budget | 0.801376 | 0.9014 | 0.0348 | 0.9694 | 0.9298 |

### Per-family binary recall, random forest (42 predictors)

| Family | Support | Default | Budget |
|---|---|---|---|
| Analysis | 677 | 0.9970 | 0.9158 |
| Backdoor | 583 | 1.0000 | 0.9880 |
| DoS | 4,089 | 0.9990 | 0.9663 |
| Exploits | 11,132 | 0.9950 | 0.9512 |
| Fuzzers | 6,062 | 0.8509 | 0.3936 |
| Generic | 18,871 | 0.9999 | 0.9961 |
| Reconnaissance | 3,496 | 0.9991 | 0.9665 |
| Shellcode | 378 | 0.9894 | 0.8651 |
| Worms | 44 | 1.0000 | 0.9091 |

## E4. End-to-end pipeline (replay of the published test file)

| Run | Alerts | Recall | FPR | Precision | Flows/s (this machine) |
|---|---|---|---|---|---|
| default_threshold | 52,757 | 0.9794 | 0.2259 | 0.8416 | 35,043 |
| frozen_budget_rf42 | 42,118 | 0.8970 | 0.0393 | 0.9655 | 39,016 |

## Comparison with values printed in the article

55 of 55 compared values match within the stated tolerance. Differences are listed below (empty = none).

_No differences._

Figures: `results/figures/`, full table: `results/article_comparison.csv`.
