# Are we ready to train GraphSAGE?

**Hold training. Proceed with graph engineering.** The data supports a controlled relay experiment once the team addresses simulation shortcuts and fixes the rules for forming candidate groups. None of the public datasets independently confirms who belongs to a ring. No model was fitted, tuned or scored.

This analysis covers both IBM AML v8 Small files, all three published AMLSim samples, 30 generated INR populations and two teaching views. Everything is synthetic. Findings apply to these releases only.

## 01 · What the training data can tell us

A payment can be suspicious while its sender is an innocent customer. We need separate targets for a transaction, an account and a coordinated group. Only the INR generator supplies all of the core roles and event paths needed for the planned ring experiment.

| Source | Unit and volume | Defensible use |
| --- | --- | --- |
| INR training | 18 worlds, 14,747 active accounts, 128 planted episodes | Learn active core membership after improving the generator. Audit candidate coverage here first. |
| INR validation and test | Six worlds each, 44 episodes each | Select policies on validation later. Reserve test for a single locked assessment. |
| Teaching pair | 43 and 33 payments, overlapping controls | Demonstrate the trace and test known edge cases. Exclude both from performance measurement. |
| IBM AML v8 | 12,002,394 transaction records | Separate transaction benchmark. Define a transaction score before comparison. |
| AMLSim | 356,613 transfer records in three related graphs | External node-level sensitivity checks. Flags describe accounts, without complete episode or role labels. |

**Analysis boundary.** The INR label comparisons below use the 18 training worlds only. For validation and test we checked file integrity, previously recorded inventory totals, disjointness and descriptive observations. We did not select graph parameters from their labels or evaluate any predictions. The same simulator generated all three splits, so identifier separation alone does not show generalization to a different payment system.

## 02 · The generator leaves recognizable patterns

The training population includes 503 core accounts, 1,238 legitimate settlement participants and 13,006 other active accounts. An active account sent, received or withdrew funds in the last 24 hours. Core prevalence is **3.41%** of active accounts, ranging from 2.17% to 4.80% by world. Counting all 18,000 registered accounts would reduce the apparent prevalence to 2.79% and introduce 3,253 inactive negatives.

![Comparison of ring, settlement and other active account behaviour in the training split](cohorts.png)

**The hard comparison is ring versus settlement.** Fractional rupees appear in outgoing payments for 480 of 503 core accounts and 1,202 of 1,238 settlement accounts, but zero of the remaining 13,006. In the generator, ordinary payments are whole rupees and relay amounts are percentage-derived. This almost identifies the planted scenario family. It does little to distinguish its two classes.

| Observable pattern | Ring core | Settlement | Other active |
| --- | ---: | ---: | ---: |
| Both inbound and outbound activity | 100% | 100% | 36.5% |
| Fractional amount sent or withdrawn | 95.4% | 97.1% | 0.0% |
| Device observed exactly one minute before receipt | 69.2% | 69.3% | 0.0% |
| Shared beneficiary reference | 79.5% | 80.0% | 37.1% |
| Forwarding within 15 minutes | 56.7% | 36.0% | 0.9% |
| Repeated outgoing relationship | 64.4% | 84.8% | 37.3% |
| Shared device | 37.4% | 22.1% | 3.3% |

The 15-minute measure tests whether any receipt precedes an onward transfer by up to 15 minutes. It cannot trace individual funds. A repeated outgoing relationship includes a previous exit for an account that exits again. Association sharing uses valid observations at cutoff.

**Timing is another shortcut.** All 851 current planted witness payments arrived immediately. Of 17,774 other current payments, 8,656 arrived later than occurrence. This is an artifact of separate event generation paths. Use availability for cutoff enforcement. Withhold reporting delay as a predictor until both classes use the same reporting process.

**Device sharing is neither necessary nor sufficient.** Only 69 of 128 training episodes have shared-device evidence among their relays. Requiring this evidence would exclude 59 episodes. All 432 household accounts and 274 legitimate shared-terminal accounts also share devices. Never infer account ownership from a device alone.

