# Working on fraud-ring detection

Build a dependable live and offline investigation journey on synthetic payments. Prefer a smaller complete journey when time is short. Keep the graph evidence inspectable and the limits of the demo visible.

## Start a thread

1. Read [PROGRESS.md](PROGRESS.md) for the next unblocked feature and its owner. If the request is simply “start”, take **F01** while it is queued. Read [SPEC.md](SPEC.md) for acceptance and the worked scenario.
2. Read [ARCHITECTURE.md](ARCHITECTURE.md) before touching data, types, interfaces or access, and [DESIGN.md](DESIGN.md) before UI work. Follow [README.md](README.md) for setup and verification. Use [DATA.md](DATA.md) for sources, limits and reproducibility.
3. Check `git status -sb` and existing changes. Respect other work. Plan the smallest end-to-end slice, record the lane and scope in PROGRESS, and identify any changed contract. Resolve ordinary implementation details. Label assumptions. Stop and ask if directions conflict or data could be lost.

## Keep sessions aligned

- Before integration, fetch the remote when available. Compare `HEAD`, `origin/main` and any predecessor branch. Check tracked and untracked work before switching branches. Record stale references or unavailable remote checks.
- Use [SPEC](SPEC.md) for acceptance, [ROADMAP](ROADMAP.md) for sequence, [PROGRESS](PROGRESS.md) for delivery and [ARCHITECTURE](ARCHITECTURE.md) for interfaces. Keep the current and proposed diagrams separate. Update the relevant flow and requirement evidence when behavior changes.
- Record decisions, branch or PR, tested revision, verification limits and next action in PROGRESS. Use the merged PR as the authoritative commit record. Never assume that a local result is available on main.
- Training remains paused until the [readiness gate](DATA.md#training-readiness-gate) is satisfied and the owner explicitly authorizes fitting. Keep data version, observation contract, model version and evaluation policy traceable. Do not regenerate the locked evaluation split to improve results.

## Engineering workflow

- Branch from current `main` into short-lived `feat/...` or `fix/...`. Use Conventional Commits. Open a small PR with journey, test results, risks and rollback. Shared schema, API shapes and types change only through reviewed PRs. Squash after explicit approval to merge. Never push directly to main.
- Use [documented public sources](DATA.md) and labelled synthetic fixtures. IBM AML v8 is synthetic. Keep source files and labels outside Git, builds and the live service. A live demo on Vercel Hobby, Render Free and Supabase Free is mandatory. Never upgrade plans or enable paid add-ons. Keep the offline CPU fallback. Obtain owner approval before provisioning providers and never collect real payment data.
- Use embedded Postgres and mocked Auth for development checks. Apply reviewed migrations only to an approved Supabase Free project. No paid branches. Every schema change goes in a versioned migration in the repo. No dashboard edits. Enable RLS with explicit least-privilege policies on every table, test access and denial, supply synthetic seeds and regenerate supported types. Keep service-role keys out of clients and git.
- Ask first for cloud project creation or deletion, destructive migrations, data deletion, production settings or domains, merging, paid services or new providers. Never commit secrets. Do not export datasets, logs or case records into public issues.
- Read failing logs and fix the cause. Never relax tests, lint, type checks, security or build steps to pass. After three failed attempts at the same failure, stop and report evidence, attempted fixes and what remains blocked.
- Keep labels, seeds, planted roles, fixture names and future observations out of features. Preserve event IDs, direction, cutoff and evidence. Treat scores as review priorities. Never imply bank performance or take account action.

## Architecture checks

- Keep the local loopback workspace self-contained. Render serves the API, Vercel serves the static frontend and Supabase supplies hosted Auth and Postgres. Keep Vercel previews isolated from the API and require an explicit Render origin for production. Check actual routes and environment names against ARCHITECTURE.md and DEPLOYMENT.md when changing any boundary.
- Temporal search proposes groups. A trained GraphSAGE GNN is mandatory for ranking. Label the formula as a comparator. Do not present the illustration or dataset statistics as predictions.
- Distinguish observed transfers from generated associations. Read DATA.md before using source labels. Keep the teaching pair outside performance estimates.

## Definition of Done

- The SPEC journey works end to end. Run `npm run verify` in the activated environment. Format, lint, typecheck, tests and build must all pass. For IBM data changes also run `npm run audit:data` locally. CI must not download the dataset. Cover critical logic and check the main journey in a browser at desktop and phone sizes.
- Validate inputs and enforce access on the server. Test rejection paths. Include honest loading, error with recovery and empty states. Follow DESIGN, including keyboard use, responsive layout and a readable alternative to graph interactions.
- No unlabelled mocks, placeholders or fabricated results in shipped paths. Check changed metrics against hand-calculated examples.
- Record owner, changes, verification, deviations and open issues in PROGRESS. Update affected contracts and docs in the same PR. Mark unverified work as such and leave it open.
