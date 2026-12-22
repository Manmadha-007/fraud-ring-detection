# Phase 2 · Can account models prioritize financial fraud rings?

**Keep extended XGBoost as the primary account benchmark and Random Forest as its closest challenger. Keep discovery order as a required group baseline.** XGBoost led the cross-validation finalists on validation average precision, 0.2331 versus 0.2288 for the forest. At 25 group reviews per world, XGBoost recovered 78 episodes and the existing order recovered 81. The model reached ten more cycles and exposed 139 fewer benign accounts, at the cost of thirteen relays.

The experiment covers synthetic data and offline review priorities. No GraphSAGE, stacking, deployment or locked test assessment occurred. A risk score does not establish wrongdoing.

[01 Population and search](01-population-and-search.ipynb) · [02 Baselines and mining](02-baselines-and-mining.ipynb) · [03 Validation](03-validation-and-calibration.ipynb) · [04 Explanations](04-explanations-and-errors.ipynb) · [05 Group ranking and transfer](05-rings-transfer-and-hybrid.ipynb)

[All 29 configurations and metrics](comparison.csv) · [Operating points](thresholds.csv) · [Group results](groups.csv) · [Methods, dependencies and replay](../../analysis/phase2/README.md)

## 1 · Population and safeguards

The frozen Phase 1 release reconciled to 66 graphs, 396,000 registered accounts, 3,679,412 payments and 1,037,900 association records. Observed source hashes, graph and supervision inventories, nonoverlapping accounts, 26-column feature schema, training masks and both loader views passed. Only observed inputs and graph integrity were checked for test 049–060 and shift 061–066. Neither reserved label set was opened.

| Population | Active | Eligible | Positive | Negative | Relay | Cycle | Distributor | Excluded recipients / collectors |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Training 001–036 | 135,904 | 135,317 | 2,739 | 132,578 | 1,958 | 621 | 160 | 480 / 107 |
| Validation 037–048 | 45,099 | 44,933 | 961 | 43,972 | 707 | 209 | 45 | 134 / 32 |

The conservative loss excludes passive distribution recipients and relay collectors without visible episode withdrawals. Both groups retain their original labels. All active accounts received scores before evaluation filtering. IDs, split, eligibility, planted roles and simulator metadata never enter the model matrix. Training has 48.4 negatives per positive. Validation prevalence is 2.14% under the role mask and 2.50% under original active-core truth. No validation rebalancing was performed.

![Training prevalence and observed feature distributions](population.png)

## 2 · Experiment design

The primary criterion is average precision (AP). Six consecutive six-world blocks each contain two worlds per prevalence band. Every preset was trained independently on the remaining 30 worlds and scored on the six unseen worlds. The final refit uses all 36 training worlds. A separate inner block selects XGBoost stopping length. Mining uses three inner groups. Scaling and class weights use the fitting partition. Each preset's cross-fitted column is preserved independently of model selection.

We compared the 17 local features and the 25 extended features from the [Phase 1 dictionary](../../analysis/phase1/README.md). Each supervised family received two unweighted parameter presets and two interventions on the base preset. Isolation Forest received two tree and sample budgets. This bounded search changes multiple parameters in the alternate preset. It cannot isolate their individual effects. The [exact search space](../../analysis/phase2/README.md) and [machine-readable results](metrics.json) retain those distinctions.

| Family | Local fold AP | Extended fold AP | Local validation AP | Extended validation AP |
|---|---:|---:|---:|---:|
| Logistic regression | .1431 | .1656 | .1595 | .1829 |
| Random Forest | .2120 | .2173 | .2173 | .2288 |
| XGBoost | .2025 | .2212 | .2186 | .2331 |
| Isolation Forest | .0376 | .0338 | .0399 | .0366 |

Each cell uses the best mean training-fold AP preset for that view. The three supervised finalists used extended features. Isolation Forest used local features. The two best local tree models remain essential for testing the incremental value of neighborhood aggregation.

![Average precision on six unseen training blocks per preset](folds.png)

## 3 · Validation results