**Implication for the next generator version.** Use the same rounding, device observation, availability and beneficiary-link mechanisms for ordinary, settlement and suspicious activity. Include realistic mixtures of whole and fractional transactions, clock jitter, late and missing links, and suspicious activity without a recorded exit. Test whether apparent separation survives removing fine precision and timing. Keep v1 for regression comparisons.

## 03 · The paths exist, but there are too many plausible groups

We enumerated simple directed paths in strictly increasing time order within the latest 24 hours. Each had two or three transfers and ended before an observed withdrawal. We kept withdrawal events with at least two distinct final intermediaries. Enumeration used observations alone. Only afterwards did we check whether the original payers, transfers and exit could reconstruct each training episode.

| Training diagnostic | Result |
| --- | ---: |
| Core members active at cutoff | 503 of 503 |
| Full planted paths available with at most two transfers | 101 of 128 |
| Full planted paths available with at most three transfers | 128 of 128 |
| Withdrawals with at least two qualifying intermediaries | 503 of 503 |
| Qualifying withdrawals made by legitimate accounts | 375 of 503 (74.6%) |
| Distinct last-hop relay pairs summed across withdrawals | 10,612 |
| Pairs at 72 merchant, e-commerce, subscription and processor hubs | 9,318 (87.8%) |

**Reachability is an upper bound.** The three-transfer search preserves every known training path before limits, consolidation and ranking. It does not demonstrate perfect recall. The probe checks withdrawal-ending paths, a subset of the planned algorithm. It does not assign final group boundaries, require disjoint whole paths, score, deduplicate or match alerts. The 375 legitimate exits are potential review burden, not model false positives. The 503 withdrawals and the 503 active core members happen to be equal counts of different things.

The typical episode contains four core accounts (range 3–6). Median time from first receipt to exit is 45.5 minutes, with a maximum of 113. The 375 planted relays have a median forwarding delay of 10 minutes and a 95th percentile of 70.3 minutes. A short hard time limit would remove valid training evidence.

Of 643 current transfers originating from core accounts, 390 went to another core account (60.7%). This supports testing neighbour information. It is partly a consequence of how rings are planted. Test it against a local account baseline and a transparent graph comparator on identical review populations.

**Before fitting**, freeze the path limits, hub budget, deduplication, collector evidence and membership rules. Re-measure episode reachability after applying each restriction. Report omitted paths and distinct benign accounts included, including innocent members of otherwise correct groups. Never silently truncate hubs.

## 04 · Time, connectivity and the split

![Largest weak component as a percentage of each 1,000-account world for the 24-hour and eight-day windows](topology.png)

The latest day is the proposed activity window. The preceding seven days supply context. The line chart shows the largest set connected by transfers in either direction. Across the training worlds, the median largest connected group rises from 756.5 of 1,000 accounts during the latest day to 1,000 over eight days. The median largest mutually reachable directed component in one day is only three accounts. A connected component is therefore a poor definition of a ring.

| Split | Eight-day payments | Final-day transfers | Final-day exits | Active accounts | Final-day isolates | Device links | Beneficiary links |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Train | 100,352 | 18,122 | 503 | 14,747 | 3,253 | 16,111 | 15,559 |
| Validation | 30,344 | 5,509 | 159 | 4,680 | 1,320 | 5,339 | 4,612 |
| Test | 32,818 | 5,937 | 161 | 4,860 | 1,140 | 5,297 | 5,060 |

Final-day active fractions are 81.9%, 78.0% and 81.0%. The median of world-level daily median payment values is approximately INR 2,443, INR 2,506 and INR 2,385 respectively. These are descriptive checks only. The validation populations are somewhat less active. Report per-world variation alongside pooled results.

Across all 30 worlds, 163,514 payments and 51,978 associations passed the snapshot checks. No nonpositive amounts, missing required payment fields or duplicate sender/receiver/time/amount combinations were found. There are 59 extra payments sharing sender and minute in the latest-day windows. Preserve distinct event IDs and do not fabricate a sequence for equal timestamps.

