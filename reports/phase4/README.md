# Phase 4 · Does a hybrid improve investigation outcomes?

**Retain the individual benchmarks.** No hybrid showed a reliable advantage in both recovery and false suspicion. Weighted blending was the strongest uncalibrated account hybrid by average precision (AP). Group rank fusion matched the prior graph model at 90 recoveries, with three fewer legitimate core accounts exposed. At 25 reviews, the primary group logistic stack recovered six fewer episodes and exposed 66 more legitimate accounts than the prior candidate tree.

[Complementarity and folds](01-complementarity.ipynb) · [Account evaluation](02-account.ipynb) · [Group evaluation and explanations](03-groups.ipynb) · [Reproduction and model layout](../../analysis/phase4/README.md)

## 1 · Benchmarks, population and controls

The run checked the previous private artifact inventories, matched tree out-of-fold scores to their original predictions and verified the upstream graph partitions. See [account replay](baseline.json), [previous settlement study](../phase3/settlement/README.md) and [history comparison](../phase3/context/README.md). Validation uses the same twelve synthetic worlds, 037–048, as prior work. The 45,099 active accounts include 961 eligible positives and 43,972 negatives. Passive recipients and unsupported collectors remain scored but outside the primary eligible loss and metrics. Strict discovery still covers 172 of 229 episodes. A separate structural pass covers 215 including 43 distribution groups. No fitting, calibration or selection uses reserved worlds 049–066.

The prior device-free tree reached .3226 AP, .5542 matched AUC and 580 eligible positives in 1,802 flags. The graph benchmark recovered 90 rings and exposed 1,074 benign accounts. The prior candidate tree recovered 89 and exposed 1,005. Phase 2 reproduced 429 account detections and 78 groups at the same respective budgets.

## 2 · Complementarity and training design

![Rank correlation and shared detections](overlap.png)

At 150 account flags per world the device-free tree found 516 positives and profile GraphSAGE found 448. They shared 297 detections, leaving 151 unique to GraphSAGE. The tree contributed 219 unique detections versus this graph model. The two shared 781 false positives. The reduced tree had .996 rank correlation with the device-free model and shared 461 true positives. Historical tree scores correlated .990. We retained the reduced tree as a redundancy check and kept the historical and settlement-weighted variants as comparators. The prior isolation model had no established matched-settlement advantage and was omitted from the stack. [All overlaps](overlap.json) include Pearson, rank, shared settlement, true and false positives.

Six branches use the established six-world partitions within worlds 001–036. For each branch, the tabular base predictors fit the other 30 worlds. The graph checkpoints used 24 fitting and six stopping worlds outside the branch. Each head sees predictions on its six unseen worlds. Inner leave-one-world-out fits train the head on five of these six and score the sixth. Those pooled inner scores fit branch-specific sigmoid and isotonic calibrators. Each final head fits its six worlds. External validation averages the six matched branch outputs after each branch’s own transformations. No independent embedding coordinates are mixed.

Base recipes were fixed from Phase 3. They inherit prior research choices. The inner predictions support threshold and calibration fitting, without providing independent estimates of the entire selection process. Previous development and repeated validation limit generalization claims. Reported validation differences are comparisons of fixed fits. No tuning loop targeted the observed validation winners.

![Weight search across six branches](weights.png)

- H1 averages raw scores. H2 maximizes branch training AP over seven weights from zero to one, repeating the search inside each inner split. Account H2 mixes the device-free tree with profile GraphSAGE. Group H2 mixes the candidate tree with the top-two tree score. H3 averages within-world percentile ranks. Ranks have no intrinsic probability meaning.
- H4 uses regularized logistic regression on clipped logits with C of .3 or .03. The primary comparison uses .3. H5 uses 45 depth-two boosted trees, learning rate .08, minimum child weight six, L2 penalty six, row and column subsampling .85. Three downstream seeds test sensitivity. Seeds do not resample the base fits.
- H6 fuses graph and tabular scores with observed receipt and send counts and core membership counts by family. H7 direct group models receive candidate XGBoost plus the independent top-two summaries from the four account bases. They use only resolved proposals for supervised fitting. H8 triples the matched-negative cost in logistic training. H9 adds observed cycle interactions, group size and span. Distribution stays in its own lane.
- The four account inputs are the device-free tree, profile GraphSAGE, temporal GraphSAGE and reduced tree. The optional 29-day node profiles exclude the decision day from history and preserve the original eight-day transfer graph. Business fields remain behavioral proxies. Private control labels affect loss weighting and offline evaluation only.

