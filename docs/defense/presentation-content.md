# Slide content for the diploma presentation

A ready deck built from this file: [`diploma-presentation.pptx`](diploma-presentation.pptx) (17 slides, speaker notes included). Rebuild it with `python scripts/build_deck.py` after re-running the experiment; numbers on the slides are read from `results/`.

This is a **diploma project** presentation: the article is the scientific base (slide 4); most
slides show the implementation. The existing pre-defense deck has 8 slides (title, relevance,
literature, methodology, progress, expected results, timeline); the structure below replaces
"expected results" with real, verified results. All numbers come from `results/experiment-results.md`.

Screenshots/diagram files are listed in the final report and in `docs/defense/final-checklist.md`.

---

### 1. Title
* Development and Evaluation of a Network Intrusion Detection System Using Machine Learning
* Abylay Tabayev, Nurali Kuzhagaliev — groups CS-2428, CS-2404
* Supervisor: Indira Orman; School of Cybersecurity, Astana IT University
* **Visual:** title + GitHub repository link/QR.
* **Say:** "We built and evaluated a reproducible machine-learning intrusion-detection prototype and used it to measure what an alert budget costs."

### 2. Problem statement
* A classifier is useful only if missed attacks and false alerts are acceptable
* Benchmark accuracy hides this trade-off
* Default random forest on UNSW-NB15: recall 97.94 %, but 22.59 % of normal flows flagged
* Ten-class macro F1 only 0.4832
* **Visual:** table of the four models (binary test: recall / FPR) from README.
* **Say:** "Good-looking benchmark scores are not the same as a system an analyst can live with."

### 3. Motivation
* Analyst time is limited: false alerts are a cost
* Attack families are lost unevenly when thresholds change
* Security-ML evaluation is known to suffer from leakage and selection bias (Arp et al.)
* **Visual:** chart `results/figures/family_recall_rf42.png` (teaser).
* **Say:** "We wanted to see, end to end, what happens when we cut false alarms."

### 4. Research background / scientific article
* Our article audits supervised NIDS pipelines on UNSW-NB15 (42 predictors, 4 models)
* Findings: 10.37 % of test rows have a training twin; model preference depends on protocol; a 1 % FPR budget loses Fuzzers
* No new algorithm, no independent-traffic claim
* The diploma project implements this protocol as a system
* **Visual:** article title page; `docs/research/group_validation.png` or `family_threshold.png`.
* **Say:** "The article is our scientific basis; today's work is the implementation, prototype and its verification."

### 5. Objectives
* Reproducible implementation of the article's protocol
* Working prototype: event → preprocessing → detection → alert → evaluation
* Automated tests incl. reproduction of the article's numbers
* Report trade-offs with explicit limits
* **Visual:** the pipeline strip from `docs/methodology/article-to-implementation.md`.
* **Say:** "Four objectives, each with a checkable result."

### 6. Proposed solution
* Auditable pipeline with schema gate and leak-free preprocessing
* Detector = random forest score + threshold frozen on validation data (FPR ≤ 1 %)
* Alerts as JSON Lines; evaluation against ground truth
* Everything reproducible with one command
* **Visual:** `diagrams/detection-pipeline.mmd` rendered.
* **Say:** "The solution is not a new model but a verifiable way to run and judge one."

### 7. System architecture
* Sources → collection → validation → preprocessing → detection → alert → evaluation → storage
* Implemented: replay collector, schema gate, pipelines, detector, alerts, metrics
* Not implemented (dashed): endpoints/exporter, SIEM, analyst dashboard
* **Visual:** system architecture diagram (`docs/architecture/system-architecture.md`) and a GitDiagram screenshot of the repo.
* **Say:** (use `architecture-explanation.md`, 2 minutes.)

### 8. Data flow
* Training flow: 80/20 selection, grouped split for the budget threshold
* Detection flow: batches → validate → score → decide → family → alert → evaluate
* Malformed input stops the run, no partial alerts
* **Visual:** `docs/architecture/data-flow.md` diagrams.
* **Say:** "The threshold is data chosen on validation, frozen before the test file is touched."

### 9. Implementation
* Python 3.13, scikit-learn 1.7.0 (pinned), package `nids`
* Modules: schema, data/audit, preprocessing, detection, pipeline, evaluation, experiment, cli
* Work-around for the `StratifiedGroupKFold` shuffle defect without patching the library
* Pretrained article models load unchanged
* **Visual:** repo tree (GitDiagram), snippet of `detection/threshold.py` (≈ 10 lines).
* **Say:** "Small modules, each with tests; the code is the evidence."

### 10. Prototype
* `python -m nids demo`: 100 flows → alerts.jsonl
* Alert: id, time, score, threshold, severity, predicted family
* Replay of the full test file: 52,757 alerts at default vs 42,118 at the frozen threshold
* **Visual:** terminal screenshot of `demo`; first lines of `alerts_demo.jsonl`.
* **Say:** "Live demo: run the command, show alerts, point at the JSON."

### 11. Experimental setup
* Data: 175,341 train / 82,332 test flows; 9 attack families + Normal
* Four models, fixed hyperparameters, seed 42, no tuning
* Parts: audit, original protocol, frozen 1 % FPR budget, end-to-end replay
* Hashes + versions recorded in `metrics.json`
* **Visual:** table from `experimental-methodology.md` (setup + procedure).
* **Say:** "Hypotheses H1–H4, stated before looking at the output."

### 12. Testing methodology
* 62 pytest tests: unit, property (threshold), end-to-end, error handling, real-data integration
* Integration tests reproduce the article's audit counts and saved-model scores
* Experiment compares 55 values with the article: 55 match
* **Visual:** pytest output screenshot; `results/article_comparison.csv` head.
* **Say:** "We test that the code is right, and that it agrees with published numbers."

### 13. Evaluation metrics
* Attack recall, FPR, FNR, precision, macro F1, confusion matrix, per-family recall
* Chosen to expose the missed-attack / false-alert trade-off; accuracy alone is misleading
* **Visual:** table from `metrics-explanation.md`.
* **Say:** "Majority baseline: recall 1.0, FPR 1.0 — accuracy-type scores can fool you."

### 14. Results
* Default rule: recall 0.9794, FPR 0.2259, precision 0.8416
* 1 % validation budget: recall 0.8970, FPR 0.0393, precision 0.9655
* Fuzzers recall 0.8509 → 0.3936; model preference depends on protocol
* 10.37 % of test flows have a training twin
* **Visual:** `results/confusion_matrix.png`, `results/figures/family_recall_rf42.png`, `results/figures/model_comparison_binary.png`.
* **Say:** "Fewer alerts are not free: one attack family is largely lost."

### 15. Limitations
* One cyber-range dataset; overlap; possible TTL artefacts; untuned baselines
* No live capture, SIEM, dashboard; scores not calibrated; one machine, one seed
* No claim about independent networks
* **Visual:** `limitations.md` table (short version).
* **Say:** "We state the limits ourselves; they define the next stage."

### 16. Future work
* Second dataset / independent capture (planned for April 2027)
* Compatible online flow extraction and streaming ingest
* SIEM shipper for alerts.jsonl; analyst view
* Calibration and robustness checks
* **Visual:** timeline from the pre-defense deck (Dec 2026 – June 2027).
* **Say:** "The offline prototype is the base for these steps."

### 17. Conclusion
* Reproducible, tested implementation; 55/55 article values reproduced
* Prototype shows the alert-volume vs missed-family trade-off end to end
* No claim of a deployable IDS or of independent-network performance
* **Visual:** one-line summary + repo link.
* **Say:** "We contribute a verified way to measure a detector honestly. Thank you — questions."
