# Phase 5 | Can Relay-v3 support an investigation queue?

**Decision — keep the models offline.** The frozen weighted hybrid improved account ranking on independent synthetic worlds. Most alerts at the tested operating points still concern legitimate settlements. The strict queue excludes distribution by construction. No tested combination meets the agreed screening criteria in both cohorts. Leave the current application unchanged.

[Model cards](model-cards.md) · [Engineering review](engineering.md) · [Protocol](protocol.md) · [Run inventory](audit.json) · [Reproduction](../../analysis/phase5/README.md)

## 1. What was tested

Models learned from worlds 001–036. Development comparisons used 037–048. We verified historical artifacts and reproduced development scores before locking the observation-only scorer. A second process reproduced every saved prediction, queue and witness record for 049–066. Both cohorts were sealed before a single authorized outcome join. No model fitting, recalibration, data generation or threshold optimization took place. The two cohorts are consumed for future research. The audit records local hashes and timestamps, without independent third-party attestation.

| Cohort | Worlds | Active | Eligible positives | Eligible negatives | Episodes | Strict matches | Structural matches |
|---|---|---:|---:|---:|---:|---:|---:|
| [Validation](validation.json) | 037–048 | 45,099 | 961 | 43,972 | 229 | 172 | 215 |
| [Independent](test.json) | 049–060 | 45,281 | 934 | 44,151 | 225 | 152 | 207 |
| [Shift](shift.json) | 061–066 | 21,779 | 342 | 21,305 | 115 | 52 | 88 |

All active accounts consume ranking capacity. Eligible metrics exclude passive recipients and unsupported collectors, 196 active accounts on test and 132 under shift. The aggregate files also report the original active-core target. Simulated episodes define truth. Different worlds share the same generator, feature assumptions and observation process. No customer data, investigator outcomes or external bank validation enter these estimates.

## 2. Account ranking and policy cost

[Executed account notebook](01-accounts.ipynb). AP is average precision. Matched AUC compares eligible positives against role-comparable legitimate participants. The last columns use an equal global budget of 1,802 flags on test and 901 on shift. AP and ROC use eligible accounts.

| Frozen score | Validation AP | Test AP | Test ROC | Test matched | Shift AP | Shift matched | Hits test / shift |
|---|---:|---:|---:|---:|---:|---:|---:|
| Phase 2 extended XGBoost | .2331 | .2006 | .9406 | .4809 | .1867 | .4930 | 384 / 164 |
| Recent GraphSAGE | .2502 | .2405 | .9548 | .5122 | .1980 | .4571 | 476 / 195 |
| Profile GraphSAGE | .2575 | .2510 | .9591 | .5127 | .2044 | .4573 | 488 / 212 |
| Device-free tree | .3226 | .2584 | .9563 | .4832 | .2407 | .4996 | 498 / 244 |
| Weighted hybrid | .3188 | .2733 | .9669 | .4975 | .2481 | .4823 | 528 / 251 |
| Logistic hybrid | .3095 | .2716 | .9633 | .5001 | .2358 | .4773 | 532 / 244 |
| Shallow tree stack | .3101 | .2757 | .9659 | .5059 | .2410 | .4781 | 539 / 245 |

![Average precision and uncertainty](account_ap.png)

The weighted blend gained .0148 AP over the device-free tree on independent worlds, with paired 95% interval [.0040, .0241]. Under shift the gain was .0074 [−.0086, .0221]. Logistic gained .0132 [−.0007, .0260] on test. These exploratory intervals resample entire worlds 1,000 times without multiplicity adjustment. Six shift worlds give limited resolution. The shallow stack's higher test point estimate earns no automatic promotion.

**Why accuracy misleads.** Always predicting benign achieves 97.93% independent accuracy and misses all 934 eligible positives. The logistic policy achieves 96.81% accuracy with 342 hits, 592 misses, 847 false positives and 43,304 true negatives. Its precision is 28.76%, recall 36.62% and F1 .322. Matched AUC near .50 despite .963 overall ROC indicates that the strongest separation comes from easier negatives. Matching within worlds on incoming and outgoing counts gives .513 for logistic and .512 for weighted.

| Stored 2% training policy | Test hits / FP | Shift hits / FP | Test flagged | Shift flagged |
|---|---:|---:|---:|---:|
| Device-free at .28750 | 322 / 867 | 121 / 258 | 1,189 | 379 |
| Logistic at .28147 | 342 / 847 | 112 / 310 | 1,189 | 422 |
| Weighted at .49269 | 147 / 377 | 44 / 144 | 524 | 188 |

![Training-derived operating policies](settlements.png)

