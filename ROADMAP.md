# From four transfers to a defensible case

**Finish line.** With Wi-Fi off, a judge chooses a synthetic payment scenario, runs detection, follows a suspected ring to the original transfers, compares it with legitimate activity, changes the review threshold and reopens a saved decision after restart.

Use [PROGRESS.md](PROGRESS.md) for current status, [SPEC.md](SPEC.md) for the nine requirements, [ARCHITECTURE.md](ARCHITECTURE.md) for the data and evaluation contracts and [DESIGN.md](DESIGN.md) for screen behaviour. This roadmap proposes an order of work. All examples below are synthetic design checks.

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
| 3 · F02b | Graph and platform | Compute review priorities, store versioned runs in local SQLite and expose run status, alerts and evidence through FastAPI. | Hand-check the score. Repeated submission returns the same run. Deny invalid sessions and cross-origin writes. Interrupted runs cannot appear as zero alerts. |
| 4 · F02c | Investigation UI | Let the judge run detection, open an alert and follow the same event in the graph and ledger. | Trace each leg and the withdrawal on desktop and phone. Offer keyboard navigation, visible limitations, retry and a genuine no-results state. |
| 5 · F03a | Evaluation | Generate separate, varied synthetic populations for development and evaluation. Freeze the splits, candidate set and comparison policy. | Remove identifiers and future observations from features. Confirm that the detector runs without the truth files. Keep the teaching pair out of reported performance. |
| 6 · F03b | Evaluation | Compare account methods, then rank identical proposed groups. Implement one-to-one group matching and benign-account counts. | Check duplicates, merged rings, missed groups, innocent members, ties and empty denominators against examples calculated by hand. |
| 7 · F03c | Evaluation and UI | Show a threshold slider, alert workload, precision, recall, F1 and false positives by legitimate cohort. | Moving across a stored score changes inclusion and rematches the groups. Returning to the original threshold restores the same counts. |
| 8 · F04 | Platform and UI | Let a simulated investigator confirm or dismiss a case with a reason and reopen the history. | Deny judge writes to decisions. Handle double clicks and stale edits. Restart and recover the original evidence, actor, score, time, versions and decision. |
| 9 · F05 | Graph and UI, optional | Let an investigator challenge a questionable device association and inspect a separate recomputation. | Explain the changed score or disappearing candidate. Preserve the original case, decision and evidence. |
| 10 · F06 | Quality and owner | Rehearse the complete offline judge journey on the actual Windows laptop. | Run the release checklist below on the exact build intended for the demo. |

**Minimum release path** includes F01, all of F02 and F03, F04 and F06. F04 can start once F02 has stable alert identities. F05 is optional. Reserve the rehearsal before adding extra model or UI work.

For planning, start with 20% of the available effort for F01, 30% for F02, 25% for F03, 10% for F04 and 15% for F06. These are estimates for the core release, including tests in every step. Revisit them after the first real run. Schedule optional work only if the core is on track.

## What to build at each milestone

### F01 · Produce a replay the detector can trust

Start on `feat/scenario-preview`. Follow the [worked pair](SPEC.md) using seed 17 and the 10:00 UTC cutoff on 15 January 2026. Give the generator a private answer key containing planted episodes, core accounts, contextual payers, event IDs and legitimate cohorts. Decide those roles before generating payments. The detector receives only observable records.

The first useful test is a payment made at 09:50 and first reported at 10:05. A 10:00 replay must exclude it. A later replay can use it. Check exact retransmissions, conflicting IDs, unknown endpoints, positive integer paise and tied timestamps. Serve a bounded preview through the two read-only scenario routes. Keep the starter illustration visibly separate.

### F02 · Discover groups before ranking them

Keep parallel transactions and their direction. Link devices and beneficiary references as supporting evidence. An association is never a transfer. Search settled transfers over 24 hours with seven days of prior context. Begin with up to three transfers per ordered path and two distinct intermediaries converging on one destination. Identify the collector using its onward evidence. Bound work at busy hubs and disclose omitted evidence.

Measure **proposal recall** before scoring. If only eight of ten planted rings appear anywhere among the candidates, a perfect ranker can recover at most eight. Inspect the missed paths before adjusting score weights or training a model.

The [proposed scoring policy](ARCHITECTURE.md) gives a useful hand check for the relay fixture.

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

### F03 · Ask whether the graph earns its place