Choose each family's finalist by mean grouped training AP, then compare these finalists on validation AP. Thresholds maximize each preset's pooled training out-of-fold F1, except the prevalence dummy at 0.5. Isolation Forest uses the negated anomaly score. All classification metrics below use conservative roles. AP uses recall increments. PR area uses trapezoidal interpolation. The latter gives the constant dummy an optimistic 0.511 because it connects the endpoint to precision one. AP correctly reflects its prevalence-level ranking.

| Finalist | Mean fold AP ± SD | Pooled OOF AP | Validation AP [95%] | PR area | ROC area | Accuracy | Balanced | MCC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Prior dummy | .0202 ± .0009 | .0198 | .0214 | .5107 | .5000 | .9786 | .5000 | .0000 |
| Logistic, alternate | .1656 ± .0075 | .1631 | .1829 [.114,.244] | .1820 | .9316 | .9337 | .7514 | .2871 |
| Forest, base | .2173 ± .0076 | .2142 | .2288 [.155,.296] | .2278 | .9457 | .9542 | .7308 | .3196 |
| XGBoost, alternate | .2212 ± .0065 | .2166 | **.2331 [.153,.304]** | .2326 | .9466 | .9576 | .7076 | .3063 |
| Isolation, alternate | .0376 ± .0020 | .0371 | .0399 [.025,.055] | .0397 | .7085 | .9031 | .5606 | .0632 |

Intervals use 300 whole-world bootstrap samples. The tree intervals overlap substantially. XGBoost AP varied from .035 to .412 across validation worlds. Small differences are weak grounds for declaring one model universally superior. The dummy's 97.86% accuracy and zero recall illustrate the imbalance problem.

![ROC and precision-recall curves](curves.png)

| Model | Cutoff | Precision | Recall | F1 | F2 | Specificity | FPR | FNR | FP per 1,000 active |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Dummy | .5000 | — | .0000 | .0000 | .0000 | 1 | 0 | 1 | 0 |
| Logistic | .0923 | .1741 | .5609 | .2657 | .3883 | .9418 | .0582 | .4391 | 56.70 |
| Forest | .1386 | .2326 | .4974 | **.3170** | .4052 | .9641 | .0359 | .5026 | 34.97 |
| XGBoost | .1398 | .2383 | .4464 | .3108 | .3800 | .9688 | .0312 | .5536 | 30.40 |
| Isolation | .5534 | .0515 | .2029 | .0822 | .1278 | .9184 | .0816 | .7971 | 79.60 |

The dummy makes no positive predictions. Its precision is undefined and the CSV uses a zero convention. The forest wins F1 among the cross-validation finalists. An exploratory alternate forest reached .3320 F1. The hard-mined XGBoost reached .2360 validation AP, the highest individual validation cell, but ranked lower during cross-validation (.1992 mean AP). Selecting it after reviewing all validation outcomes would change the selection procedure.

![Raw confusion counts with within-class shading](confusion.png)

### What changes under the original labels?

| Model | TP / FP / FN / TN under mask | All active flagged | Original AP | Original recall | Original precision at 10 / 25 per world |
|---|---|---:|---:|---:|---:|
| Dummy | 0 / 0 / 961 / 43,972 | 0 | .0250 | .0000 | Tied scores |
| Logistic | 539 / 2,557 / 422 / 41,415 | 3,107 | .1760 | .4880 | .242 / .213 |
| Forest | 478 / 1,577 / 483 / 42,395 | 2,057 | .2121 | .4259 | .267 / .273 |
| XGBoost | 429 / 1,371 / 532 / 42,601 | 1,802 | .2164 | .3824 | .300 / .270 |
| Isolation | 195 / 3,590 / 766 / 40,382 | 3,811 | .0464 | .1961 | .025 / .040 |

XGBoost finds 36 of 1,127 original active-core accounts at ten per world and 81 at 25, for 3.19% and 7.19% recall. The [full table](comparison.csv) includes every account budget, both denominators, cohort totals and per-world variability. Ties at account budgets follow stable input order.

## 4 · Hard negatives and investigation costs

