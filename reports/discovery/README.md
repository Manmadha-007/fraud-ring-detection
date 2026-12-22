# Relay-v3 · What can a payment graph actually recover?

**Use refined v3 to stress-test discovery and original v3 as the multi-family regression. Keep training paused.** The revised background makes planted activity harder to identify by timing alone. The same search finds 637 of 691 refined patterns. Only 462 have exact membership and all planted transfers. About one proposal in six matches, and the passive recipients of a distribution do not qualify for account referral.

[Simulator notebook](01-simulator.ipynb) · [Discovery notebook](02-discovery.ipynb) · [Methods and replay](../../analysis/discovery/README.md) · [Previous EDA](../eda-v3/README.md)

## 1 · Compare the populations first

The separate refined pack has 66 worlds, 396,000 accounts and 13,143,548 visible payments over 30 days. Its eight-day snapshots contain 3,679,412 of those payments. Only 36 training worlds contributed to development estimates. Original v3 also has 36 training worlds and revised v2 has 48. Fresh simulations change multiple mechanisms and seeds together. Differences cannot be attributed to any single edit.

The IBM AML reference uses the same two synthetic eight-day windows as the earlier EDA. We recomputed the graphs from the local observed files and checked agreement with the saved reference before comparing Relay. Values below are percentages. Each Relay world has equal weight here, so these means can differ from previous median summaries. Topology uses distinct directed pairs. Repeat share and endpoint concentration retain parallel non-loop events.

| Eight-day measure | IBM HI | IBM LI | Revised v2 | Original v3 | Refined v3 |
|---|---:|---:|---:|---:|---:|
| Endpoints held by busiest 1% | 13.14 | 13.14 | 13.99 | 17.45 | 12.71 |
| Directed pairs with reverse edge | 0.79 | 0.77 | 1.11 | 6.75 | 0.64 |
| Events repeating a pair | 83.22 | 83.23 | 67.00 | 74.59 | 76.48 |
| Accounts sending and receiving | 30.77 | 30.40 | 72.15 | 34.28 | 42.30 |
| Largest strongly connected component | 2.32 | 1.54 | 58.26 | 13.01 | 4.03 |
| Isolated accounts | 19.83 | 20.31 | 3.25 | 16.65 | 13.45 |
| Largest weakly connected component | 69.10 | 68.31 | 96.69 | 83.15 | 86.40 |

![Distances from the midpoint of the IBM windows](distance.png)

**Four gaps narrowed and three widened against original v3.** A wider merchant pool, stable counterparties, fewer scheduled reversals and more processor withdrawals reduced concentration and circular connectivity. Household payment pooling introduced ordinary pass-through activity. It also connected more accounts, leaving too many bidirectional accounts and too few isolates. The day-30 excess over the preceding daily mean fell from 13.58% to 11.62%. All labelled episodes still occur on the last day. A random transaction split would be misleading.

### How much work does the same detector create on IBM?

On 8 September 2022, the IBM files contained 482,773 and 657,938 transactions. We selected positive, non-self transfers with rupees on both sides, used bank-scoped accounts and treated timestamp as observed time. For this test only, we also removed Relay withdrawals **before** rerunning the search. Every row below uses the final consolidated proposal set.

| Source | Transfers | Relay | Cycle | Distribution | Proposals per 10,000 transfers |
|---|---:|---:|---:|---:|---:|
| IBM HI-Small | 17,741 | 0 | 0 | 10 | 5.64 |
| IBM LI-Small | 32,242 | 0 | 0 | 28 | 8.68 |
| Revised v2 | 120,441 | 2,002 | 1 | 278 | 189.39 |
| Original v3 | 239,348 | 1,507 | 485 | 608 | 108.63 |
| Refined v3 | 250,494 | 2,859 | 454 | 788 | 163.72 |

The refined workload is roughly 19–29 times the IBM slice. The narrow currency filter can break IBM paths. Relay deliberately plants many competing settlements and evaluates at their cutoff. Zero proposals in a family cannot establish absence of fraud. **IBM has no comparable role, group and exit truth in these files** so group precision, recall and F1 are unavailable. Neither simulator establishes performance in a bank.

## 2 · Did the simulator remove shortcuts?

We varied the cadence of earlier activity and the speed of groups independently of their labels, removed the fixed 35-minute clipping point in the revised schedule and introduced ordinary two-step payments. Exact-count matching compares active accounts within the same world with identical final-day incoming and outgoing counts. Each stratum contributes its smaller group size. Gaps are core minus comparison in percentage points.

