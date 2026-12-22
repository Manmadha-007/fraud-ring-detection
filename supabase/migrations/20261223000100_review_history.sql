-- Synthetic only. A trusted importer supplies immutable, actor-scoped snapshots.
create table public.review_snapshots (
  id uuid primary key,
  owner_id uuid not null references auth.users(id),
  snapshot jsonb not null check (jsonb_typeof(snapshot) = 'object'),
  unique (id,owner_id)
);
create table public.review_decisions (
  id uuid primary key,
  snapshot_id uuid not null,
  actor uuid not null default auth.uid(),
  disposition text not null check (disposition in ('dismiss','escalate','inconclusive')),
  reason text not null check (length(trim(reason)) between 3 and 500),
  created_at timestamptz not null default now(),
  foreign key(snapshot_id,actor) references public.review_snapshots(id,owner_id)
);
alter table public.review_snapshots enable row level security;
alter table public.review_decisions enable row level security;
revoke all on public.review_snapshots,public.review_decisions from public,anon,authenticated;
grant select on public.review_snapshots,public.review_decisions to authenticated;
grant insert(id,snapshot_id,disposition,reason) on public.review_decisions to authenticated;
create policy snapshots_owner on public.review_snapshots for select to authenticated
 using (owner_id = (select auth.uid()));
create policy decisions_owner on public.review_decisions for select to authenticated
 using (actor = (select auth.uid()));
create policy decisions_investigator on public.review_decisions for insert to authenticated
 with check (actor = (select auth.uid()) and exists
 (select 1 from public.investigators where user_id = (select auth.uid())));
