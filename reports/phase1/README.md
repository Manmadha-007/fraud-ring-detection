# Phase 1 · Refined Relay-v3 model readiness

**The graph inputs are ready for a controlled baseline experiment.** The hardest question is whether neighborhood information helps separate coordinated groups from legitimate settlements. Daily incoming value appears useful against the full negative population, with a univariate ROC area of 0.815. Against settlement controls it falls to **0.527**. No individual column separates these controls strongly. This makes the choice of evaluation population as important as the model architecture.

[Graph notebook](01-graph-construction.ipynb) · [Feature and readiness notebook](02-features-and-readiness.ipynb) · [Feature dictionary and replay](../../analysis/phase1/README.md) · [Aggregate data](summary.json)

## 1 · Release and scope

The source remains the frozen Refined Relay-v3 reservation. One independent graph was built at each cutoff. Training diagnostics use worlds 001–036. Validation 037–048, test 049–060 and shift 061–066 were converted using the same fixed rules and checked for integrity. Their labels were left unopened. No fitted scaler, classifier, threshold or GraphSAGE checkpoint was produced.

| Scope | Worlds | Registered accounts | Observed payments | Association records |
|---|---:|---:|---:|---:|
| All eight-day snapshots | 66 | 396,000 | 3,679,412 | 1,037,900 |
| Training subset | 36 | 216,000 | 2,022,529 | 567,786 |

These are synthetic observations. Each snapshot already contains its final day and overlaps the longer history. Adding the 30-day file would double count events. The setup supports retrospective investigation at cutoff. It cannot establish whether a model would have warned before the first suspicious payment.

## 2 · Graph construction and integrity

Each graph stores a 6,000 × 26 account matrix. Its directed edge index preserves each distinct transfer instruction, including parallel payments. Each withdrawal stays attached to the sender. Optional device and beneficiary relations use separate provider-scoped reference nodes. Account IDs, event IDs and reference keys live in separate private trace files.

| Training graph measure | Count | Meaning |
|---|---:|---|
| Active accounts | 135,904 | At least one payment in the last day, including exits |
| Transfers | 1,890,766 | Directed messages before adding reverse adjacency |
| Distinct ordered pairs | 443,998 | Unique sender and receiver within world |
| Withdrawals | 131,763 | No synthetic recipient |
| Transfer isolates | 29,043 | No eight-day transfer in either direction |
| Device links / references | 317,346 / 139,643 | 129,849 accounts observed with a link |
| Beneficiary links / references | 250,440 / 47,465 | 116,209 accounts observed with a link |

![Training-world volumes and account coverage](coverage.png)

Incoming and outgoing neighbor means were computed independently using sparse matrices. Results for the three busiest nodes in each direction per world agreed with direct event-list averages within numerical tolerance. Zero-degree rows receive zero neighbor vectors. The maximum training array payload was **2.93 MiB per world**, excluding private traces, runtime overhead, intermediate activations and optimizer state. This is an input size measurement. Peak training memory still needs measurement.

### Check against the previous IBM and Relay comparison

The new transfer graphs reproduce the refined eight-day repeat, isolation and strong-component rates from the [previous benchmark](../discovery/README.md). Values use equal weight per Relay world. IBM values come from the previously verified HI-Small and LI-Small windows. No IBM or v2 transactions were merged into training.

| Measure | IBM HI / LI | Revised v2 | Original v3 | Refined v3 |
|---|---:|---:|---:|---:|
| Repeated transfers | 83.22 / 83.23% | 67.00% | 74.59% | 76.48% |
| Isolated accounts | 19.83 / 20.31% | 3.25% | 16.65% | 13.45% |
| Largest strongly connected component | 2.32 / 1.54% | 58.26% | 13.01% | 4.03% |

![Repeat, isolation and strong-component shares across synthetic sources](topology.png)

Refined v3 remains more connected than the IBM reference. Frequent counterparties also receive more weight under event-level aggregation. Compare event-weighted means against one vote per distinct neighbor. IBM transaction flags cannot establish equivalent ring membership or validate local role definitions.

## 3 · What should be predicted?

The original active-core target includes accounts whose role may be passive. The [training audit](../../analysis/phase1/audit.py) preserves that target and creates a **proposed conservative mask** for comparison. It excludes active distribution recipients and relay collectors without a visible episode withdrawal from the training loss. Neither group becomes a benign example. The mask uses private roles and must never select accounts at inference.

| Training population | Accounts |
|---|---:|
| Original active core | 3,326 |
| Active distribution recipients excluded | 480 |
| Active relay collectors without visible withdrawal excluded | 107 |
| Proposed positives | **2,739** |
| Active negatives | 132,578 |
| Proposed eligible total | **135,317** |
| Inactive core outside scoring | 10 |