| Diagnostic | Revised v2 | Original v3 | Refined v3 |
|---|---:|---:|---:|
| Forward within 15 minutes vs matched settlements | +17.21 | +9.54 | +0.92 |
| Forward within 15 minutes vs matched others | +43.19 | +36.74 | +8.98 |
| Prior outgoing pair vs matched others | −20.79 | −24.09 | −7.51 |
| Fractional amount vs matched others | −0.33 | −0.15 | −0.92 |
| Night events, witnesses vs background | +0.90 | +2.02 | −0.09 |
| Fractional payments, witnesses vs background | −0.19 | +1.16 | +3.36 |
| Joint signature distance vs settlement | 0.237 | 0.118 | 0.064 |
| Joint signature distance vs other | 0.669 | 0.756 | 0.667 |

![Matched forwarding and payment differences](shortcuts.png)

Refined matching covers 87.04% of core accounts against settlements and 97.08% against others. The last two rows are total variation distances on the existing eight binary indicators, from zero for identical distributions to one for no overlap. The strongest remaining concern is activity. **89.18% of active core accounts both send and receive, against 22.72% of ordinary accounts.** Matching discards this difference by construction. The fraction of core accounts missing device observations fell to 27.93%, compared with 27.08% of settlements and 23.61% of others. A shared-device requirement would still exclude 52.82% of episodes. Keep precision, reporting delays and simulator channel metadata out of the proposed model and test activity-only baselines.

## 3 · Which patterns survive discovery?

The search traces only settled, available payments in the final 24 hours. It accepts two or more independent paths of two to four transfers, a time-ordered closed loop of three to six transfers, or a funded fan-out to distinct recipients. It preserves actual evidence IDs. There is no requirement to invent an exit or a missing transfer.

The primary **pattern** comparison requires the correct family, overlapping time, a common planted transfer and membership Jaccard of at least 0.5. An optimal one-to-one assignment gives at most one credit per episode. Distribution membership here includes its observed recipient footprint. The **review** comparison separately requires two active core roles and matches only those roles. All planted episodes stay in the denominator. The difference matters because private truth counts distribution recipients as members even if the only evidence is a receipt.

| Training population | Patterns matched | Recall, 95% interval | Proposals | Precision, 95% interval | F1 | Exact recoveries |
|---|---:|---:|---:|---:|---:|---:|
| Revised v2 | 604/653 | 92.50% [90.40, 94.42] | 2,282 | 26.47% [25.32, 27.58] | 41.16% | 395 |
| Original v3 | 639/679 | 94.11% [91.83, 96.02] | 2,607 | 24.51% [20.07, 28.58] | 38.89% | 500 |
| Refined v3 | 637/691 | 92.19% [90.42, 93.96] | 4,105 | 15.52% [12.55, 18.36] | 26.56% | 462 |

Exact means membership equality and all planted transfer IDs present. Additional evidence is allowed. Intervals resample whole training worlds 5,000 times. They describe sampling variability across these worlds only. The search was developed with knowledge of the generator. None of these estimates is a held-out model score.

![Structural matches and complete membership by family](families.png)

| Family | Revised v2 | Original v3 | Refined v3 | Refined proposals | Refined precision | Refined exact |
|---|---:|---:|---:|---:|---:|---:|
| Relay | 604/653 | 363/386 | 350/374 (93.58%) | 2,857 | 12.25% | 207 |
| Cycle | No planted cycles | 132/143 | 138/157 (87.90%) | 454 | 30.40% | 132 |
| Distribution | No planted distributions | 144/150 | 149/160 (93.13%) | 794 | 18.77% | 123 |

Revised v2 produced one cycle and 279 distribution proposals without corresponding planted families. Those proposals count against overall precision. Across refined worlds the 2,507 unmatched relay proposals account for most of the 3,468 unmatched proposals. Improving relay selectivity would have the greatest effect on workload.

### Compare with the old relay probe on complete evidence

The previous probe required a visible exit and coverage of every planted leg through paths of up to three transfers. For the new search we counted episodes whose final relay proposal at the correct collector contains all planted witnesses including the exit. This is an evidence-coverage diagnostic, separate from the looser membership threshold.

