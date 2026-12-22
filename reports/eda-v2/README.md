# What can Relay-v2 tell us about fraud rings?

[IBM first](00-ibm-first.ipynb) · [Population analysis](01-population.ipynb) · [Shortcut and path diagnostics](02-shortcuts-and-paths.ipynb) · [Aggregate data](summary.json) · [Reproduction and calibration](../../analysis/relay_v2/README.md)

> **Use the revised release for graph engineering. Hold training.** The revised dataset provides 1,127 labelled groups with explicit members, payers and event paths. The existing search can reconstruct all witnesses for only 344 of 653 training groups. Missing evidence and search limits call for different responses.

We asked whether a detector could distinguish coordinated relays from ordinary commerce and legitimate settlements without recognizing how the simulator wrote the records. We found three strong artifacts in v1 and two more in the first v2 experiment. We changed the generator, reserved fresh worlds and repeated the checks. No predictive model was fitted. All records are synthetic.

## 1 · Start with IBM

We verified both IBM AML v8 Small files against the local source inventory and rescanned **1–8 September 2022** by timestamp. This fixed eight-day window precedes the volume collapse on 11 September in both files. The full [source analysis](../eda/README.md) retains the tail. There were 4,214,445 HI and 5,749,376 LI payments in the comparison window, including 573,184 and 781,504 self-payments. We removed self-payments from topology, kept repeated transfers, and counted all registered accounts including isolates. No currencies or identities were combined.

![IBM and Relay graphs over eight days](ibm.png)

| Network | Repeat transfers | Top 1% of endpoint activity | Median degree | Isolated | Largest weak component | Largest strong component |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| IBM HI | 83.2% | 13.1% | 1 | 19.8% | 69.1% | 2.3% |
| IBM LI | 83.2% | 13.1% | 1 | 20.3% | 68.3% | 1.5% |
| Relay-v1 | 11.3% | 7.0% | 9 | 0.0% | 100% | 98.1% |
| Initial v2 | 28.9% | 8.9% | 13 | 0.1% | 99.9% | 95.6% |
| **Revised v2** | **67.2%** | **13.9%** | **4** | **3.3%** | **96.7%** | **57.9%** |

A repeat is a non-self transfer after the first on a directed pair. Degree adds distinct incoming and outgoing neighbours. Each IBM file contributes one graph. Relay entries are medians of training-world statistics. IBM has much larger populations and its clock lacks an explicit timezone. The revision moved repetition, degree and hub concentration toward both references. It still has far fewer isolates and much higher mutual reachability. This gap can make neighbourhood information behave differently in a GNN.

**How consistent was the change?** Every one of the 48 revised training worlds was closer to each IBM file than the initial v2 median on four measures considered separately. These were repeat share, top 1% incidence, median degree and largest weak-component share. The middle half of revised worlds had repeat shares of 66.1–68.0%, compared with 27.9–29.4% initially. These development comparisons used the same references that informed the revision. They are descriptive checks, without independent validation.

**Where Relay adds evidence.** IBM labels 5,177 of 5,078,345 HI rows and 3,565 of 6,924,049 LI rows across the full releases. Of the positives, 1,968 and 2,542 fall outside the supplied attempt descriptions. Even a matched transaction cannot identify every core member. Relay supplies a private role list, visible and hidden witnesses, explicit settlement controls and availability timestamps for each experiment. That makes it possible to measure missing group evidence and innocent inclusions directly. IBM remains stronger for scale, currencies and transaction formats. Neither comparison measures predictive superiority.

We also verified 356,613 transfers across the three 20K AMLSim samples. All share account identities and opening balances. Their flags can support separate node checks, without treating one variant as an independent test of another. Neither external source was used to assign INR group labels.

## 2 · What changed after the first v2 run?

![Payment timing and complete-path sensitivity before and after revision](revision.png)

