# Offline discovery · revision 1

[Comparison and decision](../../reports/discovery/README.md) · [Search](search.py) · [Matcher](evaluate.py) · [Simulator](../relay_v3/generate.py)

This experiment uses the existing Snapshot record. It adds no server endpoint. Keep event traces local. The public notebooks use only aggregate counts. Run from the repository root in the [analysis environment](../relay_v3/README.md) with Python 3.12 and the [pinned dependencies](../relay_v2/requirements.txt).

## Replay

The saved notebooks can run without a data pack. Validate the charts and generate the single-file HTML report with the second command. The Markdown interpretation describes the current local reservation. Review its numbers again after changing data or code.

```powershell
$py = ".cache/eda-v2/Scripts/python.exe"
& $py -m analysis.discovery.publish --execute
& $py -m analysis.discovery.publish
```

For a full local audit, start with the original IBM prepared files, revised v2, standard v3 and previous EDA summaries described in [DATA](../../DATA.md). Stop if any command fails. Run the IBM comparison first. Then generate the separate refined pack if absent and verify it. Complete by running both publication commands above.

```powershell
& $py -m unittest analysis.discovery.checks analysis.relay_v3.checks
& $py -m analysis.discovery.reference
& $py -m analysis.relay_v3.generate refined generate
& $py -m analysis.relay_v3.generate refined verify
& $py -m analysis.discovery.evaluate
& $py -m analysis.discovery.profile
```

The private reservation in data/relay-v3-refined-design.json controls replay. Keep it with the ignored data/relay-v3-refined pack. New reservations produce independent results. Generation stages a complete pack and refuses changed replacements. The original v3 pack and splits remain intact. The revision changes popular merchant selection, processor flows, repeat affinity, refunds, pooling, recurrence and group scheduling. Pooled orders can fail independently under the ledger balance check. These are stylized instructions. No real-world prevalence or currency calibration is assumed.

To inspect a proposal privately, pipe one observed Snapshot to the search module. It writes JSON lines containing sensitive synthetic event and account identifiers. Keep the output out of tracked files.

```powershell
Get-Content -Raw data/relay-v3-refined/observed/train/world-001.json | & $py -m analysis.discovery.search
```

## Frozen exploratory search

Use a single observed currency per run. Transfers in the INR Snapshot settle in paise. Work on the open-left, closed-right final day using availability by cutoff. Keep seven earlier days for context and baseline features. Avoid duplicate counting with the overlapping history. IDs identify parallel transactions and resolve ties. A tied minute cannot establish onward ordering.

- Relay search extends incoming payments backwards on simple paths of two to four transfers. Require disjoint pre-hub nodes, starts within one hour and two to six paths. Seed each compatible pair then greedily extend, longest paths first. Retain intermediaries. Add the collector only with a qualifying exit.
- Cycle search follows three to six strictly ordered payments closing on the initial sender, without another repeated node. Attach the most recent compatible external funding payment if available. All loop nodes actually send. For both path families use a two-hour maximum step, four-hour path span and onward value of 30–110% of the previous leg.
- Distribution search begins with a receipt and considers two to six distinct non-payer recipients over three hours. Each payout must represent 5–65% of that receipt and 45–220% of the first payout. Starting at each possible first payout, greedily add later payouts within remaining funds. Retain groups distributing 30–100%. The active core is the hub. Recipients appear in context and the structural membership used for pattern evaluation.
- Attach the first qualifying withdrawal within two hours of the last transfer, worth 20–115% of the reconstructed amount. Traces show compatible transactions. They cannot establish the provenance of money in a pooled account.
- Consider the latest 96 transfer anchors per direction per hub, eight compatible predecessor or successor options per path step, 32 relay routes per hub and 12 payout options per receipt. Count discarded options. These limits bound expansion, while adjacency scans and candidate pairing can still be expensive. The reference mode removes these caps. Time, amount and greedy grouping remain fixed.
- Within a family, collapse overlapping candidates with core Jaccard at least 0.8 and witness Jaccard at least 0.5. Prefer more structural members, then more evidence, then deterministic trace order. Finally suppress strictly nested evidence for the same hub and family only when both core and structural sets are contained.
- A match requires an overlapping interval, shared planted transfer, same family and membership Jaccard at least 0.5. Sort stable IDs and solve maximum-weight assignment with eligible weight equal to episode count plus one plus Jaccard. This maximizes match count before summed overlap. Use structural members for the footprint audit and active roles for the strict lane. Match exact recoveries independently. No truth enters proposal formation.

## Proposed pre-fit experiment

The policy below is a development proposal. The [training gate](../../DATA.md#training-readiness-gate) remains open.

1. Use refined worlds 001–036 for training, 037–048 for validation and 049–060 for locked testing. Reserve 061–066 for observation shift. The manifests identify the cutoffs and checksums. Keep revised v2 and original v3 separate as regressions. Exclude teaching fixtures. Compare with identical populations and cutoffs.
2. Eligible accounts participate in any settled final-day payment, including exits. Exclude inactive nodes from scoring. Build separate inbound and outbound relations using eight days of visible transfers. For each account start with log-one-plus directional counts and total paise, exit counts and elapsed minutes since last activity, clipped at each window length, for one and eight days. Use count zero to distinguish no events. Exclude IDs, exact posting precision indicators, lag, calendar date, simulator fields, labels and future observations. Start without device and beneficiary edges. Add their separate relations only as a controlled ablation.
3. Compare a weighted logistic model on own activity to a two-layer directional GraphSAGE model using the same input columns. Separately evaluate the existing transparent comparator where its relay terms are defined. Keep unsupported comparator cells unavailable. Compare top-two raw core means on identical eligible groups. Also measure direct account ranking and maximum group-derived referral per core account. Fit preprocessing only on train after approval.
4. Evaluate the top 10 and 25 groups per world, or all eligible if fewer. Resolve ties by stable evidence trace. Compare precision, recall, F1, actual workload and distinct benign exposure at each budget. Rematch after selection. Track unranked misses and bootstrap whole worlds. Use validation for checkpoint choice. Evaluate locked test once and report shift independently.
5. Resolve distribution supervision first. The existing truth includes passive recipients. Training directly on that target would reward passive receipt. Keep distributions in a separate structural queue pending approval of a hub-only target or evidence of independent active roles. Report all-family denominators even when a family is excluded from ranking. No threshold or fitted artifact exists.