[Training grid and fitted contributions](training.json) include the complete branch weight grid, coefficients and importance. Model capacity was deliberately bounded by the six-world head samples.

## 3 · Account results

The FP columns hold eligible detections constant. Local TP fixes 150 flags per world. The 1,802 column uses one global budget. Role AUC uses 2,304 comparable legitimate participants. Activity matching also fixes incoming and outgoing event counts within world.

|Model|AP|PR area|ROC|Role AUC|Activity|TP at 1,802|Local TP|FP at 429|FP at 433|FP at 849|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|cost|0.3085|0.3076|0.9673|0.5432|0.5399|577|514|872|886|2087|
|equal|0.3081|0.3073|0.9655|0.5411|0.5408|571|519|861|868|2563|
|fusion|0.3079|0.3072|0.9671|0.5420|0.5419|574|514|871|878|2080|
|history|0.3066|0.3059|0.9639|0.5331|0.5208|571|511|945|952|2023|
|limited|0.3173|0.3166|0.9644|0.5441|0.5344|567|512|900|904|2086|
|logistic|0.3095|0.3085|0.9673|0.5440|0.5410|577|513|858|871|2079|
|logistic_iso|0.2934|0.2842|0.9658|0.5245|0.5172|535|482|1148|1149|2085|
|logistic_platt|0.3094|0.3085|0.9672|0.5439|0.5411|577|513|857|869|2080|
|no_device|0.3226|0.3215|0.9653|0.5542|0.5533|580|516|832|846|2111|
|phase2|0.2331|0.2326|0.9466|0.5099|0.4893|429|404|1371|1400|4408|
|profile_graph|0.2575|0.2568|0.9563|0.5179|0.5176|496|448|1046|1058|3620|
|rank|0.2666|0.2656|0.9616|0.4883|0.5384|526|518|1067|1078|2719|
|recent|0.2502|0.2495|0.9529|0.5201|0.5137|486|446|1078|1092|4244|
|seed2|0.3117|0.3111|0.9666|0.5349|0.5256|569|510|928|930|2110|
|seed3|0.3128|0.3121|0.9668|0.5372|0.5311|563|504|893|908|2098|
|strong|0.3096|0.3086|0.9673|0.5445|0.5430|578|514|852|866|2072|
|trees|0.3101|0.3093|0.9669|0.5356|0.5297|560|509|902|918|2090|
|trees_iso|0.2971|0.4823|0.9662|0.5306|0.5322|559|498|1047|1056|2083|
|trees_platt|0.3101|0.3093|0.9669|0.5354|0.5295|561|509|904|920|2092|
|weighted|0.3188|0.3178|0.9684|0.5483|0.5534|579|528|826|844|2063|
|weighted_graph|0.2460|0.2451|0.9514|0.5203|0.5157|488|445|1064|1077|4400|

![Account ROC and precision recall](curves.png)

Weighted blending fell one detection short of the device-free tree at 1,802 flags, but found 528 versus 516 at the local budget. It saved two false positives at 433 detections and 48 at 849. History alone produced 2,023 false positives at 849, better than the hybrid. The paired 95% interval for the weighted AP difference was −.0239 to +.0097, matched AUC −.0235 to +.0071 and FP change at 45% recall −93 to +109. None establishes a reliable advantage. At 433 detections, weighted blending flagged 844 legitimate settlements versus 842 for the tree, despite slightly fewer total false positives. Settlement-specific weighting did not solve the problem.

