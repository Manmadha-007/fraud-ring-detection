# Architecture and decisions

## Investigation delivery and account evaluation

An investigator requests /v1/events?phases=1&snapshot=1&results=1. For this opt-in stream, both attempt and payment carry the view, serialized attempt and saved ledger revision. A payment includes its assessment, so redundant assessment and alert notifications are omitted. Owner matching and hosted authentication on delivery remain in effect. Clients without results=1 retain their prior event format. The investigator updates the selected payment and edge from the event and reconciles balances, evidence and graph in the background. Older revisions cannot overwrite the decision. Reconnect reloads authoritative state.

The investigator-only /v1/metrics endpoint reads an aggregate table matching the deployed model version and digest independently of the live payment ledger. The bundled response adds positives, selected counts and baseline_name. Each offline threshold row contains GraphSAGE hits and flags followed by local XGBoost hits and flags. Precision is null for zero flags. Explicit RING_EVALUATION exports take precedence. Mock or mismatched providers remain pending.

> **Phase 7 · Local integration**
> Current local flow runs React → FastAPI → point-in-time temporal GraphSAGE → existing payment policy → persisted ledger and events. The independent /v1/review route uses development populations and a separate history. Proposed hosted flow uses Supabase Auth → FastAPI → user-scoped PostgREST with backend proof. Hosted full-world review serves verified replays only. See [integration decisions](reports/phase7/integration.md).

## Current system

[FastAPI application factory](ring_review/app.py) and [static build](scripts/build-web.mjs) implement two configurations. The production topology has been tested locally with simulated provider responses. No deployment is assumed.

| Boundary | Development and offline | Hosted demo |
| --- | --- | --- |
| Browser | Python serves / and /assets on 127.0.0.1:8000. Local health timeout is five seconds. | Vercel Hobby serves web-dist. RING_API_ORIGIN selects one HTTPS Render service at build time. Timeout is 90 seconds for cold starts. |
| API | No Render hostname. Same-origin GET /v1/health. Local simulation routes with a demo cookie. No Supabase connection. | Render Free sets RENDER_EXTERNAL_HOSTNAME. Require RING_WEB_ORIGIN. Only the API is served. Public health and model status plus bearer-authenticated GET /v1/session. |
| Identity | No accounts. Browser tests intercept hosted requests. PGlite emulates Auth IDs for RLS tests. | [Session check](ring_review/session.py) calls Supabase Auth then PostgREST with the caller token and publishable key. Only the current user's membership is visible. |
| Persistence | In-memory attempts and reviews. SQLite is planned. | Only the investigators migration exists. Runs, decisions and tenant scoping are planned in Supabase Postgres. |
| Data and ML | [Source audit](DATA.md) runs separately. The UI shows a synthetic teaching example. | No source files, labels or training job. Model inference and scenario selection are pending. |

The health payload is {"status":"ok","scope":"synthetic"}. It indicates API availability only. The wheel includes the browser assets for local use. No .env loader is installed. RING_BROWSER_PATH selects an existing test browser. See [deployment](DEPLOYMENT.md) and [verification](README.md).

## Local simulation contract

One process represents one simulated investigator. GET /v1/demo requires X-Demo local and issues an HttpOnly SameSite Strict cookie plus a CSRF value. Send that cookie on local data requests. Writes need the matching HTTP Origin, X-CSRF-Token and JSON with Content-Length up to 4096 bytes. Hosted mode exposes only model status in addition to the existing health and Supabase session routes. Never put the demo behind a public proxy.

| Endpoint | Behavior |
| --- | --- |
| GET /v1/model | Reports provider, version, optional digest, availability and last prediction state. Startup rejects unknown providers and unavailable exports. |
| GET /v1/ledger | Current validated Snapshot of a selected teaching view or the six-account sandbox. |
| POST /v1/payments | See README. Retry with identical request_id and payload for the same attempt. Conflicting reuse returns 409. Limit 200 attempts per process. Inference failure records failed and returns 503 with the attempt ID. |
| GET /v1/payments/{id} | Returns status, assessment and settlement time when applicable. Only settled transfers enter the next snapshot. Each settlement advances synthetic time one microsecond. |
| POST /v1/payments/{id}/verify | A single boolean approve settles or declines a verification request. Other transitions return 409. No OTP. |
| GET /v1/alerts and GET /v1/alerts/{id}/evidence | Verify and hold attempts use the payment ID as alert ID. Evidence includes the cutoff, snapshot fingerprint, original transfers, contextual associations, model and policy. |
| POST /v1/alerts/{id}/decisions and GET /v1/alerts/{id}/history | One immutable review per alert. Send disposition confirm or dismiss and reason ordered_transfers, expected_activity or insufficient_evidence. Identical repeats are safe. Conflicts return 409. Review never moves funds. |
| WS /v1/events | Same-origin cookie required. Receive event, id and status for payment, alert and review changes. Up to 16 listeners with 32 recent messages each. Refresh via HTTP after reconnect or missed messages. |

