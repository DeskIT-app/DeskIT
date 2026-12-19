# AGENTS.md — read me before touching anything

A briefing for any AI coder (or human) landing in this folder cold: what
this app is, what the owner wants, what the machine is, and where the
bodies are buried. The README holds the full story; this holds the parts
you must not learn by breaking them.

## What this is

Hebrew push-to-talk dictation for Windows: hold **Right Ctrl**, speak,
release, and a cleaned transcript lands at your cursor via clipboard +
Ctrl+V. Around that core: a repair pass that fixes misheard words, a
translate key, a punctuate key, a lookup key, a correction box that teaches
a vocabulary, a background study pass that re-examines sent dictations and learns without being asked (fast only, study.py), a second reading that re-reads every pasted dictation and proposes corrections on a card — learning only what is approved (fast only, review.py, review_card.py, overlay.ReviewCard, and a row in the dashboard's Waiting pile; it stands in for the study pass while on), a screenshot/screen-recording pair of keys, a webcam key
that takes a photo into the same editor, a phone endpoint, a hold that
keeps the machine awake for as long as the app runs and a key that puts
the screens off and keeps them off so the phone can drive it through
Claude (awake.py, Settings › General › Awake, `ctrl+alt+n`), a notify
door (notify.py, `POST /notify`, a cue and a STACK of cards that waits —
newest on top, anchored by its bottom edge so a long message grows
upward, nothing times out, a finish HELD until its session has been
quiet for `[notify] quiet_s` when that is set (it ships at 0 since the
afternoon of 2026-09-05: the card the moment Claude stops), a finish
said in ONE SENTENCE since 2026-09-21 — the hook sends the whole
message, Groq writes the sentence (notify.Summary, `[notify]
summarize`, qwen3.8-27b with no thinking, 0.2-0.5 s measured, the
head and the tail of a long message, never stored), the card waits for
it at most `summary_wait_s` and is the old card when the answer is
late, the key missing or the cloud-text gate shut — and only the
`[notify] interrupt` kinds ringing — with reminders, `ctrl+alt+m` to
dismiss them
all, a × per card, a Clear all pill above the column once two are
waiting, and a click on a card to go to whoever sent it — how
Claude Code says it is done, and, through the Windows toasts the desktop
app raises, how Cowork does too: notify_watch.py, `[notify] watch`; the
unread ones are rows in the dashboard's Waiting pile), a report key that files the owner's own
bug list with the evidence already attached — where he was, the last
dictation and a pinned copy of its audio, a screenshot of the screen a
moment before he asked, the settings that explain a bad transcript —
and is read in the owner's master app (problems.py, `ctrl+alt+r`,
problem_card.py for the card's face, a preview of everything that
would leave this PC before any of it does). **Reading the reports
back is not a surface of the product**: the Problems place, its
Reopen / ✕ rows and the Saturday routine's questions left the desk
on 2026-10-01 (MASTER.md §8, `dev\master`), so what a person has
is the key, the button on Home and the card. The owner reads his own
and other people's in the master. Also: a **shelf** and a
**dashboard**.

**The shelf** (`ctrl+alt+d`; shelf.py, shelf_card.py, `skin\shelf.py`,
`[shelf]`) is a panel beside the status dot holding the state, the pile
of things waiting for an answer, the last dictation with Copy, the
screens and one door to the window. **It opens only on the key press; the
same press or Esc closes it; never on hover, never on passing the
corner** — that is the owner's rule, verbatim, and it is what the corner
being predictable depends on. Settings, the keys and the history are
deliberately not on it: those are things you sit down to. Since
2026-09-07 there is a fifth door out of it: **a press of a mouse button
anywhere outside the panel closes it** — his ask, verbatim, "if I press
outside of it, like on Google or something, the small tab that opens
when I press the dot will disappear, so I will not need to press the dot
again or the X". Two things about how that is done are load-bearing and
both are in shelf.py's docstring: the window is `WS_EX_NOACTIVATE` and
never has the focus to lose, so it is a GetAsyncKeyState poll and not a
focus event; and the STATUS DOT'S OWN SQUARE is spared, because the dot
is already a toggle and letting the watch see that press would close the
panel and let the dot reopen it in the same click.

**The dashboard** (`dashboard.py` + `ui.py` + `widgets.py`) is four
places along a 56 px top bar — no rail, since 2026-09-07:

- **Home** — a summary and nothing else: one title line and a second
  line saying whether what you can see is all of it, one card as tall
  as its rows holding the newest THREE of the merged pile (notify
  unread + review pending + problems open + questions pending), a band
  of five door tiles under it — always all five, whatever is waiting,
  each with what its place is holding and the whole tile the way in —
  one line each for the rest of the day, a fixed footer of facts. It
  fits without scrolling AND without a hole: the band takes whatever
  room the pile is not using and the ground under it lands the day on
  the footer rule, so the page is exactly PAGE_H whether nothing, two
  things or more than fit are waiting (a test holds all three).
- **Corrections** — every pending proposal of the second reading, with
  the vocabulary panel beside it.
  (**Problems** was the third place until 2026-10-01 — his reports,
  the routine's questions and the git card's Restart / Push / Undo.
  All three were owner-only and all three are in the master app now;
  the band of doors on Home is four tiles.)
- **Said** — `transcripts.log` read back (history.py), search, filters,
  SAID_PAGE rows at a time behind a Show more.
- **Keys** — the bindings lit on a drawn keyboard (keycaps.py); click a
  cap, or press a real key, to see what it does and rebind it.
- **Settings** — eight tabs since 2026-09-22: General, Dictation,
  Screen, Messages & sounds, Phone, Account, Privacy, About
  (settings.py: TABS names the forty-odd lines the screen draws, with
  their plain words; every other line of defaults.toml is a measurement
  the developer edits in the file and the screen never shows — the
  owner, 2026-09-18: "I am the user; you are the developer". A path is
  named by exactly one tab, a test holds it). `dashboard.LAYOUT` says
  what each tab draws and in what order, cards and rows together.
  General is this computer and this screen (the dot, the microphone,
  the two save folders, Start with Windows, updates, Awake), Dictation
  the words (the engine, the speech model and the graphics card, the
  switches), Messages & sounds what other programs say here plus every
  cue, Account the sign-in, the two syncs and the lock, Privacy the
  keys, the gates, the connections and what is kept, About the version,
  the papers and the app's own files. His brief: "I was looking for
  where the videos and the pictures are saved and could not find it …
  either put them all in General, or make more tabs at the top". No
  sentences, no "Everything", no fold, no Text/Cards/Speed tabs — each
  removed on the owner's word.
- **The bar's buttons follow the state and nothing else**
  (`_paint_bar_buttons`, `deskweb.Model._bar`). Model off: Start, with
  Screens off beside it — it asks for no model, so since 2026-11-06 it
  stays for as long as an app answers (`screens_up`). Model on or
  paused: Pause (Resume) and Stop, with Screens off between them. His
  rule, 2026-09-07, and he gave it twice. A standing pause outranks the
  model's word: the button says Resume, because the keys are dead until
  it lifts. Stop used to ARM — the first
  press only turned the word into "Stop again" — and he read that word,
  could not tell what it was for, and asked for it gone. Do not put a
  confirmation back. The 25 seconds of model loading it was paying for
  are guarded by the LAYOUT now: Pause keeps the right edge of the bar in
  every state so the key he presses all day never moves, Stop sits 168 px
  away at the far end of the group, and Stop is not drawn at all while
  there is nothing to stop. The shelf's Stop still arms — see
  `main.App._shelf_stop`, and the note there for why.
  **Since 2026-09-18 Stop unloads the MODEL, not the process**
  (`main.App.unload_model` over the pipe verb `unload`; Start with the
  process up sends `load`): the speech model, the microphone stream and
  the learning engines go, `transcribers/off.py` stands in, and the
  hook, the dot, the cards and every key that needs no model keep
  working — `hotkey.set_dictation_off` refuses only the hold keys with
  `MODEL_OFF_WORDS` (`MODEL_LOADING_WORDS` while it loads).
  status()["model"] is on/off/loading/unloading; the chip says Model
  off and the bar reads Start and Screens off.
  **No start makes a key wait for the model** (2026-11-06, his report:
  "features like taking a screenshot, sleep mode ... need no model at
  all, and they are not available until the model loads", and "they
  must work with the model on as well as off"). The load used to happen
  inside `App()`, in front of `app.start()`: the hook, the cards and
  every pipe verb but `status` did not exist for those 25 seconds, on
  every start with `[local] load_at_start` on, which is the default. So
  `main()` always builds `App(cfg, model=False)`, and
  `app.start(then_load=True)` loads behind the live keys on the same
  thread Start uses (`load_model(at_start=True)`: the room keeps its
  say, main()'s splash is handed over and lands in the dot). Measured
  on the real `main()` with the real model: the pipe answers at 1.2 s,
  the hook is up and Screens off works at 1.9 s, with the model still
  loading. The heartbeat that stands in for the hook lost 139 ms at
  worst to the load (15 ms to the imports), against the 300 ms Windows
  allows. The warm-ups wait for the load (`_load_settled`), so the
  language models still go on the card second; a quit under a load
  waits for it (`stop()`, the process would die inside the GPU driver).
  What needs the model is only what turns speech into text: the hold
  keys, the latch, the phone's dictation, a SPOKEN question to the ask
  card, the second reading's reading and the study pass. Answering a
  proposal does not (`_absorb_decisions`), moving the dot does not (it
  comes up for the move), and a new key asks for the model only if it
  turns speech into text: `dev\user_sim.py` presses every tap key the
  app binds in all three states.
  The whole
  process quits from Settings > About > Quit DeskIT or the shelf —
  never from the bar's Stop, a start-up included: the first version
  quit there, he pressed Stop at "Starting" to try the unload and the
  app died under him (22:19). His words: "many things don't need the model — screenshot,
  screen recording and a few more — make those work without it."

  It went nine rail rows -> four places -> three -> six, every step on
  his word. Do not re-litigate the count without one.

Everything is documented, with measurements, in `dev/README-dev.md`
(the owner's working notes — the root `README.md` is the public front
page since 2026-09-18 and ships in `app\`) and `config.toml`.

**There is ONE version of the app.** There were two — `classic` (local
gemma3:12b repair, ~5 s) and `fast` (repair sent to Groq's free API first,
~0.3–0.6 s) — switched by a `Versions.vbs` launcher, the dashboard, or `versions.py`.
All of that was removed on 2026-09-08 on the owner's word: "I want only to
be on this version that is already running." `classic` had been absent
from the machine for a fortnight and the trunk sat BEHIND the branch he
ran, so the only trip left was backwards. `versions.py` is now one
function returning the branch name.

The old invariant — both branches committing a byte-identical
`config.toml`, and every shared file mirrored across — is retired with the
switcher. **Do not restore it, and do not mirror anything to `classic`.**
The fast repair pass survives as a setting, not a version:
`[polish] prefer = "groq" | "cerebras" | "ollama"`, where `"ollama"` is
exactly what classic did.

## House rules — what the owner actually wants

1. **All-free, forever.** No paid APIs, no credit card, no trials. Free
   tiers only if genuinely generous (Groq: yes, no card, ~1,000
   requests/day). Cerebras looked free in docs and wasn't — verified live
   (HTTP 402 on every model) before being demoted. Verify money claims on
   the wire before recommending them.
2. **Audio never leaves the machine.** The one cloud leg sends
   transcript *text* to Groq; the owner accepted that trade knowingly.
   Since 2026-11-27 the code holds it too: the "In Google's cloud" speech
   engine (transcribers/gemini.py) is gone, a file that names it reads as
   local (`config.RETIRED_BACKENDS`), and net.py has no purpose that could
   carry a recording to a provider. (A problem report carries the
   recording only when the person ticks it on the preview.) ASR
   stays local even though cloud Whisper is marginally faster — Hebrew
   quality of the ivrit.ai fine-tune beats generic models, and privacy wins
   ties. **One exception, on the phone only, and on the owner's word
   (PHONE_LINK_PLAN.md stage 2b, 2026-11-06 and 2026-11-11): the cloud
   backup.** When no PC of the account answers within about a second, the
   keyboard sends that recording to Groq (Gemini if it is the only key) with
   the person's OWN key from the account. It is on unless turned off, and
   the yes is the phone's own (the one-time screen's Done, or the switch in
   the phone's Settings; `Backup.WORDS_VERSION`); the desk's `cloud_audio`
   gate never reaches it, and the desk only shows the switch, read from the
   phone's row. The line says "from the cloud" on every dictation that went
   that way. Afterwards the recording is deleted on the phone and only the
   TEXT goes on to the PCs, sealed, through the account's history store,
   marked `phone-cloud`. A PC never sends audio anywhere, and nothing about
   this changes that. **And the relay (stage 3, Q1, his "also through the
   account", 2026-11-11):** away from home the phone's recording crosses the
   account's own private Realtime topic to the person's own PC, in pieces,
   each sealed under the account key (relay.py, Relay.kt), and the PC's
   text comes back the same way. The server carries sealed bytes and their
   sizes; no provider hears it; it is the PC's model. `[server] away`, "Also
   from outside home" on Settings > Phone, on unless turned off.
3. **Never rewrite the user's words — enforce it in code, not prompts.**
   The repair pass's `_is_safe()` diffs every reply word-level and throws
   away rewrites (>±15% growth). Punctuation is letter-for-letter checked.
   Any new feature that touches user text gets the same treatment: a
   prompt asking nicely is not a guarantee.
4. **Measure, don't assume — and write the measurement down.** This repo's
   comments are full of numbers ("76 s cold vs 2.5 s warm", "WER 17.9% ->
   13.9%"). Decisions without measurements got reverted. Use
   `dev\measure.py --benchmark`, `recent\` recordings, `transcripts.log`, and
   leave your own numbers behind.
5. **~1 s from key release to text** is the target. The pipeline:
   local Whisper (~0.4 s) -> vocabulary swap (instant) -> Groq repair
   (<0.6 s) -> paste. Latency work must not regress rules 2–4.
6. **`config.toml` comments are load-bearing.** Most lines carry
   measurements. Edit it programmatically ONLY through
   `config.set_values()` (line-wise editor that preserves comments); a
   TOML round-trip would delete hours of work. `settings.py` reads the
   file for the Settings place: a `groq | gemini | ollama` at the front of a
   comment is that key's menu, and the comment is what the search box
   finds a line by. Since 2026-09-18 the place draws ONLY the lines
   `settings.TABS` names, in the plain words written there; a new key
   is the developer's unless a person has a reason to change it, and
   then it gets a `Friendly` row on the tab it belongs to — never a
   section of the file drawn whole. (The file is called
   `defaults.toml` now — this rule predates the split. `migrate.py`
   renamed the old single file to `config.legacy.toml` and the app reads
   `defaults.toml` + `settings.toml` + `state.json` since; checked on
   this machine 2026-10-02, no `config.toml` exists. The measurements
   are in `defaults.toml`, his own choices in `settings.toml` over it.)
7. **Do not end a turn mid-task to report progress — every turn end
   rings the owner's desk.** Claude Code fires its Stop hook at the end
   of EVERY assistant turn, and that hook is the notify door
   (notify_hook.py): a "now I will do X" lands as a card, a three-note
   cue and two reminders, exactly like a real finish. Counted
   2026-09-05 off `notify.json` / `notify.log`: 87 of the last 100
   cards were per-turn finishes ("Claude finished"), 52 of them from
   ONE session, and only 5 were the permission prompts he actually
   wanted; the median gap between finishes was 170 s, the shortest 3 s.
   The door can hold a finish until its session has been quiet for
   `[notify] quiet_s` — but that ships at 0 since the afternoon of
   2026-09-05, because the morning's 60 s hold never once released
   early (26 of 28 held finishes were shown exactly 60 s late, 2 were
   retired by a newer turn) and the owner wants the card the moment
   Claude stops — and lets only the `[notify] interrupt` kinds ring.
   No door can tell a finish from a progress note — only the session
   can, and with the hold off every turn you end is a card on his
   screen at once. So finish the job and report ONCE, at the true end.
   When you genuinely need an answer, ask once, at the point you need
   it, and batch the questions into that one message. A permission
   prompt and a question are the only things that should reach him
   mid-task. This binds Cowork and cloud sessions working on this repo
   too: their toasts come in through the same door (notify_watch.py,
   `[notify] watch`) and land on the same desk.
8. **Every test run happens on a hidden desktop — while he is at the
   machine the command is `.venv\Scripts\python.exe tests_quiet.py
   --no-screen`.** His words, 2026-09-07: "מהיום אני רוצה שאת כל הטסטים שאתה עושה לעשות בשולחן נסתר כמו שאתה עושה עכשיו, זה נהדר ולא קופץ לי על המסך" —
   from today, do every test on a hidden desktop the way it is being
   done now; it is excellent and nothing jumps onto his screen.
   `tests_quiet.py` starts `tests.py` — and then `dev\tests_ops.py`, the
   owner's half of the suite since PR 8 — on a SECOND Windows desktop
   object (`CreateDesktopW` + `STARTUPINFO.lpDesktop` + `CreateProcessW`),
   so every window the suite stands up — cards, the dashboard, overlays —
   is born where nobody is looking. Sixteen tests cannot live there and
   are named in `tests.NEEDS_SCREEN`: the ask card grabs the
   display with `ImageGrab`, the drag tests move the REAL mouse. Without
   `--no-screen` those sixteen run in the OPEN at the end, which is
   about fifteen seconds of windows over his work with his pointer taken
   — exactly what he is objecting to. `--no-screen` skips them outright
   and the whole run is invisible. The price is that its exit code then
   covers only what ran, so the plain `tests_quiet.py` still has to
   happen once before shipping: when he is away from the desk, and only
   after saying so. `.venv\Scripts\python.exe tests.py` is the product
   suite in the open — never reach for it while he is sitting there;
   `tests.py --no-screen` is the same minus the sixteen, and is what
   the product CI runs (`.github/workflows/ci.yml`).

   **And the user, simulated — `dev\user_sim.py` (2026-09-18, his ask:
   "you test through the code, not through use; build a tool that
   behaves like a user — Start and then Stop right after is not
   if/else").** A REAL `main.App` (fake speech backend, a second of
   pretend load, the paste and the clipboard stubbed, no singleton, no
   pipe, silent) driven at a person's pace: the desk's buttons through
   the pipe verbs the desk sends, the keys through `machine.handle`,
   its scenarios in the order a person meets them, one table at the
   end. Its first run caught a `--no-model` start dying in `__init__`
   (a line that read `self.dot` before the dot existed) that no unit
   test saw. Run it hidden after any change to start/stop/load/unload,
   the dot, the hook or the bar: `.venv\Scripts\python.exe -c "import
   tests_quiet as q, pathlib; q.run_hidden(r'.venv\Scripts\python.exe
   dev\user_sim.py', pathlib.Path('.'))"`.

   The rule is not only about the suite: `tests_quiet.run_hidden(command,
   cwd, desktop=...)` is importable, and any probe, screenshot or
   throwaway script that would put a window on his screen goes through
   it. **AND IT MAKES NO SOUND.** He said both halves again on
   2026-09-08, after a screenshot driver put a second dashboard on his
   screen: "when you're testing the app, please do it only in a
   different monitor, like in a hidden monitor, so it will not appear on
   my screen — if you can, also mute it". A hidden desktop hides the
   WINDOW and not the beep, so a driver silences itself at the source,
   before it imports anything of the app's: `winsound.PlaySound` and
   `winsound.Beep` to no-ops (`cues.play` is winsound), and
   `tk.Misc.bell` with them. And moving the window off-screen is not a
   substitute for the hidden desktop — it does not even photograph:
   PrintWindow gave back a dashboard half-painted with the screen it had
   been dragged over (2026-09-08).

   **The sixteen have their own hour now, and you do not have to ask him
   for it.** `--no-screen` was days old before anyone noticed that the
   sixteen it skips had therefore not run at all, so there is a Windows
   scheduled task at 02:55 (`nightly.py`, `nightly_tests.ps1`) that runs
   the WHOLE suite — `tests_quiet.py` with no flag — while nobody is
   here. It asks on screen first and **no answer means RUN**: he
   rejected an idle check because "מישהו יקום באמצע הלילה לשתות והבקבוק
   ייפול לי על המקלדת ואז היא תחשוב שאני כאן", a bottle on the keyboard
   looking exactly like him being present and cancelling the run in
   silence. A clean night files nothing; a failing one leaves one report
   on the Problems place for Saturday. None of that changes what YOU
   type while he is at the desk: that is still `--no-screen`, every
   time.

9. **How a change travels — the owner's process since 2026-09-20 ("I want
   to work the way the outside world does").** A change is a BRANCH, not a
   commit on main. On the branch: the code and its tests, CI green. Then
   the owner tests it in his Dev copy — he closes the Dev desk (X) and
   opens it again from the shortcut; that IS the new code, nothing to
   install; `main.py --setup` shows the wizard again. He says "works" →
   a pull request → merge to main. A RELEASE is a separate act, on its
   own rhythm (weekly is the plan): tag `vX.Y.Z` on main, release.yml
   builds the installer on GitHub — never from this PC, never from
   unpushed code — and the draft is his to publish. **Before he
   publishes it, the draft's feed is signed on his PC:
   `dev\sign_release.py --sign vX.Y.Z`** (since 2026-11-27, update_sig.py):
   it downloads the draft's `latest.json`, signs its exact bytes with the
   key only his Credential Manager holds (`DeskIT.dev/release-signing-key`,
   made once by `--new-key`, which also wrote `update_key.py`), uploads
   `latest.json.sig` beside it and reads both back; `--verify vX.Y.Z`
   checks any release. Since 2026-12-05 (audit U1) it signs only what
   release.yml built from main: before it reads the key it requires the
   draft's installer and APK to be the SHA-256 the feed names, their
   build attestations from release.yml at that tag, and the tag's commit
   on origin/main, and prints them (`--check vX.Y.Z` is the same, signing
   nothing). Losing or leaking either key, and where to keep them:
   `dev\SIGNING_KEYS.md`. A draft published unsigned is a release no
   installed copy will install: Home tells every one of them to download
   it from the website. It refuses a published release and refuses
   under DESKIT_SUITE, and release.yml refuses to build a tag while
   `update_key.py` still holds the placeholder (`--check-pinned`). Lose
   the key and that website row is the recovery, with nothing else to
   it. **The phone keyboard rides on the same tag** (since 2026-11-28):
   release.yml's `keyboard` job builds the APK unsigned and its `signing`
   job signs it with the key `dev\keyboard_key.py --new` made once — the
   keystore in `Desktop\Organized\Projects\DeskIT-keys`, outside every
   checkout; its passphrase only in Credential Manager as
   `DeskIT.dev/keyboard-keystore-passphrase`; both on GitHub as the secrets
   `ANDROID_KEYSTORE_B64` / `ANDROID_KEYSTORE_PASSWORD` — and refuses any
   certificate but `android\release-cert.sha256`. The asset is
   `DeskIT-keyboard-<v>.apk`; its address, digest and versionCode are in
   latest.json before he signs it. **Never make a second key**: Android
   installs an update only over the same one, so a new key means every
   phone uninstalls. Its two backups are his (`--backup <folder>`), and
   `--restore` brings it to a new PC. In a week that
   touched the installer, the wizard or the updater, a pre-release first
   (`vX.Y.Z-beta.1`, marked Pre-release, `releases/latest` untouched): he
   installs it over his copy like a customer would, walks it, then the
   real tag on the same code. The Dev copy is for changes; the installer
   is for releases; a local build (`packaging\build_local.ps1`) is for
   looking at the installer's own pages, not for shipping. How to brief a
   change, in his words: what he saw, what he wants instead, and how he
   will know it works ("I fix a word on one PC and see it on the other
   within a minute") — never where in the code.

## The machine

- Windows 11, Python 3.11 venv at `.venv\` (stdlib-first: cloud APIs go
  through plain HTTP in `net.py`; avoid new pip dependencies).
- GPU: 16 GB VRAM. Budgeted: two Whisper models (~6 GB) + gemma3:12b
  resident in Ollama (~8.5 GB). Adding model residency means evicting
  something — check `nvidia-smi`.
- Mic: Arctis 7 headset, 16 kHz mono WAV everywhere — pinned by NAME,
  never by index: `audio.device = "Headset Microphone (Arctis 7 Chat),
  Windows WASAPI"` in `state.json` (a state key, the top layer), and
  `defaults.toml` ships `device = ""` with a comment forbidding indices.
  This line used to say `device index "1"`, and on 2026-10-02 index 1 is
  the same headset through MME at 0.18 s of input latency against
  WASAPI's 0.01 s (index 14 that day; indices move between boots).
  Anyone who trusted the old line moved dictation onto the slow path.
- Ollama at `http://127.0.0.1:11434` — **127.0.0.1, never localhost**
  (localhost resolves ::1 first and costs ~2 s of refused connection).
- Google sign-in: Supabase's Google provider uses the OAuth client "DeskIT" in Google
  Cloud project `deskit-509015`. **In production since 2026-11-29**: External, scopes
  email + profile only, no logo, branding unverified (Google shows the redirect host, not
  the name). Until that day it was in Testing and only the owner's own address could sign
  in, so no stranger could. What keeps it open: the support email is the DeskIT Support
  Google Group (deskit-support@googlegroups.com, never a personal address), and the home,
  privacy and terms links are the Pages site (`deskit-app.github.io/DeskIT/`, `/privacy`,
  `/terms`) on the authorised domain `deskit-app.github.io`, which Google accepts. Moving
  or renaming `docs/privacy.md` or `docs/terms.md` breaks the links Google shows. A logo,
  more than 10 domains or a sensitive scope would send the app to Google's verification.
  A console field marked "Invalid domain" can simply be empty: check on Save.
- Keys: Windows Credential Manager first (`<prefix>/groq`, `<prefix>/gemini`
  — `main.py --set-key groq`, `--keys` lists what is where; the prefix is
  the COPY's own since 2026-10-04: `DeskIT.dev/` in this checkout,
  `DeskIT/` for the released app, website, winget and Store alike), then
  `DESKIT_GROQ_API_KEY` / `DESKIT_GEMINI_API_KEY` in the environment, then
  the gitignored `.env` beside `main.py` — read in THIS checkout only
  (portable/developer mode). `secretstore.py` is the one reader; every
  client asks it through `apikey.py`. `CEREBRAS_API_KEY` and
  `GOOGLE_API_KEY` are no longer read at all. Gemini: translate (after
  Groq since 2026-11-27) / punctuate / lookup / ask-the-screen pool, never
  dictation, 20 req/day/model; Groq: repair pass, ~1,000 req/day. The phone token is `secrets\phone_token.bin` (DPAPI), moved
  there from `server_token.txt` on the first start after 2026-09-17.
- Network: every outbound request leaves through `net.py` — `request()`
  / `post_json()` / `open()` (streamed), each with a `purpose` from
  `net.PURPOSES` and, for a cloud host, `secret="groq"` / `"gemini"` by
  NAME; `net.py` looks the value up, attaches it in that provider's
  header and never sends it anywhere else (`SECRET_HOSTS`). Hosts are
  the frozen `net.ALLOWED_HOSTS`; anything else is `EgressRefused`
  before a socket opens. One row per call — host, purpose, bytes,
  status, secret name, never a body or a URL — in `net.rows()` and
  `network.log` (gitignored). A test stands in for the wire at
  `net._connect` (tests' `_FakeRaw`). Gemini is `gemini_pool.Client`
  (REST, plan 5.6): `generate(model, parts, system=, temperature=,
  thinking=)`, `list_models()`, `APIError` with Google's message and the
  parsed body; the SDK is gone.
- Consent: nothing personal leaves until the person said so. `privacy.py`
  holds six gates (`cloud_text`, `cloud_audio`, `cloud_screenshots`,
  `account`, `report_upload`, `settings_sync`) that open ONLY through
  their consent card (`privacy.grant`) — never a settings write, never a
  config edit — and two switches (`update_check`, `offline`).
  `cloud_audio` is RETIRED since 2026-11-27 (`privacy.RETIRED`): the
  Gemini speech engine left, net.py has no `transcribe` purpose, and the
  gate never opens, never asks and is never granted again — it keeps its
  record so Settings > Privacy can Withdraw an old yes. A cloud
  constructor's first line is `privacy.require(kind)`; `net.py` asks
  again per request. `consent.json` beside the settings is the record;
  the Settings page's Privacy tab shows it and offers Withdraw. The
  card (`consent_card.py` words + `overlay.ConsentCard`) opens on the
  first key press that needs the cloud — a controller wraps the press
  in `privacy.pressed()`; outside one a refusal is silent. From a
  terminal: `main.py --consents / --consent KIND / --withdraw KIND`.
  Tests open a gate with `_consented("cloud_text")` — in the scratch
  home, never in the owner's file.
- **There is no owner-only surface in the product any more** (since
  2026-10-01, MASTER.md §8). It used to be a `paths.DEVELOPER` branch
  inside the app — the git block, the routine's questions and
  `problems.md`, the nightly tests' Stop button, the Read-aloud tab,
  `--benchmark/--study/--review` — and a flag is not the same promise
  as absence: he was testing a desk no user had. Each one is in the
  master app (`dev\master`) or in `dev\` now, and
  `test_the_product_has_no_owner_surface_left` says so by name. A new
  owner tool goes in `dev\`, never behind a flag in a product module.
  The `[tests]`, `awake.vitals_minutes`, `notify.watch` and
  `study.read_*` rows stay in `defaults.toml` and on nobody's screen
  — his own included (2026-09-18: "I am the user; you are the
  developer"). What `paths.DEVELOPER` still decides is NOT a surface:
  the portable layout, `OWNER_DATA`, the `.dev` mutex/pipe/AppUserModelID,
  autostart refusing here, updates that look and never
  install.
- Logs: `app.log` never quotes dictated text, a learned pair, the phone
  link or a key — counts and names only (D8); the words live in
  `transcripts.log` (`OK`, `POLISHED`, `LEARNED`, `STUDIED`, `REVIEW`…),
  which `[history] keep_days` prunes on a stranger's copy and NEVER on
  this checkout (`paths.OWNER_DATA`). Anything that leaves in a report
  goes through `redact.redact` / `redact.walk`. One event is ONE physical
  line there since 2026-12-05 (audit I1): a message holding a line break
  is written escaped, its stamp followed by ` \| ` instead of ` | `
  (`history.one_line`, `history.LineFormatter`); a script that reads the
  file itself reads it through `history._records`, or `\n` is text to it.
  A model's reply never brings a line break, tab, control or invisible
  mark the text did not have (`cleanup.no_new_marks`, at the gate of
  polish, punctuate and translate — L1), and a Windows tool is started by
  its full path (`paths.system_tool` / `powershell` / `nvidia_smi`, W4).
- The app runs windowless under `pythonw.exe`, single instance enforced by
  a named mutex (`singleton.py`); status in `app.log`, everything ever
  dictated in `transcripts.log`. Both logs are plaintext and private.

## Traps we already paid for — do not re-arm them

- **No module but `net.py` imports a transport.** `urllib.request`,
  `urllib.error`, `http.client`, `httpx`, `requests`, `socket`, `ssl` —
  `test_only_net_imports_transport` greps for them, and the grep is the
  proof a stranger runs (plan 5.10). Need a new host? Add it to
  `net.ALLOWED_HOSTS` in its own commit; a new reason? `net.PURPOSES`.
  Never pass an `Authorization` header to a remote host yourself —
  `net.py` refuses it; pass `secret=<name>`. Loopback is the exception
  (the hook's phone token). An HTTP error status is a RETURN, not an
  exception: check `status`, read the body; `net.NetError` is the
  connection failing, `net.EgressRefused` the door staying shut.
- **This checkout's transcripts, recordings and `corpus\` are training
  data, not app data.** Never delete, prune, rotate away or "reset"
  them here: `paths.OWNER_DATA` guards `history.apply` and
  `migrate.reset_targets`, and any new wipe must honour it. A reset
  on 2026-09-17 removed 72 read-aloud clips (29.6 min of the owner's
  voice with vouched text) that cannot be re-recorded. List every
  delete a change performs on this machine BEFORE it lands.
  **It took more than the read-aloud clips, and the numbers built on
  what it took still circulate.** Checked 2026-10-02: the oldest file in
  `corpus\` is from 2026-09-17 17:54 and the first line of
  `transcripts.log` from 16:59 the same day — the whole corpus and the
  transcript history went with it. So the "69 gold clips" that
  `rolling.py`'s WER table (2026-09-13) and the model-swap comparisons
  were measured on no longer exist; the 52 gold clips in `corpus\` today
  are a DIFFERENT set, labelled a different way (the `raw`/`text` trap
  below says how).
  Re-running one of those measurements on today's corpus measures
  something else, silently.
- **A product module never imports an owner module at the top.**
  `nightly`, `questions`, `answer_card`, `tests_quiet`, `inbox`,
  `weekly_review`, `dev_git` (`tests.DEV_MODULES`) are not in the build
  (plan 7.4), so `import nightly` at the top of `dashboard.py` was a
  copy that could not open its window. Reach for one inside the
  function only the owner's surface calls — `dashboard._nightly()`,
  `main._questions_mod()` — and let `paths.DEVELOPER` decide whether
  that function runs. `test_product_suite_imports_no_dev_modules`
  imports every product module with those names blocked.
- **A privacy gate is not a setting.** Never add `privacy.<gate> = true`
  to a config write, a wizard, a migration or a test fixture as a way
  to "turn the cloud on" — `config.save` refuses it, and the honest way
  is the card (`privacy.grant`, or `_consented(...)` in a test). Warm-ups
  at start-up must swallow `ConsentRequired` like a missing key and open
  nothing; only a key press the person made may open a card.
- **The web desk's window is the one network door that is not `net.py`,
  and a browser netlog cannot see all of it.** WebView2's browser
  process also resolves and connects through WINDOWS' own code: on
  2026-10-23 a clean netlog and `--host-resolver-rules` hid two TLS
  connections to substrate.office.com that each of 6 starts after a
  first one held (Edge's OneAuth sign-in through WAM; encrypted, so not read —
  msedge.dll's strings put the Windows account's profile and photo
  there); `msOneAuthWAM` in `webdesk.BASE_ARGS`
  stops it, measured to 0 sockets over 15 minutes. After a runtime
  update or any flag change, re-run `dev\web_census.py` (every socket of
  the window's own process tree, from Windows' table, hidden) — and
  never count another program's msedgewebview2 as the desk's: six
  others run on his PC, and explorer.exe holds 40.99.44.x itself. The
  release CARRIES the web desk (its five packages in the lock, the pages
  in `app\web\dist`); whether it opens is one line, `deskweb.LAUNCHED`.
- **The phone's door is the one way in, and a test must never open it for
  real.** A bind on every interface raises Windows' firewall dialog on his
  screen, so `server.PHONE_BIND` is loopback under `DESKIT_SUITE`, and
  `server._asked` keeps a marked process off 8756 and 8766, which are his
  running app's (`dev\user_sim.py` carries the mark too). `phone.py` asks
  `paths.SECRETS_DIR` at every use and never builds a path at import: the
  suite moves that folder at run time, so a constant stays the checkout's
  real one, and one run wrote a key beside the code that way on 2026-11-06.
  `load_cert_chain` on an encrypted key with no password callback waits on
  the console for ever; it hung a probe. `phone._lock` is never held across
  the network: `view()` takes it for the desk's poll on the pipe, and
  `refresh` and `publish` used to read and write the account under it. **And
  it, with `App._doors_lock`, is always taken BEFORE `sb._lock`**, so nothing
  that can run with `sb._lock` held may touch either: `sb.SIGNED_OUT_HOOKS`
  come that way from a refused refresh (`_fresh` holds it across `_refresh`,
  `_account_gone`, the hooks), which is why `App._phone_signed_out` only
  starts a thread. Run inline it deadlocked with the desk's poll, with
  status() and locked() behind them and the pause key on the keyboard hook's
  thread. `sb.ACCOUNT_HOOKS` and `sb.FORGOTTEN_HOOKS` never come with it held,
  and `settle_left` needs the second to run where a failure can be seen.
  `test_a_refused_refresh_beside_the_desks_poll_is_no_deadlock` drives the real
  thing on locks that give up. Only a missing file makes a new key
  (`phone.identity`): a read that failed must not cost every phone its pin. A
  leaving's certificate goes in `App._phone_forgotten`, which
  `App._settle_left` runs before the door binds at start, because the
  worker's first turn is 30 s off. It may run twice, and `sb.write_link`
  refuses until it is done, so nobody has seen the first run's certificate.
  The door is built for whoever
  downloads this, on any network: the addresses come from the adapters, the
  port from wherever it landed, the firewall's profile from Windows at the
  press. `test_the_addresses_come_from_the_machine_on_any_network` refuses
  an address in the code, and a fact about one home is a test case, never a
  constant.
- **sb.py's memory of the lock starts empty in every process, and a
  button can be pressed before anything fills it.** `sb._lock_state` is
  "" at import; the worker's first account pass, 30 s after start, is what
  makes it "have". Settings > Phone draws its rows, a Forget beside each,
  from the kept rows and the key on the disk (`phone.view()`), so the
  button is live from the first second, and `sb.forget_device` refused a
  press in those 30 s as "this PC does not hold the account's key". On
  2026-11-28 he opened the app, pressed Forget after 18 s and again after
  27 s, read "that did not go through (AccountError)" twice, and
  network.log had not one request between the socket and the pass at
  31 s; the same press nine minutes later went through. A press now looks
  at the lock itself, in the pass's order (`sb._key_for_a_press`: the
  lock, then the forgotten list), and a failure names its reason on the
  card and in app.log (`main.App._phone_forget`). Anything new that a
  person can press and that asks `_lock_state` for "have" goes through
  that function, or it is this bug again. `make_recovery` still asks
  directly: its buttons are drawn from the lock's own status, which is
  empty for the same 30 s.
- **`net.py` defines `open()`; inside it, write files with
  `path.open(...)`.** A bare `open(path, "a")` in that module calls the
  request function and fails on "unknown purpose 'a'" — silently, in
  the log writer's `except`, which is how the first version wrote no
  log at all.
- **Never name a module after a standard-library module.** The plan
  called the secret store `secrets.py`; a file of that name beside
  `main.py` shadows stdlib `secrets` (`token_urlsafe` in `server.py` and
  eleven files in the venv) because the app folder is first on
  `sys.path`. It is `secretstore.py`. Check `python -c "import X"` from
  a folder WITHOUT the file before picking a new module name.
- **A secret value goes into a variable in `secretstore.py` and `net.py`
  and nowhere else.** `apikey.py` is a shim over the store; a client
  checks that a key EXISTS (`find_key`, keep the source, `del` the value)
  and hands `net.py` the NAME. Never log one, never put one in a message, a report or
  a settings file, never cache it in a module global. Tests that write a
  key use the `DeskIT.test/` Credential Manager prefix (`DESKIT_HOME`
  selects it) or the DPAPI files under the tests' scratch home — a test
  that touches `DeskIT/groq` is a test that can delete the owner's key.
  **And `DeskIT.stranger/` is a real key too**: the Stranger
  (`dev\stranger.py`) is signed in to the owner's account, its vault
  pulls his keys into that prefix, and a key emptied there is pushed as
  a removal to every PC. Until 2026-10-03 it shared `DeskIT.test/` with
  the suite, and a suite run deleted its synced Groq key (the e2e key
  test runs `--delete-key` as a stranger copy). `tests.py` now sets
  `DESKIT_SUITE=1` before its first import and every child inherits
  it; a marked process is on `DeskIT.test/` even as a stranger. A test
  that builds a child's environment from scratch must carry the mark.
  **And no two copies share a slot** (2026-10-04, `secretstore.prefix_for`).
  Until then the Dev checkout and the released app both used
  `DeskIT/groq`: on 2026-10-03 the Store copy's wizard, signed in to a
  TEST account, saved that account's key over the one the Dev used; the
  Dev's next vault pass (15:38:40, "vault pulled 0, pushed 1") sealed the
  foreign key into the owner's account and the Stranger pulled it
  (16:36:28); the test key was deleted at console.groq.com and all three
  got 401 from 20:09 on, silently. The checkout is `DeskIT.dev/`; the
  released app is `DeskIT/` however it was downloaded — the website's,
  winget's and the Store's are ONE app, never two copies on one PC (the
  owner, 2026-10-04), so `prefix_for` does not ask how a copy came. A new kind of
  copy gets a prefix of its own in `prefix_for`, and the vault cursor keeps
  one record per prefix (`sb._sync_vault`, `vault_slots`) — a slot that is
  new and empty must read as a fresh PC, never as "the key was removed".
  A process carrying DESKIT_SUITE is on `DeskIT.test/` with or without a
  hatch, so an in-process test that forgets the fixture can no longer
  reach the checkout's own slot.
- **One account's stores are never another's, and a new store has to say
  so.** `transcripts.log`, `vocab.json`, `settings.toml` and the cloud keys'
  slot are one of each on a PC and name no owner, and every sign-out takes
  the cursors, so until 2026-11-06 a second account's first sync read all of
  it as new: everything the first had said, sealed into its own account,
  with the first's words, the names in `vocab.terms` and its API key, and
  the first, back again, took the second's. `sb._take_over` is the line,
  before a session is written and at the head of every sync. The first
  account a PC ever has takes what is here; the same account back loses
  nothing; a different one gets a history floor past the log and marks for
  the rest, in one write to state.json that neither a sign-out nor
  `sync.forget_all` reaches (`sync.last_account`, `sync.held_back`; `sync.`
  and not `account.`, because Delete my account takes those and the next
  person must not look like this PC's first). **A store added to
  `sb.STORES` needs a line in `_what_is_here` and a filter in its `_sync_*`,
  or it is this bug again.** A word, a setting or a key leaves the marks when
  the person changes it or the account turns out to hold it too. Queued
  reports move to `outbox\waiting\<mark>` and come back with their account.
  Two roads still carry the last account's text above a floor, each on a
  person's own act: `main.py --drain` of a recording left in `pending\`, and
  an Approve on a second-reading card still on Home (the changed words only).
- **A read of state.json that says {} is not an empty file.**
  `config.read_state` answers {} for a file that is missing, one that is
  damaged and one it could not open this moment, which is right for
  settings a person sees and wrong for anything that goes by what is NOT in
  it. `migrations.apply()` runs first at every start and put
  `{config_version}` over a damaged file, so the record of whose the stores
  are, the floors, the marks and the device id all went, and the next start
  counted the live session as this PC's first account and sent everything
  up. Anything that decides from an absence reads `config.read_state_strict`
  (`sb._state`; it raises `StateUnreadable`). Anything that writes the whole
  file back goes through `config.state_to_write`: a file that would not open
  raises and stays, a damaged one is copied aside as `state.json.broken-<stamp>`
  and what replaces it goes down there and then, whatever the caller does
  next, starting at `sync.last_account = "somebody"` with this build's
  `config_version`. `sb._take_over` mends a damaged file on the way in: a
  sign-in that failed the door would leave a session that reads as the one
  that was here all along. No upgrade step runs on a file with no version to
  read. `config.save` holds
  one byte of `state.json.lock` between the app and the desk, bounded by
  `SAVE_WAIT_S`: past that it goes on without it, so it can hang nothing.
- **The website's and the Store's DeskIT are one app, never two on one PC
  — and two would share more than Microsoft's page says.** Measured
  2026-10-04 inside the Store package (onecopy.py's docstring has the
  list): it reads, appends to and even CREATES files in a real
  `%LOCALAPPDATA%\DeskIT` the website copy made, and the `Local\` kernel
  names are shared. So each released copy asks for the other before its
  first write (`onecopy.other_copy()`, first thing in main.py's start;
  `one_copy.iss`, first thing in Setup). Two traps for anyone touching
  it: a CHILD process of the Store copy writes HKCU into the package's
  private hive — its delete of the website copy's Uninstall key left the
  real key standing while the files went — so anything that must change
  the real registry starts through `onecopy.start_outside` (WMI); and
  on this PC the coding tools' own shells write `%LOCALAPPDATA%` (not
  Temp) and HKCU into a layer NO other process sees, so a fixture
  another program must see is made by a WMI-started process.
- **Every personal-store path comes from `paths.py`, never from
  `Path(__file__)`.** Since 2026-09-17 the app has two roots: `APP_DIR`
  (code, read-only once installed) and `DATA_DIR` (everything a person
  produces — `%LOCALAPPDATA%\DeskIT` for an installed copy). THIS checkout
  is portable (the `.git` beside `main.py` decides it): `DATA_DIR` IS
  `APP_DIR`, every file stays where it always was, and the checkout is
  "DeskIT Dev" — its mutex, pipe and AppUserModelID carry a `.dev` mark so
  the released copy can run beside it; `DESKIT_STRANGER=1` with a `DESKIT_HOME`
  runs this same checkout as an installed copy (`dev\stranger.py`, the row
  below), which is how a first-run bug is reproduced HERE and not on the
  installed copy. A new store gets a row in
  `paths._LAYOUTS` (flat name | installed name) and a constant; a module
  that builds `APP_DIR / "something"` for anything but fonts, skin or
  the icon fails `test_no_store_path_is_built_beside_the_code`. Never
  create a folder in the checkout that the app did not make before —
  `paths.ensure()` is deliberately smaller in the flat layout. The whole
  argument is DISTRIBUTION_PLAN.md chapter 3; the decisions are D1, D4,
  D5 and D30.
- **Tests:** how you run them is **house rule 8 above**, not a
  preference — `.venv\Scripts\python.exe tests_quiet.py --no-screen`
  while he is at the machine, the plain `tests_quiet.py` only when he is
  away and has been told (asked for 2026-09-02, the `--no-screen` half
  on 2026-09-07). Same tests.py, same exit code, output printed at the
  end. The suite is two files since PR 8 (DISTRIBUTION_PLAN.md 7.5):
  `tests.py` is the product's — GitHub runs it on `windows-latest`
  with `--no-screen` (`.github/workflows/ci.yml`) — and
  `dev\tests_ops.py` is the owner's (the nightly run, the git card,
  the routine's docs), importing its fixtures from `tests.py` and
  running only in this checkout. A test that imports `nightly`,
  drives Push/Undo or reads a file the build never ships goes in the
  second; `test_product_suite_imports_no_dev_modules` refuses the
  first one that reaches for an owner module. The trap that is left
  is the LIST: `tests.NEEDS_SCREEN` holds the sixteen names that need
  the real display or the real mouse, and it is data precisely so it
  can be kept in step (`test_needs_screen_list_is_complete` checks
  every name is a test and every ask-card window script is on it).
  Add a test that photographs the screen or moves the pointer and its
  name goes in there — a test that fails hidden and is NOT in the
  tuple gets re-run in the open, so a missing name costs a second run
  rather than a wrong answer, and `--no-screen` will not know to skip
  it.
  **A Tk window timed on the hidden desktop pays 2.0 s on its first
  `update()`** once two Tk interpreters have come and gone in the
  process (measured 2026-11-28, raw tkinter, four in turn on four
  threads: 0.017 / 0.004 / 2.018 / 2.020 s; the interactive desktop
  0.049 / 0.015 / 0.028 / 0.015). Alone a test is the first and passes;
  in the full suite it is not, which is how
  `test_the_consent_and_tour_cards_rest_while_nothing_is_up` failed every
  night from 2026-11-12 to 11-27. Time nothing about a Tk loop until it
  has been through one whole turn (that test waits for its first rest).
  `.venv\Scripts\python.exe tests.py` is the same suite in the open —
  plain asserts, **hundreds** of test functions carrying thousands of
  them, safe to run while dictation is live (two bugs that used to kill
  the app mid-suite are fixed; see git log) — but every window it opens
  is one he sees, so it is the thing not to reach for while he is at the
  desk. Run the suite BEFORE claiming done, through `tests_quiet.py`.
  (This line read
  "367" for a long time, then "449", and both had drifted badly by the
  time anybody looked — 613 functions on 2026-09-04 — so it says
  "hundreds" on purpose now. Re-count with `Select-String -Path
  tests.py -Pattern "^def test_"` when you actually need the number,
  and do not write it back in here.)
- **The decoder WAS not deterministic, and every single-run measurement in
  this repo predates knowing that.** `hallucination_guards()` tightens
  three thresholds well past stock, and every window they reject goes down
  faster-whisper's temperature fallback ladder (0.2 … 1.0), which SAMPLES.
  Measured 2026-08-28: one 25.2 s clip produced **5 distinct transcripts in
  5 runs** at fixed settings, scoring 4, 9, 16, 33 and 3 word edits against
  64 true words — 6.3% to 51.6% WER from one file. That is the mechanism
  behind "words I said are missing": a sampled window wins the fallback and
  its words are gone, silently, with nothing logged. Fixed by pinning
  `temperature=[0.0]` in `hallucination_guards()`, which also removed 58.7%
  of decode time (144.7 s → 59.8 s over the 50 clips in `recent\`, RTF
  0.058 → 0.024) because a forced window costs up to 6 decodes instead of
  1. Two consequences for anyone measuring here: **an A/B taken once is a
  draw from a distribution, not a result** — the same beam-5 sweep over the
  same 6 clips scored 10.16%, 42.97% and 14.84% WER on three passes — and
  the ladder is Whisper's standard escape from a repetition loop, so if you
  ever unpin it, the loop retry (the penalty, greedy, the ladder), `collapse_char_runs` and the loop
  warning are what is left. The GPU number above was taken while six agents
  shared the card; re-time it on a quiet machine before quoting it.
  **And the part of the guards that costs words is the repetition
  penalty** (2026-10-14, MODEL_PLAN.md findings 7 and 9, public sets only,
  none of his recordings): `repetition_penalty=1.15` against 1.0 is 8% more
  errors on FLEURS dev, 24% on ivrit.ai's eval-whatsapp, 17% on eval-d1 —
  Hebrew repeats its small words and prefixes, and every repeat is
  penalised. Stock no_speech / log_prob / compression gave byte-identical
  text on all 778 clips (262 min). On his go (2026-10-14, branch
  `no-repetition-penalty`) the first decode carries 1.0, and 1.15
  (`LOOP_PENALTY`) is the first rung of the loop retry — without it the
  decoder looped on 2-3 of 1,912 clips a model, one WORD over and over
  ("ושבע" x68),
  which `_LOOP_RUN` cannot see, so `_word_loop` is a loop too. Do not put
  the penalty back on the first decode without re-running
  `DeskIT-training\scripts\stage0_run.ps1` against it.
- **...and pinning the temperature turned two retries into two silent
  drops.** Read in the installed faster-whisper 1.2.1 on 2026-10-02.
  (1) A window whose `no_speech_prob` is over `no_speech_threshold` is
  SKIPPED WHOLE — `seek += segment_size; continue` (transcribe.py
  ~1217-1235) — unless its `avg_logprob` is over `log_prob_threshold`,
  and the only trace is `logger.debug("No speech threshold is met")`.
  Both of `hallucination_guards()`'s values push that way (0.4 against
  stock 0.6, -0.7 against stock -1.0), and with the ladder gone a weak
  window is never re-decoded into one that clears the rescue. (2) The
  `hallucination_silence_threshold` branch deletes the rest of a window
  — `current_segments[si:] = []; break` (~1337) — with no log line at
  ANY level. HOW OFTEN EITHER FIRES ON HIS SPEECH IS UNMEASURED, and
  nothing in app.log can say: the VAD's own line is already there at
  INFO ("VAD filter removed MM:SS.mmm of audio", 450 lines in app.log
  that day) but not which stretches, and a hole in a transcript looks
  the same whether it was a pause or one of these. Two ways to find
  out, neither yet run: `logging.getLogger("faster_whisper")` at DEBUG
  for a week (it never logs dictated text — checked, D8-safe), or the
  `recent\` wavs re-decoded at stock thresholds on the hidden desktop
  at night and diffed against `words`. Until one of them has run, do not
  write "the guards only remove hallucinations" anywhere.
  What 2026-10-04 did settle (lane 6 of the Store walk): over the 53
  kept sidecars with three witnesses, the places where every witness
  heard words the paste lacks were four — the rolling seam below
  ("הפגישה"), two shorter mis-decodes in running speech, and one soft
  phrase after 2 s of silence (Dev, 15:52, 22.5-23.7 s, peaks a quarter
  of his speech). That last one was decoded again with each guard taken
  away in turn — hallucination_silence off, stock no_speech/log_prob,
  no hotwords: the decoder stops after the word before it every time,
  and the whole recording at the live settings misses it too; it comes
  back only with 4 s of audio after it in the window. So neither guard
  ate anything the witnesses caught. That is NOT the open question
  answered: the witnesses decode with the same `_guards`, so a drop all
  four decodes share cannot show in that census, and the stock-threshold
  re-decode above is still unrun.
- **A silent tail with the hotwords on made the decoder crawl: 28 passes,
  each a whole 30 s encode, 0.1 s apart.** faster-whisper decodes a clip in
  passes, and with `word_timestamps` on (ours always is) a pass that decodes
  NO text, only one timestamp token, moves the next pass to that timestamp
  instead of to the end of the clip. On 2026-11-27 at 22:17 a 127.4 s
  dictation waited 6.7 s for its paste, 5.98 s of it in the decoder on a
  19.3 s tail. The tail ended in 2.6 s of quiet with one breath in it (he let
  go of the key late), and with the hotwords in the prompt every pass over
  that quiet came back empty. Replayed on the hidden desktop with the live
  model and the Roller's own cuts, it was 28 passes, 26 of them empty, 5.45 s;
  with the hotwords off, one pass, 0.54 s, the same words. app.log showed ONE
  "Processing audio" line, so it was not the loop retry: the crawl happens
  inside a single `model.transcribe` and logs nothing at INFO.
  `[local] stop_empty_passes` (on; `local_whisper._without_empty_crawl`, a
  wrapper on `_split_segments_by_timestamps`) ends the loop at the first
  empty pass whose window reaches the end of the clip. Replayed over the 50
  recordings in `recent\`: 5.44 -> 1.30 s on that one, 1.58 -> 0.55 s on a
  27 s one from the same evening, the other 48 unchanged, and the text and
  word times identical on all 50. The pasted line now says
  `decoder 5.98 (28 passes, 26 empty 4.31 s)`, so read that before
  guessing at a slow decode. Two things not to do. Do not drop the hotwords
  to fix this: they carry the names he taught. And do not remove the
  hallucination-silence discard to win back the ~0.5 s it still costs on
  such a tail (it throws pass 1 away there): measured the same night, that
  changed 8 words on the one recording where it fired.
- **There is no unbiased accuracy number on this machine, and the tools
  that look like one are not.** Checked 2026-10-02. `--benchmark` scores
  only the `recent\` clips with a typed correction (`meta["corrected"]`)
  and there were 0 of 50 — it prints "nothing to measure". `--review`
  scores against `corpus\` gold, which is ~97% pipeline text (the
  `raw`/`text` trap below). A WER computed where a gold line and a
  `recent\` line share a clip (3.0-3.2% over 9 clips, 2026-09-24) is the
  residual on clips picked FOR having had an error, not the pipeline's
  error rate — never quote it as one. The one source whose label exists
  before the audio, the read-aloud channel (`corpus\read\`), has held 0
  readings since the 2026-09-17 reset, and its `reading.match` forgives
  every word carrying Latin or digits — exactly the class (English terms
  in Hebrew letters) that is 31% of the errors he has confirmed. What IS
  honest today, and needs no labels: each sidecar's three hotword-free
  re-decodes (`review.variants`) as acoustic witnesses, and his own
  second-reading verdicts in `transcripts.log` (`REVIEW | accepted |
  rejected`, 164 on 2026-10-02) as change-level labels. Both are
  change-level, not WER; use them as such.
- **A percentage guard cannot see a truncation.** `polish._is_safe` bounds
  drift at ±15% *symmetrically* — that part is fine and was verified — but
  15% of a long dictation is enormous: it silently accepted a 13-word cut
  on a 90-word transcript, 35 on 234 and 52 on 352. Groq's replies hit
  `max_tokens` on ~12% of calls (gpt-oss spends 70–402 hidden reasoning
  tokens out of the same budget, non-deterministically), nobody read
  `finish_reason`, and two truncated replies were pasted on 2026-08-27 —
  one cut mid-word. Fixed in two places: `translate.py` raises on
  `finish_reason == "length"`, and `polish._tail_loss` rejects any reply
  that is a strict word-prefix of the transcript, whatever its percentage.
  A repair swaps words in the MIDDLE; only a cut answer reproduces the
  transcript and then stops. Verified over the 50 stored `raw`/`text` pairs
  in `recent\`: 49 legitimate repairs still pass, 1 rejected, and it is the
  known truncation.
- **...nor a swap: 75% similar leaves a quarter of the words to the
  model.** Between 2026-09-24 and 2026-10-01 the repair pass pasted "ה-Dev"
  over "הנדאוף", "מדסקית" and a bare "dev", "ה-push" over "לדחוף",
  "keyboard" over "kicard" and "שמאלי" over "ימני", every one inside
  `_is_safe` — mostly the glossary (every learned pair, as instructions)
  applied far past its heard form. `polish._keep_what_was_said` checks
  each substitution on its own: it stays when he TAUGHT it (the pair
  itself — never a neighbour the diff folded into the same span, which a
  first version let through) or when it is the same word in another
  spelling or script (a consonant skeleton both scripts map into), and
  goes back to the decoder's words otherwise; added and dropped words
  always go back.
  Measured 2026-10-02 by hand label: 16/16 good repairs kept, 15/16 harms
  put back; held out on his 164 review verdicts, every rejected change it
  would block was a real harm. **Do not "fix" it into a confidence gate**
  — that was built and measured on 2026-08-17 and made both models worse
  (the note in `polish.py`); the sound test is what keeps exactly the
  confidently-wrong-but-sound-alike fixes that one blocked. What it lets
  through on purpose is a sound-alike swap of meaning ("סליחה" ->
  "שיחה"): telling those apart is the model's job, from context.
- **`raw` and `text` in `recent\*.json` are a free before/after of the
  text pipeline AFTER the decoder, and they settle stage arguments
  outright.** `text` is what was pasted; `raw` is what reached the
  vocabulary swap — NOT the decoder's own output, which this line said
  until 2026-10-02. `transcribe()` returns `clean_text(_settle(...))`, so
  the loop cut, the stock-phrase drop, the boilerplate strip and
  `cleanup`'s fillers and collapsed repeats are all upstream of `raw`.
  What the decoder itself wrote is the sidecar's `words` — `[word, start,
  end, probability]` straight off its segments, never filtered — on every
  sidecar; joined, it differs from `raw` on 15-30 of 50 clips, and the
  difference is exactly what those stages removed. So: `raw` -> `text`
  measures vocab + repair + punctuation, and `words` -> `raw` measures
  the cleanup. The `OK` line in `transcripts.log` is that same `raw`,
  logged before any stage runs ("this file is the recovery path", says
  main.py) — it is NOT what was pasted either: on 2026-09-24 at 23:01 it
  read "את ה." where the paste said "את ה-Dev.". The paste is the
  sidecar's `text` (and a `POLISHED` line when the repair changed it). Example: the polite words that appear at the end of
  sentences unbidden ("בבקשה", "טוב") are present in `raw` in 2 of 79
  pairs and were ADDED by the repair pass in **0 of 79** — so that bug is
  the fine-tune's (the stages above `raw` only ever remove words), not
  Groq's, and no amount of prompt work on `polish.py` will touch it.
  Check this pair before blaming a stage.
  (`corpus\*.json` does NOT carry `raw` — only `{kept, seconds, text,
  tier}` — so it contributes 0 pairs to such a census. And `tier =
  "gold"` there does NOT mean the owner corrected the text by hand, which
  this line also said: since the second reading, an approved card files
  the WHOLE proposed sentence as gold (`review.py`, `corpus.admit(...,
  item["proposed"], "gold")`) while the card put one to four changed
  words in front of him — measured 2026-09-24, about 1.1 approved words
  in a clip of about 44, so ~3% of a gold line was ever looked at. Gold
  here is pipeline text with one confirmed fix in it, not ground truth.)
- **Do not fix the invented polite tail with a word list.** It is tempting
  and it is wrong: of 18 dictations ending in a polite word, roughly 10 are
  real speech — he really does end sentences with "בבקשה". The existing
  `PARLIAMENTARY_BOILERPLATE` comment already refuses single common words
  for this reason and should stay refusing them. Any fix has to gate on
  evidence the decoder already produces (`word_timestamps` is on: a silence
  gap before the token, or an outlying `avg_logprob`), not on the word.
  **The one that gates on evidence exists since 2026-11-29:**
  `local_whisper.invented_ending` (`[local] drop_invented_ending`) leaves
  out of the TEXT a trailing run the aligner squeezed under 0.1 s a word
  and faster-whisper's own score calls anomalous, or a short last segment
  the decoder doubts (avg_logprob under -0.7), either one over audio under
  rolling.py's FLOOR (0.003, absolute: a bar relative to a loud clip let
  0.045 through, where a soft said ending sits), with real words before
  it, in a Hebrew decode — the "תודה רבה." a fresh install pasted after a
  latched dictation (40 and 20 ms over digital silence, a segment of its
  own at -0.92). The words go to transcripts.log as `DROPPED | invented
  ending | ...` under the OK line, and stay in the sidecar's `words`. Real
  last words are not squeezed (the shortest of 64 dictations' was 80 ms)
  but ARE often stamped over quiet (11% of all words by the median), so
  never drop on quiet alone. **Why Dev never
  shows it:** on the card, his recordings + 3.9 s of quiet, the public
  model with no hotwords invented it 3 times in 64, with Dev's 40 hotwords
  0, without the `initial_prompt` 0; every LoRA-trained night (night2 on,
  Reversim's own transcripts already) 0-1, night15 (self-distilled, no
  labels) 4. A new copy has no hotwords: this guard is its defence.
  **Since 2026-12-05 it also takes an ending stamped onto the FADING END
  of the last real word** (two in one evening on 1.0.10, both rolling
  tails decoded alone: the quiet test called them said) — a squeezed run
  from its first word under p 0.6 (`CRAMMED_P`: a real squeezed LAST word
  measured 0.997 or more, and one that is confident is never taken for
  this), or a lone last word of 0.10 s or less under p 0.5, whose sound is
  gone within 0.15 s of its end with at least 0.2 s of quiet after that —
  and walks back over words under p 0.5 with no sound at all under them
  (S4's "1.5"), never into a rolling tail's lead. **Since 2026-12-19 the
  walk also takes a word under p 0.5 the aligner stamped after a pause
  (0.3 s from the end of the word before it) with a click of sound under
  it at most (0.03 s in all)**: on 1.0.12 a click under each of two such
  words ended the walk, and the first two words of a seven-word closing
  were pasted. Never the median for this: of 11 real doubted words after
  a pause, 4 were over quiet by the median and none had under 0.06 s of
  sound (104 stored decodes, 5,305 real words, none taken). Durations
  are on the 10 ms grid (0.10 was squeezed or not by float noise). The
  measurements are in the block above `invented_ending`; replay a case
  with the sidecar's `words` and the wav's `chunk_peaks`, no model needed.
- **A human correction went into the decoder prompt with no family
  gate, and the prompt is where the decoder gets its ideas.** The study
  pass always kept pure-Hebrew machine pairs out of the hotword list
  (`glossary_only`); the correction key did not, so nine one-hit Hebrew
  phrases ("יש לי ריפו", "גיטאהאב", "הרצץ מיליון", "באן יאללה דרוס"...)
  accumulated at the tail of the prompt. Measured 2026-09-02: a 2.8 s
  clip of five words ("תעצור זהו כבר יש קובץ") came out as 29, the
  extra 24 stamped into its last 140 ms at zero duration and p
  0.04-0.58; the same clip decoded cleanly with the Latin terms alone,
  and with the list as it stood before the last two Hebrew pairs were
  learned. Nothing downstream could catch it: temperature is pinned, so
  faster-whisper logs "log probability threshold is not met" at DEBUG
  and keeps the window; `hallucination_silence_threshold` needs a
  silence gap and the tail was glued to the last real word; the
  parliamentary filter knows fixed phrases; polish and the study
  adjudicator are forbidden to drop words. Fixed in `vocab._ranked`
  (`[vocab] hebrew_after_hits`, default 3) and turned into the second
  reading's structural drop (`review.tail_drop`). When words the user
  never said appear, ABLATE THE HOTWORDS FIRST — decode the `recent\`
  wav with `hotwords=None` and with `word_timestamps` — before blaming
  the model or the thresholds.
- **The product's own name is a built-in pair, in the code, and never a
  row of anybody's file.** A new install has no learned words, so on the
  owner's clean week (a fresh 1.0.8 account, 2026-11-29) the decoder's
  "דסקיט" / "דסקית" was pasted as it came: 15 times in 8 recordings, 7 of
  them behind a prefix letter, and once the repair pass turned "לדסקית"
  into "לדסקטופ". `vocab.BUILT_IN` holds the two pairs; `Vocab` takes them
  as `built_in=` (on by default, so every copy and every tool that builds
  a Vocab has them) and keeps them OUT of `corrections`: `save()` never
  writes them, `sync.vocab_rows` never sees them, the account never holds
  them, `glossary()` (the repair pass's prompt) does not carry them. They
  repair from the first dictation (no `replace_after_hits`), and a prefix
  letter takes a hyphen before Latin letters ("ל-DeskIT", `vocab._glue`,
  for every pair). They are NOT hotwords: decoded again with "DeskIT" in
  the hotwords, those 8 recordings spelled the name the same 15 times, so
  the fix is the paste, and a default term in the decoder's prompt on
  every new install is a measurement of its own (it changes the invented
  endings, and hotwords cost decode time on a silent tail: the "28
  passes" trap). A
  person's own pair for the same heard form wins (`apply`: one meaning
  something else turns that built-in pair off at its first correction;
  one that agrees keeps it working before it is ready; study.py's hits-0
  guesses never touch it). Correcting the pasted "DeskIT" back to what the
  decoder wrote makes a KEPT pair (heard == meant, `vocab._kept`,
  `Vocab._built_in_undone`): it changes no text, is no hotword and no
  glossary line, wins over the built-in pair for that form, and Forget
  takes it away. `vocab.enabled` off turns it all off: every
  `self.vocab.apply` in main.py stands under that switch, the ask card's
  question and the dictated report included, and a test walks main.py's
  tree to hold it. "דסק" (a news desk) and "דיסקית" (a disc) are real
  words and stay out.
- **A rolling window is bounded at 25 s, and both ways round that bound
  are mistakes already paid for.** `config.py` holds `[local]
  rolling_window_s` to 1..25 — `test_the_rolling_knobs_parse_and_are_bounded`
  asserts 26 is refused — because Whisper's own window is 30 and
  `MAX_WINDOW_S` is already 28: raise it and `cut_at` has no room left to
  look for a pause in, so the hard 30 s edge the module exists to avoid
  is back, chosen by the decoder in the middle of a word instead of here
  in a silence. Below 20 the WER table in `rolling.py` is what you are
  buying. The other temptation is to give each window the PREVIOUS
  window's TEXT as `initial_prompt` so it has context — that is the
  prompt-invention trap above with a new door, and it buys nothing:
  `condition_on_previous_text=False` is deliberate (`local_whisper.py:17`
  — it is what stops the decoder looping on hesitant speech), and under
  it `initial_prompt` is dropped after the FIRST 30 s window anyway
  (measured 2026-08-14 by spying on `WhisperModel.get_prompt` over 125 s
  of real speech, the comment beside `_initial_prompt`: it survived in 1
  of 5 windows, while `hotwords` is re-injected per window and survived
  in 6 of 6). Context travels as AUDIO here — `LEAD_S` in front, `EXT_S`
  after, both trimmed back by word times — which is the one form of it
  the decoder cannot invent from.
- **...and the trim by word middles is only safe where the cut is in a
  real gap.** `_trim` keeps a word on the side its MIDDLE falls, which
  is sound when the boundary sits in a pause; at a boundary INSIDE
  speech the two decodes' word times disagree by more than half a word
  and a word can land on neither side. The Store walk's 34.5 s dictation
  (2026-10-03, read aloud, no 0.5 s pause in 27 s) hit `cut_at`'s
  forced branch, which then took the quietest single 10 ms chunk — peak
  0.0001 at 28.32 s, the closure of the last ט of "מייקרוסופט" — and
  "הפגישה" after it reached neither window's text; all three witnesses
  had it. Replaying the recording through the Roller at 10 ms chunks gave
  back the live windows to the hundredth (1.69 s, 28.23 s, a 7.19 s
  tail), so the cut is a pure function of the audio and can be checked
  offline: `dev\rolling_census.py`. Its first run over 55 kept recordings
  (both copies, 2026-10-04): 55 cuts, 54 in a pause and none of those
  short of a word where a witness could tell, 1 forced — that one. The
  forced branch now takes the LONGEST quiet run of its five seconds and
  cuts its middle (0.18 s at 25.31-25.49 s there, between two words;
  the replay then joins whole). A quiet chunk is not a gap: in unbroken
  speech the quietest 10 ms is as likely as not a stop consonant's
  closure, inside a word (0.08 s of quiet there).
- **`vocab.apply` matches a word where `_WORD` says a word is, and not a
  character looser.** Its old edge was "the next character is not a
  letter", so the hyphen of "ה-API" ended a word: the owner's pair
  "ה" -> "ה-Dev" (a lone article the decoder left after dropping "Dev")
  pasted "ה-Dev-read" and "ה-Dev-Problems", 3 of his last 50 dictations
  on 2026-09-23, and "ה-Dev" came out "ה-Dev-Dev". `_START`/`_END` are the
  tokenizer's edges; `_says_meant` leaves text that already reads as
  `meant` alone (A48, "Claude Code Code"); and the pass takes every match
  from the text as it arrived, so one pair's output is never another's
  input. When a pasted word is wrong and `raw` had it right, check the
  REPAIRED line in transcripts.log before blaming the repair pass.
- **Subprocesses under pythonw allocate consoles.** Every `subprocess.run`
  needs `creationflags=CREATE_NO_WINDOW` (0x08000000) or each git/python
  spawn freezes the UI thread for hundreds of ms. This froze the dashboard
  once already.
- **Tk has no bidi.** UI chrome stays English; Hebrew transcripts render
  through `ui.draw_text` (DrawTextW + DT_RTLREADING), never plain Labels.
  Pure-Hebrew strings LOOK fine in Labels and mixed strings silently
  scramble — don't "fix" the working path.
- **Groq's model is a reasoning model.** `gpt-oss-120b` spends hidden
  tokens before answering, out of the same `max_tokens` as the answer:
  without `reasoning_effort=low` the answer arrives EMPTY, and with the
  cap sized for the answer alone it arrives CUT (measured 2026-09-18:
  77-147 hidden tokens a call on the polish prompt; 21 of 21 polishes
  truncated at the 256 floor, each paste then waiting on Ollama). Handled
  inside `translate.py::GroqTranslator` — a 256 floor plus 512 tokens of
  room for the thought (`reasoning_tokens`); don't pass tighter caps
  around it and don't fold the two numbers together.
- **Model catalogs drift.** `llama-3.3-70b-versatile` vanished from Groq;
  Cerebras' free tier vanished entirely. Before trusting a model id or a
  pricing page, list `/v1/models` and make one real call.
- **A disabled Tk widget repaints itself in SYSTEM colours.** `bg` is
  only the NORMAL state: disable an Entry and Tk falls back to
  `disabledbackground`, which defaults to the platform grey, so a dark
  field went white the instant a question was in flight. Found in a live
  screenshot, not in a test — nothing asserts colour. Set
  `disabledbackground` / `disabledforeground` / `readonlybackground`
  whenever you set `bg` on something that can be disabled, and prefer not
  disabling it at all (`visual_qa.py`'s entry stays live so that typing
  over an answer supersedes it the way speaking over one does).
- **DWM does not round a borderless window.**
  `DWMWA_WINDOW_CORNER_PREFERENCE` rounds the NON-CLIENT area, and an
  `overrideredirect` window has none. `SetWindowRgn` +
  `CreateRoundRectRgn` is the one that works — popup.py already keeps it
  as its pre-Windows-11 fallback — and the region has to be re-cut after
  every resize, so it lives at the end of `_fit_window`.
- **WinRT TTS from PowerShell has two teeth.** (1)
  `SynthesizeTextToStreamAsync` returns `IAsyncOperation<SpeechSynthesisStream>`
  — awaiting it as `<IRandomAccessStream>` (the folk recipe) dies with
  "System.__ComObject cannot be converted"; AsTask must be made generic
  over `SpeechSynthesisStream`. (2) Build WinRT objects with type
  literals (`[Windows.Media...SpeechSynthesizer]::new()`), never
  `New-Object` — only the literal path projects instance members
  (measured: `AllVoices` full through the static accessor, empty through
  a New-Object'd instance). Both in `visual_qa.py::_TTS_PS`, paid for in
  six probes on 2026-08-25.
- **The lookup box's frame must never wait on its text.** `popup.py`
  resizes the window in the same message the mouse arrives in and reflows
  the answer on a 50 ms throttle behind it. Laying out inline first was
  measured as stick-stick-jump on any long answer. Related: `_trim` keeps
  whole wrapped lines instead of binary-searching word cuts — the old way
  cost 699 ms per auto-fit descent on a 4056-char answer, against 22 ms
  now. Don't "simplify" either back.
- **A Tk window must be COLLECTED by the thread that built it, not just
  destroyed there.** `destroy()` does not delete the interpreter; the
  interpreter dies when the last reference to it does. A Tk widget tree is
  always cyclic, so that never happens by refcount — the generational
  collector does it, on whichever thread happens to trip the allocation
  threshold. That thread runs `Tcl_DeleteInterp`, and Tcl panics if it is
  not the creating thread: an abort, exception `0x80000003` in
  `tcl86t.dll`, no Python traceback and nothing in `app.log`. The app
  vanished twice this way on 2026-08-25, both times on the first long
  dictation after using the ask card — a 73 s and a 127 s clip allocating
  on the transcription worker. So a `gc.collect()` next to `destroy()`
  proves nothing: it can only work once every reference is gone, which is
  strictly later than the window's own `run()` can arrange. See
  `visual_qa.py::Controller._flow`. The card tests could never have caught
  it because they all end in `os._exit(0)`, which skips collection —
  `test_a_closed_card_leaves_no_interpreter_for_another_thread_to_free`
  deliberately does not.
- **...and `gc.collect() == 0` does not prove you buried it. A module
  global is not garbage.** The trap above came back on 2026-08-31 through
  the other door: `skin\wave.py` cached the ring sprites in a module-level
  dict and, to know which interpreter they belonged to, kept
  `_owner = canvas.tk` — which is not a handle to the interpreter, it *is*
  the interpreter. So the ask card's Tcl interpreter stayed reachable
  after the card, its thread, and `_flow`'s collect were all gone, and was
  freed later by whoever dropped the last reference: the NEXT card's pump
  thread, or the main thread at exit. Same panic, same silence —
  "Tcl_AsyncDelete: async handler deleted by the wrong thread", exit 3
  (0x80000003), no traceback, nothing in `app.log`.
  The rings are painted only while the microphone is live, so it fired
  only when the owner SPOKE into the card — which is why the crash looked
  like "dictation and ask-the-screen cannot be used together". Measured:
  one card dictated into aborts at exit, two in a row abort mid-run; both
  clean once the cache hangs off the card.
  **So: nothing module-level may hold a Tk object — not a PhotoImage, not
  a widget, and least of all a `tkapp`.** A cache belongs to the window it
  draws, the way `visual_qa._Slabs` already does it. And the assertion
  that catches this is not `gc.collect() == 0` (a global sails past it) but
  "no global holds a Tk object" — see
  `test_no_global_keeps_a_card_interpreter_alive_past_its_thread`.
- **A `PhotoImage` that outlives its interpreter aborts the process, and it
  waits for the SECOND card to do it.** The report card keeps its image in a
  dict every closure on the thread holds; leave that dict alive past
  `root.destroy()` and the `ImageTk.PhotoImage` is finalised later, from
  whichever thread the collector is on, calling into a Tcl that is gone —
  the same "Tcl_AsyncDelete: async handler deleted by the wrong thread"
  abort as the two bullets above, with the same silence. Measured 2026-09-04:
  `WordPrompt`'s teardown has no images in it and exits clean, and the
  painted card aborted on the second card it opened until the picture was
  cleared BEFORE the frame. `HintCard`'s teardown order is the pattern —
  clear the state dict and the sprite cache, drop the closures, then
  destroy. A card that opens once and is never opened again will not show
  you this.
- **A window built BEFORE the app starts is buried on the main thread
  before the app starts.** The wizard (firstrun.py), the model and the
  pack steps run on the main thread and close before `app.start()`;
  their widgets, PhotoImages and callbacks are reference cycles that
  only the cyclic collector frees — on whichever thread trips the
  allocation threshold next, which after start is a DECODE thread. The
  stranger's copy died 34 s into its first dictation on 2026-09-19 with
  exactly the abort above in spawn.log. `firstrun.run()` drops the wizard
  and collects twice before returning, main.py collects once more before
  the app, and `test_the_wizard_leaves_no_tk_object_for_another_thread_to_bury`
  counts survivors WITHOUT collecting (43 without the burial, 0 with).
- **A dragged window is clamped against the VIRTUAL DESKTOP, and `event.widget`
  is not where the press landed.** Three measurements from the report card,
  2026-09-04, and every one of them applies to the next draggable thing in
  here. (1) This machine has a monitor at `x = -1920`, so a card left on it
  has a genuinely negative x: clamp a saved position to the PRIMARY monitor
  and it walks home on every open, which is also why every "never dragged"
  sentinel in `config.toml` is `-100000` and not `-1` — it has to be a
  number no desktop can reach. (2) A repaint mid-drag with a stale origin
  snapped the dashboard's card back to where the drag started, because the
  layout re-applies that origin on every change and anything may repaint
  while the button is down: the origin has to FOLLOW the drag, not be read
  at the end of it. (3) Under a Tk grab, `event.widget` can be the Toplevel
  even while the pointer is over a child — the same press on the title
  reported the `Label` once and the `Toplevel` once, depending on whether
  the app was already active — so ask the screen with `winfo_containing` and
  decide by where the press LANDED, never by where the pointer ended up.
- **Do not move the weekly review to a cloud routine.** `/schedule` was the
  obvious answer and it cannot see this machine: a cloud run gets a fresh
  git checkout, and `problems.json` and `problems\` are local and
  gitignored on purpose, so it would review an empty bug list. The
  session-scoped alternative expires after seven days, which is shorter than
  the interval it would be scheduling. Hence a local scheduled task calling
  the local `claude.exe` (`weekly_review.ps1`). Anything that moves this off
  the machine has to solve reading the store first.
- **`ImageTk.PhotoImage(img)` with no `master=` does not bind to the
  window you are drawing on — it binds to `tkinter._default_root`, which
  is somebody else's.** `_default_root` is process-wide and is whatever Tk
  was built first and not yet destroyed: after the splash goes, that is
  the STATUS DOT, alive on its own thread for the whole run. So a
  master-less image built on the ask card's thread is created in the
  status dot's interpreter, from the wrong thread, and Tk answers with
  `RuntimeError: main thread is not in main loop`. `skin\wave.py` swallowed
  it in the `except Exception` that keeps decoration from being fatal, so
  there was no crash and no message — the mic wave simply never appeared,
  for months, in the only place it exists. Measured 2026-08-31 with a
  long-lived overlay root standing: every `paint_wave` call declined;
  every one drew once the image took `master=canvas`.
  Every `ImageTk.PhotoImage` in `visual_qa.py` already passes `master=`.
  Keep it that way, and note that a swallowed exception is exactly how a
  feature that never runs looks identical to one that does.
- **A tk.Frame is an opaque rectangle, forever.** No arrangement of them
  will ever look like glass, and `-alpha` is not the answer either: it is
  WHOLE-window, so it makes the text translucent too, which is where
  Hebrew stops being crisp (popup.py measured that trade years ago). The
  ask card gets its glass by PAINTING one PIL image — blur, tint,
  specular rim — and showing it as a single PhotoImage. That only works
  because the screen is frozen and we own the pixels behind the window;
  the dashboard and the lookup popup cannot use this technique.
- **Three ways to round a borderless window, and only one is right here.**
  Measured on this machine, 2026-08-25: `-transparentcolor` is a 1-BIT
  key, so every antialiased corner pixel that is merely NEAR the chroma
  stays opaque and rings the card in a dark fringe (and keyed pixels are
  click-through). `UpdateLayeredWindow` gives true per-pixel alpha and
  ERASES TK — the Entry's pixels were overwritten and never came back, so
  no caret, no live widgets. What ships is the third: paste the glass onto
  a copy of the CRISP backdrop through an antialiased rounded mask, so
  outside the radius the pixels are the desktop's own, bit for bit. No
  transparency of any kind is involved.
- **ImageDraw's `fill` REPLACES pixels, it does not blend them.** Drawing
  a half-transparent rounded rectangle straight onto the glass punches a
  hole in it. Every soft shape in `visual_qa.py` is built as its own RGBA
  layer and composited (`rr_layer`). The bug looks like a solid white
  pill where a translucent one was wanted.
- **Never ImageGrab the screen back to capture your own ink.** It races
  the topmost window and returns black. The pencil keeps its stroke
  POINTS in Python and replays them into the pristine crop with Pillow;
  the canvas line is only there for the live feel.
- **Full-screen effects on the 4480x1440 virtual screen cost real time.**
  Painting the whole scene was 734 ms before every local effect moved
  onto a CROP around the rectangle it touches, and the specular gradient
  and grain moved out of Python loops (`Image.effect_noise`, and a 64x64
  gradient stretched with BILINEAR). 172 ms now. Pillow's Gaussian blur
  is a 3-pass box approximation, so a big radius costs the same as a
  small one — take the pretty one.
- **The card is three layers, and only the middle one moves.** The
  crisp desktop, the glass, the content. A drag changes the position and
  nothing else, so the content layer is cached on a signature of the
  STATE and the glass is built from a copy of the frozen screen that was
  blurred once. Before that split a drag cost 63 ms a frame (16 fps) and
  almost all of it was re-blurring pixels that had not changed. It is
  16 ms now. Do not move work back into the per-frame path -- and do not
  repaint from the motion handler either: Windows delivers motion faster
  than the card composes, so painting per event queues frames the pointer
  has already left behind. Mark it dirty; the pump paints the latest.
- **winsound.PlaySound without SND_ASYNC blocks its thread, and the API
  is process-global.** So SND_PURGE cannot take effect until the blocking
  call returns, and whoever pressed Stop waited out the whole sentence.
  In the ask card that presser was the pump thread, so the window could
  not repaint or close either -- reported as "it crashes and I cannot get
  out". Play ASYNC and wait out the wav's own duration in short
  cancellable hops instead. 10.59 s from Stop to quiet became 0.00.
- **Declaring argtypes on `ctypes.windll.*` changes them FOR EVERY
  MODULE.** `ctypes.windll.user32` is a process-global cached object and
  five files here reach for the same one. capture.py needs
  `GetDC.restype = c_void_p` (a 64-bit HDC does not fit in the c_int
  ctypes assumes), and setting it there broke `visual_qa.text_pil` on a
  line that had worked for months — "OverflowError: int too long to
  convert", because that module still expected the truncated int. The fix
  is a PRIVATE handle: `ctypes.WinDLL("user32")` builds a new wrapper with
  its own function cache. capture.py uses `_user32`/`_gdi32` and a test
  greps it to keep it that way. Anything new that declares argtypes must
  do the same.
- **`SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)` really does
  hide a window from BitBlt** — with and without CAPTUREBLT, and from
  PIL's ImageGrab too. Measured 2026-08-25: a magenta window that filled
  60000/60000 pixels of a grab filled 0 with the flag set. That is what
  lets the recording controls sit on top of the region being recorded
  instead of beside it, which is the only option when the region is the
  whole screen.
- **PIL's `ImageGrab` builds its DCs per call; a reused DIB section does
  not.** 10.1 ms vs 53.7 ms for 1280x720, 21.7 vs 56.7 at 1440p, measured
  2026-08-25. Screen RECORDING is only possible on the second number. Do
  not "simplify" capture.Grabber back to ImageGrab.
- **h264 refuses an odd-sided frame, and it refuses it late.** yuv420p
  subsamples chroma 2x2, so libx264 raises at `add_stream` — which is
  after the user has picked a region and thinks they are recording.
  `capture.even_box` shrinks by a pixel before anything is opened.
- **A video encoder is already installed.** PyAV comes with faster-whisper
  and carries its own FFmpeg (libx264 and h264_nvenc both present). No new
  package and no ffmpeg.exe. NVENC was measured and rejected: same speed
  warm, 234 ms spike on its first frame, and the GPU budget is already
  spent (see The machine).
- **A video's colours are a matrix AND a tag, and PyAV gives you
  neither.** Its own bgra -> yuv420p step is BT.601 and writes no tag,
  and every player reads an untagged HD stream as BT.709: until
  2026-10-17 every recording played in Chromium with (220,40,40) as
  (236,58,37) and (40,180,60) as (30,160,57). `capture.Clip` converts
  with ONE cached `VideoReformatter` to BT.709 / limited and tags the
  codec context the same; `test_a_recording_keeps_its_colours_in_every_player`
  reads both back. `frame.reformat()` instead builds a reformatter per
  frame (+6.6 ms at 1080p). The screenshot path was checked the same
  day: crop, PNG and both clipboard formats are bit-exact to the grab.
- **A webcam has no "default device" URL.** FFmpeg's dshow demuxer is
  opened as `video=<friendly name>`, so anything that opens a camera has
  to enumerate first — `capture.cameras()`, 147 ms, once per window. And
  the enumeration is not a query: you open the demuxer with
  `list_devices=true`, it prints the list and REFUSES to open, and the
  refusal is the success case.
- **Read PyAV's log through Python logging, and expect fragments.** Three
  things, all measured 2026-08-26 while building `_dshow_report`.
  (1) `av.logging.restore_default_callback()` sends ffmpeg's lines to the
  C runtime's stderr, and a windowless app has nowhere for stderr to go —
  redirecting fd 2 around the call captured zero lines, twice. The default
  callback, which posts to `logging.getLogger("libav.*")`, is the only
  route that works under pythonw. (2) That logger inherits root's WARNING
  unless you `setLevel(DEBUG)` on it, and ffmpeg's lines are INFO — forget
  it and the device list comes back empty with no error anywhere. (3) What
  arrives are FRAGMENTS: one device is four records (the quoted name,
  `(video`, `)`, the newline), and off the main thread the newline is
  dropped as well. Join them and read with a regex; do not split on lines
  that are not dependably there.
- **Ask a webcam for MJPEG or you get a slideshow.** Measured off this
  camera's own `list_options`: 1920x1080 at 30 fps as mjpeg and *the same
  size at 5 fps* as raw yuyv422 — and DirectShow hands over the raw pin
  unless `vcodec=mjpeg` is in the options. The fallback drops the request
  rather than fail (a 5 fps camera is still a camera) and logs that it did.
- **`text_pil` returns a picture of the BOX it was given, not of the
  glyphs.** Centring that box puts a short string against one edge —
  a "3" clipped by the left curve of a 34 px chip, and a countdown numeral
  visibly off-centre in its disc. Crop to `getbbox()` first. Both bugs
  shipped into the first live screenshot, which is the only place they
  could have been seen.
- **`PhotoImage.paste()` exists, and the camera preview needs it.**
  Building a new `ImageTk.PhotoImage` per frame allocates a 1280x720
  bitmap twenty-five times a second and hands the old one to the garbage
  collector — on a thread that owns a Tcl interpreter, which is the
  Tcl_AsyncDelete story above wearing a different hat. One PhotoImage for
  the window's life, pasted into.
- **Do not hide the camera window from capture.** The clip bar uses
  `WDA_EXCLUDEFROMCAPTURE` because its controls float over the region
  being recorded. The camera card floats over nothing it is recording, and
  the flag has a cost that only shows up later: an excluded window cannot
  be screenshotted, shared or recorded BY THE OWNER either — not by this
  app's own `ctrl+f11`, not by Teams, not for a bug report. It withdraws
  and pumps three ticks before grabbing the desktop instead, which costs
  one repaint at the moment the screen is about to be dimmed anyway.
- **Tk takes the foreground the moment it REALISES a window, and
  `WS_EX_NOACTIVATE` does not stop it.** Measured step by step,
  2026-08-26: with the window `withdraw()`n, `overrideredirect`, topmost
  and already carrying the no-activate flag, the foreground was Chrome
  before `update_idletasks()` and `TkTopLevel` immediately after it.
  Showing it with `SetWindowPos(SWP_NOACTIVATE|SWP_SHOWWINDOW)` instead of
  `deiconify()` did not help either — the grab has already happened by
  then. The flag still earns its place (a later CLICK on the window no
  longer activates it); the first grab has to be UNDONE, with
  `SetForegroundWindow` back to whatever had it, which is allowed because
  at that instant this process owns the foreground. Repainting afterwards
  does not take it again (measured over eight repaints). Anything here
  that is a NOTIFICATION rather than a window the user just asked for owes
  this: see `capture.give_focus_back`.
- **A Tk screen switch is paid per WIDGET, at first map, and every
  `update_idletasks()` in a builder is a frame the person sees.** Measured
  2026-09-19 on the hidden desktop, raw Tk: the first map of a widget costs
  1.3-2.3 ms on this PC (one OS window each — 92 Frames 0.12 s, 92 Labels
  0.22 s), a fresh PhotoImage of any size costs nothing, a repaint of a
  screen that exists costs 10 ms. The desk's `_show` therefore unmaps the
  sheet (`place_forget`) while the old screen is destroyed and the new one
  built, and `_slide_in` puts it back — the builders' `update_idletasks()`
  calls still lay out (reqheight arithmetic works unmapped; pixels of all
  seven screens identical) but paint nothing, where before Home showed
  seven half-built frames per click. Do not read `winfo_x/y/width/height`
  of a sheet child inside a builder (unmapped, they are 1 and 0); use
  `winfo_req*`. And `config._read_toml` is cached per file version
  (a digest of the bytes — NOT mtime + size, which CI showed can stay put across
  a same-length rewrite — deep copies out): the layered config was read 13 times
  on one switch to Home and once or more per 800 ms poll, 4.7 of each
  read's 5.5 ms being tomllib on defaults.toml. What is left after both
  (Keys 0.45 s, Settings 0.35 s click-to-settled) is the first map of
  90-odd widgets; the road below that is keeping the screens built and
  remapping (10 ms), not another language.
  **Since 2026-10-23 the five places ARE kept built** (`_sheet_for`,
  `_place_fresh`, `_place_back`): a place is built on its first visit, a
  switch back raises its sheet over the others — never `place_forget`,
  which unmaps every window under it and maps them all again
  (Corrections: 326 Map events a return) — and redraws only what moved.
  A revisit, back to back on copies of his data, wall / Tk CPU ms:
  Corrections 874/320 → 204/55, Said 699/258 → 177/70, Keys 839/258 →
  255/94, Settings 449/125 → 150/31, Home 684/227 → 207/70. What is left
  is the raised sheet repainting: a raw-Tk frame of 65 widgets cost
  214/47 on the same hidden desktop that afternoon (the 10 ms above was
  a quieter machine). `_place_sig` names what a builder read that no
  poll repaints, and a change there builds the place again; a builder
  that starts reading a new source its poll does not repaint must add it
  there or to `_place_back`, or a revisit shows the old picture.
- **A switch is paint-held, and the cover has to be a WINDOW OF ITS OWN,
  not a widget.** His 1.0.3 clip still jumped with the sheet unmapped:
  putting it back started Tk's map-and-paint cascade in the open, racing
  the slide, and the bold word in the bar shoved its neighbours first.
  Since 2026-09-22 `_show` lays a photograph of the pane over it
  (`widgets.PaintHold`: BitBlt from the pane's own DC, 1-2 ms; a layered
  "Static" popup owned by the desk's frame, click-through, never
  activating, directly above the frame in the z-order), builds unmapped
  as before, puts the sheet back and `_settle`s it (idle work + WINDOW
  events only, two rounds on every screen) UNDER the photograph, then
  changes the bar's word and slides the new screen's own finished
  picture in on the cover. The compositor keeps every top-level's surface
  whole, so the desk paints completely under a popup; a Tk CHILD laid over
  the pane cannot do that — children share the frame's surface and clip
  one another, so nothing under it paints until it goes. Measured with a
  sampler BitBlt-ing the window every 8 ms (PrintWindow blocks 574 ms
  behind a busy Tk thread; BitBlt from the DC does not): distinct blank
  or half-built frames per place switch, before 1-7, a child Label cover
  0-9, the popup 0 on every switch; the bar's word 16-80 ms ahead of the
  page before, 0-8 after. The price is the paint moving in front of the
  reveal: frozen time Keys 58 -> 243 ms under the sampler (131-153 ms
  without it, 83 of them the settle), and the arrival's 96 ms now follows
  the paint instead of overlapping it. `_settle` takes window events, so
  a click can land mid-switch: `_switching` makes `_show` keep the newest
  wish for after. The bar's command ignores the lit place (`_nav_go`);
  `_show` itself still rebuilds on purpose.
  **Three more things the review of that change found, all held by
  tests.** (1) A second rebuild in the same press must not photograph a
  third picture. The pile's [Type the recovery key] ran `_show("Settings")`
  and then `_settings_go`: the first frame of the arrival was already on
  the cover, and the tab's `cover()` re-photographed the FINISHED General
  tab at y 0 — Home, then General for ~85 ms, then the tab asked for. So
  the arrival's first frame, and the bar's word with it, is the loop's
  next turn (`after(0)`; `nav.selected` is set at once, the pixels come
  with the frame), and a switch or a tab that starts while an arrival is
  pending FOLDS into it (`_hold_for`): the cover stays as it is — it
  shows exactly what is on the glass — nothing is photographed, and the
  arrival goes on from its step with the new finished picture. A door
  that lands on a place and changes something there passes `then=` to
  `_show` and does it under the same cover. Counted off every picture
  the cover presented: 0 intermediate pictures on the recovery-key door
  and on `_show` + `_settings_go` in one callback (1 before). (2) On the
  path with no cover, a rebuild inside the old slide cancelled it and
  left the sheet 16 px low for good: `_end_slide` FINISHES what it stops
  (y 0). (3) The X is a window event, so `_settle` can run `_close`,
  which destroys the root and buries a window no mainloop owns; the loop
  stops the moment `closing` is set and every caller asks before going
  on. The cover's two bottom corners are cut round (`SetWindowRgn`, 8 px
  at 96 DPI) on Windows 11, where the desk's own corners are round —
  looked at through the region, not yet on a real screen.
- **A Windows-key chord IS takeable, and the code used to say it was not.**
  `parse_binding` refused Win as a modifier on the reasoning that "a tap of
  it that nothing consumed opens Start". That reasoning is about Win
  ALONE; it does not survive contact with a chord. Measured 2026-08-26,
  three runs of a bare low-level hook: `Win+Shift+S` with the hook merely
  watching brings up `XamlWindow / "Snipping Tool Overlay"`; with the hook
  returning 1 for the `s` key-down while Win is held, NOTHING opens; and a
  bare tap of Win with that same hook installed still opens Start
  (`Windows.UI.Core.CoreWindow / "Search"`). So no registry key, no
  `DisabledHotkeys`, nothing turned off in Windows — swallow the trigger
  and leave Win itself alone. A Win chord is now the ONE exception to "tap
  keys are not swallowed" (`hotkey._takes_the_key`), and the exception is
  narrow on purpose: a Ctrl/Shift/Alt chord is not usually the shell's.
- **Three-and four-key chords always worked; nothing needed adding.**
  `Binding.mods` is a frozenset and the dashboard builds a chord from
  `held_modifier_groups()`, which asks Windows what is down at the moment
  the trigger lands. `ctrl+shift+alt+f6` has parsed since chords existed.
  What was missing was only the Win group in `_SIDES`/`_MOD_ORDER` — and a
  test saying the capability is there, because a capability with no test
  is one that gets optimised away.
- **Pillow antialiases NOTHING, and the editor's ink is on a picture
  people look at closely.** `ImageDraw.line`/`.polygon` write hard pixels:
  every diagonal was a staircase and it was plainly visible at 1x. Marks
  are drawn at 4x on their OWN rectangle and resized down with LANCZOS
  (`_ink_stamp`, the same trick `icon()` and `rr_layer` use), backing off
  to 2x or 1x when the rectangle approaches a screenful — 4x a 2560x1440
  bbox is 59 MB. And it is cached per mark, keyed on the points: a
  committed mark never changes, a crop only moves where it is pasted, and
  without the cache every hover repaint would re-oversample every stroke.
  0.8 ms to repaint five marks against 41 ms to render them.
- **An arrow's shaft must stop at the notch, not at the point.** Drawn to
  the tip, a 3 px stroke pokes out the far side of the head — the little
  nub in the first screenshot of this editor. And the head wants four
  points (tip, two barbs, a notch pulled back along the shaft), not three:
  a plain triangle on a thin shaft reads as a wedge. `arrow_shape` is the
  geometry and `tk_arrowshape` translates it for the live canvas preview,
  so the arrow you drag is the arrow you get.
- **A key that means two things needs a latch, because a poll is not an
  event.** The camera card reads Esc with `GetAsyncKeyState` at 66 Hz (a
  borderless topmost window does not get the keyboard for free — the same
  reason the selector does), and Esc there cancels a countdown first and
  closes the window second. A human tap holds the key for eighty
  milliseconds, so without remembering that it was already down, one press
  did both: measured 2026-08-26 on a scripted 60 ms tap, which cancelled
  the timer and closed the window every time. Latch on the down edge and
  release on the up.
- **The lens is released by the shutter, not by the editor.** `_fire`
  calls `Camera.close()` before the flash and before the file is written,
  and `Controller.stop()` closes it too. A test asserts the ordering,
  because nothing else can see it and the light beside the camera is the
  only thing the owner has to go on.
- **Hebrew in console output** shows as garbage unless
  `$env:PYTHONIOENCODING='utf-8'` — display-only, data is fine.
- **There is no `classic` to mirror to any more** (removed 2026-09-08).
  The rule used to be: land shared files on both branches in one change,
  and never by checking `classic` out — a checkout swaps the working tree
  under the app the owner is using. If two versions are ever wanted again,
  that worktree rule is the one to bring back with them.
- **The 2026-09-07 redesign is UNCOMMITTED on purpose.** LAMPLIGHT, the
  four places, the drawn keyboard, the settings sentences and the shelf
  are all in the working tree and none of it is staged or committed: the
  owner asked for it to stay that way until he has seen it, so that one
  git command throws the whole thing away. Do not `git add`, commit,
  stash or checkout it on his behalf, and do not add files to `fonts\` or
  anywhere else that a `git checkout .` would leave behind — an untracked
  file is the one part of this he could not undo.
- **The look lives in `skin/` and is meant to be deletable.** Every hook
  into it is `try: import skin / except: skin = None` in FRONT of code
  that was not otherwise touched, and `ui.py` still carries the ORIGINAL
  hex literals under the repaint hook — so `rmdir /s skin` really is the
  revert, and two tests assert it. Do not "tidy" those literals to match
  the new palette; that would quietly make the revert stop reverting.
  A name added to the skin must ALSO be added to `ui.py`'s pre-`# --- SKIN`
  block at an OLD-palette value, or deleting `skin\` gives back a
  half-repainted window instead of a coherent old one. `SKIN.md` has the
  rest.
- **A colour is decided in exactly one file, and a test now enforces
  it.** `skin\palette.py` is the table; `UI_NAMES` carries 47 of them and
  `repaint(globals())` writes every one into `ui.py`. The defect this
  answers was real and it was invisible: fourteen `#rrggbb` literals were
  spelled out INSIDE `ui.py`'s own widget constructors, below the
  `# --- SKIN` marker, so `repaint` silently skipped them and three
  further names (`LINE_HI`, `FOCUS`, `ACCENT_ON`) existed in the skin and
  not in `ui.py` at all.
  `test_the_window_has_a_name_for_every_shade_its_widgets_draw`
  fails on any `"#rrggbb"` appearing below that marker. Its sibling,
  `test_every_colour_the_palette_promises_is_the_contrast_it_claims`,
  is there because the palette carried its ratios as PROSE — "15.35 : 1"
  in a docstring that no test could contradict — and asserts AA on every
  text colour over three surfaces, `FAINT` bounded from BOTH sides
  (3.0 ≤ x < 4.5: it is the one shade allowed to fail, and a well-meaning
  lift turns it into a second body colour), the label on the accent fill,
  and the five dot states against `#1a1a1a`. Never eyeball a new colour;
  compute it, and put the number in the table.
- **`fonts.py` must run BEFORE anything asks GDI for a face, and a test
  holds the order.** Being installed under `HKCU\...\Fonts` is a promise
  to the next logon, not an answer to `CreateFontW` in this process:
  measured 2026-09-06, past a reboot and seventeen days after
  `install_fonts.py` ran, a fresh process asking for "Rubik" got Arial,
  so `ui.pick_face(["Rubik"])` returned Segoe UI and the whole app had
  been drawing in the fallback face without a word about it.
  `fonts.load()` (`AddFontResourceExW`, `FR_PRIVATE`, idempotent, never
  raises) is called at the import of `ui.py` and of `visual_qa.py`, and
  `test_the_app_hands_gdi_its_own_fonts_before_it_asks_for_one` asserts
  that the `_fonts.load()` call in `ui.py` comes before `pick_face` —
  because a load that runs after the question changes nothing that run.
  Through GDI there are only TWO real Rubik weights, 400 and 700 (the
  Skia path is different — see the variable-font trap below), so a design
  that wants a third step has to get it from size or colour.
- **A glow that does not reach alpha 0 inside its window IS the window.**
  The status dot's halo was a radial gradient of radius 26 px in a 38 px
  layered window: alpha 27 at every edge midpoint, and the owner saw "a
  square" on every wallpaper and title bar it crossed. UpdateLayeredWindow
  composites the whole rectangle, so any non-zero pixel on the border
  draws the rectangle. Every soft thing on a Glass has to end strictly
  inside its box (the dot's halo ends at `HALO_R` = 18 px, alpha 0 on the
  whole border; the mark tile stood in for the dot for one afternoon on
  2026-09-19 and the owner asked for the disc with its halo back that
  evening — `skin\mark.py` still draws the boot card's badge), and
  `test_the_dot_glows_to_nothing_inside_its_own_window` walks the whole
  border of every state) — and check it by rendering, never by the
  radius alone: `Dither=True` and antialiasing both reach past a number.
  Related, and the trap that is easy to re-arm: **where the dot is has
  ONE answer and three followers.** The answer used to be `[dot] corner`
  alone, read once at startup; since 2026-09-07 it is `[dot] x/y` when
  they are set (`-100000` in both means "never dragged, use the corner")
  and the corner otherwise, and the one function that says so is
  `skin\dot.spot` — which is `overlay.dot_spot`, the same arithmetic
  given a different box, so the glass dot and the Tk fallback cannot
  disagree. `skin\dot.place` is still the corner HALF of it and is what
  a caller with no saved position to consider asks for. The three
  followers: `skin\dot.spot` (the window itself), `skin\boot._landing`
  (where the reveal's light lands — pass it `x, y` or the light arrives
  in a corner the dot has left), and `overlay.HintCard.origin` with
  `dot_corner=` (where the shelf and the key card stop short of it).
  `[hint]` and `[shelf]` say `corner = "dot"` and `config.load` resolves
  the word, so a Config never carries it. Hard-coding "top-right"
  anywhere in that chain puts a card on the dot or lands the light in an
  empty corner.

  **The cards follow the DOT, not only the corner — since 2026-09-08.**
  This paragraph used to say the opposite and called it permanent; the
  owner then asked for it in as many words ("I want it to be able to
  move where the dot is"), so the question it left open — "beside a dot
  that is nowhere near an edge" — has an answer now, and the answer is
  `overlay.beside_dot`: ABOVE the dot when the whole card fits above it,
  BELOW when it does not, centred on the dot and slid back inside the
  WORK AREA OF THE MONITOR THE DOT IS ON (`overlay._monitor_work`, not
  the primary's — the screen on the left starts at x = -1920), clamped
  last against the whole virtual desktop, and never sharing a pixel with
  the dot. A card taller than the room above and below goes beside it,
  on the side with more room.

  The three rules that decide it, in `HintCard.origin` and in this
  order: a position HE dragged this card to wins; then the dot, if this
  card FOLLOWS the dot and the dot has been dragged out of its corner;
  then the corner, exactly as before. "Follows the dot" is `corner =
  "dot"` in the file and it is carried past `corner_for` — which erases
  the word — as `HintConfig/ShelfConfig.follow_dot` (`config.follows_dot`),
  because a card that NAMED the dot's corner must keep it while a
  follower moves. main.py hands a follower `dot_at=self._dot_beside`, a
  callable and not a number: the dot moves and the cards are built once,
  at startup. It answers None while the dot is still in its corner, and
  None means the corner rule — which is why every corner test written
  before this still passes unchanged.

  Changing it still has to answer the placement question for all four
  cards at once; the notification and review cards are NOT followers
  (`[notify]`/`[review] corner` never says "dot") and were left alone.
- **Moving the dot is a LIVE command, and the two gestures on the disc
  live on different Windows messages.** "Move the dot" (Settings ›
  General, beside the corner menu) goes down `control.py` as `dot` /
  `do = move`, the app arms
  `overlay.StatusDot.move()` for `DOT_MOVE_S` seconds, and the dot's
  own painter picks that up on its next frame — nothing restarts, which
  is the whole of the owner's complaint. While it is armed the disc
  answers **HTCAPTION** instead of HTCLIENT, so Windows runs the drag
  and the press arrives as `WM_NCLBUTTONDOWN`; the shelf's toggle is on
  `WM_LBUTTONDOWN`, which Windows never sends for a caption pixel. That
  is why "a drag must not fire the click" needed no travelled-far-enough
  test here, unlike the notify card. The glow answers HTTRANSPARENT in
  BOTH modes — a temporary mode does not get to make the light take
  clicks away from the window underneath. Move mode is a DEADLINE and
  not a flag because the dashboard hides itself for it: something has to
  end the wait when he presses the button and walks away, or he is left
  with a dot that will not open the shelf and a control window he cannot
  see. The dashboard has its own longer backstop (`DOT_WAIT_S`) for an
  app that stops answering mid-drag.

  **Since 2026-09-21 the move is FRAMED, from both doors.** The shelf's
  head band has a Move button (`shelf_card.MOVE`, its glyph the dot
  itself — the owner read a four-arrow glyph as "it moves the bar"),
  and it and the desk's button both land in `main.App._dot_move_begin`:
  the shelf closes, the dot is armed with `hold=True` (a drop no longer
  ends the mode — he may drag again; `rest()` is a no-op while the hold
  stands and `end_move()` clears both), and `dotmove.MoveFrame` puts up
  one click-through Glass per monitor with `move_card.glow` on it (a
  warm rim, alpha 0 well inside, ~0.18 of the shorter side in) and the
  Done card at the top-centre of the monitor the dot is on. Four doors
  out, all through `MoveFrame.pressed`: Done (a click), Enter, Esc, and
  `DOT_FRAME_S` (180 s). Done and the deadline keep the dot where the
  last drop put it (every drop was already written by `placed`); Esc
  puts it back through the same `placed`. The keys come off the global
  hook (`_popup_key`, first in line, no pointer gate — the shelf's
  argument for its Esc). Two z-order facts that cost an evening each
  elsewhere: every window here is topmost and the NEWEST topmost is on
  top, so the lights are slipped UNDER the dot (`Glass.under`,
  `StatusDot.hwnd`) AND the dot's painter raises itself the frame a
  move begins — whichever is built second, the dot is on top; and the
  Done card's frost is grabbed BEFORE any light exists, because the
  card sits inside the top band. `_dot_move_pressed` does its work on a
  thread of its own: Esc writes config.toml, and the hook is where
  300 ms is a dropped hook. `dashboard.DOT_WAIT_S` is longer than
  `DOT_FRAME_S` on purpose.

  **The same evening, the shelf became a BUBBLE and the Done card grew
  a map.** Three more asks after his first try: "the tab opens very far
  from the dot" and, with the dot dragged to the middle, "the tab should
  move with it"; "a speech bubble — the corner nearest the dot sharpens
  into it"; and "Options — hover it and a little screen opens with my
  screens and four dots, each corner; click one and the dot goes there".
  The first had a cause: `[shelf] x/y` from a drag days before beat the
  dot (HintCard.origin's first rule). `shelf.ShelfCard.origin` now asks
  the dot FIRST and ALWAYS when it follows one — `main._dot_rect` hands
  it the rectangle in the corner too (the key card keeps `_dot_beside`)
  — with a field inset by the margin and `DOT_GAP` = the tail's length
  plus daylight; `placed` writes nothing for a follower. The face is
  `skin\bubble.py`'s outline: ONE path walked round the whole shape
  with the tail written into the edge that faces the dot, each leg
  leaving the edge — or the corner ARC, when the base sits on the
  corner — with its tangent, bowing in, meeting a near-point apex;
  four drafts died before it ("a triangle glued on has a break"; a round
  tongue was "too delicate"; the last word was "a triangle whose legs
  were cut with a circle, a relatively sharp tip"). The shelf's shadow
  is gone at his word ("the greyish-black transparent thing around it").
  The tail lives in the window's SHADOW margin (`bubble.reach()` <
  `shelf_card.SHADOW`, asserted) and takes no clicks. The map:
  `move_card.OPTIONS` opens it on hover (`open=` on measure/regions/
  compose; the card grows downward, same width), skin\move.py rebuilds
  the window taller in place and folds it when GetCursorPos leaves the
  window — the hit test's transparent pixels cannot say "still on the
  card". A bead is `corner:<i>:<tl|tr|bl|br>`, main resolves it against
  `capture.monitors()` (the order the map drew) and `_monitor_work`,
  `overlay.corner_spot` does the four corners `dot_spot` never learned,
  and the move ENDS on it — a corner is an answer. `_dot_move_end`
  releases the hold in its finally, LAST: `held()` is what says the
  move is over.

  **NEITHER PAINT PATH'S DRAG CAN BE DRIVEN WITHOUT A REAL MOUSE, and
  the second half of that was measured on 2026-09-08.** The glass path
  is Windows' own modal move loop, which wants real input, and the
  window's position is re-applied by every `UpdateLayeredWindow`, so a
  `SetWindowPos` standing in for a drag is undone before the message
  lands. The Tk fallback looks like the way round it — it tracks the
  drag with its own `<Button-1>` / `<B1-Motion>` bindings — and it is
  not: Tk builds a mouse event's position from `GetMessagePos`, which
  reports the last message taken OFF THE QUEUE, and `SendMessage` never
  goes near the queue. Probed on the hidden desktop, every synthetic
  press arrived at the real pointer's coordinates, outside the disc, and
  `press` returned having done nothing. Everything AROUND the drag is
  covered headlessly — the pipe
  (`test_the_move_button_reaches_the_running_app_down_the_real_pipe`),
  the arming and the HTCAPTION answer
  (`test_the_real_dot_window_moves_while_the_app_keeps_running`), the
  deadline, the clamp and the write — so what is left for a hand on the
  mouse is the drag itself and nothing else. Do not spend an evening on
  it again.
- **A glass hook is named `<thing>_run`.** The shelf's is
  `skin.shelf_run(card)`, registered in `skin\__init__.py` exactly the
  way `notify_run` is; `tests.py:14791` enforces the naming rule, and a
  hook that does not follow it is a hook the fallback path cannot reason
  about.
- **Tk antialiases NOTHING, and that is measurable.** A 400x400 grab of
  canvas primitives came back with exactly two distinct colours. So a
  chroma key is bit-exact clean for canvas items (there are no partial
  pixels to fringe) and completely unusable for anything Pillow drew. The
  first release animation was Tk canvas items and was rejected on sight as
  pixelated. What draws antialiased light over the live desktop is
  `UpdateLayeredWindow` + Skia — AGENTS rules ULW out for the ask card
  because it "erases Tk", which is not a cost for a window that is only a
  picture. See `skin/glass.py`.
- **skia-python's CPU rasteriser blends at 64 ns a pixel, and the GPU is
  3400x faster.** The CPU number is perfectly linear and unchanged by
  colour type, alpha type or colour space: a full-screen alpha rect at
  2560x1440 is 238 ms, `kSrc` is 1.34, a big radial gradient 160-240. On
  the GPU the same fill is 0.07 ms and a 60 px Gaussian blur is 0.09.
  `skin/gl.py` builds the OpenGL context by hand (skia-python ships
  `GrDirectContext.MakeGL` but no windowing: a hidden 8x8 window, a pixel
  format, `wglCreateContext`, ~270 ms once) and `skin/glass.py` reads the
  finished frame back into the layered window's DIB — 4.33 ms at 1440p,
  which is the whole price. A GL context is THREAD-AFFINE, so the contexts
  live in a threading.local and the status dot never gets one.
  Without a GPU everything still works and looks quieter: `skin/burst.py`
  is written to the CPU budget and `boot.py` picks between them on
  `glass.on_gpu`. Do not draw a large soft fill on the CPU path.
- **The same reveal renders DIFFERENTLY on the two paths.** `skin/reveal.py`
  measured 2.4% of one frame pure white on the GPU and 38% on the CPU
  rasteriser. It is never drawn there, and its tests skip when there is no
  context rather than testing a path the app never takes.
- **A runtime shader needs its WHOLE uniform block, in declared order.**
  Supplying 8 bytes for a `float2 + float` gives every uniform zero,
  silently — no error, no warning, just a black frame.
- **A reveal is rejected for its SHAPE, not its length.** Two attempts
  failed here. The first was 880 ms — "it appears for half a second, you
  can barely see it". The second kept the same shape and stretched it:
  420 ms of wind-up and 2400 ms of aftermath, and the verdict was the
  same. A card 24 degrees off screen centre costs a gaze about 300 ms just
  to ARRIVE at, so a wind-up shorter than that is one nobody sees begin,
  and 880 ms sits entirely inside one attentional-blink window. What works
  is build 45-55%, payoff 5-12%, decay 35-45%, total inside the 2-3 s
  "subjective present" so it is remembered as one gesture. The current
  moment is 2580 ms at 52/5/43, and `test_the_moment_is_mostly_wind_up`
  holds it there. Two details carry more than their weight: the impact
  CUTS to a composition that is already formed rather than growing one
  from a point, and the 110 ms hitstop after it is what lets the eye catch
  up.
- **The four Rubik files in `fonts\` are ONE variable font.** All four
  report weight 300 and identical advance widths — asking for
  `RubikMedium.ttf` and expecting Medium silently gets Light. Pin the
  `wght` axis with `makeClone` (`skin/boot.py::_rubik`).
- **Branch switches restart the running instance** (~25 s of model
  loading). That is expected, not a crash.
- **The feature keys work DURING a dictation, and that is load-bearing.**
  Until 2026-08-30 they did not: `PTTStateMachine` fired taps only in
  `IDLE`, aborted the recording on any other key mid-HOLD, and ignored
  everything while LATCHED. The owner's report was that Ctrl+F10 "had
  simply vanished — there is no such button, because the app is locked
  onto the audio." Five rules replaced that, and none of them is
  cosmetic:
  - a key this app has BOUND is never a stray keystroke, so it fires
    instead of aborting; only an unbound key still kills a hold, and
    Ctrl+C still does (on the C);
  - a modifier alone DEFERS rather than aborting — every chord starts
    with one, so aborting on the way down made `ctrl+f10` and
    `win+shift+s` unpressable by construction;
  - the key HOLDING a recording open is not a chord modifier
    (`_match_tap(exclude=)`). Without this, `win+shift+s` reads as
    ctrl+win+shift+s and never matches; with it, bare F8 cannot quietly
    become `ctrl+f8`;
  - screen keys (ask-the-screen, screenshot, screen recording, camera)
    fire in every state; the four that touch TEXT AT THE CURSOR are
    refused while the hotkey is HELD and allowed while LATCHED, because
    latching is what frees the hands (`App._tap_allowed`);
  - Escape belongs to whatever is on screen, and the recording is last in
    line for it (`App._esc_is_claimed` -> `cancel_guard`).
- **WHERE a dictation goes is decided when it STARTS, not when it
  transcribes.** `_handle` used to re-read `vqa.sink_active` at the far
  end. Once the ask card can be opened mid-sentence, that reading is of a
  different moment than the one the user was in: a paragraph dictated
  into Chrome was swallowed by a card opened 55 seconds later, and the
  `...` marker left behind could not even be cleared, because the card
  had the foreground. The decision rides the queue item. Same for the
  paste target — the window at the key RELEASE is preferred, unless it is
  one of ours (`injector.is_our_window`), and then the window at the
  press is the only honest answer.
- **`injector._board_lock` is the process-wide clipboard queue, and a
  retry loop is not a substitute for it.** `OpenClipboard` does NOT
  serialise two threads of the same process — the second gets a success
  it cannot honour — so `_open_clipboard`'s retry never fires and the
  next call raises Windows 1418. `App._cursor_lock` never covered this:
  capture.py writes from `capture-shot`, the lookup box from
  `lookup-copy`, and neither has heard of it. Measured 2026-08-30 with
  `copy_image` firing 4 ms into each paste: **the clipboard held the
  screenshot rather than the transcript at read time in 39 of 40 pastes
  without the lock, 0 of 40 with it.** Anything new that touches the
  clipboard goes through `injector`, or takes `injector.board_held()`.
  Two rules fell out of it and both are load-bearing. `set_text` takes the
  board BEFORE bumping the claim counter — claim-then-write is only safe
  while the two are microseconds apart, and a queued write leaves the
  claim visible with nothing behind it, at which point `read_selection`
  concludes the user copied something mid-capture and throws away the
  answer to its own chord. And **no UI thread may take the board**: the
  longest holder is a lookup that found nothing selected, at 2.1 s, so
  popup.py's already-threaded copy button has been joined by the ask
  card's, the capture editor's, the toast's, and the dashboard's
  `copy_last`. Separately, `injector.inject` now saves and restores ALL
  formats when the clipboard holds something it cannot describe as text —
  otherwise the transcript pastes over the screenshot just taken, which is
  the headline gesture undoing itself.
- **The "..." marker's Backspaces are blind; they go only while nothing
  could have moved the caret.** The foreground window is not enough: it
  is a whole browser or a whole Electron app, whose focused control is the
  top-level window itself (measured), so a Ctrl+Tab, a click into another
  box or a few typed letters sent the Backspaces into the user's own text
  (2026-09-23 audit, A29/A60). `injector.Marker` holds the baseline taken
  BEFORE the marker's paste: `hotkey.keys_typed()` (keys that reached the
  app from a hand and can move a caret — `_reaches_the_text` says which,
  a lone Alt tap included), `hotkey.keys_sent()` (the app's OWN
  SendInput: a review Accept selects the whole field), a click watch
  counting every button press — our own cards too, a notify card opens
  another conversation in the same Claude window — with GetAsyncKeyState's
  "pressed since" bit for taps shorter than a poll, the focused control,
  and an open menu; a press on one of ours that holds the foreground (a
  screenshot's drag) is the one exemption. Anything moved →
  `MarkerMovedError` → the clipboard, unless something was copied since
  the marker landed (`copied_since`): then that stays and the text is on
  the shelf. And the erase waits for every modifier to come UP: a
  Backspace under the next dictation's held Right Ctrl is Ctrl+Backspace
  and deletes words (1 of 256 erases in five days). `App._hands_off`
  waits holding NO lock, for as long as the next dictation is recording,
  5 s otherwise; never inject a Ctrl up to clear it, that ends the next
  dictation. The typed-key count confirms a remembered Win/Alt/Ctrl with
  Windows (`held_probe`) — a Win+L loses the key-up on the secure desktop
  — while the chord matcher stays on the events it is fed. Do not "fix" any of it by
  reading the marker back with Shift+Left + copy: arrows move visually in
  a Hebrew line, and the copy chord is an interrupt in a terminal. And
  once the paste chord is sent, `inject` never raises: a failed clipboard
  restore is a status (A109).
  **And the marker goes up BESIDE the decode, not in front of it** (A32,
  2026-09-24). Its paste is ~0.35 s (the chord, then restore_delay_ms for
  the target to read it) and every decode used to wait it out; the decode
  is p50 0.70 s and under 0.35 s in 2 of 230 dictations, so on a thread of
  its own (`App._marker_beside` → `_put_marker`) the wait is hidden.
  `_handle` joins that thread right after the decode, before anything
  reads `shown` or `marker` — never move a use of either above the join,
  or the Backspaces can arrive before the "..." exists. The logged "to
  the paste" runs from `_on_stop`'s `released` (on the queue item) to
  `injector.last_paste_at()`, the transcript's chord (per thread), and no
  longer includes the restore wait that follows it.
- **Our own windows and the owner's screenshots: keep them out of the
  DRAG, not out of the PICTURE.** This rule used to read "our own windows
  must not appear in the user's screenshots" and it was wrong, which cost
  the owner the one card he most wanted to send somebody. The flag is
  `capture.hide_from_capture` (WDA_EXCLUDEFROMCAPTURE) and it works —
  re-measured on the status dot's own window, 3600/3600 magenta pixels
  before, 0/3600 after — but it is ABSOLUTE: a window carrying it is
  invisible to every grab on the machine, the owner's own included. The
  notification card that says Claude has finished wore it, so pressing
  `Win+Shift+S` appeared to make it vanish; it never did, the compositor
  was simply leaving it out of the freeze the selector paints itself
  with. Removed 2026-09-04 from the dot, the hint card, the review card
  and both paths of the notification card (`overlay.py` and
  `skin\notify.py` — the glass path is the live one).
  **What replaces it is ORDERING.** `capture.Controller._shot_flow`
  freezes the desktop with one `ImageGrab`, hushes the cards on the very
  next line, and only then maps the selector: they are in the picture and
  off the live screen for the drag. `hush()`/`unhush()` on the overlay
  cards only set a `threading.Event` — they are called from the keyboard
  hook, where the budget is 300 ms — and each card's own loop does the Tk.
  A card that ARRIVES mid-drag is the real race, and a hushed card
  refuses to map at all. `capture.py` gets the callable injected by
  `main.py`; it must not import `overlay.py`.
  **THE HUSH IS WIRED ON ALL THREE GLASS CARDS SINCE 2026-11-27.**
  `main.py::_hush_overlays` calls `hush()` on the notification card, the
  review card and the hint card; `skin.on()` is true on this machine, so
  all three take their glass loops. `skin\notify.py` reads the flag.
  `skin\review.py` reads it since 2026-11-10: no review card is MAPPED
  while it is set (the card's line would otherwise bring the next one up
  mid-drag every time one left) and the clock waits; a review card
  already up stays where it is, under the selector. `skin\hint.py` reads
  it since 2026-11-27 (`[hint] hush`, false = the old way, read at the
  hush only so an unhush always goes out): for as long as capture.py
  holds the screen - a screenshot's selection and editor, the camera, a
  screen recording for its whole length, where a card up would be in the
  mp4 - the key card is OFF it (taken down if it was up, never put up or
  raised by a change), and the LATEST card goes back up when it ends, or
  none if the dictation ended meanwhile. The Tk fallback does the same
  with withdraw. `test_the_key_card_waits_out_a_screenshot_selection`
  drives the glass loop.
  **The one exemption is the clip bar** (`ClipBar._build` and
  `_build_frame`), and the line is STILL versus MOVING, not ours versus
  theirs. A screenshot has an instant to freeze; a recording does not, so
  the bar would be in every frame of the mp4 and cannot be cropped out —
  it sits *inside* the region being recorded, and the recorder's
  `BitBlt ... SRCCOPY | CAPTUREBLT` exists precisely to include layered
  windows. Measured 2026-08-25: 60000/60000 pixels before the flag, 0
  after. Leave those two calls alone.
- **The notify column's glass is the COMPOSITOR'S blur, live — on one
  window PER CARD, never on the column's own window, because a window
  region does not cut it.** Until 2026-10-18 the frost under the cards was
  one ImageGrab, blurred, taken when the window was built, so a window
  moved behind the column stayed the old picture; he asked for it live.
  `Glass.blur_behind()` (SetWindowCompositionAttribute, accent state 3,
  what the taskbar uses) has DWM blur what is behind every frame — and it
  fills the window's WHOLE RECTANGLE whatever the picture's alpha. The
  first version cut the column window with SetWindowRgn and shipped a dark
  square frame round the column, margin and gaps included (his report,
  2026-10-19). Measured that day on the real screen over a striped
  pattern (he allowed three seconds; the hidden desktop composes
  nothing): a layered window and a plain one cut with SetWindowRgn, and a
  DwmEnableBlurBehindWindow region, all blurred every pixel of their
  rectangle; acrylic (state 4) the same. The ONE shape the compositor
  honours is Windows 11's own corner (`Glass.round_corners`,
  DWMWA_WINDOW_CORNER_PREFERENCE = ROUND, radius 8 px = `DWM_RADIUS`, its
  1 px border switched off). So skin
otify.py puts a click-through blur
  window exactly the size of each piece (`stack_shapes`: the Clear-all
  pill and every card) under the column (`sync_behind`, `Glass.under`),
  moves them with it on every WM_MOVE of a drag (`moving=follow`,
  `Glass.place`), and draws the faces at `DWM_RADIUS` while the blur is
  live so the face covers every pixel the blur does. No round corner (a
  Windows before 11) means no blur: the photograph is the fallback. And
  a column that CHANGES is the same window resized in place
  (`Glass.resize` works on the GPU now): rebuilding it on every close was
  the "all the cards vanish for a second" he reported on 2026-10-18 — so
  `NotifyCard.pressed` takes one card off at once and `_gone` keeps a
  crossing engine answer from putting it back.
- **The notify door rings for what is waiting on him, not for every
  turn — and the fix was not `coalesce_s`.** Claude Code's Stop hook
  fires at the end of EVERY turn; counted 2026-09-05, 87 of the last 100
  cards were per-turn finishes, 52 of them from one session, and the
  median gap between them was 170 s. Raising `coalesce_s` would have done
  nothing: it is keyed on SOURCE and every session sends `claude-code`,
  so two sessions at once already shared one key. `idle_prompt` was no
  answer either — it has never fired on this machine (0 in `notify.log`),
  so nothing may lean on it. What holds is keyed on the SESSION
  (`Engine._key`: the session id, or `~source` for a sender without one):
  a `done` is HELD for `[notify] quiet_s` on a `threading.Timer` (the
  key ships at 0 since 2026-09-05 afternoon — no hold, the card as
  Claude stops — and the timer stays for whoever sets it), the same
  session's next arrival SUPERSEDES it unseen, and only `[notify]
  interrupt` kinds cue and arm the reminders (`_may_interrupt`,
  `_loud_unread`). Keep three things true. A held `done` must never delay
  an `input` — only `done` is ever held, so write the rule as `kind ==
  "done"` and never as a negation, or Cowork's `cu-lock` `info` gets held
  too. Never sleep inside `Engine.receive()`: the hook posts with a 3 s
  timeout, `tests.py` asserts the round trip under 2 s, and `receive()`
  runs under the engine lock the dismiss key also takes — the wait is the
  timer's, on its own thread. And a test that wants the old door says so:
  `_notify_cfg()` pins `quiet_s=0, interrupt="all"`, and the quiet door's
  tests name what they want. `Engine.test()` is `urgent` — Send-a-test
  always rings, whatever the two keys say.
- **WS_EX_TOPMOST is a bit, not a promise.** On 2026-10-10 the dot sat
  under a maximised Claude window with the bit still on — moved below
  the ordinary windows by something outside the app, together with a
  dozen other programs' topmost windows, while SetWindowPos itself
  clears the bit on every way it can do that (measured). A window shown
  once and kept for days never recovers by itself, so the dot checks
  every `overlay.DOT_ON_TOP_S` (`overlay.dig_out`: a visible window
  WITHOUT the bit above it means it was buried) and logs "the dot was
  under X" once per burial. Topmost windows above it are left alone on
  purpose. Any new long-lived topmost window needs the same check; a
  card that is raised each time it is shown does not.

## Where things live

| file | job |
|---|---|
| `main.py` | app wiring: hotkeys, worker, paste, phone endpoint, and the report tap — the screen photographed BEFORE the box opens, the five-minute window (`PROBLEM_LAST_MAX_S`) past which a stale dictation is not blamed for a fresh problem, and the diversion that sends a dictation into the box instead of pasting it |
| `config.py` / `config.toml` | settings, validation, comment-preserving writes |
| `recorder.py` | mic stream, WAV frames |
| `hotkey.py` | global hook, state machine, chords. `PAUSED_TAPS` (the screens key) are the taps that still fire while the app is paused: the "Screens off" card names that key as the way back, and a card advertising a dead key is the worst state it could be in |
| `awake.py` | the machine held awake and the screens off (`ctrl+alt+n`, the desk, the shelf, the phone). `Engine(on_dark=)` is called with the fresh `state()` when the screens mode FLIPS — `darken()` turning it on, `lighten()` turning it off, `release()` at exit — and never for `blank()`, a second `darken()` or the keep-off worker; it must only enqueue (main's `_screens_card` does), and a raise costs the screens nothing. It is how the pinned "Screens off" card hears every road at once |
| `room.py` | room for a game (2026-10-17, after a game beside the app ran the PC out of COMMIT at 98% — Windows named Ollama's gemma3:12b at 13.6 GB and this app at 6.3 GB; what sits on the graphics card is committed system memory too). A competitor is a program — not this pid, not `NEVER` (dwm, whose counter read 29.9 GB on a 16 GB card; Ollama's runner; NVIDIA's overlay, 1.9 GB idle; any python/pythonw, i.e. another copy of this app) — holding `[room] competitor_gb` of graphics memory, dedicated plus shared, from PDH's `\GPU Process Memory(*)` counters (0.1-0.2 ms a read, ~0.4 s the first, unelevated, no process opened). `Ladder` is pure (readings in, a rung out): rung 1 on the second sight (`net.hold` on the Ollama URL + `ollama_unload`, keep_alive 0; everything that asks Ollama falls to its next backend on the refusal), rungs 2 (`english_aside`) and 3 (`unload_model(for_room=)`, never under a live microphone) only while commit ≥ `commit_tight` or the competitor spilled `spill_gb`, `settle_s` apart — and rung 3 only with `[room] keep_speech = false`: since 2026-10-23 the ladder stops at the English model (his word: dictation stays possible while he plays). A competitor is also the FULL-SCREEN foreground program (not maximised, not the shell) at `room.NOTE` = 1 GB (`Ladder.pick`, `full_screen_pid`): Fortnite held 1.96 GB at commit 93% and nothing moved. The watch logs one line when it starts and names a heavy program under the bar once per process — nine days of silence could not tell a dead watch from a game under 2.5 GB; all back after `exit_s` without it (`load_model(for_room=True)`: no splash, no cue). A Start the person presses meanwhile is kept for the episode (`keep_speech`). The CPU is not a rung: measured, int8 on 12 cores decoded 3.3 / 7.4 / 23.2 s in 8.95 / 9.93 / 9.64 s against 0.30 / 0.47 / 0.53 s on the card. `tests.py` sets `room.LIVE = False`; the end-to-end proof (a python child holding 3.9 GB seen, gemma3:4b really unloaded, a lookup refused under the hold, all released after) was run by hand once and is not a test. NOTE for a probe: the venv's python.exe is a launcher, so the interpreter holding the card has a pid of its own |
| `transcribers/` | the local whisper backend and the fake one, with the `missing`/`off` stand-ins; the Gemini engine (the recording to Google) left on 2026-11-27 and `backend = "gemini"` reads as local (`config.RETIRED_BACKENDS`, one log line) |
| `rolling.py` | the dictation decoded WHILE IT IS STILL BEING SPOKEN, so the release waits only for the tail: a 95 s clip 4.9 s -> 1.05 s, 80 s 3.7 -> 1.3, 70 s 2.05 -> 0.9, and about a second whatever the length. One `Roller` per recording — started at the key down, `close()`d at the key up, `finish()`ed on the worker — reads the recorder's buffer on a thread of its own (read, never written) and hands each settled stretch to the backend's `decode_window` (`LEAD_S` and `EXT_S`, the neighbours' audio every window is decoded with, are defined here and spent there), with `main.App._polish_window` repairing it on a thread of its own while the key is still held (`Window.polished` / `polished_by`; at the release only the leading run of repaired windows is trusted). It is on by default and live — `[local] rolling`, `rolling_window_s = 25.0`, and firing on every dictation long enough to cut — 31 of them in `app.log` on 2026-10-01, a running count, so re-count it rather than quoting this one — and both knobs are the FILE'S, not the screen's. Every failure has the same answer: `finish()` returning None (nothing settled, a decode that threw, or `invalidate()` because the ask card took a slice out of the recording) means the whole recording is decoded exactly as it was before this module existed. **AND NOTHING REACHES THE SCREEN EARLY** — `[polish]`'s rule stands, "..." means not finished and text means finished and will not change, so the windows are joined in the worker after the tail and the transcript lands once, whole, as it always has. WHERE TO CUT is `cut_at`, pure so a test can drive it with numbers, and decided on the audio and not the clock: at a pause — a run of quiet at least `PAUSE_S` long — so no word is split between two decodes; only once that pause is `LAG_S` behind the microphone, so a breath that turns out to be mid-word is not mistaken for the end of one; the LATEST such pause, so a window comes out as long as `window_s` allows rather than as short as the speech permits; through the pause's MIDDLE, so both windows keep a little of the silence; and never past `MAX_WINDOW_S` = 28 s without a cut — past that it takes the quietest chunk of the last five seconds, because a quiet chunk chosen here beats the hard 30 s edge faster-whisper would choose itself. "Quiet" is RELATIVE (`RATIO` of the pending audio's 95th-percentile loud level, `FLOOR` the least that can ever count): this microphone peaks at 0.03-0.06 on many recordings and 0.3 on others while the floor between words sits at 0.0000-0.0009 on all of them, so a fixed threshold would either miss the quiet sessions' pauses or call their speech silence. And a stretch under HALF the target is refused outright — a later pause makes a longer one — unless the pending audio is about to hit the 28 s ceiling anyway. The size was measured, not chosen, and the module docstring carries the table (2026-09-13, the 69 gold clips in `corpus\` as it stood then — the 2026-09-17 reset took them, so today's `corpus\` cannot re-run it — the roller simulated over each as it would have arrived): whole recording 7.53% WER, 25 s windows 9.44%, 20 s 11.0-11.9%, 8 s 13.92% — against the three framing CONTROLS that make those readable, the same whole recording with only its framing nudged (0.35 s of silence in front 9.16%, 1.0 s in front 10.62%, the first 0.3 s dropped 11.21%). 25 s is inside that band, 20 s sits at its edge, 8 s is well outside; the wish for "no minimum" was tried and is what the 8 s row says |
| `transcribers/local_whisper.py`, the rolling half | `decode_window` is one settled stretch decoded exactly as the whole recording would be — the Hebrew model, the language pinned, the same prompt, hotwords, beam and guards, the same loop retry and the same checks after — WITH ITS NEIGHBOURS AROUND IT: `LEAD_S` of the previous window in front and up to `EXT_S` of what came after (which exists, because a cut is at least `LAG_S` behind the microphone). Bare cuts were measured to cost words at the edges (2026-09-13, the gold clips): a window ending on a breath grew a "תודה", the next lost its soft first words to VAD's onset; with a second of context either side the decoder sees what the whole recording would have shown it at that point. `_trim` then keeps the words whose MIDDLE falls inside the stretch — the middle and not the start, because the boundary sits in a pause, so a word's middle is well clear of it on one side or the other while its start and end move a few ms between two decodes of the same audio, and a word that BOTH neighbours drop is a word lost — and rebuilds the text by running the words' own strings together, never joining with spaces: faster-whisper keeps each word's leading space in `word`, and a token it split at punctuation ("'ר" after "בפיצ") has none, so a space joined one INTO the word. It touches no instance state, because the live path may be finishing the previous dictation on the worker while this runs. `transcribe_with_head` is the release: only the audio past `head.end_s` is decoded now, with the same lead and the same trim, and a tail shorter than `MIN_TAIL_S` = 2 s is not decoded alone — Whisper invents on very short clips — but together with the window before it, which is decoded again in its place. The ENGLISH decision is still made there, on the whole recording as it always was, and a recording that turns out not to be Hebrew throws every window away and goes the old way. `can_overlap` is `word_timestamps`: a backend that cannot time its words gets bare windows (`Roller(overlap=False)`) and no trim |
| `polish.py` + `translate.py` | repair pass + all chat backends (Gemini/Ollama/Cerebras/Groq) |
| `cleanup.py` / `vocab.py` | filler removal, learned words. `vocab.py` has three hand doors since 2026-09-21 — `learn_by_hand` (a typed pair stands at `replace_after_hits` at once: both sides were spelled out on purpose), `edit` (keeps the hits under a new heard form), `forget` (the next sync makes a tombstone of the absence) — behind the app's `vocab` control verb (`main.App._vocab_command`: the app owns the file while it runs) and, with nothing running, the desk's own write. The Corrections > Words tab is their face: the whole list, a search, `[+ Teach a word]`, the pencil and the cross on a row, and the `Use them` switch (`vocab.enabled`, live for the prompt too — the hotwords callable asks the config at every decode). `vocab.BUILT_IN` is the product's own name ("דסקיט" / "דסקית" -> "DeskIT", since 2026-11-30): the paste only, never the prompt; in the code, never in the file, the list or the account; the trap of that name says how |
| `study.py` | the second learning channel: when idle, re-decodes sent recordings, votes + adjudicates, learns from divergence (fast only) |
| `reading.py` | read this to me. **The Read aloud chip left the Corrections place on 2026-10-01** (MASTER.md §8) and every line below describes it as it was and still is in the tree — the module, the `read` control verb and main.py's divert are untouched, so one commit puts the chip back; nothing arms it today. One sentence on a card, read into the dictation key with the dashboard in front, and kept under the CARD'S words in corpus\read (beside the corpus, so corpus_keep never trims it) WHEN HE PRESSES THE LEFT ARROW -- the recording stands after the release, the key held again reads the same sentence over and the new take replaces the one standing (his flow, 2026-09-13 late; Left is the latch key, which the hook swallows only mid-recording, so after the release it reaches the dashboard's root binding): the card is the label, what the model made of the reading is filed in the sidecar (`heard`, `match`) and asked one thing only, whether anything came back at all -- the transcript was a verdict for an evening and he asked why he needed one ('I said it, this is the text'). Redo the last one takes a kept reading back (`forget`), Skip retires a sentence. THE DECK IS PROSE, READ IN ORDER: any .txt/.md he drops into corpus\read\texts, and when it runs dry a paragraph the polish backends write on the next of `SUBJECTS` (`Writer`, Groq then Ollama, text only, ~1 s, at most a third of the sentences carrying an English term (`mixed`), round the names in vocab.json (`names_of`), saved as written-<stamp>.txt like any other file); `plausible` keeps a lone letter, glued punctuation or a triple word off the card. His own dictations were the first source and were dropped on 2026-09-13 -- a dictation is not prose. Kept and skipped sentences (skipped.json, the sidecar's `key`) are never offered again. The app owns the mic and the models: `_on_start` decides `_to_read` at the press from the foreground window alone, `_handle` diverts the transcript (vocab applied, no context pass) to `Reading.heard` instead of pasting, the `read` control command is arm / disarm / keep / drop / forget and `status()["read"]` is what the tab draws. Two bars in [study]: read_sentences (a day's bar, in SENTENCES -- a reading is four seconds of audio and fifteen of his time, so his "five minutes a day" is twenty sentences; the panel says N of M and how many to go), read_goal_hours |
| `injector.py` | clipboard paste, placeholder, focus checks |
| `punctuate.py` / `lookup.py` | F2 rewrite-in-place / reading box |
| `visual_qa.py` | ask-the-screen: region select, vision chain, answer window, TTS; no model that can see (Ollama down, no key, gate shut — `OllamaAbsent`) is screen 12's panel on the card: a Hebrew body and three rows — install Ollama (dim on a CPU-only PC, names the tier's model), use my own key (`privacy.request` opens the consent card), turn this key off (`visual_qa.enabled = false`) |
| `capture.py` | screenshots (select, edit, clipboard, save), screen recording (BitBlt + PyAV), and the webcam photo key (dshow through the same PyAV, into the same editor) |
| `notify.py` | the notify door's engine: cleans what arrived (truncate, never interpret), the store (`notify.json`, last 100), the log (`notify.log`), the cue, the reminders, the live column (`live()` — the unread ones, newest first, capped by `[notify] stack_max`) and the dismiss/open of one card or of all of them — `open()` goes to the sender's session (`open_link`, a whitelisted `claude://…` URL, `_link` is the whole of the policy) and then raises its window; and, since 2026-09-05, the quiet door — `_hold` / `_quiet` (a `done` waits for its SESSION to go quiet, `[notify] quiet_s`), `_supersede` (the same session's older finish retired unseen), `_may_interrupt` / `_loud_unread` (`[notify] interrupt`: who may cue and be reminded), `urgent` for Send-a-test |
| `notify_card.py` | the card's words and picture, and the column's arithmetic (`stack_layout` / `stack_measure` / `stack_hit_test`, copied from capture.py's toast stack rather than imported — this module is on the startup path) — a pure painter, one `text_pil` image per string, no Tk. A PINNED card (`pinned_card()`, `pinned: True`, `button`) is the "Screens off" card: no × (a moon stands there), a footer row `BUTTON_H` tall with the footer text and one pill, and a `BUTTON` client box instead of `DISMISS` — the rest of it drags like any card |
| `notify_watch.py` | the other road in, for the half of Claude that cannot knock: Cowork runs in the cloud and has no hook to install, so this polls Windows' own notification store (`wpndatabase.db`, the toasts every app raises) and hands the desktop app's to the same engine — `[notify] watch` (`off \| cowork \| all`; "cowork" leaves the app's Claude Code sessions to the Stop hook, which has already carded them). Claude Chat is in none of it: the app raises notifications for `ccd` and `cowork` only, so a finished chat reply is announced to nothing on this machine |
| `notify_tail.py` | the early road in for Claude Code's finishes: polls the transcripts under `~/.claude/projects` (a file that grew in the last 2 min every 0.1 s, the rest of the active every 1 s, every file every 5 s — 0.08 ms a stat, 9 ms a sweep) and hands a main-chain `end_turn` with text to the same engine as the hook's own payload plus `via = "transcript"` — on most turns ~3 s before the Stop hook knocks, which notify.py then folds into the card ("THE SAME FINISH TOLD TWICE"). Only while this copy holds the door; `[notify] early`. The measurements are in its docstring |
| `notify_hook.py` | the Claude Code hook (Stop + Notification, `--install-hook` writes them into `~/.claude/settings.json`) and the generic CLI (`--title ... --body ...`) — stdlib only, always exits 0; `owner_window()` walks up the parent processes so the payload can name the window a click on the card raises, and `session_link()` reads the desktop app's own session store so it can name the SESSION inside that window (`claude://resume?session=<the app's uuid>` — the two links the app advertises for this are gated off, its log says so, and the long comment there has the measurements) |
| `problems.py` | the owner's own bug list, which is one typed line plus everything the app can attach without being asked: the store (`problems.json`, `problems.lock` beside it so the app and the dashboard cannot write over each other, open reports NEVER trimmed and answered ones aged out at `keep_resolved`; `resolve()` moves a report to fixed/closed and BACK to open, and `remove()` is the only thing that loses one — the surface calling it must ask first, and it never touches the pinned wav or screenshot), the context collection (the last dictation and its `recent\` sidecar, a copy of the wav and the screenshot pinned into `problems\` so they outlive that ring, the settings that explain a bad transcript), the screenshot thumbnails a reader redraws off (cached on path+mtime+size: 35.8 ms cold vs 0.170 ms warm, 2026-09-04; the Problems tab was that reader until 2026-10-01, the master's Reports screen is now) and the weekly digest (`problems.md`, regenerated from scratch on every write, open items first) |
| `problem_card.py` | the report card's words, geometry and picture — pure Python plus Pillow, no Tk, no window, so the whole card can be rendered to a PNG and looked at without pressing the hotkey (it was wrong for a week because it could not be). Third painter-plus-window pair in here, after hint.py / `HintCard` and review_card.py / `ReviewCard`; `dashboard.py` imports its field metrics, its hint and its keys line so the two surfaces of one feature cannot drift apart |
| `weekly_review.ps1` + `.claude/commands/weekly-reports.md` | the Saturday 08:00 review of the bug list: a scheduled task runs the wrapper, the wrapper runs the local `claude.exe` on the project command, and the command reads `problems.json`, writes the summary, the plan and the archive into `problems\weekly\`, closes only what it understood, regenerates `problems.md` and posts a card through notify_hook.py. It builds only what he answered, and it asks rather than guesses — a report it cannot explain stays open with a question against it. The command is committed (it is the routine); everything it writes is gitignored (it is his). **Since 2026-09-23 (audit A13) the wrapper pulls the inbox itself, takes every key and token out of claude.exe's environment, and runs two parts under `--permission-mode dontAsk` with explicit lists**: the owner's part (his reports and answers; may edit and commit, never push, never read `problems\inbox`) and the inbox part (other people's reports; reads, and writes `problems\weekly\<date>-inbox.md`, nothing else — a stranger's report is described, never built). It never starts claude as `/weekly-reports`: the command's `allowed-tools` frontmatter widens `--allowedTools` (measured with 2.1.280), so the run reads the file instead |
| `nightly.py` + `nightly_tests.ps1` + `install_nightly_task.ps1` | the 02:55 run of the WHOLE suite, the sixteen screen tests included — which is the only time they ever run, because `--no-screen` skips them every day he is at the desk. A Windows scheduled task fires the wrapper and the wrapper runs `nightly.py`: a card asks, and **no answer means RUN** (he rejected an idle check — a bottle falling on the keyboard in the night looks exactly like him being there and would cancel the run in silence). The trigger is outside the app on purpose, so that the night DeskIT crashed is still a night the tests run, and the monitors are never woken: measured 2026-09-08, `ImageGrab.grab()` returns a real 2560×1440 picture with the screens off. A clean night files NOTHING; a night with real failures files ONE report into `problems.json` for the Saturday routine to rule on; the machine's one known flake is named in `KNOWN_FLAKES` and files nothing on its own; a run he stopped is recorded as stopped. State lives in `problems
ightly\` — an OS-held byte lock so two runs cannot overlap and a dead one wedges nothing, and a `stop` file. **The desk's Stop tests button went on 2026-10-01** (MASTER.md §8); to end a run by hand, `python -c "import nightly; nightly.ask_stop('.')"` writes the same file. `install_nightly_task.ps1` is NOT run by anything here; it changes the machine, so he runs it himself |
| `server.py` | two doors, one set of routes (`Routes.handle(route, body, phone)`, a table per door). `PhoneServer` is the loopback door on the `[server]` port, plain HTTP, every POST route bearer-token gated, the Claude hook's `/notify`, `tailscale serve` until the phone plan's stage 6; it runs while the switch is on OR the hook is connected, and with the switch off it answers only `/notify` and `/health` (`HOOK_ROUTES`, asked per request). `PhoneDoor` is the one a phone reaches over the network: `net.serve_tls`, a client certificate the account lists, no bearer, no `/notify`; it opens with a phone in the account, the switch on, this PC's one yes and the person's yes to the `account` consent (`main.App._doors`, `privacy.granted`: Offline mode and a lost internet leave it open), and it reopens when the key on disk is not the one it opened with. A busy port falls through 20 tries into state.json, loudly in the checkout. **`/stream` (stage 2)** is the phone door's alone and in no table: a chunked POST the keyboard writes while the person speaks, read by `_PhoneHandler._stream` as frames (`read_frame`: a kind, four bytes of length, the bytes; `H` the head, `A` PCM, then exactly one `E` with the PCM's byte count and SHA-256, or `C`), fed to `Routes.stream(phone)`'s phonestream.Session, and answered once, at the end, after it checked, with /transcribe's own answer (`Routes._answer`, the roller handed on). A stream that breaks, does not check or is not 16 kHz mono 16-bit is answered `{"whole": true}` and the phone sends the WAV to /transcribe; a cancel is said, never inferred. **Every answer waits for the body's own end** (`_to_its_end`, the zero chunk the phone sends after its end frame): answered before it, the door closed with bytes unread, which is a TCP reset, and on the emulator behind a link like mobile data the reset took the answer with it every time |
| `phonestream.py` | a phone dictation decoded while it is spoken (PHONE_LINK_PLAN.md stage 2): `PhoneStream` is what rolling.Roller reads (`chunks_since`, `sample_rate`), fed from a road instead of the microphone, the PCM re-sliced into the desk recorder's 10 ms int16 chunks whatever sizes arrived (raw bytes read as silence to `rolling._peak` with no error, and every window would be skipped); `Session(begin, answer)` is one dictation, the door's /stream and the relay's streamed pieces alike: `begin` is main.App._stream_roller (the desk's own `_start_roller(source=stream)`, None while locked or the model is off, and with `[server] stream` off — the stage's one switch, the file's and not the screen's: off, `phone.publish(stream=False)` leaves the field out of this PC's row, which is then a row from before stage 2, so the phone sends whole on both roads; read at start), `finish(wav)` is /transcribe's answer through `_transcribe_for_phone(wav, rolled)`, once; `cancel` drops the stretches. **And the words and windows of a decode are values (`main.Decoded`, `_transcribe`'s answer), never `self._last_*`**: until stage 2 they were App attributes written under the model lock and read outside it, and a phone dictation crossing a desk one swapped them (`test_a_phone_and_a_desk_dictation_crossing_keep_their_own_words`) |
| `phone.py` | this PC's half of the home road: `identity()` (a P-256 key and a self-signed certificate through CNG, no package; the key as PKCS#8 under PBES2 in `secrets\phone_key.pem`, its passphrase in the store as `phone_key_pass`), `refresh` / `anchors` / `view` over the account's sealed `link` rows, kept in `secrets\phone_rows.json` so a door opens with the internet down, `publish` (this PC's own row: False is also "not yet", and it never carries an id or a certificate the forgotten list names; `sb` cannot see inside a row, so `main.App._phone_check_certificate` replaces a certificate the list names), `keyless` (how `main.py` gets past `sb.ACCOUNT_HOOKS` handing every hook the account key: it never holds one), `saw` (what the card says a phone did), `addresses` (off the adapters, any network), the firewall (`open_firewall`, one elevated line, called from the desk, because a windowless process's prompt only flashes in the taskbar) and the QR. It imports no transport; a test holds that |
| `relay.py` | the sealed relay through the account (PHONE_LINK_PLAN.md stage 3, Q1): a phone away from home reaches this PC's model on the account's own private topic. A piece is `{device, to, rid, n, s}`, `s` a `v1.` seal over a JSON head and a body under the AAD `link/{uid}/{from}/{to}/{rid}/{n}`, so a piece moved to another request, place, sender or PC does not open. `ping` is answered with no model (`pong`: ready, or the PC's own words why not); a recording comes in `FRAME_BYTES` = 96,000-byte pieces (about 128 KB sealed, half of Supabase Free's 256 KB cap) in any order, is checked whole against the SHA-256 its `end` names, and goes to the phone door's own `/transcribe` route (`Routes.handle`, so the same detection, vocabulary, repair, `recent\` and logs); `took` then `text` go back by REST (`sb.send_link`, purpose `link`, the `account` gate). Only a phone in `phone.anchors()` (opens, not forgotten) is opened at all; a request id is taken once for `SEEN_S` and an `end` whose sealed clock is `SKEW_S` off is dropped. `for_app(can_take, allowed, transcribe, stream)` builds the app's one: main.App passes `_relay_can_take` (LOCK_WORDS / the model's words), `_relay_allowed` (`server.enabled` and `server.away` and the account gate) and `phone.routes.stream`. **Streamed (stage 2):** piece n of 1 .. N-1 is PCM with its place in its head (`{"k": "audio", "pcm": offset}`), sent while the person speaks, and piece 0, the WAV's 44-byte header, comes LAST: joined by n they are the same WAV the end's SHA-256 names, so no seal, AAD or check changed and a PC from before stage 2 takes it whole. The PCM goes to a phonestream.Session in the recording's order (`_stream_in`), and nothing is final until the end checked; a streamed PCM that is not that WAV's start is thrown away and the whole decoded (`stream-mismatch`); a `cancel` (piece `N_CANCEL` = MAX_FRAMES) lets the request go at once. It imports no transport and asks vault.py for the key per piece; main.py never holds it. Its tests drive every callable faked (`_RelayBench`); `dev\android\flow_relay.py` drives the real one against the fake account's Realtime |
| `android/` + `dev\android\` | the phone: an Android keyboard in Kotlin with no dependencies (minSdk 26, `io.github.deskit_app.deskit`). Since stage 1 of PHONE_LINK_PLAN.md it is a device of the account: `Account.kt` the sign-in (`deskit://auth`, PKCE) and the session, sealed, refreshed under one lock and not at all on a phone that could not seal what it got (`Sealed.sealsNow`), only the auth server's own refusal ending it; `Lock.kt` every state of the account lock, the join with both presses, the device and `link` rows, approve, forget, sign out (written down first, finished by the next `look`), the forgotten list; `Crypt.kt` `vault.py`'s formats and the pairing code, with `dev\android\make_vectors.py` holding them to the real `vault.py`; `Sealed.kt` the Keystore-sealed files; `ClientKey.kt` the door's client key, tested in a whole TLS handshake in memory before anyone has to rely on it, with a software key behind it; `Link.kt` the road to a PC: the account's rows, the race, the address kept per network, bound to the Wi-Fi by name, the pasted line beside it until stage 6; `Pin.kt` one leaf and a throw on anything else, `Cert`, the handshake; `Spool.kt` every recording on the disk until a PC has it; one a PC did not take waits on the keyboard an hour at most and goes only on a press of Send again, never in the background, its job a sweep that only deletes, and its row's reason decided when the row is drawn (`NoAnswer` in `Link.kt`: "Your phone isn't on Wi-Fi" only while that is true); a recording the keyboard closed on (a hide, the field going, the screen off, the system taking a held touch) is never thrown away: the mic stops on the spot and it is kept beside them as `paused-<when>.wav` (`DictationIme.pauseRecording`, `Spool.keepPaused`), one at a time, never a waiting row, the same hour from its pause; the next keyboard up, in any field but a private one, draws the mic as **Continue** and its length and the line as "Recording paused" with Send and the X (`showPaused`); Continue goes on locked from the kept PCM (`Recorder.start(kept)`, the clock and the 5-minute cap counting the whole), Send makes it an ordinary recording on the normal road (`Spool.sendPaused`), and the screen is held on while any recording runs (`keepScreenOn`, let go at every end); `KeepChecks.kt` holds the slot's rules and `devndroidlow_keep.py` every hide and road; `SamePhone.kt` which rows are this very phone (2026-11-28, after an uninstall and a new install left the phone twice on every PC): a mark in the sealed `link` made of the account and Android's own id for the app on that phone, and `Lock.retireEarlier`, which forgets every other phone row with this phone's mark once the new install holds the key, once per install (`SamePhoneChecks.kt`, `flow_account.py reinstall`); never a stable device id, because Sign out on a phone is Forget on itself and the list lets no id back; **`Traces.kt` the one wipe of a person's words, and anything new that holds words or an address goes in it**; `Skin.kt` + `Faces.kt` the desk's look, one Rubik variable file; `AccountScreens.kt` the account's screens; **the cloud backup (stage 2b)**: `BackupRoad.kt` its decisions with no Android in them (`Road.next`'s table, `FirstAnswer`, the multipart body, the sealed `phone-cloud` history row, `Scrub`), held by `BackupChecks.kt` in `gradle jvmChecks`; `Backup.kt` the switch and its yes (the phone's own gate, `WORDS_VERSION`), the race at the release and the text row to the PCs; `Cloud.kt` the provider's one request and the key test, named `deskit-android/<version>`; `CloudKeys.kt` the account's sealed `vault` rows on the phone, a key opened in memory for one request and never written down; `CloudCards.kt` + `BackupActivity.kt` its screens. `dev\android\flow_backup.py` drives it against `fake_cloud.py` (build with `-PdeskitCloud=http://10.0.2.2:18793` too) and takes its pictures. `dev\android\flow_account.py` drives every road on an emulator against a fake server and the real `vault.py` (`DESKIT_API=26` picks Android 8, the APK must be built with `-PdeskitAccount=http://10.0.2.2:18791`, and the flows refuse an APK that speaks to the real project); `dev\android\flow_door.py` the keyboard against the real `phone.py`, `server.py` and `net.serve_tls` on a test port, under a scratch home, a real hold on the real keyboard included. A socket not bound to the Wi-Fi never reaches a PC with mobile data the default, and a Wi-Fi in the background answers an app without CHANGE_NETWORK_STATE with EPERM, so that permission is load-bearing and needs no prompt **The relay (stage 3):** `Relay.kt` the phone's end (one websocket to the account's Realtime, opened at the press and kept a minute, a ping while the person speaks, the pieces three at a time each acknowledged, `took` and `text` from the PC the recording went to); `RelayWire.kt` the formats with nothing of Android's (relay.py's pieces byte for byte, Phoenix's messages, `JsonIn`); `Ws.kt` RFC 6455 by hand, the host's name checked against its certificate; the ladder is `Road.next` (home door, relay, cloud key, waiting row; with the relay off it is 2b's table for every moment, a check holds it). `dev\android\flow_relay.py` (fake_pc now speaks Realtime) and `make_relay_vectors.py` (the real relay.py's seals for RelayChecks) **Streaming (stage 2):** `LiveStream.kt` the recording on its way while it is spoken: begun at the press (and at Continue, from the kept part's first byte), it takes the ladder's road while the person speaks, the door that answered the knock (`Link.freshDoor`) if its PC's row says `stream`, else after the door's second the relay's READY PC whose row says the same (`Link.streamsTo`, `Relay.stream`); at the release `Backup.dictate` / `Link.dictate` ask `onDoor` / `onRelay` for its answer, and null is the whole WAV on the same rung, then the ladder as before (a stream given up after the ladder settled sends nothing); a pause or a discard `cancel`s it. `StreamWire.kt` the door's frames, `RelayWire.streamed`/`header`/`streamedEnd`/`cancel` the relay's, `PcmBuffer` (Recorder.kt) the buffer read by offset, `Road.Moment.relayStreaming` (a relay that carried it owes the door no moment at the release); `StreamChecks.kt` holds them against relay.py's own seals. `dev\android\flow_stream.py`: the real door, relay, sessions, Roller and local_whisper over a stand-in model timed from app.log and the probe's pitch-coded voice (`--es ime voice`), the text held to the stand-in's whole decode, and the release-to-text table |
| `control.py` | the named pipe between the dashboard and the app: status, commands, replies; handlers must never block. The name is machine-global, so both ends prove themselves (2026-12-05 audit W1): the pipe's descriptor is this account and SYSTEM only, every server read and write has a deadline (`IO_TIMEOUT_S`, overlapped I/O), and the client opens with SQOS identification and writes nothing until `_served_by_us` says the pipe's owner is its own account and, whenever Windows will say, the serving process runs as it too (`GetNamedPipeServerProcessId` → that process's user; both since X2, because a server's id can be recycled); a pipe of another account is "nothing answered". Keep the NAME as it is: a desk and an app of different builds find each other by it |
| `overlay.py` | every window this app paints by hand: the splash, the status dot, the hint card, the correction and report box (`WordPrompt` — `fill()` puts a dictated line IN the box without sending it, which is the only way a transcript reaches one of OUR windows, `injector` refusing by design to paste into this process), `ProblemCard(WordPrompt)` — a SUBCLASS and not a mode flag, so the review pencil's one-line box is provably untouched; it overrides only `ask` and `_run` — and the review and notify cards on top of `HintCard`. `NotifyCard.pin()` / `unpin()` keep ONE pinned card (the "Screens off" card, `notify_card.PIN_ID`) at the BOTTOM of the column: what is drawn is always `notifications + [pin]`, while `visible()` / `current()` / Esc / the dismiss key / `hide()` still mean the notifications only. Nothing dismisses or opens the pin; its pill is `pressed("button", PIN_ID)` -> `on_pin_press`. main builds the column when notifications are on OR `[awake] screens_card` is, handing the engine a `NullCard` when only the second is |
| `hint.py` | what the hint card says while the key is held: one row per bound key, read off the live Config under the same condition `main.App._bindings` registers it under, so a rebind moves the row and a feature switched off takes its row away. Pure Python, no Tk — the tests read every row |
| `dashboard.py` + `ui.py` | the control window: FIVE places along a top bar (Home, Corrections, Said, Keys, Settings) since Problems left on 2026-10-01, the merged Waiting pile (notify unread, the second reading, a consent whose words changed, the lock, an update, the hardware), the generated Settings place with Stop / cue sounds in it, and the frameless **Report a problem** card the button beside the Waiting title opens; YOUR CLOUD KEYS on Settings > Privacy (screen 3): a masked field per provider that takes a paste and never shows it, [Save and test] (secretstore, then one `key-test` GET through net.py by NAME — the value never touches the window), [Remove], `secretstore.storage_sentence` under each; the two D33 switches as blocks — Connect Claude Code on The app (`notify_hook.install_hook`/`uninstall_hook`), the Snipping-Tool key on Screen (`capture_hotkey` = win+shift+s / ctrl+f11 through `_apply_key`) |
| `net.py` (the window) | The Network screen — D12's window, chapter 9 screen 6; the seventh place on the bar until 2026-09-18, now behind the EVERY CONNECTION card on Settings > Privacy (the bar lights Settings while it is up; `dashboard.SCREENS` lists it beside the six of `NAV`): every outbound request newest first, read from `network.log` through `net.read_log()` — the dashboard is its own process, so the file is the record it shares with the app — a chip per host seen, loopback (the phone, the hook) hidden until its button, the Offline banner, [Open network.log], and the sentence when the table is empty: during plain dictation it stays empty, that is the proof. the card on Privacy counts today's requests; Home's band is five doors again. The table is ONE canvas of text items, not a Label per cell — 2,800 Labels rebuilt on every write to network.log froze the window for 5 s at a time (2026-09-18) |
| `deskweb.py` + `webdesk.py` + `web/` | THE WEB DESK (2026-10-23), the desk off Tk: all five places since 2026-10-24 (Home, Corrections, Said, Keys, Settings, built by five sessions at once and made one desk by an integration pass). `webdesk.py` is the shell — WebView2 through pywebview, nothing of it imported at the top, the registry pre-check before it (no MSHTML fallback), `https://deskit.example/` mapped onto `web/dist` (no server, no file://), our own CoreWebView2 environment, every foreign request/navigation/permission refused, our own allowlisted postMessage bridge, and a bare Alt / F10 / Ctrl+F10 kept out of Windows' menu mode (`MenuGuard` — without it the window went deaf to the next key); `dev\master` runs the master app on this same file. `deskweb.py` is the desk in it: `Model.home()` is everything Home shows as data, read from the Tk desk's own sources with its words, `Model.act()` presses a button and answers with Home again, the page polls `home` every 800 ms. `web/` is React + TypeScript in the approved B+ look (`design/2026-09-22/design/rev/`); `npm run build` in `web\` makes `web\dist` (gitignored, like `node_modules`). `deskweb.LAUNCHED = True` since his "works" on 2026-10-24: every copy opens it, and a person's own `[desk] web = false` above defaults.toml (settings.toml or state.json) still opens Tk (before the launch `[desk] web` was honoured in the checkout only — his Dev has it on in `state.json` since 2026-10-23) — and `dashboard.main` falls back to Tk when WebView2 or the pages are missing; `--tk [--place X]` is the Tk desk whatever the switch says (its own mutex, so both stand side by side); the web desk has no door to it any more. The X quits DeskIT, as the Tk desk's does. Measured: a switch 4-7 ms, a Yes 1-8 ms to the row leaving (Tk 1.0-1.8 s), ~460 MB working set for the window and its six WebView2 processes (Tk ~120 MB private). WebView2's cache is `paths.WEBVIEW_DIR`: `cache\webview` installed, the OS temp folder in a checkout (D4) — and his open desk HOLDS it, so a second browser on it fails with 0x800700AA: a probe sets its own folder, `--shot` takes one. Photograph it hidden: `deskweb.py --shot x.png` through `tests_quiet.run_hidden`. **The page is a frame and five places**: `web/src/app.tsx` the bar, the router (`#/place/sub`), the toast, the lock's line over every place but Home, and Home's poll; `kit.tsx` every piece two places draw (`IC`, `Caps`, `Switch`, `Seg` — the one sliding bubble of the bar, Said's filters and Settings' tabs — `Change`/`Segs`, `usePlace`, `placeCall`, `useDesk`) — a piece two places would copy goes there; `places/<place>.tsx` + `.css` each place, every rule under `.place-<place>` (one stylesheet — a test holds it); each place's Python in `desk_<place>.py`, reached through `Api.place` (`PLACES_MOD`); and one section per place in tests.py. `web/README.md` says what each file is |
| `look.py` | B+ for everything OUTSIDE the desk (2026-10-23): the pieces every Pillow card is drawn with — `glass`/`plate` (the pane at the desktop's density, its frosted rim, its long soft shadow), `quiet` (a pill of frost), `primary` (the one soft iris pill, its light pooled under it), `bubble` (the chosen one of a set), `disc` (the round X), `slip`, `lamp` (the four lamps), `mark`, `keycap`, `switch`, `pill` (the second reading's heard and proposed words), `well`, `fade_rule`, `glyph` — and `text`: Latin by FreeType at Rubik's real weights (400/460/500), anything with Hebrew through `visual_qa.text_pil`. Colours by name from `skin\palette.py` with the B+ literals beside them for a deleted `skin\`; no Tk, nothing module-level but numbers, fonts and Pillow images. Each piece draws on a patch its own size (a hover repaint stays fast). SKIN.md's B+ section has the numbers |
| `tklook.py` | B+ for the two windows that are still packed Tk widgets — the first-run wizard and the download window (2026-10-24): ui.py's API with B+'s shapes (`Card`, `Button`, `Switch`, `Field`, `KeyCap`) and **the sky behind a whole window** (`Sky`): one picture under everything, every widget on it wearing its own crop (`SkyFrame`, `SkyLabel` — never packed with fill —, `TrackBar`, and Card/Button given `sky=`), re-cropped together on idle when any moves. Every PhotoImage goes through `photo()`: made once per picture in the widget's own interpreter and **let go on `<Destroy>`, on the Tk thread** — a picture left in a widget's reference cycle was freed by the wizard's sign-in thread and hung it in `PhotoImage.__del__` (the Tcl trap above). Pillow pictures are cached module-level, Tk objects never |
| `widgets.py` | the pieces the window needs that `ui.py` does not have: the tab strip (every word at its bold width, so lighting one moves nothing), `PaintHold` (the photograph of the pane a switch holds over it, a layered popup of its own — see the trap on paint holding), a hairline, the state chip, an icon-in-a-label, a row whose text stops where its buttons start, `rtl_run()` for a pill inside a Hebrew sentence — and, since 2026-09-21, a `Change` piece in it: the heard word on a red-edged pill IN ITS PLACE in the sentence, an arrow, the proposal on the gold pill with a tick, laid in the LINE's direction (a Hebrew row: heard right, arrow left; an English row the mirror; the tick always beside the arrow) — the figure the second reading's rows on Home and Corrections and `review_card.py` beside the dot all draw (the owner: a Pair beside the sentence left him guessing where the mistake was; a strike-through was unreadable) — and a toned Button. Every colour is read as `ui.NAME` INSIDE the call, so a repainted palette lands on the next screen drawn |
| `keycaps.py` | the Keys place's board (keyboard.py until PR 10 — the PyPI package of that name shadowed it): 87 caps, one Pillow image and one hit table, everything measured from a single cap unit; the bindings are read from `config.HOTKEY_FIELDS` + `hotkey.parse_binding` and lit on it |
| `prose.py` | the settings said as sentences with the controls inside the words — a hand-flowed Canvas at a fixed 34 px line. Every `Bit` names a real path in `config.toml` and a test walks them |
| `settings.py` | defaults.toml as data: every key, its comment as help, `a \| b \| c` as choices — and `TABS`, the short list of lines the Settings place draws, with their plain words (everything else is the developer's, 2026-09-18) |
| `fonts.py` | hands this process its own copy of Rubik (`AddFontResourceExW`, `FR_PRIVATE`) at the import of `ui.py` and `visual_qa.py`, before anything asks for a face |
| `shelf.py` + `shelf_card.py` + `skin\shelf.py` | the panel beside the dot: the window/thread/queue class (modelled on `overlay.HintCard`), the pure painter (words, geometry, hit test, `INK`) and the glass. Every answer it offers calls the same `App` method the matching card does; nothing goes through `control.py` |
| `skin/` | the whole look — delete the folder to revert it (`SKIN.md`) |
| `version.py` | reads `VERSION` (one line, SemVer, the number every screen and report prints; the Android build reads the same file) and, in the checkout only, the git branch |
| `migrations.py` | the per-user files across versions (11.10): `version.CONFIG_VERSION` is what this build writes to `state.json`, `MIN_CONFIG_VERSION` the oldest it brings forward (published in latest.json by release.yml); `STEPS` is the ordered list (empty at 1); `apply()` at start, before anything reads the config, runs every step above the files' version and stamps only after all succeeded — a failing step leaves the files and says so once. A step that carries a consent stops at the words it was written for (`ACCOUNT_WORDS`, `SYNC_WORDS`), never the current ones. The owner's `--migrate` stamps the current version itself |
| `deskit.pyw` | the installed copy's entry — `python\pythonw.exe app\deskit.pyw [--dashboard]`, what the shortcut, the Run value and the pin's relaunch point at; `main.main()` and nothing else. The checkout keeps its `.vbs` launchers |
| `launch.py` | starting the app and the desk from each other, detached, through `pythonw()` (python\ beside app\, then the venv, then this interpreter's). **Every script an installed copy starts BY PATH carries main.py's four-line sys.path guard before its first import of ours** — the installed `python311._pth` isolates sys.path and never adds the script's folder, which is how "Open the desk" on the 1.1.0 install did nothing (dashboard.py dead on `import config`, stderr in DEVNULL); `test_entry_points_put_their_own_folder_on_sys_path` holds the set. `spawn()` hands each child `paths.SPAWN_LOG` (`spawn.log`, `logs\` on an install) as stderr, one dated row per launch, cut to its tail past 200 KB — the next silent death leaves its traceback there. `dev\shot_desk.py` is the proof: the desk by path under an installed tree's python.exe (or `-I -P`), photographed on the hidden desktop |
| `foreground.py` | the way back after a Google sign-in (2026-09-19): `bring_back(title_part)` finds the app's own Tk top-level (the wizard or the desk, never the browser tab of the same title) and tries SetForegroundWindow, AttachThreadInput + BringWindowToTop, minimise/restore, then FlashWindowEx; `signed_in_card(email)` posts "Signed in as <email> · Back to DeskIT" through POST /notify with the window's hwnd so the click raises it. sb.py calls both right after the code exchange; the sign-in page it serves is `sb.signin_page(ok, why)` — LAMPLIGHT, the mark as a data URI, no external request |
| `autostart.py` | "Start with Windows": the HKCU `Run` value `DeskIT` (`setup.autostart`, a state key), re-asserted at every start; refuses in the checkout |
| `packaging\DeskIT.iss` | the per-user Inno installer (10.4): no UAC, Hebrew/English by the Windows language, Restart Manager on upgrade, downgrade refused, `/CHANNEL=` and `/NOLAUNCH`, the uninstall question defaulting to Keep. **It downloads NOTHING since 2026-10-03** (the owner, after the Store walk: the same on every copy). From 2026-09-19 it had a Downloads page of its own — ticked boxes, the files placed under the data folder and finished by `main.py --adopt-downloads`, the list generated from the two locks into a file of its own — while the Store copy (an MSIX cannot download at install) stopped on a wizard page with a Download button. Page, list, generator and the builds' `--check` are gone; every copy's first-run wizard downloads every part this PC can use in the background (`downloads.py`), a slim bar at its top. `/NODOWNLOAD` is still accepted (store.yml passes it) and means nothing; `--adopt-downloads` stays as a tool for files placed by hand. Its Welcome says the model comes in the background on the first start |
| `hardware.py` | the probe at every start (CUDA devices, VRAM + driver from nvidia-smi, cores, RAM; Ollama and the Hebrew voice on a thread) → `hardware.*` in state.json and the tier (gpu / gpu-small / cpu); `apply(tier)` writes 6.3's derived defaults into the machine layer only where settings.toml is silent — a choice beats a probe (`config.save(derived=True)`), and the checkout applies nothing. A PC without a card runs `CPU_MODEL` (night15) at `[local] real_length = "cpu"`, with two waits: a card still waiting for NVIDIA's libraries keeps the card's model (`card_coming`), and a copy updated from 1.0.12 or older goes on dictating with the model it has until the new one is whole (`processor_model_coming`; `downloads.py` fetches it as the `processor` part, the next start switches) |
| `models.py` + `models.lock` | the Hebrew model on an installed copy (plan 6.4, D13): `models.lock` beside the code names each repo the app may download — pinned revision, every file's size, SHA-256 and URL, licence and credit (`dev\models_release.py lock` rewrites it from the files; `--verify REPO` hashes a folder against it). EVERY MODEL COMES FROM OUR HOME since 2026-10-26 (his idea): each URL is an asset of DeskIT's own pre-release `models-1` (`models.HOME`, `RELEASE`, `asset_name`, each file under GitHub's 2 GiB, `ASSET_MAX`), the two Hub-born models unchanged copies credited in `dev/notices-extra.txt`; an entry without URLs is still the Hub's; `models_release.py upload` fills the release on merge day, on his yes, and that release must stay a pre-release that is never latest (the beta update channel, winget.yml and store.yml take only a `v` tag). The cpu tier's model is `hardware.CPU_MODEL` (night15, trained for the real length) with `real_length = "cpu"` — not while a card is only waiting for its pack (`hardware.card_coming`, `PROCESSOR_ONLY`); `download()` fetches through `net.py` into `DATA_DIR\models\<owner>--<name>` with the redirects (github.com's to its asset host, the Hub's to its CDN) followed by hand (every hop on the allowlist, a row under `model-download`), resumes a `.part` with a Range, hashes every file and only then writes `.complete`; `source(repo)` is what WhisperModel gets — the verified folder on an installed copy, the hub name in the checkout and a portable copy (D4) — and a folder without `.complete` is a typed `ModelMissing` before the library is asked; `env()` sets HF_HOME under `cache\hf`, offline, no token, no telemetry, before faster_whisper is imported (main calls it first); `offer()` is the step window ([Download] / [Not now] / [Pause], the size line first), opened only by `--download-model` (the desk's button) since 2026-10-03 — at a start the model downloads in the background (`downloads.py`); `download()` holds `downloads.part_lock` on its folder |
| `packs.py` + `packs.lock` | the wheels the installer does not carry (plan 6.5, D14, D19, D24): `gpu` = NVIDIA's cuBLAS + cuDNN + NVRTC at the owner's venv's versions (1.37 GB), `skin` = skia-python; no `recording` pack — PyAV is in the base lock. `packs.lock` (`python packs.py --lock`, from `importlib.metadata` + PyPI's JSON through net.py) holds each wheel's version, file, URL, size, SHA-256 and the licence links the card shows. `install()` = the wheels through `net.download()` into `DATA_DIR\packs\<name>\wheels` (rows under `pack-install`, resumed from a part), then `python -m pip install --no-index --find-links … --target …\site --require-hashes --no-deps` with no network at all (chapter 6 open point 1 closed: pip never talks to PyPI), the record `packs.lock` beside `site`, the wheels deleted. `state()` = venv (checkout) / missing / stale / ok; `standing()` adds `failed:<line>` from `hardware.gpu_pack_failed` (state.json), written by the ladder when the pack is there and cuda does not run; `activate("gpu")` = add_dll_directory + PATH prepend for the pack's `nvidia\*\bin` (what `_register_cuda_dlls` does for the venv), `activate("skin")` = sys.path; `wanted()` / `offer()` / `decline()` = the step at start after the model on a card with a good driver, `[setup] offer_gpu_pack = false` on [Not now]; `--install-pack NAME`; `recording` = PyAV 18 (28 MB) — its FFmpeg is a GPL build (x264, x265), so it is never in the installer (13.4, D24): the person's download from PyPI with the licences on the card, `packs.activate("recording")` at start, the block on Settings > Screen |
| `steps.py` | a download that asks first (models.py, packs.py), in three pieces: `StepRun` is the WORK — the thread, the cancel event, the queue and the state a face is drawn from (bytes, stage, rate, the end word: done / paused / offline / failed) — owned by whoever hosts it; `StepPane` is the FACE on a ui.py frame (Hebrew paragraph through the bitmap path, the size line before any byte, licence links, the bar with bytes/percent/rate, [Download\|Install] / [Not now] → [Pause], `attach()` for the next run of a queue, `compact` for a page where the bar is not the subject); `StepWindow` is a Tk root around one pane — what `--download-model` / `--install-pack` open from the dashboard (no start shows it any more: the parts download in the background, `downloads.py`); `steps.show(step)` never raises; `StepRun.reason` is net's word for the last stop (offline, busy, …) |
| `downloads.py` | the parts an installed copy downloads BY ITSELF, in the background, on every copy (the owner, 2026-10-03, walking the Store copy, whose MSIX install could not download and whose wizard stopped on a [Download] page: "nobody should see that page — every user gets every part"). `wanted(cfg, facts)` = every part this PC can use that is not on disk (the Hebrew model; the Recording pack always; NVIDIA's libraries when `packs.wanted`; the English detector with the card the full tier needs — `card_tier`, the CARD and not the tier of the moment); `Queue` = the parts one after another, Tk-free, moved only by `pump()` (the wizard's tick, or `carry_on`'s thread in the app), offline and `Busy` waited out for as long as it takes, any other failure `len(RETRY_S)` more tries then `gave_up`, `on_landed(kind)` per part, `status()` for the app's `status()["downloads"]`; `part_lock(folder)` = one writer per part across processes (msvcrt byte lock on `<folder>.downloading` BESIDE the folder), taken by `models.download` and `packs.install`, a second one refused with `Busy`. The wizard starts the queue the moment it opens and shows only a strip in each page's top row (`firstrun._strip`, "Downloading app parts"); [Start] with parts still coming hands the queue to the app (`Result.downloads` → `App.carry_downloads`); any other start of an installed copy with a part missing starts one there; Home's pile says how far it is instead of a Download button. The website installer downloads nothing since the same day, so every copy meets this the same way |
| `pcm.py` | WAV bytes → the 16 kHz mono float32 array faster-whisper takes, with the standard library's `wave` and numpy (channels averaged, other rates resampled) — the ONLY decoder on the dictation path since 13.4: `WhisperModel.transcribe` is handed samples, never a BytesIO (that road is faster-whisper's `decode_audio`, which is PyAV). A body that is not WAV goes to PyAV when a real one is there and is `NotWav` with the Recording pack's sentence when it is not |
| `vendor/av/` | the stand-in for PyAV on an installed copy: `paths.py` puts `vendor/` LAST on sys.path, so a real `av` anywhere wins; faster-whisper's `import av` succeeds; any attribute is one ImportError naming the Recording pack — unless a real `av` has since appeared on sys.path (the pack's site, appended by `packs.activate`), in which case the stub loads it in its own place and hands over, no restart. Ships (not export-ignored) |
| `firstrun.py` | the first-run wizard, eight pages in one 720x720 window (chapter 9.2, `docs/distplan/research-onboarding.md`): Welcome (three privacy sentences, the guide's "check it yourself" link) → Account → Microphone (the live meter, Windows' privacy switch read from the registry before the meter is even drawn, the trap named with the fix one click away) → Say one sentence (the record button waits for the model; the measured seconds into `hardware.last_test_seconds`) → Keys → Optional extras (D33's five: cloud repair — THE SWITCH IS THE CONSENT here (the owner, 2026-09-19 evening: "whoever turns it on, that is enough"; privacy.grant with the card's text_version), and on it opens a rounded `ui.Field` for the Groq key under the row, checked with one `key-test` request the moment it is saved (`key_probe`); a refused key leaves the store, and Next waits while the switch is on without a working key (`_extras_gate`) — keep-awake, weekly update check, Connect Claude Code, the Snipping-Tool key; drawn as they stand, written only when moved) → Ready (the hotkey, Start with Windows and the phone asked once, and — signed in — **Keep my learned words and settings in my account**, ON by default since 2026-09-20 (the owner: nobody found the gate in Settings — "make it the default, on the last screen, with a line that says what they are ticking and how to turn it off"); the row's help line says what follows the person and that Settings > Privacy > Withdraw stops it; `_save_sync` records `privacy.grant("settings_sync")` with the card's text_version on [Start] ONLY — never on the extras page's Next, never when the row was not on the page (no account: a consent nobody saw is not one), and off on a later run with the gate open withdraws it; the app's worker then syncs 30 s after start; [Start] starts the app AND opens the desk — the separate [Open the desk] went on 2026-09-19 evening, after the owner pressed Start without it and met a dot with nothing to look at). `setup.done` into state.json (`record_done`; the marker file only for `--config` runs); `run()` returns a `Result` (truthy when saved; `open_desk`, `installed_pack`, `downloads` for main). THERE IS NO DOWNLOADS PAGE since 2026-10-03 (the "This computer" page and its switches went on the owner's word): every part downloads in the background from the window's first second (`downloads.Queue`), the one sign a strip in each page's top row. Imports nothing from main.py. Chrome English, every paragraph Hebrew through `ui.draw_text`; the string table is `WORDS` |
| `tour_card.py` + `overlay.TourCard` | the guide itself (D36): four callouts beside the status dot on the first start after the wizard — the dot and its colours, the hold key drawn as a keycap, what a click on the dot opens, done — one Hebrew sentence each, [הבא] / [דלג] / [סיימתי]. Split like consent_card.py: the words (`STOPS`), the geometry and the picture in `tour_card.py` (pure Pillow; `frame` adds the beak's room on the side that faces the dot, `clamp_tail` keeps it off the corners, `flat` paints card + beak on the chroma colour the window keys out); the thread, the queue and `place` (beside_dot, then which edge faces the dot) in `overlay.TourCard`. Once per copy: `setup.tour` in state.json, written by `main.App._tour_ended` on [סיימתי] AND on [דלג] (a skipped tour never comes back by itself); `App.tour_due()` decides at start; the control command `tour` and Settings > About > Show the tour put it up again. The docs site is the reference, not the guide |
| `LICENSE`, `NOTICE`, `TRADEMARK.md`, `SECURITY.md`, `NETWORK.md` | the papers beside the code, shipped (chapter 13, 14.7, D23-D26): Apache-2.0 verbatim + the NOTICE with the owner's line; the name and the icon reserved (13.2); how to report a security issue, 90 days, latest release only; every host `net.py` allows with its purpose words — `test_network_md_matches_net_py` holds the page to the code. `docs/privacy.md` + `docs/terms.md` are the Pages drafts (English canonical, Hebrew and the contact address are the owner's); `dev/legal/` the six private papers of 13.8; `dev/notices-extra.txt` the hand-written half of `THIRD-PARTY-NOTICES.txt`, which the release build writes from pip-licenses over the staged site-packages + that file + python/LICENSE.txt + Tcl's license.terms, before the manifest; `.github/ISSUE_TEMPLATE/` the two forms and the Discussions pointer |
| About, `--diagnose` | `dashboard._about_card` on The app: the licence line, the model line (Built with Llama while a default names one — `Dashboard.built_with_llama`), a button per paper (files beside the app; privacy/terms local in a checkout, Pages otherwise), Report on GitHub, Copy diagnostics; `problems.diagnose()` = env() + backend/model/pack standing + channel + port + the last 50 lines of app.log through the redactor, never transcripts.log; `main.py --diagnose` prints it and puts it on the clipboard |
| `release.yml` steps 8/13/14, `winget.yml`, `packaging/winget/`, `CHANGELOG.md` | the build's last steps (10.3, 10.6, 11.11): the manifest and the installer attested (`actions/attest-build-provenance`, public repositories only); VirusTotal through the large-file upload URL, polled, the run failing above `VT_MAX_DETECTIONS` (a repository variable, default 2) and saying so without `VT_API_KEY`; the DRAFT release on a real tag with the notes from `CHANGELOG.md`'s `## x.y.z` section (ENGLISH ONLY since 2026-09-22 — his word, "I don't want any Hebrew in them"; `test_the_release_notes_are_english_only`) + the fixed block (SHA-256, VirusTotal, attestation, the previous version), pre-release for `-beta`, the installer + .sha256 + latest.json + MANIFEST.sha256 + THIRD-PARTY-NOTICES.txt attached — the owner reads the scan and publishes; `winget.yml` on `release: published` runs `wingetcreate update DeskIT.DeskIT --submit` with `WINGET_TOKEN` (never a pre-release); `packaging/winget/` holds the four manifests for the one hand submission (`wingetcreate new`) with `/CHANNEL=winget` in the silent switches and Inno's ProductCode |
| `transcribers/missing.py` | the stand-in `get_transcriber` returns on an installed copy whose model is not on disk: the app starts, every key that needs no model works, a dictation meets `ModelMissing` (main keeps the recording in `pending\`, gives up at once, says why) — and the first dictation after `.complete` appears builds the real backend through the `build` it was handed and forwards everything to it (no restart) |
| `transcribers/off.py` | the stand-in `main.App.unload_model` puts in the transcriber's place while the model is unloaded (Stop in the desk, 2026-09-18): `name` = "off" so status(), the phone's /health and the log lines keep working; `transcribe` raises a typed `TranscriptionError` with `MODEL_OFF_WORDS` for the one recording that could reach it. `load_model` replaces it with the real backend |
| The speech model on Settings > Dictation, the Home rows | the four `[local]` knobs the probe writes and `setup.offer_gpu_pack` are the file's, not the screen's (the Speed tab went 2026-09-18, THIS PC on The app 2026-09-22); `dashboard._model_block` = the model's standing and the graphics card's, in plain words ("The Hebrew model: ready (1.62 GB)", "Faster dictation: on — the work runs on your NVIDIA card"), `hardware.machine_line()` on About with the buttons each state earns (download / continue / delete and re-download / delete; turn on / update / retry / reinstall / remove — each step in a process of its own through `launch.run_step`); `dashboard._waiting_hardware` = the Home pile rows for a model not there, a pack that will not run (`failed:`), a tier that changed (`hardware.tier_changed`, cleared by OK); `_voice_block` on Screen when the probe found no he-IL voice (`hardware.no_voice`, `apply_voice` puts `visual_qa.speak = "off"` in the machine layer); provider menus drop "On this computer" when `hardware.ollama_absent()` unless it is the held value |
| `updates.py` + `update_sig.py` + `update_key.py` | the weekly look at GitHub Releases (`latest.json` behind the latest release, through `net.py`, no identifier), **the feed's signature** (since 2026-11-27, security-local 3: `latest.json.sig`, ECDSA P-256 over the file's exact bytes, checked through CNG in `update_sig.py` against the public key `update_key.py` pins — written by the owner's `dev\sign_release.py --new-key`, a PLACEHOLDER until then that verifies nothing and that release.yml refuses to build a tag with; `Release.checked` comes only from `from_feed`, never from a file, and the cache keeps the feed and its signature and checks them again; a feed that is missing, malformed or wrong is news and never a download: `download()` and `install()` refuse it with `UNCHECKED_WORDS`, Home's row and the Settings line say it could not be checked and offer Open the website (`update.site`), the winget channel keeps its own road), the verified download into `tmp\`, the installer run again with 11.6's switches after `settings.toml.bak`; `[updates] channel/skipped` are settings, `last_check/latest_seen/installed_version` state; the checkout looks but never installs; a newer release is also a row on Home's pile (screen 11) with the same three buttons, or the 'install the intermediate version first' sentence when the release's `min_config_version` is above this copy's files |
| `manifest.py` | `MANIFEST.sha256`: the build writes one line per file under `python\` and `app\` (`write`), `--verify` reads it back (`verify`); stdlib only |
| `packaging\` | the build's inputs that are not code: `python311._pth`, `python-embed.sha256`, `build_local.ps1` (steps 1-7 on this PC into `dist\`); never in the archive |
| `docs\` | the site GitHub Pages serves at `paths.PAGES_URL` (chapter 14, D26; `pages.yml`, Jekyll): the guide Hebrew first (`docs\he\quickstart.md`, `01-install.md` … `10-faq.md`, `settings.md`) with the English mirror (`docs\en\`), the pictures (`docs\img\`, every one referenced), `privacy.md` and `terms.md`, and `docs\strings\` — the app's own words exported for the guide to quote: the wizard's `WORDS`, the consent cards, `secretstore.storage_sentence`, the retention sentence, the owner's Hebrew map for the Settings page. Never shipped (export-ignored) |
| `dev\gen_settings_doc.py` + `dev\test_docs.py` | the generator (the Settings chapter in the Settings place's own order from `defaults.toml`, the retention sentence, the string tables; `--check` fails a release whose pages are stale) and the guide's tests (trees complete, pictures exist, chapter 4 equals plan 5.10 word for word, the key sentence is the app's, no owner words, every `Settings > X` and `Dashboard > X` is a screen the app draws). `ci.yml` runs the tests on every push; `tests_ops.py` at night |
| `.github/workflows/release.yml` | the build on a tag `v*` (10.3 steps 0-7 so far): wheelhouse by hash, python.org zip by SHA-256, Tk copied from the runner's same-patch Python, `git archive`, the manifest |
| `packaging\store\` + `.github/workflows/store.yml` | the Microsoft Store package (10.7, 2026-10-02): the Store name is **DeskIT App** ("DeskIT" was taken; Store ID 9PCJJQV52NVZ); its PublisherDisplayName and package Name come from the owner's Partner Center account, so the display name changes only there and the identity never, the identity is IN `AppxManifest.xml` and a test recomputes the family hash from it. `store.yml` wraps a PUBLISHED release — its installer, SHA-checked, installed with `/CHANNEL=store /NODOWNLOAD` on the runner, the tree verified against that release's manifest — so never build the Store package from source a second time. `build_msix.ps1` compiles `launcher.c` three times (DeskIT.exe; DeskITQuiet.exe for the startup task; DeskITHook.exe behind the `deskit-hook.exe` alias Claude Code's hook names inside the package — the token is in the package's private AppData, which a python started by path cannot see), draws the logos (`assets.py`), fills the version, packs; then the runner installs a self-signed copy and starts it. Inside the package `paths.PACKAGED` is true: `APP_ID` is `family!DeskIT`, Start with Windows is the StartupTask (`autostart.task_state`, PowerShell), no Run value, no relaunch line. AppData is VIRTUALISED there and deleted with the app — no Keep on a Store uninstall. `justification.md` is the runFullTrust text for Partner Center |
| `.gitattributes` | `export-ignore` — what `git archive`, and so the product tree, never contains |
| `sb.py` | the account (chapter 8, D17, D31): the one server DeskIT runs, spoken to only through `net.py` by purpose (`account`, `sync`, `history`, `report`). Two public constants — the project ref and the PUBLISHABLE key (`PROJECT_REF` empty until the owner's project exists; every function then answers "not configured"). Google sign-in through Supabase's PKCE flow with a one-shot listener on 127.0.0.1 (`_listen` / `_wait_for_code` / `_exchange`), or an anonymous account, linkable later; the session as one DPAPI blob under the name `supabase_session` (net.py reads the access token out of it by name); one refresh on a 401, a second 401 drops the session. `sync_now` = pull/merge/push for the three stores behind their gates; **the learned words are sealed since migration 0010 (the 2026-11-09 audit's security-server F1: `vocab_sync` held every pair in the clear and every PC took what it pulled, so the server or a stolen session could read the list and write a word swap every PC pasted)**: `_sync_vocab` pulls and pushes `vocab_sealed` (`VOCAB_TABLE`), one row per word named by `vault.word_id` and sealed at `vault.AAD_VOCAB` (`_seal_word`/`_open_word`: a row that does not open, sits at another word's id or is not a word's shape is counted "N not opened" and is no word), waits for the lock like history and the keys, merges as before (sync.merge_vocab), and NEVER writes `vocab_sync` (`PLAIN_VOCAB`). A copy whose cursor still has `vocab_pulled_at`/`vocab_snapshot` (`_PLAIN_ERA`: it synced in the clear) makes ONE last pass of `vocab_sync` from its own cursor, pushes every word sealed with a tombstone per word its old snapshot lost, and drops those keys; a copy without them never reads `vocab_sync`; a 404 there (a later file dropped it) is nothing to read. `_sweep_plain_words` then deletes the account's `vocab_sync` rows older than `PLAIN_VOCAB_GRACE_S` (a day, so the account's 1.0.6 copies can still pull a word one of them learned), at most once a day (`words_plain_swept_at`); a copy from before reads a row that went as nothing (only `deleted` takes a word off, read in 1.0.6), so it loses no word. Never fall back to `vocab_sync` when `vocab_sealed` fails: a server that hid the table would turn the forgery back on. The sealed cursor is `words_pulled_at`/`words_snapshot`, reset with history's when the lock changes (`_cursor_follows_lock`); the store is still named `vocab` in `STORES`, `_what_is_here` and the broadcasts; `drain_outbox` = the queued reports, through `_take_over` first, objects before the row, a 4xx marks `.failed`, a 5xx waits; `start_worker`/`nudge(store)` = the app's thread (30 s after start, every 15 min, 0.5 s after a nudge — over the store the nudge named: `history` after a dictation, `vocab` after a learned word). **The live channel (2026-09-20, the owner: "not two seconds"):** every push ends with `_broadcast` — one REST POST on the account's private Realtime topic `user:<uid>` carrying the store names and this device's id, nothing said — and `_live_loop`/`_live_once` (thread `account-live`, `LIVE_ENABLED`, off in tests at import) holds one `net.websocket` on that topic, joins it with the session token by name (`send_text(..., secret="supabase_session")`), heartbeats every 25 s, re-sends a refreshed token, and on a broadcast from another device runs `sync_now(only=stores, push=False)`; refused or dropped, it waits `LIVE_RETRY_S` and tries again; `status()["live"]` is the Account row's "live". Migration 0003 is the pair of policies on `realtime.messages` that keep one account's topic from another. The dashboard never holds the session: it sends `account` over the pipe (`main.App._account_command`) and reads `status()["account"]`. A static test keeps its imports narrow — never a module that reads a cloud key, never a provider's name. **The account pass (2026-11-06, PHONE_LINK_PLAN.md stage 1):** `account_pass()` runs on the worker ahead of `sync_now` (`_worker_pass`: on a pass over everything, never on a nudge that names a store) and needs only the `account` gate: the lock, the forgotten list, the profile, the requests to join, `ACCOUNT_HOOKS` (`hook(key)`, at the end of every pass and on a `changed: devices` broadcast, once the lock says `have`). `_live_purpose()` answers `account` for any signed-in copy, so every one holds the socket whatever its syncs say, `_broadcast(purpose=)` sends what is no store's under `account`, and `_names()` reads under `account` too (under `history` it dropped the socket of a copy with only the words sync on). With both syncs off a PC makes a lock and holds one, unseen (`lock_status()["quiet"]`: Home does not ask for a recovery key), and asks to join only once the account has a phone (`_may_ask`: a `devices` row whose `platform` starts with `android-`, or `web`) or the person asked (`vault.confirmed`). What `phone.py` is offered: `devices()` (every row, `link` as stored), `write_link(sealed)`, `forget_device(device_id, cert)` (the list first, then the 0007 RPC that deletes the row and ends its session, then the broadcast; True when no session of it is left, a PC that signed out included; False is a device that never wrote its session, or named one not this account's: off the list and still signed in, and the words for the person are `OLDER_COPY_WORDS`), `forgotten()` (no network: `secrets\forgotten.json`, a local list that never shrinks, holds the account's `forgotten` row of `vault` as of the last pass; the list is sealed back only under a key the profile named), `FORGOTTEN_HOOKS`. A PC that finds itself on the list leaves (`_leave`): its key moves aside under its own fingerprint, it takes a new id, it asks to join, what it said under the old id stays off its Said page (`account.past_devices`) and is not pushed again (`account.history_floor`, in state.json because `sync.forget_all` takes the cursors at the very 401 a Forget sets off), and `account.left` holds until `settle_left` has run `FORGOTTEN_HOOKS` in a process that has them (the desk and the wizard do not; the worker asks every turn, and `write_link` refuses until then). The list is one file per account, `secrets\forgotten-<uid>.json`, and Delete my account takes it. `device_id()` is one id per account (`account.device_ids`, because `devices.id` is unique across accounts), so A to B to A finds A's row again; it never mints over a state file that will not read, and an id that is another account's (42501) gives way once. `ensure_profile` reads the list before it writes the row, and writes `session_id` (the token's own claim) the moment it moved. **Both sides press at a join**, as Bluetooth pairing does: the code binds the lock, which is worth something only if the joining device waits for its person, or a dishonest server writes `handed` itself under a lock it named. `same_code(code)` is the press, on Home's waiting row in both desks, Settings > Account's card and the wizard's link page, and `_request_pairing` neither opens nor keeps what was handed until it. It may come before or after the Approve. Sign out of every PC clears every other device's `link` first (`_clear_other_links`). **Two accounts on one PC (2026-11-06):** `_take_over`, the trap of that name above: what the last account left stays out of `_sync_settings`, `_sync_vocab`, `_sync_vault` and past the floor of `_sync_history`, `_reports_wait` holds its reports, and the Said page and dictation on this PC do not change. **What a sign-out leaves (2026-11-07):** `_keep_what_went_up` keeps where the history stood, with its lock and not as a floor, or the same account back pushes every line and the server's trigger doubles them on every other device; a lock that changed still re-seals (`_cursor_follows_lock`). `sign_out(everywhere=True)` raises the words when it ended nothing, and `sync_now` and `drain_outbox` stop with the account gate shut. A pull takes the whole of a stamp a page ended inside (`_rows_after`: a push is one statement and its batch shares a stamp), and its page stays under the server's row cap. The worker's turns are `_plan_turn` and `_plan_wait`: the 15-minute pass comes by the clock, because every nudge restarts the wait, and a PC waiting to be approved looks at the lock alone and backs off after the first request's life. **`REQUIRED = True` is the owner's rule of 2026-09-18: no account, no dictation.** `main.App.locked()` = a configured project and no session → `_lock()` holds the state machine paused with the sign-in sentence (no pause cue; the pause key and the dashboard's Resume put it straight back; the phone is refused), `_unlock()` after a sign-in over the pipe, `sb.SIGNED_OUT_HOOKS` locks again when the session goes (Sign out, Delete, a second 401). The wizard's `account` page (firstrun.py, page 1) has no way past without a session; since 2026-09-20 it is a stack of its own (`ACCOUNT_STEPS`: choice → create | signin → signed; `_account_show`, `_account_back`) — Create an account (a required name, `set_name` keeps it in the auth user's own metadata, then the whole wizard) or I have an account (the sign-in, and when the account holds settings the words come down and the desk opens with nothing more to press); Back walks the stack before it leaves the page, and on the signed card it is Not you? — `sign_out(everywhere=False)`, this PC only. **And the desk (Q1, 2026-09-18 night): `dashboard._locked_now()` — the app's `status()["locked"]` when it answers, sb.py's own session when it does not — puts the window on the LANDING (`_landing`/`_screen_landing`: the places off the bar, one card, [Sign in with Google], every `_show` refused) until a session exists; the button goes over the pipe to a running app, or runs `sb.sign_in_google` in the window's own process when there is none.** tests.py sets `REQUIRED = False` at import; the lock's tests set it back **The read loop never waits on the network (stage 3):** `_live_once` hands every piece of work to a lane (`_Lane`): pulls (coalesced, `_pull_soon`), account passes and the requests to join on `account-pull`, `link` broadcasts to `LINK_HOOKS` on `account-link`, so a relay ping is answered in the middle of a pull. `send_link(payload)` posts one sealed piece under the purpose `link` |
| `vault.py` | the account lock (2026-09-21, the owner: what he said and the cloud keys locked before they leave, the same account opens them on every PC, the server cannot). One random key per account in a DPAPI file (`secretstore` name `account_key`, bound to the uid; `key`/`create`/`keep`/`forget`, `fingerprint` = 16 hex of a hash, what `profiles.lock_id` holds); AES-256-GCM through Windows' own CNG (`bcrypt.dll`, ctypes, no package: `seal`/`open_`, a fresh nonce per value, the row's identity as the associated data — `AAD_HISTORY`/`AAD_VAULT`/`AAD_PAIRING`/`AAD_RECOVERY`/`AAD_DEVICE`/`AAD_VOCAB`, and `word_id` — a learned word's name on the server, an HMAC of the heard form, lower case, under a key HKDF'd from the account key with `WORD_ID_LABEL`, migration 0010); the hand-off to a new PC as Apple and Bitwarden do it — the applicant's ECDH P-256 pair (`applicant(pairing_id)` keeps the private half in memory), the holder wraps the key to its public point (`hand_over`: ephemeral ECDH, HKDF-SHA256, one sealed value), the applicant unwraps (`take`); a generated recovery key (`new_recovery`, 24 characters of Crockford's alphabet without I/L/O/U, six groups; `wrap_recovery`/`unwrap_recovery`, scrypt 2^17 — half a second, 128 MiB) and the pairing code — ten characters COMPUTED from the applicant's public key and the lock on both sides (`pairing_code(uid, pairing_id, public, lock_id)`: PBKDF2-SHA256 2^17 over uid + request id + the point + the lock, under `CODE_LABEL`; the `pairings.code` column is an eight-character hint nobody reads, `code_hint`), since 2026-09-23, when a random code let a twin request with another key pass the comparison (audit A35/A74), and with the lock in it since 2026-11-06: the asking device passes the `lock_id` it read, the approver `fingerprint(key)` of the key it holds and never the server's column, so a server that names a lock of its own gets two codes on two screens (a test in Python and one in Kotlin hold the same two examples, PHONE_LINK_PLAN.md chapter 12), a request whose fifteen minutes ran out is made again as the same request, the same id, key and code in a new row, so a copy left waiting rings nobody twice and Not now holds until then (`sb._request_pairing`; `pairings_guard` freezes `expires_at`), and the joining device opens nothing until its own person presses Same code (`sb.same_code`): without that press the binding protects nothing, because the server can write `handed` itself; **the PC is the lock's trust anchor**: a key is never dropped or replaced because `profiles.lock_id` moved — `sb._lock_changed` pauses the sealed stores both ways and Home asks (`sb.lock_answer`: It was me = `set_aside`, the key kept in `account_key_aside`, then the join; It wasn't me = `refuse`, then `sb.restore_lock`; a PC on the account's forgotten list sets its key aside the same way, `sb._leave`), `keep` moves any other key aside instead of writing over it, and a key moved aside because another account took the slot (`OTHER_ACCOUNT`) comes back through `key(uid)` when its account signs in again, while one set aside for a lock that changed, or by a forgotten PC, never does; only Delete my account (`forget(uid)`) deletes one, and only its own: the slot may hold the account before it; formats `v1.`/`p1.`/`w1.`/`r1.` + standard base64 (`is_sealed` is the migration's `is_sealed()` verbatim). **The narrow door for the cloud keys' values**: `export_keys` (Credential Manager only, never .env or the environment) → sealed rows, `import_keys` → Credential Manager, `digest_keys` → keyed hashes and which names hold a value; sb.py sees sealed text only (`test_sb_imports_are_narrow` holds vault.py's own imports to the stdlib + secretstore and sb.py off every other secret). `test_vault_seals_hands_over_and_recovers_through_cng` is the round trip; `test_the_lock_is_made_once_and_a_second_pc_joins_by_approval_or_recovery` the three-PC story |
| `sync.py` | what leaves the PC for the account and what never does (D31), no network in it: `syncable()` (the [privacy] gates, the phone endpoint, devices, folders, hotkeys, corners, positions, ports, the hardware tier, the local and Ollama models stay home — `test_sync_serializer_drops_sync_false`; and since 2026-12-05 `steers()` with `STEERS` and its shapes: no key that steers a prompt, a provider or model, a device or an act without a press is ever APPLIED from a pull (`applies()`, `merge_settings`), because the blob is plaintext and any session can write it — `test_a_setting_that_steers_a_prompt_a_provider_or_a_device_is_never_taken_from_a_pull`; a new key of that kind belongs there. And since the review of that audit (X3) what a pull applies is an ALLOWLIST, `sync.APPLIED`, read key by key: `sync.HELD_HERE` names, with the reason, the keys that travel and do not steer but are still never applied (whether text goes to a cloud model, the clipboard's waits, what a capture or a report carries), every other key is treated as a steering one, and `test_a_pull_applies_only_the_keys_read_one_by_one` fails on a new key of defaults.toml until it is in one of the two. Step one of two: they are still PUSHED exactly as before, because a 1.0.8-1.0.10 copy takes the whole blob and would reset every key missing from it; the push stops in 1.0.12, once no copy older than 1.0.11 signs in — the plan is in sync.py), the settings blob and its merge (last writer wins, ≤ 64 KB), `vocab.json` as rows (union by what was heard, higher hits wins, a tombstone for a word forgotten since the snapshot; study.py's hits-0 guesses never travel; sb.py seals each into `vocab_sealed` since migration 0010 — the rows here are the words themselves), `transcripts.log` events as rows keyed to the millisecond — two events of one kind on one stamp are moved a millisecond apart, deterministically, since 2026-09-20, when the whole-second key had every batch with such a pair refused (HTTP 500) and the owner's Dev copy pushed nothing for two days — and the other PCs' rows back as `REMOTE` lines in `sync\history.log` (history.py folds them into the Said page as "from <device>", a learned row as `shown || fixed` so its pair reaches Lately); the cursors in `sync\cursor.json`; `mark`, `word_mark`, `setting_marks`, the hashes `sb._take_over` recognises what another account left by, so state.json holds no word of it |
| `supabase/migrations/0001_init.sql` + `supabase/README.md` | the whole schema of the account server, pasted once into the project's SQL editor, never a dashboard edit (8.13): seven tables (eleven since `0010_words_travel_sealed.sql` adds `vocab_sealed`: `user_id`, `id` — 32 hex of `vault.word_id` —, `cipher` under `is_sealed()` and `char_length <= 4096`, `updated_at`, the own-uid RLS, `delete_me()` sweeping it; `vocab_sync` is left standing and unswept by the server for the copies from before, and dropping it is a later file once none can run; ten since `0004_account_lock.sql`: `vault`, `recovery`, `pairings`, `profiles.lock_id`, `history.cipher` in place of `text`/`raw` — every opaque column under `is_sealed()`, whose length cap `0005_is_sealed_within_postgres_limits.sql` moved into `char_length` because Postgres caps a regex bound at 255 (0004's `{16,7600}` refused every call, measured live); the plaintext history rows deleted; D12 lock 3 reads "no column the server can READ holds a key" since then; `0007_the_phone_is_a_device.sql` adds `devices.link`, sealed, `devices.session_id`, and `forget_device(target)`, the second RPC, which ends a session only if it belongs to `auth.uid()` and answers whether any session of that row is left, and `platform` gains `android-<sdk>` and `web`; `tests._sql_tables` folds the `alter table add/drop column` of every migration into the columns it checks), RLS on each, every policy `to authenticated` with `(select auth.uid()) = user_id`, `anon` revoked from everything, the private `reports` bucket with its limits and three object policies, `delete_me()`; no column can hold a key — every text/jsonb column carries `looks_like_key()`, whose patterns are `redact.PATTERNS` verbatim in the header block (`test_redactor_patterns_match_migration`), and `problem_reports.env` is `problems.env()`'s whitelist (`test_env_matches_server_whitelist`). No `report_replies` (D33). The README is the sceptic's ten-minute read. Export-ignored: it is the repo's proof, not the app's file **`0009_every_account_has_a_ceiling.sql` (A20, 2026-11-27): every table a client writes to is counted per account in `private.account_usage` by three statement-level triggers (`private.usage_counted()`), in rows and in bytes (`private.usage_bytes()`, one expression a table), against `private.account_ceiling()` (lower for an anonymous token); past it the statement is PT507 `account full: <table>`, HTTP 507 on purpose (the phone drops a row on a 4xx), and sb keeps the rows (`AccountFull`, `FULL_RETRY_S`). A new table a client writes to, or a new text column, gets its line in both functions and its three triggers, or it is uncapped; `test_migration_0009_gives_every_account_a_ceiling` refuses a table or a text column it does not count.** The README is the sceptic's ten-minute read. Export-ignored: it is the repo's proof, not the app's file |
| `.github/workflows/supabase-keepalive.yml` | the weekly knock that keeps the Free project from pausing (8.9): one GET to `/rest/v1/profiles` with the publishable key from a repository VARIABLE; green and silent while the variables are not set |
| `tests.py` | the product suite — hundreds of plain-assert test functions, `NEEDS_SCREEN`, `--no-screen`. Not the file you run |
| `dev\tests_ops.py` | the owner's suite: the nightly run, the git card, the routine's docs — imports `tests.py`'s fixtures, runs only in this checkout |
| `dev\stranger.py` | the stranger's first run from THIS checkout: `DESKIT_STRANGER=1` beside a `DESKIT_HOME` of its own (`paths.STRANGER`) makes the checkout's code an installed copy — neither `DEVELOPER` nor `PORTABLE`, the model absent under the home, no `.env`, no bare key name, the `DeskIT.stranger/` store (its own — the suite's children stay on `DeskIT.test/`), kernel names with `.test`, `APP_ID` `DeskIT.Test`, the Run value under `HKCU\Software\DeskIT.test\Run`, the Claude hook in the home's `claude-settings.json` and `PORTS` in the home's `settings.toml` (`seed_ports`, at every start: a default port is the Dev's, and a stranger started first would take it, and the phone's old road with it), so the owner's hook, Run value, ports and data are never touched. Plain = a fresh person with the downloads kept; `--all` the true first run; `--keep` only forgets `setup.done`; `--stop`; `--shots D` photographs the first window on the hidden desktop. It fakes nothing else: the mic, the probe, the downloads, the account page and the hotkeys are real (the copy answers the dev copy's keys while both run). `test_the_stranger_hatch_runs_the_checkout_as_an_installed_copy` holds the flags |
| `tests_quiet.py` | how both are run: on a hidden Windows desktop, `--no-screen` while he is at the machine (house rule 8). `run_hidden()` is importable, for anything else that must not be seen |
| `.github/workflows/ci.yml` | the product suite on `windows-latest`, `tests.py --no-screen`, on every push; installs `requirements.lock` exactly as the build does (`--require-hashes --no-deps`), `av` from `packs.lock`, `requests` for the phone tests, then `pip check` |
| `API_POOL_PLAN.md` | **"the API idea" / "רעיון ה-API"** (2026-10-08, a plan, nothing built): Claude Haiku 5.5 for every user through a Supabase function holding the key of the owner's Max 5x credit ($100 a cycle), a share per person per day and month counted in dollars and shown in dictations, every number live in a server table the master app tunes without a release, own-key as the other road. Read it whole before touching any of it; its §12 are his open decisions |
| `MODEL_PLAN.md` | **"the model plan" / "תוכנית המודל"** (2026-10-13): the road to the best Hebrew speech model of our own — where every trained night stands, what the measurements settled (run-to-run spread, the base already saw crowd-transcribe, large-v3 no better, Claude is the strongest teacher), the stages and his rules (free or his keys, a cost estimate and his yes before every Claude spend, never fit it to his voice). Training itself lives in `DeskIT-training\` outside the repo |