![Family recall and settlement flags](families.png)

At 1,802 flags the weighted model found 400/707 relay, 152/209 cycle and 27/45 distributor accounts. The device-free benchmark found 407, 149 and 24. This trade-off favors cycles and distributors at a cost to relay recovery. [Full account data](accounts.json) include all 429, 433 and 849 comparisons, metrics by cohort and operating point, downsampled curves and world-level matched AUC.

## 4 · Calibration and policy

|Raw logistic training target|Flags|Accuracy|Balanced|Precision|Recall|F1|F2|MCC|FPR|FNR|FP per 1,000 active|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|1|519|0.9749|0.5877|0.3391|0.1831|0.2378|0.2017|0.2374|0.0078|0.8169|7.6055|
|2|1230|0.9694|0.7029|0.3317|0.4246|0.3724|0.4020|0.3599|0.0187|0.5754|18.2266|
|3|1965|0.9624|0.8068|0.3150|0.6441|0.4231|0.5328|0.4340|0.0306|0.3559|29.8455|
|F0.5|2911|0.9514|0.9156|0.2900|0.8783|0.4361|0.6248|0.4887|0.0470|0.1217|45.8103|
|F1|2911|0.9514|0.9156|0.2900|0.8783|0.4361|0.6248|0.4887|0.0470|0.1217|45.8103|
|F2|3060|0.9491|0.9257|0.2833|0.9011|0.4311|0.6274|0.4891|0.0498|0.0989|48.5820|

The primary logistic matrix at the 2% training ceiling has 43,150 true negatives, 822 false positives, 553 false negatives and 408 true positives. All 822 false positives belong to legitimate settlements. The previous device-free policy achieved 414 with 785 false positives. More aggressive F1 tuning changes the workload substantially. The model can achieve high accuracy while still missing fraud. No threshold was approved for operational decisions.

![Calibration and confusion matrix](calibration.png)

|Score|Brier|Log loss|ECE|AP|
|---|---:|---:|---:|---:|
|logistic|0.0159|0.0524|0.0030|0.3095|
|logistic_iso|0.0158|0.0521|0.0009|0.2934|
|logistic_platt|0.0159|0.0525|0.0034|0.3094|
|trees|0.0158|0.0522|0.0023|0.3101|
|trees_iso|0.0158|0.0518|0.0014|0.2971|
|trees_platt|0.0157|0.0520|0.0016|0.3101|
|weighted|0.0207|0.0797|0.0381|0.3188|
|weighted_graph|0.0708|0.2132|0.1295|0.2460|
|weighted_iso|0.0158|0.0522|0.0039|0.3187|
|weighted_platt|0.0162|0.0539|0.0068|0.3188|

Calibration maps are applied before branch averaging. ECE uses ten equal-width bins. Family diagnostics compare each eligible family with matched controls, a restricted population with different prevalence. Isotonic calibration improved logistic Brier score but reduced ranking AP. Weighted blending under the 2% training ceiling flagged only 530 accounts, recovering 180 positives. Variation in selected weights across branches and averaging at inference change the score distribution relative to single-branch inner scores. The training ceiling cannot guarantee validation FPR. Do not transfer the raw thresholds to calibrated scores. Exact-yield comparisons are retrospective.

## 5 · Investigation queues

Every budget of 5, 10, 15, 20, 25 and 50 applies separately per world. Candidate family, interval, shared transfer and overlap rules rematch every queue one-to-one. The contractual account ranking averages the two highest unrounded core predictions. Direct group results are experimental. Exposure counts unique legitimate core accounts. Duplicate counts measure qualifying proposals beyond unique assignments. Context-only recipients stay outside the primary queue.

