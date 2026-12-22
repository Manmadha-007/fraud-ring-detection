# Phase 4 offline experiment

[Results](../../reports/phase4/README.md) · [HTML](../../reports/phase4/index.html)

Run from the repository root after reproducing [Phase 3 and its two follow-ups](../phase3/README.md). Use the same local environment. These steps replace derived Phase 4 outputs only. The input manifests must match the local frozen files. Run on trusted local artifacts only. Joblib deserialization executes trusted Python objects and local checksums detect drift without authenticating the publisher.

```powershell
$env:PYTHONPATH="$PWD;$PWD/analysis/eda"
$env:PYTHONUTF8=1
$env:OPENBLAS_NUM_THREADS=1
$env:OMP_NUM_THREADS=3
$py=".cache/eda-v2/Scripts/python.exe"
foreach ($step in "base","hybrid","evaluate","evidence","replay") {
    & $py -m "analysis.phase4.$step"
    if ($LASTEXITCODE) { throw $step }
}
& $py -m unittest analysis.phase4.checks analysis.phase3.context_checks analysis.phase3.settlement_checks analysis.phase3.checks analysis.phase2.checks analysis.phase1.checks analysis.discovery.checks
& $py -m analysis.phase4.publish --execute
& $py -m analysis.phase4.publish
$env:Path="$PWD\.venv\Scripts;$env:Path"
$env:RING_BROWSER_PATH="C:/Program Files/Google/Chrome/Application/chrome.exe"
npm.cmd run verify
```

Private data/phase4 contains six sets of refitted tree, reduced and candidate predictors and account and group head bundles including both calibration maps. The manifest stores versions, fold assignments, seed, parent references, graph hashes and node field order. The twelve GraphSAGE checkpoints remain in data/phase3 and data/phase3-context. Do not publish the private folders. columns.json contains input names and cuts.json stores training-only operating points for raw scores. The notebook figures use aggregate files only. The reviewed report records this run. Recheck its tables when reproducing on another environment.

```python
import gzip
import json
from analysis.phase3.common import SOURCE, allowed, read
from analysis.phase4.replay import models, predict

key = allowed(37)
with gzip.open(SOURCE / "history" / (key + ".gz")) as stream:
    history = json.load(stream)
bundle = models()
account, group, queue, traces = predict(bundle, read(SOURCE / "observed" / key), history)
```

Account arrays follow active snapshot order. Direct group arrays align with the returned strict witness sequences. The private queue uses the two largest unrounded raw logistic account scores and includes contributors and evidence. Use the separate hub evaluation for distribution. Replay assumes the development schema, a complete historical overlap, at least one strict proposal and the original one-world batch for percentile ranks. It rejects unsupported empty research batches. No hosted model, UI or release integration was added.