The payment policy starts with the sender score. For converging groups containing that sender as core, take the higher of that score and each top-two core mean. An observed sender cycle raises priority to at least the verification threshold. Connections and shared associations alone add no points. This is provisional simulation logic. Legitimate settlement activity also generates candidates. Avoid interpreting a candidate as fraud or these scores as calibrated probabilities.

NetworkX preserves parallel settled transfers. Search covers the last 24 hours, up to three strictly ordered hops, 4096 edge visits and 4096 branch pairs. The response flags truncation. This initial search deduplicates identical core sets only. Full F02 consolidation, comparator evaluation and durable case storage remain open.

The model boundary accepts only Snapshot and returns one finite probability per account. The GraphSAGEProvider constructor calls a trusted loader once per application. The ML integration must supply that loader to create_app and validate weights, transforms, feature schema, relation map, configuration, digest and versions before returning Export. No training, export reader or fallback inference is included.

## System diagrams

### Implemented boundaries

```mermaid
flowchart TB
    subgraph Local["Offline after installation"]
        B["Browser"] --> L["Loopback FastAPI"]
        L --> W["Static assets and illustration"]
        L --> H["Health and model status"]
        L --> D["Local payment simulation and events"]
        D --> G["Settled graph and account predictions"]
        G --> A["Verification and review history"]
    end
    subgraph Hosted["Configured topology tested with simulations"]
        U["Browser"] --> V["Vercel static build"]
        U --> R["Render API health"]
        Client["Client with existing token"] --> S["Render session route"]
        S --> Auth["Supabase Auth"]
        S --> Membership["PostgREST membership under RLS"]
    end
```

A Vercel preview is illustration-only and blocks API connections even when an origin is configured. In production the browser issues the hosted API request directly using the origin embedded at build time. The current page never calls the session route. No data pack is mounted in either mode.

### Proposed investigation services

```mermaid
flowchart LR
    UI["Hosted or local UI"] --> Preview["Allowlisted scenario preview"]
    Preview --> Snapshot["Observed snapshot at cutoff"]
    Snapshot --> Search["Strict temporal search"]
    Search --> Groups["Consolidated groups and witnesses"]
    Snapshot --> Model["CPU GraphSAGE inference"]
    Groups --> Rank["Pool top two core priorities"]
    Model --> Rank
    Rank --> Run["Complete immutable run"]
    Run --> Inspect["Graph and linked ledger"]
    Run --> Match["Threshold and matching"]
    Inspect --> Decision["Authorized decision history"]
    Model -->|Incompatible artifact| Error["Stop and offer retry"]
```

### Proposed training and evaluation boundaries

```mermaid
flowchart TB
    Train["Training observations"] --> Features["Fit transforms on training only"]
    Features --> Fit["Train relation-aware GraphSAGE"]
    Targets["Private training targets"] --> Fit
    Fit --> Select["Select checkpoint and threshold"]
    Validation["Validation worlds"] --> Select
    Select --> Artifact["Frozen CPU artifact and policy"]
    Artifact --> Runtime["Label-free inference"]
    Test["Locked test observations"] --> Runtime
    Runtime --> Frozen["Frozen predictions"]
    Frozen --> Eval["Offline comparison and one-to-one matching"]
    Truth["Private test truth"] --> Eval
```