In initial v2, day-wide episode placement competed with daytime background peaks. The difference in midnight-to-06:00 payment shares between witnesses and other events reached **17.99 percentage points**. Revised placement uses a mixture of daytime peaks and off-hours. The difference fell to **0.90 points** (274/5,099 versus 5,381/120,201). The initial eight-day tenure requirement excluded all 1,338 newly opened active accounts. We allowed recent accounts to participate and restricted prior repetitions to dates when all participants existed. Now 85 of 1,572 recent active accounts are core members.

After the IBM check we gave individuals persistent preferred counterparties, varied loyalty and reduced activity for a subset of accounts. We moved planted group density closer to v1 and reduced the frequency of the longest paths while retaining them. That makes the existing search more applicable. Its complete-path coverage rose from 282/771 to 344/653. Multiple assumptions changed together, so we cannot attribute the gain to any single change or claim improved detector accuracy. Initial v2 remains a separate stress case with longer chains.

### Inventory and experimental boundary

| Revised split | Worlds | Accounts | Payments | Association observations | Episodes | Latent core |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Training | 48 | 96,000 | 911,770 | 259,506 | 653 | 3,328 |
| Validation | 15 | 30,000 | 291,915 | 83,567 | 194 | 1,038 |
| Test | 15 | 30,000 | 286,512 | 81,804 | 203 | 1,073 |
| Observation shift | 6 | 12,000 | 107,961 | 32,559 | 77 | 378 |
| **Total** | **84** | **168,000** | **1,598,158** | **457,436** | **1,127** | **5,817** |

Only integrity and inventory checks use held-out truth. All further Relay findings below use training worlds. Teaching fixtures are excluded. V1 had 30 worlds and 216 groups. Initial v2 had 72 worlds, 129,600 accounts, 1,626,889 visible payments and 1,322 groups. Neither pack was overwritten. The revised test inventory has 203 groups across 15 worlds versus 44 across six in v1. The shift worlds reserve an alternate observation process.

The common Snapshot schema exposes accounts, directed settled transfers, withdrawals and typed device and beneficiary observations. All amounts are positive integer paise. UTC occurrence and availability must both be at or before cutoff. Equal minutes provide no sequence. Activity is defined over the last day. The preceding seven days supply context. The positive target is active membership in the current core, excluding contextual payers.

### How we simulated and reconciled the money

The generator simulates 35 days. Ten account types vary in funding, payment rate and ticket size. Local relationships, households, shared terminals, monthly salary and bill dates, changes of favourite merchants, shopping bursts and dormant account returns generate activity. Settlement and suspicious chains use the same emission and observation functions. Randomly missing payments and reports arriving after cutoff stay in the private ledger.

Opening funding includes endowments for later openings. The training ledger reconciled **1,416,889,482,875 opening paise − 4,656,544,288 exited paise = 1,412,232,938,587 closing paise**. Every account passed a separate posting replay without a negative minute-end balance. Median opening and closing balances were ₹47,474.10 and ₹49,050.73. The generator declined 475,255 ordinary instructions over the full 35-day simulations for insufficient funds. These are excluded from the settled feed. It pre-reserves group payer spending conservatively using minimum free funds. That asymmetry can introduce selection bias. This closed system lacks ongoing external deposits, credit and reversals.

We retained 142,827 device and 116,679 beneficiary observations in training. The private ledger added 20,358 missing and 671 late payments. We found no duplicate sender, receiver, minute and amount tuples among the 911,770 visible payments. A collision in the initial generation attempt prompted a scheduler fix before settlement. Equal timestamps on distinct payments are preserved. No previously published rows were removed.

### Calibration and limits

