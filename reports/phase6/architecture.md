# Platform architecture and API

[Operations](operations.md) · [Acceptance](readiness.md) · [Source](../../ring_review/investigate.py)

## System and trust boundaries

```mermaid
flowchart LR
  subgraph Local
  B[Browser at /review] --> A[FastAPI on loopback]
  A --> R[Digest pinned development replay]
  A --> W[Bounded Python process]
  W --> M[Frozen Phase 5 assets]
  A --> S[(SQLite workspace)]
  A --> E[Aggregate prefix evaluation]
  end
  subgraph Existing_hosted_design
  V[Vercel illustration] --> H[Render health and session]
  H --> U[Supabase membership]
  end
```

The handler is registered only in local mode. No private files are mounted. The existing hosted build still copies only the illustration assets. There is no active hosted review service.

## Inference pipeline

```mermaid
flowchart LR
  I[Allowlisted world] --> V[Verify parent manifests and model digests]
  V --> O[Observed snapshot and prior history]
  O --> G[Temporal graph]
  O --> C[Candidate search]
  G --> P[Profile and recent GraphSAGE]
  C --> T[Tree and candidate features]
  P --> B[Six frozen branches]
  T --> B
  B --> Q[Rank and collect witnesses]
  Q --> F[Reference comparison and package digest]
```

The registry pin covers the exact replay digests and separate evaluation assets. The worker verifies the original Phase 5 freeze and validation inventory, parent manifests, source release and historical Python source digests. Its outputs must meet a 1e-6 absolute score tolerance, identical queue order and a byte-level package digest. The trusted Python environment and local source are part of the trust boundary. SHA-256 cannot authenticate an untrusted publisher. Never accept uploaded estimators.

### Registry crosswalk

All methods share freeze 1bc5b3d74434, review schema relay-review-1, training 001–036 and development 037–048. Live and replay are supported for each. The default minimum of zero shows recorded proposals. Higher values are exploratory. No score authorizes a customer action.

| Key | Output and artifact reference |
|---|---|
| profile | Six profile GraphSAGE models under phase3-context/models/recent. Use the ordered 21-column profile, active account map and directed graph. Pooled top two for strict groups. |
| hub_profile | Profile priority for the one core account. Deduplicate by core. Separate structural queue. |
| weighted, logistic | Phase 4 account heads over frozen tree and graph branches. Use fold-local scores and the original aggregation. |
| direct_logistic, direct_rank | Phase 4 group heads on strict proposals. Relative rank depends on batch composition. |
| direct_candidate | Phase 3 settlement group-context.joblib and its ordered context schema. |
| device_free | Phase 3 settlement no_device.joblib and stress policy feature list. |
| extended | Phase 2 extended_xgb_alt.joblib with the original extended column order. |
| expert | Existing relay formula on a 0–100 scale, including observed routing and device information. |

The [frozen inventory](../phase5/audit.json) references the private manifests and [model cards](../phase5/model-cards.md). Original calibration mappings stay inside the branch bundles. The interface uses raw priorities. It never transfers a raw cutoff to a calibrated scale.

## Detection lifecycle

```mermaid
stateDiagram-v2
  [*] --> Running
  Running --> Complete: verified package
  Running --> Failed: missing input or timeout or integrity error
  Running --> Interrupted: stale after 120 seconds
  Complete --> Queue
  Complete --> Empty: zero above cutoff
```

One active worker per API process. Use a single Uvicorn worker. The live subprocess has a 90-second limit. No automatic fallback. A repeated identical UUID returns the existing run. Busy workers return 429. A stale run is reported as interrupted on read. SQLite stores successful payloads for future replay.

## Investigation and decisions

```mermaid
sequenceDiagram
  Investigator->>API: Select run and model
  API->>SQLite: Read original package
  API-->>Investigator: Ranked IDs and scope
  Investigator->>API: Open case ID
  API-->>Investigator: Graph, ledger, associations, prior decisions
  Investigator->>API: Submit local key, reason and selection
  API->>API: Authorize, resolve original evidence and check membership in queue
  API->>SQLite: Append snapshot and disposition
  SQLite-->>Investigator: Reopen via decision ID
```

```mermaid
flowchart TD
  Caller --> Local{Local route}
  Local -->|yes| Read[Judge can read synthetic records]
  Read --> Key{Investigator key accepted}
  Key -->|no| Deny[403]
  Key -->|yes| Append[Append only]
  Local -->|no| Hosted[Existing bearer session only]
  Hosted --> Membership[Caller scoped Supabase RLS]
```

The simulated actor is shared on one trusted machine. An authenticated production identity cannot be inferred from it. Hosted tables are a proposed persistence boundary tested against embedded Postgres only.

```mermaid
erDiagram
  RUN ||--o{ DECISION : contains
  RUN {
    uuid id
    int world
    text mode
    text state
    blob payload
  }
  DECISION {
    uuid id
    uuid run
    text case_id
    text actor
    text disposition
    text reason
    text created
    text snapshot
  }
```

## Local HTTP contract

Base path `/v1/review`. JSON only. Supply `X-Ring: local` for writes. Browser POST requests must be same-origin. The API rejects oversized declared bodies above 4 KiB and chunked review requests. The local machine is the read boundary. Decision writes additionally require `Authorization: Bearer <local key>`. Never put keys in URLs. Health remains separate.

| Method and path | Input and result |
|---|---|
| GET /catalog | Returns schema, freeze version, model keys, verified replay worlds and worker installation indication. Worker integrity is checked during execution. |
| POST /runs | UUID id, world 37, 38 or 39, mode replay or live. Returns run ID, state, UTC creation time, mode, world and nullable seconds and error. |
| GET /runs | Latest 30 runs, optional nonnegative offset. |
| GET /runs/{id} | Poll until complete, failed or interrupted. |
| GET /runs/{id}/alerts | model, threshold, offset and limit 1–200. Returns original ranks, scores, member counts, review statuses, amounts in paise and coverage. |
| GET /runs/{id}/cases/{case} | Full SHA-256 case ID. Returns member scores, core/context identities, UTC transfers, association records, features and recent decisions. |
| GET /runs/{id}/evaluation | model and threshold. Returns matched prefix statistics, cohort exposure and compatible account comparisons. |
| POST /runs/{id}/cases/{case}/decisions | New UUID id, disposition, reason of 3–500 characters, model and threshold. Returns decision id. The server reconstructs the snapshot. |
| GET /decisions?run={id} | Latest 200 decision summaries in that run. |
| GET /decisions/{id} | Immutable case, run, cutoff, schema, score, model, selection, reason and actor snapshot. |

Example request body for POST /runs

```json
{"id":"91a83766-2d2c-45f0-94db-52caee3f30ce","world":38,"mode":"replay"}
```

Representative response shape during execution, with illustrative ID and timestamp

```json
{"id":"91a83766-2d2c-45f0-94db-52caee3f30ce","world":38,"mode":"replay","state":"running","created":"2026-12-22T18:00:00+00:00","error":null,"seconds":null}
```

A decision body uses a different UUID

```json
{"id":"c72985fd-237c-497d-917f-bb7417dadc89","model":"profile","threshold":0,"disposition":"inconclusive","reason":"Verify settlement purpose"}
```

HTTP 403 indicates access denial, 404 unknown resource, 409 incomplete state or conflicting selection, 413 size rejection, 422 invalid request, 429 worker busy and 503 unavailable assets. Failure after job acceptance appears in the run record. This is the first local review schema. Version breaking changes separately and preserve historical snapshots.
