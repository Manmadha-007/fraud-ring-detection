# Relay-v3 · Does graph learning improve fraud-ring investigations?

**Phase 3 decision · Keep the current release policy. Defer stacking.** Explicit group features improved account ranking on these synthetic validation worlds. Direct group scoring offers a useful challenger for investigation triage. No approach met the full recovery, exposure and matched-settlement targets.

At 25 reviews per world, direct candidate XGBoost found **85 of 229 episodes** and exposed **1,037 legitimate core accounts**. Phase 2 XGBoost found 78 and exposed 1,088. The challenger recovered 14 additional cycles while losing seven relays. Its advantage in total recoveries remains uncertain. At 10 reviews both found 38. The strongest account model recovered only 72 groups at 25 reviews under the required top-two rule.

|Research gate|Validation evidence|Decision|
|---|---|---|
|Account AP ≥ .260|.2955 with observed group features, .2502 best graph variant|Pass for account tree|
|Matched settlement AUC ≥ .600|.5201 best among account models|Miss|
|Cycle recall ≥ 45% at 1,802 flags|130/209 with group features, 127/209 directional, 71/209 reference|Pass|
|43 and 90 groups at 10 and 25|Best observed 38 and 87 across methods|Miss both|
|30% group precision at 25|87/300 = 29% for temporal features alone|Miss|
|At most 1,088 benign accounts at 25|1,037 with candidate XGBoost, 1,097 directional|Mixed|

These best results come from different methods. No combined system was trained. Validation has now informed research decisions and cannot provide an independent launch estimate.

## Evidence and scope

The [pre-training audit](audit.md) checked 66 Phase 2 artifacts, source manifests, graph and target inventories, masks, feature order, account joins and fold alignment. The validation replay also compared Phase 2 queue counts at each common budget. See [audit details](audit.json).

Refined Relay-v3 worlds 001–036 supplied training examples, with six consecutive blocks of six worlds. Worlds 037–048 supplied validation. Worlds 049–060 and 061–066 stayed reserved. No frozen source, candidate search, contractual threshold or application path changed. All results are offline simulations. The 12 validation worlds contain 45,099 active accounts and 229 episodes. The main account denominator has 961 eligible positives and 43,972 negatives. Passive recipients (134) and unsupported collectors (32) are omitted from the primary loss and metrics. Two other core accounts are inactive. All active accounts still receive scores.

### Is there enough information?

The selected Phase 2 XGBoost achieves .9466 ROC area against all eligible negatives, .5808 against broad settlement and .5099 against 2,304 comparable legitimate participants. Forest and logistic regression reach .5150 and .5130 on the last task. Restricting XGBoost to the same world and exact day receipt and outgoing event counts gives .4893 across 23,396 comparison pairs. Within-world comparisons of matched group scores yield .5966 for relays, .5038 for cycles and .4781 for distribution collectors. These last comparisons use different units from the account-wide ROC.

![Discrimination by control population](controls.png)

The [generator](../../analysis/relay_v3/generate.py) uses shared family mechanisms. The refined branch overrides legacy class-dependent recurrence and delay choices with common schedules. Every group has a final-day event. Shared device assignment is attempted with probability .36 versus .30. Repeated history, device sharing and beneficiary sharing achieve only .5082, .5084 and .5091 against matched roles. A model can recognize coordinated activity without identifying intent. These comparisons support an information limit in the current observations. They do not prove that every possible representation will fail.

## Observed graph and candidate construction

Each world has 6,000 account nodes. Use eight days of events available by cutoff and last-day activity. Retain every directed transfer with its timestamp, amount and witness key. Withdrawals remain separate from inter-account edges. The graph builder checks temporal availability, opening dates and reference validity. World keys, account identifiers, simulator fields, planted roles and masks never become model features.

    Observations → graph and local features → fold encoders → account scores
                 → temporal search → consolidated proposals → group features
    Private matching → training labels or offline evaluation only
    Review budget → selected proposals → new one-to-one assignment

Deterministic discovery retains the final proposals after existing caps, merging and maximality checks. Private rows retain a stable proposal key, family, hub, core, context, graph indices, interval and ordered witnesses. A private matching step requires same family, overlapping intervals, a shared transfer and Jaccard overlap of at least .5. Maximum-cardinality assignment favors stronger overlap. Structural membership includes passive members where appropriate. The strict queue uses at least two active core accounts and core overlap.

