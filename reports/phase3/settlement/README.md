# Phase 3 follow-up · Legitimate settlements and false positives

**Keep Phase 4 on hold.** At 433 eligible fraud accounts detected, removing several candidate features reduced legitimate settlement flags from 1,018 to 900. An exploratory version that also excluded device features brought them down to 842. At 849 detections the two models lost the advantage. Neither achieved the .600 matched-settlement ROC area target.

[Executed notebook](10-settlement.ipynb) · [Previous comparison](../README.md) · [Reproduction](../../../analysis/phase3/README.md)

## Comparison design

This is a follow-up on the same synthetic validation sample. It cannot provide independent confirmation. The audit verified the previous private artifact inventory. No earlier fitted files or datasets were replaced. Six whole-world folds cover worlds 001–036. Worlds 037–048 supply validation. No locked test or shift labels were accessed. No model uses world ID, control membership, matched role or eligibility as a feature.

All 45,099 active accounts receive scores. Eligible metrics use 961 positives and 43,972 negatives. Legitimate settlements include 2,777 accounts. The narrower comparison uses 2,304 legitimate participants subject to the same role eligibility rules. Other negatives remain in overall false positives. Controls are used only for training weights and evaluation.

Five account XGBoost variations tested prior counterparties, reverse and repeated transfers, similar historic amounts, hub participation, reference coverage and quality, along with reweighting and regularization. The new full context adds 17 fields to the previous 55. The reduced model keeps 25 account columns, three family counts, structural features, hub participation and five device fields. Its device-free ablation removes those five fields. The account trees use depth two and 200 rounds except for the shallow comparison. The weighted temporal GraphSAGE keeps the Phase 3 recency architecture, seeds, 24/6/6 split, ten-epoch limit and training-only checkpoint selection. It triples the loss on role-comparable negatives. No stacking was trained.

The account selection rule retained at least 95% of previous out-of-fold average precision and required at most 105% of its false positives at 45% recall. Among the qualifying models, it minimized settlement flags, breaking ties by matched AUC. This selected the reduced tree. The device-free retraining came later, after examining validation. On training folds its matched AUC was .5097 versus .5171 for the selected model. Treat the later result as exploratory.

## Does the model distinguish legitimate activity?

|Account model|Average precision|Role-matched ROC area|False positives at 433 detections|Settlement subset|
|---|---:|---:|---:|---:|
|Phase 2 XGBoost|.2331|.5099|1,400|1,027|
|Prior Phase 3 motif tree|.2955|.5176|1,023|1,018|
|Temporal GraphSAGE|.2502|.5201|1,092|963|
|Weighted temporal GraphSAGE|.2460|.5203|1,077|937|
|Full context|.2913|.5059|1,036|1,033|
|1.5× matched loss|.2967|.5203|997|993|
|3× matched loss|.2981|.5267|987|981|
|Shallow full context|.3047|.5297|932|931|
|Reduced tree, training choice|.3173|.5441|904|900|
|Device-free tree, exploratory|.3226|.5542|846|842|

![Discrimination and average precision](separation.png)

The device-free tree reaches .6245 against the broader settlement population. Matching the roles lowers that to .5542. Matching both incoming and outgoing event counts within each world gives .5533 across 23,396 pairs, versus .4994 previously. The mean of the twelve individual matched areas is .5553, ranging from .3714 to .6914. The signal is unstable and weak in several worlds.

Removing device fields at inference from the reduced tree gave .5530 matched AUC. Retraining without them avoided a dependency on the feed. Device overlap can occur in households and shared infrastructure. In the refined generator the same family, cadence and delay mechanisms produce both kinds of coordination. More weight on matched negatives alone added little signal.

## How many innocent accounts enter review?

The following exact-yield comparisons rank accounts until the same number of eligible positives is reached. Stable ordering resolves ties. These are retrospective diagnostics that use labels. They cannot be deployed as thresholds.

|Eligible detections|Prior total FP / settlement|Reduced tree|Device-free tree|
|---|---:|---:|---:|
|429 of 961|1,020 / 1,015|900 / 896|832 / 828|
|433 of 961|1,023 / 1,018|904 / 900|846 / 842|
|849 of 961|2,072 / 1,964|2,086 / 1,962|2,111 / 1,975|

![Change at matched recall](cost.png)