Training includes 14,786 accounts with at least one device observation and 10,426 with a beneficiary reference in the snapshot. Of 15,525 distinct device tokens, 308 are shared. Of 10,248 distinct beneficiary references, 3,874 are shared. Keep relation types and directions separate. A device relationship never moves money.

**Statistical limit.** There are 128 training episodes across 18 simulation worlds. Only six test worlds contribute the 44 recorded test episodes. A single missed episode would change pooled recall by about 2.27 percentage points. Report raw counts and uncertainty by independent world. Avoid treating payments from the same episode as independent evidence. Add independently generated evaluation worlds before making strong model-comparison claims.

## 05 · Both IBM AML files have a time discontinuity

![Daily transaction counts and share of transactions labelled positive in September 2022, on logarithmic axes](ibm-days.png)

After 10 September, ordinary activity almost disappears. The sparse remainder is roughly 60% positive in both files. The data establish the shift but cannot establish its cause. An end-of-file or last-days test split would evaluate a radically different population. Preserve all records, report the tail separately, and establish the coverage policy before any benchmark.

| File | 1–10 September | Positive share | From 11 September | Positive share |
| --- | ---: | ---: | ---: | ---: |
| HI-Small | 4,522 / 5,077,237 | 0.0891% | 655 / 1,108 | 59.12% |
| LI-Small | 3,431 / 6,923,826 | 0.0496% | 134 / 223 | 60.09% |

Source timestamps range from 1 September to 18 September in HI and 17 September in LI. Both end mid-day. The source timezone and availability time are unspecified. Approximately 48% of adjacent record pairs go backwards in time. We found 484,820 and 691,189 extra records sharing sender and minute, respectively. Build windows from timestamps, never CSV position.

### Graph and label coverage

| Measure | HI-Small | LI-Small |
| --- | ---: | ---: |
| Registered bank/account keys | 518,581 | 712,688 |
| Transaction rows | 5,078,345 | 6,924,049 |
| Positive rows | 5,177 (0.102%) | 3,565 (0.0515%) |
| Labelled attempt blocks | 370 | 117 |
| Positive rows outside attempt descriptions | 1,968 | 2,542 |
| Self-transfers including reinvestments | 591,212 | 804,477 |
| Positive self-transfers | 11 | 3 |
| Distinct directed pairs excluding self-links | 647,939 | 880,800 |
| Extra events on repeated non-self pairs | 3,839,194 | 5,238,772 |
| Accounts with no non-self edge | 95,847 | 135,907 |
| Largest weakly connected set | 372,089 | 504,391 |
| Largest strongly connected set | 17,075 | 17,827 |
| Median / maximum directed degree | 2 / 14,775 | 2 / 19,727 |
| Extra identical visible records | 9 | 8 |

All endpoints resolve using normalized numeric bank padding plus the exact account string. Four bank/account keys occur in both files, with no assurance they refer to the same simulated entity. Namespace the datasets independently. The scan found no blank transaction fields or nonpositive paid or received amounts. Preserve self-payments as account activity, excluding them from inter-account paths. Preserve repeated transfers as distinct evidence. Investigate identical observable records before dropping any.

**Payment format can dominate results.** ACH accounts for 4,483 of 5,177 HI positives and 2,611 of 3,565 LI positives. Neither source labels a wire or reinvestment positive. No cross-currency row is labelled positive in either source. Use format-stratified reporting and a format-only comparator to check generalization. Avoid treating any channel as inherently safe.

**Amounts are skewed.** Across 15 currency names, compare within currency. In USD, the HI median paid amount is 904.13 and the 99th percentile is 3,120,249.51. LI values are 886.36 and 2,867,260.80. Positive-only USD medians are 5,970.08 and 3,728.11. Investigate tails, retain originals and fit any robust transformations only inside a future development split. Do not mix currency units or learn conversion rates from labels.

The external labels describe transactions. A positive payment does not identify all its participants as core members. Unmatched positive rows have unknown episode roles. These files lack device and availability feeds. A separate evaluation protocol is required before comparing them with an INR account model.

## 06 · AMLSim variants overlap heavily

