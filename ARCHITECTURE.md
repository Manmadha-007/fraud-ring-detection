# Architecture and decisions

## Runtime today

Python 3.12 serves one same-origin workspace on **127.0.0.1:8000**. [The entry point](ring_review/__main__.py) starts Uvicorn with access logging off. [The FastAPI app](ring_review/app.py) serves the homepage, packaged assets under `/assets` and `GET /v1/health`. Its only health payload is `{"status":"ok","scope":"synthetic"}`. This reports service availability only. Browser code rejects malformed payloads and redirects, times out after five seconds and offers retry. There are no upload, scoring, write, login or persistence endpoints.

[Web assets](ring_review/web/) use native HTML, CSS tokens and a strict TypeScript-checked JavaScript module. No remote fonts, telemetry, CDNs or client secrets. [HTTP tests](tests/test_app.py) exercise the app in memory. [Playwright](tests/browser.py) starts a real loopback server. [README](README.md) covers the build and [CI](.github/workflows/ci.yml).

The wheel contains the server and assets. Runtime configuration requires no environment variables. The optional **RING_BROWSER_PATH** process variable overrides Chromium for tests only. No .env loader. The deployment unit is a local install on the demonstration laptop. Rehearse from an installed version with Wi-Fi disabled. Keep the prior wheel and its dependency pins for rollback. Hosting, production configuration and automatic deployment are deferred.

## Target structure and reasoning

Add modules only with the features that need them. Keep transport out of graph calculations.

| Boundary | First responsibility | Reason for the choice |
| --- | --- | --- |
| `ring_review/scenarios/` | F01 typed observations, seeded generator, as-of projection and safe preview DTOs | A small, controlled pair makes timing and benign confounders testable. No opaque public labels or real bank data. |
| `ring_review/evaluation/` | F01 private truth artifacts, F03 splits, comparators and matching | Truth joins happen after predictions freeze. Detection must run without this package or its files. |
| `ring_review/detection/` | F02 indexed event adjacency, ordered witnesses, candidate roles and component scores | CPU-friendly bounded traversal preserves parallel transfers. A graph database adds an operational dependency without solving temporal correctness. |
| `ring_review/storage/` | F02 immutable runs, F04 alert snapshots and decision events in SQLite | One writer on one laptop. Use foreign keys, transactions, unique constraints and versioned SQL migrations. No shared network file. |
| `ring_review/web/` | F01 accessible selector and ledger, F02 linked case graph and evidence list | Keep the starter dependency-light. For coordinated graph, ledger and filter state, introduce React, TypeScript and Vite with a lockfile and compiled local assets. Use Cytoscape.js only for bounded interactive subgraphs. Retain the text workflow. |

The report recommends React for the interactive investigation. The connection probe and simple selector do not need that runtime. Keep UI build output local to the wheel once adopted. Start graph discovery with a transparent temporal algorithm. Consider a trained graph-feature model or GraphSAGE only after proposal coverage, representative synthetic worlds and fair baseline comparisons exist. Keep offline training separate from inference.

## Observation and truth contracts

All contracts below are proposed for reviewed feature PRs. Use strict immutable Pydantic records, reject unknown fields and version each schema. IDs are opaque and unique within their source. All instants are UTC with source precision retained. Only synthetic INR is accepted initially, with positive integer paise. Reject floats, booleans, malformed timestamps, unknown endpoints and conflicting duplicate IDs. Deduplicate identical observations.

| Record | Required meaning |
| --- | --- |
| Snapshot | Stable ID over canonical observed content and schema, cutoff, coverage by feed and source version. Keep seed and generator version in a separate reproducibility manifest. |
| Account | Scoped account ID and observed opening time. Never infer ownership from a device. |
| Transaction | Immutable event ID, kind (transfer or exit), sender, recipient for transfers, amount in paise, currency, status, occurred time, available time and optional reliable source order. An exit must be observed. |
| Device observation | Observation ID, account, provider-scoped device token, observation time, availability, quality in [0,1] and validity interval. |
| Beneficiary observation | Observation ID, originating account, provider and scoped reference, observed and available times, validity and an optional resolved destination supported by evidence. |
| Episode truth | Evaluator-only world, episode ID, active interval, planted core, contextual accounts, planted event IDs, benign cohort and purpose. Keep out of features, observed payloads and ranking. |
| Run and alert | Run ID, snapshot, as-of cutoff, policy and model versions, method, raw priority, threshold, proposed core, context, ordered witness IDs, feature values, limitations and creation time. |
| Decision event | Unique request ID, alert, prior version, new disposition, reason, server actor and server time. Append atomically. Reconstruct current state by version. |

Before joining, require both event and availability times at or before the cutoff. Apply the revision and identity validity known then. Never backfill a late device link into an earlier replay. A transaction node preserves provenance. Derive one directed event edge per transfer for traversal. Count it once. Keep parallel edges. Device and beneficiary links provide context and cannot move money.

## Candidate and scoring policy for F02

