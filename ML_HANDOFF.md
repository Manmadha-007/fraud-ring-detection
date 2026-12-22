# GraphSAGE integration handoff

> **Phase 7 · Local integration**
> The loader in ring_review/adapter.py satisfies the temporal wallet interface with RING_MODEL=graphsage. Its digest and development parity are in [parity.json](reports/phase7/parity.json). Profile and hybrid outputs stay in the separate ring queue. The wallet has no validated operating point.

## Start here

Branch from the updated main. Use Python 3.12 and Node 24 with the [repository setup](README.md). Run `npm ci`, `npm run prepare:replay` and `npm start` from the checkout. The default local server uses clearly labeled mock inference. Use two tabs at `/#/pay` and `/#/investigate`. Evaluation is at `/#/evaluation`.

The integration point is [ring_review/model.py](ring_review/model.py). Implement a trusted CPU export loader with signature `load(bundle: Path) -> Export`. Return a nonempty version, an artifact digest and a callable `infer(snapshot: Snapshot) -> dict[str, float]`. Load the weights and frozen preprocessing once per provider, validate compatibility and digest before use, and run in evaluation mode. The provider checks for a nonempty directory and digest but does not verify file integrity for the adapter.

Wire that loader into the module-level `create_app(..., loader=load, ...)` in [ring_review/app.py](ring_review/app.py) when GraphSAGE is selected. Preserve the existing database, hostname and origin arguments. The module constructs the default app on import. **There is no trained adapter wired in yet.** Setting an environment variable alone is insufficient. For isolated tests with the module imported in mock mode, inject the loader through the factory with the mode explicitly changed for that test.

| Setting | Behavior |
| --- | --- |
| `RING_MODEL` | `mock` by default without a loader. With an injected loader the default is `graphsage`. Explicit GraphSAGE mode fails startup on missing bundle or loader. Never silently substitute a mock. |
| `RING_MOCK_SCENARIO` | `normal`, `suspicious` or `critical` in mock mode only. |
| `RING_BUNDLE` | Directory, default `models/graphsage` relative to server working directory. Supply artifacts separately from Git and web assets. |
| `RING_EVALUATION` | Optional server-side offline results file. Keep separate from inference and outside Git. |

## Input contract

The canonical schema is [Snapshot](ring_review/scenarios/records.py), version 1, source `synthetic-inr`. UTC cutoff, ordered accounts, settled payments and associations are the only model input. [payments.assess](ring_review/payments.py) passes the pre-settlement view. The current attempt is absent. Keep isolated and newly opened accounts, including the replay payer. A replay uses a bounded extract and can differ from a full-world run.

| Record | Fields and constraints |
| --- | --- |
| Account | Unique string `id`, UTC `opened_at` no later than cutoff. Ordered by ID. |
| Payment | Unique event `id`, `sender`, `receiver`, `kind` (transfer or exit), positive integer `amount_paise`, INR, settled. Exits have null receiver. Transfers have distinct endpoints. |
| Association | Event `id`, `account`, `kind` (device or beneficiary), `provider`, `reference`, optional `destination`, `quality` in [0,1], UTC `valid_until` after cutoff. A device has no destination. |

Both event types have UTC `occurred_at <= available_at <= cutoff`, sorted within each type by occurrence then event ID. Endpoints must exist at occurrence. Preserve event IDs and direction for evidence. Use IDs for joins only. Never feed aliases, seeds, generator metadata, planted roles, truth, future events or case outcomes to the model.

## Features and output

Follow [F02G](ARCHITECTURE.md#f02g--required-model-contract) and the [data readiness gate](DATA.md#training-readiness-gate). Keep incoming and outgoing transfer adjacency separate. Namespace association references by kind, provider and reference. Use distinct forward and reverse association relations. An exit is activity, not a transfer to another account.

The feature families are observable counts, amounts, recency, exit activity, association quality and coverage indicators. **Column order, widths, windows, encodings, missing-value rules, normalization and relation indices are not fixed in the application.** Ship these with the weights, transforms, model configuration and runtime versions. Validate the same tensor shapes and ordering at export and load. Fit transforms only on training worlds. Freeze them for serving and select the checkpoint on validation. Do not train on evaluation or teaching cases.

Return one finite float in [0,1] per canonical account ID, including inactive accounts. No extra keys, percentages, logits, policy decisions or group labels. The risk engine converts to 0–100 once, combines NetworkX evidence and contributor scores, then applies the configured Verify and Hold thresholds. A recipient cycle can require verification without changing the payer score.

## Acceptance checks

1. Run `python -m unittest tests.test_providers tests.test_risk tests.test_recipient` and `npm run verify`. Existing provider tests exercise the interface with fixtures. They cannot certify trained weights.
2. With a real export, verify `GET /v1/model` reports GraphSAGE, version and digest. Check repeatability across restarts, output coverage including an isolated payer, no truth-file dependency, and rejection of missing or incompatible artifacts. Compare a small graph with hand-computed aggregation and confirm a controlled weight change affects inference.
3. Check payment, WebSocket and graph evidence in both tabs. Only settled events change balances. Keep the original recommendation separate from the eventual status.
4. [metrics.py](ring_review/metrics.py) accepts JSON with matching `version`, `artifact_digest`, `dataset`, `split` (validation or test) and nonempty `rows` of boolean `positive` plus fractional `score` and `baseline`. `GET /v1/metrics?threshold=50` uses an inclusive percentage. Mock mode and missing configuration or mismatched identity return pending. Unreadable or invalid configured files return HTTP 503.