| Measure | Cycle | Fan-in | Combined |
| --- | ---: | ---: | ---: |
| Nodes | 20,000 | 20,000 | 20,000 |
| Transfers | 117,805 | 118,250 | 120,558 |
| Flagged nodes | 945 | 954 | 1,804 |
| Flagged nodes with fraudStep of −1 | 482 | 478 | 906 |
| Median events per flagged / other node | 19 / 10 | 18 / 10 | 18 / 9 |
| Non-self directed pairs | 116,242 | 116,507 | 117,326 |
| Largest weak component | 19,980 | 19,980 | 19,980 |
| Largest strong component | 19,801 | 19,787 | 19,802 |
| Repeated visible records beyond first | 1,420 | 254 | 1,684 |
| Median transfer value in source units | 256.04 | 254.21 | 252.35 |

Each graph has 20 isolated nodes, 14 self-transfers and steps 1–149. No transfer row has a missing field or nonpositive value. All flagged accounts have activity. The share of non-self transfers sent by a flagged node to another flagged node is 34.2%, 33.5% and 40.5% respectively. Higher degree alone can reveal some flags. Compare to a degree baseline before crediting message passing.

Every pair shares 20,000 IDs and all 20,000 corresponding starting balances. Cycle and Combined share all 945 Cycle-positive IDs and 6,054 distinct transfer tuples. Cycle and Fan-in share 5,791 tuples. Fan-in and Combined share 4,827. Treat these as related scenarios, never as independent train/test populations.

The mixed archive summary reports 1,803 positive nodes. Its CSV has **1,804**. Keep the measured flags and disclose the discrepancy. A negative fraudStep for many flagged nodes means onset timing is unresolved. Use flags only as whole-graph targets unless the simulator semantics are established. Exclude fraudStep, numeric IDs and ordering from model inputs.

## 07 · Two teaching controls

| View | Accounts | Payments in snapshot | Transfers in last day | Last-day exits meeting path rule | Planted rings |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mixed | 18 | 43 | 16 | 2 | 1 |
| Settlement only | 13 | 33 | 12 | 1 | 0 |

Both legitimate and suspicious transfers satisfy the path shape. The legitimate group has prior settlements, different devices and additional customers. The settlement-only case should expose false referrals in future tests. The 09:50 event first visible at 10:05 is absent at the 10:00 cutoff. The two teaching views share their benign history and cannot supply independent performance estimates.

## 08 · Decision before training

1. **Revise the generator.** Break the systematic timing and amount differences. Vary benign and suspicious behaviour through the same observation pipeline. Retain matched controls and test missing evidence. Version the next pack separately.
2. **Freeze eligibility and graph inputs.** Use active accounts in the last 24 hours, seven prior days of context and strict occurrence and availability cutoffs. Separate transfer, exit, device and beneficiary relations. Keep labels, fraudStep, split names, seeds, IDs and future observations out of features.
3. **Finish candidate discovery.** Implement evidence-preserving group construction with limits at busy hubs. Measure true proposal recall after consolidation and before ranking. The EDA probe did not implement this release gate.
4. **Lock an evaluation plan.** Compare local features, the transparent graph method and GraphSAGE using the same population and workload. Hold group proposals fixed. Match one alert to at most one episode and vice versa. Record benign core inclusions by cohort. Plan tests without device evidence and without fine amount or clock precision.
5. **Recheck before fitting.** Run the revised generator and coverage checks on development data. Keep evaluation worlds private. Use fresh independent worlds if any held-out results influence design. No claim of bank performance follows from a synthetic benchmark.

## Methods and scope

All rows were scanned. Directed graph statistics use account-to-account transfers, excluding self-links, exits and association edges. Distinct-neighbour degree adds incoming and outgoing distinct counts. A weak component ignores direction. A strong component requires mutual reachability. Parallel transfers remain in activity counts. AMLSim event incidence counts both ends. IBM repeated-row checks use 128-bit fingerprints of the visible row bytes excluding the technical index. An identical record is not proof of duplicate ingestion.

The analysis uses source labels for descriptive audits only. It never estimates model quality or trains parameters. The report records the current data version. The reproducible scripts and full per-currency, per-world, overlap and group statistics accompany it.