1. Use settled events in the preceding 24 hours with seven days of context. Traverse simple directed paths of up to three transfers in strict time order. A reliable source sequence may resolve equal timestamps. Stable ID sorting alone cannot prove order.
2. Start with two paths converging on one terminal through distinct relays. Require an incoming and onward witness for each relay. Include a collector as core only with observed onward movement or exit. Keep passive recipients and external payers in context. Require at least two core accounts. Record omitted paths and bounds at busy hubs.
3. Consolidate same-motif overlapping proposals at core Jaccard ≥ 0.8 and witness Jaccard ≥ 0.5, keeping the most complete explanation with stable ties. Measure truth reachable before ranking. A missed proposal cannot be recovered by a better ranker.
4. For the relay demonstration, test the report's provisional priority `100 × clamp(0.40P + 0.25T + 0.20D + 0.15V − 0.20B, 0, 1)`. P is independent relay paths divided by two, capped at one. T is the fraction forwarded within 15 minutes. D is the maximum shared-device quality weighted by `log(4)/log(2 + distinct users)`, clipped to [0,1]. V is the smaller over larger of distinct relay inflow and onward totals. B is the fraction of the previous four comparable day windows with the same pattern. Freeze definitions and windows before evaluation.
5. For a hand check, (1, 0.5, 0.75, 0.9, 0.25) yields 76. Suppressing that device observation yields 61 with the feed still available. This is fixture arithmetic. If the entire feed is absent, declare a separate policy omitting D and dividing the positive weights by 0.8. Disclose missing coverage. Do not silently change weights for one missing value or claim calibrated risk.

## Evaluation contract for F03

- For **account comparison**, score every active account at the same cutoff with equal available history and core labels. Use a local activity baseline using only that account's counts, values and timing. Exclude counterparty identities, links and degrees. Compare with the highest graph priority among groups containing it as core, zero if none. Report account metrics separately.
- For **group ranking**, freeze proposals and witnesses. Compare mean top-two local member scores with graph priority. Both use graph proposals. A local referral alone cannot count as a discovered ring.
- Use independent generated worlds and chronological train, validation and locked test cutoffs (initial 60/20/20 split). Keep crossing episodes out of multiple folds, purge overlapping observation and outcome windows, fit transforms on training only and choose thresholds on validation. Report episode counts and uncertainty. Keep the teaching pack out of estimates. Test shuffled IDs, altered truth, late observations and removed links.
- At threshold q include every unrounded score ≥ q. With A included alerts and G true episodes, make eligible pairs only for overlapping activity, a shared observed planted witness and core Jaccard ≥ 0.5. Maximise one-to-one match count M, then total Jaccard, then stable IDs. Repeat matching per threshold. Extra fragments are false positives. A merged prediction earns at most one match.
- Precision = M/A, recall = M/G, F1 = 2M/(A+G). Show undefined ratios as unavailable. Example with two duplicate alerts for one true ring gives one match, 50% precision, 100% recall and F1 of 2/3. Separately count distinct benign core inclusions over eligible benign accounts per cohort, even inside matched alerts. Without truth suppress quality metrics.

## API, durability and access

All planned routes share `/v1`. Keep the generator and evaluator off the public static path. Serve no arbitrary file paths. Validate IDs, bounds, media types, actor scope and state transitions on the server. Use safe error codes and field locations without echoing sensitive values.

| Stage | Proposed interface | Invariant |
| --- | --- | --- |
| F01 | `GET /scenarios`, `GET /scenarios/{id}/preview` | Allowlisted IDs only. Return observed counts, scope, cutoff, coverage, bounded ordered rows and omitted count. Unknown ID returns 404. |
| F02 | `POST /runs`, `GET /runs/{id}` | Validate snapshot and policy. Return 202 and a stable run ID. Use an idempotency key. One CPU worker moves pending → running → complete, interrupted or failed. Publish complete results atomically. |
| F02 | `GET /runs/{id}/alerts`, `GET /alerts/{id}/evidence` | Stable pagination and raw score. Resolve each witness to a snapshot row. Keep the previous complete run visible with its time during retry. |
| F03 | `GET /runs/{id}/metrics` | Validate method and threshold in [0,100]. Read frozen results, return unit, split, counts and coverage. Never mutate the run. |
| F04 | `POST /alerts/{id}/decisions`, `GET /alerts/{id}/history` | Idempotent append. Concurrent stale versions return 409 and the UI offers reload. Never overwrite evidence. |

Today the single machine user has read-only access to synthetic assets. Loopback limits exposure and provides no identity guarantee. Restrict Host, deny cross-origin access and framing, disable API docs and avoid storing payloads in logs. Before any write route, require a server-issued local session, same-origin and CSRF checks, JSON-only mutations and explicit authorization. A demo judge may start and inspect synthetic runs. Only the investigator role may record decisions. Derive actor and permissions server-side, reject missing or mismatched scope, and test denied requests. Label simulated actors as such. A local append log is auditable within the demo, with no claim of tamper resistance.

A shared deployment would require separate approval and design review. For Supabase use a dedicated development project or branch, Auth, tenant membership and explicit grants plus RLS on every table. Default to denial. Test anonymous, wrong-tenant, wrong-role and allowed operations against migrations in `supabase/migrations/`. Seed synthetic rows and regenerate client types in the same PR. Never expose service-role credentials. No Supabase project, keys or migrations are needed today.
