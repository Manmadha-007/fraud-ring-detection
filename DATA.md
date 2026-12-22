# Financial datasets before training

> **Phase 7 · Local integration**
> Local scoring uses the frozen temporal folds. Development cases use 037–039 only. No new training, outcome access or split regeneration. See [source boundaries](reports/phase7/README.md).

All inputs are **synthetic**. Two external sources and a purpose-built INR generator serve distinct evaluation questions. We acquired and prepared data locally on 2026-12-22. No customer records, model fitting, benchmark predictions or cloud resources are involved. The live UI still shows an illustration.

## Which file to use

| Question | Observations below the ignored data directory | Private target or purpose |
| --- | --- | --- |
| Can the ledger replay a small case exactly? | `relay-v1/observed/teaching/{mixed,settlement-only}.json` | Teaching checks only. Never count these rows in reported results. |
| Can GraphSAGE rank active ring members and the temporal search recover episodes? | `relay-v1/observed/{train,validation,test}/world-*.json` | Matching paths under `relay-v1/truth/` contain planted core, relays, collector, payers, event IDs, intervals and legitimate cohorts. |
| Do account scores transfer to another simulator? | `public-v1/observed/20K_*/` | AMLSim node flags in `public-v1/truth/20K_*.csv`. The source lacks episode-level core roles. |
| How does a transaction method perform at two observed prevalence levels? | `public-v1/observed/{HI-Small,LI-Small}/` | Positive event row numbers in `public-v1/truth/{HI-Small,LI-Small}.csv`. All other rows have source transaction label zero. |

Each pack includes a manifest with aggregate counts and a SHA-256 inventory. These are administrative files. Only the observed records may enter the feature pipeline. Use opaque IDs to join and trace evidence, never as features. Keep sources namespaced. Do not concatenate benchmarks, assume independence between related variants, or train on evaluation labels.

## 1. IBM AML Transactions v8

