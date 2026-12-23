# Deployment readiness | Offline replay complete

[Main report](README.md) · [Runtime notebook](04-engineering.ipynb) · [Application factory](../../ring_review/app.py) · [Deployment configuration](../../DEPLOYMENT.md)

**The current repository can score a synthetic world offline. The application does not run those models.** This review covers local code and tests only. No cloud console, production traffic or live deployment was inspected.

| Component | Evidence | Release gap |
|---|---|---|
| Data and models | Manifest checks, locked arrays, two identical passes across 18 worlds | Signed artifact supply, versioned schema and real input validation |
| Validation | Independent and shift run completed | Settlement specificity, single-core distribution coverage, new unseen data |
| Application | Static illustration, FastAPI health and hosted session routes | No scoring route, replay job, persisted review queue or model evidence view |
| Hosting | Existing static web, API and hosted identity design | No measured model worker capacity, concurrency or service objective |
| Operations | Local research checks and application tests pass | Ownership, review logging, drift alerts, canary and rollback exercise |

## Local cost

Full comparative CPU replay including source reads and graph preparation took median 2.11 s, p95 3.47 s and maximum 4.06 s across 18 worlds. Fresh process repeat took 1.91, 3.22 and 3.40 s. Model loading after imports took 1.60 and .80 s separately. Peak process working sets were 508.8 and 507.0 MiB. Validation reached 513.5 MiB. These include multiple comparators. No single-model latency, concurrent throughput or hosted capacity was established. The existing [Render free service guidance](https://render.com/docs/free) describes idle spin-down and warns against production use. Do not infer capacity from the API shell.

## Shortest path to a safe demonstration

1. Export a small versioned synthetic replay from development worlds only. Include cutoff, release digests, proposal ID, graph rank, expert comparator, top contributors, traceable transfers, association provenance and contextual roles. Exclude truth and identifiers from real people. Use trained profile GraphSAGE for the graph demonstration. Label the research limitation prominently.
2. Add an authenticated read-only case list and case detail in the existing API with server-side workspace membership and scope checks. Keep serialized weights, raw data and private files outside static assets. Start with precomputed replay. Give zero proposals, missing history, unknown schema, stale version, absent artifacts and invalid evidence distinct safe states. The research scorer presently rejects a batch without strict candidates.
3. Render the queue, evidence timeline and accessible graph in the application. Show account and group scores separately, cap and timestamp the batch and separate single-core leads from strict cases. Record reviewer decisions independently. Verify denied access, desktop and mobile rendering, evidence identity, deterministic ordering, empty states and rollback to the illustration.

## Requirements before live shadow use

- Secure a representative, authorized, time-separated cohort with verified merchant relationships, settlement purpose, reconciliations, delayed outcomes and independent review. Establish costs, review capacity and acceptable harm with investigators. Retire both Frozen evaluation cohorts from model selection.
- Run point-in-time parity checks on duplicates, late arrivals, clock boundaries, identity merges and link outages. Measure a minimal worker on target infrastructure, including cold starts, memory headroom, concurrent work, queue backpressure and recovery. Isolate trusted deserialization from user input.
- Record immutable version, cutoff, decision, evidence references and reviewer outcome under retention and access controls. Track missingness, population drift, queue saturation, family recall, confirmed benign exposure, calibration and time to adjudication. Use delayed-label windows. Agree on stop limits before the first trial.
- Fail closed on integrity, authorization or time leakage. Disable scoring behind a feature flag and revert to the last reviewed artifact or an unavailable state. Rehearse restoration and reconcile outstanding cases. Obtain independent model-risk, security and business sign-off before any customer impact.

A synthetic replay is the next bounded deliverable. Live release remains contingent on new evidence and engineering work. A percentage complete or production date would be speculative.
