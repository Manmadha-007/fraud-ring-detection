# Relay-v3 · Can the search handle more than one kind of group?

[01 Payments](01-payments.ipynb) · [02 Networks](02-networks.ipynb) · [03 Episodes](03-episodes.ipynb) · [Results](summary.json) · [Matched analysis](matched.json) · [Reproduction and assumptions](../../analysis/relay_v3/README.md)

> **Use v3 for broader group-discovery experiments. Keep revised v2 as the relay-only baseline and IBM AML for transaction benchmarking.** V3 produces sparser eight-day networks and harder legitimate comparisons. The existing search reconstructs just 159 of 679 training groups. Even among converging relays it covers 41.19%, down from 52.68% in v2. Hold model fitting.

We asked whether longer histories, less connected populations and several types of coordinated activity would expose limitations obscured by one synthetic task. All three sources are simulated. No model was fitted or scored. Results describe generated evidence and an existing path diagnostic. No bank or independent real-world group labels were available.

## 1 · IBM first

The IBM AML v8 Small releases contain 5,078,345 HI and 6,924,049 LI transactions. Their 5,177 and 3,565 labelled positives refer to transactions. Treating participants as confirmed group members would mislabel contextual accounts. The [original EDA](../eda/README.md) documents missing roles and format effects. ACH accounts for 4,483 HI and 2,611 LI positive rows.