|Strict candidates|Positive|Ambiguous|Matched control|Other background|
|---|---:|---:|---:|---:|
|Training|488|95|1,223|1,505|
|Validation|172|41|414|553|

Only one assigned proposal per episode supplies a positive. Unassigned proposals touching a planted core or witness are ambiguous and excluded from supervised classification. Remaining control matches and background act as negatives. Missing evidence and unobserved overlap can contaminate background. All proposals remain available to ranking. The separate single-core lane contains 794 training and 236 validation proposals.

![Training candidate distributions](features.png)

The 28 observed features cover size, context, density, path count, cycle and exit evidence, neighborhood diversity, timing, forwarding speed, concentration, net transfer balance, amount variation, previous-day recurrence and reference coverage. Balance compares individual observed legs and does not reconstruct a ledger. Missing associations can resemble a genuine absence. See the [feature definitions](../../analysis/phase3/candidates.py) and [training quantiles](candidates.json).

## Candidate learning

Logistic regression uses standardized inputs. A shallow forest tests nonlinear effects with bagging. The main candidate tree uses 60 boosting rounds at depth three. Block experiments use the same preset. The upstream Phase 2 extension uses mean and maximum of the fixed base XGBoost scores with out-of-fold inputs on training rows. Pairwise logistic ranking contrasts positive and negative candidates within world and family in both directions. Its cross-family scale is weak, recovering only one cycle at 25 reviews. Binary metrics use 1,139 resolved validation examples including 172 positives. Control ROC restricts negatives to 414 matched groups.

| Candidate method | AP | ROC | Matched control ROC |
| --- | ---: | ---: | ---: |
| candidate_lr | 0.3128 | 0.7998 | 0.5382 |
| candidate_pair | 0.2725 | 0.7624 | 0.4921 |
| candidate_rf | 0.3330 | 0.7935 | 0.5346 |
| candidate_xgb | 0.3354 | 0.7971 | 0.5469 |
| embed_combined | 0.2846 | 0.7817 | 0.5325 |
| embed_max | 0.2948 | 0.7879 | 0.5473 |
| embed_mean | 0.2779 | 0.7636 | 0.5167 |
| financial | 0.2620 | 0.7623 | 0.4836 |
| fusion | 0.2817 | 0.7868 | 0.5199 |
| history | 0.3053 | 0.7895 | 0.5360 |
| links | 0.3252 | 0.7692 | 0.5558 |
| no_links | 0.3153 | 0.7783 | 0.5002 |
| structure | 0.3137 | 0.7916 | 0.5541 |
| temporal | 0.3071 | 0.7747 | 0.5726 |
| with_phase2 | 0.2878 | 0.7748 | 0.4966 |
| tuned | 0.3165 | 0.7860 | 0.5219 |

![Candidate model discrimination](classifiers.png)

Removing association features lowered candidate AP from .335 to .315. The one-block link result is vulnerable to the generator's device assignment rule and missing feeds. The added Phase 2 scores and graph fusion both reduced AP. Six additional tree configurations were evaluated using training-world out-of-fold recovery summed at 10 and 25, breaking ties by AP. The selected depth-four, 80-tree model reached .3165 on validation, below the original preset. [Search results](search.json) retain the losses as well as improvements.

## GraphSAGE and optimization

G1 and G2 use the Phase 2 local 17-feature and extended 25-feature XGBoost views. G3 is a feature-only MLP. G4 uses incoming means. G5 concatenates self, incoming and outgoing means at both layers. It already counts every repeated transfer, so G7 is the same run. G6 counts each unique neighbor once. G8 weights messages by recency with a 24-hour half-life. The optional relation model adds separate quality-weighted account projections through devices and beneficiaries, excluding self. It can amplify widely shared infrastructure. Missing relations and isolated neighborhoods contribute zero messages. This is a projection experiment, without learned reference-node states.

The CPU implementation uses NumPy and SciPy sparse matrices with explicit backpropagation. Widths are 128 then 64, with ReLU, 30% dropout and a scalar logit. Weighted binary cross-entropy uses the eligible fitting-set negative to positive ratio. AdamW uses .001 learning rate and .01 decay on weight matrices. Each step processes one whole world. Seed 3089 plus fold controls initialization, dropout and world order. Standardization uses only the 24 fitting worlds. Six inner worlds select checkpoints by AP and six other worlds receive held-out predictions. Average the six probability outputs on external validation. The preset allows ten epochs and patience three. The compact network uses widths 64 and 32. Frequent best epochs at the cap justified a 35-epoch run with patience five. That run improved directional AP from .2358 to .2489. Its matched control AUC remained .5072.

