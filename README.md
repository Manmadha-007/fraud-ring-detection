# Threadturn · Financial fraud ring detection

Threadturn follows synthetic payments through a directed graph. An investigator can trace a suspected ring, inspect the transfers behind a score and compare the pattern with legitimate settlement activity.

[Hosted demo](https://fraud-ring-detection-umber.vercel.app/) · [Final evaluation](reports/phase5/README.md) · [Model cards](reports/phase5/model-cards.md) · [Architecture](ARCHITECTURE.md)

For passwordless access, choose **Sign in**, then **Continue as jury** and select a workspace. Duplicate the signed-in tab to share one temporary workspace between Payments and Investigation.

## Local wallet confirmation

Run `python -m ring_review` on loopback. In Payments, take a selfie with a consenting adult or use a simulated camera, check the approximate location and confirm or decline. The browser sends two acknowledgements only. This demonstration does not authenticate identity. Held payments cannot proceed. Set `RING_DEVICE_CHECK=0` before starting for the original offline walkthrough without device permissions. The separate encrypted capture configuration takes precedence. Hosted camera and location access remain disabled.

## Local jury preview with payment history

Run `npm run bundle` and `npm run prepare:replay` with the project environment active. For the optional camera step, configure `RING_CAPTURE_CONFIG` using the local capture instructions below. Start `python -m scripts.jury_preview` and open [Payments](http://127.0.0.1:8013/#/pay). Choose **Continue as jury** and **Payments**, duplicate the tab and switch the duplicate to Investigation. Each sign-in starts its own synthetic World 04 replay. A new replay keeps the previous scenario in the same session. Use synthetic frames or consenting adult testers only. The camera is optional. Submitting a photo still requires separate payment confirmation.

The preview binds to loopback and excludes production credentials. Email sign-in requires the real hosted configuration. Without private artifacts the preview labels mock scoring and the research queue may be unavailable. Hosted jury replay is opt-in with `RING_JURY_REPLAY=1` and a verified extract prepared at build time. Leave this unset for the original hosted behavior. Hosted photo capture remains disabled.

## Jury walkthrough

1. Open the landing page and trace the five transfers. This fixed example illustrates how a payment path closes.
2. Open **Payments** and **Investigation** in separate tabs with the same demo identity. Send a synthetic payment and inspect its assessment and ledger entries. Confirm a verification request if prompted.
3. Open **Ring queue**, select world 037 and inspect the evidence for a candidate. Compare the pattern with a legitimate settlement. The queue uses frozen research scenarios separate from the wallet ledger.
4. Use **Model comparison** to compare rankings. Jury sessions end on sign-out, after one hour, or when the API restarts. Use a provisioned account for saved work. Check the provider at [/v1/model](http://127.0.0.1:8000/v1/model) when running locally.

## Account evaluation

Open [Evaluation](https://fraud-ring-detection-umber.vercel.app/#/evaluation) as an investigator. The slider compares frozen recent GraphSAGE and local XGBoost at the same numerical cutoff. Their scales differ. This is a synthetic validation slice of Refined Relay-v3 worlds 037–039, independent of wallet actions and policy rules. The eligible population excludes passive distribution recipients and unsupported relay collectors. At 50, GraphSAGE finds 192 of 212 positives among 1,451 flags. Precision is undefined when there are no flags.

To reproduce the aggregate counts in a private analysis checkout, run `python -m analysis.phase7.account_metrics` with the original frozen validation outputs, checksum manifests, matching replay observations and truth, and pinned GraphSAGE bundle. Commit only the aggregate table in ring_review/account_metrics.json. No account IDs, per-account scores or labels are needed by the service.

## Model evidence

The notebooks contain executed results and use aggregate data beside each file. Start with the final account and ring comparisons. Training code and model definitions are linked separately.

| Question | Evidence |
| --- | --- |
| How are payments represented? | [Directed graph](reports/phase1/01-graph-construction.ipynb) |
| How strong is the tree baseline? | [XGBoost validation](reports/phase2/03-validation-and-calibration.ipynb) · [Training code](analysis/phase2/train.py) |
| What does the GNN learn? | [GraphSAGE training](reports/phase3/04-training.ipynb) · [Ablations](reports/phase3/05-ablations.ipynb) · [Encoder](analysis/phase3/sage.py) |
| Does payment history help? | [History and context](reports/phase3/context/11-history-and-context.ipynb) · [Hybrid ranking](reports/phase4/02-account.ipynb) |
| How well do the frozen models generalize? | [Accounts](reports/phase5/01-accounts.ipynb) · [Rings](reports/phase5/02-rings.ipynb) · [Distribution shift](reports/phase5/03-shift.ipynb) |

On independent synthetic worlds 049–060, account average precision was **0.2510 for profile GraphSAGE**, **0.2584 for device-free XGBoost** and **0.2733 for the weighted hybrid**. Legitimate settlements still produced many false alerts. These scores support human review and do not establish fraud or real-world performance.

## Run locally

Use Python 3.12 and Node 24. From PowerShell in the repository root, run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt -r requirements-graph.txt
npm ci
npm run prepare:replay
npm start
```

Open [Threadturn](http://127.0.0.1:8000/). The local CLI selects the installed GraphSAGE bundle when present. A public checkout without private artifacts uses labelled mock scores. For the prepared research workstation, use [Start-Demo.ps1](Start-Demo.ps1) with the [operator guide](reports/phase7/operations.md). Use `-Judge` for read-only review.

## Repository guide

- [Frontend](frontend) and [API](ring_review) implement the wallet, investigation tools and live events.
- [Research](analysis) and [reports](reports) contain model code and aggregate evaluation evidence. Numbered paths referenced by the frozen manifest must remain stable.
- [Data sources](DATA.md), [deployment](DEPLOYMENT.md) and [database migrations](supabase/migrations) describe setup and access boundaries. Keep private datasets, model weights and local ledgers outside Git.

## Verification

```powershell
python -m playwright install chromium
npm run verify
```

The suite checks formatting, lint, types, API behavior, packaging, database policies and desktop and phone journeys. Set `RING_BROWSER_PATH` to use an installed Chromium browser.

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
