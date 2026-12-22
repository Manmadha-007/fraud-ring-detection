# Phase 3 · Business activity and longer payment history

**Decision — retain the previous benchmarks and defer hybrid training.** Extending the observation window helped temporal GraphSAGE recover six more episodes at 25 reviews per world. It lost two at ten reviews. The strongest previous candidate tree exposed fewer legitimate accounts. No new model improved on the prior device-free account tree for matched settlement discrimination or false positives at 45% recall.

[Executed notebook](11-history-and-context.ipynb) · [Previous settlement experiments](../settlement/README.md) · [Replay instructions](../../../analysis/phase3/README.md)

## What the project can observe

The frozen Refined Relay-v3 histories contain 30 days of posted payments with event and availability times, sender and recipient, amount, payment channel and currency. The model can measure repeated customer payments and disbursement patterns. It cannot establish merchant status, contractual purpose, invoice validity or payroll authorization. Those verified business records were unavailable. No simulated account type, cohort, hidden funding, declined event, withheld transaction or world identifier is supplied as a feature.

|Development sample|Visible 30-day payments|Already in eight-day graph|Active accounts|Strict proposals|
|---|---:|---:|---:|---:|
|36 training worlds|7,242,137|2,022,529|135,904|3,311|
|12 validation worlds|2,382,981|671,217|45,099|1,180|

All 9,625,118 visible payments were read once per history extraction. The 2,693,746 overlapping payments were reconciled by key, event minute, availability, endpoints and value. They were never appended to the snapshot. The history adds 6,931,372 earlier observations. Each event had to occur after opening or at opening and become available by the scoring cutoff. This is an as-of-cutoff assessment. It does not reconstruct what was available at every earlier minute.

The final 24 hours remain the decision window. Historical profiles use the preceding seven or 29 days, excluding the decision day. Current activity is compared with historical daily rates. Account profiles include prior active days, variability, exit frequency, weekly activity, change in value and volume, distinct clients and payees, concentration, repeat counterparties, channel mix, foreign currency share and counterparty reach. The weekly activity lag requires more than seven prior days and is zero for the short window. Group summaries include historical occurrence of directed witness pairs, simultaneous recurrence, tenure, weekly repetition, similar amounts, hub behavior and mean participant profiles. A missing history can resemble inactivity. New accounts have shorter exposure.

![Relationship evidence in both classes](evidence.png)

Among validation accounts, prior outgoing activity coverage rose from 94.28% to 96.09%. In 172 positive and 414 matched control proposals, the mean fraction of previously seen transfer legs rose from 56.46% to 77.78% for positives and from 62.30% to 81.28% for controls. History reveals established relationships in both populations. Under the refined generator, legitimate and fraudulent groups share recurrence and scheduling mechanisms. Historical familiarity alone is weak evidence of intent.

## Experiment design

The experiment reuses the same six training folds, worlds 001–036, followed by validation on 037–048. All candidates, witnesses, role masks and review budgets remain fixed. Test and shift labels stay sealed. No Phase 4 training took place.

- **Account trees** extend the optimized device-free tree with five feature sets. Short uses both blocks over seven prior days. History adds activity and witness recurrence over 29 prior days. Business adds 29-day payment behavior. Combined adds both. Continuity keeps only selected relationship recurrence and repeat-counterparty features. All use the prior depth-two, 200-tree preset.
- **Group trees** extend the previous full-context candidate classifier with the corresponding blocks using depth three and 60 rounds. Ambiguous proposals stay out of binary fitting and remain in ranking.
- **Profile GraphSAGE** appends 21 new node fields for every account, including inactive neighbors. The temporal transfer graph, one-day decay half-life, two-layer 128/64 architecture, ten-epoch cap, class-weighted loss and training folds are unchanged. Each fold fits normalization and weights on 24 worlds, monitors six and holds six out. The new versioned bundles validate feature order and shape. The comparison tests richer node information while keeping the eight-day message graph fixed.

For the account choice, training out-of-fold AP had to reach 95% of the device-free benchmark and total false positives at 45% recall could grow at most 5%. Among eligible challengers and the benchmark, minimize settlement flags and break ties by matched AUC. Continuity won with 3,013 settlement flags versus 3,131. The group rule required 97% of prior full-context recovery at both budgets, then minimized summed settlement exposure. The previous full-context classifier retained its place. These choices were made from training scores. The validation sample has been reused across Phase 3, so it cannot certify future performance.

## Account comparison

Average precision (AP) uses 961 eligible positives and 43,972 negatives. Matched ROC area compares these positives with 2,304 role-comparable legitimate participants. The broader settlement cohort contains 2,777 accounts. At 433 detections, the false-positive column counts all benign flags and the next column counts the settlement subset. The last column fixes total flags at 1,802 across all active accounts.