Build independent synthetic worlds with varied timings, amounts, device quality, repeated settlements, shared devices and suspicious activity without device links. Include ordinary high-volume collectors. Avoid a generator where one flag always reveals the label. Separate development, validation and locked test data by world and time. Prevent the same underlying episode or overlapping observation windows from straddling splits. Choose the threshold on validation, then report locked results with counts and limitations. Label further slider exploration separately.

| Question | Fair comparison |
| --- | --- |
| Does relational evidence improve account referrals? | Score the same active accounts at the same times. Compare a non-graph method using each account's own amounts, timing and counts with graph-derived account priorities. |
| Does the graph score rank proposed rings better? | Hold candidate groups and witnesses fixed. Compare the mean of the top two local member scores with the graph score. Both arms use graph proposals. |
| How many innocent accounts are implicated? | Count distinct benign accounts incorrectly proposed as core, including those inside a correctly matched ring. Show counts and rates for each legitimate cohort. |

Use the [matching contract](ARCHITECTURE.md). Require overlapping times, a shared planted transfer and sufficient core membership overlap. Match one alert to at most one planted episode and vice versa. Recompute the matches at each threshold using frozen unrounded scores.

**Hand test.** Suppose there are three true groups and four alerts. Two alerts match distinct groups, one duplicates a match and one flags a legitimate collector. Precision is 2/4, recall is 2/3 and F1 is 4/7. If a stricter threshold removes only the two false alerts, precision rises to 2/2 while recall stays at 2/3. If it then drops a true match, recall falls to 1/3. Never hardcode this pattern into the UI. Show unavailable values when truth or a denominator is missing.

### F04 and F05 · Make decisions reviewable

Store the original alert evidence with its run and scoring policy. Append each authorized decision with a server-derived actor, timestamp, reason and prior version. Verify that a retry cannot create two decisions. Do not let threshold exploration change a saved decision or become new training truth.

For the optional challenge, exclude the shared device observation in a separate replay. With the other inputs unchanged and the feed still available, 76 becomes 61. Show which observation changed the result. If the candidate ceases to exist, explain why instead of fabricating a replacement score.

### Where a graph neural network fits

The brief permits a graph algorithm or a GNN. The temporal search satisfies the algorithm route when it actually discovers groups. If there is room after the core journey works, test GraphSAGE as a separate model for account ranking. It can learn from neighbouring accounts and transfer directions while the temporal search retains the exact evidence paths.

1. Use the frozen evaluation protocol and the same observable history as the simpler methods. Train offline on development worlds only.
2. Compare a local baseline, the transparent graph method and the trained model at a matched review budget. Measure missed groups, implicated benign accounts and CPU latency. Keep account and group conclusions separate.
3. Decide on validation data before opening the final test. If a previous release already used that test to guide changes, reserve fresh independent worlds. Record the model version and report the result even if the simpler method wins.
4. Ship the trained option only if it adds defensible value and passes the offline rehearsal. Describe the method actually running during the demonstration.

## F06 · Release and judge walkthrough

Prepare a tested local build, dependencies, synthetic packs, a prior working build and a short results sheet. Keep private files and local databases out of git. Test cold start and repeat runs with Wi-Fi off. Record hardware, dataset size and actual timings. Initial targets are 30 seconds for the teaching run, one second to open a bounded case and 200 ms for slider feedback.

| Suggested time | Action | What it demonstrates |
| --- | --- | --- |
| 0:00–0:30 | Select Mixed activity. Show the cutoff and run detection. | The result is generated from observable synthetic records. |
| 0:30–1:20 | Open the relay case. Follow both paths, the device observation and the exit. | The investigator can verify evidence and distinguish payers from the proposed core. |
| 1:20–2:00 | Compare the settlement history. Switch to the evaluation pack and explain the baseline. | Similar-looking activity can be legitimate. The comparison uses independent data. |
| 2:00–2:30 | Move the threshold across a real score. Show false positives, missed rings and workload. | The judge can test the cost of a different review policy. |
| 2:30–3:30 | Return to the original case as the simulated investigator. Save a reason, restart and reopen it. | The review survives restart with the original evidence intact. |
| 3:30–4:00 | Show Settlement only and any remaining mistakes. State the limitations. | A synthetic result does not establish banking accuracy. |

Before presenting, run `npm run verify`, inspect desktop and phone layouts, check keyboard navigation, screen reader output and zoom, and rehearse a failed run and recovery. Preserve the last complete result with its time. Record the release commit, checks, deviations and open issues in [PROGRESS.md](PROGRESS.md).

If time is short, defer uploads, extra motifs, F05 and the GNN experiment. Keep the comparison, hard negatives, evidence, saved decisions and rehearsal. Hosting and customer data remain outside this release.
