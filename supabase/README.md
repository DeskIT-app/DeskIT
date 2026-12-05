# The account server, for a sceptic

DeskIT runs exactly one server of its own: a Supabase project in
Frankfurt, on the Free plan, and the app talks to it only when you have
an account — anonymous, or your Google sign-in. What a signed-in copy
always does there is small: it keeps its own row and the account's lock
(a fingerprint, and any device asking to join), and it holds one socket
on the account's channel, which carries nothing personal. The rest is
only what you turned on: sending a problem report, syncing your learned
words and changed settings, syncing what you said. A copy of DeskIT with
no account never contacts it (the weekly update check goes to GitHub).

This folder is the whole of that server's shape. There is nothing else:
no edge function, no dashboard setting the files do not mention, and
one Realtime topic per account that carries nothing but "go and pull".

## What is in here

- `migrations/0001_init.sql` — every table, column, check, trigger,
  policy, grant, the storage bucket and the one RPC (`delete_me()`). It
  was pasted into the project's SQL editor once; every later change is a
  new file beside it, never a click in the dashboard.
- `migrations/0002_delete_me_leaves_storage_to_the_api.sql` — the RPC
  without the SQL delete on `storage.objects`, which Supabase refuses
  (measured on the first live "Delete my account"): the app removes its
  own files through the Storage API first, the RPC removes the rows and
  the account.
- `migrations/0003_live_channel.sql` — two policies on
  `realtime.messages`, so that a signed-in copy may listen and send on
  the one topic named after its own account, `user:<uid>`. What
  travels on it is the names of the stores that just changed and the
  id of the device that changed them; the rows themselves still come
  down through the tables above. No table is published to Realtime.
- `migrations/0004_account_lock.sql` — the account lock. `history`
  loses its `text` and `raw` columns and gains `cipher`: what you said
  arrives sealed under a key only your own devices hold (AES-256-GCM through
  Windows' own CNG in the app, `vault.py`). `vault` holds your cloud keys
  the same way, one sealed row per key name. `profiles.lock_id` is the
  key's fingerprint (sixteen hex characters of a hash — tells a PC
  whether it holds the right key, opens nothing). `recovery` is the
  account key wrapped under a recovery key the app generated and you
  keep (scrypt, then AES-GCM). `pairings` is a new PC's request to
  join: its public key, the first eight characters of the code it shows
  (a hint for a person reading the table: both PCs work the code out
  from the public key and never read this column), and — once a
  PC that holds the key approved it — the key wrapped to that public
  key; fifteen minutes, one use. Every opaque column carries
  `is_sealed()` (a version tag and standard base64) in place of
  `looks_like_key()`. The plaintext history rows that were there were
  deleted, not converted.
- `migrations/0005_is_sealed_within_postgres_limits.sql` — the same
  `is_sealed()` with its length cap in `char_length` instead of the
  regex bound: Postgres caps a bound at 255, and 0004's `{16,7600}`
  made the function refuse every call (measured live an hour after it
  ran, before any row was written).
- `migrations/0006_signed_out_means_out.sql` — a signed-out session is
  out at its next request, not at the end of its token's hour. An
  access token is checked by its signature alone, so "Sign out of every
  PC" used to leave every other copy working for up to an hour (measured
  live: 58 minutes, two requests to join approved in them). Now one
  function, `private.session_ok()`, looks the token's `session_id` up in
  `auth.sessions`; the Data API runs it before every request
  (`pgrst.db_pre_request`, HTTP 401 when the session is gone) and the
  policies Realtime and Storage read carry it too. It reads nothing of
  your data; a lookup costs about 19 microseconds.
