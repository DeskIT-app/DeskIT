-- DeskIT — the report files are counted when Storage writes them, one
-- account at a time (2026-12-06).
--
-- The adversarial review of the 2026-12-05 security audit, item X1. 0012
-- put a ceiling on the files an account holds in the `reports` bucket into
-- the INSERT policy on storage.objects. A policy is read only where Storage
-- asks for it, and Storage (supabase/storage, read at master 2ef33f3,
-- 2026-12-04; the live project's 82 storage migrations end at that tree's
-- 0081, so it runs this code or newer) asks twice per upload:
--
--   * before it reads the body (Uploader.canUpload: an INSERT as the
--     caller, rolled back), and
--   * at completion (Uploader.completeUpload), inside its own transaction
--     as the service role: an advisory lock on the object's NAME, the same
--     probe INSERT as the caller in a savepoint, then the real INSERT as
--     the service role, which bypasses row-level security.
--
-- Both read only rows that are already COMMITTED, and the name lock keeps
-- apart only two writers of the same name. So uploads of different names
-- started together all pass both reads and all commit: at the bucket's
-- 5 MB a file, 200 at once fill the Free plan's 1 GB from one account,
-- anonymous included. Two more roads end in the same INSERT: a signed
-- upload URL (`/object/upload/sign/...`), whose policy is read when the URL
-- is made and whose upload runs as the service role (asSuperUser), so URLs
-- made while under the line can all be spent later; and a copy
-- (`/object/copy`), one 5 MB upload copied to many names on the server.
--
-- What this file adds: a BEFORE INSERT trigger on storage.objects, for
-- `reports` only. A trigger fires for every role, the service role
-- included, so the ceiling is read at the write itself on every road: an
-- upload (both of its probes and its INSERT), a signed URL, a copy, a
-- resumable (TUS) upload and the S3 protocol's CompleteMultipartUpload
-- all end in Storage's INSERT (completeUpload or copyObject), with
-- `owner_id` the caller's token's `sub` (the URL maker's for a signed URL).
-- The trigger:
--
--   1. takes a transaction-level advisory lock on the ACCOUNT, the file's
--      first folder (the insert policy holds it to the uploader's own
--      uid), so two writes for one account go one after the other: the
--      second waits until the first one's transaction has ended;
--   2. counts the account's files and bytes after the lock, in a VOLATILE
--      function: under READ COMMITTED (the project's default, and Storage
--      sets no other) each of its statements reads a fresh snapshot, which
--      holds what the previous holder of the lock committed, and the rows
--      its own statement has written so far (measured: one INSERT of 61
--      rows for an anonymous account refused, of 60 taken);
--   3. refuses when the account is at its ceiling, or when the file's own
--      size (`metadata->>'size'`, Storage's number, written at completion)
--      would take it past its byte line.
--
-- The numbers are 0012's, unchanged, and now live in ONE function both
-- callers use: `private.report_files_check`. 0012's `report_files_room`
-- (the policy's function, same name and signature, so the policy is not
-- touched) keeps its checks and asks that function. Who is anonymous: at
-- completion the token is the service role's, so the trigger reads
-- `auth.users.is_anonymous` for the account; the policy reads the
-- caller's token as 0012 did (the same field, signed into the token when
-- it was made).
--
-- The refusal is 0012's: SQLSTATE 42501, `account full: reports`, the
-- counts as its detail. Storage maps a 42501 to HTTP 403 with this
-- message wherever it is raised, at a probe or at the write
-- (DBError.fromDBError), and every client since 1.0.0 marks a report whose
-- file is refused with a 4xx as failed, with the server's words. A write
-- refused at completion leaves no file to count: completeUpload's and
-- copyObject's own catch asks whether that version was committed
-- (isCommittedVersion) and, when it was not, queues the delete of the
-- bytes it had written (ObjectAdminDelete).
--
-- What changes for a person: nothing under the ceiling. At the byte line,
-- 0012 let the last file end above it (its size is not known to the
-- policy); at completion the line is now exact. A delete never fires the
-- trigger, so an account at its ceiling can still make room, and Delete my
-- account (the client's delete of its own folder, then delete_me()) is
-- untouched.
--
-- What it does not cover: an upload that never completes has no row. A
-- resumable or S3 multipart upload left half-way holds its parts (each
-- upload at most the bucket's 5 MB) until Supabase removes the partial
-- files of aborted uploads, which it does by itself; starting one is still
-- probed. The app uses neither (sb._send_report: one POST a file).
--
-- Deadlocks: the lock is keyed by two int4 (`hashtext('deskit.reports')`,
-- `hashtext(<account>)`), a key space apart from Storage's own one-bigint
-- name locks; it is taken after them, and nothing that holds it waits for
-- another account's. Inside completeUpload the caller's probe takes it in
-- a savepoint and gives it back when the savepoint is rolled back
-- (measured: 0 such locks held after it, 1 after the real INSERT); the
-- real INSERT then takes it again and holds it to the commit, and the
-- count it makes under that lock is the one that decides.
--
-- Proof and cost, measured on the live project (PostgreSQL 17.6) in one
-- transaction that ended in ROLLBACK, the file's statements first. Before
-- this file, the same shapes: the caller's 61st anonymous file refused by
-- the policy, then Storage's own INSERT (the service role) took a 61st, a
-- 62nd and a 5 MB file past a 99 MB account's line. With it: every one of
-- those refused with `account full: reports`, the detail naming the file's
-- bytes; a 0.9 MB file under the line taken; the client calls of a 1.0.10
-- PC, of the phone and of an anonymous report as before; a delete made
-- room for the 600th file again; Delete my account went through (3 files,
-- then delete_me()). The count is 1.7 ms for an account at 599 files; an
-- INSERT as Storage writes it, the trigger included, 0.66 ms in all for an
-- account at 21 files.
--
-- The 0008 rules: every new function has a pinned, empty search_path
-- (every name qualified) and is SECURITY DEFINER, because it counts the
-- account's files whatever the caller may see and reads auth.users.
-- EXECUTE on the two new ones goes from PUBLIC, anon and authenticated and
-- stays with service_role: report_files_check takes an account as an
-- argument and is called only by the two definer functions (as their
-- owner), and a trigger function is never called but as a trigger (the
-- firing role needs no EXECUTE on it). report_files_room keeps 0012's
-- grants (create or replace keeps them). `private` is not a schema the API
-- serves.
--
-- Idempotent: the functions created or replaced, the trigger dropped if it
-- exists and made again. Creating the trigger holds storage.objects
-- against writes until the commit (a SHARE ROW EXCLUSIVE lock).

-- ------------------------------------------------------------ the numbers

create or replace function private.report_files_check(account uuid, anonymous boolean, adding bigint)
returns boolean
language plpgsql
volatile
security definer
set search_path = ''
as $$
declare
  n     bigint;
  b     bigint;
  max_n bigint := case when anonymous then 60 else 600 end;
  max_b bigint := case when anonymous then 5000000 else 100000000 end;
begin
  -- the size Storage wrote for each file (its own number, never the
  -- client's); a shape it does not have counts nothing rather than failing
  select count(*),
         coalesce(sum(case when o.metadata ->> 'size' ~ '^[0-9]{1,15}$'
                           then (o.metadata ->> 'size')::bigint else 0 end), 0)
    into n, b
    from storage.objects o
   where o.bucket_id = 'reports'
     and o.name like account::text || '/%';
  if n >= max_n or b >= max_b or b + coalesce(adding, 0) > max_b then
    raise exception using
      errcode = '42501',
      message = 'account full: reports',
      detail  = format('%s files of %s, %s bytes of %s', n, max_n, b, max_b)
                || case when coalesce(adding, 0) > 0
                        then format('; this file %s bytes', adding) else '' end,
      hint    = case when anonymous then 'an anonymous account has less room: sign in with Google for more'
                     else 'nothing was written' end;
  end if;
  return true;
end
$$;

revoke execute on function private.report_files_check(uuid, boolean, bigint) from public, anon, authenticated;
grant execute on function private.report_files_check(uuid, boolean, bigint) to service_role;

-- -------------------------------------------- the policy's function (0012)

create or replace function private.report_files_room(bucket text)
returns boolean
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  uid    uuid := auth.uid();
  claims jsonb := auth.jwt();
begin
  if bucket is distinct from 'reports' then
    return true;                       -- another bucket's policy decides
  end if;
  if uid is null then
    return false;
  end if;
  return private.report_files_check(uid,
                                    coalesce((claims ->> 'is_anonymous')::boolean, false),
                                    0);
end
$$;

-- ------------------------------------------------------------ the trigger

create or replace function private.report_file_counted()
returns trigger
language plpgsql
volatile
security definer
set search_path = ''
as $$
declare
  folder text := (storage.foldername(new.name))[1];
  account uuid;
  anon    boolean;
  file_bytes bigint;
begin
  if new.bucket_id is distinct from 'reports' then
    return new;
  end if;
  if folder is null
     or folder !~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' then
    return new;                        -- no account's folder: the insert policy refuses it to every client
  end if;
  account := folder::uuid;
  -- one writer per account until its transaction ends; the count below
  -- (a later statement of a VOLATILE function) then sees every file the
  -- previous writer committed
  perform pg_advisory_xact_lock(hashtext('deskit.reports'), hashtext(account::text));
  select u.is_anonymous into anon from auth.users u where u.id = account;
  file_bytes := case when new.metadata ->> 'size' ~ '^[0-9]{1,15}$'
               then (new.metadata ->> 'size')::bigint else 0 end;
  perform private.report_files_check(account, coalesce(anon, false), file_bytes);
  return new;
end
$$;

revoke execute on function private.report_file_counted() from public, anon, authenticated;
grant execute on function private.report_file_counted() to service_role;

drop trigger if exists reports_file_counted on storage.objects;
create trigger reports_file_counted before insert on storage.objects
  for each row when (new.bucket_id = 'reports')
  execute function private.report_file_counted();

-- ----------------------------------------------------------------- footer
-- What this file adds, and what any of it can read:
--
--   private.report_files_check(account, anonymous, adding)  counts one
--                                account's files in `reports` (how many,
--                                how many bytes): no name, no content
--   private.report_file_counted()  the trigger's function: the lock, who
--                                the account is and whether it is
--                                anonymous (auth.users), the file's size
--   reports_file_counted         BEFORE INSERT on storage.objects, for
--                                `reports` rows only
--
-- No column is added to a public table, no policy changes, so D12 lock 3
-- reads as it did.
