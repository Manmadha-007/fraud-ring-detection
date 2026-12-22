# Product specification · Ring review

> **Phase 7 · Local integration**
> The additional acceptance path uses the same synthetic payment across two tabs, then opens an independent development case, traces transfers and records a reason. See [local evidence and remaining gates](reports/phase7/README.md).

A payment provider sees several ordinary-looking credits, fast transfers through separate intermediaries and an eventual cash-out. An investigator needs to decide whether these events belong in one case, which connections support that interpretation and who may be an innocent bystander. One shared destination is weak evidence. A legitimate settlement service may look very similar.

The numbered requirements below come from the challenge. The worked scenarios, scoring policy and performance budgets are proposed implementation choices. [Progress](PROGRESS.md) records what exists. The illustration in the starter is never a detection result.

## Users and journeys

| Journey | Person and decision | Acceptance |
| --- | --- | --- |
| J1 · Choose and run | A judge selects a synthetic replay and runs detection on a laptop. | Show source, UTC cutoff, coverage and counts. Return a reproducible run or a recoverable error. A partial run cannot show a clean bill of health. |
| J2 · Investigate | An investigator opens an alert and asks how the accounts are linked. | Rank groups, separate core and context, trace an ordered path to exact transfers, inspect a device or beneficiary observation and see a plausible benign explanation. |
| J3 · Challenge | An evaluator asks what extra value the graph adds and how much review work it creates. | Compare identical populations, vary the threshold, see matched and missed groups, hard negatives and counts behind every metric. |
| J4 · Resolve | The investigator confirms or dismisses a review and returns later. | Save a reason, actor and timestamp. Reopening the record reproduces the original score and evidence after threshold or model changes. |

## Investigation flow

This is the release journey. Today only the connection check and static teaching ledger run in the browser. [Progress](PROGRESS.md) records implementation and test evidence.

```mermaid
flowchart TD
    Select["F01 Choose a teaching view"] --> Ledger["Review coverage, cutoff and ledger"]
    Ledger --> Detect["F02 Find ordered paths"]
    Detect --> Complete{"Complete run with compatible model?"}
    Complete -->|No| Retry["Explain failure and allow retry"]
    Retry --> Ledger
    Complete -->|Yes| Alerts["F02G Rank groups with GraphSAGE"]
    Alerts --> Trace["Inspect core, context and original evidence"]
    Trace --> Compare["F03 Adjust threshold on frozen results"]
    Compare --> Role{"Authorized investigator?"}
    Role -->|No| Read["Read-only review"]
    Role -->|Yes| Save["F04 Save reason and decision"]
    Save --> History["Reopen original evidence after restart"]
```

Use the teaching pair to demonstrate mechanics. Report comparative performance only on eligible independent populations. A failed run must never display zero suspected groups as a successful result.

## Must ship for the judge demonstration

| ID | Observable release condition | Work |
| --- | --- | --- |
| R01 | Construct a directed temporal graph with account, device, beneficiary and transaction identity. Use temporal search to propose groups and a trained GraphSAGE GNN to rank them. Verify that the displayed priorities depend on the loaded model. Removing a required witness changes the proposal in a test. | F01–02, F02G |
| R02 | Generate manageable, reproducible synthetic data. Keep the [public benchmark](DATA.md) separate. Document planted roles, event IDs, normal traffic, excluded context, seed and truth separation. | F01 |
| R03 | Select a scenario, execute detection, open a group and follow its linked transfers live and in the offline fallback. Scenario selection satisfies the upload-or-select requirement. | F01–02, F02G |
| R04 | Explain the priority with dated witnesses, GNN member scores, model version, missing data and conflicting evidence. Offer the same trace in a readable ledger. | F02, F02G |
| R05 | Report precision, recall and F1 with counts, matching unit and synthetic split. Show unavailable metrics when truth or denominators are missing. | F03 |
| R06 | Compare graph and non-graph methods on the same account-windows. Identify group ranking that shares candidate generation. | F03 |
| R07 | Moving the cutoff recomputes included alerts, one-to-one matching and quality from frozen scores. Saved decisions stay unchanged. | F03 |
| R08 | Include legitimate high-activity accounts. Report benign accounts implicated and false positives for each hard-negative cohort, including zero counts. | F01, F03 |
| R09 | Store alert ID, score, timestamp, evidence, versions and an append-only investigator decision. Verify persistence after restart. | F04 |

**Should** · Let the investigator exclude a questionable shared link in a separate replay, compare with the saved alert and find every affected witness. Add household and payroll stress cases. Rehearse a disconnected restart.

**Could** · After the core gates pass, support validated synthetic CSV import.

