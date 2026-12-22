# Relay-v2 · offline experiment

[IBM first](../../reports/eda-v2/00-ibm-first.ipynb) · [Population](../../reports/eda-v2/01-population.ipynb) · [Shortcuts and paths](../../reports/eda-v2/02-shortcuts-and-paths.ipynb) · [Report](../../reports/eda-v2/README.md)

These notebooks run from the included aggregate JSON. Open the three files in order in Jupyter or run the execution step below. The notebooks contain standard PNG and plain text outputs. GitHub needs no kernel, widgets, external chart server or private data to display them.

Always review the IBM window first. The generator reads the saved IBM reference before generation and verification. Rebuild that reference with the benchmark command below whenever the source pack changes. Check repeat share, busiest-account concentration, degree and components using the same definitions. Test role coverage, leakage and missing evidence within Relay only. Never select a generator by held-out performance. The report renderer rejects a changed inventory or search count until the Markdown has been reviewed.

## Environment

From the root with Python 3.12 on Windows, using the repository's existing application environment separately for npm checks, run

```powershell
python -m venv .cache/eda-v2
$py = ".cache/eda-v2/Scripts/python.exe"
& $py -m pip install -r analysis/relay_v2/requirements.txt
& $py -m analysis.relay_v2.notebooks
& $py -m analysis.relay_v2.report
```

On Linux or macOS use Python 3.12 and .cache/eda-v2/bin/python. The optional local checks below need the datasets in [DATA.md](../../DATA.md). Stop on failed commands. The analysis runs offline. Notebook execution uses a local ipykernel.

## Rebuild from raw observations

First check the IBM/AMLSim public pack and reproduce the IBM reference. Keep the source files local. Run the generator with a separate profile for each successive experiment.

```powershell
.venv/Scripts/python.exe scripts/audit_ibm.py
.venv/Scripts/python.exe -m scripts.verify_datasets
& $py -m analysis.relay_v2.benchmark
& $py -m analysis.relay_v2.checks
& $py -m analysis.relay_v2.generate standard reserve
& $py -m analysis.relay_v2.generate pilot generate
& $py -m analysis.relay_v2.generate standard generate
& $py -m analysis.relay_v2.generate revision reserve
& $py -m analysis.relay_v2.generate revision-pilot generate
& $py -m analysis.relay_v2.generate revision generate
& $py -m analysis.relay_v2.generate revision verify
& $py -m analysis.relay_v2.compare
& $py -m analysis.relay_v2.notebooks
& $py -m analysis.relay_v2.report
```

The generator also offers small (five 500-account worlds) and large (120 worlds of 2,600) profiles for the original design. The standard pack uses 72 worlds of 1,800 accounts. The recommended revision uses 84 worlds of 2,000. Each pilot uses only development worlds. The eight-day observation spans and 35-day simulation spans are disjoint. Calendar dates are synthetic indices, with 38 days between successive cutoffs. They do not forecast economic conditions.

A profile reserves its split, seed list and dates in an ignored data/relay-v2*-design.json file. Back this file up with the pack. Re-running generate stages data and checks it against existing hashes without replacing the pack. Use verify to audit without regeneration. Exact replay requires the same private design and toolchain. A fresh checkout without private designs creates independent worlds, so review the release-specific narrative and tables before publishing new results. The checked-in aggregate notebooks remain reproducible without those files. Never replace a reserved evaluation split in response to its results.

## Files and audit boundary

Each observed/{split}/world-*.json is a strict Snapshot v1. Its only fields are schema version, source, cutoff, accounts, payments and associations. Sort ties by ID for presentation only. Use occurrence **and** availability for visibility. Count activity when the account sends, receives or exits during the last 24 hours. Context spans the previous seven days. Only observed records can enter graph search. Keep identifiers for joins alone.

Each parallel truth file contains roles, intervals, witnesses, visible witness IDs, optional exit ID, private customer types, legitimate cohorts, hidden and late postings, opening funding, closing balances and declined instruction counts. A no-exit episode ends at the last transfer. Every payer traverses a disjoint positive-length relay chain into the collector. An optional exit must follow all receipts. Core equals relays plus collector. Positive eligibility additionally requires observed current activity. Prior repetitions are context only. Settlement controls have similar paths and a higher probability of prior repetition. No source transaction label or AMLSim node flag is converted into group membership.

Only the private validator reconciles every split. It checks exact membership, witnesses, identities, visibility, time, positive amounts, balance conservation, schema and hashes. Experiment diagnostics read train truth only, after observed path search. The shift partition changes observation loss and delays, not the target. No labels, manifests or designs go to Git or the service.

## Calibration register

| Input | Setting and rationale | Evidence and confidence |
| --- | --- | --- |
| Retail routing | 0.635 merchant branch probability for eligible non-commercial, non-exit draws. August 2025 P2M volume 12,705.16 million divided by 20,008.31 million total. | [NPCI UPI ecosystem](https://www.npci.org.in/what-we-do/upi/upi-ecosystem-statistics), August 2025 table. External aggregate, moderate as a routing anchor. Other branches can also pay merchants. The simulated network is broader than UPI. |
| Small payments | Salary-type ticket parameter ₹200 before customer variation and routing. Check the resulting share below ₹200 separately. | [RBI statement](https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=52688), December 2021, historical UPI share of 50% below ₹200. Directional reference only, low confidence for a mixed ledger. |
| Repetition and hub concentration | Recalibrate counterparties after comparing the first eight IBM days. Revised loyalty Beta(6,1.25), popular primary merchant draw 36%, lower activity for a random 22% of accounts. | Estimated direction from both IBM AML v8 Small graphs. Exact parameter choices experimental, low external confidence. IBM is itself simulated. |
| Account mix and finances | Ten types, heterogeneous rates, balances and tickets in TYPES. Daily Poisson arrivals with local peaks, weekend multiplier, burst days, drifting intensity and changing relationships. Monthly salary and bill days. | Experimental assumptions, low external confidence. [IBM AML-Data](https://github.com/IBM-Labs/AML-Data) and [Altman et al., NeurIPS 2023](https://proceedings.neurips.cc/paper_files/paper/2023/file/5f38404edff6f3f642d6fa5892479c42-Paper-Datasets_and_Benchmarks.pdf) motivate simulating agents and economic interactions. No imported currency or customer records. |
| Rounding and observations | Step 1, 100 or 1,000 paise with probabilities 38%, 42%, 20%. Immediate reporting 43%, otherwise exponential minutes with occasional long delay. Feed missingness 2.2% or 8.5% under shift. Device and beneficiary draws 19% and 16% per eligible payment with jitter and expiry. | Shared rules address v1 artifacts. All values assumed, low external confidence. Payer reserves and received funds cap actual forwarding. |
| Episodes | Original density 0.85–1.15 groups per 100 accounts. Revision 0.55–0.80, approximating v1's 128/18,000. Two to five payers, one to three relays per chain, optional withdrawal with probability 79%. Revised relay depth weights 12:3:1 and daytime-weighted timing. | Controlled stress scenarios, low confidence outside this family. Neither world volume nor prevalence is a bank estimate. [AMLSim](https://github.com/IBM-Labs/AMLSim) supplies a separate node benchmark. |

The generator is the complete parameter specification. Any constant without an external reference above is an experimental assumption. This is a settled-payment ledger with funded accounts, no overdrafts, and external exits. There are no continuous outside deposits, credit facilities, dedicated reversals, validated seasonality or product-specific limits. Only the last eight days of settlement history are retained. The earlier warmup establishes opening positions. All supported profiles keep money in integer paise. Account funding enters at the start or at later account opening. Simultaneous postings are reconciled together.
