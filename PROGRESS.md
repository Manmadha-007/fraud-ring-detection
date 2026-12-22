# Delivery board

Use the [end-to-end roadmap](ROADMAP.md) for the recommended thread sequence, worked examples and timed judge rehearsal. This board tracks actual delivery.

The owner is the accountable work lane. These are proposed assignments for successive feature threads. The active thread claims one row, records its branch and coordinates shared contracts by reviewed PR. The repository owner decides product scope and approves merges. No outside team members are assumed.

| Check | Feature and journey | Owner | Status and dependency | Latest report or handoff |
| --- | --- | --- | --- | --- |
| [x] | F00 · Engineering foundation | Codex · Platform | Merged · [PR #1](https://github.com/Manmadha-007/fraud-ring-detection/pull/1) | Local workspace, CI and handoff. See verification below. |
| [ ] | F01 · Scenario selection and observed ledger · J1 | Data and UI | **Next** | Start with the matched pair below. No detector yet. |
| [ ] | F02 · Temporal candidates and evidence trace · J1–J2 | Graph and UI | Queued after F01 | Deliver one complete relay journey, component scores and unranked coverage. |
| [ ] | F03 · Baseline and threshold evaluation · J3 | Evaluation and UI | Queued after F02 | Compare account methods first. Add group matching, precision, recall, F1 and hard-negative counts on frozen runs. |
| [ ] | F04 · Decisions and replay · J4 | Platform and UI | Queued after F02, scheduled after F03 | Require a simulated investigator, append-only decisions, conflicts and restart recovery. |
| [ ] | F05 · Dispute a link · J2–J3 | Graph and UI | Optional after F04 | Explain whether the original proposal survives when an observation is excluded. Preserve the original alert. |
| [ ] | F06 · Offline release rehearsal · J1–J4 | Quality and owner | Required after F01–F04 | Run the full judge script cold and warm on the target laptop. Record failures and timings. |

## Next thread · F01

Branch from updated main as `feat/scenario-preview`. The engineering foundation was merged in PR #1.

1. Read the worked pair in [SPEC](SPEC.md) and the observation contracts in [ARCHITECTURE](ARCHITECTURE.md). Use the fixed cutoff, seed, two scenario views and INR paise. Retain the labelled teaching illustration only where clearly separated from the selected rows.
2. Put strict observation types, generator and as-of projection under `ring_review/scenarios/`. Keep planted truth in a separate evaluator artifact with tests under `tests/`. Use the eight additional customer payments in SPEC. Derive preview counts from the ledger.
3. Add the two read-only scenario routes to the existing FastAPI service. Extend the native workspace with an accessible selector, counts, UTC cutoff and observed ledger. Keep each preview at most 100 rows and disclose any remainder. No real data, filesystem path input or database credentials.
4. Verify both views, repeatable IDs, cutoff filtering, schema rejection, label isolation and duplicate handling. Add a desktop and phone browser journey including switching, retry, stale responses and empty results. Run `npm run verify` per [README](README.md). Submit the contracts, tests and handoff together for review.

## Report back

**F00 · Platform · 22 December 2026** — Built a loopback FastAPI workspace with an explicitly illustrated payment path, design tokens, accessible disclosure and a recoverable connection check. Added branch and review rules, pinned checks and GitHub Actions. Four HTTP tests passed from source and from an installed wheel. CI exercised keyboard traversal, loading, errors, retry and overflow at 1440, 390 and 320 px. A screenshot review at 320 px led to larger diagram labels and a minimum rendered-size test. A Playwright callback error and a conflicting development dependency pin were corrected without removing a check.

**Decisions and gaps** — Native browser components suffice for the current read-only shell. React and graph rendering are deferred to interactive investigation. No hosted deployment, Supabase changes, detector, metrics or saved decisions exist. Windows rehearsal, a manual screen reader and zoom review, branch protection and independent contract review remain open. The prototype's simulated actors and performance budgets are proposals.

For each subsequent PR, replace the row’s handoff with a short result and append one entry with **feature, owner, date, PR, observable change, evidence, deviations and remaining issues**. Check a row only after its applicable [Definition of Done](AGENTS.md) passes and the PR is merged.