In a [frozen relation stress test](robustness.json), removing all device and beneficiary messages changed AP from .2362 to .2355 and matched AUC from .5087 to .5131. Removing only references shared by more than five distinct accounts yielded .2362 and .5105. Average absolute score movement was .0151 and .0094 respectively. This probes missing links on the same validation worlds. It does not simulate new fraud behavior.

![Training and inner validation](training.png)

For group embeddings, each encoder has its own standardized logistic head fitted only on its six unseen training worlds. Each head evaluates validation in that encoder's coordinates. Average scores across heads. Mean, maximum and mean plus maximum plus standard deviation are separate experiments. Fusion adds the observed candidate columns. This limits the labeled data available per head but avoids pooling unaligned axes.

![Embedding densities on held training worlds](embeddings.png)

The additional account tree, **motif**, augments 25 extended columns with counts of membership in each proposal family and maxima of 27 unsigned proposal features. Core membership alone contributes, including single-core hubs. Six training-only configurations were compared by pooled out-of-fold AP. Depth two, 200 trees and minimum child weight three won. The selected model is refit on 36 training worlds. This tests added feature engineering and tuning together. A model selected with the same folds has optimistic development scores. Training and validation never share worlds.

## Account results

| Account model | OOF AP | AP | ROC | Role AUC | Precision | Recall | F1 | F2 | MCC | Balanced accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| extended_lr_alt | 0.1631 | 0.1829 | 0.9316 | 0.5130 | 0.1741 | 0.5609 | 0.2657 | 0.3883 | 0.2871 | 0.7514 |
| extended_rf_base | 0.2142 | 0.2288 | 0.9457 | 0.5150 | 0.2326 | 0.4974 | 0.3170 | 0.4052 | 0.3196 | 0.7308 |
| local_xgb_alt | 0.1986 | 0.2186 | 0.9418 | 0.5114 | 0.2209 | 0.5234 | 0.3107 | 0.4109 | 0.3186 | 0.7415 |
| extended_xgb_alt | 0.2166 | 0.2331 | 0.9466 | 0.5099 | 0.2383 | 0.4464 | 0.3108 | 0.3800 | 0.3063 | 0.7076 |
| directed | 0.2189 | 0.2358 | 0.9457 | 0.5109 | 0.2614 | 0.4662 | 0.3350 | 0.4030 | 0.3304 | 0.7187 |
| self | 0.1549 | 0.1801 | 0.9289 | 0.5102 | 0.2011 | 0.3715 | 0.2610 | 0.3177 | 0.2520 | 0.6696 |
| standard | 0.1873 | 0.2108 | 0.9353 | 0.5167 | 0.2566 | 0.4350 | 0.3228 | 0.3819 | 0.3153 | 0.7037 |
| unique | 0.2341 | 0.2488 | 0.9531 | 0.5131 | 0.2629 | 0.5619 | 0.3582 | 0.4578 | 0.3654 | 0.7637 |
| recent | 0.2273 | 0.2502 | 0.9529 | 0.5201 | 0.2628 | 0.5401 | 0.3535 | 0.4460 | 0.3578 | 0.7535 |
| relations | 0.2203 | 0.2362 | 0.9448 | 0.5087 | 0.2744 | 0.3652 | 0.3134 | 0.3426 | 0.2994 | 0.6721 |
| compact | 0.1979 | 0.2241 | 0.9378 | 0.5162 | 0.2509 | 0.4256 | 0.3157 | 0.3736 | 0.3078 | 0.6989 |
| long | 0.2250 | 0.2489 | 0.9522 | 0.5072 | 0.2656 | 0.5140 | 0.3502 | 0.4330 | 0.3508 | 0.7415 |
| motif | 0.2639 | 0.2955 | 0.9624 | 0.5176 | 0.2907 | 0.8835 | 0.4374 | 0.6275 | 0.4908 | 0.9182 |

![Account ablations](ablations.png)