A three-fold inner logistic model selects the highest-scoring 5% of fitting negatives. Their weight is tripled on top of balanced class costs. The independent outer-fold logistic diagnostic highlights the difficulty of legitimate settlements. In the extended view, 3,252 of 8,364 settlements and 281 of 391 legitimate distribution hubs landed in the high-score tail. These overlapping groups are audit categories only.

| Extended preset | AP | Precision | Recall | False positives | Settlement FP | Original hits at 100 per world |
|---|---:|---:|---:|---:|---:|---:|
| Logistic base | .1828 | .178 | .520 | 2,316 | 1,192 | 242 |
| Logistic weighted | .1813 | .176 | .522 | 2,348 | 1,201 | 240 |
| Logistic hard | .1772 | .172 | .552 | 2,549 | 1,275 | 231 |
| Forest base | .2288 | .233 | .497 | 1,577 | 1,123 | 287 |
| Forest weighted | .2206 | .197 | .636 | 2,489 | 1,467 | 274 |
| Forest hard | .2038 | .211 | .540 | 1,939 | 1,219 | 246 |
| XGBoost base | .2317 | .219 | .657 | 2,255 | 1,487 | 280 |
| XGBoost weighted | .2347 | .209 | .696 | 2,534 | 1,606 | 284 |
| XGBoost hard | .2360 | .203 | .722 | 2,734 | 1,651 | 288 |

Each row uses its own training-derived cutoff. At equal review volume, the hard XGBoost gained four hits over weighting. The hard forest removed 550 false positives from the weighted operating point while losing 9.6 recall points. **Keep mining experimental.** None of the hard variants showed a consistent advantage across ranking, recall and burden.

![Recall, false positives and equal-review comparisons](mining.png)

## 5 · Calibration and operating choices

| Brier score, lower is better | Raw | Sigmoid | Isotonic |
|---|---:|---:|---:|
| Prior | .02093 | .02093 | .02093 |
| Logistic | .01873 | .02011 | .01856 |
| Forest | .01795 | .01861 | **.01781** |
| XGBoost | .01803 | .01881 | .01784 |

Sigmoid and isotonic mappings fit only training out-of-fold predictions. The anomaly score is excluded from probability comparisons. Isotonic calibration produced a modest improvement. High-score bins are sparse, so probability claims there remain uncertain. Keep thresholds tied to the raw score scale used for this report.

| XGBoost objective | Cutoff | Eligible flags | FP | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| Precision emphasis, F0.5 | .1881 | 488 | 345 | .293 | .149 |
| Balanced, F1 | .1398 | 1,800 | 1,371 | .238 | .446 |
| Recall emphasis, F2 | .0814 | 3,499 | 2,807 | .198 | .720 |

The recall-focused queue roughly doubles the false-positive workload. None of the cutoffs supports automatic account action.

![Threshold sweep, calibration and class score distributions](calibration.png)

## 6 · Error analysis and explanations

XGBoost missed 374 of 707 relay roles, 138 of 209 cycle roles and 20 of 45 distribution hubs. At the same cutoff it flagged 1,013 of 2,777 legitimate settlements, including 69 of 125 legitimate payout hubs. Settlements account for **73.9% of false positives**. The model flagged 639 of 4,185 fast-forwarding negatives and 1,142 of 39,640 repeat-payment negatives. Cohorts overlap. No payment processors, subscription businesses or merchants were flagged by this finalist, including the 685 merchants with at least ten daily receipts. Low merchant exposure on this simulator cannot establish safety on other populations.

![Eligible family recall and legitimate cohort exposure](cohorts.png)

The logistic model gives opposite coefficients to daily sender degree (+3.51) and receipt count (−3.17), which are strongly correlated. Forest impurity importance emphasizes net retention and incoming value. XGBoost gain gives these two features 0.270 and 0.220. Shuffling daily incoming value reduces XGBoost AP by .133 on average. Permutation breaks feature dependencies, so interpret this as model reliance.

![Standardized coefficients, tree importance and permutation AP loss](importance.png)