| Complete relay evidence | Revised v2 | Original v3 | Refined v3 |
|---|---:|---:|---:|
| Previous exit probe | 344 | 159 | 133 |
| New consolidated search | 398 | 247 | 213 |

### What did pruning cost?

Each entry gives matched episodes / proposals. Raw search retains the time, amount, simple-path and greedy grouping rules. It disables the expansion caps. It is not an exhaustive enumeration of all subgraphs.

| Stage | Revised v2 | Original v3 | Refined v3 |
|---|---:|---:|---:|
| Before expansion caps | 605 / 11,317 | 639 / 11,359 | 638 / 12,392 |
| Bounded search | 605 / 11,315 | 639 / 11,359 | 638 / 12,392 |
| Overlap consolidation | 605 / 3,154 | 639 / 3,873 | 638 / 5,359 |
| Remove strictly nested traces | 604 / 2,282 | 639 / 2,607 | 637 / 4,105 |

Only five payout expansion options were truncated, all on v2. The cap did little in these populations. Nested suppression removed one match each on v2 and refined v3. It can absorb a correct small trace into an overly broad proposal. Preserve the pre-suppression counts in future comparisons.

| Evidence available | Revised v2 | Original v3 | Refined v3 |
|---|---:|---:|---:|
| Complete transfers and visible exit | 409/412 | 442/442 | 417/428 |
| Complete transfers and no planned exit | 106/106 | 142/142 | 158/161 |
| Complete transfers and hidden exit | 17/18 | 7/7 | 2/2 |
| At least one transfer missing | 72/117 | 48/88 | 60/100 |

Missing transfers account for 40 of the 54 refined misses. A partial match may survive when enough other transfers are visible. The two hidden-exit cases are too few for a robustness claim.

## 4 · What can be sent for review?

| Strict multi-account lane | Eligible proposals | Matches / all truth | Recall | Precision | Distinct benign core | Benign hubs |
|---|---:|---:|---:|---:|---:|---:|
| Revised v2 | 2,003 | 604/653 | 92.50% | 30.15% | 5,861 | 69 |
| Original v3 | 1,994 | 495/679 | 72.90% | 24.82% | 6,432 | 464 |
| Refined v3 | 3,311 | 488/691 | 70.62% | 14.74% | 8,425 | 640 |

A distribution hub can be identified but the recipients remain context. All 149 matched distributions in refined v3 therefore remain outside the two-person ranking lane. A relay collector without a qualifying exit also stays in context. Do not attribute passive receipt to active coordination.

The next table covers **all** hypotheses, including the distribution hub. Counts use distinct benign accounts active on the final day, including those in matched hypotheses. Cohorts overlap. Hubs are merchants, processors, subscription and e-commerce accounts.

| Benign account exposure | Revised v2 | Original v3 | Refined v3 |
|---|---:|---:|---:|
| Any proposed core | 5,992/65,890 | 6,853/125,594 | 8,922/132,578 |
| Hubs in core | 89/3,840 | 509/8,522 | 676/9,929 |
| Settlement controls in core | 5,696/7,016 | 6,543/8,472 | 6,235/8,364 |
| Benign core even within matches | 5 | 8 | 10 |
| Including distribution recipients in footprint | 6,422 | 8,082 | 10,408 |

![Benign inclusion rates with whole-world bootstrap intervals](burden.png)

## 5 · Decision before fitting

- **Use refined v3 for the next development experiment.** Its legitimate lookalikes are harder, its label-dependent timing gaps are smaller and the residual workload is visible. Original v3 gives higher discovery precision. Keep both results and use revised v2 to catch relay regressions.
- **Do not treat every candidate as an alert.** Check the separate structural distribution queue and the active-role definition before using any group score. The current top-two contract cannot rank a lone distributor. A change to the target or a separate hub scorer needs review.
- **Keep IBM separate.** The same detector runs against IBM transfers, but transfer density and label semantics differ substantially. Repeat the check on broader currency and date slices before inferring transferability.
- **Keep GraphSAGE paused.** The [proposed experiment](../../analysis/discovery/README.md) specifies the first baseline and review budgets. The role decision and owner approval remain open. No transforms, thresholds, model weights or evaluation labels were used for development fitting.

[IBM workload](reference.json) · [Graph and shortcut measures](profiles.json) · [Revised v2 worlds](v2.json) · [Original v3 worlds](v3.json) · [Refined worlds](refined.json)
