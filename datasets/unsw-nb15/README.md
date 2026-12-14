# UNSW-NB15 files (not stored in git)

Place the published partition here:

* `UNSW_NB15_training-set.csv` (175,341 rows)
* `UNSW_NB15_testing-set.csv` (82,332 rows)

Source and licence terms: UNSW Canberra, https://research.unsw.edu.au/projects/unsw-nb15-dataset
(academic use; cite Moustafa & Slay, MilCIS 2015). The files are not redistributed in this
repository. Expected SHA-256 (recorded in the article's reproducibility package):

```
bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa  UNSW_NB15_training-set.csv
734fe6642edf758f7c94d7d9149426b49d202fe8e7bf0bef47392489c3c0a559  UNSW_NB15_testing-set.csv
```

`python -m nids experiment` writes the hashes it actually saw into `results/metrics.json`.