|Method|Hits 10|Benign 10|Hits 25|Precision 25|Recall 25|F1 25|Benign 25|Hubs|Duplicates|Reviews per hit|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|cost|33|458|84|0.2800|0.3668|0.3176|1073|50|3|3.5714|
|equal|34|453|82|0.2733|0.3581|0.3100|1074|52|3|3.6585|
|fusion|34|468|82|0.2733|0.3581|0.3100|1101|52|3|3.6585|
|group_candidate|37|374|89|0.2967|0.3886|0.3365|1005|48|0|3.3708|
|group_cost|32|430|81|0.2700|0.3537|0.3062|1070|55|1|3.7037|
|group_equal|36|452|88|0.2933|0.3843|0.3327|1064|50|2|3.4091|
|group_family|31|438|84|0.2800|0.3668|0.3176|1038|50|1|3.5714|
|group_fusion|33|424|80|0.2667|0.3493|0.3025|1069|51|1|3.7500|
|group_logistic|33|433|83|0.2767|0.3624|0.3138|1071|53|1|3.6145|
|group_logistic_iso|33|417|77|0.2567|0.3362|0.2911|1063|48|1|3.8961|
|group_logistic_platt|33|434|83|0.2767|0.3624|0.3138|1069|53|1|3.6145|
|group_rank|34|464|90|0.3000|0.3930|0.3403|1071|48|2|3.3333|
|group_reduced|30|412|81|0.2700|0.3537|0.3062|1041|51|1|3.7037|
|group_seed2|36|404|86|0.2867|0.3755|0.3251|1043|43|1|3.4884|
|group_seed3|34|415|91|0.3033|0.3974|0.3440|1034|50|1|3.2967|
|group_strong|36|442|89|0.2967|0.3886|0.3365|1067|52|2|3.3708|
|group_trees|33|411|85|0.2833|0.3712|0.3214|1028|44|2|3.5294|
|group_trees_iso|28|447|79|0.2633|0.3450|0.2987|1059|49|2|3.7975|
|group_trees_platt|30|425|85|0.2833|0.3712|0.3214|1041|47|1|3.5294|
|group_weighted|37|403|86|0.2867|0.3755|0.3251|1043|54|0|3.4884|
|history|33|448|75|0.2500|0.3275|0.2836|1075|52|1|4.0000|
|limited|30|425|79|0.2633|0.3450|0.2987|1050|58|3|3.7975|
|logistic|33|459|85|0.2833|0.3712|0.3214|1066|51|3|3.5294|
|logistic_iso|33|452|78|0.2600|0.3406|0.2949|1087|57|1|3.8462|
|logistic_platt|33|459|84|0.2800|0.3668|0.3176|1072|52|3|3.5714|
|no_device|36|430|81|0.2700|0.3537|0.3062|1042|59|5|3.7037|
|order|37|590|81|0.2700|0.3537|0.3062|1227|68|1|3.7037|
|phase2|38|413|78|0.2600|0.3406|0.2949|1088|53|3|3.8462|
|profile_graph|32|487|90|0.3000|0.3930|0.3403|1074|50|1|3.3333|
|rank|32|468|87|0.2900|0.3799|0.3289|1072|48|2|3.4483|
|recent|34|467|84|0.2800|0.3668|0.3176|1094|50|1|3.5714|
|seed2|32|447|87|0.2900|0.3799|0.3289|1051|44|1|3.4483|
|seed3|34|438|89|0.2967|0.3886|0.3365|1041|44|1|3.3708|
|strong|34|455|85|0.2833|0.3712|0.3214|1065|51|4|3.5294|
|trees|34|433|87|0.2900|0.3799|0.3289|1047|47|1|3.4483|
|trees_iso|30|461|82|0.2733|0.3581|0.3100|1068|50|0|3.6585|
|trees_platt|34|433|87|0.2900|0.3799|0.3289|1041|45|1|3.4483|
|weighted|39|410|82|0.2733|0.3581|0.3100|1053|53|5|3.6585|
|weighted_graph|32|486|84|0.2800|0.3668|0.3176|1078|49|1|3.5714|

![Review workload](workload.png)

