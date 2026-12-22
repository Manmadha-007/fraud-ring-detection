# Phase 6 | Ring review investigation desk

**Local synthetic investigation works end to end.** A frozen graph model ranks observed payment paths. An investigator can inspect a group, challenge its priority and save the original evidence alongside a reason. The existing hosted application remains limited to its earlier capabilities.

[Start and investigate](operations.md) · [Architecture, registry and API](architecture.md) · [Acceptance and release blockers](readiness.md) · [Phase 5 model cards](../phase5/model-cards.md)

## First run

From the fraud-ring directory run `pwsh -File .\Start-Review.ps1` in your own terminal. Keep that console open. Use the one-session key it displays for simulated investigator access. Add `-Judge` for read-only decisions. The launcher passed a judge-mode readiness check on port 8136 with browser auto-open disabled. The [manual startup commands](operations.md) provide a fallback. No background service is guaranteed after this session.

Choose **World 038**, run Saved model replay, open the first group and select a payment in the ledger. Open Distribution leads to review a collector without treating its recipients as suspects. Use Model comparison to see the impact of a different minimum priority. The review history reopens the original evidence and score.

![Live model run and queue](queue.png)

## Implementation

FastAPI now serves a separate local workspace at /review with a bounded execution worker, replay verification, scenario selection, filtered queues, case details, threshold exploration and decision history. The existing health route remains a liveness check. Research dependencies stay in the isolated scorer process. No real transactions, cloud updates, model fitting or changes to frozen decision policies were introduced.

| Development world | Active accounts | Payments | Strict groups | Structural leads | Profile hits at 25 | Benign core exposed |
|---|---:|---:|---:|---:|---:|---:|
| 037 | 3,580 | 54,940 | 77 | 16 | 2 / 3 | 129 |
| 038 | 3,741 | 54,440 | 86 | 20 | 5 / 17 | 103 |
| 039 | 3,844 | 58,278 | 103 | 25 | 12 / 36 | 72 |

All three scenarios are development examples selected for demonstration. They provide no new independent estimate. A recovered episode requires one-to-one temporal and witness matching. Benign exposure counts unique legitimate core participants within each world. Separate structural leads require additional analyst time.

## 1. Model integrity

[Executed inference parity notebook](01-inference-parity.ipynb) · [Aggregate evidence](summary.json)

The worker verified historical artifacts before restoring the six frozen branches. Each world reproduced 70 stored account and group arrays. Maximum absolute error was zero, and queue order agreed exactly. Live execution must also produce the pinned package digest. The application exposes a subset of those outputs to keep review methods interpretable.

![Parity across three worlds](parity.png)

## 2. Investigate the transaction graph

[Executed graph notebook](02-graph-investigation.ipynb) · [390 px screenshot](case-390.png) · [320 px screenshot](case-320.png)

The first World 037 proposal has eight core participants, four contextual accounts and twelve witnesses. Its GraphSAGE priority is .98864, the mean of the two highest core scores. Removing its first required transfer changed the original proposal identity. This score does not establish criminal intent.

![Graph and settlement counterevidence](case-1440.png)

The graph separates contextual senders, intermediaries, hub and exit. Dated arrows link to exact transactions. Device and beneficiary associations remain separately identified. The accompanying notebook replaces identifiers with aliases.

![UTC evidence sequence](witness.png)

## 3. Investigate false suspicion

[Executed workload notebook](03-review-workload.ipynb) · [Comparison screen](evaluation.png)

At 25 strict reviews per world the profile queue recovered 19 of 56 episodes across the three development scenarios. It exposed 304 benign core participants, including 301 settlement participants. The direct logistic queue recovered 20 while exposing 282. These are overlapping queues. A separate structural review recovered seven distribution episodes in World 038 and nine in 039. Do not add these to strict queue results at a fixed workload.

![Analyst burden](burden.png)

The investigation screen surfaces transfer recurrence and missing business verification. It does not silently reduce a score. The earlier independent assessment found 847 legitimate settlement participants among 847 logistic false positives at its studied operating point. That limitation remains unresolved.

## 4. Serving performance

[Executed performance notebook](04-serving-performance.ipynb) · [HTTP samples](runtime.json) · [Browser samples](browser.json)

| Local measurement | Median | p95 | Samples |
|---|---:|---:|---:|
| Background replay before database commit | 16.0 ms | 31.0 ms | 12 |
| Alerts | 23.1 ms | 29.2 ms | 25 |
| Case detail | 19.2 ms | 26.0 ms | 25 |
| Evaluation | 30.3 ms | 39.8 ms | 25 |
| Case detail with four concurrent readers | 66.7 ms | 95.1 ms | 24 |

![API and worker costs](costs.png)

The Windows CPU research worker (Intel64 family 6, model 154, stepping 3) spent 3.02 seconds checking inventories and 1.75 seconds loading models after imports. Sequential warm scoring including input reads took 3.31, 3.73 and 3.93 seconds. World 037 used .346 seconds for graph construction, .313 for candidate extraction and .580 across graph inference calls. The cumulative process peak reached 559.6 MiB. The full comparison bundle is loaded for parity. Measurements are on this workstation with one OpenBLAS thread and three OpenMP threads. They exclude a hosted service.

## 5. Verification

[Executed engineering notebook](05-engineering-readiness.ipynb) · [Detailed acceptance matrix](readiness.md)

The live desktop browser reached its first queue in 14.09 seconds including process startup and integrity checks. The two mobile viewport replay runs took .84 and .88 seconds. Each run exercised case selection, graph and ledger interactions, a separate lead queue, comparison, decision recording and reopening after reload. A separate API test restarted the server and compared the saved evidence with the original. Browser timing represents one journey per viewport.

![Browser journeys](coverage.png)

**Release decision.** Use the local desk for synthetic review. Keep public deployment, real-data shadow evaluation and production approval blocked pending the work documented in the release review.