[IBM AML-Data](https://github.com/IBM-Labs/AML-Data) identifies the [Kaggle dataset](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml/versions/8) as simulated. Version 8 metadata identified [CDLA-Sharing-1.0](https://cdla.dev/sharing-1-0/) for the data. The repository code license is separate. Review the data terms before sharing any extract.

| Subset | Bank/account pairs | Transactions | Labelled positive | Attempt blocks | Matched pattern rows | Other positives |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| HI-Small | 518,581 | 5,078,345 | 5,177 | 370 | 3,209 | 1,968 |
| LI-Small | 712,688 | 6,924,049 | 3,565 | 117 | 1,023 | 2,542 |

- Each source contains 15 currency names and eight attempt categories. All recorded pattern rows matched positive transactions on all 11 fields with multiplicity. No duplicate positive rows were found. The other positives have **unknown episode membership**. Neither file supplies complete ring membership. Do not label bystanders guilty or unassigned positives benign.
- The transaction files use inconsistent bank padding. For 58 HI and 52 LI bank keys, multiple spellings appear. The [audit](scripts/audit_ibm.py) strips leading zeros from numeric **bank** strings for lookup only and preserves account strings exactly. Bank plus account is unique after this mapping in both account tables. All transfer endpoints resolve. Treat this as a verified join convention, not identity resolution across institutions.
- `accounts.csv` has bank join keys and account strings only. `transfers.csv.gz` retains raw transaction bank codes and separate sender/receiver columns. Apply `bank_key` to the raw bank for joins. Within each file, `event_row` is the one-based data row after the header. This key links to the private positive row list. File order cannot resolve timestamp ties.
- No device, availability or explicit beneficiary feed is supplied. Keep these missing. Preserve currencies and original timestamps. Do not infer timezone, sum currencies or convert to INR without a reviewed policy. An account score needs a separately defined transaction scoring rule to use this benchmark.

## 2. Published IBM AMLSim samples

We used all three 20K archives from [IBM AMLSim revision 7338a4b](https://github.com/IBM-Labs/AMLSim/tree/7338a4bcb1af9bcfea2201ad7daccfe2a4d569ca/sample). The source repository carries Apache-2.0. We used its published simulation outputs directly. No Java simulation was run.

| Archive stem | Accounts | Positive node rows | Transfers |
| --- | ---: | ---: | ---: |
| 20K_cycle200 | 20,000 | 945 | 117,805 |
| 20K_fanin200 | 20,000 | 954 | 118,250 |
| 20K_fanin200cycle200 | 20,000 | 1,804 | 120,558 |

The mixed archive's metadata reports 1,803 positive nodes. We counted 1,804 flags in nodes.csv and retained the rows unchanged. Review that discrepancy before publishing comparisons. These variants reuse node numbers and initial balances. Do not split them across training and test as independent worlds. Their time column is a simulation step. The observed account file excludes `isFraud` and `fraudStep`. Transfer endpoints are checked against the node list. Never infer ring IDs from the archive names.

## 3. Generated relay and settlement v1

[Generator](scripts/prepare_synthetic.py) · [Observation schema](ring_review/scenarios/records.py) · [Independent verification](scripts/verify_datasets.py)

| Split | Worlds | Accounts | Payments including exits | Device and beneficiary observations | Positive episodes | Core accounts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Train | 18 | 18,000 | 100,352 | 31,670 | 128 | 503 |
| Validation | 6 | 6,000 | 30,344 | 9,951 | 44 | 166 |
| Test | 6 | 6,000 | 32,818 | 10,357 | 44 | 176 |
| Total | 30 | 30,000 | 163,514 | 51,978 | 216 | 845 |

The generator assigns roles before emitting payments. Every positive episode has two to four converging paths, sometimes with an extra relay, and a recorded exit. Contextual payers stay outside the core. For each active account at a cutoff, the intended positive target is membership in the union of that world's current episode cores. Noncore activity may look suspicious even when labelled benign. Repeated earlier paths provide history, not additional scored episodes.

The generator varies transfer timing, forwarding ratios, earlier settlements, device sharing and link quality. It includes suspicious groups without shared devices, legitimate shared terminals, household users, merchants, e-commerce, subscriptions, payroll, settlement and high-volume processors. Cohorts can overlap. Count distinct accounts. All payments use positive integer INR paise and UTC event and availability times.

**Limitations.** This is a controlled relay experiment. Its planted distribution, prevalence, device links and timestamps are modelling assumptions. The generator does not simulate complete balances or establish realism. Scores on this one family cannot establish performance on cycles, unrelated patterns or bank customers. The present test set has only 44 episodes. Report counts and uncertainty. Review shortcuts and hold out fresh worlds if model changes are guided by test results.

**Boundaries.** Seeds 17000–17029 correspond to 30 independent populations. Their cutoffs start on 10 January 2025 at 10:00 UTC and advance by ten days. Eight-day payment windows are disjoint. Fit preprocessing and weights on train only. Choose thresholds on validation. Keep test for the final comparison. Only integrity checks and aggregate inventories have been run.

**Teaching pair.** Seed 17, 15 January 2026 at 10:00 UTC. Mixed activity has 18 accounts, 43 payments and eight associations. Settlement only shares the benign subset and has 13 accounts, 33 payments and four associations. The 09:50 payment first available at 10:05 lives separately in `relay-v1/replay/late.json`. The two teaching views intentionally overlap each other and are excluded from model splits.

## Preparation flow

```mermaid
flowchart LR
    IBM["IBM AML v8 Small"] --> Public["Pinned public inputs"]
    Sim["AMLSim samples"] --> Public
    Public --> External["Separate transaction and account benchmarks"]
    Relay["Relay v1 generator"] --> Project["UTC cutoff projection"]
    Project --> Visible["Canonical observed records"]
    Relay --> Private["Private episode truth"]
    Visible --> Verify["Verify IDs, times, roles and checksums"]
    Private --> Verify
    External --> EDA["Offline aggregate analysis"]
    Verify --> EDA
```

Relay v1 requires at least two distinct payers and two distinct relays with disjoint roles. Each payer follows a separate, strictly ordered chain through one or more relays to the collector. The episode starts with the earliest receipt and ends with a single later collector exit. Each sender contributes exactly one unique witness. Disconnected, repeated and unknown witnesses fail validation. These rules apply to the planted v1 motif only.

Directly imported snapshots and projected snapshots use the same canonical ordering before hashing. Regeneration must retain v1 hashes. Observation times break ties only when strictly ordered.

## Training readiness gate

Keep v1 as a regression fixture. Before fitting, version a separate simulator with comparable rounding, timing, reporting delays and missing links across cohorts. Define separate truth rules for examples without exits. Re-run development EDA and measure what survives bounded search and consolidation, including legitimate hubs. Freeze eligibility, transforms, comparison methods and matching rules. Keep teaching examples out of estimates and obtain explicit approval before training.

## Reproduce locally

Use Python 3.12 with the repository environment from [README](README.md). The existing local files need no new downloads.

1. On a fresh machine, obtain the six original files from Kaggle version 8. Put `{HI,LI}-Small_{Trans.csv,accounts.csv,Patterns.txt}` in `data/ibm-aml-v8/`. Only these two sizes are in scope. Medium and Large are alternative scale variants.
2. Copy the three original .tgz archives from the pinned AMLSim sample directory and its repository LICENSE into `data/amlsim-7338a4b/`. Do not unpack them. [Preparation](scripts/prepare_public.py) reads only the listed CSV members.
3. Run the following from the repository root in the activated environment.

```sh
npm run audit:data
npm run prepare:public
npm run prepare:synthetic
npm run verify:data
```

The first two commands validate the public files using locally observed checksums. These are integrity pins, not independent publisher signatures. Synthetic preparation can run independently. Regeneration stages new files and checks the original output before accepting a repeat. Preserve old versions and choose a new version directory for intentional changes. Use the same Python and compression toolchain for byte-for-byte checks.

Keep raw files, generated populations, truth, seeds, logs and private manifests out of hosted assets, Git and Supabase. CI runs small generator tests without downloading source data. Future public sources need documented origin, version, license, units, labelling limitations and a split policy before use.
