-- One synthetic workspace per authenticated principal. PostgREST passes request.headers.
create schema if not exists ring_private;
revoke all on schema ring_private from public, anon, authenticated;
create table ring_private.backend (
  singleton boolean primary key default true check (singleton),
  proof_hash bytea not null
);
alter table ring_private.backend enable row level security;
revoke all on ring_private.backend from public, anon, authenticated;
-- Provision a SHA-256 digest once as database owner. No access without a matching server header.
create function ring_private.server_request() returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1 from ring_private.backend
    where proof_hash = sha256(convert_to(
      nullif(current_setting('request.headers',true),'')::jsonb->>'x-ring-proof','UTF8'))
  )
$$;
revoke all on function ring_private.server_request() from public, anon;
grant execute on function ring_private.server_request() to authenticated;

create table public.ring_workspaces (
  owner uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  revision bigint not null check(revision>0),
  payload text not null check(octet_length(payload)<=4000000 and
    (payload::jsonb->>'schema_version') is not distinct from '1')
);
alter table public.ring_workspaces enable row level security;
revoke all on public.ring_workspaces from public,anon,authenticated;
grant select,insert(revision,payload),update(revision,payload) on public.ring_workspaces to authenticated;
create policy workspace_read on public.ring_workspaces for select to authenticated
  using (owner=(select auth.uid()) and (select ring_private.server_request()));
create function ring_private.permitted() returns boolean
language sql stable security invoker set search_path = '' as $$
  select ring_private.server_request() and
   case current_setting('request.headers',true)::jsonb->>'x-ring-action'
    when 'pay' then true
    when 'review' then exists(select 1 from public.investigators where user_id=auth.uid())
    else false end
$$;
revoke all on function ring_private.permitted() from public,anon;
grant usage on schema ring_private to authenticated;
grant execute on function ring_private.permitted() to authenticated;
create policy workspace_create on public.ring_workspaces for insert to authenticated
  with check(owner=(select auth.uid()) and revision=1 and (select ring_private.permitted()));
create policy workspace_change on public.ring_workspaces for update to authenticated
  using(owner=(select auth.uid()) and (select ring_private.permitted()))
  with check(owner=(select auth.uid()) and (select ring_private.permitted()));
