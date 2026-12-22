# Working on fraud-ring detection

Build a dependable, offline investigation journey on synthetic payments. Prefer a smaller complete journey when time is short. Keep the graph evidence inspectable and the limits of the demo visible.

## Start a thread

1. Read [PROGRESS.md](PROGRESS.md) for the next unblocked feature and its owner. If the request is simply “start”, take **F01** while it is queued. Read [SPEC.md](SPEC.md) for acceptance and the worked scenario.
2. Read [ARCHITECTURE.md](ARCHITECTURE.md) before touching data, types, interfaces or access, and [DESIGN.md](DESIGN.md) before UI work. Follow [README.md](README.md) for setup and verification. The research decisions needed for the first feature are captured here in the repo.
3. Check `git status -sb` and existing changes. Respect other work. Plan the smallest end-to-end slice, record the lane and scope in PROGRESS, and identify any changed contract. Resolve ordinary implementation details. Label assumptions. Stop and ask if directions conflict or data could be lost.

## Engineering workflow

- Branch from current `main` into short-lived `feat/...` or `fix/...`. Use Conventional Commits. Open a small PR with journey, test results, risks and rollback. Shared schema, API shapes and types change only through reviewed PRs. Squash after explicit approval to merge. Never push directly to main.
- Use a local CPU runtime and synthetic scenarios only. Hosting is deferred by the owner. Never provision a host or collect real payment data for the demo.
- For Supabase work, use an approved development project or branch. Treat any real data as production. Every schema change goes in a versioned migration in the repo. No dashboard edits. Enable RLS with explicit least-privilege policies on every table, test access and denial, supply synthetic seeds and regenerate supported types. Keep service-role keys out of clients and git.
- Ask first for cloud project creation or deletion, destructive migrations, data deletion, production settings or domains, merging, paid services or new providers. Never commit secrets. Do not export datasets, logs or case records into public issues.
- Read failing logs and fix the cause. Never relax tests, lint, type checks, security or build steps to pass. After three failed attempts at the same failure, stop and report evidence, attempted fixes and what remains blocked.
- Keep labels, seeds, planted roles, fixture names and future observations out of features. Preserve event IDs, direction, cutoff and evidence. Treat scores as review priorities. Never imply bank performance or take account action.

## Definition of Done

- The SPEC journey works end to end. Run `npm run verify` in the activated environment. Format, lint, typecheck, tests and build must all pass. Cover critical logic and check the main journey in a browser at desktop and phone sizes.
- Validate inputs and enforce access on the server. Test rejection paths. Include honest loading, error with recovery and empty states. Follow DESIGN, including keyboard use, responsive layout and a readable alternative to graph interactions.
- No unlabelled mocks, placeholders or fabricated results in shipped paths. Check changed metrics against hand-calculated examples.
- Record owner, changes, verification, deviations and open issues in PROGRESS. Update affected contracts and docs in the same PR. Mark unverified work as such and leave it open.
