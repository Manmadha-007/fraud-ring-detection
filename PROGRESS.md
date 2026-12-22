# Delivery board

Use the [end-to-end roadmap](ROADMAP.md) for the recommended thread sequence, worked examples and timed judge rehearsal. This board tracks actual delivery.

The owner is the accountable work lane. These are proposed assignments for successive feature threads. The active thread claims one row, records its branch and coordinates shared contracts by reviewed PR. The repository owner decides product scope and approves merges. No outside team members are assumed.

| Check | Feature and journey | Owner | Status and dependency | Latest report or handoff |
| --- | --- | --- | --- | --- |
| [x] | F00 · Engineering foundation | Codex · Platform | Merged · [PR #1](https://github.com/Manmadha-007/fraud-ring-detection/pull/1) | Local workspace, CI and handoff. See verification below. |
| [ ] | F01 · Scenario selection and observed ledger · J1 | Data and UI | **Next** | Start with the matched pair below. No detector yet. |
| [ ] | F02 · Temporal candidates and evidence trace · J1–J2 | Graph and UI | Queued after F01 | Deliver one complete relay journey, component scores and unranked coverage. |
| [ ] | F02G · Required GraphSAGE training and inference · J1–J3 | ML and platform | After F02 and F03a | Train on independent development worlds. Package weights and transforms. Rank actual alerts offline and verify model-dependent scores and failure recovery. |
| [ ] | F03 · Baseline and threshold evaluation · J3 | Evaluation and UI | F03a prepares splits before F02G. F03b–c follow F02G. | Compare account methods first. Add group matching, precision, recall, F1 and hard-negative counts on frozen runs. |
| [ ] | F04 · Decisions and replay · J4 | Platform and UI | Queued after F02G, scheduled after F03 | Require a Supabase investigator online and a simulated investigator offline, append-only decisions, conflicts and restart recovery. |
| [ ] | F05 · Dispute a link · J2–J3 | Graph and UI | Optional after F04 | Explain whether the original proposal survives when an observation is excluded. Preserve the original alert. |
| [ ] | F06 · Live and offline release rehearsal · J1–J4 | Quality and owner | Required after F01–F04 including F02G | Run the full judge script online and locally, cold and warm on the target laptop. Record failures and timings. |

**Scope update** · The owner requires a trained GNN in the judge run. GraphSAGE is the selected architecture. F02 alone is an intermediate build. No training, inference or benchmark results exist yet.

**F06 live deployment required** · Free hosting only. Render configuration prepared for the read-only shell. Provider provisioning, deployed URL, hosted Supabase Postgres, role checks, live GNN inference and cold-start rehearsal remain open. See [deployment plan](DEPLOYMENT.md).

**Platform setup · F06** · Vercel Hobby frontend, Render Free API, Supabase Free Auth and Postgres. Scope includes build, origin restrictions, membership migration and deployment checks.

**Platform verification · local checkout** — npm run verify passed with eight HTTP and platform tests, three browser tests, desktop and phone layouts, wheel build, static output checks, lint, formatting, types and embedded Postgres RLS checks. The split-origin browser simulation intercepted requests. Supabase Auth and PostgREST responses were simulated. Local schema types are provisional until CLI regeneration. No hosted resource, user, migration or billing configuration was created or verified. The current UI is still illustrative. Sign-in UI, durable case tables, model work, release checks and actual deployment remain open.

## Repository audit · Data and platform

Checked the API factory, build, Supabase membership and access policies against AGENTS.md and ARCHITECTURE.md at the five-minute review. Render mode now exposes only API routes. Local mode has no cloud session route. [Data audit](DATA.md) covers IBM AML version 8 HI-Small. Local validation found 1,968 positives outside the pattern file. F03 must keep these separate from known benign activity. No model training, provider provisioning or paid service was performed.

## Next thread · F01

Branch from updated main as `feat/scenario-preview`. The engineering foundation was merged in PR #1.

1. Read the worked pair in [SPEC](SPEC.md) and the observation contracts in [ARCHITECTURE](ARCHITECTURE.md). Use the fixed cutoff, seed, two scenario views and INR paise. Retain the labelled teaching illustration only where clearly separated from the selected rows.
2. Put strict observation types, generator and as-of projection under `ring_review/scenarios/`. Keep planted truth in a separate evaluator artifact with tests under `tests/`. Use the eight additional customer payments in SPEC. Derive preview counts from the ledger.
3. Add the two read-only scenario routes to the existing FastAPI service. Extend the native workspace with an accessible selector, counts, UTC cutoff and observed ledger. Keep each preview at most 100 rows and disclose any remainder. No real data, filesystem path input or database credentials.
4. Verify both views, repeatable IDs, cutoff filtering, schema rejection, label isolation and duplicate handling. Add a desktop and phone browser journey including switching, retry, stale responses and empty results. Run `npm run verify` per [README](README.md). Submit the contracts, tests and handoff together for review.

## Historical implementation notes

**F00 · Platform · 22 December 2026** — Built a loopback FastAPI workspace with an explicitly illustrated payment path, design tokens, accessible disclosure and a recoverable connection check. Added branch and review rules, pinned checks and GitHub Actions. Four HTTP tests passed from source and from an installed wheel. CI exercised keyboard traversal, loading, errors, retry and overflow at 1440, 390 and 320 px. A screenshot review at 320 px led to larger diagram labels and a minimum rendered-size test. A Playwright callback error and a conflicting development dependency pin were corrected without removing a check.

**F00 at merge** — The initial read-only shell used native browser components. It shipped before the hosted configuration and Supabase migration. React, graph rendering, detection, metrics and saved decisions were deferred. Windows rehearsal, a manual screen reader and zoom review, branch protection and independent contract review remain open. The prototype's simulated actors and performance budgets are proposals.

For each subsequent PR, replace the row’s handoff with a short result and append one entry with **feature, owner, date, PR, observable change, evidence, deviations and remaining issues**. Check a row only after its applicable [Definition of Done](AGENTS.md) passes and the PR is merged.