Message passing helps over the feature-only network. The best graph AP is .2502 for recency weighting. Compact capacity, longer training and separate relation channels do not close the settlement gap. The stronger motif tree gains .0623 AP over extended XGBoost on validation. Distinguishing the broad population from candidates explains much of the gain.

| Model | Threshold | TN | FP | FN | TP | Accuracy | All flags | All-active AP | Raw Brier | Calibrated Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| extended_lr_alt | 0.0923 | 41415 | 2557 | 422 | 539 | 0.9337 | 3107 | 0.1760 | 0.0187 | 0.0187 |
| extended_rf_base | 0.1386 | 42395 | 1577 | 483 | 478 | 0.9542 | 2057 | 0.2121 | 0.0179 | 0.0178 |
| local_xgb_alt | 0.1279 | 42198 | 1774 | 458 | 503 | 0.9503 | 2281 | 0.2036 | 0.0181 | 0.0181 |
| extended_xgb_alt | 0.1398 | 42601 | 1371 | 532 | 429 | 0.9576 | 1802 | 0.2164 | 0.0180 | 0.0179 |
| directed | 0.8433 | 42706 | 1266 | 513 | 448 | 0.9604 | 1719 | 0.2225 | 0.0881 | 0.0181 |
| self | 0.8175 | 42554 | 1418 | 604 | 357 | 0.9550 | 1777 | 0.1696 | 0.1180 | 0.0188 |
| standard | 0.8595 | 42761 | 1211 | 543 | 418 | 0.9610 | 1639 | 0.2010 | 0.1174 | 0.0184 |
| unique | 0.8415 | 42458 | 1514 | 421 | 540 | 0.9569 | 2060 | 0.2332 | 0.0802 | 0.0179 |
| recent | 0.8595 | 42516 | 1456 | 442 | 519 | 0.9578 | 1980 | 0.2351 | 0.0863 | 0.0178 |
| relations | 0.8800 | 43044 | 928 | 610 | 351 | 0.9658 | 1284 | 0.2247 | 0.0845 | 0.0181 |
| compact | 0.8338 | 42751 | 1221 | 552 | 409 | 0.9605 | 1634 | 0.2126 | 0.0988 | 0.0184 |
| long | 0.8582 | 42606 | 1366 | 467 | 494 | 0.9592 | 1864 | 0.2325 | 0.0815 | 0.0178 |
| motif | 0.1175 | 41900 | 2072 | 112 | 849 | 0.9514 | 2922 | 0.2671 | 0.0160 | 0.0160 |

Each cutoff maximizes eligible F1 on pooled training out-of-fold scores. Ties are included. Counts refer to eligible accounts, while all flags and all-active AP include excluded active roles under the original target. The raw and calibrated Brier scores use eligible accounts. Calibration fits a logistic map on clipped out-of-fold logits only, reported separately from ranking. The weighted graph scores need calibration. Their raw values should not be interpreted as fraud probabilities.

An always-negative classifier achieves **97.86% eligible accuracy** and zero recall. Motif reaches 95.14% accuracy, 29.07% precision and 88.35% recall with 2,922 flags. Phase 2 uses 1,802 flags. At a common 1,802 highest scores across validation, motif exposes 1,256 benign accounts against 1,371. This comparison fixes total workload retrospectively and uses stable order for ties. It is separate from the per-world group budgets.

| Model | Relay / 707 | Cycle / 209 | Hub / 45 | Settlement / 2,777 | Cycles at 1,802 flags | Benign at 1,802 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| extended_lr_alt | 397 | 106 | 36 | 1301 | 59 | 1447 |
| extended_rf_base | 359 | 88 | 31 | 1123 | 76 | 1374 |
| local_xgb_alt | 390 | 84 | 29 | 1196 | 68 | 1380 |
| extended_xgb_alt | 333 | 71 | 25 | 1013 | 71 | 1371 |
| directed | 301 | 119 | 28 | 1053 | 127 | 1331 |
| self | 258 | 68 | 31 | 841 | 70 | 1437 |
| standard | 277 | 118 | 23 | 903 | 125 | 1343 |
| unique | 367 | 139 | 34 | 1243 | 129 | 1307 |
| recent | 361 | 127 | 31 | 1215 | 124 | 1311 |
| relations | 228 | 101 | 22 | 819 | 131 | 1324 |
| compact | 265 | 119 | 25 | 919 | 126 | 1364 |
| long | 333 | 130 | 31 | 1184 | 127 | 1320 |
| motif | 614 | 193 | 42 | 1964 | 130 | 1256 |