Training is blocked pending the [data readiness gate](DATA.md#training-readiness-gate) and owner approval. The judge service must never receive private targets. Publish only reviewed aggregates or evaluation results needed for the demo.

### Persistence

Only Auth users and investigator membership participate in the current hosted contract. The remaining entities describe future logical relationships. Physical schemas, tenant policies and migrations require review.

```mermaid
erDiagram
    AUTH_USERS ||--o| INVESTIGATORS : authorizes
    SNAPSHOTS ||--o{ RUNS : supplies
    MODEL_VERSIONS ||--o{ RUNS : scores
    RUNS ||--o{ ALERTS : produces
    ALERTS ||--|{ WITNESSES : cites
    ALERTS ||--o{ DECISIONS : records
    INVESTIGATORS ||--o{ DECISIONS : submits
```

## Target structure and reasoning

Add modules only with the features that need them. Keep transport out of graph calculations.

| Boundary | First responsibility | Reason for the choice |
| --- | --- | --- |
| `ring_review/scenarios/` | F01 typed observations and as-of projection. Preview DTOs pending | A small, controlled pair makes timing and benign confounders testable. No opaque public labels or real bank data. |
| `scripts/` | Local public data preparation, synthetic generation, training splits and private evaluation files | Exclude generator code and all data files from the shipped wheel. |
| [analysis/eda/](analysis/eda/README.md) and [reports/eda/](reports/eda/README.md) | Offline data checks and aggregate findings | Separate analysis dependencies from the app. Exclude these directories from deployed builds. The path probe measures evidence availability before grouping and ranking. |
| `ring_review/evaluation/` | F03 comparators and matching | Training can access development targets only. Evaluation joins truth after predictions freeze. Detection must run without this package or its files. |
| `ring_review/detection/` | F02 indexed event adjacency, ordered witnesses, candidate roles and component scores | CPU-friendly bounded traversal preserves parallel transfers. A graph database adds an operational dependency without solving temporal correctness. |
| `ring_review/model/` | F02G GraphSAGE features, versioned transforms and CPU inference | Separate offline fitting from the label-free runtime. |
| `ring_review/storage/` | F02 immutable runs, F04 alert snapshots and decision events in Supabase Postgres online and SQLite locally | Scope hosted records to authorized users. Use one local SQLite writer. Use foreign keys, transactions, unique constraints and versioned SQL migrations. No shared network file. |
| `ring_review/web/` | F01 accessible selector and ledger, F02 linked case graph and evidence list | Keep the starter dependency-light. For coordinated graph, ledger and filter state, introduce React, TypeScript and Vite with a lockfile and compiled local assets. Use Cytoscape.js only for bounded interactive subgraphs. Retain the text workflow. |

React is planned for interactive investigation. The connection probe and simple selector do not need that runtime. Keep UI build output local to the wheel once adopted. Start graph discovery with a transparent temporal algorithm. Require a trained GraphSAGE model for final ranking after F03a freezes the data splits. Keep offline training separate from inference.

## Model and data flow

1. Run [source checks](DATA.md) locally. Keep IBM AML transaction labels and AMLSim node flags in separate external benchmarks. Neither supplies verified ring membership.
2. The local generator writes 30 INR populations with disjoint payment windows and private episode truth. The two teaching views are separate. Use the same as-of snapshot for temporal search and graph inference.
3. Search for time-ordered evidence paths. Independently use trained GraphSAGE for account priorities. Aggregate qualifying core scores into candidate rankings.
4. Publish only complete runs. Link the evidence ledger and thresholds to immutable predictions. Save authorized decisions separately. Detection and persistence are planned.

GraphSAGE is a graph neural network (GNN). No generative adversarial network (GAN) is part of the data pipeline or detection model.

## Observation and truth contracts

The observation subset is implemented in [records.py](ring_review/scenarios/records.py). Full run and decision contracts remain proposed. Use strict immutable Pydantic records, reject unknown fields and version each schema. IDs are opaque and unique within their source. F01 uses UTC with source precision retained and synthetic INR in positive integer paise. The IBM benchmark is a separate multi-currency input. Preserve its raw timestamps and currency names outside the F01 schema until units and time zones have a reviewed mapping. Reject floats and booleans for amounts, malformed timestamps, unknown endpoints and conflicting duplicate IDs. Projection deduplicates identical observations.

Version 1 normalizes account order by ID and event order by occurrence time then ID during snapshot validation, including direct imports. The digest covers the normalized serialized snapshot. Equal-time IDs carry no causal meaning. Source version and per-feed availability still need a reviewed preview contract. Distinguish an absent feed from an available feed with zero matches.

| Record | Required meaning |
| --- | --- |
| Snapshot | Stable ID over canonical observed content and schema, cutoff, coverage by feed and source version. Keep seed and generator version in a separate reproducibility manifest. |
| Account | Scoped account ID and observed opening time. Never infer ownership from a device. |
| Transaction | Immutable event ID, kind (transfer or exit), sender, recipient for transfers, amount in paise, currency, status, occurred time, available time and optional reliable source order. An exit must be observed. |
| Device observation | Observation ID, account, provider-scoped device token, observation time, availability, quality in [0,1] and validity interval. |
| Beneficiary observation | Observation ID, originating account, provider and scoped reference, observed and available times, validity and an optional resolved destination supported by evidence. |
| Episode truth | Offline training or evaluation only. World, episode ID, active interval, planted core, contextual accounts, planted event IDs, benign cohort and purpose. Keep out of features, observed payloads and ranking. |
| Run and alert | Run ID, snapshot, as-of cutoff, policy and model versions, method, raw priority, threshold, proposed core, context, ordered witness IDs, feature values, limitations and creation time. |
| Decision event | Unique request ID, alert, prior version, new disposition, reason, server actor and server time. Append atomically. Reconstruct current state by version. |

Before joining, require both event and availability times at or before the cutoff. Apply the revision and identity validity known then. Never backfill a late device link into an earlier replay. A transaction node preserves provenance. Derive one directed event edge per transfer for traversal. Count it once. Keep parallel edges. Device and beneficiary links provide context and cannot move money.

## Candidate and scoring policy for F02

1. Use settled events in the preceding 24 hours with seven days of context. Traverse simple directed paths of up to three transfers in strict time order. A reliable source sequence may resolve equal timestamps. Stable ID sorting alone cannot prove order.
2. Start with two paths converging on one terminal through distinct relays. Require an incoming and onward witness for each relay. Include a collector as core only with observed onward movement or exit. Keep passive recipients and external payers in context. Require at least two core accounts. Record omitted paths and bounds at busy hubs.
3. Consolidate same-motif overlapping proposals at core Jaccard ≥ 0.8 and witness Jaccard ≥ 0.5, keeping the most complete explanation with stable ties. Measure truth reachable before ranking. A missed proposal cannot be recovered by a better ranker.
4. For the relay demonstration, test the provisional comparator priority `100 × clamp(0.40P + 0.25T + 0.20D + 0.15V − 0.20B, 0, 1)`. P is independent relay paths divided by two, capped at one. T is the fraction forwarded within 15 minutes. D is the maximum shared-device quality weighted by `log(4)/log(2 + distinct users)`, clipped to [0,1]. V is the smaller over larger of distinct relay inflow and onward totals. B is the fraction of the previous four comparable day windows with the same pattern. Freeze definitions and windows before evaluation.
5. For a hand check, (1, 0.5, 0.75, 0.9, 0.25) yields 76. Suppressing that device observation yields 61 with the feed still available. This is fixture arithmetic. If the entire feed is absent, declare a separate policy omitting D and dividing the positive weights by 0.8. Disclose missing coverage. Do not silently change weights for one missing value or claim calibrated risk.

## F02G · Required model contract

1. Build a snapshot graph of accounts, devices and beneficiary references. Keep incoming and outgoing transfer adjacency separate. Include both directions of association links with distinct relation types. Retain event IDs for tracing outside the model. Use observed counts, amounts, recency, exit activity and link quality with coverage indicators. Exclude identifiers, planted roles, generator metadata and future records.
2. Start with two layers of GraphSAGE. Aggregate neighbour features by mean separately for each relation, then combine with the node's own features. Fit an account classification head with weighted binary cross-entropy on active training accounts. Positive targets are planted core members active in the window. Fit class weights and transforms on training worlds only. Select the checkpoint and threshold on validation.
3. Run the frozen network on CPU in evaluation mode. Multiply each account's sigmoid output by 100. Average the two highest unrounded core scores per proposal for its review priority. Exclude contextual payers from pooling. Show the two contributors, model version and separate temporal evidence. Witness paths explain the proposal. They do not establish which features caused the network output.
4. Package weights, feature schema, transforms, relation mapping, model configuration and versions together. Record artifact digest and snapshot ID per run. Reject missing or incompatible artifacts before publishing alerts. Verify repeat inference after restart, inference without truth files and a controlled weight change that changes displayed priorities. Check neighbour aggregation on a hand-computed graph.
5. Keep the F02 formula available as a labelled comparator only. Use GraphSAGE for default ordering, inclusion, metrics and stored case scores. Never substitute the comparator when inference fails.

## Evaluation contract for F03

- For **account comparison**, score every active account at the same cutoff with equal available history and core labels. Use a local activity baseline using only that account's counts, values and timing. Exclude counterparty identities, links and degrees. Compare with direct GraphSAGE account scores and separately with the highest graph priority among groups containing it as core, zero if none. Report account metrics separately.
- For **group ranking**, freeze proposals and witnesses. Compare mean top-two local member scores with top-two GraphSAGE priority and the F02 formula. All three rankings use the same graph proposals. A local referral alone cannot count as a discovered ring.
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

## Access and release boundaries

Block framing in both modes. Allow hosted browser reads only from the configured Vercel origin. CORS is a browser restriction, not authentication. Supabase Free role checks require both SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY. Return 503 on missing configuration or upstream failure, 401 on missing or rejected credentials, and never infer investigator permissions from client metadata.

Before F04 add login, scoped reads and tested write policies. Authorize every mutation server-side and in Postgres. Permit only the required methods and headers, limit requests and validate JSON. Keep service keys out of the app. Require CSRF protection for cookie-based sessions. Use simulated actors only in the explicitly labelled local fallback. Keep offline records separate from hosted decisions.

Run schema tests on embedded Postgres during development. Apply reviewed migrations to an approved Free project only. Test actual authenticated, anonymous, cross-user and denied requests there before release. Keep real provider credentials out of previews, tests and source control.

## Persistent simulation

Run a single worker. The default application saves the local synthetic workspace in `.local/fraudshield.sqlite3` (RING_DB overrides the path). Factory calls without a database path use isolated SQLite memory stores for tests. RING_LOCAL_ROLE=payment restricts the local actor. The default simulated investigator can also make payments. Sessions expire on restart. Reopen either tab to recover.

Each signed-in hosted user owns one private workspace. Both tabs must use the same Supabase identity. Judges can simulate payments. Investigator membership additionally permits graph, scenario, settings, metrics and decision routes. A workspace contains scenario-specific observed snapshots, payment attempts, verification states, settled transfers and one time-stamped decision per alert. The alert ID and outstanding challenge ID are the payment ID. Writes compare the previous revision and return 409 on conflict. Events follow successful writes. Server restart preserves data. The event stream has no replay log. Refresh GET /v1/workspace on reconnect. This bounded JSON aggregate supports a small synthetic demo, up to 200 attempts per scenario and 4 MB per workspace. No cross-user monitoring or production durability claims.

GET /v1/workspace returns balances, attempts, active scenario and effective model and policy. Wallets open with INR 10,000 after historic observations. Send X-View with mutations to reject stale scenarios. Investigators can POST /v1/settings with policy {verify,hold} and optional mock (normal, suspicious or critical). POST /v1/scenarios/select takes {name}. POST /v1/scenarios/upload?name=example accepts synthetic observed Snapshot v1 JSON only, up to 256000 bytes, 2–100 accounts and 300 observations. Never upload private or labelled data. GET /v1/graph optionally accepts account for focused path evidence. GET /v1/graph/nodes and /edges take key from the graph.

RING_EVALUATION points to a server-controlled, offline evaluation artifact. Store version, artifact_digest, split (validation or test), dataset and rows of {positive:boolean,score:number,baseline:number} for the same eligible accounts. Only matching real exports unlock GET /v1/metrics?threshold=50. Scores are fractions, threshold is an inclusive percent. Undefined ratios are null. No evaluation data enters inference.

## Recipient replay and assessment phases

POST /v1/scenarios/replay accepts an empty JSON object in the local investigator session. It selects a new workspace with the validated observed history, new payer UUID and presentation aliases X and C. GET /v1/workspace supplies replay metadata. The display names are outside Snapshot and ModelProvider. The model receives the selected historical extract and the isolated payer, never the current attempt. The extract is bounded, so scores need not match full-world inference.

POST /v1/payments still returns the assessed attempt. The API first persists pending and broadcasts an attempt notification, then runs the graph and configured provider off the event loop and commits the final status before notifying listeners. Inference starts immediately. With phases=1 and snapshot=1 the attempt event also includes view (active scenario) and attempt (JSON-encoded persisted pending record) for the same workspace. The dashboard finishes its pending entrance animation before displaying the assessed graph. Reduced motion skips that animation. Other mutations conflict while pending. Retry the same request ID and payload to resume an interrupted attempt. The wallet offers Resume pending check. Existing WebSocket subscribers keep their original event sequence. Subscribe to /v1/events?phases=1 to additionally receive attempt and assessment events. Fetch the authoritative state after notifications.

For a recipient in a strictly ordered cycle of at least three accounts, look for a converging group containing that recipient and at least one other cycle member. If found, compare the sender-side priority with the recipient model score and the configured verification floor, taking their maximum. Apply the existing inclusive thresholds. Neither a shared link nor an incoming payment alone implies core membership. No account score is altered.