The TreeSHAP check used 3,000 seeded validation examples plus the median-score FP and FN. Additivity was verified on raw margins. In the FP example (score .173), incoming value contributed +1.110 log-odds, retention +.546 and sender degree +.450. In the FN example (.081), a positive daily value contribution (+.898) was partly offset by eight-day receipt count (−.183). Both start from a −3.928 baseline. These examples explain score arithmetic without identifying the account or establishing causation.

Rebuilding the base XGBoost after dropping all degree columns lowered AP from .2317 to .2182. Removing monetary values gave .2186, exits .2204, history .2218, count features .2223, or rapid forwarding .2242. Removing the two recipient-degree columns alone gave .2324. The lower retraining loss relative to shuffling suggests redundant signals. The model excludes availability delay and missing-device flags. Unobserved payments can still change counts, recency and apparent inactivity. No controlled missing-feed intervention was run.

![Native TreeSHAP and fixed-preset ablation](shap.png)

## 7 · Can the models recover more groups?

Replaying training discovery reproduced 637 structural matches from 4,105 proposals against 691 true episodes (92.19% recall, 15.52% precision). Requiring two active core roles left 488 matches (70.62% recall). These are search diagnostics.

On validation, 1,416 structural proposals recovered 215 of 229 episodes. Of these, 43 distribution footprints had no second eligible role. The 1,180 strict proposals recovered 172 episodes, missing 57 before ranking. Strict precision was 14.58%, recall 75.11% and F1 24.41%. All rankings use the same frozen strict candidates. The proposed priority is the mean of the two highest unrounded active-core scores. Review budgets apply per world. Every row below rematches the selected proposals one-to-one under the project's family, interval, shared transfer and Jaccard rules.

| Order | Budget | Hits / alerts | Precision | Recall of 229 | F1 | Relay / cycle hits | Benign core / hubs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Discovery | 10 | 37 / 120 | .308 | .162 | .212 | 37 / 0 | 590 / 27 |
| Logistic | 10 | 34 / 120 | .283 | .148 | .195 | 25 / 9 | 429 / 19 |
| Forest | 10 | 34 / 120 | .283 | .148 | .195 | 29 / 5 | 452 / 28 |
| XGBoost | 10 | 38 / 120 | .317 | .166 | .218 | 29 / 9 | 413 / 17 |
| Isolation | 10 | 32 / 120 | .267 | .140 | .183 | 29 / 3 | 361 / 64 |
| Discovery | 25 | 81 / 300 | .270 | .354 | .306 | 77 / 4 | 1,227 / 68 |
| Logistic | 25 | 75 / 300 | .250 | .328 | .284 | 58 / 17 | 1,033 / 41 |
| Forest | 25 | 79 / 300 | .263 | .345 | .299 | 64 / 15 | 1,097 / 57 |
| XGBoost | 25 | 78 / 300 | .260 | .341 | .295 | 64 / 14 | 1,088 / 53 |
| Isolation | 25 | 59 / 300 | .197 | .258 | .223 | 49 / 10 | 970 / 133 |

At 25 reviews XGBoost misses 151 episodes. Of these, 57 were already unreachable and 94 more fell outside the matched budget. The 95% whole-world bootstrap interval for group F1 was .227–.345 versus .242–.356 for discovery order (1,000 resamples). Discovery order favors longer traces and is a meaningful benchmark. The models change which families reach review. No clear group-level superiority is established.

On the separate **relay-only** comparison, the transparent formula matched 13 and 36 groups at 10 and 25 reviews, against 36 and 77 for XGBoost and 37 and 78 for discovery order. The implementation uses recurrence of the same directed pairs as a proxy for prior patterns. See the [comparator definition](../../analysis/phase2/README.md). No formula was invented for cycles or distributions. The 25/45 distribution hub detections are an account-level result. No passive receipt was used to form a two-member alert.

![Review precision and recall at six budgets](ranking.png)

## 8 · Earlier releases and IBM

Apply frozen models without refitting or changing thresholds to each earlier training population, separately. The role mask and feature code are shared. V2 has relay labels only. Source prevalence, generator mechanisms and evaluation populations differ. Higher AP on a different population cannot establish a better model.

