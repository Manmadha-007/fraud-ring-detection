-- Preserve Phase 6 snapshots. Hosted decisions bind the evidence in a single insert.
alter table public.review_decisions alter column snapshot_id drop not null;
alter table public.review_decisions add column run_id uuid,
 add column case_id text, add column snapshot jsonb,
 add constraint review_evidence check (
 (snapshot_id is not null and snapshot is null) or
 (snapshot_id is null and run_id is not null and case_id is not null and
 case_id ~ '^[0-9a-f]{64}$' and snapshot is not null and jsonb_typeof(snapshot)='object'
 and octet_length(snapshot::text)<=256000 and
 (snapshot#>>'{case,id}') is not distinct from case_id and
 (snapshot#>>'{run,id}') is not distinct from run_id::text));
create index review_by_run on public.review_decisions(actor,run_id,created_at desc);
grant insert(run_id,case_id,snapshot) on public.review_decisions to authenticated;
alter policy decisions_investigator on public.review_decisions with check (
 actor=(select auth.uid()) and (select ring_private.server_request())
 and exists(select 1 from public.investigators where user_id=(select auth.uid()))
 and current_setting('request.headers',true)::jsonb->>'x-ring-action'='review');
alter policy decisions_owner on public.review_decisions using
 (actor=(select auth.uid()) and (select ring_private.server_request()));
alter policy snapshots_owner on public.review_snapshots using
 (owner_id=(select auth.uid()) and (select ring_private.server_request()));