|Account model|AP|Matched AUC|FP at 433|Settlement FP|FP at 849|Detected at 1,802|
|---|---:|---:|---:|---:|---:|---:|
|Prior reduced tree|.3173|.5441|904|900|2,086|567|
|Prior device-free tree|.3226|.5542|846|842|2,111|580|
|Short profiles|.2991|.5401|928|927|2,059|570|
|History|.3066|.5331|952|951|2,023|571|
|Business|.3082|.5428|897|894|2,079|572|
|Combined|.3016|.5282|955|954|2,037|562|
|Continuity, training selection|.3140|.5414|941|938|2,044|564|
|Prior temporal GraphSAGE|.2502|.5201|1,092|963|4,244|486|
|Prior settlement-weighted GraphSAGE|.2460|.5203|1,077|937|4,400|488|
|Profile GraphSAGE|.2575|.5179|1,058|962|3,620|496|

![Account model comparison](discrimination.png)

The 29-day combined model raised AP by .0025 versus seven prior days but lowered matched AUC by .0119 and raised total false positives by 27 at 433 detections. The selected continuity model produced 96 more settlement flags than the device-free model on validation. The paired 95% interval for this increase was 8 to 206. Its matched AUC change ranged from −.0376 to +.0081. Broad settlement ROC area for the business model was .6153, falling to .5428 under comparable roles. The .600 matched target remains open.

![False positives across recall targets](tradeoff.png)

At 849 detections, or 88.35% eligible recall, the history tree saved 88 false positives relative to the device-free tree. The paired interval for the change was −183 to +5. This exploratory advantage is uncertain. Exact-yield comparisons use labels retrospectively with stable tie ordering. They cannot supply live thresholds.

Using cutoffs set on training scores to cap out-of-fold false positives at 2%, the previous device-free tree detected 414 eligible accounts with 785 false positives. Continuity detected 380 with 842 false positives. The business tree detected 398 with 808. At 150 account reviews per world the previous tree detected 516, continuity 503 and business 515. The training ceiling does not guarantee the same future error rate.

## Ring recovery and investigation workload

Each budget rematches the selected proposals one-to-one by family, time interval, shared transfer and membership. Account methods retain the mean of the two highest unrounded core scores. Direct group predictions are separate offline experiments. Exposure counts distinct legitimate core accounts within each world. The strict queue excludes single-core distribution proposals.

|Ranking|Hits at 10|Benign at 10|Hits at 25|Benign at 25|Settlement at 25|
|---|---:|---:|---:|---:|---:|
|Prior full-context group tree|37|374|89|1,005|998|
|Short group profiles|30|425|81|1,052|1,048|
|History group tree|32|414|80|1,050|1,045|
|Business group tree|34|406|81|1,054|1,045|
|Combined group tree|31|413|81|1,044|1,036|
|Continuity group tree|36|408|79|1,066|1,064|
|Prior device-free account ranking|36|430|81|1,042|1,030|
|Prior temporal GraphSAGE|34|467|84|1,094|1,083|
|Prior weighted GraphSAGE|32|486|84|1,078|1,065|
|Profile GraphSAGE|32|487|90|1,074|1,064|

![Recovery versus exposure](investigations.png)

Profile GraphSAGE reached the 90-group and 30% precision targets at 300 reviews. Its 61 relays and 29 cycles represent 39.30% of the 229 episodes. It missed 139 including all 45 distributions. The existing separate distribution queue was unchanged. Relative to prior temporal GraphSAGE, the paired change was six more recoveries (95% interval −4 to +17) and 20 fewer benign accounts (−73 to +25). Relative to the previous full-context candidate tree it gained one cycle (−12 to +13 recoveries) and exposed 69 additional legitimate accounts (−11 to +145). At ten reviews it lost five recoveries and exposed 113 more legitimate accounts versus that tree.

The intervals resample entire validation worlds in pairs, with 1,000 draws for account comparisons and 10,000 for queues. They condition on fixed fits and do not adjust for multiple comparisons, repeated validation or selection uncertainty. The graph improvement at one budget is promising but cannot support a release change.

## Decision and evidence needed next

Keep the prior account and group comparators and retain profile GraphSAGE as an experimental model. The business proxies provide no reliable basis for exempting an account or escalating an alert. Before hybrid training, obtain independently verified, time-stamped records of legitimate activity such as payment mandates, invoice reconciliation or merchant settlement agreements. Evaluate their coverage, missingness and availability at decision time on an independent approved sample. The current synthetic results provide no claim of bank performance.

[Coverage](coverage.json) · [Matched diagnostics](diagnostics.json) · [Account metrics](accounts.json) · [Intervals](intervals.json) · [All queue and candidate comparisons](groups.json)
