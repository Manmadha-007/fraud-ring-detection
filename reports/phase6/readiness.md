# Release review and acceptance matrix

[Report](README.md) · [Operator guide](operations.md) · [System design](architecture.md)

## Decision

| Surface | Current status | Evidence still required |
|---|---|---|
| Local synthetic investigation | Working in the browser rehearsal | Start in a persistent local console. Check the browser opening behavior on the target machine. |
| Portfolio and GitHub | Prepared locally | Publish reviewed code, aggregate notebooks and screenshots only. Private packages are required to reproduce the interactive demo. No push performed. |
| Hosted demonstration | Incomplete | Review the proposed replay export, configure identity, connect hosted APIs, exercise quotas, isolation and rollback. |
| Controlled real-data shadow | Blocked | Authorized representative data, point-in-time mapping, label maturity, governance, privacy review and an approved harm budget. |
| Production | Blocked | External validation, adequate settlement discrimination, family-specific coverage, monitored operation, incident response and independent sign-off. |

## SPEC traceability

| Requirement | Result | Evidence and remaining work |
|---|---|---|
| R01 temporal proposals and GNN | Local pass | 210 development arrays, exact queues, top-two assertion and removal of a required witness. Original trained GraphSAGE remains mandatory. |
| R02 reproducibility and separation | Local pass | Three allowlisted development worlds, observation-only worker and separate aggregate compiler. Historical datasets untouched. |
| R03 selectable detection | Partial | Actual live desktop and replay mobile journeys. Free hosted experience pending. |
| R04 evidence | Local pass | UTC ledger, core scores, context, graph, link provenance and recurrence. Associations are generated. |
| R05 quality and denominators | Local pass | Prefix hits, misses, review counts, precision, recall and F1. Empty precision unavailable. |
| R06 comparison | Local pass | Identical eligible account populations at 150 slots, group comparisons with distinct scopes disclosed. |
| R07 score exploration | Local pass | Prefix lookup recomputes the displayed result from separately rematched development prefixes. Original snapshot survives a change and restart. |
| R08 hard negatives | Local pass | All supplied benign cohorts counted, including zeros. Account settlement FP reported separately. |
| R09 append-only reviews | Local pass | SQLite write denial for judges, saved reason, original evidence equality after restart. Proposed hosted schema has separate owner checks. |
| J1 choose and run | Local pass | Desktop live worker and mobile replay. Corrupt package rejected. |
| J2 investigate | Local pass | Case and ledger controls, graph edge selection, core account focus and collector leads. |
| J3 challenge | Local pass | Aggregate comparison rendered, threshold checks at API level, ranking parity. |
| J4 resolve | Local pass | Simulated investigator submission, browser reload and server restart. Authenticated hosted review pending. |

## Measured verification

- [Browser exercise](../../analysis/phase6/journey.py) used Chromium with 1440×900, 390×844 and 320×720 viewports. It checked three completed journeys, graph events, mobile document overflow, investigation history, key requirement, decision reloading and uncaught page errors. These are simulated viewport sizes. The original browser suite also passed.
- [API acceptance](../../analysis/phase6/acceptance.py) exercised the temporary SQLite store with real HTTP requests, scoped IDs, invalid worlds, duplicate submission, denied write, threshold filtering, digest failure, four concurrent readers and original snapshot equality following server restart.
- [Boundary tests](../../tests/test_review.py) exercise request size, worker busy, invalid model, empty queues, digest failure, missing request header and unexposed hosted routes.
- The complete npm verification pipeline passed formatting, lint, Python and TypeScript checks, 19 test cases with 13 subtests, two aggregate checks, wheel build, embedded Postgres and four existing browser tests. Earlier research regression suites passed 51 checks.
- The notebook executor reported a local kernel transport warning and a connection reset during kernel teardown. All five notebooks completed with rendered output and validation. No remote kernels were used.

## Hosting constraints

Keep a compact, explicitly approved replay on the API side for a future hosted demonstration. The app must verify access to each run, filter case details to the caller and prevent direct access to model artifacts and population packs. The present deployed-build configuration deliberately omits the investigation UI. No cloud account or quota has been inspected.

[Render Free](https://render.com/docs/free) documents idle spin-down after 15 minutes. A persistent local SQLite history cannot be assumed there. [Supabase pricing](https://supabase.com/pricing) lists a 500 MB database on Free. Avoid copying a whole population into every decision. Review [Vercel Hobby terms and limits](https://vercel.com/docs/plans/hobby) before any approved noncommercial publication. Exact hosted CPU, available memory and deployment capacity are unverified. No paid worker is proposed.

The new migration separates trusted snapshots from investigator decisions, enforces ownership and membership and grants no update or delete rights to the client. Embedded tests exercised authorized insertion, denial and cross-owner visibility. The types describe the application-facing contract and were not regenerated against a hosted project. There is no hosted snapshot importer or investigator UI connection.

## Remaining risks and rollback

- The installed worker indicator checks prerequisites only. Full integrity is established during execution. Private artifact restore and signed release management are operator responsibilities.
- Local inference assumes the original Windows research environment. Live scoring is deliberately tied to the three reference packages. It is unsuitable for arbitrary input, online streaming or open internet traffic.
- The original frozen scorer rejects batches with no strict proposals. A valid empty filtered list and a separate structural queue are supported. Distribution-only input with no strict candidate remains unsupported. Some worker failures share a generic diagnostic. No destructive missing-file, hard timeout, process crash, full-disk or multi-worker stress exercise was performed.
- Queue pages display ten items, loading up to 200 from these small bounded scenarios. The UI exposes 30 recent runs, up to 200 decisions per run and 50 per case. Larger deployments require server-driven paging and retention policies. The local key represents one simulated actor. This provides no real multi-tenant identity assurance.
- The ledger is the accessible alternative to the graph. No screen-reader certification or physical mobile test was performed. The judge launcher reached the desk and catalog on port 8136 in a single console. Automatic browser launch was not exercised. A background process could not be kept reachable across sandbox sessions.
- Roll back by stopping the local worker, preserving the database, using the existing illustrative landing view and restoring the previously reviewed application and compatible private artifacts. Do not alter frozen evidence. No automatic financial action is implemented.

## Next milestone

Seek a separate Phase 7 decision for an authenticated, hosted synthetic replay. Validate read boundaries, budget, retention, deployment rollback and browser behavior against the approved free-tier environment. New model research requires fresh holdouts and better legitimate settlement evidence.
