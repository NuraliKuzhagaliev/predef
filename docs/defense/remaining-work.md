# Remaining work before the defense

Status as of this repository snapshot. Items marked **TODO** are not done and nothing in the repo
pretends otherwise.

## Must do (student actions)

| # | Item | Why | Status |
|---|---|---|---|
| 1 | Put the repository on GitHub (public or access for the committee) and generate a GitDiagram of it; take the screenshot | requirement: architecture screenshot for slides | Repo is public and the diagram is generated: https://gitdiagram.com/NuraliKuzhagaliev/predef . **TODO:** press *Download PNG* there and use it on slides 7 and 9 |
| 2 | Render the Mermaid diagrams to images | slides need pictures | **Done**: `diagrams/*.png` and `*.svg` |
| 3 | Take the screenshots listed in `final-checklist.md` (terminal demo, pytest, results) | evidence for the slides | **TODO** |
| 4 | Re-run `python -m nids experiment` on the defense machine and check `article_comparison.csv` | proves reproducibility on your hardware | **TODO** |
| 5 | Confirm the defense date, format and requirements with the supervisor (the pre-defense deck lists March 2027 for the second pre-defense and May–June 2027 for the final, both "estimated") | institutional requirements are unknown | **TODO** |
| 6 | Rehearse with `defense-questions.md`; decide the defense language (docs are in English) | | **TODO** |

## Not implemented (decide: build or declare out of scope)

| Item | Effort | Note |
|---|---|---|
| Second dataset / independent capture | high | the pre-defense plan targets April 2027. The author workspace (`D:\projects\Article-D`) already contains acquired corpora (ToN-IoT, CIC-IDS2018 NetFlow v3, UNSW NetFlow v3, HIKARI) and an earlier recalibration study, but they use different feature sets and are **not** used by this repository |
| Live flow collector / online feature extraction | high | the 42 UNSW predictors cannot be computed from other exporters without re-definition |
| SIEM shipper (e.g. forward `alerts.jsonl` to a real SIEM) and a tested integration | medium | JSON Lines output exists; no SIEM was installed or tested |
| Analyst dashboard | medium | today an analyst reads `alerts.jsonl` and `results/` |
| Streaming/micro-batch ingest with latency and memory measurement | medium | only offline throughput of scoring was measured once |
| Calibration of scores; confidence intervals over several seeds | medium | article marks these as not claimed |

## Open questions

* Should the diploma include the second dataset? If yes the 42-predictor models cannot be reused as is.
* The `final-checklist.md` Docker row records whether the image was built and run.
* The source article's data availability statement says no public repository identifier exists;
  publishing code here is a separate decision of the authors and supervisor, and the dataset itself
  must **not** be redistributed (academic-use conditions).