Positives comprise **1,958 relay roles, 621 cycle roles and 160 distribution hubs**. Their pooled prevalence is 2.024%, roughly 48 negatives per positive. World prevalence ranges from 0.24% to 4.49%, with 9–164 positives per world. A system predicting every eligible account benign would attain about 98% accuracy and recover zero positives.

![Positive prevalence by training world and family](targets.png)

The mask is deliberately conservative. It can exclude collectors that redistribute funds through other routes, and a labelled relay may have incomplete evidence. A distribution hub can receive an account score, while the existing two-person group ranking rule still excludes a single active hub. Keep those hypotheses in a separate queue. Retain the original active-core population and all planted episodes as additional evaluation denominators so exclusions cannot inflate coverage silently.

## 4 · Feature engineering and leakage review

The [dictionary](../../analysis/phase1/README.md) defines 13 columns for each of two windows. Nine describe the account's own cash flow and timing. Four describe distinct neighbors, recurrence and reciprocity. Counts, paise totals, degree and inactivity use fixed log-one-plus transforms. Net flow and repetition use bounded ratios. Rapid forwarding requires a strictly later outgoing transfer within 15 minutes.

- **Use 17 local features first.** The daily and eight-day inactivity columns are identical on active accounts. The training loader omits eight-day inactivity and retains the original 26 columns on disk.
- **Use 25 features for the extended comparison.** Adding eight graph statistics tests whether simple topology explains improvements. Keep raw edge amounts and ages for tracing. Leave optional device and beneficiary relations out of the first experiment.
- **Watch redundancy.** Six column pairs have absolute Pearson correlation above 0.90. Daily receipt count and incoming degree correlate at 0.984, while exit count and exit value correlate at 0.965. Report regularized and reduced-feature sensitivity. The feature notebook includes zero shares, minima, medians, 95th percentiles and maxima for every column.

### Single-feature rank separation

The table gives the probability that a randomly chosen proposed positive has a larger feature value than a negative, counting ties as half. The second column uses all 132,578 negatives. The third uses the 8,364 active legitimate settlement controls within that population. These are pooled training diagnostics with no classifier fitting.

| Feature | All negatives | Settlements |
|---|---:|---:|
| Daily incoming value | 0.815 | 0.527 |
| Daily distinct senders | 0.796 | 0.491 |
| Daily receipt count | 0.770 | 0.490 |
| Daily net flow share | 0.749 | 0.472 |
| Eight-day rapid forwarding | 0.729 | 0.543 |
| Daily rapid forwarding | 0.694 | 0.546 |

![Single-feature separation against all negatives and legitimate settlements](separation.png)

Across all 26 columns, the largest absolute difference from 0.5 against settlements was 0.0484. This limits the evidence for any single-feature shortcut on that cohort. It does not rule out multivariate shortcuts, activity bias or effects from the simulator placing every labelled episode on the final day. An advantage from GraphSAGE remains an open empirical question.

## 5 · Readiness checks

| Check | Result |
|---|---|
| Release boundaries | Source digests checked. World account IDs are disjoint and eight-day windows do not overlap. |
| Time and observation | Builder rejects future availability, events outside the window, unsettled payments, invalid links and payments predating account opening. |
| Traceability | Training sender, receiver, value and event identity reconstructed for every observed payment. |
| Feature quality | Finite matrices on all worlds. No constant column in the pooled eligible training population. |
| Input separation | Graph arrays contain no target, role, seed or split fields. Training supervision is stored and checked separately. |
| Leakage regression | Tests cover timestamp ties, cutoff boundaries, identifier and row-order changes, optional metadata, provider scope and expired links. |
| Loader | Both views loaded across the 36 training worlds with matching target counts. The training loader rejected world 037. |
| Remaining uncertainty | No held-out scores, cross-source performance, measured training memory or real-world validation. |

## 6 · Recommended next experiment

1. Review the proposed role mask and single-hub queue before fitting. The project [training gate](../../DATA.md) requires explicit owner authorization.
2. Fit a weighted logistic baseline on 17 local columns, then compare tree models and two-layer directional GraphSAGE using the same accounts, cutoffs and input columns. Estimate any scaling and class weights on training worlds only. Run the extended feature view as an ablation.
3. Compare direct account PR-AUC, precision, recall and settlement exposure. For groups, freeze the same discovered proposals and evaluate the top 10 and 25 per world. Rematch one-to-one at each workload. Report distinct benign core accounts, hubs and family-level misses. Bootstrap whole worlds.
4. Preserve the [discovery ceiling](../discovery/README.md). Before ranking, 637 of 691 patterns matched structurally. Only 488 met the existing multi-account review rule. Improving account ranking alone cannot recover absent proposals.
5. Choose configurations on validation only. Use test once after locking the protocol. Assess shift separately. Preserve both the original and role-specific denominators.

[Builder](../../analysis/phase1/graphs.py) · [Loader](../../analysis/phase1/loader.py) · [Tests](../../analysis/phase1/checks.py) · [Reproduction instructions](../../analysis/phase1/README.md)