| Population | Eligible positives / total | Logistic AP | Forest AP | XGBoost AP | Isolation AP |
|---|---:|---:|---:|---:|---:|
| Revised v2 training | 3,173 / 69,063 | .286 | .335 | .332 | .072 |
| Original v3 training | 2,695 / 128,289 | .250 | .264 | .264 | .046 |
| Refined validation | 961 / 44,933 | .183 | .229 | .233 | .040 |

Refined v3 is the more challenging multi-family development benchmark for these models. The frozen XGBoost recalled .487 on v2 and .573 on original v3, compared with .446 on refined validation. V2 remains useful for controlled relay regression. Prior release training worlds are exploratory transfer checks.

IBM HI-Small has 5,177 positive transaction flags among 5,078,345 rows. LI-Small has 3,565 among 6,924,049. The verified [eight-day graph comparison](../discovery/README.md) found 83.22–83.23% repeat share and 1.54–2.32% largest strong-component share, compared with 76.48% and 4.03% in refined v3, 74.59% and 13.01% in original v3, and 67.00% and 58.26% in revised v2. IBM provides broader currency and transaction coverage. Account roles, exits and availability conventions do not align with the supervised task. IBM account and ring performance was not run. No bank generalization claim follows from this synthetic transfer check.

![Earlier-release AP and score correlation](transfer.png)

## 9 · Compute and hybrid readiness

![Validation average precision with world intervals and final fit and prediction times](performance.png)

| Finalist | Fit seconds | Predict 45,099 rows, ms | Largest sampled process RSS, MiB | Artifact bytes |
|---|---:|---:|---:|---:|
| Dummy | .037 | 1.8 | 326.5 | 583 |
| Logistic | .470 | 13.2 | 280.6 | 2,145 |
| Forest | 1.768 | 46.3 | 263.9 | 1,051,337 |
| XGBoost | .935 | 14.8 | 284.2 | 64,463 |
| Isolation | 1.029 | 448.5 | 337.6 | 2,930,061 |

These are single-run final-fit and batch timings, excluding feature generation and disk IO. The RSS column takes the highest sample across fold and final runs at roughly 50 ms intervals. It includes resident data and prior allocations. Short-lived peaks may be missed. No finalist uses mining. Intervention overhead is recorded separately in the CSV.

**OOF integrity.** Each of 29 fixed score columns contains one prediction per active training account. Both views align to world and account keys and the same six fold assignments. The 135,317 eligible rows can be selected using the separately protected target arrays. No missing scores or duplicate keys were found. Reload checks covered all classifiers and the Brier scores of all saved calibration maps. The [private release contract](../../analysis/phase2/README.md) records versions, columns, seeds, alignment and digests.

The forest and boosting scores correlate at .95 across eligible cross-fitted rows. Isolation and boosting correlate at .26, but adding the anomaly top 25 to the boosting top 25 per world adds just 9 original positives in 293 extra reviews (3.1% yield). Leave anomaly detection out of the default stack until it demonstrates incremental value at fixed cost.

## 10 · Decision for Phase 3

The feature matrices, fixed cross-fitted columns and baseline evaluation are ready for a separately authorized GraphSAGE experiment. Start with the same 17 local columns, worlds, eligibility and review budgets. Compare improvements on settlement exposure, cycle recall and actual groups recovered. Include the 25-column tree benchmarks and unchanged discovery order. A separate distribution-hub queue still needs a reviewed operating policy.

Treat validation as used for comparison. Preserve the test and shift worlds. Future meta-model evaluation must repeat any base-model selection inside its own fitting splits. Using the selected columns and reporting the same selection folds as an unbiased ensemble assessment would overstate performance. Keep the known final-day simulation effect, missing transfers and cohort biases visible.

[Experiment replay and tests](../../analysis/phase2/README.md) · [Environment](environment.json) · [Aggregate diagnostics](diagnostics.json) · [Ranking data](rings.json) · [Ablations](ablation.json) · [Attributions](explain.json) · [Transfer](transfer.json)