![ROC, precision and recall, family results](curves.png)

![Legitimate account flag rates by cohort](errors.png)

Motif misses 112 eligible positives at its F1 cutoff, compared with 532 for Phase 2. Its 2,072 false positives include 1,964 settlement accounts. At matched burden, cycle recall rises from 33.97% to 62.20%. The broad recall gain at the fitted cutoff requires a larger review team. Overlapping cohorts must not be added together.

## Ring recovery at fixed review capacity

Structural discovery matches 215/229 episodes from 1,416 candidates. Strict eligibility retains 1,180 proposals and 172 matches, comprising 123/131 relays, 49/53 cycles and no distributions. Eight relays, four cycles and two distributions are absent even structurally. Another 43 distributions fall outside the two-core contract. A perfect strict ordering could recover at most 89 at ten and 161 at 25 after world caps.

The contractual priority is the average of the two highest unrounded core predictions, with witness sequence as the tie breaker. Mean, maximum, direct classifiers and learned group scores are offline alternatives. Each budget selects independently within each world and repeats the one-to-one assignment. Precision divides by actual reviews, recall by all 229 episodes. Exposure counts unique benign core accounts per world. Hubs are the subset in merchant, processor, subscription or e-commerce cohorts. Duplicates count individually matchable proposals beyond unique matches. The final five columns refer to 25 reviews per world.

