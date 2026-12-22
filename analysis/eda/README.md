# Reproduce the training-readiness report

[Read the findings](../../reports/eda/README.md) or open [the standalone HTML](../../reports/eda/index.html) locally. The HTML includes expandable tables and embedded charts. These files contain aggregates only. This is a local analysis of IBM AML v8 Small, the three pinned AMLSim samples and Relay v1. No application, model or network service is started.

## Check the published aggregates

Run `python analysis/eda/checks.py AggregateChecks` from the repository root with Python 3.12 alone. This checks the inventory, split boundaries and training totals during `npm test` and CI. The complete four-test suite below also needs NumPy and SciPy. Confirm the selected interpreter with `python -c "import sys; print(sys.executable)"` before installing analysis dependencies.

## Run from the repository root

Follow [DATA.md](../../DATA.md) to prepare the local files. In the development environment run `npm run audit:data` and `npm run verify:data` first. The integrity checks validate labels and file separation. The EDA scripts also verify pack checksums. The full IBM scan builds sparse graphs and sorts millions of records. Run it on a workstation.

Use a separate Python 3.12 environment for the analytics dependencies. In PowerShell run

```powershell
python -m venv .cache/eda-venv
$eda = ".cache/eda-venv/Scripts/python.exe"
& $eda -m pip install -r analysis/eda/requirements.txt
& $eda analysis/eda/public.py
& $eda analysis/eda/relay.py
& $eda analysis/eda/checks.py
& $eda analysis/eda/figures.py
& $eda analysis/eda/report.py
```

On Linux and macOS use `python3.12 -m venv .cache/eda-venv` and replace `& $eda` with `.cache/eda-venv/bin/python`. Stop on any failed command. Regeneration replaces tracked aggregates, figures and HTML in `reports/eda/`. Check `git status --short` before starting and use a separate clean worktree if that directory contains work in progress. The four checks read existing aggregates and can run without the raw packs. The public scan additionally reads the two original IBM pattern files. Do not add source files, raw records or private labels to this directory.

## What each step measures

- [public.py](public.py) scans the public benchmarks, saves the two IBM summaries and their account overlap, and compares the AMLSim variants.
- [relay.py](relay.py) profiles all 32 snapshots. It reads episode truth for training and teaching only. It enumerates candidate paths from the observed ledger before checking coverage. Validation and test receive descriptive and structural checks only.
- [checks.py](checks.py) tests graph and path calculations on small examples and reconciles release-specific totals. It checks the split boundary in saved outputs. It does not repeat the source scans or verify dataset checksums.
- [figures.py](figures.py) redraws the three figures. [report.py](report.py) combines the reviewed Markdown narrative with those images and aggregate tables. The narrative and release-specific checks require review when the input version changes.

No thresholds, feature transformations or model parameters are fitted. These dependencies stay outside the application and CI.
