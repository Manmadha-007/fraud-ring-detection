-- Only a trusted database operator may assign investigator access.
create table public.investigators (
  user_id uuid primary key references auth.users(id) on delete cascade
);
alter table public.investigators enable row level security;
revoke all on public.investigators from public, anon, authenticated;
grant select on public.investigators to authenticated;
create policy read_own_membership on public.investigators
  for select to authenticated using ((select auth.uid()) = user_id);