- `migrations/0007_the_phone_is_a_device.sql` — a phone joins the account
  the way a second PC does. `devices.link` is what the devices need of
  each other, sealed under the account key: a device's certificate, its
  private addresses, its port. A row that does not open is ignored, so
  this server cannot add a device. `devices.session_id` is the session a
  device runs on, in the clear, so that `forget_device()` can end it: the
  one new RPC, which deletes a device's row and its session, ends only a
  session that belongs to the caller, and answers whether any session of
  that row is left: true when it ended or was over already, as on a PC
  that signed out, and false for a copy older than this file, which never
  wrote its session, so it loses its row and stays signed in, and the app
  says so. Who was forgotten is one more sealed `vault` row, named
  `forgotten`, so there is no new table.
- `migrations/0009_every_account_has_a_ceiling.sql` — no one account can
  fill the shared free database. Seven tables are counted per account, in
  rows and in bytes, by triggers that look once at each statement's own
  rows (about half a millisecond a statement, measured, however much the
  account holds); a write that would take an account past its ceiling is
  refused whole with `account full: <table>` and the app keeps what it
  could not send. A signed-in account at every ceiling holds at most about
  31 MB of the plan's 500, an anonymous one about 1.5 MB; the table of
  ceilings is at the top of the file. The counts live in
  `private.account_usage`, which no client can read or write.
- `migrations/0010_words_travel_sealed.sql` — the learned words travel
  sealed, like what was said. `vocab_sealed` holds one row per word: an
  `id` that is an HMAC of the heard form under a key derived from the
  account key, and a `cipher` sealed under the account key with the row's
  own id as the associated data, so a row this server makes up, moves or
  edits does not open. `vocab_sync`, where the words were in the clear,
  stays for the copies that are older than this file; the newer ones never
  write it, read it once (from where their own cursor stood) and delete
  its rows a day after they were written. `delete_me()` sweeps the new
  table.
- `migrations/0011_the_sealed_words_have_a_ceiling.sql` — `vocab_sealed`
  counted under 0009's ceilings like every other table.
