# Delivery board

## Live investigation and account metrics

Codex · fix/instant-investigation-metrics from 191b0e7. Added opt-in persisted payment updates, a stale-response browser regression and threshold counts from three verified development replays. No changes to weights, payment policy, training or database schema. Checked with the pinned model, mobile wallet, desktop investigator and the evaluation slider at 0, 10, 50 and 100. The bundled table covers 11,116 eligible accounts and 212 positives. See the release PR for CI and deployment status. Verify one hosted synthetic payment and sign-out after both services update.

## Threadturn payment defense integration

PR #8 follow-up · Combined the latest local sign-in globe, linked home logo, shared spacing and arrow controls with the investigation, verification and photo flows from #7. The original service animation is preserved on #/status. The sign-out browser test also checks navigation back to the home page.

Owner · integration lane on feat/threadturn-defense, based on main 1767dcc (#7). The merged tree matches integration/unify-fraudshield at 7f234b9. Use the integration PR for the final revision and CI status.

- Keep the wallet, ordered cycles, bounded exposure rules, optional local evidence and investigation from #7 under the shared Threadturn shell. The original service view remains at #/status. Local-only POST /v1/demo/logout requires the local header and same origin, clears both cookies and leaves the shared ledger intact. No hosted API or database changes.
- Local CLI selects installed GraphSAGE with its own default ledger. Explicit mock stays available. Missing or invalid selected weights fail startup. Live review accepts the original Windows source hashes on an LF checkout by reconstructing exact CRLF bytes. Data, source pins, inference parameters and thresholds are unchanged.
- Checked locally with npm run verify, frozen parity, hosted auth fixtures and the integrated Phase 7 journey. Maximum error below 0.000001 across 11,165 active validation accounts in worlds 037–039. World 038 live scoring matched the pinned replay, with 86 queue rows, 20 distribution leads and no horizontal overflow at five widths from 320 to 1440. The browser verification exercise used a threshold of 3. The separate default-policy replay tested allow, hold and contact verification with unchanged raw scores.
- The hosted login rehearsal uses simulated identities. Live API metadata matched the pinned model before integration. Recheck the hosted UI after release. These synthetic checks establish behavior and reproduction only. Account evaluation requires a separate matching evaluation export.

## Phase 8 · Threadturn landing

Sign-in UI · Codex on feat/threadturn-defense (1767dcc working tree). Replaced the numbered replay with randomized illustrative routes and footer-style hover. The globe unmounts at 1024 px and below. Authentication and API contracts are unchanged. Local npm run verify passed with Chrome, including 12 browser tests. Checked hover fade, pause, reduced motion and resizing at 320–1366 px. Ready for visual review. No deployment.

The Signal landing page uses a five-transfer synthetic replay and links to the existing workspaces. Local review only. Authentication, scoring and hosted services are unchanged.

The hero draws five synthetic transfers in sequence and keeps each completed segment green. Subsequent laps highlight the active transfer over the complete ring. Reduced motion shows the full path immediately.

> **Hosted synthetic demo** · [Wallet](https://fraud-ring-detection-umber.vercel.app/#/pay) · [Investigation](https://fraud-ring-detection-umber.vercel.app/#/investigate) · [Ring queue](https://fraud-ring-detection-umber.vercel.app/#/cases) · [Model](https://fraud-ring-review.onrender.com/v1/model)
>
> Deployment from [PR #5](https://github.com/Manmadha-007/fraud-ring-detection/pull/5) used the existing services. The initial hosted revision ebb586f passed digest, anonymous denial, synthetic payment, persisted review, cross-owner denial and refresh checks. The original local report describes the pre-deployment gate. Accounts are provisioned privately. Open separate tabs and sign in to each. The wallet and investigator must use the same investigator identity to share activity. A cold start can delay the first request.

> **Phase 7 · Local integration**
> Local lane feat/phase7-integration builds on main 9996072. The wallet uses P5-recent-six-v1. The native review queue supports local inference and authenticated hosted replay. See [verification](reports/phase7/README.md). Review the schema, SDK and model adapter before merging. A hosted rollback rehearsal remains open.

**Backend · feat/backend · 22 December 2026** — Local only, base f0b43f4, tested code 1659246. Reused observed Snapshot v1. Added account provider contracts, explicit mock modes, temporal NetworkX evidence, a simulated payment ledger, verification, one investigator review per alert and live events. No ML, data or migration changes.

**Verification** — npm run verify passed. Strict mypy covered 26 files under Ubuntu because Windows Application Control blocked native mypy modules on ARM64 and x64. Other checks ran under Windows x64 and Edge. Formatting, lint, TypeScript, 28 pytest tests with 13 subtests, two aggregate checks, wheel build, static and embedded Postgres checks and four browser tests passed at 1440, 390 and 320 px. Starlette warns about the pinned httpx test client. A separate Uvicorn smoke check matched a settled payment to its WebSocket event. The mixed and settlement teaching views yielded two candidates and one candidate respectively. These counts do not measure accuracy.

**Handoff** — See README for startup and ARCHITECTURE for API shapes. Demo state resets on restart and only one simulated investigator exists. Shared links are context. The UI remains illustrative. Next coordinate the trusted ML export loader, implement scoped durable cases with tested RLS and connect the payment UI. Full candidate consolidation, locked evaluation, live deployment and real inference remain open. No PR or release.

Use the [end-to-end roadmap](ROADMAP.md) for the recommended thread sequence, worked examples and timed judge rehearsal. This board tracks actual delivery.

The owner is the accountable work lane. These are proposed assignments for successive feature threads. The active thread claims one row, records its branch and coordinates shared contracts by reviewed PR. The repository owner decides product scope and approves merges. No outside team members are assumed.

| Check | Feature and journey | Owner | Status and dependency | Latest report or handoff |
| --- | --- | --- | --- | --- |
| [x] | F00 · Engineering foundation | Codex · Platform | Merged · [PR #1](https://github.com/Manmadha-007/fraud-ring-detection/pull/1) | Local workspace, CI and handoff. See verification below. |
| [ ] | F01 · Scenario selection and observed ledger · J1 | Data and UI | **Next** | Matched pair and observed projections prepared locally. API and UI pending. |
| [ ] | F02 · Temporal candidates and evidence trace · J1–J2 | Graph and UI | Queued after F01 | Deliver one complete relay journey, component scores and unranked coverage. |
| [ ] | F02G · Required GraphSAGE training and inference · J1–J3 | ML and platform | After F02 and F03a | Train on independent development worlds. Package weights and transforms. Rank actual alerts offline and verify model-dependent scores and failure recovery. |
| [ ] | F03 · Baseline and threshold evaluation · J3 | Evaluation and UI | F03a splits prepared. Review eligibility and freeze proposals before F02G. F03b–c follow F02G. | Compare account methods first. Add group matching, precision, recall, F1 and hard-negative counts on frozen runs. |
| [ ] | F04 · Decisions and replay · J4 | Platform and UI | Queued after F02G, scheduled after F03 | Require a Supabase investigator online and a simulated investigator offline, append-only decisions, conflicts and restart recovery. |
| [ ] | F05 · Dispute a link · J2–J3 | Graph and UI | Optional after F04 | Explain whether the original proposal survives when an observation is excluded. Preserve the original alert. |
| [ ] | F06 · Live and offline release rehearsal · J1–J4 | Quality and owner | Required after F01–F04 including F02G | Run the full judge script online and locally, cold and warm on the target laptop. Record failures and timings. |

**Scope update** · The owner requires a trained GNN in the judge run. GraphSAGE is the selected architecture. F02 alone is an intermediate build. No training, inference or benchmark results exist yet.

**F06 live deployment required** · Free hosting only. Render configuration prepared for the read-only shell. Production provider configuration, verified live URL, hosted Supabase Postgres, role checks, live GNN inference and cold-start rehearsal remain open. See [deployment plan](DEPLOYMENT.md).

**Platform setup · F06** · Vercel Hobby frontend, Render Free API, Supabase Free Auth and Postgres. Scope includes build, origin restrictions, membership migration and deployment checks.

**Platform verification · local checkout** — npm run verify passed with eight HTTP and platform tests, three browser tests, desktop and phone layouts, wheel build, static output checks, lint, formatting, types and embedded Postgres RLS checks. The split-origin browser simulation intercepted requests. Supabase Auth and PostgREST responses were simulated. Local schema types are provisional until CLI regeneration. No hosted resource, user, migration or billing configuration was created or verified. The current UI is still illustrative. Sign-in UI, durable case tables, model work, release checks and actual deployment remain open.

## Phase 0 · 22 December 2026

Platform and data review on `feat/dataset-preparation`. The branch incorporates the hosted foundation at `cf2a697` and integrates the GitHub main baseline `92a372d` through `9bba469`. The [Phase 0 PR #4](https://github.com/Manmadha-007/fraud-ring-detection/pull/4) records review, checks and merge status. Earlier entries below describe the revisions tested at the time.

The snapshot validator now canonicalizes imported observations. Relay v1 validation checks complete independent paths, distinct roles, witness identity and strict timing through the collector exit. Aggregate inventory and split checks run in CI without data downloads. The system and journey diagrams distinguish implemented routes from proposed services.

| Requirement | Evidence at Phase 0 | Remaining gate |
| --- | --- | --- |
| R01, R03, R04 | [Observed schema](ring_review/scenarios/records.py) and [path diagnostics](reports/eda/README.md) | Scenario UI, temporal search, model ranking and evidence |
| R02 | [Generator](scripts/prepare_synthetic.py), [tests](scripts/test_datasets.py) and [integrity checks](scripts/verify_datasets.py) | Preserve v1 and revise simulation before fitting |
| R05–R07 | [Evaluation contract](ARCHITECTURE.md) | Baselines, matching, metrics and threshold controls |
| R08 | Legitimate cohorts in Relay v1 | Measure benign inclusions after candidate consolidation |
| R09 | Membership migration and local RLS tests | Sign-in, case storage, decisions and replay |

**Decision** · GraphSAGE ranking and both deployment modes remain mandatory. Training is paused. [F01](#next-thread--f01) is the next application task. Relay v2 and the [data readiness gate](DATA.md#training-readiness-gate) precede model fitting. No cloud resources are required for this phase.

**Local verification** · The full suite passed with 15 Python tests, two aggregate checks, four browser tests including the isolated preview, static build, embedded Postgres, wheel build, lint, formatting and types. All four EDA checks passed in the analytics environment. The IBM source audit and prepared pack verification passed. Relay v1 reproduced byte-for-byte. Browser checks covered 1440, 390 and 320 px with simulated hosted responses. No fitting, provisioning or live provider verification took place.

## Repository audit · Data and platform

Checked the API factory, build, Supabase membership and access policies against AGENTS.md and ARCHITECTURE.md at the five-minute review. Render mode now exposes only API routes. Local mode has no cloud session route. [Data audit](DATA.md) covers IBM AML version 8 HI-Small. Local validation found 1,968 positives outside the pattern file. F03 must keep these separate from known benign activity. No model training, provider provisioning or paid service was performed.

## Dataset preparation · F01 and F03a

Data lane on `feat/dataset-preparation` from the reviewed local roadmap baseline cf2a697. Scope covers IBM Small benchmarks, published AMLSim sample graphs, reproducible INR teaching snapshots, independent labelled worlds and local validation. No model fitting, deployment, UI or API work.

**Local data results** · IBM AML HI-Small and LI-Small have 12,002,394 transfers with resolved endpoints. Three published AMLSim samples contribute 356,613 transfers, with a one-node discrepancy in mixed sample metadata. These are external transaction and account benchmarks. The [synthetic generator](scripts/prepare_synthetic.py) supplies separate 18/6/6 populations with 216 episodes and two excluded teaching views. Five dataset tests, eight API/platform tests and three browser tests passed with npm run verify. Local audit:data and verify:data passed. See [DATA](DATA.md) for reproduction, limitations and counts. F01 still needs API and UI. F03a still needs proposal and evaluation policy review. No real customer data or cloud work.

## Exploratory analysis · data readiness

Evaluation lane on `feat/dataset-preparation`. Inspect public, teaching and generated data without model fitting. Restrict label-conditioned feature exploration and candidate diagnostics to the training split and teaching fixtures. Keep the held-out test for final evaluation.

**Evaluation · 22 December 2026 · local, no PR** — [Analysis](reports/eda/README.md) covers 12,522,521 source and generated payment rows plus two overlapping teaching views. Three-transfer paths retain all 128 planted training episodes before pruning. Legitimate hubs account for 87.8% of possible final relay pairs. Revise the generator’s amount precision, device timing and reporting delays, then measure coverage after group consolidation before F02G. No fitting, deployment or changes to data contracts.

Both data checks, four [analysis checks](analysis/eda/checks.py) and the repository verification suite passed. The offline report opened at 1200 and 390 pixels with all 15 tables. [Reproduction instructions](analysis/eda/README.md) keep the local analysis separate from CI.

## Next thread · F01

Use a base containing the dataset preparation changes when starting the preview work.

1. Read the worked pair in [SPEC](SPEC.md) and the observation contracts in [ARCHITECTURE](ARCHITECTURE.md). Use the fixed cutoff, seed, two scenario views and INR paise. Retain the labelled teaching illustration only where clearly separated from the selected rows.
2. Reuse the schemas and projection under `ring_review/scenarios/`. Prepare only the two allowlisted teaching observations for preview. Keep the private truth, simulator and evaluation worlds off the server. Derive counts from the ledger.
3. Add the two read-only scenario routes to the existing FastAPI service. Extend the native workspace with an accessible selector, counts, UTC cutoff and observed ledger. Keep each preview at most 100 rows and disclose any remainder. No real data, filesystem path input or database credentials.
4. Verify both views, repeatable IDs, cutoff filtering, schema rejection, label isolation and duplicate handling. Add a desktop and phone browser journey including switching, retry, stale responses and empty results. Run `npm run verify` per [README](README.md). Submit the contracts, tests and handoff together for review.

## Historical implementation notes

**F00 · Platform · 22 December 2026** — Built a loopback FastAPI workspace with an explicitly illustrated payment path, design tokens, accessible disclosure and a recoverable connection check. Added branch and review rules, pinned checks and GitHub Actions. Four HTTP tests passed from source and from an installed wheel. CI exercised keyboard traversal, loading, errors, retry and overflow at 1440, 390 and 320 px. A screenshot review at 320 px led to larger diagram labels and a minimum rendered-size test. A Playwright callback error and a conflicting development dependency pin were corrected without removing a check.

**F00 at merge** — The initial read-only shell used native browser components. It shipped before the hosted configuration and Supabase migration. React, graph rendering, detection, metrics and saved decisions were deferred. Windows rehearsal, a manual screen reader and zoom review, branch protection and independent contract review remain open. The prototype's simulated actors and performance budgets are proposals.

For each subsequent PR, replace the row’s handoff with a short result and append one entry with **feature, owner, date, PR, observable change, evidence, deviations and remaining issues**. Check a row only after its applicable [Definition of Done](AGENTS.md) passes and the PR is merged.

**Persistence · feat/backend · 22 December 2026** — Extended 856d056 with SQLite and revisioned Supabase workspace storage, role checks, graph and scenario APIs, threshold evaluation and post-commit notifications. npm run verify passed at e6114a8 with 31 pytest tests, 13 subtests, two aggregate checks, embedded Postgres authorization tests and four browser tests using the documented Windows/Ubuntu split. Fixed Windows file locks. Hosted calls and real model artifacts remain untested.

**UI · feat/frontend · 22 December 2026** — Based on e6114a8, tested revision 54a8664. Added the two-tab React wallet and investigator journey, API and event client, graph inspection, scenario controls, reviews and evaluation view. npm run verify passed with strict types, formatting, lint, 31 tests, 13 subtests, two aggregate checks, wheel, embedded Postgres and five browser tests. Checked desktop and mobile screens. The two-tab test exercised a relay payment, verification, graph element details, dismissal and recovery after restart. Mock mode shows pending evaluation. Starlette reports a test client deprecation warning. Supabase, live hosting, actual evaluation data and the ML adapter are unverified. Next review the backend base first, then the frontend. Local only.

**Recipient replay · feat/recipient-replay · 22 December 2026** — Backend and UI, based on 47d90d9. Tested code 544bf9f. Reproduced the relay-v1 world 04 observations with the existing generator because the ignored data pack was absent. Selected a two-hop neighborhood with 11 settled transfers and a time-ordered three-account cycle overlapping a converging group. X and C are display aliases only. The normal mock returned Verify for the 300 INR attempt. Pending and held attempts stayed outside the settled graph. Local demo only. No trained inference or claim of confirmed fraud.

npm run verify passed with 34 tests, 13 subtests, two aggregate checks, six browser tests, build, lint, formatting, types and local Postgres checks. The browser harness waits for socket shutdown after a closing handshake race in the original run. Starlette still warns about the pinned HTTP test client. Next review the provisional verification rule and validate it with the ML export when available.

**Live network · feat/network-motion · 22 December 2026** — Frontend and API, based on 5e8863b. Tested revision cc6cacc. Added a persistent Cytoscape view with directed particles, account score symbols, stop markers and bounded neighbor and path controls. The dashboard subscribes to persisted pending snapshots. Removed the local replay sleep. Compared the reference with browser captures and adjusted payer placement and framing. Kept directed graph geometry for parallel links.

npm run verify passed with 34 tests, 13 subtests, two aggregate checks, six browser tests, packaging, formatting, lint, types and local Postgres checks. A Windows socket reset during teardown prompted a selector loop scoped to the test server. Confirmed a separate normal Allow payment and historical Verify, settlement and Hold with mock inference. Local only. Trained model inference and sustained high event volumes remain unverified. Next review the optional WebSocket payload and repeat with the trained provider when available.

**Paired wallets · feat/dual-wallet · 22 December 2026** — Frontend and browser tests. Based on 7cbfa06, tested revision 1969870. Added sender and receiver devices with a request-specific checkpoint, activity details, verification and settlement receipts. No backend, model or storage changes. Desktop devices fit at 1280×720. Narrow screens stack vertically. Kept balances and activity aligned with the receipt during fast decisions.

npm run verify passed with formatting, lint, strict types, 34 tests and 13 subtests, two aggregate checks, packaging, local Postgres checks and seven browser tests. Checked Allow, Verify, Hold, double click prevention, account selection, mobile reduced motion and synchronized graph updates in Chromium. The existing Starlette test client warning remains. Local only. Trained GraphSAGE and physical mobile devices remain unverified. Next review the demo with the trained provider when available.

**Investigation workspace · feat/investigation-workspace · 23 December 2026** — Frontend and browser tests. Based on 7b192ae, tested revision a796c26. Used wallet and dashboard captures from the local build. Added compact navigation and metrics, role-colored graph nodes with separate score markers, hover, fullscreen, evidence tracing, selection retention and an independently scrollable assessment. No changes to the payment UI, model, backend, storage or decision rules. The API lacks attempt creation time. The panel labels the actual settlement or assessment data cutoff.

npm run verify passed with formatting, lint, types, 34 tests, 13 subtests, two aggregate checks, packaging, local Postgres and seven browser tests. Verified the viewport at 1366×768, 1440×900, 1536×864 and 1920×1080. Also checked phone widths, Allow, Verify, Hold, hover, node and edge clicks, selection retention and returning to live events in Chromium. Starlette test client warning remains. Local synthetic mock only. Confirm the visual flow on the presentation hardware and repeat with the trained model when available.

**Main consolidation · integration/ml-handoff-20261223 · 23 December 2026** — Integration and ML handoff. Backed up main at f0b43f4 on backup/main-20261223. Fast-forwarded backend, frontend, recipient replay, network motion, dual wallet and investigation workspace in sequence. All 19 development commits are retained. The remote dataset branch has the same tree as the starting main and already contains the roadmap tip. Engineering foundation was already an ancestor of main. No conflicting implementations or local changes.

Validated 2f29683 with npm run verify, 34 tests, 13 subtests, two aggregate checks, seven browser tests, packaging and local Postgres. Also passed 27 tests with the extracted wheel and separately checked health, evaluation UI, mock identity and pending metrics. Existing Starlette test client warning remains. The owner requested direct publication to unprotected main for this consolidation. Next implement and validate the trusted loader described in ML_HANDOFF.md. No trained bundle, adapter or matching evaluation results were supplied.

**Graph inspector · feat/graph-inspector · 23 December 2026** — Frontend and browser tests, based on 9996072. Shared node and edge inspector with INR, UTC times, status, full identifier copy, linked records and compact close control. No API or scoring changes. npm run verify passed including 34 tests and seven browser journeys. Rebuilt and rechecked the final ID shortening in Edge at 1366 and 320 pixels, including clipboard and verification to settlement. Also inspected held payment and account views. Local synthetic workspace only.

**Graph layout · feat/network-layout · 23 December 2026** — Frontend, based on 7bb9ea6. Rebalanced the desktop investigation view to 71/29 with a minimum panel width, increased usable graph height, adjusted node sizing, edge contrast and label placement, and aligned the transaction panel with the teal and gray palette. Existing controls, risk meter, graph semantics and backend are unchanged.

npm run verify passed including 34 tests, 13 subtests, two aggregate checks and seven browser tests. Checked the live synthetic replay in Chromium at 1366, 1440, 1536, 1920, 390 and 320 pixels wide. Confirmed selected-node sizing, zoom, fit, independent panel scrolling and both score bar colors. Label placement is heuristic for dense graphs. Local only.

**Investigation colors · fix/investigation-colors · 23 December 2026** — Frontend 5237356 uses score-based account markers, slate candidate cycles, gray pending and historical links, amber verification and red high risk. No API or policy changes. npm run verify passed including 34 tests, 13 subtests, two aggregate checks and seven browser journeys. Checked the synthetic mock replay in Edge from 320 to 1920 pixels. Local only, ready for review.

**Graph hierarchy · fix/graph-hierarchy · 23 December 2026** — Frontend ce6c144 shares graph and legend colors. Amber rings identify candidate cycles while badges retain individual scores. The panel uses neutral and teal accents. No changes to scoring or contracts. npm run verify passed including 34 tests, 13 subtests, two aggregate checks and seven browser journeys. Inspected synthetic mock replay in Edge at six widths from 320 to 1920 pixels. Local only, ready for review.

**Network flow · feat/network-flow · 23 December 2026** — Frontend 5bcf293 matches visible edges to assessments. Green represents settled Allow payments, amber identifies verification or candidate cycles and held edges stay static red. No scoring or layout changes. Build, type checks, 34 tests, 13 subtests, aggregate and platform checks passed. All seven browser tests passed across two runs. The original run stalled at the no-script test after five passes. Both remaining tests passed separately. Measured green particle movement and reduced-motion suppression in Edge using mock payments. Local only, ready for review.

**Demo tunnel · fix/ngrok-origin · 23 December 2026** — Backend 507b6ed adds opt-in RING_TUNNEL_ORIGIN for one HTTPS ngrok host with loopback Host rewrite. Secure demo cookies on the tunnel, unchanged CSRF and localhost requirements. npm run verify passed with 35 tests, 13 subtests, two aggregate checks and seven browser tests. Two separate Edge contexts reached Live through the tunnel. Payment event delivery tested on an isolated ledger. No physical second laptop test. Set the environment variable again before a manual restart and limit tunnel access to demo participants.

**Temporal exposure · feat/temporal-exposure** — Backend and investigation UI ecbbedd. Both endpoint scores are evaluated with bounded time-ordered cycle exposure. RING_EXPOSURE_POLICY controls depth, direction, decay, strength and direct verification. Additive attempt timestamps, assessment evidence and graph hop counts. Older untimed attempts are excluded from attempted-contact propagation. npm run verify passed with 41 tests, 13 subtests, two aggregate checks and seven browser journeys. Verified normal mock replay 05 → 11 → C → 05, X → C settled and 06 → X required verification. Repeated 100 ordered sequences. GraphSAGE tested with a fixture only. Restart preserved the local workspace revision and historical decisions. Ready for review before sharing.

**Consent capture · feat/consent-capture** — 0ba1945 adds optional encrypted photo evidence to local verification, with sender consent, investigator key access, separate approval and a no-photo fallback. Audit metadata persists while encrypted frames expire in memory on session reset or after 15 minutes. npm run verify passed with 45 tests and eight browser journeys. Edge used a synthetic stream and temporary key for round-trip verification. Physical cameras and cross-device image transfer were not tested. Use one local worker and synthetic inputs over tunnels. See README for the private-key setup and deletion boundaries.

## FraudShield consolidation · 23 December 2026

Integration owner · p-venkatesh3005 · integration/unify-fraudshield · tested c753c05 against 16a9b83.
Combined the local payment, graph, temporal exposure, tunnel and consent work with the Phase 7 loader. FraudShield remains the default. Threadturn runs at #/threadturn with its own stylesheet. The dataset and Phase 7 branch trees match f0b43f4 and 16a9b83 respectively. The roadmap is included in dataset preparation.

npm run verify passed formatting, lint, both type checks, 49 tests plus 13 subtests, two aggregate checks, bundle, wheel, static site, local Postgres and eight browser tests including 1440, 390 and 320 px. Camera tests use a synthetic stream. Physical camera permissions, private model artifacts and live hosted services need separate checks. Next verify the deployed demo with its configured provider.
