# Reproduction and experiment contract

[Validation report](../../reports/phase2/README.md) · [Graph construction contract](../phase1/README.md) · [Matching](../discovery/README.md)

## Run locally

From the repository root, use the Graph construction Python 3.12 environment and install the extra dependencies. The original run used 16 logical CPUs, about 2.6 GiB available RAM at startup, three estimator workers and single-threaded BLAS. Keep data/phase2 private. Replay in a clean checkout or archive that directory before retraining to preserve the existing models and timings. Stop on a failed command. Do not run an unknown joblib artifact.

```powershell
$py = ".cache/eda-v2/Scripts/python.exe"
uv pip install --python $py -r analysis/phase2/requirements.txt
$env:OPENBLAS_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
$env:OMP_NUM_THREADS="3"
$env:PYTHONPATH="$PWD;$PWD/analysis/eda"
& $py -m analysis.phase2.inputs
& $py -m analysis.phase2.train
& $py -m analysis.phase2.metrics
& $py -m analysis.phase2.rings
& $py -m analysis.phase2.transfer --prepare
& $py -m analysis.phase2.transfer
& $py -m analysis.phase2.explain --ablate
& $py -m analysis.phase2.explain
& $py -m analysis.phase2.diagnostics
& $py -m analysis.phase2.release
& $py -m unittest analysis.phase2.checks analysis.phase1.checks analysis.discovery.checks
& $py -m analysis.phase2.publish --execute
& $py -m analysis.phase2.publish
```

The last two commands can replay the public notebooks and embedded HTML with the aggregate files in this repository, including reports/phase1/summary.json. Review narrative conclusions after any change. Run npm run verify in the application environment. Publication here means local report rendering. No external publication occurs.

## Pipeline

- [Inputs](inputs.py) verifies graph and supervision inventories, the observed source digests, world boundaries, counts, and role masks. Reserved worlds contribute only input integrity checks. The private truth reader accepts worlds 001–048. Earlier releases use only their own training populations.
- [Training](train.py) uses seed 4627. Split 001–036 into contiguous six-world blocks. Each fold has two worlds from each cyclic prevalence band. All IDs for a world stay together. Masks filter loss only. Score every active account, then evaluate separately under original and conservative policies.
- [Metrics](metrics.py) calculates AP as the recall-weighted sum of precisions, and PR area by trapezoidal interpolation. Select one preset per family by highest mean fold AP before comparing their validation AP. Choose operating cutoffs on pooled cross-fitted scores. Sigmoid calibration uses logistic regression on the raw score, and isotonic clips outside the fitted range. Only the validation set evaluates these mappings. Calibration is separate from raw-score ranking.
- [Group review](rings.py) uses observed proposals, deterministic trace ties, equal budgets and the original one-to-one matcher. Discovery order is the original deterministic output order. The formula runs on relays only. For two or more routes P is one. T counts relay forwards within 15 minutes. D uses the second strongest per-account quality on each shared provider-scoped device with the documented popularity adjustment. V uses total relay receipt and forwarding amounts. B counts the four previous days containing every directed witness pair, a proxy for recurring structure. It does not check the full historical timing pattern. This explicit implementation of the open historical comparison uses the same witnesses for all methods.
- [Transfer](transfer.py) builds identical features separately on revised v2 and original v3 training worlds. [Diagnostics](diagnostics.py) profiles the high-score tail using outer-fold base logistic scores. That descriptive tail differs from the actual C=0.2 miner within each fit. [Explanations](explain.py) runs three seeded column shuffles, TreeSHAP and block removal. [Release](release.py) records private hashes and exports the comparison tables.

## Frozen search space

Every fixed candidate has six out-of-fold fits and one final refit. Local and extended views receive identical budgets. The dummy is view-independent. Each supervised family has two unweighted choices plus weighted and mined variants of the base. No random transaction split, negative downsampling, SMOTE or validation resampling for training is used.

| Family | Base | Alternate |
|---|---|---|
| Logistic | StandardScaler and L2, C 0.1 | Same with C 2 |
| Forest | 36 trees, depth 9, leaf 18 | 56 trees, depth 14, leaf 6 |
| XGBoost | Depth 4, rate 0.13, row 0.95, column 1, lambda 2 | Depth 6, rate 0.08, row 0.8, column 0.82, lambda 5 |
| Isolation | 48 trees, 256 samples | 72 trees, 1,024 samples |

Boosting uses histogram trees. Each fit reserves the first of five inner world blocks for unweighted AUCPR early stopping, up to 150 rounds with patience 12. Refit at the selected length on the full fitting partition. Weighting and mining reuse this unweighted stopping rule for comparability. Weighted fits multiply each positive by the fitting partition's negative-to-positive ratio. Hard fits also triple weights for negatives at or above their 95th score percentile. Scores come from a separate standardized logistic model trained on the other two of three inner world blocks. Calibration and threshold decisions never feed back into raw out-of-fold outputs.

## Private join contract

The ignored data/phase2/manifest.json records version phase2-r1, package versions, feature order, fold IDs, seeds, hashes and model keys. Each local_oof.npz and extended_oof.npz contains account, world, fold and one column per fixed configuration. Join by world and account. Folds are zero-based. Each column covers all 135,904 active rows once, including the 135,317 eligible training rows. Corresponding validation files have fold −1. The separate oof_targets.npz and validation_targets.npz contain original y and eligible in identical order. Verify hashes and rerun the alignment checks before use. Keep IDs, targets, eligibility and fold out of predictors. Isolation columns are negated score_samples, with larger values indicating greater anomaly.

Use fixed raw columns for future stacking. A post-selection winner column has selection bias if evaluated on the same folds that chose it. Nest any future base-model choice, calibration, threshold search and meta-model assessment inside new outer training folds. Preserve the independent test for a locked comparison. Serialized classifiers, calibrators, private arrays and per-world artifacts must stay outside Git and deployment.