| Method | Hits 10 | P10 | R10 | Benign 10 | Hits 25 | P25 | R25 | F1 25 | Benign 25 | Hubs | Duplicates | Miss | Relay | Cycle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| candidate_lr | 30 | 0.2500 | 0.1310 | 537 | 87 | 0.2900 | 0.3799 | 0.3289 | 1120 | 59 | 0 | 142 | 58 | 29 |
| candidate_pair | 27 | 0.2250 | 0.1179 | 555 | 81 | 0.2700 | 0.3537 | 0.3062 | 1172 | 59 | 0 | 148 | 80 | 1 |
| candidate_rf | 37 | 0.3083 | 0.1616 | 371 | 82 | 0.2733 | 0.3581 | 0.3100 | 1100 | 55 | 0 | 147 | 52 | 30 |
| candidate_xgb | 38 | 0.3167 | 0.1659 | 398 | 85 | 0.2833 | 0.3712 | 0.3214 | 1037 | 49 | 1 | 144 | 57 | 28 |
| compact | 32 | 0.2667 | 0.1397 | 445 | 81 | 0.2700 | 0.3537 | 0.3062 | 1085 | 58 | 3 | 148 | 54 | 27 |
| directed | 33 | 0.2750 | 0.1441 | 475 | 80 | 0.2667 | 0.3493 | 0.3025 | 1097 | 54 | 2 | 149 | 55 | 25 |
| directed_max | 31 | 0.2583 | 0.1354 | 448 | 77 | 0.2567 | 0.3362 | 0.2911 | 1063 | 56 | 1 | 152 | 57 | 20 |
| directed_mean | 29 | 0.2417 | 0.1266 | 422 | 76 | 0.2533 | 0.3319 | 0.2873 | 991 | 44 | 0 | 153 | 42 | 34 |
| embed_combined | 30 | 0.2500 | 0.1310 | 478 | 85 | 0.2833 | 0.3712 | 0.3214 | 1082 | 58 | 2 | 144 | 61 | 24 |
| embed_max | 33 | 0.2750 | 0.1441 | 458 | 81 | 0.2700 | 0.3537 | 0.3062 | 1092 | 57 | 2 | 148 | 57 | 24 |
| embed_mean | 28 | 0.2333 | 0.1223 | 405 | 79 | 0.2633 | 0.3450 | 0.2987 | 990 | 49 | 0 | 150 | 47 | 32 |
| extended_lr_alt | 34 | 0.2833 | 0.1485 | 429 | 75 | 0.2500 | 0.3275 | 0.2836 | 1033 | 41 | 2 | 154 | 58 | 17 |
| extended_rf_base | 34 | 0.2833 | 0.1485 | 452 | 79 | 0.2633 | 0.3450 | 0.2987 | 1097 | 57 | 0 | 150 | 64 | 15 |
| extended_xgb_alt | 38 | 0.3167 | 0.1659 | 413 | 78 | 0.2600 | 0.3406 | 0.2949 | 1088 | 53 | 3 | 151 | 64 | 14 |
| extended_xgb_alt_max | 37 | 0.3083 | 0.1616 | 387 | 75 | 0.2500 | 0.3275 | 0.2836 | 1034 | 53 | 3 | 154 | 55 | 20 |
| extended_xgb_alt_mean | 35 | 0.2917 | 0.1528 | 359 | 77 | 0.2567 | 0.3362 | 0.2911 | 986 | 34 | 2 | 152 | 59 | 18 |
| financial | 22 | 0.1833 | 0.0961 | 505 | 73 | 0.2433 | 0.3188 | 0.2760 | 1137 | 69 | 1 | 156 | 50 | 23 |
| fusion | 22 | 0.1833 | 0.0961 | 534 | 81 | 0.2700 | 0.3537 | 0.3062 | 1116 | 55 | 1 | 148 | 55 | 26 |
| history | 33 | 0.2750 | 0.1441 | 390 | 81 | 0.2700 | 0.3537 | 0.3062 | 1000 | 46 | 0 | 148 | 54 | 27 |
| links | 38 | 0.3167 | 0.1659 | 410 | 84 | 0.2800 | 0.3668 | 0.3176 | 1032 | 67 | 1 | 145 | 61 | 23 |
| local_xgb_alt | 32 | 0.2667 | 0.1397 | 454 | 85 | 0.2833 | 0.3712 | 0.3214 | 1084 | 52 | 1 | 144 | 72 | 13 |
| long | 34 | 0.2833 | 0.1485 | 460 | 82 | 0.2733 | 0.3581 | 0.3100 | 1098 | 52 | 1 | 147 | 61 | 21 |
| long_max | 34 | 0.2833 | 0.1485 | 446 | 77 | 0.2567 | 0.3362 | 0.2911 | 1056 | 53 | 1 | 152 | 58 | 19 |
| long_mean | 32 | 0.2667 | 0.1397 | 406 | 75 | 0.2500 | 0.3275 | 0.2836 | 1001 | 45 | 0 | 154 | 46 | 29 |
| motif | 37 | 0.3083 | 0.1616 | 372 | 72 | 0.2400 | 0.3144 | 0.2722 | 1059 | 61 | 4 | 157 | 51 | 21 |
| no_links | 34 | 0.2833 | 0.1485 | 419 | 77 | 0.2567 | 0.3362 | 0.2911 | 1091 | 54 | 1 | 152 | 49 | 28 |
| order | 37 | 0.3083 | 0.1616 | 590 | 81 | 0.2700 | 0.3537 | 0.3062 | 1227 | 68 | 1 | 148 | 77 | 4 |
| recent | 34 | 0.2833 | 0.1485 | 467 | 84 | 0.2800 | 0.3668 | 0.3176 | 1094 | 50 | 1 | 145 | 56 | 28 |
| relations | 35 | 0.2917 | 0.1528 | 445 | 81 | 0.2700 | 0.3537 | 0.3062 | 1077 | 53 | 2 | 148 | 56 | 25 |
| self | 32 | 0.2667 | 0.1397 | 466 | 80 | 0.2667 | 0.3493 | 0.3025 | 1046 | 48 | 1 | 149 | 64 | 16 |
| standard | 31 | 0.2583 | 0.1354 | 486 | 78 | 0.2600 | 0.3406 | 0.2949 | 1091 | 59 | 2 | 151 | 51 | 27 |
| structure | 31 | 0.2583 | 0.1354 | 395 | 82 | 0.2733 | 0.3581 | 0.3100 | 1035 | 57 | 2 | 147 | 48 | 34 |
| temporal | 37 | 0.3083 | 0.1616 | 467 | 87 | 0.2900 | 0.3799 | 0.3289 | 1067 | 55 | 2 | 142 | 67 | 20 |
| tuned | 34 | 0.2833 | 0.1485 | 406 | 76 | 0.2533 | 0.3319 | 0.2873 | 1079 | 52 | 2 | 153 | 48 | 28 |
| unique | 32 | 0.2667 | 0.1397 | 485 | 78 | 0.2600 | 0.3406 | 0.2949 | 1111 | 50 | 2 | 151 | 53 | 25 |
| with_phase2 | 31 | 0.2583 | 0.1354 | 401 | 73 | 0.2433 | 0.3188 | 0.2760 | 1082 | 56 | 2 | 156 | 47 | 26 |
| workload | 34 | 0.2833 | 0.1485 | 285 | 75 | 0.2500 | 0.3275 | 0.2836 | 800 | 42 | 0 | 154 | 43 | 32 |

