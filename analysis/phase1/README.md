# Phase 1 · Feature dictionary and replay

[Readiness report](../../reports/phase1/README.md) · [Builder](graphs.py) · [Training join](loader.py) · [Offline audit](audit.py) · [Checks](checks.py)

## Observed feature contract

Use one independent graph per Refined Relay-v3 Snapshot. Each feature has two prefixes, **day_** for the latest 1,440 minutes and **week_plus_day_** for the entire 11,520 minutes including the scoring day. Intervals exclude the left endpoint and include the cutoff. Only settled INR events with occurrence at or before availability and availability by cutoff are accepted. Inconsistent input stops the build. Use the supplied eight-day snapshots alone. The 30-day history overlaps.

The stored matrix contains 26 float32 columns. The exact order is recorded in schema.json. L means natural log of one plus the raw nonnegative quantity. Values use integer paise before transformation. Ratios and indicators are untransformed. All sums and counts use observed payments. No population statistics enter construction.

| Suffix | Definition per account and window | View |
|---|---|---|
| received_count | L of incoming transfer count | Local |
| sent_count | L of outgoing transfer count, excluding exits | Local |
| exit_count | L of withdrawal count | Local |
| received_value | L of total incoming transfer value | Local |
| sent_value | L of total outgoing transfer value | Local |
| exit_value | L of total withdrawal value | Local |
| idle_minutes | L of minutes since last payment in either direction, including exits. Use window length for no activity | Local, day only in loader |
| retained_share | Incoming minus outgoing transfers and withdrawals, divided by total incoming plus outgoing plus withdrawals. Zero if no volume. This is observed net flow, not a balance | Local |
| fast_onward | One if any transfer was sent 1–15 minutes after any receipt within the same window. No amount or counterparty match required | Local |
| in_degree | L of distinct senders | Extended |
| out_degree | L of distinct transfer recipients | Extended |
| repeat_share | Outgoing transfers beyond the first to each recipient divided by all outgoing transfers. Zero if none | Extended |
| reciprocal_degree | L of distinct counterparties appearing in both directions | Extended |

Eight-day idle time duplicates daily idle time on the active scoring population. Preserve both for inspection. The loader omits the longer column across all rows in both views. Start with the **17 local columns** for the tabular and graph comparison. The **25 extended columns** add eight network features for an ablation. Use separate tests for fast forwarding and history. Keep association metadata outside the first comparison.

## Files and array conventions

- **data/relay-v3-phase1/{split}/world-NNN.npz** contains x, active, edge_index, edge_paise, edge_age, exit_node, exit_paise, exit_age and two optional relation sets. The active boolean indicates at least one final-day payment including exits. All 6,000 accounts stay in the graph for context.
- **edge_index** is int64 with shape (2, E). Row zero gives senders and row one receivers. Event order matches the trace. Parallel events are retained. For incoming aggregation use the supplied orientation. Reverse the rows for outgoing aggregation and use a separate mean. No exit creates a neighbor. Edge ages are whole minutes before cutoff. Raw edge attributes support auditing and are excluded from the first node-only feature comparison.
- **device_index** and **beneficiary_index** map accounts to separate provider-scoped reference indices. Each has matching age and quality vectors. Keep the two namespaces distinct. Links must be available, valid at cutoff and no older than the context window. Missing links provide no evidence of innocence. Reverse relations can be derived by swapping rows. Do not interpret these links as transfers.
- **Sibling JSON** holds the account and event keys and reference maps for tracing. Keep them private. Never use indices or identifiers as numeric predictors. Source snapshot digests in schema.json and SHA-256 inventories bind each release.
- **data/relay-v3-phase1-supervision/** stores 36 training files only. Original core, proposed eligible mask, passive recipient flag and unsupported collector flag stay outside the graph. Use y only where mask is true. The loader gives other rows a sentinel of −1. Never pass eligibility or any target field to message passing. Training masks cannot be derived at inference. Score all active accounts and retain full-population metrics alongside the role-specific analysis.

```python
from analysis.phase1.loader import load_train

graph, y, loss_mask = load_train(1, view="local")
print(graph["x"].shape, graph["edge_index"].shape, loss_mask.sum())
```

## Reproduce locally

Use Python 3.12 with the [analysis dependencies](../relay_v2/requirements.txt), the verified [refined pack](../discovery/README.md) and reports/discovery/profiles.json. Run from the repository root. The immutable pack builder checks existing artifacts before publishing. New data or altered features require separately versioned output directories. Keep all private data under the ignored data directory.

```powershell
$py = ".cache/eda-v2/Scripts/python.exe"
& $py -m analysis.phase1.checks
& $py -m analysis.phase1.graphs
& $py -m analysis.phase1.audit
& $py -m analysis.phase1.publish --execute
& $py -m analysis.phase1.publish
```

The last two commands need only the reviewed aggregates, notebooks and report in this checkout. They execute the GitHub notebooks, validate stored images and render the HTML. Reconcile narrative values after any data change. The two notebooks analyze reviewed aggregates so GitHub readers never need raw labels or transfer records. Full feature generation and trace checks run in the local modules above.
