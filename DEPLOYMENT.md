# Free live demo and data plan

The live HTTPS demo is required. The local install is a fallback. The current workspace displays an illustration and checks service health. Hosted mode can verify an existing bearer token. A Vercel integration is present on the repository. Production connectivity and live role checks remain unverified.

## Hosted request flow

The following configuration has local simulation coverage. A public deployment, live sign-in and case writes remain unverified. Health alone cannot establish release readiness.

```mermaid
sequenceDiagram
    participant B as Browser
    participant V as Vercel
    participant R as Render API
    participant A as Supabase Auth
    participant P as PostgREST
    B->>V: Load static workspace
    V-->>B: Assets and configured API origin
    B->>R: GET /v1/health
    R-->>B: Synthetic service status
    opt Separate client request with an existing token
        B->>R: GET /v1/session
        R->>A: Verify bearer token
        A-->>R: Authenticated user ID
        R->>P: Read own membership under RLS
        P-->>R: Visible membership or empty result
        R-->>B: Investigator or judge
    end
```

The current hosted API permits cross-origin GET only. Review methods, headers, authorization, idempotency and rejection tests before enabling run or decision writes. The local workspace uses neither hosted identity nor a network database.

## Data and runtime boundaries

Follow the [source audit](DATA.md). Runtime installation uses requirements.txt only. Keep full datasets, development packages and training outside Render. Local mode serves the illustration and health route without Supabase. Render mode serves only API routes. GET / is intentionally unavailable there. Use the health endpoint for readiness. The frontend currently checks service availability only.

## Free plans only

Use a personal, noncommercial [Vercel Hobby](https://vercel.com/docs/plans/hobby) project, one [Render Free](https://render.com/docs/free) web service and one [Supabase Free](https://supabase.com/pricing) project in a Free organization. Verify the account tier before import. Stop if a provider requests paid capacity, trial conversion, paid team membership or billing details. Use provider subdomains. No paid database, disk, preview database branch, cron, GPU, paid build minutes or uptime pings. Use a Render workspace without a payment method so exhausted allowances stop services or builds. Never upgrade automatically. Observe quotas in each dashboard and pause at limits. Repository configuration cannot enforce account billing.

## First deployment from a reviewed revision

1. Create a Vercel Hobby project name and reserve its production address. Import the repository root with the Other preset, Node 24 and the checked-in vercel.json. If the service address is unknown, defer the first build. Production builds reject an absent API address. With VERCEL_ENV=preview the build ignores any API address, displays an illustration-only notice and blocks network connections through the page policy. Use a personal Git repository eligible for Hobby. Disable unnecessary preview deployments.
2. Use the [Render Blueprint](https://render.com/docs/blueprint-spec) in render.yaml with the same revision. Confirm one free Python service. Enter RING_WEB_ORIGIN as the exact HTTPS production Vercel address without a trailing slash. No wildcard previews. Render supplies PORT and RENDER_EXTERNAL_HOSTNAME. The API starts one Uvicorn worker. Confirm GET /v1/health returns {"status":"ok","scope":"synthetic"} over HTTPS. The Blueprint deploys main after CI checks pass. Sync the existing Blueprint to apply changes. For a manually configured service, select main and After CI Checks Pass, and match the build command in render.yaml. Keep RING_RELEASE_URL valid for the private GraphSAGE download. After deployment, sign in as an investigator and check that Start historical replay is available in an empty workspace.
3. Set RING_API_ORIGIN in Vercel production to the actual HTTPS Render service address without a trailing slash. Build with npm run build:web. Only web-dist is public. The build uses Node built-ins. It embeds the public origin and a matching connection policy. If the actual Vercel address differs, update Render and redeploy. Allow up to 90 seconds for a sleeping API. Preview builds never call the API.
4. Create a dedicated Free Supabase project for the hosted demo. Enable email Auth with the exact Vercel site URL. Review the migration before applying. Using an authenticated Supabase CLI from the root, run the following only against the approved project.

```sh
supabase link --project-ref YOUR_PROJECT_REF
supabase db push --dry-run
supabase db push
supabase gen types typescript --linked --schema public > supabase/database.types.ts
```

5. Review the generated type diff. The checked-in type is the initial local contract. Never push seed.sql to a hosted database. It uses fake Auth users from tests/platform.mjs. Membership defaults to judge. An operator must approve investigator membership separately. Never use editable profile metadata for authorization.
6. Set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY in Render only and redeploy. Use the project HTTPS URL and sb_publishable_ key. The public schema must be exposed through the Data API with explicit grants and RLS. No database password or service role key is needed by the app. GET /v1/session expects a Supabase bearer access token. It verifies the user through Auth and queries PostgREST with the same token under RLS. It returns only the role. Missing configuration yields 503 and missing credentials yield 401 when configured. A frontend sign-in form and case writes are future work.
7. Test the production URL from a clean browser. Check the health call, denial of an unrelated origin, judge and investigator identity, and cold start after 15 idle minutes. Check Supabase is active before judging because Free projects can pause after one week of inactivity. Record URLs, commit, free plans and timing in the release record. For rollback, redeploy the last verified revision on both services and keep compatible migrations. Never reset a shared database.

## Local verification

Run npm run verify from the prepared README environment. The browser test uses intercepted HTTPS requests for the split deployment. PGlite runs the real migration in memory with simulated Auth identities. The session test uses simulated upstream responses. These tests require no provider credentials and do not verify actual cloud resources. For a separate deployment build, set RING_API_ORIGIN and run npm run build:web. Local python -m ring_review needs no provider variables.

## Release gates

- Train GraphSAGE offline. Package a verified, versioned inference artifact and bounded synthetic snapshots. Compare hosted and local scores on identical inputs. Measure peak memory including cold load and concurrent requests against 512 MB. Limit inference concurrency and input size. If needed, export the trained layers to a smaller CPU runtime and retest parity.
- Before enabling writes, implement Supabase migrations for scoped runs, alerts and append-only decisions. Test isolation, grants, RLS and server-side authorization. Keep SQLite local. Never rely on Render's temporary disk. Store only bounded synthetic evidence, never training populations.
- Verify live inference, evidence, threshold metrics and durable case recovery across sleep and redeploy. Record timing, failed-run recovery, dataset and model versions and the URL in the release record. A healthy shell alone does not pass release.

## Hosted demo workspace
Apply all four reviewed migrations to an approved Supabase development project. Never apply the local seed online. Store a randomly generated high-entropy ASCII secret (at least 32 characters) as RING_STORAGE_PROOF on Render. As database owner, provision the matching SHA-256 digest in ring_private.backend.proof_hash using a bound parameter from a trusted tool. Never expose the secret to clients. The RLS policies check the FastAPI header and authenticated owner. Investigator access additionally requires a trusted membership assignment. Keep SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY and RING_WEB_ORIGIN on Render. No service-role credentials. Missing proof disables the hosted workspace. Use one worker and the same signed-in identity for both tabs. WebSockets require the exact web origin and a Bearer token in the first frame. Reconnect and fetch current state after interruption. Hosted connectivity and CLI regeneration of database types remain unverified. The SDK uses per-tab session storage with password sign-in and session refresh. Use the configured Vercel origin only.