![Review curves and training times](budgets.png)

The temporal-only tree and candidate logistic model tied at 87 recoveries. The temporal tree exposed 1,067 legitimate accounts against 1,120 for logistic regression. Candidate XGBoost offers a different balance at both budgets. Its 85 recoveries at 25 leave 144 misses including 57 outside strict eligibility and 87 lost to ranking. Of 1,037 benign core accounts exposed, 1,028 were settlement participants. A review hit therefore cannot justify automatically penalizing everyone linked to it.

**Workload sensitivity.** Subtract a cost per observed core member from candidate XGBoost priority. Among eight costs, the training-only rule minimizes total unique accounts touched across both budgets while preserving at least 97% of the unadjusted out-of-fold hits at each. At .06 per member, training recoveries changed from 84/224 to 97/218. Validation changed from 38/85 to 34/75. Exposure fell to 285/800, but large relays lost coverage. This was an exploratory policy test after inspecting the initial results. Do not adopt the penalty. See the [complete grid](workload.json).

**Separate comparisons.** At 25 in the relay-only queue the frozen transparent formula recovers 36/131, discovery order 78, Phase 2 XGBoost 77, directional 72 and candidate XGBoost 81. The formula is only defined for relays. In a separate distribution queue the directional model keeps one proposal per hub and recovers 30/45 in 120 reviews or 43/45 in 225 reviews at the two caps. It exposes 89 or 180 benign hubs respectively, counting all legitimate single-core accounts. These are additional reviews. Passive recipients are never promoted to satisfy the multi-account rule. [All queue metrics and intervals](queues.json) include the two separate comparisons.

## Uncertainty and generalization

Paired percentile intervals resample whole validation worlds together for both methods. With 1,000 draws recomputing pooled account metrics, the motif AP change versus Phase 2 is **+.0623** with 95% interval **+.0245 to +.1001**. The matched AUC change spans −.0290 to +.0364. Recency GraphSAGE AP change spans −.0027 to +.0349. Individual-world motif AP ranges from .039 to .517, compared with .035 to .412 for Phase 2. [Account intervals](uncertainty.json) and [world metrics](accounts.json) show the variability.

With 10,000 paired resamples of the 12 worlds at 25 reviews, candidate XGBoost gains seven hits versus Phase 2 (−9 to +23) and reduces benign exposure by 51 (−130 to +29). Versus discovery order it gains four (−13 to +25) and reduces exposure by 190 (−286 to −112). At ten reviews its gain versus Phase 2 is zero (−9 to +7). At 25, the workload penalty reduces exposure by 288 versus Phase 2 (−379 to −200) with three fewer hits (−14 to +8). No non-inferiority claim follows. Intervals describe these fixed fits, excluding refitting, seed uncertainty and correction for multiple comparisons.

|Validation world in sequence|1|2|3|4|5|6|7|8|9|10|11|12|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|Discovery hits at 25|2|6|8|3|8|12|2|6|12|1|9|12|
|Phase 2 XGBoost|1|7|12|2|6|9|2|7|12|1|7|12|
|Directional|1|5|13|2|9|9|2|6|11|2|8|12|
|Candidate XGBoost|1|4|16|2|6|14|2|6|9|2|8|15|

## Evidence for investigators

![Shared two-path transaction topology](evidence.png)

The same observed geometry appears in both classes. The first fold's six held training worlds contain six positive and 21 matched control examples of the illustrated two-path pattern. With local features fixed, removing final-day messages shifts directional scores by .167 on average in absolute value for eligible positives, .130 for controls and .027 for active accounts overall. This is an intervention on message channels, with no causal interpretation. Reviewers need the payment trail, chronology, shared reference quality and plausible business explanation. Replay exposes both top contributors, core, context and original witnesses privately. Public plots contain only aggregates.

## Compute and integrity

