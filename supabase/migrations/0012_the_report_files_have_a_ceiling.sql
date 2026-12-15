-- DeskIT — the report files have a ceiling, the grants say only what the
-- app does, and the words in the clear can no longer be written (2026-12-05).
--
-- The 2026-12-05 security audit, items A1 (= B1), A4 and A7, on the live
-- project as it stood that day (0001-0011 applied).
--
-- 1. The `reports` bucket (A1). 0009 and 0011 count what an account holds
-- in every table a client writes to, and nothing counted the files: the
-- insert policy on storage.objects asked only for the bucket, the first
-- folder (the uploader's own uid) and a live session (0006). Simulated as a
-- random ANONYMOUS uid in a rolled-back transaction, 300 objects went in;
-- with the bucket's 5 MB a file, about 200 uploads from one throwaway
-- session fill the Free plan's 1 GB of storage, and the uploader may read
-- its own files back and sign links to them (free file hosting). Live that
-- day: 0 objects in the bucket.
--
-- What the app uploads (sb._send_report, problems.payload, the same in
-- every release from 1.0.0 to 1.0.10): at most three files a report, each
-- at `<uid>/<report id>/<name>`, the report id a uuid, the name one of
-- three, and the files go up BEFORE the report's row (8.4), so a file
-- cannot be asked to belong to a row that already exists:
--
-- BEGIN FILES
--   shot.jpg       the screen at the press, JPEG, its long side at most
--                  visual_qa.max_side_px = 1344 px: about 0.1-0.4 MB
--   dictation.wav  the last dictation, 16 kHz mono 16-bit = 32,000 bytes a
--                  second: 0.3 MB for 10 s, the bucket's 5 MB at 164 s
--   sidecar.json   the decoder's words and times for that dictation: a
--                  few kB
-- END FILES
--
-- So a report with everything ticked is about 1 MB, and 5.2 MB at the
-- very most. The ceiling, per account, over the files it holds in the
-- bucket, read from storage.objects at every upload:
--
-- BEGIN FILE CEILINGS
--   who            files   bytes
--   signed in      600     100000000
--   anonymous      60      5000000
-- END FILE CEILINGS
--
-- 600 files are 200 reports with all three files; 60 are the anonymous
-- account's 20 report rows (0009) with all three. The bytes bind
-- first: 100 MB is about a hundred reports with a recording each, 10% of
-- the plan's storage for one Google account; 5 MB is a handful for an
-- anonymous one, which is told to sign in for more. The size of the file
-- being uploaded is not known when the policy runs (Storage checks the
-- policy before it reads the body, and writes the size later as its own
-- service role), so an account can end up to one file (5 MB) above its
-- byte line, never more: filling 1 GB then takes ten Google accounts at
-- every ceiling, or a hundred anonymous ones (10 MB each at the worst),
-- which at Supabase's default of 30 anonymous sign-ups an hour per address
-- is more than three hours from one address and leaves the project's
-- tables (0009) untouched.
--
-- The refusal: SQLSTATE 42501 with the message `account full: reports`
-- and the counts as its detail. Storage answers 42501 with HTTP 403 and
-- THIS message (storage-api DBError.fromDBError: a 42501 whose message is
-- not the row-level-security sentence keeps its own), and every client
-- since 1.0.0 marks a report whose file is refused with a 4xx as failed,
-- with the server's words, and stops sending it: the right end for a full
-- account, which has no way to free a file in the app, and no upload of up
-- to 5 MB retried every quarter of an hour. A 5xx (PT507, as 0009 uses
-- for the tables) would have been exactly that retry loop.
--
-- The name is held to the app's shape too: two folders, the second a
-- lowercase uuid, the file one of the three names above. The MIME list on
-- the bucket (0001) checks only the declared Content-Type, so the name is
-- the one thing a client cannot choose freely any more.
--
-- Nothing else about the bucket changes: private, 5 MB a file, the four
-- MIME types, the select and delete policies as 0006 left them (the
-- client's own folder and a live session). The select policy stays: the
-- Storage API reads the row it writes back under it, and Delete my account
-- removes the person's files through it (0002).
--
-- 2. The grants (A4). The live grants were wider than the migrations: on
-- vault, recovery and pairings `authenticated` also held TRUNCATE,
-- REFERENCES, TRIGGER (and MAINTAIN, PostgreSQL 17), because 0004 created
-- them after 0001's `revoke all ... from authenticated` and the project's
-- default privileges for tables `postgres` makes in `public` were
-- `authenticated=arwdDxtm`. TRUNCATE ignores row-level security. No API
-- path issues any of the four (PostgREST cannot), so this is a layer that
-- was missing, not a door that was open. They go from every table in
-- `public`, for `anon` too, and from the defaults, so a table a later
-- migration makes starts without them. The four verbs the app uses are
-- untouched, and so is `service_role`. The defaults of the platform's own
-- role (`supabase_admin`) cannot be changed from here (only its members
-- may), and it creates no table of this app.
--
-- 3. The words in the clear (A7). `vocab_sync` (0001) is read by a copy
-- from 1.0.7 on only for ONE last pass, and swept by it (DELETE); no copy
-- from 1.0.7 on writes it (sb.PLAIN_VOCAB is used for a GET and a DELETE
-- only, read at v1.0.7 .. v1.0.10). Only 1.0.6 and older write it, and
-- none of those was seen in the 30 days before this file (devices.
-- last_seen: the copies seen in 7 days were 1.0.7, 1.0.10 and the phone).
-- So INSERT and UPDATE go; SELECT and DELETE stay for that last pass and
-- its sweep. A copy from before that comes back gets a refusal for its
-- words' push alone (1.0.6's sync_now catches a store's error and goes on
-- with the others), and keeps every word in its own file.
--
-- The rows still there are NOT deleted here: on the live project 2 rows
-- of 1 anonymous account (the owner's, last seen 2026-09-18 on a
-- pre-release build) whose copy will never run the app's sweep, so they
-- stay readable beside a privacy policy that says the learned words are
-- locked. Deleting them is the owner's decision, by hand, with the app's
-- own rule if he wants it (more than a day old: 0010 says why a copy from
-- before loses nothing by it, since only a row marked `deleted` takes a
-- word off its list):
--   delete from public.vocab_sync where updated_at < now() - interval '1 day';
--
-- The 0008 rules: the one new function has a pinned, empty search_path
-- (every name qualified), EXECUTE goes from PUBLIC and anon, and stays
-- with authenticated (the policy runs as the uploader) and service_role.
-- It is SECURITY DEFINER because it counts the account's files whatever
-- the select policy lets the caller see, and `private` is not a schema
-- the API serves.
--
-- Idempotent: the function created or replaced, the policy altered, the
-- revokes harmless the second time.

-- ------------------------------------------------------ 1. the report files

create or replace function private.report_files_room(bucket text)
returns boolean
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  uid   uuid := auth.uid();
  claims jsonb := auth.jwt();
  anon  boolean;
  n     bigint;
  b     bigint;
  max_n bigint;
  max_b bigint;
begin
  if bucket is distinct from 'reports' then
    return true;                       -- another bucket's policy decides
  end if;
  if uid is null then
    return false;
  end if;
  anon := coalesce((claims ->> 'is_anonymous')::boolean, false);
  max_n := case when anon then 60 else 600 end;
  max_b := case when anon then 5000000 else 100000000 end;
  -- the size Storage wrote for each file (its own number, never the
  -- client's); a shape it does not have counts nothing rather than failing
  select count(*),
         coalesce(sum(case when o.metadata ->> 'size' ~ '^[0-9]{1,15}$'
                           then (o.metadata ->> 'size')::bigint else 0 end), 0)
    into n, b
    from storage.objects o
   where o.bucket_id = 'reports'
     and o.name like uid::text || '/%';
  if n >= max_n or b >= max_b then
    raise exception using
      errcode = '42501',
      message = 'account full: reports',
      detail  = format('%s files of %s, %s bytes of %s', n, max_n, b, max_b),
      hint    = case when anon then 'an anonymous account has less room: sign in with Google for more'
                     else 'nothing was written' end;
  end if;
  return true;
end
$$;

revoke execute on function private.report_files_room(text) from public, anon;
grant execute on function private.report_files_room(text) to authenticated, service_role;

alter policy reports_objects_insert on storage.objects
  with check (bucket_id = 'reports'
              and (storage.foldername(name))[1] = (select auth.uid())::text
              and array_length(storage.foldername(name), 1) = 2
              and (storage.foldername(name))[2] ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
              and storage.filename(name) in ('shot.jpg', 'dictation.wav', 'sidecar.json')
              and (select private.session_ok())
              and private.report_files_room(bucket_id));

-- ---------------------------------------------------------- 2. the grants

revoke truncate, references, trigger, maintain on all tables in schema public from anon, authenticated;
alter default privileges for role postgres in schema public
  revoke truncate, references, trigger, maintain on tables from anon, authenticated;

-- ----------------------------------------------- 3. the words in the clear

revoke insert, update on public.vocab_sync from anon, authenticated;

-- ----------------------------------------------------------------- footer
-- What this file adds, and what any of it can read:
--
--   private.report_files_room(bucket)  counts the caller's own files in
--                                `reports` (how many, how many bytes): no
--                                name, no content; called by the insert
--                                policy only, and true for any other bucket
--
-- No column is added to a public table, so D12 lock 3 reads as it did.
