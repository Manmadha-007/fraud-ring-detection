# Relay-v3 | Frozen model cards

[Evaluation](README.md) · [Artifact identity and versions](audit.json) · [Freeze policy](protocol.md) · [Operating constraints](engineering.md)

**Release class — local research only.** All cards refer to freeze 1bc5b3d74434, source Refined Relay-v3, training 001–036, development 037–048, independent 049–060 and shift 061–066. Values below are independent / shift. Prior Phase 3 and 4 manifests identify exact feature order, serialized estimators and fold references. Every threshold remains an experimental policy. No automatic restrictions, payment holds, adverse decisions or reports. Human review must verify business purpose and counterevidence.

## A1 · Phase 3 device-free XGBoost

- Benchmark for active-account suspicion. Uses observed payment and proposal features with the frozen no-device column list in the settlement stress policy. Device exclusion at this head does not guarantee that every upstream proposal is insensitive to links.
- AP .2584 / .2407. Matched AUC .4832 / .4996. At the stored .28750 cutoff, 322 / 121 hits and 867 / 258 benign flags.
- Cheap comparison point for diagnosing the incremental benefit of graph information. Similar legitimate settlements are its main failure. Keep as benchmark only.

## A2 · Profile and recent GraphSAGE

- Six stored graph models per variant. Directed activity and relationship neighborhoods use observed snapshots. Profile adds the ordered 21-column history representation derived with the existing 29-day profile routine. Preserve temporal cutoff, availability, entity alignment and prior history. The settlement-weighted graph is a secondary sensitivity comparison.
- Profile AP .2510 / .2044, compared with .2405 / .1980 for recent. Averaging the two highest core scores recovers 70 / 41 episodes at 25 reviews per world. This queue exposes 1,098 / 415 benign core accounts.
- Candidate for a synthetic demonstration of graph evidence. Shared counterparties and common workflows can raise scores together. A contributing neighbor is evidence of association only. No independent profile probability threshold was introduced.

## G1 · Phase 3 context candidate tree

- Scores strict proposed groups from structural, financial and link features using the stored context schema. A proposal needs two suspected core accounts. Review by descending score then deterministic witness order.
- Recovers 67/225 and 42/115 episodes at 25 per world, exposing 1,098 and 420 benign participants. Control matches reach 228 and 96. Separately matched controls can overlap other classifications.
- Cannot recover single-core distribution groups. Preserve as the direct group comparator. Do not substitute its score for an individual risk estimate.

## A3 · Phase 4 account hybrids

- Six fold-specific branches combine device-free, profile, temporal and reduced scores. Weighted uses a two-input training-selected mixture. Logistic uses regularized clipped logits. The shallow boosted stack uses 45 depth-two trees. See [training and calibration](../phase4/README.md).
- Weighted AP .2733 / .2481. At .49269, recall falls to 147/934 and 44/342. Logistic AP .2716 / .2358. At .28147, recall is 342/934 and 112/342. Tree stack AP .2757 / .2410.
- Frozen Platt and isotonic outputs have separate scales. Never transfer a raw threshold to a calibrated output. Monitor prevalence, control FPR, missing history and score drift before interpreting probability estimates. No stable deployment winner.

## G2 · Phase 4 direct hybrids

- Candidate and pooled account branches feed fold-specific group models. Rank fusion averages within-world relative ranks. Logistic uses a learned combination. Weighted uses the candidate and pooled tree. Scoring depends on batch composition, especially for rank fusion.
- At 25 reviews per world rank fusion and logistic each recover 77 independent episodes, then 42 and 41 on shift. Weighted recovers 73 and 44. Direct logistic full-proposal AP is .2893 / .3108 under canonical assignment. Reassignment at each workload makes this distinct from queue precision.
- All inherit strict discovery failure for distribution. Flag the group and show witnesses, core and contextual parties separately. The structural hub experiment is a distinct lead type with no approved budget.

## Shared limits and stewardship

The simulator provides immediate complete outcomes, synthesized relationships and known role controls. Real label delay, identity resolution, selection bias, demographic performance, operating costs and investigator agreement are unverified. Use a fresh evaluation population after changes. Assign accountable model, investigations and platform owners before any release. Preserve hashes, effective dates, review rationale and rollback version. Withdraw on schema drift, visibility violations or unauditable evidence.
