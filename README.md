# Financial fraud ring detection

Trace small payments through intermediary accounts, inspect shared devices and beneficiaries, and review the transfers behind a suspected fraud ring.

**Release goal** · A trained GraphSAGE graph neural network (GNN) ranks suspected rings on a free live service and in an offline fallback. Temporal search supplies candidate groups and traceable transfers. The release requires both stages and a comparison against simpler methods.

**Free hosting** · [Deployment guide](DEPLOYMENT.md) for Vercel Hobby, Render Free and Supabase Free. Keep the repository root as the project directory.

**Current build** · A read-only workspace checks its connection and lets you follow an illustrated path in a diagram and a ledger. Detection, evaluation and case decisions are planned. All examples are synthetic. Do not use customer data.

Follow the [end-to-end roadmap](ROADMAP.md) for the build order, a worked fraud-ring example and the four-minute judge walkthrough.

## Data and environments

[Data provenance and audit](DATA.md) documents the public IBM AML v8 HI-Small files verified locally. They are synthetic and separate from the illustrated UI. The application and CI do not require the dataset.

| Mode | Dependencies | Access |
| --- | --- | --- |
| Regular local use | Python and requirements.txt | Loopback UI and health check. No cloud account. |
| Development and CI | requirements-dev.txt includes runtime pins. Node 24 and Chromium add build and browser checks. | Local tests with simulated provider responses and embedded Postgres. |
| Live demo | Vercel static output, Render API with runtime pins and Supabase Free | Health is public. The configured session endpoint validates existing bearer tokens. Sign-in UI and case storage remain pending. |

## Run the workspace

Use Python 3.12 and a modern browser. From a fresh checkout on Windows, run these commands in PowerShell. The PATH change applies to this terminal only.

```powershell
py -3.12 -m venv .venv
$env:Path = "$PWD\.venv\Scripts;$env:Path"
python -m pip install -r requirements.txt
python -m ring_review
```

On Linux or macOS use `python3.12 -m venv .venv` and `source .venv/bin/activate` for the first two commands. Run the remaining commands from this directory.

Open [the local workspace](http://127.0.0.1:8000/). Check for **Connected**, then expand **Follow the four transfers**. Stop the service with Ctrl+C. A missing connection can be retried after restarting the service. If port 8000 is occupied, close your own previous instance first. Keep the server on loopback.

Install dependencies while online. After installation this demo needs no network, account, database, GPU, secrets or Node process. No .env file is required.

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
| `npm run audit:data` | Check the two local IBM files and report label coverage. Separate from CI. |
| `npm run build:web` | Build Vercel static assets with RING_API_ORIGIN set. |
| `npm run test:platform` | Test static output in test-results and run the Supabase migration on embedded Postgres. |
| `npm start` | Start the same local Python service |
| `npm run format` / `npm run format:check` | Write or check Ruff and Prettier formatting |
| `npm run lint` | Ruff and JavaScript syntax |
| `npm run typecheck` | Strict mypy checks including the data audit, plus TypeScript checks for the browser and Supabase types |
| `npm test` | Python unit and API tests |
| `npm run build` | Package the service and web assets into a wheel under dist |
| `npm run test:browser` | Run Playwright on an ephemeral local port at 1440, 390 and 320 px |
| `npm run verify` | Run the full suite including the build and browser journey |

## Contribute

Start with [AGENTS.md](AGENTS.md) and [PROGRESS.md](PROGRESS.md). The [specification](SPEC.md), [architecture](ARCHITECTURE.md) and [design guide](DESIGN.md) describe the intended investigation journey and distinguish it from current capabilities. Keep each PR focused on one reviewable change.

[Quality](.github/workflows/ci.yml) runs on PRs to main and on main after merge. The run also tests the installed wheel from outside the checkout and retains the three synthetic screenshots in **workspace-screens** for seven days. Server-side branch protection is separate from the workflow. A maintainer can enforce it in GitHub under **Settings → Rules → Rulesets → New branch ruleset**. Target the default branch, require a pull request and the **verify** status check, block force pushes and deletions, and set enforcement to **Active**. Under **Settings → General → Pull Requests**, allow squash merging only. Require an approving review for shared contracts once an independent reviewer is available. See [live setup and dataset plan](DEPLOYMENT.md) for the required free deployment.
