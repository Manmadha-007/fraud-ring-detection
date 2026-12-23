# Architecture and decisions

## Investigation delivery and account evaluation

An investigator requests /v1/events?phases=1&snapshot=1&results=1. For this opt-in stream, both attempt and payment carry the view, serialized attempt and saved ledger revision. A payment includes its assessment, so redundant assessment and alert notifications are omitted. Owner matching and hosted authentication on delivery remain in effect. Clients without results=1 retain their prior event format. The investigator updates the selected payment and edge from the event and reconciles balances, evidence and graph in the background. Older revisions cannot overwrite the decision. Reconnect reloads authoritative state.

The investigator-only /v1/metrics endpoint reads an aggregate table matching the deployed model version and digest independently of the live payment ledger. The bundled response adds positives, selected counts and baseline_name. Each offline threshold row contains GraphSAGE hits and flags followed by local XGBoost hits and flags. Precision is null for zero flags. Explicit RING_EVALUATION exports take precedence. Mock or mismatched providers remain pending.

## Runtime

The React wallet sends requests to FastAPI. The GraphSAGE adapter scores the observed payment graph, then the payment policy records the assessment and emits ledger events. The case queue uses separate frozen development worlds. See the [model adapter](ring_review/adapter.py) and [serving parity](reports/phase7/README.md).

Local development uses loopback HTTP and SQLite. In production Vercel serves the frontend, Render serves the API, and Supabase provides authentication and persistent storage. See the [deployment guide](DEPLOYMENT.md).

## Local simulation contract

The loopback launcher enables the browser-only device check by default outside tunnel mode. When the workspace reports `device_check`, both routine and reviewable payments pause before settlement. The verify endpoint requires boolean `photo_confirmed` and `location_confirmed` acknowledgements for approval. Declining needs neither. Raw coordinates and photos stay in the browser. The acknowledgements are self-reported, not proof of identity or location. The hosted API and configured encrypted photo workflow are separate.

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

## Persistent simulation

Run a single worker. The default application saves the local synthetic workspace in `.local/fraudshield.sqlite3` (RING_DB overrides the path). Factory calls without a database path use isolated SQLite memory stores for tests. RING_LOCAL_ROLE=payment restricts the local actor. The default simulated investigator can also make payments. Sessions expire on restart. Reopen either tab to recover.

In the loopback jury preview, each jury profile owns its own encrypted capture cache. The requesting browser must also present its HTTP-only sender cookie. Viewing evidence requires the separate investigator credential. Logout and expiry clear that profile’s captures. Scenario selection clears only that session’s captures. The production authentication paths and ordinary local cookie session remain separate. When enabled, the replay initializer uses the same fingerprint check and fresh payer generator as the local investigator replay.

Selecting a workspace after **Continue as jury** posts JSON to /v1/jury from the configured web origin. Each request creates an independent one-hour bearer session for the built-in synthetic scenarios and frozen replays. The browser keeps the token in session storage. Duplicate the signed-in tab to share its session. POST /v1/jury/logout revokes the token for all copies. The single API process holds up to 24 sessions with an in-memory ledger and up to 50 replay decisions each. Restarting it clears all jury work. Jury tokens are checked on workspace requests and event delivery. They grant no Supabase membership, persistent storage or scenario uploads.

Each signed-in hosted account holder owns one private workspace. Both tabs must use the same Supabase identity. Judges can simulate payments. Investigator membership additionally permits graph, scenario, settings, metrics and decision routes. A workspace contains scenario-specific observed snapshots, payment attempts, verification states, settled transfers and one time-stamped decision per alert. The alert ID and outstanding challenge ID are the payment ID. Writes compare the previous revision and return 409 on conflict. Events follow successful writes. Server restart preserves data. The event stream has no replay log. Refresh GET /v1/workspace on reconnect. This bounded JSON aggregate supports a small synthetic demo, up to 200 attempts per scenario and 4 MB per workspace. No cross-user monitoring or production durability claims.

GET /v1/workspace returns balances, attempts, active scenario and effective model and policy. Wallets open with INR 10,000 after historic observations. Send X-View with mutations to reject stale scenarios. Investigators can POST /v1/settings with policy {verify,hold} and optional mock (normal, suspicious or critical). POST /v1/scenarios/select takes {name}. POST /v1/scenarios/upload?name=example accepts synthetic observed Snapshot v1 JSON only, up to 256000 bytes, 2–100 accounts and 300 observations. Never upload private or labelled data. GET /v1/graph optionally accepts account for focused path evidence. GET /v1/graph/nodes and /edges take key from the graph.

RING_EVALUATION points to a server-controlled, offline evaluation artifact. Store version, artifact_digest, split (validation or test), dataset and rows of {positive:boolean,score:number,baseline:number} for the same eligible accounts. Only matching real exports unlock GET /v1/metrics?threshold=50. Scores are fractions, threshold is an inclusive percent. Undefined ratios are null. No evaluation data enters inference.

## Recipient replay and assessment phases

POST /v1/scenarios/replay accepts an empty JSON object in the local investigator session. It selects a new workspace with the validated observed history, new payer UUID and presentation aliases X and C. GET /v1/workspace supplies replay metadata. The display names are outside Snapshot and ModelProvider. The model receives the selected historical extract and the isolated payer, never the current attempt. The extract is bounded, so scores need not match full-world inference.

POST /v1/payments still returns the assessed attempt. The API first persists pending and broadcasts an attempt notification, then runs the graph and configured provider off the event loop and commits the final status before notifying listeners. Inference starts immediately. With phases=1 and snapshot=1 the attempt event also includes view (active scenario) and attempt (JSON-encoded persisted pending record) for the same workspace. The dashboard finishes its pending entrance animation before displaying the assessed graph. Reduced motion skips that animation. Other mutations conflict while pending. Retry the same request ID and payload to resume an interrupted attempt. The wallet offers Resume pending check. Existing WebSocket subscribers keep their original event sequence. Subscribe to /v1/events?phases=1 to additionally receive attempt and assessment events. Fetch the authoritative state after notifications.

For a recipient in a strictly ordered cycle of at least three accounts, look for a converging group containing that recipient and at least one other cycle member. If found, compare the sender-side priority with the recipient model score and the configured verification floor, taking their maximum. Apply the existing inclusive thresholds. Neither a shared link nor an incoming payment alone implies core membership. No account score is altered.
