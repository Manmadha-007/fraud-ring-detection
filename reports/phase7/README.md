# Phase 7 · FraudShield integration and release review

**Decision · Ready for local demonstration and staging review. Public release awaits approval.** The existing React payment journey now runs the frozen recent GraphSAGE model. Investigators can inspect original payment decisions and explore the separate frozen ring queue. All transactions are synthetic. No customer use, autonomous blocking or real-world accuracy claim is supported.

[Start and release guide](operations.md) · [Integration matrix](integration.md) · [Phase 5 evaluation](../phase5/README.md) · [Local research platform](../phase6/README.md)

## 1 · Source alignment

The base is origin/main at 9996072. Its latest commit recorded validation. The earlier changes brought React, wallet motion, graph navigation, backend state, access policies and a model handoff. We kept this ancestry in feat/phase7-integration. The prior research checkout remains intact. The branch includes local work absent from main and requires review before publication.

![Upstream change distribution](changes.png)

[01 · Branch integration](01-branch-integration.ipynb) · [History](history.txt)

## 2 · Model contract

The explicitly selected provider P5-recent-six-v1 verifies all six temporal folds and averages their account outputs. The combined digest is d984407032c6fb0c26361adac26d485ec4127f947c171fd6688c25f38e6bfefa. The adapter uses validated visible observations before settlement, projects timestamps to the training minute grid and limits history to eight days. The attempted transfer cannot become its own settled evidence. Startup fails on a damaged selected bundle. The reload and six-isolated-account checks passed.

| Development world | Scores returned | Active references | Maximum absolute error |
|---|---:|---:|---:|
| 037 | 6,000 | 3,580 | 0 |
| 038 | 6,000 | 3,741 | 0 |
| 039 | 6,000 | 3,844 | 0 |

![Account reference coverage](coverage.png)

[02 · Adapter parity](02-model-adapter-parity.ipynb) · [Raw measurements](parity.json)

The full-world research comparison also reproduced frozen outputs across three development worlds, with 70 arrays per world and matching queues. Full profile features and hybrid rankings require richer inputs than a wallet attempt supplies. Hosted ring review uses verified precomputed packages. Live full-world inference stays local. The wallet evaluation page does not inherit accuracy metrics from these separate populations.

No fitting, threshold optimization or fresh independent evaluation occurred. Existing sealed prediction files were checked by digest. Test and shift labels stayed outside this run. The 6,835 additional account outputs have no active reference. Tiny wallets, sparse history and legitimate settlement patterns can produce misleading priorities. Require manual verification and obtain representative, separately governed evaluation data before selecting operational thresholds.

## 3 · Payment and investigation

Two tabs shared a synthetic INR 300 transfer. Each account started with INR 10,000. The sender finished at 9,700 and the recipient at 10,300. Four other balances stayed unchanged. The investigation view received the verification request and the ledger retained exactly one settled payment with the original assessment.

![Payment in progress](wallet.png)

![Settled payment and original assessment](investigation.png)

![Balance movement](balances.png)

[03 · Payment investigation](03-payment-investigation.ipynb) · [Journey observations](journey.json)

The test lowered the verification threshold to 3 solely to exercise the challenge path. The observed priority was 3.163 out of 100. At the normal 50 verify and 85 hold thresholds this would be allowed. This test measures transaction integrity. It does not demonstrate that payment as fraud.

## 4 · Evidence and human review

The tested replay displayed 86 queue rows and 20 distribution leads in a separate view. The analyst opened a graph, highlighted a witness transfer and saved a reason. The competing settlement explanation and reference reuse help reviewers question high scores. Neither shared devices nor a closed flow establish criminal activity.

![Ranked leads](queue.png)

![Witness trace on desktop](case-1440.png)

![Narrow screen event control](case-320.png)

Additional layouts include [1280](case-1280.png), [768](case-768.png) and [390](case-390.png). All five sizes had zero page-width overflow. The comparison view also handled an empty selection at minimum score 1.

![Separate development evaluation](evaluation.png)

## 5 · Serving and performance

[04 · Serving performance](04-serving-performance.ipynb) · [Loopback samples](runtime.json)

![Request timings](latency.png)

Thirty warm wallet predictions took roughly 4 ms at the median. The model constructor took about 2.8 seconds in the parity process. A separate temporary-directory check installed the 13-member archive and exercised health, model metadata and anonymous denial without the research data tree. The Windows test process tree peaked near 131 MiB sampled RSS over about five seconds including interpreter startup. This is a startup sample only.

The local HTTP median for a case was 20 ms, rising to 157 ms for a four-worker batch of 24 requests. The full local research run took 13.04 seconds in the final browser run. Replay avoids that worker. Browser timings include rendering and polling. These samples exclude Internet latency, provider wake-up and production contention.

![First queue by viewport](viewtimes.png)

## 6 · Identity and isolation

![Hosted sign-in rehearsal](login.png)

The hosted build used the Supabase browser SDK with intercepted local HTTP responses. Sign-in, reload, logout and expiry handling passed. Anonymous and expired calls returned 401, a different owner's run returned 404, a judge could not record a decision and an investigator could. The API binds evidence and selection to a single decision insert. Local Postgres emulation exercised policy checks. The separate ledger retains revision-based updates. The release excludes local keys, SQLite, private model archives and data from static output.

[05 · Deployment readiness](05-deployment-readiness.ipynb) · [Fixture results](auth.json) · [Recorded suites](verification.json)

![Test counts](checks.png)

## 7 · Acceptance and release gates

The integrated verification run passed formatting, lint, Python and TypeScript checks, 38 application tests with 13 subtests, two aggregate checks, wheel construction, local platform checks and seven browser tests. The independent development regression command passed 51 tests. A Starlette TestClient deprecation warning remains. The browser automation used Chromium on Windows. Safari, real mobile devices and production concurrency remain untested.

The 1,187,736-byte private release has SHA-256 f2b45b0de46754cfdf4d0d2fb4e7036973e84e7f586f48c11ead75740fbf6892. It contains six model folds, one registry and three pairs of development cases and separate evaluation summaries. No remote upload, push, migration or hosting was performed. Do not release until [the staging and rollback checks](operations.md) pass. Real provider authentication, recovery email, token refresh, owner isolation under hosted Postgres, memory, cold start, network failure and restore remain open.
