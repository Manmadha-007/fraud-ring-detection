# Relay-v3 local research workflow

[IBM, v2 and v3 comparison](../../reports/eda-v3/README.md) · [Generator](generate.py) · [EDA](compare.py) · [Tests](checks.py)

The notebooks are the source for all charts. They read only the included summary.json and matched.json. GitHub can show stored PNG outputs without a kernel. No raw transactions, account IDs, private seed list or labels are needed to reproduce the charts.

## Reproduce the reviewed figures

Use Python 3.12 and the [pinned analysis dependencies](../relay_v2/requirements.txt) from the repository root. The application environment stays separate.

```powershell
python -m venv .cache/eda-v3
$py = ".cache/eda-v3/Scripts/python.exe"
& $py -m pip install -r analysis/relay_v2/requirements.txt
& $py -m analysis.relay_v3.publish --execute
& $py -m analysis.relay_v3.publish
```

On other systems use the equivalent venv interpreter. The execution step runs all notebooks in filename order and extracts their PNGs. The publish step validates notebook structure, outputs, matching image bytes and relative links, then embeds the figures into the HTML. Review the narrative against the actual results before rendering a different release.

## Rebuild from private data

Start with the checksummed public and revised v2 packs in [DATA.md](../../DATA.md) and their reviewed v2 aggregates. Stop on failed commands. The IBM graph comparison uses the fixed eight-day reference. To independently regenerate the reference for comparison without editing v2 reports, run the first command. The next command rescans IBM paid-rupee rows and format and clock statistics. The data generator checks the IBM reference before simulation.

```powershell
& $py -c "from analysis.relay_v2 import benchmark as b; saved=b.baseline(); b.REPORT=b.REPO/'.cache'/'v3audit'; b.run(); print('Equal IBM graphs',saved==b.baseline())"
& $py -m analysis.relay_v3.compare ibm
& $py -m analysis.relay_v3.checks
& $py -m analysis.relay_v3.generate standard reserve
& $py -m analysis.relay_v3.generate pilot generate
& $py -m analysis.relay_v3.generate pilot verify
& $py -m analysis.relay_v3.generate standard generate
& $py -m analysis.relay_v3.generate standard verify
& $py -m analysis.relay_v3.compare
& $py -m analysis.relay_v3.matched
& $py -m analysis.relay_v3.publish --execute
& $py -m analysis.relay_v3.publish
```

The first reservation saves private world seeds, cutoffs, bands and splits in data/relay-v3-design.json. Keep the design alongside the pack. A clean reservation creates different populations. Reusing the same design, source and runtime permits hash-checked replay. The immutable builder stages a fresh pack and refuses to replace changed content. Verify audits a saved release without rebuilding it. Small and pilot each have three training-only worlds at 600 and 3,000 accounts. Standard and large use 66 worlds at 6,000 and 12,000 accounts respectively. Each profile lives separately. Large is optional and untested here. No selection on evaluation outcomes.

## Observation contract

- observed/{split}/world-*.json retains Snapshot schema 1 with a 24-hour activity period and seven prior days. All UTC timestamps obey occurrence and availability cutoffs. Device observations describe associations only. Channel metadata is optional and kept separate.
- history/{split}/world-*.json.gz is a JSON array of visible 30-day payments. Each row contains minute, payment ID, sender, receiver (null for exit), INR paise, availability minute, channel and illustrative denomination. Minute zero is cutoff minus 30 days. The interval is open on the left and closed on the right. For historical replay enforce both times again at each earlier cutoff. Last-eight-day records overlap the Snapshot. Do not concatenate the two feeds. Do not use final-day labels as targets for earlier dates.
- channels/{split}/world-*.json maps visible Snapshot payment IDs to channel, illustrative currency and rounded minor-unit quote. Only INR settles. The fixed rates are synthetic scenarios. No exchange market, reporting currency gain or cross-border clearing is simulated. Channel assignment is randomized after amount generation. Keep these nominal fields out of primary features pending review.
- truth/{split}/world-*.json holds positive episodes, controls, private types, opening endowments, external credits, closing balances, withheld postings and declined ordinary instruction counts. Never expose these files, seeds, manifest, designs, split names, future observations or latent types to feature construction. IDs support joins and provenance only.

Each core is the group hub plus participating intermediaries or recipients. Contextual payers are excluded. In a relay, disjoint chains converge at the hub. In a cycle, an initial receipt precedes a directed circuit through the other members. In a distribution, an initial receipt precedes transfers to distinct recipients. A later hub exit is optional for all three. These are assigned synthetic roles, never evidence of culpability in a real case. A positive account must also be active at cutoff. Matched controls share the same shape generator and can be incomplete. Roles do not overlap across planted groups in one world. The evaluation target remains the final day only.

## Assumptions and provenance

| Choice | Basis | Limit |
| --- | --- | --- |
| Monetary units, shared rounding and timing | Reuse [v2 calibration](../relay_v2/README.md). Use INR paise, with common 1, 100 and 1,000 paise steps. | Synthetic values reflect the customer mix. |
| Persistent commerce | Beta(11, 1.2) loyalty, primary merchants, supplier payments, local peers and quieter accounts. Direction motivated by IBM repeat and component differences. | Exact rates are assumptions. No v3 target for a particular UPI merchant share. |
| Time and funding | Thirty local days, monthly salary and bill dates, quiet-account returns, private external credits, attempted compensating payments and cash exits. | Synthetic calendar dates are indices. No holidays, credit products or recurring cross-month proof. Reversing instructions settle independently when funded and lack refund linkage. |
| Codes | Transfer channel draws 66/22/12% instant/bank/card. Bank payments of at least INR 100 can have USD or EUR quotes, set at 85 or 95 INR per unit. | Illustrative only. No current price or banking rule is implied. |
| Groups | Approximate 0.5, 3 or 6 groups per 1,000 registered accounts, jittered by 5%. Matched controls at 8 per 1,000. Relay/cycle/distribution weights 55/22/23%. Exit draw 75%. | Experimental stress levels, unrelated to true fraud prevalence. |
| Observation shift | Missingness increases from 2.2% to 8.5%, delay scale rises from 5 to 20 minutes, family weights become 20/40/40%. | Joint shift. Cannot isolate individual causes. |
| Ground truth | Commercial accounts and recent openings can take core roles. Payers must have at least INR 500 of minimum free funds. The generator limits prior repetitions to dates when all participants existed. | Conservative funding selection can bias the payer population. All groups still share a simulator. |

Payment and association reporting share delay draws independent of planted class. Sending and receiving are not interchangeable. Concurrent outgoing instructions cannot spend a receipt from the same minute. Opening funds count at account opening, credits are available at their posting minute, and withdrawals leave the system. Distinct instructions with identical visible attributes retain independent IDs. The validator checks each posting, interval, path, visibility mask, ledger, identity boundary and saved checksum. Held-out truth is used solely for generation and integrity checks. The comparative EDA uses training worlds and held-out inventories only.
