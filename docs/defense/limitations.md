# Limitations

State these yourself before the committee does. Most are also stated in the article.

## Scientific limits

| Limit | Consequence |
|---|---|
| One cyber-range dataset (UNSW-NB15, published train/test subset only) | results are within-benchmark; no claim about other networks |
| 10.37 % of test flows have a predictor vector present in training; many repeated vectors; 1,772 / 575 vector groups carry conflicting labels | held-out performance is partly optimistic; cannot be fixed by arbitrary deduplication |
| TTL predictors (`sttl`, `dttl`, `ct_state_ttl`) are strongly label-associated | may reflect generator/OS artefacts; 39-predictor ablation lowers scores slightly but does not prove transferability |
| Fixed, untuned baselines; two boosting stopping strategies | model comparison is not an optimality statement; ranking changes with protocol |
| One split seed (42, fold 0) for the budget experiment; five overlapping splits in the article | no confidence intervals; differences are descriptive |
| 44 Worms test records, 378 Shellcode | rare-family numbers are unstable |
| Scores are not calibrated probabilities | thresholds do not transfer to other traffic mixes |
| Retrospective analysis: original test outcomes were known before the extra analyses | no pre-registered confirmatory hypothesis |
| Dataset copy not re-downloaded; provider link needs authentication | provenance rests on matching hashes |

## Engineering limits

| Limit | Status |
|---|---|
| No live capture or flow exporter; input must already have the 42 UNSW-NB15 predictors | **not implemented**; features from another exporter are not compatible |
| No SIEM integration, no analyst dashboard | **not implemented**; `alerts.jsonl` is the integration seam only |
| No streaming/online mode; replay reads a whole CSV | batch only |
| Throughput measured once, CSV read + scoring + JSONL write, no network, one machine | no latency, memory or load testing |
| Severity is a heuristic | not a research result |
| Models are joblib pickles | loading an untrusted file can execute code; trust only your own files |
| Windows/PowerShell scripts primary; Docker image written, see final checklist for verification status | Linux/macOS not tested |

## What the project does *not* claim

No new algorithm, no state-of-the-art detection, no zero-day or independent-network performance,
no operational intrusion-detection capability, no statistical significance across independent
captures.