We independently reproduced the saved IBM graph reference and rescanned the first eight days for values, channels and hours. The comparison uses 1–8 September 2022 by source timestamp, before the sparse tail. From 11 September, 655 of 1,108 HI and 134 of 223 LI transactions are positive. Using that tail alone to test a classifier would change the population. Earlier data still contain strong simulation patterns. The [IBM study](https://proceedings.neurips.cc/paper_files/paper/2023/hash/5f38404edff6f3f642d6fa5892479c42-Abstract-Datasets_and_Benchmarks.html) describes the benchmark's transaction focus.

### Eight-day network comparison

![Repeat relationships, hub activity and mutual reachability compared with IBM](ibm.png)

| Metric | IBM HI | IBM LI | Revised v2 | V3 | V3 over 30 days |
| --- | ---: | ---: | ---: | ---: | ---: |
| Accounts per network | 518,581 | 712,688 | 2,000 | 6,000 | 6,000 |
| Transfers per account | 7.02 | 6.97 | 9.09 | 8.26 | 29.73 |
| Repeated directed transfers | 83.22% | 83.23% | 67.25% | 74.68% | 82.77% |
| Busiest 1% share | 13.14% | 13.14% | 13.95% | 17.38% | 18.10% |
| Isolated accounts | 19.83% | 20.31% | 3.30% | 16.56% | 11.04% |
| Incoming and outgoing neighbours | 30.77% | 30.40% | 72.18% | 33.80% | 60.51% |
| Median directed degree | 1 | 1 | 4 | 2 | 5 |
| Degree p95 | 7 | 7 | 14 | 10 | 32 |
| Largest weak component | 69.10% | 68.31% | 96.68% | 83.17% | 88.92% |
| Largest strong component | 2.32% | 1.54% | 57.88% | 12.87% | 43.11% |
| Reciprocated directed pairs | 0.79% | 0.77% | 1.06% | 6.74% | 8.60% |

Each IBM file contributes a single graph. Relay columns are medians across training worlds. Use all registered nodes, count distinct incoming plus outgoing neighbours, and exclude self-links, withdrawals and associations from topology. Repeats count events beyond the first per directed pair. The busiest 1% share measures transfer endpoints.

**Seven of ten measures moved consistently toward IBM.** All 36 v3 worlds beat the revised v2 median in absolute proximity to each IBM reference for repeats, isolates, both directions, largest weak and strong components, median degree and transfers per account. Degree p95 moved closer in 27 worlds. No world improved top-1% concentration or reciprocity. Concentrating payments among preferred merchants and adding reverse payments can explain some of the difference. These changes were simultaneous, so individual effects remain uncertain. IBM informed development and is not an independent validation sample.

![Within-world effects of the observation window](window.png)

The largest mutually reachable component grows from 12.87% to 43.11% when the same networks are observed for 30 days. The apparent match between 30-day repeats and eight-day IBM repeats depends on the horizon. A connected component alone remains too broad to identify a ring. The results also depend on graph size. V3 grew threefold per world, but still represents much smaller populations than IBM.

![Degree and strength distributions for both Relay releases](degree.png)

Transfer strength measures incident value excluding exits. Median strength fell from ₹7,407.88 to ₹3,729.51. Zero values are excluded from log axes. Median undirected clustering fell from 0.0194 to 0.0064 while Louvain modularity rose from 0.383 to 0.440. Neighbourhoods now have fewer local triangles and stronger community separation on this projection. The world-median Spearman correlation between outgoing count and value rose from 0.821 to 0.857. Compare graph ranking against local transaction counts before crediting neighbourhood learning.

## 2 · Population and funding

| Split | Worlds | Accounts | 30-day payments | Last 8 days | Associations | Episodes | Latent core |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Train | 36 | 216,000 | 6,750,469 | 1,880,905 | 530,298 | 679 | 3,227 |
| Validation | 12 | 72,000 | 2,248,885 | 629,913 | 176,833 | 229 | 1,095 |
| Test | 12 | 72,000 | 2,313,254 | 645,446 | 181,901 | 224 | 1,063 |
| Observation and family shift | 6 | 36,000 | 1,032,008 | 287,157 | 86,314 | 117 | 532 |
| **Total** | **66** | **396,000** | **12,344,616** | **3,443,421** | **975,346** | **1,249** | **5,917** |

The 30-day history includes the eight-day payments. Never add the columns. The standard Snapshot v1 schema remains unchanged. It contains UTC events visible at cutoff and valid association observations. Both occurrence and availability matter. Only the last day determines active membership. Earlier history is context, with no independently labelled daily targets. The private validator checks held-out data for integrity. The EDA uses only inventories outside training. V2 statistics use the checksummed [revised release](../eda-v2/README.md) and its saved aggregates.

**Scale tradeoff.** V3 has 224 test episodes versus 203 in v2, but only 12 independent test worlds versus 15. V3 training has 36 worlds versus 48. Additional payments cannot replace independent worlds for inference.

### How amounts differ

![IBM paid rupee subset versus Relay INR distributions](amounts.png)

| Source | Payments | Median | 95th percentile | Below ₹200 |
| --- | ---: | ---: | ---: | ---: |
| IBM HI, Rupee paid | 157,961 | ₹67,237 | ₹19,997,081 | 1.61% |
| IBM LI, Rupee paid | 282,418 | ₹65,039 | ₹16,260,651 | 1.73% |
| Revised v2 | 911,770 | ₹305 | ₹3,340 | 36.89% |
| V3 | 1,880,905 | ₹238 | ₹2,845 | 45.09% |

IBM includes self-payments and currency conversions in this amount analysis. Relay includes exits. The historical [RBI UPI reference](https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=52688) reported half of UPI transactions below ₹200 in 2021. V3 moves toward that historical retail statistic. None of these samples measures present-day UPI. The reference does not establish fidelity for group prevalence or commercial flows.

![Payment hours and Relay cumulative distributions](clock.png)

Local-time schedules and merchant preferences shift the value and clock distributions. IBM's source timezone is unspecified, so a peak at the same plotted hour cannot establish simultaneous behaviour. Median outgoing gaps rose from 363 to 406 minutes while median eight-day outgoing count stayed at seven. The plots use the same amount bins for both Relay releases.

![Daily payment volumes and simulated channels](history.png)

**Remaining time shortcut.** The final day has 13.6% more visible payments than the preceding daily average. Group insertion, changing account activity and lifecycle effects overlap. Exclude window position from features and test rolling cutoffs with independent labels before making longitudinal claims. Thirty days cannot establish annual seasonality.

The eight-day feed contains 1,171,074 instant, 389,680 bank, 213,032 card and 107,119 cash events. The optional sidecar includes illustrative 17,052 USD and 17,026 EUR quotes. These are nominal conversions at fixed scenario rates. All funds settle in INR. IBM remains more useful for studying currencies and payment formats.

### Thirty-day ledger reconciliation

| Private training ledger | INR |
| --- | ---: |
| Opening funding, including later openings | 35,688,801,550.37 |
| External credits | 4,060,068,716.18 |
| External exits | −557,179,668.85 |
| Closing holdings | 39,191,690,597.70 |
| **Residual** | **0.00** |

All 66 worlds passed replay. The training ledger includes 330,101 external credits and 417,811 declined ordinary instructions. The visible history excludes 151,943 lost and 1,443 late payments. Twelve additional visible training payments shared sender, receiver, minute and amount with another eight-day payment. Distinct IDs and ledger entries are retained. Same-minute transfers cannot spend receipts from the same minute. Opening endowments, conservative payer reserves and unconstrained external credit schedules remain assumptions. Compensating payments have no formal link to the original instruction.

## 3 · Group labels, prevalence and controls

![Prevalence and search coverage across training populations](bands.png)

| Training population | Active core / active accounts | Prevalence | 95% world bootstrap | Full paths / groups |
| --- | ---: | ---: | ---: | ---: |
| Revised v2 | 3,328 / 69,218 | 4.81% | 4.64–4.98% | 344 / 653 |
| V3 rare | 158 / 42,522 | 0.37% | 0.32–0.42% | 9 / 36 |
| V3 middle | 1,017 / 42,572 | 2.39% | 2.26–2.53% | 52 / 213 |
| V3 dense | 2,047 / 43,722 | 4.68% | 4.50–4.85% | 98 / 430 |

Each band has 12 training worlds. The notebook resamples whole worlds 4,000 times and recomputes pooled fractions. These are stress conditions, not bank fraud estimates. Five of 3,227 latent members had no current visible activity, leaving 3,222 eligible positives. Commercial and payroll accounts now contribute 158 latent core members. Recently opened accounts contribute 52 core members among 2,404 recent active accounts. Prior group repetitions cannot precede account opening.

![Structure mix and complete observation by family](families.png)

| Training family | Positive groups | All witnesses visible | Benign controls | All control witnesses visible |
| --- | ---: | ---: | ---: | ---: |
| Converging relay | 386 | 324 | 963 | 781 |
| Directed cycle | 143 | 127 | 389 | 341 |
| One-to-many distribution | 150 | 133 | 376 | 332 |
| **Total** | **679** | **584** | **1,728** | **1,454** |

Every positive and benign group has a private role list, event witnesses, interval, optional exit and visible subset. The contextual payer stays outside the core. The two new families test whether an approach assumes all activity converges at a single withdrawal. A fully observed episode may have no planned exit. A role in this simulation does not establish real-world intent.

### Which signals still give the simulator away?

![Active account indicators by cohort](signals.png)

Among active v3 accounts, 3,222 are core members, 8,472 are legitimate control members and 117,122 are others. The heatmap rounds small percentages. For example, 56 other accounts had a device observation one minute before receipt. The device and beneficiary observations are separate from monetary edges.

| Diagnostic | Revised v2 | V3 | Assessment |
| --- | ---: | ---: | --- |
| Fractional send, core / control | 52.3 / 54.4% | 52.9 / 53.1% | Precision overlaps |
| Shared device, core / control | 22.7 / 20.2% | 16.6 / 15.9% | Weak standalone evidence |
| Delayed payment, witness / background | 58.33 / 56.90% | 57.48 / 56.80% | Similar reporting rates |
| Midnight–06:00, witness / background | 5.37 / 4.48% | 5.72 / 3.70% | Timing gap widened |
| Both directions, core / other | 94.9 / 28.4% | 89.6 / 14.0% | Ordinary accounts became easier to separate |
| Joint signature distance, core / controls | 0.237 | 0.118 | More overlap |
| Joint signature distance, core / others | 0.669 | 0.756 | Less overlap |

Total variation compares frequencies of combinations of eight binary signals. Removing device observations gives 0.110 against v3 controls. Removing precision and delays too and coarsening timing gives 0.061. Against other accounts it remains 0.756. These descriptive distances can depend on sample size. The cash code also occurs more often among witnesses (10.90% versus 5.83%) because it duplicates exit status. Do not treat channel, latency, row order, account type, identifiers or scenario metadata as independent fraud evidence.

![Rapid forwarding after matching on daily activity](matched.png)

**Matching check.** Within each world and exact incoming/outgoing count combination, weight both groups by the smaller population. The v3 comparison against controls covers the equivalent of 2,837/3,222 core accounts. The gap in forwarding within 15 minutes fell from 17.21 percentage points in v2 to 9.54 points in v3 after matching. Against other accounts the v3 gap remains 36.74 points on 3,046 matched units. Report both comparisons. Otherwise a model may benefit from identifying ordinary accounts while failing on the legitimate controls that matter most. Time order alone cannot trace funds.

## 4 · What the existing search misses

![Complete relay paths and alternatives per qualifying exit](paths.png)

The unchanged diagnostic enumerates strictly ordered simple paths of two or three transfers before an exit with at least two distinct final intermediaries. Candidate generation uses observations alone. Only afterwards are the payer identities and all planted events checked. Independent traversal of witness chains confirmed the exact reconstruction count.

| Mutually exclusive outcome | Training groups |
| --- | ---: |
| No planned exit | 174 |
| Exit lost or late | 12 |
| Visible exit but missing at least one transfer | 51 |
| Complete cycle or distribution outside the relay rule | 189 |
| Complete relay requiring four transfers on at least one chain | 94 |
| Complete relay requiring at most two transfers | 81 |
| Complete relay requiring three transfers | 78 |
| **Total** | **679** |

The relay-only fraction fell from 344/653 (52.68%) to 159/386 (41.19%). Of the 386 relays, 97 lack visible exits, 36 lack a required leg despite a visible exit and 94 exceed the depth bound. Across all families, coverage is 159/679 (23.42%, world bootstrap 20.63–26.44%). This is a search diagnostic. It does not measure proposal recall after consolidation or predictive performance.

| V3 probe | Qualifying exits | Noncore exits | Alternative pairs | Complete groups | Noncore accounts touched |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 1,578 | 1,267 | 5,094 | 159 | 4,369 |
| Eight latest final intermediaries including ties | 1,578 | 1,267 | 5,048 | 159 | 4,364 |
| Strict 15-minute buckets | 1,315 | 1,093 | 3,672 | 54 | 3,593 |

Noncore exits increased from 70.81% to 80.29% of qualifying exits. Hub alternatives rose from 453/6,479 to 1,907/5,094 pairs. The cap removes only 46 pairs. These are potential review costs. No final alerts have been deduplicated or evaluated. Requiring shared-device evidence would also exclude 409 of 679 groups before timing checks.

## 5 · Decision and remaining risks

1. **Use v3 for development of group proposals.** Evaluate converging paths, cycles and distributions separately. Include no-exit evidence, preserve event IDs and measure innocent inclusion after consolidation. Compare identical candidate sets before testing any ranking advantage.
2. **Retain revised v2 as the controlled relay regression.** V3 reduces excessive connectivity and introduces better matched controls, but hub concentration, reciprocal edges and ordinary-account separation worsened. Test those effects separately on fresh development simulations before adopting a new generator.
3. **Keep IBM as a separate transaction benchmark.** Its larger networks and multiple currencies are valuable. Its labels cannot validate complete v3 memberships. No common accuracy ranking is justified.
4. **Hold GraphSAGE training.** Freeze group definitions, matching, review budgets and baseline comparisons first. Preserve the sealed splits and obtain explicit approval. Prioritize independent validation of counterparties, balances, channel coverage and group labels before any deployment claim.

[Generator and calibration register](../../analysis/relay_v3/README.md) · [Source statistics](../../analysis/relay_v3/compare.py) · [Matched estimator](../../analysis/relay_v3/matched.py) · [Integrity tests](../../analysis/relay_v3/checks.py)

The notebooks and report use aggregate data only. The offline pack and private truth remain excluded from Git and deployment.
