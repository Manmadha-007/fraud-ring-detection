-- Local test database only. Synthetic auth fixtures are supplied by the test harness.
insert into public.investigators (user_id)
values ('00000000-0000-4000-8000-000000000001');
-- Local harness only. The hosted project must provision its own proof digest.
insert into ring_private.backend(proof_hash)
values(sha256(convert_to(repeat('x',32),'UTF8')));
