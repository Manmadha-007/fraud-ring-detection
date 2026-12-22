# Offline Phase 5

[Results](../../reports/phase5/README.md) · [HTML](../../reports/phase5/index.html) · [Prospective policy](../../reports/phase5/protocol.md)

**Run completed and both reserved cohorts consumed.** Preserve data/phase5 locally. The source, earlier estimator bundles, predictions, raw traces and joined outcomes stay outside Git. An independent rerun would require fresh worlds. Never remove the access marker to repeat the original evaluation.

## Public notebook replay

Use the repository research environment from fraud-ring. The notebooks consume only the adjacent aggregate JSON. Execution regenerates the seven figures. Publication checks execution order, outputs, links and byte agreement with embedded figures.

```powershell
$env:PYTHONPATH="$PWD;$PWD/analysis/eda"
$env:OPENBLAS_NUM_THREADS=1
$env:OMP_NUM_THREADS=3
$py=".cache/eda-v2/Scripts/python.exe"
& $py -m analysis.phase5.publish --execute
& $py -m analysis.phase5.publish
```

## Private audit trail

- freeze.py dev reconstructed 037–048 from the Phase 4 models and earlier comparators. It checked all Phase 4 heads and stored Phase 2, device-free, profile and candidate scores within numerical tolerance. Existing graph controls and historical benchmarks remain unchanged.
- freeze.py seal verified each parent inventory and recorded the protocol, upstream code and source checksum identity before scoring 049–066. The second invocation verified full prediction equality in a fresh process. Predictions contain scores and orders. Cutoffs are referenced through the frozen parent manifests and historical report.
- outcomes.py dev verified development results. The open operation checked the inventory, development results, evaluator identity, both prediction manifests and file hashes, then exclusively created the access record before the outcome join. Local file locks and digests prevent accidental reuse in the normal workflow. They cannot attest to past machine-wide access or malicious changes.
- checks.py audits the saved files and packages the public inventory. Run `python -m unittest analysis.phase5.checks` in the research environment with the original private directory. The private aggregate replay mode `python -m analysis.phase5.outcomes replay` reads sealed copies and replaces test and shift summaries. Preserve the original outputs and verify hashes before any such recovery. No label access is needed for notebook publication.
- Versions are recorded in audit.json from the upstream bundle and interpreter. Only load trusted local joblib objects. The research code assumes a Windows process memory counter. It is unsuitable as a public upload or request handler.
