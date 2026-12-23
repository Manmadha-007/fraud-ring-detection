import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync, readdirSync } from "node:fs";
import { PGlite } from "@electric-sql/pglite";

const read = (path) => readFileSync(path, "utf8");
const build = (origin, environment = "production") =>
  spawnSync(process.execPath, ["scripts/build-web.mjs", "--test"], {
    env: { ...process.env, RING_API_ORIGIN: origin, VERCEL_ENV: environment },
  });
const origin = "https://test-service.onrender.com";
for (const bad of ["", "*", origin + ".evil.com", origin + "/path"]) {
  assert.equal(build(bad).status, 1);
}
assert.equal(build(origin).status, 0);
// The status page must stay hidden even before the application bundle arrives.
assert.match(read("test-results/web/index.html"), /<div id="home" hidden>/);
for (const value of ["", origin]) {
  assert.equal(build(value, "preview").status, 0);
  const preview = read("test-results/preview/index.html");
  assert.ok(preview.includes('name="ring-preview"'));
  assert.ok(preview.includes("connect-src 'none'"));
  assert.ok(!preview.includes(origin));
}
assert.deepEqual(readdirSync("test-results/web").sort(), ["assets", "index.html"]);
assert.deepEqual(readdirSync("test-results/web/assets").sort(), [
  "bricolage-OFL.txt",
  "bricolage.ttf",
  "figtree-OFL.txt",
  "figtree.ttf",
  "fraudshield.css",
  "fraudshield.js",
  "ibmplexmono-OFL.txt",
  "ibmplexmono.ttf",
  "status.js",
  "tokens.css",
  "workspace.css",
]);
assert.ok(read("test-results/web/index.html").includes('name="ring-api" content="' + origin + '"'));
assert.ok(read("test-results/web/index.html").includes("connect-src " + origin));
assert.ok(read(".gitignore").includes("data/"));
assert.ok(read(".vercelignore").includes("data/**"));
assert.match(read("supabase/config.toml"), /\[db\.seed\]\s+enabled = false/);
assert.match(read("render.yaml"), /^    plan: free$/m);
assert.equal(JSON.parse(read("vercel.json")).outputDirectory, "web-dist");

const db = new PGlite();
const a = "00000000-0000-4000-8000-000000000001";
const b = "00000000-0000-4000-8000-000000000002";
try {
  await db.exec(`
    create role anon;
    create role authenticated;
    create schema auth;
    create table auth.users (id uuid primary key);
    insert into auth.users values ('${a}'), ('${b}');
    create function auth.uid() returns uuid language sql stable
      as $$ select current_setting('request.jwt.claim.sub', true)::uuid $$;
    grant usage on schema auth to authenticated;
  `);
  for (const file of readdirSync("supabase/migrations").sort()) {
    await db.exec(read("supabase/migrations/" + file));
  }
  await db.exec(read("supabase/seed.sql"));
  const query = "select * from public.investigators";
  await db.exec("set role anon");
  await assert.rejects(db.query(query), /permission denied/);
  await db.exec("reset role; set role authenticated");
  await db.exec("set request.jwt.claim.sub = '" + b + "'");
  assert.deepEqual((await db.query(query)).rows, []);
  await assert.rejects(
    db.query("insert into public.investigators values ($1)", [b]),
    /permission denied/,
  );
  await db.exec("set request.jwt.claim.sub = '" + a + "'");
  assert.deepEqual((await db.query(query)).rows, [{ user_id: a }]);
  await assert.rejects(db.query("delete from public.investigators"), /permission denied/);
  const rows = "select revision from public.ring_workspaces";
  const insert =
    "insert into public.ring_workspaces(revision,payload) values(1,'{\"schema_version\":1}')";
  await assert.rejects(db.query(insert), /row-level security/);
  const action = async (name) =>
    db.query("select set_config('request.headers',$1,false)", [
      JSON.stringify({ "x-ring-proof": "x".repeat(32), "x-ring-action": name }),
    ]);
  const review =
    "insert into public.review_decisions(id,run_id,case_id,disposition,reason,snapshot) values($1,$1,$2,'dismiss','Synthetic review',$3)";
  const values = (uid) => [
    uid,
    "a".repeat(64),
    JSON.stringify({ case: { id: "a".repeat(64) }, run: { id: uid } }),
  ];
  await assert.rejects(db.query(review, values(a)), /row-level security/);
  await action("review");
  await db.query(review, values(a));
  assert.equal((await db.query("select id from public.review_decisions")).rows.length, 1);
  await assert.rejects(
    db.query("update public.review_decisions set reason='edit'"),
    /permission denied/,
  );
  await assert.rejects(db.query("delete from public.review_decisions"), /permission denied/);
  await db.query(insert);
  assert.equal((await db.query(rows)).rows.length, 1);
  await db.exec("set request.jwt.claim.sub = '" + b + "'");
  assert.deepEqual((await db.query(rows)).rows, []);
  await assert.rejects(db.query(insert), /row-level security/);
  assert.deepEqual((await db.query("select id from public.review_decisions")).rows, []);
  await assert.rejects(db.query(review, values(b)), /row-level security/);
  await action("pay");
  await db.query(insert);
  await action("review");
  assert.equal(
    (await db.query("update public.ring_workspaces set revision=2 returning revision")).rows.length,
    0,
  );
  await db.exec("reset role; set role anon");
  await assert.rejects(db.query(rows), /permission denied/);
  console.log("Static build and local Postgres access checks passed");
} finally {
  await db.close();
}