| Encoder | Best epochs | Fit s | Load ms | Forward ms | Peak MiB | Six files B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| directed | 10, 10, 10, 10, 10, 10 | 68.0600 | 1.9700 | 16.0100 | 215.2000 | 801828 |
| self | 9, 10, 9, 10, 10, 10 | 31.6800 | 1.7400 | 6.5600 | 215.2000 | 304068 |
| standard | 9, 10, 10, 10, 10, 10 | 48.8200 | 2.7300 | 11.5600 | 215.2000 | 552996 |
| unique | 10, 10, 10, 10, 10, 9 | 66.8500 | 2.8300 | 15.0900 | 215.9000 | 801780 |
| recent | 10, 10, 10, 8, 10, 9 | 73.9300 | 2.9000 | 15.0100 | 215.9000 | 801780 |
| relations | 10, 10, 10, 10, 9, 10 | 97.9400 | 2.9100 | 22.9900 | 264.6000 | 1299516 |
| compact | 10, 9, 10, 10, 10, 10 | 31.2200 | 2.3800 | 7.3700 | 264.6000 | 278028 |
| long | 33, 35, 34, 31, 34, 12 | 207.3500 | 2.6900 | 14.7700 | 216.2000 | 801732 |

Eight model families and 48 checkpoints consumed about 626 seconds of summed fit wall time on the local CPU. Fit excludes graph preparation and scoring. Forward time is the median of fold medians per 6,000-node graph with operators ready. Load is first checkpoint read in an existing Python process. Peak working set is cumulative for the training process and cannot isolate marginal model memory. File sizes include schema and transforms.

One observed-only directional replay loaded six checkpoints in 27 ms and took 456 ms from an in-memory snapshot through graph construction, prediction, discovery and ranking of 77 strict proposals. Peak process memory was about 190 MiB. This is a single CPU measurement with imports complete and possible filesystem caching. The candidate tree took about 33 ms to fit and 1.1 ms to score 1,180 prepared examples, occupying 73,941 bytes. Account feature search and refit took about 35 seconds. See [environment](environment.json), [heads](heads.json) and [replay timings](replay.json). No hosting capacity or production latency guarantee follows.

## External references and next decision

The earlier [verified comparison](../phase2/README.md) found Phase 2 XGBoost recall of .487 on revised v2 and .573 on original v3 training-world transfer checks, versus .446 on refined validation. These reference results predate Phase 3. The [eight-day graph comparison](../discovery/README.md) shows repeat shares around 83.2% in IBM HI/LI Small, 76.5% in refined v3, 74.6% in original v3 and 67.0% in revised v2. IBM supplies transaction flags, with 5,177/5,078,345 HI and 3,565/6,924,049 LI positives. Its labels, withdrawal semantics and observation conventions do not support this role-level comparison directly. No new supervised transfer fit or IBM ring score was attempted. None of these synthetic datasets establishes bank performance.

**Hold Phase 4.** Retain the mandatory GraphSAGE path and frozen release rule. Keep candidate XGBoost as a research comparator and the motif tree as an account benchmark. The fusion and cross-fitted extensions lack a demonstrated gain. Before any stacker, define an investigator-approved cost for false suspicion and missed families, collect independently adjudicated settlements with lawful historical context, check time stability and missing feeds, and predefine minimum recovery and exposure by family. Repeat base selection inside each training split for any future meta-model. Reserve independent testing for a separately authorized frozen policy. Keep automated adverse decisions and deployment out of scope.

## Reproduce and inspect

[Reproduction and inference guide](../../analysis/phase3/README.md) · [Phase 2 reference](../phase2/README.md)

1. [Information sufficiency](01-controls.ipynb)
2. [Candidate EDA](02-candidates.ipynb)
3. [Candidate classifiers](03-classifiers.ipynb)
4. [Directional training](04-training.ipynb)
5. [Graph ablations](05-ablations.ipynb)
6. [Group embeddings](06-embeddings.ipynb)
7. [Comparative evaluation](07-evaluation.ipynb)
8. [Investigation evidence](08-evidence.ipynb)
9. [Hybrid readiness](09-readiness.ipynb)

The notebooks regenerate the figures from aggregate experiment outputs. The Python modules perform the training, matching and private evaluation. Local checks cover directed and repeated edges, missing relations, isolated nodes, finite-difference gradients, time bounds, split integrity, mask and row alignment, ambiguous labels, duplicate handling, artifact integrity, reload, score sensitivity to weights and independence from truth.