At about 45% recall the exploratory model saves 177 false positives, including 176 legitimate settlement flags. False positives outside settlement fall from five to four. At 88.35% recall it produces 39 more false positives. This matters if investigators value broad recovery more than queue size.

At **1,802 total flags** the prior tree detects 546 eligible positives and flags 1,256 benign accounts. The reduced tree detects 567 with 1,235 benign. The device-free model detects 580 with 1,222 benign. Its eligible hits are 407 relays, 149 cycles and 24 distributors versus 393, 130 and 23 previously. At a separate **150 accounts per world** the device-free model detects 516 versus 471 and reduces settlement flags from 1,315 to 1,266. The benefit varies by world.

### Operating points without validation threshold fitting

Each model used its own out-of-fold negative score distribution to cap training FPR at 1%, 2% or 3%. The first disallowed score and ties are excluded. With the 2% training ceiling the validation results are as follows.

|Model|Detected|Total FP|Settlement FP|Validation FPR|
|---|---:|---:|---:|---:|
|Prior motif tree|321|794|791|1.81%|
|Reduced tree|406|855|852|1.94%|
|Device-free tree|414|785|781|1.79%|

The device-free cutoff is approximately .287502 on its raw score. Use the stored full-precision threshold for replay. Precision is 34.53%, recall 43.08%, and 781 of 785 false positives are legitimate settlements. The 2% setting is an illustrative workload comparison. No business cost or production threshold was approved. The training cap cannot guarantee future FPR.

![Training-derived policies and local workload](capacity.png)

## Group recovery

The frozen strict queue still requires two core accounts and uses the mean of the two highest unrounded scores for account methods. Separate candidate models use direct scores. The group experiment retrained the original preset, verified its validation predictions and tested six alternatives. Each review budget rematches proposals one-to-one against all 229 episodes. The distribution hub lane remains separate.

The group selection rule retained at least 97% of prior out-of-fold recovery at each budget and minimized the sum of settlement exposure over both budgets. The reduced candidate tree won on training worlds. It recovered only 81 on validation against the prior 85. The strongest observed alternative at 25 was the full-context candidate tree. It lost one recovery at ten reviews.

|Ranking|Hits at 10|Benign at 10|Hits at 25|Benign at 25|Settlement at 25|
|---|---:|---:|---:|---:|---:|
|Prior candidate XGBoost|38|398|85|1,037|1,028|
|Reduced candidate, training choice|30|412|81|1,041|1,031|
|Full-context candidate|37|374|89|1,005|998|
|3× candidate loss|33|378|85|1,018|1,007|
|Temporal GraphSAGE|34|467|84|1,094|1,083|
|Weighted GraphSAGE|32|486|84|1,078|1,065|
|Device-free account top two|36|430|81|1,042|1,030|

![Group recovery and exposure](queues.png)

At 25 reviews per world the full-context candidate tree finds 61 relays and 28 cycles. It misses 140 episodes including all 45 distributions. Precision reaches 29.67% and recall 38.86%. The 90-group and 30% precision targets remain unmet. Its candidate matched AUC of .5328 trails the prior .5469. A higher queue count alone does not establish better intent recognition.

## Uncertainty and decision

Paired world bootstrap intervals reuse the same sampled validation worlds for the old and new models. The 1,000 account draws recompute pooled rankings and the 45% yield in each sample. For the reduced model the 95% interval for change in settlement flags spans −287 to +53. For the exploratory device-free version it spans −359 to −15. Its matched AUC change spans −.0005 to +.0783. At the training-derived 2% FPR ceiling, 10,000 paired draws estimate 30 to 162 additional detections and a total false-positive change between −94 and +71. In the full-context candidate queue, the four additional recoveries at 25 have a paired interval from −6 to +14 and the 32 fewer benign accounts span −96 to +26.

These intervals condition on the fitted models. They do not adjust for feature exploration, model selection or repeated validation. Keep the existing release policy. Carry the device-free account tree and full-context group tree as challengers only. Before any hybrid experiment, predefine acceptable recall and false suspicion costs by family, obtain independently adjudicated settlement examples with permitted business context and freeze the comparison protocol. No live action or automatic account restriction is justified.

[Account comparisons](accounts.json) · [Bootstrap intervals](intervals.json) · [Device and capacity diagnostics](stress.json) · [Within-world checks](audit.json) · [All group results](groups.json)