**Live acceptance** · Use Vercel Hobby, Render Free and Supabase Free only. A judge must be able to open a public HTTPS URL, run the trained model, inspect evidence and explore thresholds. Require authorized investigator access for durable decisions. Rehearse the same journey offline as a fallback.

**Required for release** · The project owner selected the GNN route under R01. Run trained GraphSAGE on the selected snapshot offline. Use its group priorities for ordering, thresholding and saved decisions. A missing or incompatible model must produce a recoverable error.

**Out of scope** · Real customer records, live monitoring, identity resolution across banks, automated freezes or accusations, claims of bank accuracy, paid services and production identity management. Scores express review priority, never the probability of a crime.

## F01 · First vertical slice

Use the following defaults for the teaching fixture. Build a deterministic local pack named **Relay and settlement**, version 1, seed 17, with cutoff **2026-01-15 10:00 UTC**. These choices are adjustable in a reviewed fixture change. Use neutral opaque identifiers in the data. The letters here are explanatory aliases.

| UTC on 15 January | Observed event | INR |
| --- | --- | ---: |
| 09:00 | X pays A | 480 |
| 09:02 | Y pays B | 520 |
| 09:06 | A pays C | 440 |
| 09:29 | B pays C | 460 |
| 09:40 | C withdraws through a recorded exit | 850 |

- Assign episode membership **before** emitting events. A and B are relays, C is the collector with an observed exit. X and Y remain external payers. Record a provider-scoped device observed for A and B, quality 0.75, and beneficiary references on both payments to C. Payment timing alone cannot establish the origin of specific funds.
- Add a legitimate settlement group with the same amounts, delays and convergence pattern. Give it repeated prior settlements on four preceding days, separate relay devices and ordinary customer payments. Add one corresponding prior day for the first group. Make the benign collector high-activity through eight additional inbound payments of INR 100 from distinct customers at one-minute intervals starting at 08:00 UTC that day. Keep these customers outside the relay group. Never encode membership in names, prefixes, row order or scorer-visible metadata.
- Include a late record occurring at 09:50 but first available at 10:05. It must be invisible at 10:00. Test a later cutoff, equal-time events without source order, invalid currency or amount, unknown endpoints and conflicting duplicates. Exact retransmission must not inflate counts.
- Provide **Mixed activity** and **Settlement only** views from the generator. Both carry synthetic provenance and have separate immutable snapshot IDs. Show the chosen view, coverage, cutoff, counts and chronological observed rows. Handle stale responses, loading, no rows, validation failure and retry. Never return the hidden episode ledger in these responses.
- Ship this as a working selection and preview journey. Test stable regeneration, changed labels leaving observations untouched and a hand-counted preview for each view. No upload, scoring or persistent case store in F01. This teaching pair cannot estimate comparative performance.

## Demo script after F04

1. Start at the live URL. Repeat the journey on the disconnected laptop using the local build. Select Mixed activity and verify the cutoff and source coverage. Start a run, verify the GraphSAGE version and wait for inference to complete.
2. Open the leading relay alert. Trace both routes to C in the graph and ledger, inspect the exit and open the shared device observation. Point out why X and Y remain context.
3. Compare the legitimate settlement pattern and its prior history. Open the evaluation view and identify the non-graph baseline, matching unit and hard-negative counts. Show a threshold change across an actual score and explain any newly missed group.
4. Return to a saved alert, authenticate as an investigator online or use the labelled local simulation, record a reason and confirm or dismiss it. Restart the app and recover the same evidence and decision. Show Settlement only, even if a false alert remains.

## Risk order and success gates

1. **Leakage and unrealistic data** destroy a credible comparison. Pass F01 cutoff, separation and matched-control tests before using scores.
2. **Missed groups and false links** cannot be repaired by ranking alone. In F02 measure unranked proposal recall. The worked relay must be reachable with exact witnesses. Swapping order or removing the forwarding transfers must break those paths. Surface hub truncation.
3. **Misleading metrics** can reward duplicates or implicate bystanders. In F03 verify matching on hand cases and publish the same-split baseline even if it wins. Use additional independent worlds for comparison. Document uncertainty.
4. **Lost decisions** undermine trust. In F04 exercise duplicate submission, conflicting edits, interrupted runs and offline restart. Preserve the original evidence.
5. **Live failure** is a release risk. Rehearse the entire script on the target CPU with fresh and warm starts. Proposed budgets are 30 seconds for the teaching run, one second to open a bounded case and 200 ms for slider feedback. Record hardware, world size, timings and failures before claiming these targets. Shrink the pack transparently if needed.
