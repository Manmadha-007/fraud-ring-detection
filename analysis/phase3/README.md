# GraphSAGE offline replay

[Validation report](../../reports/phase3/README.md) · [Versions](../../reports/phase3/environment.json)

Use the existing Account baselines analysis environment and the frozen Refined Relay-v3, Graph construction and Account baselines private artifacts. From the project root in PowerShell, run the following to reproduce the authorized experiments. The commands replace derived GraphSAGE outputs. Keep a copy of an earlier experiment if needed. No dataset generation, deployment, external service or reserved label access is required.

```powershell
$env:PYTHONPATH="$PWD;$PWD/analysis/eda"
$env:PYTHONUTF8=1
$env:OPENBLAS_NUM_THREADS=1
$env:OMP_NUM_THREADS=3
$env:MKL_NUM_THREADS=1
$py=".cache/eda-v2/Scripts/python.exe"
foreach ($step in "audit","prepare","learn","heads","optimize","workload","evaluate","uncertainty","diagnose","robustness","replay","package","tables") {
    & $py -m "analysis.phase3.$step"
    if ($LASTEXITCODE) { throw $step }
}
& $py -m unittest analysis.phase3.checks analysis.phase2.checks analysis.phase1.checks analysis.discovery.checks
& $py -m analysis.phase3.publish --execute
& $py -m analysis.phase3.publish
$env:Path="$PWD\.venv\Scripts;$env:Path"
$env:RING_BROWSER_PATH="C:/Program Files/Google/Chrome/Application/chrome.exe"
npm.cmd run verify
```

The notebook step uses a local Python 3 kernel. Reports use only aggregate JSON. Rendered figure bytes and execution counts are checked against notebook outputs. The narrative records this specific run. Review it against newly measured timings and metrics before reissuing. CPU kernels, package versions and concurrent work can affect timing or floating point results.

## Private model layout

Keep data/phase3 outside Git and hosting. manifest.json records SHA-256 checksums, feature order, releases, model versions, calibration and thresholds. Each models subdirectory holds six fold bundles and a manifest with fit, stop and held worlds. Each bundle stores exact fitted normalization, architecture tag, inputs and weights. The long mode changes the training budget only. heads contains candidate classifiers and fold-specific group heads. account.joblib is the 55-column motif tree, candidate.joblib the tuned challenger and heads/candidate_xgb.joblib the original candidate tree. Scores, identities, traces and targets remain private. Only load trusted local joblib files. Checksums detect drift and do not authenticate an untrusted publisher.

## Observed-only use

Use the existing snapshot schema. The replay functions validate the observed graph before extracting candidate features. This example reads only a development observation and local model files.

```python
from analysis.phase3.common import SOURCE, allowed, read
from analysis.phase3.replay import bundles, predict, motif, candidate_scores

snapshot = read(SOURCE / "observed" / allowed(37))
probabilities, queue = predict(snapshot, bundles("directed"))
tree_scores, tree_queue = motif(snapshot)
experimental_candidates = candidate_scores(snapshot)
```

The arrays contain raw scores in snapshot account order, including isolates. Restrict account review to last-day active rows. Each standard queue entry keeps two unrounded contributors plus evidence. Use the separate candidate API only for research. The serialized logistic calibration maps logit scores clipped to [0.000001, 0.999999] through the stored intercept and slope. The F1 thresholds apply to raw predictions. A queue score is a prioritization signal and cannot establish guilt.

The runtime application, release ranking, reserved assessments and Hybrid models have no dependency on this directory.

## Settlement follow-up

See the [comparison](../../reports/phase3/settlement/README.md) and [executed follow-up notebook](../../reports/phase3/settlement/10-settlement.ipynb). Run after the base experiment with the environment above. The new models and score files live in the ignored data/phase3-settlement directory. The base private manifest and its files must match. The follow-up uses the same training and validation worlds.

```powershell
foreach ($step in "graph","fit","eval","stress","audit","queues","replay") {
    & $py -m "analysis.phase3.settlement_$step"
    if ($LASTEXITCODE) { throw $step }
}
& $py -m unittest analysis.phase3.settlement_checks analysis.phase3.checks analysis.phase2.checks analysis.phase1.checks analysis.discovery.checks
& $py -m analysis.phase3.publish --settlement --execute
& $py -m analysis.phase3.publish --settlement
```

For local observed replay use `analysis.phase3.settlement_replay.predict(snapshot, variant="limited", rate=.02)`. The alternative `variant="no_device"` uses the subsequent device-free fit. Choose .01, .02 or .03 as the training false-positive ceiling for diagnostics. Outputs are raw scores in snapshot order, active alert flags, and the unchanged top-two ranking with witnesses. The offline threshold does not change the application. Only load trusted models. The private manifest records checksums, seed and folds. spec.json and stress_policy.json record feature order and policy thresholds. The device-free model uses the same account tree parameters as the reduced fit. The follow-up report is a reviewed record of this run. Check measured values before using it for other runs.

## GraphSAGE history and business activity

[Report](../../reports/phase3/context/README.md) · [Executed notebook](../../reports/phase3/context/11-history-and-context.ipynb)

Run after the base and settlement experiments using the same PowerShell environment. The commands reuse the on-disk Refined Relay-v3 histories, observed graphs and private GraphSAGE artifacts. They write separate derived files in data/phase3-context and aggregates in reports/phase3/context. No generation or external services are required.

```powershell
foreach ($step in "features","nodes","fit","graph","eval","diagnostics","replay") {
    & $py -m "analysis.phase3.context_$step"
    if ($LASTEXITCODE) { throw $step }
}
& $py -m unittest analysis.phase3.context_checks analysis.phase3.settlement_checks analysis.phase3.checks analysis.phase2.checks analysis.phase1.checks analysis.discovery.checks
& $py -m analysis.phase3.publish --context --execute
& $py -m analysis.phase3.publish --context
```

The private manifest inventories files and references both prior experiments. schema.json records model columns and windows. selection.json records training-only decisions. The recent subdirectory stores six version-two GraphSAGE checkpoints. Keep joblib files local and only load trusted artifacts.

For observed replay call `analysis.phase3.context_replay.predict(snapshot, history, model="combined")` with a snapshot dictionary and that world's decompressed visible history rows. The model argument selects the matching account and group experiment. Outputs contain active account scores, strict candidate scores, profile GraphSAGE scores and alignment keys. This evaluator expects the refined development schema with candidates and full overlap. Missing history is an error. No live fallback or release endpoint was added.

The four notebook cells use aggregate JSON. The Markdown report is a reviewed record of this run. Check its claims against the outputs before using it with another release.