The [calibration register](../../analysis/relay_v2/README.md) separates external anchors from experimental choices. The [August 2025 NPCI table](https://www.npci.org.in/what-we-do/upi/upi-ecosystem-statistics) motivated a 63.5% merchant branch for eligible retail draws. The [RBI's December 2021 UPI statement](https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=52688) describes half of UPI payments below ₹200. Here 336,358/911,770 (36.89%) fall below ₹200 versus 3,663/100,352 (3.65%) in v1. These ledgers include commercial transfers and exits. The historical UPI figure is a directional reference. The simulation has no bank-level calibration.

## 3 · From v1 to the revised release

All changes below are percentage points. The event rows refer to individual current payments. Account rows use active accounts. Search rows have their own denominators.

| Metric | Relay-v1 | Revised v2 | Change | Interpretation | Remaining risk |
| --- | ---: | ---: | ---: | --- | --- |
| Other accounts sending fractional amounts | 0.00% | 44.90% | +44.90 | Precision now overlaps | More sends mean more chances |
| Core sending fractional amounts | 95.43% | 52.28% | −43.15 | Common rounding | Amount caps still bind |
| Core device exactly one minute before receipt | 69.18% | 0.42% | −68.76 | Fixed offset removed | Rare timing coincidences |
| Delayed witness payments | 0.00% | 58.33% | +58.33 | Shared latency generator | Late events are censored |
| Other delayed payments | 48.70% | 56.90% | +8.20 | Similar visible latency | Shift worlds untested |
| Active core prevalence | 3.41% | 4.81% | +1.40 | Different simulated mix | No bank prevalence estimate |
| Full paths through three transfers | 100% | 52.68% | −47.32 | Incomplete and longer chains | Only exit-ending search |
| Qualifying exits by noncore accounts | 74.55% | 70.81% | −3.74 | High review burden persists | No deduplication |
| Pairs at labelled commercial hubs | 87.81% | 6.99% | −80.82 | Alternatives less concentrated | Hub mix changed |

## 4 · Value, activity and time

![Amount histograms and cumulative distributions](amounts.png)

The median fell from ₹2,368 to ₹305. Revised p95 was ₹3,340 and the maximum ₹99,000. The pooled amount Wasserstein distance was ₹2,056.09. This quantifies a change in distribution, without assigning a quality score. A shared step draw replaced ordinary whole-rupee sampling and deterministic percentage precision.

![Outgoing activity and inter-payment time](activity.png)

Median payments sent per registered account rose from five to seven while median gaps fell from 1,165 to 363 minutes. The revised p95 was 27 sends. Commercial accounts, repeated counterparties and burst days contribute to a long activity tail. Log axes omit zero values. The notebook reports inactive senders and ties separately.

![Local weekday and hour payment shares](clock.png)

Time-of-day peaks now reflect local schedules. The hourly Jensen–Shannon distance from v1 was 0.313 on a base-two scale. Each eight-day window repeats one weekday, and v1 has a different local cutoff. Do not interpret a bright row as a causal weekday effect. Longer history drives monthly events but an eight-day snapshot cannot establish seasonal validity.

![Incoming and outgoing distinct neighbours](flow.png)

The revised population concentrates around fewer counterparties. Median eight-day turnover was ₹7,604.17 versus ₹22,768 in v1. The world-median Spearman correlation of outgoing event count with total outgoing INR was 0.821 versus 0.850. Zero senders contribute to both variables. The [population notebook](01-population.ipynb) breaks activity and turnover down by private type.

## 5 · Networks and group evidence

![Degree and strength distributions](degree.png)

Transfer strength measures incoming plus outgoing INR excluding exits. Its revised median is ₹7,407.88. Median directed degree fell from nine to four. These measures distinguish many small payments to a single shop from payments across a broad neighbourhood. Median world reciprocity increased from 0.005 to 0.011, while average undirected clustering rose from 0.014 to 0.019. Maximum normalized degree centrality fell from 0.085 to 0.042. A lower maximum per node can coexist with a larger share of endpoint activity at the busiest 1%.

![Weak component distribution and historical repeat pairs](persistence.png)

In v1, 7,486/18,122 final-day transfers repeated a pair from the previous week. Revised v2 had 91,183/120,441 (75.71%). This is a different window from the IBM all-eight-day repeat statistic. Unweighted Louvain modularity of the undirected projection rose from a world median of 0.286 to 0.383. A large weak component still contains most accounts. Neither component nor community boundaries identify the planted groups.

Of the 120,441 current transfers, 2,639 joined two core accounts, 6,931 joined core and noncore accounts, and 110,871 joined two noncore accounts. Core senders directed 2,639/6,084 transfers to core recipients (43.38% versus 60.65% in v1). This concentration is partly planted. An account-only comparator is necessary to establish whether neighbourhood information contributes anything beyond local velocity and bidirectional activity.

## 6 · Can the simulator still reveal the label?

![Account-level comparison of three training cohorts](cohorts.png)

Each percentage is the share of active accounts satisfying a condition at least once. Core and settlement participants are disjoint. Other includes contextual payers. Repeat destinations include repeated exits. Sharing requires a valid reference at cutoff.

| Revised v2 | Core (3,328) | Settlement (7,016) | Other (58,874) |
| --- | ---: | ---: | ---: |
| Incoming and outgoing | 94.92% | 95.64% | 28.39% |
| Fractional outgoing | 52.28% | 54.45% | 44.90% |
| Device exactly one minute before receipt | 0.42% | 0.29% | 0.06% |
| Shared device | 22.72% | 20.24% | 8.41% |
| Shared beneficiary | 50.84% | 54.05% | 54.38% |
| Both shared references | 14.42% | 12.27% | 5.40% |
| No visible device | 31.94% | 27.10% | 28.99% |
| No visible beneficiary | 37.32% | 34.39% | 34.35% |
| Repeat outgoing relationship | 58.68% | 76.81% | 66.09% |
| Repeated outgoing amount | 0.27% | 0.19% | 0.24% |
| Receipt then transfer within 15 minutes | 47.24% | 30.76% | 2.60% |
| Receipt then transfer in adjacent 15-minute buckets | 35.04% | 29.03% | 2.58% |

The difficult comparison remains core versus settlement. At fine resolution, 1,572 core and 2,158 settlement participants had a receipt followed quickly by a transfer. The gap narrowed from 16.48 to 6.01 percentage points under adjacent buckets. Adjacent buckets can span one to 29 minutes, so this tests timing sensitivity. It cannot attribute individual funds.

![Visible reporting latency, by release and witness status](delay.png)

Of visible current events, 2,974/5,099 witnesses and 68,389/120,201 others arrived late relative to occurrence. In v1, zero of 851 witnesses and 8,656/17,774 others did. Revised p95 across eight days was 15 minutes. The delays share a mechanism. Withhold latency as a predictor pending shift tests. The low half of the first hexadecimal ID digit occurred for 2,548/5,099 witnesses and 60,032/120,201 others. Opaque keys, row order, administrative fields and private customer types remain excluded from features. One prefix check cannot exclude every shortcut.

### Joint signatures and ablations

For each active account we counted observed combinations of both directions, fractional payment, exact device timing, shared device, shared beneficiary, repeat relationship, fast forwarding and delayed outgoing payment. Total variation is half the absolute difference summed over normalized signature frequencies. Zero means equal empirical distributions. One means no shared support.

| Core versus comparison | V1 full | Initial v2 full | Revised full | Revised without device fields | Revised reduced |
| --- | ---: | ---: | ---: | ---: | ---: |
| Settlement | 0.349 | 0.241 | 0.237 | 0.233 | 0.183 |
| Other | 0.996 | 0.594 | 0.669 | 0.667 | 0.665 |

The reduced comparison also removes precision and latency and coarsens forwarding time. Separation from ordinary accounts **increased relative to initial v2**, partly consistent with more one-directional background activity. This is an unresolved drawback. Distribution distance is sample-size sensitive and gives no held-out classification score. A simple conjunction of bidirectional activity, no delayed outgoing event and either fractional payment or exact device timing dropped from 310/503 core and 0/13,006 others to 352/3,328 core and 1,797/58,874 others.

## 7 · Can the existing search recover the groups?

![Training-world variation in prevalence and reachability](worlds.png)

The revised training population contains 69,218 active accounts of 96,000 registered. The active core share is 3,328/69,218 (4.81%, world bootstrap 95% interval 4.64–4.97%). The notebook resamples independent worlds 4,000 times and recomputes pooled ratios. The complete-path interval is 49.15–56.23%. These ranges omit simulator design uncertainty. The degenerate v1 reachability interval reflects perfect coverage by construction.

![Anonymous observed two-chain examples ending at E](motifs.png)

The diagrams show observed alternatives with elapsed minutes before the same exit. Each diagram has its own anonymous labels. The probe enumerates simple, strictly ordered paths with two or three transfers preceding a withdrawal and requires at least two distinct final intermediaries. Only after enumeration does it check planted payer identities and exact witnesses. Group boundaries, disjoint proposal membership and one-to-one alert matching remain open.

The revised planted core has median size five (maximum ten), compared with four (maximum six) in v1. Median episode duration rose from 45.5 to 84 minutes, with a revised maximum of 452 minutes. The private ledger contains 518/653 episodes with all their planted events visible. A completely visible episode may have no planned exit.

| Mutually exclusive outcome, assessed in order | Groups |
| --- | ---: |
| No visible witness exit, including 133 with no planned exit and 22 with hidden or late exits | 155 |
| Visible exit but at least one transfer missing | 86 |
| All evidence visible but beyond the three-transfer limit | 68 |
| Complete witness paths within the limit | 344 |
| **Total** | **653** |

![Reachability and alternative pair workload](paths.png)

| Revised diagnostic | Qualifying exits | Noncore exits | Last-hop pairs | Full paths | Distinct core touched | Distinct noncore touched |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Unrestricted two or three transfers | 1,682 | 1,191 | 6,479 | 344 | 1,988 | 4,703 |
| Eight latest intermediaries with ties | 1,682 | 1,191 | 6,454 | 344 | 1,988 | 4,700 |
| Strict 15-minute buckets | 1,409 | 1,037 | 4,348 | 93 | 1,377 | 3,877 |

Touch counts include collectors and last intermediaries in at least one alternative, counted once per account. They measure exposure to potential review. The budget limits the number of distinct final intermediaries per exit. It removed just 25 pairs versus 7,327 in v1. Two transfers alone cover 193/653. Removing devices or rounding amounts cannot affect this time-and-direction-only search. Only 306/653 groups have any relay with shared-device evidence. Requiring it would exclude 347 before checking timing. No production search was changed.

## 8 · Decision and next experiment

- **Data quality passes for a controlled experiment.** The versioned ledger reconciles, the main v1 formatting artifacts are materially weaker, and matched legitimate controls remain. Frequency, synthetic prevalence, customer eligibility, simplified bank boundaries and graph connectivity still limit realism. Dedicated commercial hubs cannot be core members. Do not expose their private types.
- **Graph engineering can proceed.** Test partial and no-exit evidence separately, retain exact paths and measure the number of noncore accounts included after consolidation. Keep an explicit unobservable category. Expanding the depth alone cannot recover missing evidence.
- **Training remains on hold.** Freeze eligibility, temporal limits, hub policy, deduplication, group membership, evaluation workload and one-to-one matching first. Compare local features, a transparent graph method and GraphSAGE on identical proposals only after owner approval. Do not choose an evaluation split based on its performance.

[Run the analysis locally](../../analysis/relay_v2/README.md) · [Generator](../../analysis/relay_v2/generate.py) · [IBM window audit](../../analysis/relay_v2/benchmark.py) · [Comparative statistics](../../analysis/relay_v2/compare.py)

The HTML embeds all figures. The notebooks use the same published aggregates. No raw source files, private answers, account IDs or seed designs are required for reading them.