Each model has its own training-derived cutoff. The 2% label describes the training constraint. On test, logistic flags 847 of 2,785 settlement participants (30.4%) and 846 of 2,297 matched controls (36.8%). The cohorts overlap. All 310 shift false positives are settlements too. The lower weighted FP count comes with only 15.7% test recall. At a retrospective 45% recall the tree, logistic and blend would require 1,089, 1,019 and 1,041 false positives. At 849/961 recall these rise to 3,289, 2,682 and 2,217. These diagnostic prefixes cannot determine future thresholds.

## 3. Ring recovery at a fixed review capacity

[Executed queue notebook](02-rings.ipynb). At each budget we rematch proposed groups one to one using family, time, payment evidence and core overlap. Exposure counts unique benign core accounts within world. It differs from both unmatched proposals and individual-model false positives.

| Queue | Test hits at 10 | Test hits at 25 | Test benign at 25 | Shift hits at 10 | Shift hits at 25 | Shift benign at 25 |
|---|---:|---:|---:|---:|---:|---:|
| Relay expert only | 18 | 38 | 806 | 4 | 14 | 312 |
| Phase 2 extended | 30 | 68 | 1,113 | 17 | 37 | 412 |
| Profile GraphSAGE | 27 | 70 | 1,098 | 10 | 41 | 415 |
| Candidate tree | 29 | 67 | 1,098 | 18 | 42 | 420 |
| Direct rank fusion | 28 | 77 | 1,117 | 17 | 42 | 418 |
| Direct logistic | 29 | 77 | 1,103 | 18 | 41 | 427 |
| Direct weighted | 35 | 73 | 1,112 | 21 | 44 | 410 |

![Review capacity and discovery ceilings](queues.png)

Logistic recovered 77 of 225 episodes from 300 reviews (25.7% precision, 34.2% recall). Of 1,103 benign accounts exposed, 1,096 were settlements. Compared with the candidate tree, the gain was ten episodes [0, 20] and five additional benign accounts. Rank fusion gained ten [−2, 22] with 19 more benign accounts. Under shift the logistic difference was −1 [−3, 0]. A secondary tree seed reached 78 test recoveries. No retrospective selection is justified.

![Family coverage](families.png)

**Separate discovery failures from ranking failures.** On test the strict generator finds 113/120 relays, 39/49 cycles and 0/56 distributions. Of the 148 episodes missed by logistic at 25, 73 are outside strict discovery and 75 are the remaining gap to its ceiling. The selected groups recover 56 relays and 21 cycles. The account model still finds 17 eligible distribution participants. Structural discovery identifies 55 distribution leads, falling to 36/44 under shift. A separate profile-ranked single-core queue at 25 recovers 55 and 31 respectively. It uses 241 and 141 additional reviews and contextual membership. Adding these hits would mix targets and increase the budget.

## 4. Distribution shift

[Executed shift notebook](03-shift.ipynb). The simulator changes family probabilities, observation delays and missingness together. Test has 120/225 relays versus 24/115 on shift. The share of eligible positives falls from 2.07% to 1.58%. Mean payments per world fall from 56,344 to 51,589 and incoming counts per active account from 1.853 to 1.736. The 95th percentile weighted score falls from .384 to .255. These simultaneous changes prevent a single-cause attribution.

![World composition and score variation](mix.png)

Strict coverage drops from 67.6% to 45.2%. The shift logistic queue nevertheless recovers 41 of 115 episodes. A fixed 25 reviews per world covers more of a smaller proposal pool. A modest increase in pooled recall gives no assurance of stable family behavior. Logistic account recall for eligible relay participants falls from 234/676 to 22/115. Cycle recall moves from 91/202 to 77/183.

![Frozen reliability curves](calibration.png)

The weighted score's test Brier error falls from .02097 to .01614 with Platt mapping and .01573 with isotonic mapping. Corresponding shift values are .01668, .01277 and .01248. Logistic isotonic achieves .01571 and .01248. Calibration cannot supply missing evidence of legitimate business purpose. No score is approved as a customer fraud probability.

## 5. Release review

The [frozen criteria](protocol.md) fail on independent AP, matched AUC, detection yield, false positives, group recovery, precision, exposure and family coverage. Shift also fails the joint screen. Independent testing is complete. Operational approval remains blocked. The next engineering milestone is a local, read-only, synthetic investigation replay with a trained graph ranker, traceable evidence and an explicit unavailable state.

[Executed engineering notebook](04-engineering.ipynb) · [Deployment gap assessment](engineering.md)

![Local batch timing](latency.png)

Aggregate field guide — individual policies include full and eligible confusion matrices, F1, F2, balanced accuracy, MCC and cohort triples of eligible flags, eligible population and benign flags. Intervals are estimate, lower and upper. Queue deltas use the candidate tree. Direct group AP uses canonical full-discovery assignments while workload metrics rematch. Score bins for ranks describe empirical behavior only. The primary comparisons above take precedence over the exploratory branches in the JSON files.
