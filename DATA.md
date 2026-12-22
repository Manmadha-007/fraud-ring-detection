# Financial data and provenance

## Audited public source

[IBM AML-Data](https://github.com/IBM-Labs/AML-Data) links to [IBM Transactions for Anti Money Laundering, version 8](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml/versions/8). IBM generated this public dataset with a simulator. It contains synthetic transfers and synthetic labels. It provides no evidence of performance on bank customers.

On 2026-12-22 the Kaggle version metadata identified CDLA-Sharing-1.0 for the data. The Apache license on the IBM code repository does not cover this dataset. Keep raw files local and review [the data terms](https://cdla.dev/sharing-1-0/) before redistributing any extract. No dataset files belong in source control, static assets, screenshots, CI artifacts or Supabase.

| Local file under data/ibm-aml-v8 | Bytes | Role |
| --- | ---: | --- |
| HI-Small_Trans.csv | 475,664,283 | Directed transaction events. The last field is private evaluation truth. |
| HI-Small_Patterns.txt | 323,844 | Labelled attempt blocks, available only to the evaluator. |

To reproduce, select these two uncompressed files from version 8 and put them in the ignored directory above. In the Python 3.12 environment run `npm run audit:data` or `python scripts/audit_ibm.py`. No cloud account, model or network is used during the audit. The [script](scripts/audit_ibm.py) pins the publisher-listed byte sizes and locally calculated SHA-256 digests. The digests identify the downloaded copies. They are not independent publisher signatures. Never replace the pins just to clear a failure. Document a changed source version and repeat the audit.

### Measured results

The scan found 5,078,345 transactions, 15 distinct currency names and 5,177 rows labelled positive. The pattern file contained 370 attempt blocks across eight categories. Matching all 11 fields with multiplicity linked all 3,209 pattern rows to positives. There were no duplicate positive rows. The other 1,968 positives lack a matching pattern row. These are file counts, not detection results.

- Treat unmatched positives as unknown for episode membership. Do not label their accounts benign. Report the coverage gap separately. Do not use this release for ring-level recall without a validated episode and role mapping.
- Keep the two Account columns distinct by position and preserve bank and account strings, including leading zeros. Keep payment and receiving currencies separate. Do not sum currencies, invent time zones or infer exact event order from minute ties.
- The source has no explicit device, availability-time or beneficiary-reference feed. Mark those feeds unavailable. Document any additional simulated observations as a separate derived source. Never treat a missing feed as a negative observation.
- Keep the raw label, pattern names, IDs and future rows out of inference. Split worlds and time windows before model development. A transaction comparator needs a specified transaction target and scoring rule. This file alone does not establish labels for the GraphSAGE core-membership objective.

## Other inputs

| Input | Status | Permitted use |
| --- | --- | --- |
| Relay and settlement | Hand-authored illustration today. F01 generator planned. | Synthetic INR, explicit UTC and availability, device links, hard negatives and exact replay tests. Exclude from performance estimates. |
| [IBM AMLSim](https://github.com/IBM-Labs/AMLSim/tree/7338a4bcb1af9bcfea2201ad7daccfe2a4d569ca) | Upstream revision identified. No simulation run yet. | Proposed independent synthetic development worlds. Record code revision, config, seed, output checksums, time step, units and role mapping. Validate account, alert and event joins before fitting. |

The hosted demonstration should use only reviewed, bounded synthetic snapshots. Keep F01 independent of the large benchmark. A future public source needs publisher, version, license, acquisition date, checksum, units, label definitions, coverage limits and a documented split before use. Never import private customer records.
