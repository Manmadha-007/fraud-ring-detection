# Financial fraud ring detection

### Account evaluation

Open [Evaluation](https://fraud-ring-detection-umber.vercel.app/#/evaluation) as an investigator. The slider compares frozen recent GraphSAGE and Phase 2 local XGBoost at the same numerical cutoff. Their scales differ. This is a synthetic validation slice of Refined Relay-v3 worlds 037–039, independent of wallet actions and policy rules. The eligible population excludes passive distribution recipients and unsupported relay collectors. At 50, GraphSAGE finds 192 of 212 positives among 1,451 flags. Precision is undefined when there are no flags.

To reproduce the aggregate counts in a private analysis checkout, run `python -m analysis.phase7.account_metrics` with the original Phase 5 validation outputs, checksum manifests, matching replay observations and truth, and pinned GraphSAGE bundle. Commit only the aggregate table in ring_review/account_metrics.json. No account IDs, per-account scores or labels are needed by the service.

Run npm start and open [Threadturn](http://127.0.0.1:8000/#/threadturn) for the local synthetic walkthrough. Replay the five transfers, or use the menu to enter the wallet, investigation or ring queue. The replay is a fixed World 038 example independent of the active session. The [service check](http://127.0.0.1:8000/#/status) retains the teaching illustration. Preview builds and browsers without JavaScript keep the offline illustration.

The root and #/threadturn open the same landing page. After sign-in, use the shared header to switch workspaces or sign out. Hosted sessions are per tab. Local sign-out clears the demo and sender cookies and closes the workspace in other local tabs. It does not erase the shared demo ledger.

The hero draws five synthetic transfers in sequence and keeps each completed segment green. Subsequent laps highlight the active transfer over the complete ring. Reduced motion shows the full path immediately.

> **Hosted synthetic demo** · [Wallet](https://fraud-ring-detection-umber.vercel.app/#/pay) · [Investigation](https://fraud-ring-detection-umber.vercel.app/#/investigate) · [Ring queue](https://fraud-ring-detection-umber.vercel.app/#/cases) · [Model](https://fraud-ring-review.onrender.com/v1/model)
>
> Deployment from [PR #5](https://github.com/Manmadha-007/fraud-ring-detection/pull/5) used the existing services. The initial hosted revision ebb586f passed digest, anonymous denial, synthetic payment, persisted review, cross-owner denial and refresh checks. The original local report describes the pre-deployment gate. Accounts are provisioned privately. Open separate tabs and sign in to each. The wallet and investigator must use the same investigator identity to share activity. A cold start can delay the first request.

> **Phase 7 · Local integration**
> Run `./Start-Phase7.ps1` in PowerShell here for the frozen GraphSAGE demo. Open Payments and Investigation in the same browser, then Ring queue and Model comparison. Use `-Judge` for read-only case review. Local startup with npm start uses GraphSAGE when the private bundle is installed. For the mock walkthrough set `RING_MODEL=mock` explicitly. See the [integration report](reports/phase7/README.md) and [setup and hosting checklist](reports/phase7/operations.md). Private artifacts are required.

This project investigates whether several payments form a coordinated ring. A legitimate settlement service can look similar, so the intended workflow shows both the evidence and a plausible benign explanation.

**Release goal** · A trained GraphSAGE graph neural network (GNN) ranks suspected rings on a free live service and in an offline fallback. Temporal search supplies candidate groups and traceable transfers. The release requires both stages and a comparison against simpler methods.

**Free hosting** · [Deployment guide](DEPLOYMENT.md) for Vercel Hobby, Render Free and Supabase Free. Keep the repository root as the project directory.

**Current build** · The React wallet and investigation dashboard share a FastAPI ledger and live payment events. An illustrated case remains available below the workspace links. The frozen integration is available through the launcher. All examples are synthetic. Do not use customer data.

Follow the [end-to-end roadmap](ROADMAP.md) for the build order, a worked fraud-ring example and the four-minute judge walkthrough.

## Two-tab walkthrough

With Python 3.12 dependencies installed and the virtual environment active, run npm ci under Node 24 and then npm start. The frontend bundles into the local Python assets. Run npm run bundle after editing frontend sources. Rebuild before packaging a wheel.

1. Open http://127.0.0.1:8000/ and open Payment User (#/pay) and Fraud Investigator (#/investigate) in separate tabs.
2. Under Scenario and risk settings select relay. Use the suspicious mock workflow and apply settings. At the default thresholds a new payment requests verification. Normal allows and critical holds. Existing decisions keep their original evidence.
3. Send a synthetic payment, inspect the dashed attempt in the investigator tab, verify in the wallet and inspect the settled transfer. Record a review. Restart the server to check persistence.
4. Open #/evaluation for metrics. Mock mode explicitly reports pending. The landing page also retains the original teaching illustration.

## What you can run today

```mermaid
flowchart LR
    Browser["Local browser"] --> UI["Illustrated ledger"]
    Browser --> Health["FastAPI health check"]
    Sources["IBM AML and AMLSim"] --> Public["External benchmark packs"]
    Generator["Relay v1"] --> Views["Teaching views and 30 worlds"]
    Views --> Analysis["Offline analysis"]
    Public --> Analysis
    Analysis --> Report["EDA report"]
```

The two paths are independent. **Connected** means the API responds. The four displayed transfers are fixed examples. The next feature, F01, will expose the two observed teaching views through a selector and ledger. See the [system diagrams](ARCHITECTURE.md#system-diagrams), [investigation flow](SPEC.md#investigation-flow), [release gates](ROADMAP.md) and [delivery board](PROGRESS.md).

| Location | Responsibility |
| --- | --- |
| `ring_review/` | FastAPI, hosted membership checks, browser assets and observed snapshot types |
| `scripts/` | Local source audit, reproducible packs and integrity tests |
| `analysis/eda/` and `reports/eda/` | Offline analysis code and aggregate results |
| `supabase/` | Investigator membership migration and local test seed |
| `tests/` and `.github/workflows/` | API, build, access, browser and CI checks |

## Model readiness

**Training is paused.** No weights, predictions, accuracy figures or live application URL are published here. Relay v1 can reveal which process generated a payment through its precision and timing. The analysis found complete three-transfer paths for 128 of 128 training episodes before pruning. Legitimate hubs contributed 9,318 of 10,612 possible relay pairs. Neither measure estimates detection performance.

Before fitting, revise the simulator, measure coverage after consolidation and freeze the comparison policy. The planned evaluation compares account methods on identical windows and group rankings on identical proposals, with one-to-one episode matching and benign cohort counts. See the [model contract](ARCHITECTURE.md#model-and-data-flow).

## Data and environments

[Data provenance and audit](DATA.md) documents both IBM AML v8 Small benchmarks, three published AMLSim graphs and 30 independent INR populations with separate training, validation and test files. They are synthetic and separate from the illustrated UI. The application and CI do not require the dataset.

[Exploratory analysis and training readiness](reports/eda/README.md) covers every prepared dataset. Open the [offline report](reports/eda/index.html) locally for the full tables, or [reproduce the analysis](analysis/eda/README.md). Graph construction can proceed. Hold GraphSAGE training until simulation artifacts and candidate coverage are addressed.

| Mode | Dependencies | Access |
| --- | --- | --- |
| Regular local use | Python and requirements.txt | Loopback UI and health check. No cloud account. |
| Development and CI | requirements-dev.txt includes runtime pins. Node 24 and Chromium add build and browser checks. | Local tests with simulated provider responses and embedded Postgres. |
| Vercel preview | Static build with VERCEL_ENV=preview | Illustration only. No API requests or sign-in. |
| Live demo | Vercel static output, Render API with runtime pins and Supabase Free | Health is public. The configured session endpoint validates existing bearer tokens. The hosted workspace requires a valid session token, migrations and backend configuration. |

## Run the workspace

Use Python 3.12, Node 24 and a modern browser. From a fresh checkout on Windows, run these commands in PowerShell. The PATH change applies to this terminal only.

```powershell
py -3.12 -m venv .venv
$env:Path = "$PWD\.venv\Scripts;$env:Path"
python -m pip install -r requirements.txt
npm ci
npm start
```

On Linux or macOS use `python3.12 -m venv .venv` and `source .venv/bin/activate` for the first two commands. Run the remaining commands from this directory.

Open [the local workspace](http://127.0.0.1:8000/). Check for **Connected**, then expand **Follow the four transfers**. Stop the service with Ctrl+C. A missing connection can be retried after restarting the service. If port 8000 is occupied, close your own previous instance first. Keep the server on loopback.

For a shared synthetic demo, set `$env:RING_TUNNEL_ORIGIN="https://your-name.ngrok-free.dev"` in PowerShell before running `python -m ring_review`. Use your exact HTTPS origin without a trailing slash. Configure the local ngrok agent to rewrite Host to 127.0.0.1:8000 and forward the original host and HTTPS protocol. Use the same tunnel URL on both devices and refresh both tabs after restarting the server. Localhost continues to work. Anyone who can access the tunnel can use the shared demo role, so restrict tunnel access to participants and stop the tunnel after the demo. Remove the setting with `Remove-Item Env:RING_TUNNEL_ORIGIN` before restarting for local-only use.

Install dependencies while online. After bundling, run python -m ring_review offline. SQLite stores demo state locally. No .env file is required.

## Local payment simulation

Run one loopback worker with `npm start`. The original illustration remains below the workspace links. The following PowerShell example exercises the API from another terminal. It uses only synthetic IDs and integer INR paise.

```powershell
$site = 'http://127.0.0.1:8000'
$demo = Invoke-RestMethod "$site/v1/demo" -Headers @{'X-Demo'='local'} -SessionVariable jar
$headers = @{Origin=$site; 'X-CSRF-Token'=$demo.csrf}
$body = @{request_id='demo1'; sender='a'; receiver='b'; amount_paise=15000} | ConvertTo-Json
$item = Invoke-RestMethod "$site/v1/payments" -Method Post -ContentType 'application/json' -Headers $headers -WebSession $jar -Body $body
$item.assessment
if ($item.status -eq 'verification_required') {
    Invoke-RestMethod "$site/v1/payments/$($item.id)/verify" -Method Post -ContentType 'application/json' -Headers $headers -WebSession $jar -Body '{"approve":true}'
}
Invoke-RestMethod "$site/v1/ledger" -WebSession $jar
```

Choose settings before starting the server. The standard local server persists simulated attempts and reviews in SQLite. See the persistent simulation section in ARCHITECTURE.md.

| Variable | Values |
| --- | --- |
| RING_VIEW | `empty` starts with a through f. After local preparation, `mixed` and `settlement-only` read the observed teaching files. Use IDs from GET /v1/ledger for these views. |
| RING_MOCK_SCENARIO | `normal`, `suspicious`, `critical` assign every account 10, 60 or 95 respectively for workflow tests. |
| RING_VERIFY and RING_HOLD | Inclusive integer thresholds. Defaults are 50 and 85. Require 1 ≤ verify < hold ≤ 100. |
| RING_MODEL | Local CLI auto-selects the installed bundle or uses labelled mock scoring when absent. With GraphSAGE it uses a separate .local/phase7-graphsage.sqlite3 ledger unless RING_DB is set. Selecting `graphsage` requires the ML export adapter and bundle under RING_BUNDLE (default models/graphsage). Startup fails without them. |

Use GET /v1/model to check the provider and last prediction status. See the [API contract](ARCHITECTURE.md#local-simulation-contract) for alerts, events and limitations.

## Develop and verify

Use Node 24 with npm for the checks. In the same Python environment run

```sh
npm ci --ignore-scripts
python -m pip install -r requirements-dev.txt
python -m pip install --no-build-isolation .
python -m pip check
python -m playwright install chromium
npm run verify
```

On a clean Linux runner install Chromium with `python -m playwright install --with-deps chromium`. To use a compatible existing binary, set the optional process variable in [.env.example](.env.example). The locked PGlite dev dependency tests row-level security locally. TypeScript and Prettier are also pinned in the development lockfile. Install these tools before disconnecting. The static frontend build uses only Node built-ins.

| Command | Purpose |
| --- | --- |
| `npm run audit:data` | Verify six local IBM AML source files, endpoints and label coverage. |
| `npm run prepare:public` | Prepare five external benchmarks from pinned local public inputs. |
| `npm run prepare:synthetic` | Generate two teaching views and 30 labelled populations. |
| `npm run verify:data` | Reopen prepared files, validate integrity, labels and separation. Runs locally outside CI. |
| `npm run build:web` | Build Vercel static assets with RING_API_ORIGIN set. |
| `npm run test:platform` | Test static output in test-results and run the Supabase migration on embedded Postgres. |
| `npm start` | Start the same local Python service |
| `npm run format` / `npm run format:check` | Write or check Ruff and Prettier formatting |
| `npm run lint` | Ruff and JavaScript syntax |
| `npm run typecheck` | Strict mypy checks including the data audit, plus TypeScript checks for the browser and Supabase types |
| `npm test` | Python unit and API tests plus two aggregate EDA checks without raw inputs |
| `npm run build` | Package the service and web assets into a wheel under dist |
| `npm run test:browser` | Run Playwright on an ephemeral local port at 1440, 390 and 320 px |
| `npm run verify` | Run the full suite including the build and browser journey |

## Contribute

Start with [AGENTS.md](AGENTS.md) and [PROGRESS.md](PROGRESS.md). The [specification](SPEC.md), [architecture](ARCHITECTURE.md) and [design guide](DESIGN.md) describe the intended investigation journey and distinguish it from current capabilities. Keep each PR focused on one reviewable change.

[Quality](.github/workflows/ci.yml) runs on PRs to main and on main after merge. The run also tests the installed wheel from outside the checkout and retains the three synthetic screenshots in **workspace-screens** for seven days. Server-side branch protection is separate from the workflow. A maintainer can enforce it in GitHub under **Settings → Rules → Rulesets → New branch ruleset**. Target the default branch, require a pull request and the **verify** status check, block force pushes and deletions, and set enforcement to **Active**. Under **Settings → General → Pull Requests**, allow squash merging only. Require an approving review for shared contracts once an independent reviewer is available. See [live setup and dataset plan](DEPLOYMENT.md) for the required free deployment.

## Historical recipient replay

Run `npm run prepare:replay` from the source checkout with Python 3.12 dependencies active, then `npm start`. Open the wallet and investigator views in separate tabs under the same loopback address. Choose **Start historical replay** in either tab, then **Send payment** in the wallet. Each new replay archives the previous workspace in the dataset selector and creates an isolated payer. The amount and endpoints are editable.

The replay uses a two-hop extract of 11 settled transfers in the last 24 hours of relay-v1 train world 04. If the observed file is absent, the preparation script reproduces that one synthetic development world using the existing generator. It checks the snapshot fingerprint before extracting. No labels, locked evaluation files, or fitted model are needed. This is a candidate discovered from observed activity. It is neither a confirmed case nor an evaluation sample.

At default thresholds, the normal mock gives both accounts 10/100. The recipient appears in a time-ordered cycle and a corroborating converging group, so the payment requires at least verification (50/100). Approve the simulated verification to settle, or decline it. The critical mock demonstrates a hold. Changing the amount or an account label does not itself trigger this rule. The historical replay is local only and its data stays out of Git.

### Optional verification evidence

Use synthetic images or consenting adults only. Use a single local demo process with a private investigator key. Camera access requires localhost or HTTPS. The hosted workspace and unconfigured local sessions keep the no-photo payment confirmation.

```powershell
node scripts/capture-key.mjs
$env:RING_CAPTURE_CONFIG = (Resolve-Path .local/capture/public.json).Path
.\.venv\Scripts\python.exe -m ring_review
```

Run the generator once per key set. It refuses to overwrite files. Restrict the directory to the authorized operator. Only the public configuration belongs on the server. Keep `.local/capture/investigator.json` private and out of source control. Rotate by generating a new pair in a fresh private directory and restarting with its public file. Never send the key through chat, HTTP or the tunnel. For a shared demonstration keep the investigator on the trusted host. Disable proxy request and response recording, restrict access to attendees, and use synthetic frames over public tunnels.

Send a payment requiring verification. In the sender phone choose **Verify payment**. Choose **Confirm without photo** for the existing simulated confirmation. For the optional evidence workflow consent, open the camera, capture and review, then submit. Submission leaves the payment awaiting confirmation. A separate sender confirmation goes through the existing backend authorization and balance checks. This is a simulation without identity verification, recognition or matching.

For **Verification Evidence → View Capture**, select the private investigator JSON file in the authorized browser. Its private key stays in the browser. The server checks role, session, origin, CSRF and a separate random access token. The sender encrypts a 192 × 192 frame with Web Crypto AES-GCM and wraps the single-use key with RSA-OAEP. The payment ID, endpoints and amount are authenticated with the image. This demo does not authenticate the camera source.

Encrypted images stay in process memory for at most 15 minutes. Cancel after submission to remove the photo before confirmation. Declining, changing scenarios, starting another replay or stopping the process clears relevant images. End a session by switching scenarios or stopping the server. Closing a tab alone does not end a shared session. Previews clear when hidden and investigator views close after 30 seconds. Audit metadata remains with the local payment record. Only one demo process is supported. Do not use production customer images or enable body logging.

### Temporal network exposure

With the frozen P5-recent-six-v1 model, the prepared historical replay at default thresholds holds X → C at about 91.52/100. The held attempt provides contact evidence for subsequent review without transferring any funds. The account scores, ordered cycle and exposure rule are separate evidence. A score is a review priority, not a fraud probability.

With the normal mock and the prepared historical replay, send ₹300 from X to C and verify it. Select Account 06 as sender and X as recipient. Send another ₹300. The second payment requests verification because X interacted with C after the ordered 05 → 11 → C → 05 cycle closed. The dashboard shows the original contact status alongside the model scores. Account names play no part in scoring.

The server rebuilds exposure from the current book on graph reads and before each assessment. Both endpoint scores and the existing core checks remain independent. Direct exposure sets a verification floor. Otherwise the exposed endpoint score gets up to `bonus × strength` points, capped at the verification threshold. A higher existing score always wins. Exposure alone cannot trigger a hold. The saved assessment freezes the path, policy and decision.

Set `RING_EXPOSURE_POLICY` to a JSON object before startup to override these defaults.

```json
{"hops":2,"direction":"both","half_life_hours":12,"minimum":0.2,"attenuation":0.5,"settled":1.0,"verification_required":0.6,"held":0.35,"verify_direct":true,"bonus":15}
```

Direction is relative to the newly exposed account. Incoming follows the money and outgoing traces back to the payer. Zero hops disables propagation, with a hard maximum of three. Each successive contact must be later. Strength multiplies each status weight by its exponential age decay and each extra hop by attenuation. The shortest active path wins, with the strongest retained at equal distance. Only settled edges can carry exposure beyond one hop. Set a status weight to zero to ignore it. Pending, failed and declined attempts never propagate. Existing untimed attempts cannot establish active attempted contact. The replay clock anchors historical observations at the first live request. Live contacts age in UTC. The existing bounded NetworkX search supplies candidate cycles and reports truncation.

### Explore the live network

Use **New replay** to see the historical network before the next attempt. The graph draws up to 24 nodes and 60 links at once. Use the inspection menu to find an account outside the current view. **Expand neighbors** prioritizes its relationships. **Trace path** dims unrelated activity. **Isolate cycle** keeps the cycle and active attempt visible. **Fit** reframes the current view and **Reset** clears inspection filters.

The account symbol uses the assessment's account score and thresholds. An open circle means no score was supplied. Green arrows show assessed Allow payments that settled. Amber arrows show candidate cycles or settlements after additional verification. Unscored history stays gray unless identified as a candidate cycle. Dashed attempts use gray for pending, amber for verification required and red with a square for held. Only settled transfers have directional arrowheads. Held attempts have no moving particles. A circular badge marks a historical cycle. The dashboard honors reduced motion.

### Demonstrate the paired wallets

Open **Payment User** on a desktop and keep **Fraud Investigator** visible in a second window. The two phones share the same synthetic workspace. Change the sender or recipient and expand a recent activity row on either phone for its reference and assessment. On narrower displays the phones stack.

- In the empty dataset with the normal mock and default thresholds, send ₹300. The green payment reaches the receiver after settlement. Watch both balances and the receipt update together.
- Start a historical replay with the normal mock and send the suggested ₹300. The amber checkpoint waits for the sender to verify or decline. Check the historical evidence in the investigator window.
- Choose the critical mock in the investigator settings, then start a new replay and send again. A red lock stops the attempt and neither balance changes.

The amount and animation follow the individual request ID. Retrying an unchanged failed request reuses its ID. Reduced motion skips travel. The simulation uses no real payment rails.

### Present the investigation workspace

Open **Investigation** at #/investigate. The graph follows the latest payment until you select a transaction, inspect a graph element or highlight evidence. Use **Follow latest** to return to the live feed. Status markers use the selected assessment’s account scores. Thick amber arrows, soft amber nodes and ↻ identify candidate cycles independently of account risk. Gray arrows show historical transfers and dotted gray lines show shared connections.

The side panel keeps the current payment status separate from the original decision and its thresholds. It shows settlement time when available and otherwise labels the assessment snapshot cutoff. The cutoff is not the payment initiation time. Expand a cycle, path, shared observation or candidate group to trace evidence. **Isolate cycle** dims unrelated activity in place. Use the fullscreen control to fill the workspace with the graph and Escape to return. **Live transactions** and **Scenario and risk settings** are below the evidence.

## Integrating a trained model

See the [GraphSAGE handoff](ML_HANDOFF.md) for the snapshot schema, loader wiring, preprocessing, artifact configuration and evaluation checks.