- `migrations/0012_the_report_files_have_a_ceiling.sql` — the files in the
  `reports` bucket have a ceiling per account too, read at every upload:
  600 files and 100 MB for a signed-in account, 60 files and 5 MB for an
  anonymous one (a report is at most three files, about 1 MB with a
  recording). Past it the upload is refused with `account full: reports`.
  A file must also be one of the three the app makes, at
  `<your id>/<report id>/<name>`. The same file takes TRUNCATE,
  REFERENCES, TRIGGER and MAINTAIN away from the request roles on every
  table (no API call can use them; a table made later starts without
  them), and closes `vocab_sync` to writes: no copy from 1.0.7 on writes
  it. The rows left in it (an old account's) are not deleted by the file:
  that is the owner's call, and the statement is in its header.
- `migrations/0013_the_report_files_are_counted_one_at_a_time.sql` — the
  same ceiling read again when Storage writes the file, not only when it
  asks the policy: a trigger on `storage.objects` (for `reports` only)
  takes a lock per account, counts what the account holds, the file's own
  size included, and refuses past 0012's numbers with the same
  `account full: reports`. A policy is read before an upload and from
  committed rows only, so uploads started together, a signed upload URL
  and a copy all got past it; a trigger fires for Storage's own role too.
  The numbers live in one function the policy and the trigger share.
- `migrations/0014_the_profile_guard_is_only_a_trigger.sql` — a signed-in
  caller can no longer call `profiles_guard()`, the trigger that keeps a
  profile's `user_id`, `created_at` and `is_anonymous` honest, as if it
  were an RPC (it only ever failed there). Postgres asks for the right to
  run a trigger's function when the trigger is made, not when it fires,
  so the guard works exactly as before on every update; measured live,
  before and after, in a transaction that was rolled back. The project's
  security advisor stopped listing it.

## How to read it in ten minutes

1. **No column the server can read holds a key.** Search the files for
   `key`, `secret`, `token`, `password`: they appear only in comments
   and in the name of the check function, `looks_like_key()`. Every
   free-text and jsonb column carries `not public.looks_like_key(...)`,
   so a pasted API key, a bearer or a JWT is refused by the database
   itself. The patterns are the same ones the app's redactor uses
   (`redact.py`) — the block `BEGIN KEY-PATTERNS` at the top of 0001 is
   parsed by a test and compared with the code character for character.
   Since 0004 your cloud keys DO travel — to the `vault` table, sealed
   under your account's key, which the server never sees; that column
   and the other opaque ones (`history.cipher`, `recovery.wrapped`,
   `pairings.applicant` and `handed`, `devices.link`) carry `is_sealed()`
   instead, which admits only a version tag and standard base64.
2. **Every table has row-level security on, and every policy is
   `to authenticated` with `(select auth.uid()) = user_id`.** You can
   see only your own rows. The `anon` role — what a client holding the
   publishable key and no session is — has every privilege revoked
   (`revoke all ... from anon`), so the key that ships in the app opens
   nothing.
3. **The bucket is private.** `insert into storage.buckets ... public =
   false`, 5 MB per file, four MIME types, and three policies on
   `storage.objects` that let you touch only the folder named after
   your own user id; since 0012 an upload is also held to the app's file
   names and to a ceiling per account, counted again by a trigger when
   the file is written (0013).
4. **What syncs and what never does.** `settings_sync` is one JSON blob
   of your changed settings minus everything machine-bound (`sync.py`
   drops the keys page's fields, hotkeys, devices, folders, ports,
   positions and the privacy gates before it leaves your PC — a test
   holds the list). The blob is not sealed, so since 2026-12-05 a PC
   never takes from it a setting that steers what the app sends or says:
   the translate language, the decoder's seed words, which provider or
   model answers, the microphone on recordings, the camera, the voice, a
   question sent without a press (`sync.steers`). They still go up for
   now, so that the copies from before see no change; a later release
   stops that too, once none of those signs in (`sync.py` says when). `vocab_sealed` is one row per learned word, sealed
   since 0010: the row's name is a keyed hash of the word and its value
   opens only under the account key, so the admin can neither read a
   word nor write one a PC would take. `vocab_sync`, its plaintext
   predecessor, was written only by copies older than 0010, swept by the
   newer ones, and since 0012 takes no write at all.
   `history` holds what you dictated only if you turned the history
   sync on — sealed, since 0004: RLS separates users from each other,
   and the lock keeps the project admin from reading a row (only `ts`,
   `kind`, `engine` and `seconds` are plain, for the ordering). Audio,
   screenshots and clips have no table.
5. **Delete means delete.** The app removes your files from the bucket
   (it holds the delete policy), then `delete_me()` removes your rows
   and your `auth.users` row — which invalidates every refresh token,
   and since 0006 every access token at its next request —
   and leaves one line in `deletion_requests` with your id and the
   time. The Free plan has no backups; the owner's monthly dump and
   its retention are stated in the privacy policy.

## How to confirm the live project matches

- Studio → Database → Schema Visualizer shows the tables; Table Editor
  shows the columns; Authentication → Policies lists every policy.
- Without a login: any request with the publishable key alone —
  `GET https://eogvmcbwfthxedcltyrs.supabase.co/rest/v1/profiles?select=user_id`,
  or any other table, or the RPC — answers `401 permission denied`
  (measured 2026-09-18 right after the migration ran: profiles,
  history and `delete_me()` all refused; even the OpenAPI description
  at `/rest/v1/` is refused, because the `anon` role holds nothing).
- In the app: Dashboard → Network lists every request to the project
  with its purpose (`account`, `sync`, `history`, `report`); the Offline
  switch refuses them all.

## What the owner does by hand

The clicks that are not SQL (DISTRIBUTION_PLAN.md 8.11): create the
project, paste the migration, enable anonymous sign-ins and the Google
provider, set the site URL and the `http://127.0.0.1:*/**` redirect for
the desktop sign-in, confirm the bucket's limits, turn on MFA for the
dashboard login, add the two repository variables the keep-alive
workflow reads (`.github/workflows/supabase-keepalive.yml`).
