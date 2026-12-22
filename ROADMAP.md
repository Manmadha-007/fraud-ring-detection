# From four transfers to a defensible case

> **Phase 7 · Local integration**
> The local integration milestone is complete. Next gates are review, permission to publish, isolated staging, cross-user and recovery checks, and rollback rehearsal. See the [release plan](reports/phase7/operations.md).

**Finish line.** A judge chooses a synthetic scenario, runs GraphSAGE, traces the transfers and compares legitimate activity at different thresholds. An authorized investigator records and reopens a decision. Rehearse inference on Render and again on the fallback laptop with Wi-Fi off.

## Phase 0 and the training gate

Phase 0 reconciles the hosted foundation, local data preparation, EDA, validation tests and diagrams. F01 remains the next application milestone. No model training or deployment belongs to Phase 0.

```mermaid
flowchart LR
    P["Phase 0 foundation"] --> F["F01 teaching preview"]
    F --> G["F02 temporal search"]
    P --> V["Relay v2 and repeat EDA"]
    V --> A["F03a coverage and frozen policy"]
    G --> A
    A -->|Owner approval| M["F02G training and inference"]
    M --> E["F03 comparison"]
    E --> D["F04 decisions"]
    D --> R["F06 live and offline rehearsal"]
```

Keep F05 optional. Follow the [training readiness gate](DATA.md#training-readiness-gate) before any fitting.

Use [PROGRESS.md](PROGRESS.md) for current status, [SPEC.md](SPEC.md) for the nine requirements, [ARCHITECTURE.md](ARCHITECTURE.md) for the data and evaluation contracts and [DESIGN.md](DESIGN.md) for screen behaviour. This roadmap proposes an order of work. All examples below are synthetic design checks.

## Mandatory free deployment

| Phase | Delivery and acceptance |
| --- | --- |
| Foundation | Build static files for Vercel Hobby and verify the Render Free FastAPI health check. Test Supabase Free membership under row-level security. Record the deployed URLs after account setup. |
| F01–F02 | Keep the dataset bounded. Serve synthetic previews from Render. Persist versioned hosted runs in Supabase Postgres. Retain SQLite for the local fallback. |
| F02G–F03 | Train offline and benchmark the exported GNN on Render within 512 MB. Compare hosted predictions with local scores. Serve interactive evidence and threshold evaluation on Vercel. |
| F04 | Add Supabase Auth sign-in, investigator-only decisions, tenant isolation and durable case replay. |
| F06 | Rehearse Vercel → Render → Supabase after sleep and redeploy. Check plan limits, cold starts and failed-run recovery. Repeat the offline journey. |

Follow [deployment instructions](DEPLOYMENT.md). If a free limit is reached, reduce the workload or pause. Paid upgrades are outside scope.

## Source readiness

The [data inventory](DATA.md) covers five external benchmarks, two teaching views and 30 labelled INR populations. Use IBM AML v8 HI-Small and LI-Small for transaction comparisons. The three published AMLSim samples provide account flags only. The INR populations provide explicit roles and witnesses. The [exploratory analysis](reports/eda/README.md) found systematic differences in rounding, reporting delays and device timing. Before fitting, revise those simulation processes in a separate data version, confirm the eligible account window, recheck evidence coverage after limiting and merging candidate groups, and freeze proposals and comparison policy.

## The case we should be able to explain

Two customers send small payments. Six minutes after receiving INR 480, A forwards INR 440 to C. Twenty-seven minutes after receiving INR 520, B forwards INR 460 to C. C later withdraws INR 850. A and B have an observed device in common.

| Evidence | What the investigator can conclude | What remains uncertain |
| --- | --- | --- |
| Two ordered paths converge on C | A and B each received money before forwarding it. | The records cannot trace individual rupees through mixed balances. |
| C has a recorded exit | The withdrawal can be inspected alongside the transfers. | A shared destination could be a settlement account. |
| A and B share a device observation | The link may justify closer review. | A shared terminal or a noisy device identifier could explain it. |
| X and Y only paid into the paths | They provide context for the investigation. | There is no basis here to count them as participants. |

Build a second group with identical amounts and delays, separate devices, high customer volume and repeated settlements. The judge should be able to compare the histories side by side. If both groups always get the same treatment, investigate the missing evidence and report the error.

## Build sequence

Each row is a suggested Codex thread and reviewable PR. Split a row further if it cannot be tested independently in one PR. Use the parent feature ID in the delivery board. Keep a feature open until its whole journey works. Begin each change from updated main and apply the [Definition of Done](AGENTS.md).

| Order | Work and owner | Deliverable | Evidence required before moving on |
| --- | --- | --- | --- |
| 1 · F01 | Data and UI | Choose **Mixed activity** or **Settlement only** and inspect a chronological ledger with cutoff, source coverage and counts. | Same seed recreates the observations. Altering hidden labels leaves the preview unchanged. A late event stays out of the earlier snapshot. |
| 2 · F02a | Graph | Build a time-ordered graph from the observations. Return proposed members, contextual accounts and exact events for each group. | The worked case yields A, B and C. Moving the forwarding payment before its receipt breaks that path. Report which planted episodes have no candidate. |
| 3 · F02b | Graph and platform | Compute preliminary comparator scores, store versioned runs in Supabase Postgres online and SQLite locally and expose run status, alerts and evidence through FastAPI. | Hand-check the score. Repeated submission returns the same run. Deny invalid sessions and cross-origin writes. Interrupted runs cannot appear as zero alerts. |
| 4 · F02c | Investigation UI | Let the judge run detection, open an alert and follow the same event in the graph and ledger. | Trace each leg and the withdrawal on desktop and phone. Offer keyboard navigation, visible limitations, retry and a genuine no-results state. |
| 5 · F03a | Evaluation | Verify the prepared 18/6/6 world split. Freeze the candidate set and comparison policy. | Remove identifiers and future observations from features. Confirm that the detector runs without the truth files. Keep the teaching pair out of reported performance. |
| 6 · F02G | ML and platform | Train GraphSAGE, package the selected checkpoint and run inference on the chosen snapshot. Connect its priorities to the alert list and evidence view. | Verify offline scoring without truth files, model-dependent ordering on a controlled fixture, reproducibility and a recoverable error for invalid weights. |
| 7 · F03b | Evaluation | Compare account methods, then rank identical proposed groups. Implement one-to-one group matching and benign-account counts. | Check duplicates, merged rings, missed groups, innocent members, ties and empty denominators against examples calculated by hand. |
| 8 · F03c | Evaluation and UI | Show a threshold slider, alert workload, precision, recall, F1 and false positives by legitimate cohort. | Moving across a stored score changes inclusion and rematches the groups. Returning to the original threshold restores the same counts. |
| 9 · F04 | Platform and UI | Let an authorized investigator confirm or dismiss a case with a reason and reopen the history. | Deny judge writes to decisions. Handle double clicks and stale edits. Restart and recover the original evidence, actor, score, time, versions and decision. |
| 10 · F05 | Graph and UI, optional | Let an investigator challenge a questionable device association and inspect a separate recomputation. | Explain the changed score or disappearing candidate. Preserve the original case, decision and evidence. |
| 11 · F06 | Quality and owner | Rehearse the public URL and the complete offline judge journey on the actual Windows laptop. | Run the release checklist below on the exact build intended for the demo. |

**Minimum release path** includes F01, all of F02, F02G and F03, F04 and F06. F04 can start once F02G supplies stable scored alerts. F05 is optional. Reserve the rehearsal before adding additional model variants or UI work.

For planning, start with 15% of the available effort for F01, 20% for F02, 20% for F02G, 20% for F03, 10% for F04 and 15% for F06. These are estimates for the core release, including tests in every step. Revisit them after the first real run. Schedule optional work only if the core is on track.

## What to build at each milestone

### F01 · Produce a replay the detector can trust

Use [the local generator](scripts/prepare_synthetic.py) and its separate truth files. Follow the [worked pair](SPEC.md) using seed 17 and the 10:00 UTC cutoff on 15 January 2026. Give the generator a private answer key containing planted episodes, core accounts, contextual payers, event IDs and legitimate cohorts. Decide those roles before generating payments. The detector receives only observable records. A separate training process uses development labels as targets.

The first useful test is a payment made at 09:50 and first reported at 10:05. A 10:00 replay must exclude it. A later replay can use it. Check exact retransmissions, conflicting IDs, unknown endpoints, positive integer paise and tied timestamps. Serve a bounded preview through the two read-only scenario routes. Keep the starter illustration visibly separate.

### F02 · Discover groups before ranking them

Keep parallel transactions and their direction. Link devices and beneficiary references as supporting evidence. An association is never a transfer. Search settled transfers over 24 hours with seven days of prior context. Begin with up to three transfers per ordered path and two distinct intermediaries converging on one destination. Identify the collector using its onward evidence. Bound work at busy hubs and disclose omitted evidence.

Measure **proposal recall** before scoring. If only eight of ten planted rings appear anywhere among the candidates, a perfect ranker can recover at most eight. Inspect the missed paths before adjusting score weights or training a model.

The following arithmetic tests the transparent comparator only. The trained GNN produces its own scores. The [proposed scoring policy](ARCHITECTURE.md) gives a useful hand check for the relay fixture.

| Component | Calculation | Priority points |
| --- | --- | ---: |
| Independent paths | Two qualifying paths | +40 |
| Speed | One of two relays forwards within 15 minutes | +12.5 |
| Shared device | Quality 0.75 and two observed users | +15 |
| Value forwarded | INR 900 of INR 1,000 across the relays | +13.5 |
| Earlier repetitions | One of four previous comparable days | -5 |
| **Total** | **Illustrative review priority out of 100** | **76** |

With the same paths, timing and amounts, a settlement with no shared device and four prior repetitions would score **46** under these assumptions. Both can be graph candidates. A threshold of 70 would include only the first. These figures test the calculation. They say nothing about real-world accuracy or the optimal threshold.

The graph should open on the evidence for one selected case. Use the planned React, TypeScript and Cytoscape.js interface when the linked selection requires it. Keep the ledger usable on its own. Verify the packaged frontend works offline.

### F03a → F02G · Train and integrate GraphSAGE

Freeze independent development, validation and test worlds before fitting. The project requires GraphSAGE as the primary ranker. Temporal search supplies the candidates and original witnesses. The GNN learns from each account and its neighbours, including directed transfers, device links and beneficiary references.

- Train offline to predict active core membership. Select weights and threshold on validation. Package the model with its feature transforms and schema. Follow the [model contract](ARCHITECTURE.md).
- Score every active account on the selected snapshot. Average the two highest core member scores for each proposed ring. Display those contributions alongside the dated evidence and use that priority for sorting, thresholding and audit history.
- Require live local inference for a new judge run. If loading fails, explain the error and offer retry. Preserve any previous complete run under its original timestamp.

### F03 · Ask whether the graph earns its place

Build independent synthetic worlds with varied timings, amounts, device quality, repeated settlements, shared devices and suspicious activity without device links. Include ordinary high-volume collectors. Avoid a generator where one flag always reveals the label. Separate development, validation and locked test data by world and time. Prevent the same underlying episode or overlapping observation windows from straddling splits. Choose the threshold on validation, then report locked results with counts and limitations. Label further slider exploration separately.

| Question | Fair comparison |
| --- | --- |
| Does relational evidence improve account referrals? | Score the same active accounts at the same times. Compare a non-graph method using each account's own amounts, timing and counts with GraphSAGE and the transparent graph method. |
| Does the graph score rank proposed rings better? | Hold candidate groups and witnesses fixed. Compare the mean of the top two local member scores with the same aggregation of GNN scores and with the transparent formula. All methods here use graph proposals. |
| How many innocent accounts are implicated? | Count distinct benign accounts incorrectly proposed as core, including those inside a correctly matched ring. Show counts and rates for each legitimate cohort. |

Use the [matching contract](ARCHITECTURE.md). Require overlapping times, a shared planted transfer and sufficient core membership overlap. Match one alert to at most one planted episode and vice versa. Recompute the matches at each threshold using frozen unrounded scores.

**Hand test.** Suppose there are three true groups and four alerts. Two alerts match distinct groups, one duplicates a match and one flags a legitimate collector. Precision is 2/4, recall is 2/3 and F1 is 4/7. If a stricter threshold removes only the two false alerts, precision rises to 2/2 while recall stays at 2/3. If it then drops a true match, recall falls to 1/3. Never hardcode this pattern into the UI. Show unavailable values when truth or a denominator is missing.

### F04 and F05 · Make decisions reviewable

Store the original alert evidence with its run and scoring policy. Append each authorized decision with a server-derived actor, timestamp, reason and prior version. Verify that a retry cannot create two decisions. Do not let threshold exploration change a saved decision or become new training truth.

For the optional challenge, exclude the shared device observation in a separate replay. Rerun GraphSAGE and report the measured change, including no change. Only the transparent comparator has a predetermined change from 76 to 61. Show which observation changed the result. If the candidate ceases to exist, explain why instead of fabricating a replacement score.

### Model evaluation gate

Compare all three methods at a matched review budget. Report locked results even if a simpler method wins. Record CPU latency, missed groups and benign accounts implicated. If changes are guided by test results, reserve fresh independent test worlds. A working trained GNN is required for release. A claim of superior performance requires supporting results.

## F06 · Release and judge walkthrough

Prepare a tested local build, dependencies, versioned GraphSAGE weights and transforms, synthetic packs, a prior working build and a short results sheet. Keep private files and local databases out of git. Test cold start and repeat runs with Wi-Fi off. Record hardware, dataset size and actual timings. Initial targets are 30 seconds for the teaching run, one second to open a bounded case and 200 ms for slider feedback.

| Suggested time | Action | What it demonstrates |
| --- | --- | --- |
| 0:00–0:30 | Select Mixed activity. Show the cutoff and model version. Run GraphSAGE. | The result is generated from observable synthetic records. |
| 0:30–1:20 | Open the relay case. Show the contributing member scores. Follow both paths, the device observation and the exit. | The investigator can verify evidence and distinguish payers from the proposed core. |
| 1:20–2:00 | Compare the settlement history. Switch to the evaluation pack and explain the baseline. | Similar-looking activity can be legitimate. The comparison uses independent data. |
| 2:00–2:30 | Move the threshold across a real score. Show false positives, missed rings and workload. | The judge can test the cost of a different review policy. |
| 2:30–3:30 | Return to the original case as the investigator (simulated offline). Save a reason, restart and reopen it. | The review survives restart with the original evidence intact. |
| 3:30–4:00 | Show Settlement only and any remaining mistakes. State the limitations. | A synthetic result does not establish banking accuracy. |

Before presenting, run `npm run verify`, inspect desktop and phone layouts, check keyboard navigation, screen reader output and zoom, and rehearse a failed run and recovery. Preserve the last complete result with its time. Record the release commit, checks, deviations and open issues in [PROGRESS.md](PROGRESS.md).

If time is short, defer uploads, extra motifs, F05 and additional model variants. Keep the comparison, hard negatives, evidence, saved decisions and rehearsal. F06 also requires the [live acceptance checks](DEPLOYMENT.md). Customer data remains outside this release.
