# Operator and developer guide

[Report](README.md) · [Architecture and API](architecture.md) · [Release review](readiness.md)

## Launch on the existing workstation

Open PowerShell. Use one worker per store. Keep the process on loopback. The local simulation represents one workspace shared by anyone with access to the machine. Use synthetic notes only.

```powershell
Set-Location 'D:\Graph Neural Network-Based Financial Fraud Ring Detection\fraud-ring'
$env:Path = "$PWD\.venv\Scripts;$env:Path"
python -m uvicorn ring_review.app:app --host 127.0.0.1 --port 8000
```

Open [the investigation desk](http://127.0.0.1:8000/review). The root remains the illustrative ledger. Judge access is the default. For an investigator session in another terminal, use the same working directory and the following command. It generates an ephemeral local key for the simulated actor and places it on the clipboard. This replaces clipboard contents. Paste into Investigator access, select Use key and clear the clipboard. The server verifies the key on each save. Never use a real password. Shut down with Ctrl+C.

```powershell
$env:RING_LOCAL_KEY = [Convert]::ToHexString([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
Set-Clipboard -Value $env:RING_LOCAL_KEY
.\.venv\Scripts\python.exe -m uvicorn ring_review.app:app --host 127.0.0.1 --port 8001
Remove-Item Env:RING_LOCAL_KEY
```

The second URL is [the investigator desk](http://127.0.0.1:8001/review). The key command uses PowerShell 7 with .NET 6 or later. Use one active inference job across both terminals. Each process has its own lock.

## Five-minute walkthrough

1. Choose World 038 for all three families. Select Saved model replay and Run detection. Confirm the cutoff, model identity and 86 strict proposals. Try Local model inference for a fresh reconstruction of the same scenario. A completed run is immutable.
2. Open a case by its abbreviated ID. Read the transfer ledger in UTC. Select a witness to trace its arrow. Select a core account to see incident transfers. Drag the canvas, zoom, reset or move the witness slider. Show links overlays up to five shared references. Expand generated associations for full IDs and validity.
3. Compare amounts, prior-day recurrence, conflicting evidence and missing information. Gross flow sums witnessed legs, including exits. Avoid interpreting it as loss. Scores are priorities. A shared device can have a legitimate explanation.
4. Select Distribution leads. These are single-core collector hypotheses. Passive recipients stay contextual. The separate queue has its own cost.
5. Open Model comparison. Apply a minimum score and read the new one-to-one matches. The fixed 25-review comparison and 150-account workload remain separate. Changing a display filter never refits a model.
6. Open a case, enter a synthetic reason and record an inconclusive, dismissed or escalated disposition. Reopen through Recent runs and Review history. Saved decisions retain the original evidence. After refresh the investigator key must be entered again.

## Environment and reproduction

The prepared workstation already has the two environments. For a fresh installation use Python 3.12, Node and PowerShell at the repository root. A source checkout alone lacks the private frozen models and approved replay files. Restore these from a trusted copy. Do not recreate training or evaluation.

```powershell
python -m venv .venv
$env:Path = "$PWD\.venv\Scripts;$env:Path"
python -m pip install -r requirements-dev.txt
npm.cmd ci
python -m venv .cache/eda-v2
$py = ".cache/eda-v2/Scripts/python.exe"
& $py -m pip install -r analysis/phase2/requirements.txt
$env:PYTHONPATH = "$PWD;$PWD/analysis/eda"
$env:OPENBLAS_NUM_THREADS = 1
$env:OMP_NUM_THREADS = 3
$env:RING_BROWSER_PATH = "C:/Program Files/Google/Chrome/Application/chrome.exe"
New-Item -ItemType Directory -Force data/phase6 | Out-Null
& $py -c "from analysis.phase6.score import verify; print(verify())"
& $py -m analysis.phase6.score build
& $py -m analysis.phase6.evaluate
& $py -m analysis.phase6.evidence
python -m analysis.phase6.acceptance
python -m analysis.phase6.journey
& $py -m analysis.phase6.publish --execute
& $py -m analysis.phase6.publish
npm.cmd run verify
```

Stop at any failure. Build overwrites derived Phase 6 scenario packages. Evaluation reads development outcomes only. The printed registry hash must match the reviewed constant in ring_review/investigate.py. A difference requires investigation. Do not change the pin to bypass an error. SQLite creates its tables on first access. The acceptance and browser scripts use temporary databases. Public notebooks need only the research environment and adjacent JSON. On a clean checkout browser and API exercises require the approved private packages.

## Recovery

- Missing scenarios indicate a missing package or digest failure. Restore the exact approved package. A health response alone does not establish readiness.
- A missing history, invalid artifact, failed worker, timeout or incomplete run can never create a completed case list. Inspect the installation locally. Retry as a new run. Replay is an explicit choice.
- Zero visible alerts means the current settings selected none. Clear filters before interpreting results. A collector lead and a strict alert are different units.
- For a rejected save, check the current run, actor and reason. Inspect history before retrying after connectivity loss. Do not reset the database.
- Back up the local SQLite database while stopped. Keep it private. Restore reviewed versions and validate digests before reopening historical work.