Group rank fusion recovered 59 relays and 31 cycles at 25 reviews. Its one additional hit versus the candidate tree came with 66 additional benign accounts. The primary direct logistic stack found 53 relays and 30 cycles. Its change against candidate XGBoost was −6 hits (−17 to +5) and +66 benign accounts (+2 to +125). The separate logistic hub queue recovered 43 of 45 distributions in 225 reviews, exposing 179 benign accounts. These costs and hits are additional. [All queue summaries](queues.json) include independent hub results, precision, recall, F1, misses, duplicates and exposure. [Resolved candidate classification](candidates.json) shows equal averaging AP of .3415 versus .3330 for the candidate tree. Classification quality alone did not determine ring recovery.

![Paired differences](effects.png)

The three direct tree seeds recovered 85, 86 and 91 groups. The best observed seed exposed 1,034 legitimate accounts. Its apparent two-hit improvement versus the candidate tree spans −13 to +15. It is a sensitivity result and cannot justify choosing that seed. The paired bootstrap uses 10,000 whole-world draws for queue differences and 1,000 for [account intervals](intervals.json). Intervals condition on fixed fits and exclude retraining and multiple-comparison uncertainty.

## 6 · Investigation evidence

![Model contributions](drivers.png)

The direct logistic head gives its largest mean coefficient to candidate evidence. Correlated inputs make individual effects unstable. At 25 reviews it recovered 70 episodes in common with the candidate tree, 13 unique to the stack and missed 19 found by the tree. Rank fusion shared 66 with the candidate tree. [Case aggregates](cases.json) contain the exact overlaps.

- False-positive review. Among 209 selected matched controls in the direct logistic queue, median core size was five, witness count seven and span 77 minutes. The corresponding medians for 83 true hits were also five, seven and 77. Typical median scores were .307 and .316. A dense repeated payment route alone is weak evidence of intent.
- Miss review. The 89 unselected proposals assigned in full discovery had median core size four, seven witnesses, span 76 minutes and score .246. This describes proposal selection. Rematching can assign different witnesses to the same episode.
- Private replay preserves original witness keys, core and contextual accounts and both top contributors. Trace incoming and outgoing transfers against the previous-day relationships before interpreting a flag. The graph uses directed neighborhood averages and recency. The coefficients are associations, not proof of causation. No automatic customer action is warranted.

## 7 · Runtime, external comparisons and handoff

On this CPU, fitting downstream branches including inner scoring and calibration took 13.5 seconds excluding prior model fitting, regenerated tree predictors and feature preparation. First bundle load with imports complete took 1.36 seconds. Three in-memory historical replays including graph reconstruction, feature extraction, model scoring and ranking took 1.32, 1.40 and 1.81 seconds. Process peak was approximately 567 MiB including data loading. Phase 4 joblib files occupy 4,303,311 bytes plus 1,812,216 bytes for the referenced graph models. This is local research evidence without a hosted latency guarantee. [Runtime](runtime.json) · [Packaging and replay instructions](../../analysis/phase4/README.md).

Earlier [IBM and Relay comparisons](../phase2/README.md) recorded .487 and .573 account recall on revised v2 and original v3 transfer checks. IBM HI/LI Small use transaction flags and different observation semantics. No new cross-dataset supervised fitting was performed. These results cannot establish real-bank effectiveness or substitute for independently verified business records.

**Phase 5 readiness is limited to offline engineering review.** No hybrid reached .350 account AP, .600 matched AUC, 600 eligible detections at 1,802 flags, fewer than 800 or 2,000 false positives at 433 or 849 detections, or 43 and 95 recoveries at ten and 25 reviews. No hybrid delivered 32% group precision or at most 1,000 benign accounts at 25. Keep the prior device-free account, full-context candidate and profile GraphSAGE benchmarks. Freeze the target family mix, allowable false suspicion and review costs before a separately authorized independent assessment. No release policy, hosted application, test or shift assessment changed.
