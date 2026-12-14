"""The first-run wizard: eight pages, one window, and a Back that goes back.

Runs ONCE, on a copy nobody has set up (`setup.done` in state.json, D2;
`main.py --setup` runs it again on demand). DISTRIBUTION_PLAN.md 9.2,
and `docs/distplan/research-onboarding.md` for what the comparable apps
do first and why this order is not theirs.

WHAT IT IS FOR, AND WHY IT IS THIS AND NOT A README PARAGRAPH.

Setting this app up by hand means running `main.py --list-devices`,
reading a table of PortAudio names, and putting an INDEX into a config
file. That is a reasonable thing to ask of the person who wrote it and
an impossible one to ask of anybody else, and it is not the hard part
anyway. The hard part is that when it goes wrong it goes wrong
SILENTLY: Windows' microphone privacy switch does not produce an error,
a refusal, or a dialog. It produces a stream of perfect digital
silence, the app transcribes it to nothing, and there is no way to tell
that apart from "the app is broken". A troubleshooting entry is read
after an hour of believing the program does not work.

So the wizard is built around one moment — a bar that moves when you
talk. If it moves, everything downstream is a detail. If it does not,
this says so in one sentence and opens the exact Settings page, before
the user has formed the opinion that the thing is broken.

The pages, and the ORDER is the point:

  0. Welcome — three sentences about where the voice goes, and one link
  1. Account — Sign in with Google (the owner's rule of 2026-09-18: no
     account, no dictation); the one page Next cannot pass until a
     session exists. Remembered until Sign out.
  2. Microphone — one row per physical microphone, the live meter, the
     trap named once, the fix one click away
  3. Say one sentence — recorded and read back through the real backend,
     the decode time on its own, the model's load time said once
  4. Keys — the bindings as chips; a click rebinds one, through the same
     path Settings > Keys writes
  5. Extras — the five switches of D33, each one thing that leaves this
     PC or changes Windows: the cloud repair (its consent card first —
     privacy.py, consent_card.py), keep-awake, the weekly update check,
     the Claude Code door, the Snipping-Tool key. Drawn as they stand
     (D34: the defaults are what the owner runs) and written only when
     moved.
  6. Ready — the hotkey named, Start-with-Windows and the phone asked
     once, and — signed in — the words-and-settings sync, ON by
     default (the owner, 2026-09-20: nobody found the gate in
     Settings; the row says what leaves and how to turn it off, and
     Start records the consent — a row nobody saw is never one); the
     desk one button away

THE DOWNLOADS ARE NOT A PAGE (the owner, 2026-10-03, walking the Store
copy, whose install could not download and whose page 4 stopped on a
[Download] button): every part this computer can use — the Hebrew model,
the Recording pack, NVIDIA's libraries and the English detector where
the card can run them — starts downloading the moment the wizard opens,
on every copy, in the background (downloads.py). The one sign of it is
a slim bar with a short label in the top row of every page (`_strip`);
the sentence page's Record waits for the model; whatever is still
coming when Start is pressed goes on in the running app.

At most three real decisions (arch-A §1 P2): the microphone (only when
more than one input exists), the extras, and nothing else; every page
has a way through without deciding.

THE WORDS ARE ENGLISH — the owner's verdict of 2026-09-19, walking the
installed copy as a stranger: "the design must be redone here, and the
text in English". Short, plain, one primary action per page. The one
thing that stays Hebrew is what the person SAID: the sentence page's
transcript, which goes through the bitmap path (chapter 9.1).

THE LOOK IS LAMPLIGHT (skin\\palette.py): the warm graphite ground, gold
for the one primary action, the same face as the site and the
installer's pictures. ui.py takes that palette only when the skin's
skia imports, and on a first run the skin pack is not on the disk yet —
which is how the installed copy came up in the old blue. The wizard
applies the palette itself (`_lamplight`), since it is numbers and
needs no library.

Built on ui.py, so it is the dashboard's window rather than a Tk
dialog: same buttons, same switches, same bidi text renderer. Nothing
here imports main.py — the wizard has to run BEFORE the app does, and
pulling in the app's imports would make the "loading" step start
before the window.
"""
from __future__ import annotations

import dataclasses
import gc
import logging
import os
import queue
import re
import sys
import threading
import time
import tkinter as tk
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent

# The installed interpreter runs under python311._pth, which isolates
# sys.path to the four lines in that file: the script's own folder is
# NOT added, so `python\python.exe app\firstrun.py` by path found no
# `paths`. main.py and deskit.pyw make the same insert.
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import config as config_mod
import downloads
import keyrow
import paths
import tklook
import ui

log = logging.getLogger("app")

# Where "this copy has been set up" is written: `setup.done` in
# state.json (D2) — a fact about one installation, in the file that
# holds the other facts about it. The marker file is what a --config
# one-file run writes (set_values is a line editor and cannot add a
# key), and older copies that wrote it are still honoured by needed().
MARKER = paths.SETUP_MARKER

W, H = 720, 720                     # 660 until 2026-09-19: the consent panel lives on the extras card now
PAD = 28
INNER = W - 2 * PAD                 # the width everything on a page gets
METER_W, METER_H = INNER, 12
ROW_H = 44                          # one microphone row
# How long a silent meter is allowed to stay silent before the wizard says
# something. Long enough not to nag someone who is reading the screen,
# short enough to beat the conclusion that the app is broken.
QUIET_S = 6.0
# What counts as "the bar moved". Room noise on an open mic sits well
# under this; a spoken word is far over it. Measured against the same
# Recorder.meter() the ask card draws its wave from.
SPEECH = 0.045
TEST_S = 3.0                        # how long the sample recording runs

PAGES = ("welcome", "account", "mic", "say", "keys", "screen", "cloud", "extras", "done")
#: The strip's bar in the top row of every page (`_strip`).
STRIP_W, STRIP_H = 120, 4
#: The screenshot key when the Snipping-Tool switch is on / off (screen 13;
#: on the "screen" page since 2026-10-03, beside the key it changes).
SNIP_KEY, PLAIN_SNIP_KEY = "win+shift+s", "ctrl+f11"

#: The keys page: (config field, the label a stranger reads).
KEY_ROWS = (("hotkey", "keys.hold"), ("latch_hotkey", "keys.latch"),
            ("punctuate_hotkey", "keys.punctuate"),
            ("visual_qa_hotkey", "keys.screen"),
            # Translation on day one (store walk item 12, the owner: "it is
            # what people cannot get anywhere else") — F8, his own binding
            # since 2026-09-17 and the shipped default since (D34).
            ("translate_hotkey", "keys.translate"))

#: The "screen" page's two keys (the owner's Store walk, 2026-10-03, items
#: 11 and 17): each with the folder its files go to, on a page of their
#: own — he chose it over seven keys and two folders on one crowded page.
SCREEN_KEYS = (("capture_hotkey", "keys.shot"), ("record_hotkey", "keys.record"))

#: Every sentence the wizard shows, in one place so the guide (chapter
#: 14) can quote it. English throughout; only the person's own sentence
#: on the "say" page is Hebrew, and that is not a string here.
WORDS = {
    "eyebrow": "DeskIT",
    "step": "Step {n} of {total}",
    "welcome.title": "Welcome to DeskIT",
    # What leaves, said as the privacy policy's section 2 says it: the
    # voice only inside a report whose Recording is on, the account's
    # details at sign-in, the settings by the sync (on by default), and
    # the learned words, what was said and the cloud keys sealed under
    # the account lock. Until 2026-11-29 the last line read "Nothing you
    # say leaves this PC unless you say yes first", which the sync has
    # not been true to since the account came in.
    "welcome.lines": ("Your voice stays on this PC, unless you add it to a problem report.",
                      "Signing in sends your account details; the sync sends your settings.",
                      "Learned words, what you said and cloud keys sync locked, for your devices only.",
                      "Anything else of yours leaves only when you turn it on yourself."),
    "welcome.defaults": "The defaults are good. Everything can be changed later in Settings.",
    "welcome.link": "How to check this yourself",
    "welcome.privacy": "Privacy policy",
    "account.title": "Your account",
    "account.sub": "Sign in once with Google. This PC remembers you until you sign out.",
    "account.new.title": "New to DeskIT?",
    "account.new.line": "Create an account and set DeskIT up once. From then on it follows you.",
    "account.new.button": "Create an account",
    "account.have.title": "Used DeskIT before?",
    "account.have.line": ("Sign in, and DeskIT opens the way you left it — your learned words "
                          "and settings come along."),
    "account.have.button": "I have an account",
    "account.create.title": "Create an account",
    "account.create.button": "Continue with Google",
    "account.name.label": "Your name",
    "account.name.help": "What DeskIT calls you. Needed for the account.",
    "account.signin.title": "I have an account",
    "account.signin.line": ("Sign in with the Google account you used before. Your learned "
                            "words and settings come down and DeskIT opens."),
    "account.other.have": "Not new here? I have an account",
    "account.other.new": "New here? Create an account",
    "account.not_you": "Not you? Sign out",
    "account.signed_out": "Signed out on this PC.",
    "account.for": ("Your learned words and settings follow you to any PC you sign in on.",
                    "One Google sign-in, and this computer remembers you."),
    "account.stored": ("Stored: the account id and e-mail of the Google account you pick, "
                       "the name you type, this PC's name, the app version and the Windows "
                       "version — on DeskIT's server (Supabase, Frankfurt)."),
    "account.stored.signin": ("Stored: the account id and e-mail of the Google account you "
                              "pick, this PC's name, the app version and the Windows "
                              "version — on DeskIT's server (Supabase, Frankfurt)."),
    # What the sign-in press turns on (privacy.sign_in_grants: the account
    # AND both syncs), said before the press. Until 2026-09-23 these two
    # lines promised "Never stored: your voice, what you said, your keys"
    # while the press stored both, sealed; the owner kept the syncs on by
    # default (2026-09-20) and had the words fixed instead.
    "account.never": ("Only your voice never leaves this PC. Your learned words and settings "
                      "are kept in your account, and so are what you said and your cloud "
                      "keys, locked with a key only your own devices hold. The last page lets "
                      "you turn this off."),
    "account.never.signin": ("Only your voice never leaves this PC. Your learned words and "
                             "settings are kept in your account, and so are what you said and "
                             "your cloud keys, locked with a key only your own devices hold. "
                             "Settings > Account > Withdraw turns this off."),
    "account.none": "This copy has no account server — you can go on.",
    "account.button": "Sign in with Google",
    "account.waiting": "Waiting for Google's sign-in page in your browser…",
    "account.signed": "Signed in as {email}",
    "account.signed.named": "Signed in as {name} ({email})",
    "account.anonymous": "Signed in (anonymous account)",
    "account.fresh": "This account has no DeskIT settings yet — let's set it up.",
    "account.remembered": "This PC remembers you until you sign out (Settings > Account).",
    "account.returning": ("Welcome back — your learned words, settings and what you said are in your account "
                          "and come along now. DeskIT opens with them; the microphone and the "
                          "keys are the usual ones until you change them in Settings."),
    "account.open": "Open DeskIT",
    "account.bringing": "Bringing your words, settings and what you said…",
    "account.bring_failed": ("Could not bring them right now — they arrive the next time the app "
                             "syncs. Opening DeskIT."),
    "account.failed": "Not signed in: {why}",
    "account.restart": "Closed Google's page? Start again",
    "account.restarted": "Stopped. Change what you need, then press the button again.",
    "account.terms": "Terms",
    "account.continue": "Continue",
    "account.link.title": "One more step: approve this PC from another device of yours",
    "account.link.line": ("Another device of yours holds the key to your account — what you said "
                          "and your cloud keys are locked with it. Open DeskIT there: it shows "
                          "this code. If it is the same, press Approve there and Same code "
                          "here, in either order."),
    "account.link.same": "Same code",
    "account.link.same.done": "You pressed Same code — now press Approve on the other device.",
    "account.link.waiting": "Waiting for the approval…",
    "account.link.approved": "Approved — what you said and your cloud keys are on their way.",
    "account.link.recovery": "No other device at hand? Type your recovery key",
    "account.link.recovery.help": ("24 letters and digits in six groups — shown once, when it was made, "
                                   "and never again. Lost it? Make a new one on a PC that is in: "
                                   "Settings > Account > Replace the recovery key."),
    "account.link.recovery.button": "Open",
    "account.link.failed": "Not opened: {why}",
    "account.link.later": "Later",
    "account.link.later.line": ("You can do this later from Settings > Account. "
                                "Until then DeskIT works here with your words and settings; what "
                                "you said and your cloud keys stay locked."),
    "mic.title": "Which microphone?",
    "mic.sub": ("Say a few words. The bar below should move — if it does, "
                "everything else is a detail."),
    "mic.none": "No microphone was found.",
    "mic.default": "Windows default",
    "mic.talk": "Talking? The bar should move.",
    "mic.heard": "Heard. You can go on.",
    "mic.cannot": "Cannot open this microphone: {error}",
    "mic.help": ("Nothing moving? Windows may be blocking microphone access for desktop "
                 "apps. Open Settings > Privacy & security > Microphone and turn on both "
                 "“Microphone access” and “Let desktop apps access your "
                 "microphone”. DeskIT appears in that list only after its first "
                 "recording."),
    "mic.open": "Open Windows settings",
    # The strip in the top row of every page while the parts download in
    # the background (the owner, 2026-10-03: a bar and a few words, no
    # page). Which part, its size and its licence are the desk's and the
    # guide's (01-install#downloads), never the wizard's.
    "strip.running": "Downloading app parts",
    "strip.offline": "No connection — trying again",
    "strip.failed": "Download stopped — the next start tries again",
    "say.title": "Say one sentence",
    "say.sub": ("Two steps. First load the speech model — once, a few seconds. "
                "Then press Record, talk for three seconds, and read what came out."),
    "say.load": "Load the speech model",
    "say.loading_model": "Loading the speech model… a few seconds, once. Every sentence after this is fast.",
    "say.loaded_ready": "Model loaded in {seconds:.1f} s — now press Record and say a sentence.",
    "say.load_failed": "The model could not load: {error}",
    "say.waiting": ("The speech model is still downloading (the bar at the top) — the button "
                    "opens when it lands. Next goes on; try it later from the desk."),
    "say.waiting.stopped": ("The speech model's download stopped — DeskIT keeps trying by "
                            "itself. Next goes on; try it later from the desk."),
    "say.placeholder": "Your sentence appears here.",
    "say.button": "Record 3 seconds",
    "say.recording": "Recording…",
    "say.loading": "Transcribing…",
    "say.nothing": "Nothing was captured.",
    "say.quiet": "Silence. Go back and check the bar.",
    "say.heard": "This is what it heard — decoded in {seconds:.1f} s",
    "say.loaded": "model loaded in {seconds:.1f} s",
    "say.cpu": "This is the speed to expect on this computer.",
    "say.ask": "Are you sure you want to continue without trying the model?",
    "say.ask.try": "Try it",
    "say.ask.go": "Continue without trying",
    "keys.title": "Keys",
    "keys.sub": ("Click a key to change it. Everything here can be changed later "
                 "under Keys on the desk."),
    "keys.hold": "Hold and talk",
    "keys.latch": "Latch — talk without holding",
    "keys.punctuate": "Punctuate what was just pasted",
    "keys.screen": "Ask about the screen",
    "keys.translate": "Translate what you selected into English",
    "keys.press": "Press a key…",
    "keys.listening": "Press the new key or combination. Esc cancels.",
    "keys.saved": "{label}: {key}",
    "keys.refused": "Not a key this can use — try another.",
    "keys.taken": "{key} already means “{other}” — pick another key.",
    "keys.no_chord": "This key is held, not tapped, so it cannot take Ctrl, Shift or Alt — press a single key.",
    "keys.shot": "Take a screenshot",
    "keys.record": "Record the screen — tap again to stop",
    "screen.title": "Screenshots and recordings",
    "screen.sub": ("Two keys, and the folders their files go to. All of it can be changed "
                   "later in Settings."),
    "screen.snip": "Use Win+Shift+S (Windows' Snipping Tool stops answering it)",
    "screen.save_all": "Save every screenshot (off: only the ones you press Save on)",
    "screen.saved_in": "Saved in",
    "screen.browse": "Browse…",
    "screen.pictures": "Screenshots and photos go to {path}",
    "screen.videos": "Recordings go to {path}",
    "screen.save_all.on": "Every screenshot is saved as well as copied.",
    "screen.save_all.off": "Screenshots are copied; Save on the card keeps one.",
    "extras.title": "Extras",
    "extras.sub": ("Each row is one thing that leaves this PC or changes Windows. Nothing "
                   "goes to the cloud until you switch it on; all of it can be changed "
                   "later in Settings."),
    "extras.awake": "Keep this PC awake while DeskIT runs",
    "extras.awake.help": "Stops Windows from sleeping while it runs; Settings > General turns it off.",
    "extras.updates": "Check for updates weekly",
    # A look is a few requests (api.github.com, then github.com and its
    # download host for latest.json), not one (security audit 2026-12-05, P10).
    "extras.updates.help": "A few requests to GitHub once a week, no identifier sent.",
    "extras.claude": "Connect Claude Code",
    "extras.claude.help": "Two hook lines in ~/.claude/settings.json: when Claude Code finishes or asks, DeskIT shows a card.",
    "extras.claude.other": "Claude Code is connected to another DeskIT copy ({folder}). Turn this on to move it here.",
    "extras.claude.ask": "Disconnect it and connect this one? Claude Code's cards stop there and start here.",
    "extras.claude.keep": "Keep it",
    "extras.claude.take": "Yes, connect this one",
    "extras.claude.taking": "On Next, the other copy is disconnected and this one connected.",
    "done.autostart": "Start with Windows",
    "done.autostart.help": "Windows starts it when you sign in; Settings > General turns it off.",
    "done.phone": "Dictate from your phone",
    "done.phone.help": "Your phone sends what you say to this PC, and the words come back to it. Settings > Phone shows how.",
    "done.sync": "Keep my words, settings and what I said in my account",
    "done.sync.help": ("On any PC you sign in on, DeskIT then hears you your way from the first "
                       "sentence, and the Said page is the same page: the words it learned "
                       "from you, the settings you changed, the text of what you said and "
                       "your cloud keys follow you there — what you said and the keys locked "
                       "with a key only your own devices hold. Never your voice. "
                       "Settings > Account > Withdraw turns it off."),
    "cloud.title": "Cloud keys",
    # A switch here IS the cloud-text consent (the owner, 2026-09-19:
    # "whoever turns it on, that is enough"), recorded with the consent
    # card's text_version, so the page says what that card says before the
    # switch: what leaves (the card's WHAT), to whom on whose key (the card
    # title and ACCOUNT), and each provider's own sentence (the card's
    # TERMS, consent_card._GROQ / _GEMINI, word for word; a test holds them
    # equal). Until 2026-12-05 it said only "Only the text leaves this PC",
    # and the yes it recorded also covered the second reading and Claude's
    # last message, which the page never named (security audit, P2).
    "cloud.sub": ("A switch on is your yes to send text, never your voice, under your own "
                  "key: what you dictate or select, each pasted dictation again for the "
                  "second reading, and Claude Code's last message for its card. "
                  "Settings > Privacy turns it off."),
    "cloud.free": "Free · no credit card",
    # Since 1.0.12 (polish.when = "never" by default) the key fixes no
    # word before the paste: what it does for the words is the second
    # reading's card after it (review.Reader asks Groq), yes only.
    "cloud.groq.unlocks": ("Proposes fixes for misheard words on a card, puts in punctuation "
                           "({punctuate}) and translates what you select ({translate})."),
    "cloud.groq.without": "Without it, no model proposes fixes and those two keys do nothing.",
    "cloud.groq.terms": ('Groq: "not permitted to use Inputs or Outputs for training"; nothing kept '
                         'by default. 18+.'),
    "cloud.gemini.unlocks": "Translates what you select into English ({translate}) when Groq cannot answer.",
    "cloud.gemini.without": "Without it, Groq translates alone (if it is on); with neither, {translate} does nothing.",
    "cloud.gemini.terms": ('Google (Gemini, free tier): used "to provide, improve, and develop Google '
                           'products"; humans may read it. Not for the EU, UK or Switzerland. 18+.'),
    "cloud.wait": "Turn the switch off, or save a working key.",
    "cloud.checking": "Checking the key…",
    "done.title": "DeskIT is ready",
    "done.sub": "Hold the key and talk. The text lands where your cursor is, in any window. Start opens the desk.",
    "done.deferred": ("The speech model is still downloading, in the background — dictation "
                      "starts the moment it lands. Start opens the desk."),
    "done.hold": "Hold",
    "next": "Next", "back": "Back", "finish": "Start",
    "saved.error": "Could not save: {error}",
}

GUIDE_PRIVACY_CHECK = f"{paths.PAGES_URL}/en/04-privacy"      # guide chapter 4, in the wizard's language
PRIVACY_URL = f"{paths.PAGES_URL}/privacy"
#: What each part is, its exact size and its licence — the installer's
#: "More about these downloads" goes to the same table; the strip's words
#: open it.
DOWNLOADS_URL = f"{paths.PAGES_URL}/en/01-install#downloads"


# ------------------------------------------------------------ the palette

def _lamplight() -> None:
    """The app's own palette, whether or not the skin's skia is here.

    ui.py repaints itself from skin\\palette.py only when `skin.on()` —
    which needs skia-python, a PACK on an installed copy. On a first run
    the pack is not there yet, so the wizard came up in the old blue (the
    owner's screenshots, 2026-09-19) while the site and the installer
    were gold. The palette is numbers; nothing about it needs a library,
    so the wizard applies it here. HD_SKIN=0 and ENABLED = False in
    skin\\__init__.py still mean the old look, the way they do for the
    rest of the app.
    """
    if os.environ.get("HD_SKIN", "1").strip().lower() in ("0", "off", "false", "no"):
        return
    try:
        import skin
        from skin import palette
    except Exception:                                      # noqa: BLE001
        return
    if not getattr(skin, "ENABLED", True) or ui.ACCENT == palette.ACCENT:
        return
    for name, value in palette.UI_NAMES.items():
        if name in ui.__dict__:
            setattr(ui, name, value)
    ui.forget_images()
    log.info("wizard: palette applied without the skin pack")


def _mark_picture(size: int):
    """The mark (icon.png, the locked logo) at `size`, its corners clear —
    so it stands on the sky as it is."""
    try:
        from PIL import Image
        return Image.open(APP_DIR / "icon.png").convert("RGBA").resize(
            (size, size), Image.LANCZOS)
    except OSError:
        return None


def _colorref(colour: str) -> int:
    r, g, b = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
    return r | (g << 8) | (b << 16)


def _caption(root) -> None:
    """The title bar in the window's own colours (DWM 20, 35, 36 — the
    same three dashboard._dark_caption sets, on THIS palette rather
    than the dashboard's literal)."""
    try:
        import ctypes
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(int(root.winfo_id()))
        for attribute, value in ((20, 1), (35, _colorref(ui.BG)),
                                 (36, _colorref(ui.FG))):
            payload = ctypes.c_int(value)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, attribute, ctypes.byref(payload), 4)
    except Exception:                                      # noqa: BLE001
        pass                          # Windows 10: the window still works


# ---------------------------------------------------------- microphones

def clean_name(name: str) -> str:
    """A device name a person can read.

    Windows hands PortAudio the raw registry value for some devices, and
    for Bluetooth that is an UNRESOLVED INDIRECT STRING with a driver
    path, a resource id and an embedded CRLF in it:

        Headset (@System32\\drivers\\bthhfenum.sys,#2;%1 Hands-Free%0
        ;(Nothing Ear))

    Rendered as-is that row breaks in half and reads as a fault in this
    program. The friendly half is the last ;-separated chunk, which is
    what Windows itself would have shown after resolving it.
    """
    name = " ".join(str(name or "").split())
    if "@" in name and ";" in name:
        tail = name.rsplit(";", 1)[-1].strip(" ()")
        if tail:
            name = tail
    return name or "?"


def device_key(raw_name, api: str) -> str:
    """How a microphone is named in the settings: its RAW name, a comma
    and its host API — the exact string sounddevice builds and compares
    against, so it resolves to that one device and no other.

    The RAW name, not the readable one: clean_name() rewrites a Bluetooth
    device's unresolved indirect string into its friendly tail, and that
    tail is not what sounddevice is matching against.

    An INDEX used to be written here, because MME truncates names — but
    the truncation is on both sides of the comparison, so it costs
    nothing, while an index costs everything. Indices shift whenever any
    device appears or disappears, and on 2026-09-05 index 27 stopped being
    this microphone and became "Speakers (Realtek HD Audio output)",
    which stopped the app from starting at all.
    """
    return f'{" ".join(str(raw_name or "").split())}, {api}'


# The host APIs, best first. WASAPI gives 16 kHz shared-mode capture
# without the fallback in recorder.py and does not truncate names.
API_RANK = {"Windows WASAPI": 0, "Windows WDM-KS": 1, "MME": 2,
            "Windows DirectSound": 3}
#: MME cuts every device name at 31 characters ("Headset Microphone
#: (Arctis 7 Ch"), which is how the same microphone fails to match its
#: own WASAPI row by name.
MME_CUT = 31
#: An API's "whatever Windows calls the default" alias — not a device.
ALIASES = frozenset({"microsoft sound mapper - input",
                     "primary sound capture driver"})


def _devices() -> list[tuple[str, str, str, int]]:
    """(key, readable name, host API, index) for every input device, best
    first.

    The KEY is what gets written (see device_key). The index is kept for
    the tie-breaks below — the same microphone appears three or four
    times on a normal Windows box, and one_per_device() folds them.
    """
    try:
        import sounddevice as sd
    except Exception as e:
        log.info("no sounddevice for the wizard: %r", e)
        return []
    out = []
    try:
        apis = sd.query_hostapis()
        for index, dev in enumerate(sd.query_devices()):
            if int(dev.get("max_input_channels", 0)) <= 0:
                continue
            api = apis[dev["hostapi"]]["name"] if dev.get(
                "hostapi") is not None else ""
            raw = dev.get("name", "")
            out.append((device_key(raw, api), clean_name(raw), str(api),
                        index))
    except Exception as e:
        log.info("could not list input devices: %r", e)
        return []
    out.sort(key=lambda d: (API_RANK.get(d[2], 9), d[3]))
    return out


def same_device(a, b) -> bool:
    """Are two listing rows one physical microphone under two host APIs?

    The same name is the same device. An MME name that is exactly the
    truncation of a longer one is too: MME's "Headset Microphone (Arctis
    7 Ch" IS WASAPI's "Headset Microphone (Arctis 7 Chat)". Nothing
    looser — "Nothing Ear" and "Nothing ear (1" are two Bluetooth
    endpoints and stay two rows.
    """
    x, y = str(a[1]).lower(), str(b[1]).lower()
    if x == y:
        return True
    for short, long_, api in ((x, y, a[2]), (y, x, b[2])):
        if api == "MME" and len(short) >= MME_CUT and long_.startswith(short):
            return True
    return False


def one_per_device(listing, chosen: str = "") -> list:
    """The listing folded to ONE row per physical microphone.

    The owner's screen showed five rows for two microphones — MME, WASAPI
    and WDM-KS each list the same hardware — and a stranger cannot tell
    which of three identical names to click. Each group keeps one row:
    the device the settings already name (so the selected row lights up
    and Next writes nothing new), else its best API (API_RANK: WASAPI
    first), else the lowest index. DirectSound is a wrapper over the
    same devices and its rows are dropped, as are the two "default"
    aliases — unless one of those is what the settings name.
    """
    chosen = str(chosen or "")
    groups: list[list] = []
    for row in listing:
        for group in groups:
            if any(same_device(row, other) for other in group):
                group.append(row)
                break
        else:
            groups.append([row])
    out = []
    for group in groups:
        mine = [r for r in group if str(r[0]) == chosen]
        if mine:
            out.append(mine[0])
            continue
        real = [r for r in group
                if r[2] != "Windows DirectSound" and str(r[1]).lower() not in ALIASES]
        if not real:
            continue
        out.append(min(real, key=lambda r: (API_RANK.get(r[2], 9), r[3])))
    return out


def order_for(listing, chosen: str):
    """The list as the wizard shows it: whatever is already selected first.

    Pulled out of the screen so it can be tested: the sort puts WASAPI
    first, and on this machine the device the settings already name is
    an MME one that landed ninth — so the row the owner was actually
    using was off the bottom of a list of their own microphones.
    """
    chosen = str(chosen or "")
    mine = [d for d in listing if str(d[0]) == chosen]
    return mine + [d for d in listing if str(d[0]) != chosen]


def default_device(listing=None, rows=None) -> str:
    """The device the wizard starts on: whatever Windows calls the default,
    named by the ROW the wizard shows for it.

    "" would also work — recorder.py reads an empty string as the system
    default — but showing a row selected is what tells someone the list is
    a choice rather than a warning. sounddevice's default is an MME
    index; the row shown for that microphone is its best API's
    (one_per_device), so that is the key answered, and the same physical
    device lights up. "" when the default cannot be named.
    """
    try:
        import sounddevice as sd
        index = sd.default.device[0]
        if index is None or index < 0:
            return ""
        listing = _devices() if listing is None else listing
        raw = next((r for r in listing if r[3] == int(index)), None)
        if raw is None:
            return ""
        rows = one_per_device(listing) if rows is None else rows
        for row in rows:
            if same_device(row, raw):
                return row[0]
        return raw[0]
    except Exception:
        return ""


def open_microphone_settings() -> bool:
    """The Settings page for the trap, opened for them."""
    try:
        os.startfile("ms-settings:privacy-microphone")   # noqa: S606
        return True
    except Exception as e:
        log.info("could not open the microphone settings: %r", e)
        return False


MIC_CONSENT_KEY = (r"Software\Microsoft\Windows\CurrentVersion"
                   r"\CapabilityAccessManager\ConsentStore\microphone")


def microphone_allowed() -> bool | None:
    """Windows' microphone privacy switch, read before the meter is even
    drawn (the way Handy asks Windows, research-onboarding copy 2).

    Two values: the switch for everything, and the one for desktop apps
    under `NonPackaged` — "Deny" on either is the trap the meter would
    otherwise take QUIET_S seconds to suspect. None when the key cannot
    be read; the meter stays the proof either way.
    """
    try:
        import winreg
    except ImportError:
        return None
    try:
        for sub in ("", r"\NonPackaged"):
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, MIC_CONSENT_KEY + sub) as key:
                value, _kind = winreg.QueryValueEx(key, "Value")
                if str(value).strip().lower() == "deny":
                    return False
        return True
    except OSError:
        return None


class Meter(tk.Canvas):
    """A bar that moves when you talk, and a mark at its high point.

    The mark is what makes it evidence rather than decoration: a bar that
    twitches once while you are looking away has proved nothing by the
    time you look back, and the whole screen exists to prove one thing.
    """

    def __init__(self, parent, bg: str, width: int = METER_W, sky=None):
        super().__init__(parent, width=width, height=METER_H + 6, bg=bg,
                         highlightthickness=0, bd=0)
        self._peak = 0.0
        self._width = width
        self._bg = bg
        self._shown = None
        self._track = self.create_image(0, 0, anchor="nw",
                                        image=tklook.photo(self, self._picture(bg)))
        self._fill = self.create_rectangle(2, 5, 2, 1 + METER_H,
                                           fill=ui.COOL, width=0)
        self._mark = self.create_rectangle(0, 0, 0, 0, fill=ui.FG, width=0)
        if sky is not None:
            sky.wear(self)

    def _picture(self, ground):
        """The whole canvas: its ground (a colour or the sky's crop) with
        the track, a well, 3 px down."""
        from PIL import Image
        h = METER_H + 6
        if isinstance(ground, Image.Image):
            img = ground.convert("RGBA").copy()
            band = img.crop((0, 3, self._width, 3 + METER_H))
        else:
            img = Image.new("RGBA", (self._width, h), tuple(
                int(ground[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
            band = ground
        img.alpha_composite(tklook.track(self._width, METER_H, bg=band), (0, 3))
        return img

    def _wear(self, sky) -> None:
        key = sky.where(self) + (self._width,)
        if key == self._shown:
            return
        self._shown = key
        crop = sky.crop(self, self._width, METER_H + 6)
        self.itemconfig(self._track, image=tklook.photo(self, self._picture(crop)))

    def show(self, level: float) -> None:
        level = max(0.0, min(1.0, float(level)))
        # A meter drawn linearly barely moves for speech: normal talking
        # peaks around 0.1-0.3 of full scale, which is 30 px of 360. The
        # square root is not a decoration, it is what makes the thing
        # readable at the level people actually speak at.
        shown = level ** 0.5
        self.coords(self._fill, 2, 5, max(2, (self._width - 4) * shown), 1 + METER_H)
        self.itemconfig(self._fill,
                        fill=ui.GREEN if self._peak >= SPEECH else ui.COOL)
        if level > self._peak:
            self._peak = level
            x = (self._width - 4) * (self._peak ** 0.5)
            self.coords(self._mark, x - 1, 0, x + 1, METER_H + 6)

    @property
    def peak(self) -> float:
        return self._peak

    def forget(self) -> None:
        self._peak = 0.0
        self.coords(self._mark, 0, 0, 0, 0)
        self.coords(self._fill, 2, 5, 2, 1 + METER_H)


class _Stage(tk.Canvas):
    """The welcome page's canvas on the sky: its bottom item is the sky's
    crop under it with the mark and a fading rule drawn in; the words are
    canvas items over it (firstrun.Wizard._welcome_stage)."""

    def __init__(self, parent, width: int, height: int, *, mark, at, rule_y: int):
        super().__init__(parent, width=width, height=height, bg=ui.BG,
                         highlightthickness=0, bd=0)
        self._size = (width, height)
        self._mark, self._at, self._rule_y = mark, at, rule_y
        self._bg = self.create_image(0, 0, anchor="nw")
        self._shown = None

    def _wear(self, sky) -> None:
        import look
        key = sky.where(self) + self._size
        if key == self._shown:
            return
        self._shown = key
        picture = sky.crop(self, *self._size).copy()
        if self._mark is not None:
            picture.alpha_composite(self._mark, self._at)
        mid = self._size[0] / 2
        look.fade_rule(picture, mid - 22, mid + 22, self._rule_y, a=110)
        self.itemconfig(self._bg, image=tklook.photo(self, picture))


class Listener:
    """One Recorder, opened on a device and closed when you pick another.

    Everything about the audio path is the app's own: the same Recorder
    the dictation uses, on the same sample rate, so a meter that moves
    here is a promise about the thing that runs afterwards rather than
    about a second, simpler code path that happens to work.
    """

    def __init__(self, sample_rate: int):
        self._rate = sample_rate
        self._rec = None
        self.error = ""

    def listen_to(self, device: str) -> bool:
        self.close()
        self.error = ""
        try:
            from recorder import Recorder
            self._rec = Recorder(self._rate, device or None, 600.0,
                                 lambda: None)
            self._rec.start_stream()
            return True
        except Exception as e:
            self._rec = None
            self.error = str(e) or e.__class__.__name__
            log.info("wizard could not open device %r: %r", device, e)
            return False

    def level(self) -> float:
        if self._rec is None:
            return 0.0
        try:
            return float(self._rec.meter()[0])
        except Exception:
            return 0.0

    def record(self, seconds: float):
        """Capture a sample. Returns (wav bytes, seconds) or (None, 0)."""
        if self._rec is None:
            return None, 0.0
        self._rec.begin()
        time.sleep(seconds)
        try:
            return self._rec.end()
        except Exception as e:
            log.info("wizard recording failed: %r", e)
            return None, 0.0

    def close(self) -> None:
        if self._rec is not None:
            try:
                self._rec.close()
            except Exception:
                pass
            self._rec = None


# ---------------------------------------------------------- the sentence

@dataclasses.dataclass
class Heard:
    """What the sentence page got back: the text, or why not, and the
    two times apart — the model's load (once, seconds) and the decode
    (what every later dictation costs)."""

    text: str = ""
    problem: str = ""
    load_s: float = 0.0
    decode_s: float = 0.0


#: Where a backend may report its own timing (lane B is separating load
#: from decode in the result). The first attribute found wins; the wall
#: clock around the call is the fallback.
DECODE_FIELDS = ("last_decode_s", "decode_s", "last_latency", "latency")
LOAD_FIELDS = ("last_load_s", "load_s", "model_load_s")


def _reported(backend, names) -> float | None:
    """A backend's own number for one of `names`: an attribute, or a key
    of its `last_timing` / `timing` dicts (transcribers/local_whisper.py
    keeps decode_s in last_timing and load_s in timing)."""
    for name in names:
        value = getattr(backend, name, None)
        if isinstance(value, (int, float)) and value >= 0:
            return float(value)
        for holder in ("last_timing", "timing"):
            d = getattr(backend, holder, None)
            if isinstance(d, dict) and isinstance(d.get(name), (int, float)) and d[name] >= 0:
                return float(d[name])
    return None


def transcribe(cfg, wav: bytes, timing: dict | None = None) -> tuple[str, str]:
    """(text, problem) — the older door, kept for its callers: one
    transcribe_timed() with a fresh backend; `timing`, when given, comes
    back with `load_s` and `seconds` (the sentence alone), apart."""
    heard, _backend = transcribe_timed(cfg, wav)
    if timing is not None:
        timing.update(load_s=heard.load_s, seconds=heard.decode_s)
    return heard.text, heard.problem


def transcribe_timed(cfg, wav: bytes, backend=None) -> tuple[Heard, object]:
    """(Heard, backend). Loads the real backend — seconds cold, and said
    so — and keeps it, so a second try on the page does not load again.

    The app's own `get_transcriber`, not a shortcut: the point of the step
    is to prove the pipeline the user is about to rely on, and a wizard
    that passed while the app failed would be worse than no wizard.

    `timing`, when given, comes back with `load_s` (building the backend:
    both models, their warm-ups) and `seconds` (the sentence itself,
    detection and decode) — APART, because the page used to time the
    two together and say "took 8.0 s" of a sentence that decoded in 0.5 s
    (2026-09-19, the installed copy: 7.5 s of that was the load).
    """
    load_s = 0.0
    try:
        if backend is None:
            from transcribers import get_transcriber
            started = time.monotonic()
            backend = get_transcriber(cfg)
            load_s = time.monotonic() - started
        started = time.monotonic()
        text = (backend.transcribe(wav) or "").strip()
        decode_s = time.monotonic() - started
    except Exception as e:
        log.info("wizard transcription failed: %r", e, exc_info=True)
        return Heard(problem=str(e) or e.__class__.__name__), backend
    reported = _reported(backend, DECODE_FIELDS)
    if reported is not None:
        decode_s = reported
    reported_load = _reported(backend, LOAD_FIELDS)
    if reported_load is not None and load_s:
        load_s = reported_load
    return Heard(text=text, load_s=load_s, decode_s=decode_s), backend


# ------------------------------------------------------- the downloads
# Which parts this copy downloads, and the queue that does it in the
# background, are downloads.py's (2026-10-03): the wizard only starts
# the queue, draws its strip and hands what is left to the app.

def _live_vocab(cfg):
    """The vocabulary the wizard's pull writes into — the app's own
    class on the app's own file, built the way main.App builds it, so
    what comes down is on disk when the app starts a moment later."""
    import vocab as vocab_mod
    v = getattr(cfg, "vocab", None)
    return vocab_mod.Vocab(
        paths.VOCAB_FILE, seed_terms=tuple(getattr(v, "terms", ()) or ()),
        max_terms=int(getattr(v, "max_terms", 40)),
        replace_after_hits=int(getattr(v, "replace_after_hits", 2)),
        hebrew_after_hits=int(getattr(v, "hebrew_after_hits", 3)))


def _write_key(field: str) -> str:
    """The dotted settings key a hotkey field is written under — the
    dashboard's NESTED_HOTKEYS, the one table Settings > Keys writes
    through; the field itself when that table cannot be read."""
    try:
        import dashboard
        return dashboard.NESTED_HOTKEYS.get(field, field)
    except Exception:                                      # noqa: BLE001
        return field


def _label_of(field: str) -> str:
    for name, word in KEY_ROWS + SCREEN_KEYS:
        if name == field:
            return WORDS[word]
    for name, label in config_mod.HOTKEY_FIELDS:
        if name == field:
            return label
    return field


def plain_refusal(error: str, key: str) -> str:
    """check_hotkeys' sentence, in the wizard's words: which key is
    taken by what, or why a chord is refused here — read off the error's
    text, never re-derived."""
    text = str(error)
    taken = re.search(r"must differ from (\w+)", text)
    if taken:
        return WORDS["keys.taken"].format(key=_pretty(key), other=_label_of(taken.group(1)))
    if "cannot take modifiers" in text:
        return WORDS["keys.no_chord"]
    for name, _label in config_mod.HOTKEY_FIELDS:
        text = text.replace(name, _label_of(name))
    return text


#: How wide the screen page's folder path may be drawn, in pixels: the
#: card's inside less "Saved in" and the Browse button.
FOLDER_W = INNER - 2 * 18 - 104 - 80


def short_path(path: str, width: int, font=None) -> str:
    """`path` as it fits in `width` pixels: whole when it fits, else the
    drive, an ellipsis and as much of the END as fits — the end is the
    folder the files are in, the part a person is looking for."""
    try:
        import tkinter.font as tkfont
        measure = tkfont.Font(font=font or (ui.UI, 10)).measure
    except Exception:                                      # noqa: BLE001
        return path
    if measure(path) <= width:
        return path
    drive, rest = os.path.splitdrive(path)
    head = (drive + os.sep) if drive else ""
    parts = [part for part in rest.split(os.sep) if part]
    while parts:
        shown = head + "…" + os.sep + os.sep.join(parts)
        if measure(shown) <= width:
            return shown
        parts.pop(0)
    return head + "…"


class Result:
    """What `run()` answers: truthy when the wizard ran to the end and
    wrote `setup.done`; the two side facts main.py acts on."""

    def __init__(self, saved: bool = False, open_desk: bool = False,
                 installed_pack: bool = False, signed_in: bool = False,
                 closed: bool = False):
        self.saved = saved
        self.open_desk = open_desk
        self.installed_pack = installed_pack
        self.signed_in = signed_in
        #: The X on the window: the person left. Nothing starts behind
        #: their back (the owner, 2026-09-19 evening: "I pressed the red
        #: X and the model just started out of nowhere").
        self.closed = closed
        #: The background queue (downloads.Queue) when Start was pressed
        #: with parts still coming: main pumps it on in the running app
        #: (downloads.carry_on). None when everything had landed.
        self.downloads = None

    def __bool__(self) -> bool:
        return self.saved


class Wizard:
    """Eight pages in one window, and a Back that actually goes back.

    Not a chain of modal dialogs: every page here can fail in a way whose
    fix is on the PREVIOUS page ("no, it was the other microphone"), and
    a dialog chain you cannot walk back turns that into starting over.

    `facts` are the hardware probe's (hardware.recorded() when None);
    `offers` replaces downloads.wanted() in a test, `stepper(kind, entry)`
    the steps.Step a download is made from.
    """

    def __init__(self, cfg, path: Path | None = None,
                 marker: Path | None = None, *, facts: dict | None = None,
                 offers: dict | None = None, stepper=None):
        self.cfg = cfg
        self.path = path          # one-file mode (--config); None = layers
        self.marker = MARKER if marker is None else marker
        self.device = cfg.audio.device or default_device()
        self.listener = Listener(cfg.audio.sample_rate)
        self.result = Result()
        self.page = 0
        self._rows: dict[str, tuple] = {}
        self._quiet_since = time.monotonic()
        self._warned = False
        self._busy = False
        self._sample = ""
        self._seconds = 0.0
        self._said_loaded = False
        # "Say one sentence": a recording was made (or the model would not
        # load) — Next then goes on without asking; until then it asks
        # once, inside the page (the owner's Store walk, item 10).
        self._tried = False
        self.ask_card = None
        self._backend = None
        self._closing = False
        self._deferred: queue.Queue = queue.Queue()   # worker threads' hand-backs, drained by the tick
        self._capturing: str | None = None
        self._pending = {"mod": None, "name": None}
        self._key_binds: tuple = ()
        self.caps: dict = {}
        self.rings: dict = {}
        self.meter = None
        self.hint = None
        self.strip = None
        if facts is None:
            try:
                import hardware
                facts = hardware.recorded()
            except Exception:                              # noqa: BLE001
                facts = {}
        self.facts = facts
        # Every part this computer can use, downloading from the first
        # second, in the background, on every copy (downloads.py — the
        # owner, 2026-10-03: no page, no button, no switch). The tick
        # pumps it; Start hands what is left to the app (Result.downloads).
        if offers is None:
            try:
                offers = downloads.wanted(cfg, facts)
            except Exception:                              # noqa: BLE001
                log.warning("setup: could not tell which parts are missing", exc_info=True)
                offers = {}
        self.downloads = downloads.Queue(offers, stepper, on_landed=self._landed)
        self.downloads.start()
        # The extras page shows each switch as it STANDS (D34: the
        # defaults are what the owner runs — keep-awake ships on, the
        # update check ships on, the phone and autostart off) and writes
        # only what the person changed.
        self.extras = {
            "cloud": False, "updates": True, "claude": False,
            "awake": bool(getattr(getattr(cfg, "awake", None), "hold", True)),
            "autostart": bool(getattr(cfg.setup, "autostart", False)),
            "phone": bool(getattr(getattr(cfg, "server", None), "enabled", False)),
        }
        try:
            import privacy
            self.extras["updates"] = bool(privacy.allowed("update_check"))
            self.extras["cloud"] = bool(privacy.allowed("cloud_text"))
        except Exception:                                  # noqa: BLE001
            pass
        # The cloud-keys page's two cards: on where the gate is open AND
        # that key is already saved (a returning copy, a second run).
        self.clouds = {name: bool(self.extras["cloud"]) and keyrow.stored(name)[0]
                       for name in ("groq", "gemini")}
        # Whose hook lines Claude Code's settings.json holds: this copy's
        # (the switch on), another DeskIT copy's (off, with the other's
        # folder on the row and a question before it is taken over — see
        # _claude_ask), or nobody's.
        self._claude_state, self._claude_other = "none", None
        try:
            import notify_hook
            self._claude_state, self._claude_other = notify_hook.hook_state(
                script=str(APP_DIR / "notify_hook.py"))
        except Exception:                                  # noqa: BLE001
            pass
        self.extras["claude"] = self._claude_state == "mine"
        self._extras_shown = dict(self.extras)
        # The last page's sync row (the owner, 2026-09-20: nobody found
        # the gate in Settings — "make it the default, on the last screen,
        # with a line that says what they are ticking and how to turn it
        # off"): drawn ON, recorded on Start only (_save_sync), so a
        # switch nobody has seen yet is never a consent. Kept apart from
        # `extras`, which is written on the extras page's Next as well.
        self.sync_wanted = True
        self._sync_shown = False
        # A PC joining an account that already holds settings (the owner,
        # 2026-09-20: "if he has a user, he signs in, everything comes
        # down and DeskIT opens; the rest of the wizard is for someone
        # new"): the account page asks the server once the session is
        # there, and a yes turns Continue into Open DeskIT, pulls the
        # words and settings, and skips every page but the downloads.
        self._returning = False
        self._returning_state = "idle"     # idle | asking | bringing
        # The account page is a stack of its own (the owner, 2026-09-20:
        # "where is the option to create a user?"): the choice, then
        # Create an account — a name, Google, the whole wizard — or I
        # have an account — Google, and DeskIT opens with everything as
        # it was, nothing more to press. `_account_step` is where the
        # stack stands, `_account_road_taken` which road the sign-in was
        # pressed on, `_auto_open` that the sign-in road's promise is
        # still owed, `_returning_answer` the server's word for this
        # session (None until asked).
        self._account_step = "choice"
        self._account_road_taken: str | None = None
        self._account_required = False
        self._account_signing_out = False   # Not you? in flight: the page draws no session
        self._signout_thread: threading.Thread | None = None
        self._auto_open = False
        self._returning_answer: bool | None = None
        self.account_name = ""
        try:
            import privacy
            self._sync_shown = all(privacy.allowed(k) for k in privacy.SYNC_KINDS)
        except Exception:                                  # noqa: BLE001
            pass

        _lamplight()
        # A PhotoImage belongs to the interpreter that made it: the step
        # windows and the dashboard may have had a Tk of their own in
        # this process, so the cache is emptied on both sides.
        ui.forget_images()
        self.root = tk.Tk()
        self.root.title("DeskIT")
        self.root.configure(bg=ui.BG)
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self._centre()
        try:
            import dashboard
            dashboard._set_window_icon(self.root)
        except Exception:
            pass                      # cosmetic: never a reason not to run
        _caption(self.root)
        # B+'s night behind every page (the owner, 2026-10-24: "leave it so,
        # but do it in the whole wizard" — the installer's sky): one picture
        # under the window, and everything that stands on it wears its crop
        # (tklook.Sky). Cards stay opaque panes on it.
        self.sky = tklook.Sky(self.root, (W, H))

        # The foot is packed FIRST, at the bottom: a page that grows (the
        # microphone help) then clips its own tail rather than pushing
        # Back and Next out of the window.
        self.foot = self.sky.frame(self.root)
        self.foot.pack(side="bottom", fill="x", padx=PAD, pady=(14, PAD))
        self.body = self.sky.frame(self.root)
        self.body.pack(fill="both", expand=True, padx=PAD, pady=(PAD, 0))
        # One primary action per page (the owner's word): the way on is
        # gold on the pages where it IS the action, and quiet where the
        # page has a louder one — Sign in, Download, Record. Two buttons
        # with one job, because a ui.Button's faces are built once.
        self.next_loud = tklook.Button(self.foot, WORDS["next"], self._next, bg=ui.BG,
                                       primary=True, w=150, sky=self.sky)
        self.next_quiet = tklook.Button(self.foot, WORDS["next"], self._next, bg=ui.BG,
                                        w=150, sky=self.sky)
        self._loud = True
        self.next_loud.pack(side="right")
        self.back = tklook.Button(self.foot, WORDS["back"], self._back, bg=ui.BG,
                                  quiet=True, w=96, sky=self.sky)
        self.back.pack(side="right", padx=(0, 10))
        # No Skip on the sentence page any more (his answer, 2026-10-03):
        # Next asks once when nothing was tried, and its question has a
        # "Continue without trying" — two buttons for one job were one
        # too many.
        self.note = self.sky.label(self.foot, text="", fg=ui.DIM,
                                   font=(ui.UI, 9), anchor="w", justify="left",
                                   wraplength=INNER - 270)
        self.note.pack(side="left")

        self._show_page()
        self.root.after(60, self._tick)

    # ---------------------------------------------------------------- frame
    @property
    def next(self) -> ui.Button:
        """The way-on button as it is shown now (the tests read it)."""
        return self.next_loud if self._loud else self.next_quiet

    def _foot(self, loud: bool, label: str | None = None) -> None:
        """Which twin is packed, and what it says."""
        shown, hidden = ((self.next_loud, self.next_quiet) if loud
                         else (self.next_quiet, self.next_loud))
        if loud != self._loud:
            hidden.pack_forget()
            shown.pack(side="right", before=self.back)
            self._loud = loud
        for twin in (self.next_loud, self.next_quiet):
            twin.configure_text(label or WORDS["next"])

    def _centre(self) -> None:
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{W}x{H}+{(sw - W) // 2}+{max(0, (sh - H) // 3)}")

    def _clear(self) -> None:
        self._stop_capture()
        self.meter = None
        self.hint = None
        self.strip = None
        self.stage = None
        self.say = None
        self.ask_card = None
        self.waiting = None
        self.list_holder = None
        self.list_card = None
        self.caps = {}
        self.rings = {}
        for child in self.body.winfo_children():
            child.destroy()
        self._rows = {}

    def _head(self, title: str, sub: str = "") -> None:
        """Every page's top: the mark and the name, the step count, the
        title and one line under it."""
        row = self.sky.frame(self.body)
        row.pack(fill="x")
        mark = _mark_picture(20)
        if mark is not None:
            self.sky.label(row, picture=mark).pack(side="left", padx=(0, 8))
        self.sky.label(row, text=WORDS["eyebrow"], fg=tklook.MUTED,
                       font=(ui.MEDIUM, 9)).pack(side="left")
        shown = [name for name in PAGES if not self._hidden(name)]
        self.sky.label(row, text=WORDS["step"].format(n=shown.index(self.name) + 1,
                                                      total=len(shown)),
                       fg=tklook.MUTED, font=(ui.UI, 9)).pack(side="right")
        self._strip(row)
        self.sky.label(self.body, text=title, fg=ui.FG, font=(ui.DISPLAY, 18),
                       anchor="w").pack(anchor="w", pady=(16, 2))
        if sub:
            self._line(sub, colour=ui.DIM, size=10, pady=(0, 14))

    def _strip(self, row) -> None:
        """The one sign of the background downloads (the owner,
        2026-10-03: "a bar and a short line saying it downloads the app's
        parts — nobody needs to see more"): a few words and a slim bar in
        the middle of a page's top row, kept by the tick (_strip_tick),
        gone once everything has landed. The words open the guide's table
        of what each part is, its size and its licence — the installer's
        "More about these downloads", one click away and never in the way."""
        if not self.downloads.order or self.downloads.done:
            return
        holder = self.sky.frame(row)
        holder.pack(side="left", expand=True)
        label = self.sky.label(holder, text="", fg=tklook.MUTED, font=(ui.UI, 9),
                               cursor="hand2")
        label.pack(side="left", padx=(0, 10))
        label.bind("<Button-1>", lambda _e: self._open(DOWNLOADS_URL))
        # B+: a well round at both ends on the sky, and the switch's
        # lavender-grey for what has come down — the page's one iris thing
        # is its Next
        bar = tklook.TrackBar(holder, self.sky, STRIP_W, STRIP_H)
        bar.pack(side="left", pady=(2, 0))
        fill = bar.create_rectangle(0, 0, 0, STRIP_H, fill=tklook.STRIP_FILL, outline="")
        self.strip = (holder, label, bar, fill)
        self._strip_tick()

    def _strip_tick(self) -> None:
        if self.strip is None:
            return
        holder, label, bar, fill = self.strip
        q = self.downloads
        if q.done:
            holder.destroy()              # everything landed: nothing to say
            self.strip = None
            return
        if q.state == "failed":
            text, colour = WORDS["strip.failed"], ui.AMBER
        elif q.offline:
            text, colour = WORDS["strip.offline"], ui.AMBER
        else:
            text, colour = WORDS["strip.running"], tklook.MUTED
        if label.cget("text") != text or label.cget("fg") != colour:
            label.configure(text=text, fg=colour)
        bar.coords(fill, 0, 0, int(STRIP_W * q.fraction), STRIP_H)

    def _para(self, text: str, *, pt: int, colour: str, lines: int = 4,
              pady=(0, 0), parent=None, bg: str | None = None) -> tk.Label:
        """A Hebrew paragraph, drawn by Windows rather than by Tk — the
        person's own sentence on the "say" page.

        Tk hands a string to ExtTextOutW with an LTR base direction and no
        way to say otherwise: Hebrew words come out shaped correctly but
        the RUNS of a mixed line are laid out backwards, and wraplength
        measures the wrong edge, so a long sentence loses its left-hand
        words. ui.draw_text is the DrawTextW + DT_RTLREADING path this
        repo already proved glyph by glyph — the same one the ask card and
        the hint card use.

        The PhotoImage is kept on the widget: Tk drops an image the moment
        nothing references it, and the label then goes blank.
        """
        parent = parent or self.body
        bg = bg or ui.BG
        photo, _h, _n = ui.draw_text(text, pt=pt, width=INNER - 40,
                                     max_lines=lines, colour=colour,
                                     bg=bg, rtl=True)
        label = tk.Label(parent, image=photo, bg=bg, anchor="e")
        label.photo = photo
        label.pack(fill="x", pady=pady)
        return label

    def _line(self, text: str, *, colour: str | None = None, pady=(0, 0),
              parent=None, size: int = 10, bg: str | None = None,
              width: int | None = None, anchor: str = "w") -> tk.Label:
        """One English line or short paragraph, left-aligned."""
        if bg is None:
            # on the ground, which is the sky: a Label as wide as its words
            label = self.sky.label(parent or self.body, text=text,
                                   fg=colour or ui.DIM, font=(ui.UI, size), anchor=anchor,
                                   justify="left" if anchor == "w" else "center",
                                   wraplength=width or INNER)
            label.pack(anchor=anchor, pady=pady)
            return label
        label = tk.Label(parent or self.body, text=text, bg=bg,
                         fg=colour or ui.DIM, font=(ui.UI, size), anchor=anchor,
                         justify="left" if anchor == "w" else "center",
                         wraplength=width or INNER)
        label.pack(fill="x", pady=pady)
        return label

    def _link(self, text: str, url: str, parent=None, bg: str | None = None) -> tk.Label:
        if bg is None:
            label = self.sky.label(parent or self.body, text=text, fg=ui.ACCENT_TEXT,
                                   font=(ui.UI, 9, "underline"), cursor="hand2",
                                   anchor="w")
            label.bind("<Button-1>", lambda _e, u=url: self._open(u))
            return label
        label = tk.Label(parent or self.body, text=text, bg=bg,
                         fg=ui.ACCENT_TEXT, font=(ui.UI, 9, "underline"),
                         cursor="hand2", anchor="w")
        label.bind("<Button-1>", lambda _e, u=url: self._open(u))
        return label

    @staticmethod
    def _open(url: str) -> None:
        import webbrowser
        try:
            webbrowser.open(url)
        except Exception:                                  # noqa: BLE001
            log.info("could not open %s", url)

    def _card(self, parent=None, pad: int = 18) -> ui.Card:
        """A lifted face to put a page's rows on; `_fit` sizes it to
        them once they are packed."""
        parent = parent or self.body
        card = tklook.Card(parent, INNER, 2 * pad + 1, bg=ui.BG, pad=pad,
                           sky=self.sky if isinstance(parent, tklook.SkyFrame) else None)
        card.pad = pad
        return card

    @staticmethod
    def _fit(card: ui.Card) -> None:
        card.body.update_idletasks()
        card.resize(card.body.winfo_reqheight() + 2 * card.pad)

    def _switch_row(self, label: str, help_: str, value: bool, command,
                    parent=None, bg: str | None = None, last: bool = False,
                    help_fg: str | None = None, name: str | None = None) -> ui.Switch:
        """A switch, its label and one help line — the Settings page's
        row shape, on whatever face it is put on. `help_fg` colours the
        line when it is a warning rather than help (the Claude row while
        another copy holds the door), and `name` keeps the line in
        `self.help_lines` for a row whose words change under it."""
        parent = parent or self.body
        bg = bg or ui.BG
        row = tk.Frame(parent, bg=bg)
        row.pack(fill="x", pady=(0, 0 if last else 8))
        switch = tklook.Switch(row, value, command, bg=bg)
        switch.pack(side="left", padx=(0, 14), pady=(2, 0))
        words = tk.Frame(row, bg=bg)
        words.pack(side="left", fill="x", expand=True)
        tk.Label(words, text=label, bg=bg, fg=ui.FG, font=(ui.UI, 10),
                 anchor="w").pack(fill="x")
        line = tk.Label(words, text=help_, bg=bg, fg=help_fg or ui.DIM, font=(ui.UI, 8),
                        anchor="w", justify="left", wraplength=INNER - 110)
        line.pack(fill="x")
        if name:
            self.help_lines[name] = line
        return switch

    # ---------------------------------------------------------------- pages
    @property
    def name(self) -> str:
        return PAGES[self.page]

    def _show_page(self) -> None:
        self._clear()
        self.note.configure(text="", fg=ui.DIM)
        for twin in (self.next_loud, self.next_quiet):
            twin.enable(True)
        self._foot(True, WORDS["finish"] if self.name == "done" else WORDS["next"])
        getattr(self, f"_page_{self.name}")()
        self.back.enable(self.page > 0)

    # ---------------------------------------------------------------- welcome
    def _page_welcome(self) -> None:
        """The mark, the name, three sentences, two quiet links — the
        installer's side picture continued: dark tile, DeskIT, a gold
        rule. The downloads' strip (_strip) has a top row of its own
        here — this page has no head row — and the space it takes comes
        out of the mark's margin, so the page does not move."""
        top = self.sky.frame(self.body)
        top.pack(fill="x")
        self._strip(top)
        top.update_idletasks()
        room = (H - PAD - (self.foot.winfo_reqheight() + 14 + PAD)
                - top.winfo_reqheight() - 4)
        self.stage = self._welcome_stage(22 if self.strip is None else 12, room)
        self.stage.pack()

    def _welcome_stage(self, gap: int, room: int = 0) -> tk.Canvas:
        """The welcome page as ONE canvas on the sky: the installer's first
        page continued — the mark, the name, a fading rule, three
        sentences, two quiet links. The words are canvas text, so they sit
        on the sky's own pixels; the mark and the rule are drawn into the
        stage's crop of it (_Stage)."""
        import tkinter.font as tkfont

        fonts = {"title": (ui.DISPLAY, 22), "line": (ui.UI, 12),
                 "small": (ui.UI, 10), "link": (ui.UI, 9, "underline"),
                 "dot": (ui.UI, 9)}

        def line_h(font) -> int:
            return tkfont.Font(root=self.root, font=font).metrics("linespace")

        width, mark = INNER, 84
        y_mark = gap + 6
        y_title = y_mark + mark + 18
        y_rule = y_title + line_h(fonts["title"]) + 10
        y_lines = y_rule + 2 + 22
        step = line_h(fonts["line"]) + 8
        y_small = y_lines + step * len(WORDS["welcome.lines"]) + 14
        y_links = y_small + line_h(fonts["small"]) + 22
        height = max(y_links + line_h(fonts["link"]) + 24, room)
        stage = _Stage(self.body, width, height, mark=_mark_picture(mark),
                       at=((width - mark) // 2, y_mark), rule_y=y_rule)
        mid = width / 2
        stage.create_text(mid, y_title, anchor="n", text=WORDS["welcome.title"],
                          fill=ui.FG, font=fonts["title"])
        for i, sentence in enumerate(WORDS["welcome.lines"]):
            stage.create_text(mid, y_lines + i * step, anchor="n", text=sentence,
                              fill=ui.FG, font=fonts["line"])
        stage.create_text(mid, y_small, anchor="n", text=WORDS["welcome.defaults"],
                          fill=ui.DIM, font=fonts["small"])
        measure = tkfont.Font(root=self.root, font=fonts["link"]).measure
        dot_w = tkfont.Font(root=self.root, font=fonts["dot"]).measure("·") + 20
        left_w, right_w = measure(WORDS["welcome.link"]), measure(WORDS["welcome.privacy"])
        x = mid - (left_w + dot_w + right_w) / 2
        for text, url, w_ in ((WORDS["welcome.link"], GUIDE_PRIVACY_CHECK, left_w),
                              (WORDS["welcome.privacy"], PRIVACY_URL, right_w)):
            item = stage.create_text(x, y_links, anchor="nw", text=text,
                                     fill=ui.ACCENT_TEXT, font=fonts["link"])
            stage.tag_bind(item, "<Button-1>", lambda _e, u=url: self._open(u))
            stage.tag_bind(item, "<Enter>", lambda _e: stage.configure(cursor="hand2"))
            stage.tag_bind(item, "<Leave>", lambda _e: stage.configure(cursor=""))
            if text == WORDS["welcome.link"]:
                stage.create_text(x + w_ + dot_w / 2, y_links, anchor="n", text="·",
                                  fill=ui.FAINT, font=fonts["dot"])
            x += w_ + dot_w
        self.sky.wear(stage)
        return stage

    # ---------------------------------------------------------------- account
    # The account page is a small stack of its own (the owner, 2026-09-20,
    # after walking it on the stranger copy: "Back took me to Welcome — I
    # want the page with sign in / sign up"; and "it must require a
    # name"):
    #
    #     choice ──► create ──► signed
    #            └─► signin ─┘
    #
    # What the outside world does, and this page copies (a short read
    # of the login/sign-up guides, 2026-09-20): one screen that asks
    # new-or-returning with the new person's button as the primary;
    # "Continue with Google" on the sign-up side; a link under each road
    # to the other; Back walks the stack one step at a time before it
    # leaves the page; after the sign-in there is no Back into the
    # sign-in — there is "Not you? Sign out", which is what Back on the
    # signed card does too (this PC only), and the choice again. The
    # name is asked before Google and required (his rule; the guides
    # call it optional — he wants every account to carry one).
    #
    # The steps are drawn by _account_show; _account_back answers the
    # wizard's Back; the sign-in thread's outcome lands in _account_poll
    # from _tick; the server's "does the account hold settings" answer
    # lands in _returning_known.
    ACCOUNT_STEPS = ("choice", "create", "signin", "signed", "link")

    def _page_account(self) -> None:
        """Sign in (chapter 9 screen 16, the owner's rule of 2026-09-18):
        the one page with no way past — Next stays off until a session
        exists — on a copy whose sb.py names a project. A copy already
        signed in opens on the signed card; a copy without a project
        says so and lets Next through."""
        self._head(WORDS["account.title"], WORDS["account.sub"])
        if getattr(self, "_account_state", "idle") == "waiting":
            # the page drawn again while Google's page is open (Back and
            # Next, a road switch): the same as Start again, or the old
            # listener would sign in under the name the field had then
            try:
                import sb
                sb.stop_sign_in()
            except Exception:                              # noqa: BLE001
                pass
            self._signin_attempt = getattr(self, "_signin_attempt", 0) + 1
        self._account_state = "idle"
        self._link_state = getattr(self, "_link_state", "idle")
        try:
            import sb
            configured = sb.configured()
            signed = sb.user() if configured and not self._account_signing_out else None
            self._account_required = bool(sb.REQUIRED)
        except Exception:                                  # noqa: BLE001
            configured, signed, self._account_required = False, None, False
        if not configured:
            self._line(WORDS["account.none"], colour=ui.DIM, size=10)
            return
        self.account_holder = self.sky.frame(self.body)
        self.account_holder.pack(fill="x")
        if signed:
            self._account_show("signed", who=signed)
        elif self._account_step in ("create", "signin"):
            self._account_show(self._account_step)
        else:
            self._account_show("choice")

    def _account_show(self, step: str, who: dict | None = None) -> None:
        """Draw one step of the stack on the page's holder."""
        assert step in self.ACCOUNT_STEPS, step
        for child in self.account_holder.winfo_children():
            child.destroy()
        self._account_step = step
        self.signin = None
        self.name_box = None
        self.roads = {}
        if step == "choice":
            self._account_choice()
        elif step == "create":
            self._account_road(creating=True)
        elif step == "signin":
            self._account_road(creating=False)
        elif step == "link":
            self._account_link()
        else:
            self._account_signed(who or {})

    def _account_back(self) -> bool:
        """The wizard's Back on this page: a road goes back to the
        choice; the signed card is "not you" — the session goes (this
        PC only, the other PCs stay signed in), the choice is drawn
        again; the choice itself lets the wizard go to Welcome (False)."""
        step = getattr(self, "_account_step", "choice")
        if step in ("create", "signin"):
            self._account_show("choice")
            return True
        if step == "link":
            # back to the signed card; the request stays open on the
            # server and the Account card carries on with it
            self._link_state = "idle"
            self._link_cancel()
            try:
                import sb
                who = sb.user() or {}
            except Exception:                              # noqa: BLE001
                who = {}
            self._account_show("signed", who=who)
            return True
        if step == "signed":
            self._account_sign_out()
            return True
        return False

    def _account_sign_out(self) -> None:
        """Not you? — the session dropped on this PC (sb.sign_out with
        everywhere=False: the person's other PCs keep theirs), the
        returning answer forgotten, the choice again. The server call
        runs on a thread; the page draws the choice at once and reads
        no session until the thread is done (a road's sign-in pressed
        meanwhile waits for it, in its own thread)."""
        self._returning = False
        self._returning_answer = None
        self._auto_open = False
        self.result.signed_in = False
        self._account_signing_out = True

        def work() -> None:
            try:
                import sb
                sb.sign_out(everywhere=False)
            except Exception as e:                         # noqa: BLE001
                log.info("setup: the sign-out did not finish cleanly (%s)", e)
            self._later(self._account_signed_out)
        self._signout_thread = threading.Thread(target=work, daemon=True,
                                                name="wizard-signout")
        self._signout_thread.start()
        self._account_step = "choice"
        # drawn again whole: the step count in the head comes back to
        # "of 8" once _returning is off
        self._show_page()
        self.note.configure(text=WORDS["account.signed_out"], fg=ui.DIM)

    def _account_signed_out(self) -> None:
        self._account_signing_out = False

    def _account_choice(self) -> None:
        """Two cards, one question each — New to DeskIT? / Used DeskIT
        before? — a line under it saying what the road does, and its
        button; the new person's is the primary. The way on is shut
        while sb.REQUIRED says no account, no dictation."""
        for road, title, line, button in (
                ("create", "account.new.title", "account.new.line", "account.new.button"),
                ("signin", "account.have.title", "account.have.line", "account.have.button")):
            card = self._card(self.account_holder, pad=20)
            card.pack(fill="x", pady=(0, 12))
            f, bg = card.body, ui.CARD
            self._line(WORDS[title], parent=f, bg=bg, colour=ui.FG, size=12,
                       width=INNER - 40, pady=(0, 4))
            self._line(WORDS[line], parent=f, bg=bg, colour=ui.DIM, size=10,
                       width=INNER - 40, pady=(0, 16))
            self.roads[road] = tklook.Button(f, WORDS[button],
                                         lambda r=road: self._account_show(r),
                                         bg=bg, primary=(road == "create"), w=210, h=44)
            self.roads[road].pack(anchor="w")
            self._fit(card)
        self._foot(False)
        self.next.enable(not self._account_required)

    def _account_road(self, creating: bool) -> None:
        """One road's card. Create an account: the name (required —
        [Continue with Google] wakes when it is typed), what the account
        is for, what is stored and never stored. I have an account: one
        line on what the sign-in brings, what is stored, [Sign in with
        Google]. Under either, the link to the other road. The way on
        stays shut while sb.REQUIRED says no account, no dictation."""
        card = self._card(self.account_holder, pad=20)
        card.pack(fill="x")
        f, bg = card.body, ui.CARD
        self._line(WORDS["account.create.title" if creating else "account.signin.title"],
                   parent=f, bg=bg, colour=ui.FG, size=12, width=INNER - 40, pady=(0, 10))
        if creating:
            row = tk.Frame(f, bg=bg)
            row.pack(fill="x", pady=(0, 4))
            tk.Label(row, text=WORDS["account.name.label"], bg=bg, fg=ui.FG,
                     font=(ui.UI, 10), anchor="w", width=10).pack(side="left")
            self.name_box = tklook.Field(row, self.account_name, w=INNER - 40 - 100, h=34,
                                     bg=bg, justify="left", pt=10)
            self.name_box.pack(side="left")
            self._line(WORDS["account.name.help"], parent=f, bg=bg, colour=ui.DIM,
                       size=9, width=INNER - 40, pady=(0, 14))
            for sentence in WORDS["account.for"]:
                self._line(sentence, parent=f, bg=bg, colour=ui.FG, size=11,
                           width=INNER - 40, pady=(0, 4))
        else:
            self._line(WORDS["account.signin.line"], parent=f, bg=bg, colour=ui.FG,
                       size=11, width=INNER - 40, pady=(0, 4))
        self._line(WORDS["account.stored" if creating else "account.stored.signin"],
                   parent=f, bg=bg, colour=ui.DIM, size=9, width=INNER - 40, pady=(14, 6))
        self._line(WORDS["account.never" if creating else "account.never.signin"],
                   parent=f, bg=bg, colour=ui.DIM, size=9, width=INNER - 40, pady=(0, 18))
        row = tk.Frame(f, bg=bg)
        row.pack(fill="x")
        self.signin = tklook.Button(row, WORDS["account.create.button" if creating
                                           else "account.button"],
                                self._sign_in, bg=bg, primary=True, w=210, h=44)
        self.signin.pack(side="left")
        self._link(WORDS["welcome.privacy"], PRIVACY_URL, parent=row, bg=bg
                   ).pack(side="right", padx=(14, 0))
        self._link(WORDS["account.terms"], f"{paths.PAGES_URL}/terms", parent=row,
                   bg=bg).pack(side="right")
        self.account_line = self._line("", parent=f, bg=bg, colour=ui.DIM,
                                       size=9, width=INNER - 40, pady=(12, 0))
        # the way back while Google's page is open (the owner's clean week,
        # 2026-11-29: he closed it and came back); packed only while waiting
        self.restart_link = tk.Label(f, text=WORDS["account.restart"], bg=bg,
                                     fg=ui.ACCENT_TEXT, font=(ui.UI, 9, "underline"),
                                     cursor="hand2", anchor="w")
        self.restart_link.bind("<Button-1>", lambda _e: self._restart_sign_in())
        self.account_card = card
        self._fit(card)
        other = self.sky.label(self.account_holder,
                               text=WORDS["account.other.have" if creating else "account.other.new"],
                               fg=ui.ACCENT_TEXT, font=(ui.UI, 9, "underline"),
                               cursor="hand2", anchor="w")
        other.bind("<Button-1>", lambda _e, s=("signin" if creating else "create"):
                   self._account_show(s))
        other.pack(anchor="w", pady=(10, 0))
        self.other_road = other
        self._foot(False)
        self.next.enable(not self._account_required)
        if creating:
            self.name_box.bind_entry("<KeyRelease>", lambda _e: self._name_typed())
            self.name_box.bind_entry("<Return>", lambda _e: self._sign_in())
            self.name_box.entry.focus_set()
            self._name_typed()
        if getattr(self, "_account_state", "idle") == "waiting":
            self._signin_waiting(True)     # a road switched while Google's page is open

    def _signin_waiting(self, on: bool) -> None:
        """While Google's page is open the name on screen is the name kept:
        the field is read-only from the press until the sign-in ends or Start
        again (the owner, 2026-11-29: a name changed while Google's page was
        open was silently dropped and the first one kept), and Start again is
        shown under the card. The Field's readonlybackground is its well, so
        only the name dims while it is held."""
        box = getattr(self, "name_box", None)
        if box is not None and box.winfo_exists():
            if on and str(box.entry.cget("state")) != "readonly":
                box.held_fg = box.entry.cget("fg")
                box.entry.configure(state="readonly", fg=ui.DIM)
            elif not on and str(box.entry.cget("state")) == "readonly":
                box.entry.configure(state="normal", fg=getattr(box, "held_fg", ui.FG))
        if on:
            # a card rebuilt mid-wait (a road switch) says so as well
            if self.signin is not None and self.signin.winfo_exists():
                self.signin.enable(False)
            line = getattr(self, "account_line", None)
            if line is not None and line.winfo_exists():
                line.configure(text=WORDS["account.waiting"], fg=ui.DIM)
        link = getattr(self, "restart_link", None)
        if link is None or not link.winfo_exists():
            return
        if on and not link.winfo_manager():
            link.pack(anchor="w", pady=(4, 0))
        elif not on and link.winfo_manager():
            link.pack_forget()
        card = getattr(self, "account_card", None)
        if card is not None and card.winfo_exists():
            self._fit(card)

    def _restart_sign_in(self) -> None:
        """Start again: the waiting sign-in stops (sb.stop_sign_in), its late
        answer is left behind (the attempt number moves on), and the card is
        as it was before the press."""
        if getattr(self, "_account_state", "idle") != "waiting":
            return
        import sb
        sb.stop_sign_in()
        self._signin_attempt = getattr(self, "_signin_attempt", 0) + 1
        self._account_state = "idle"
        self._account_result = None
        self._signin_waiting(False)
        if self.account_line.winfo_exists():
            self.account_line.configure(text=WORDS["account.restarted"], fg=ui.DIM)
        if self.signin is not None:
            self.signin.enable(True)
        self._name_typed()

    def _name_typed(self) -> None:
        """The name is required: the Google button follows the field."""
        box = getattr(self, "name_box", None)
        if box is None or not box.winfo_exists() or self.signin is None:
            return
        if getattr(self, "_account_state", "idle") == "waiting":
            return
        self.signin.enable(bool(box.entry.get().strip()))

    def _account_signed(self, who: dict) -> None:
        """Signed in: the card becomes a check mark, the name and e-mail
        and one line; "Not you? Sign out" under it; the way on is the
        primary again and says Continue — or Open DeskIT, with the
        welcome-back line, once the server said the account holds
        settings."""
        card = self._card(self.account_holder, pad=20)
        card.pack(fill="x")
        f, bg = card.body, ui.CARD
        row = tk.Frame(f, bg=bg)
        row.pack(fill="x")
        tk.Label(row, text=ui.ICON["check"], bg=bg, fg=ui.GREEN,
                 font=(ui.ICONS, 16)).pack(side="left", padx=(0, 14))
        words = tk.Frame(row, bg=bg)
        words.pack(side="left", fill="x", expand=True)
        if who.get("email") and who.get("name"):
            said = WORDS["account.signed.named"].format(name=who["name"], email=who["email"])
        elif who.get("email"):
            said = WORDS["account.signed"].format(email=who["email"])
        else:
            said = WORDS["account.anonymous"]
        self.account_line = self._line(said, parent=words, bg=bg, colour=ui.FG, size=12,
                                       width=INNER - 90)
        if self._returning:
            note = WORDS["account.returning"]
        elif self._account_road_taken == "signin" and self._returning_answer is False:
            # I have an account — but the account holds nothing yet: the
            # ordinary wizard, said plainly
            note = WORDS["account.fresh"]
        else:
            note = WORDS["account.remembered"]
        self.account_note = self._line(note, parent=words, bg=bg,
                                       colour=ui.FG if note != WORDS["account.remembered"] else ui.DIM,
                                       size=9, width=INNER - 90, pady=(4, 0))
        self.account_card = card
        self._fit(card)
        other = self.sky.label(self.account_holder, text=WORDS["account.not_you"],
                               fg=ui.ACCENT_TEXT, font=(ui.UI, 9, "underline"),
                               cursor="hand2", anchor="w")
        other.bind("<Button-1>", lambda _e: self._account_sign_out())
        other.pack(anchor="w", pady=(10, 0))
        self.other_road = other
        self._foot(True, WORDS["account.open" if self._returning else "account.continue"])
        self.next.enable(True)
        self._ask_returning()

    def _ask_returning(self) -> None:
        """Signed in: does the account already hold settings? Asked on a
        thread, answered through the queue; the page stays usable and a
        road problem is simply the ordinary wizard."""
        if self._returning or self._returning_state != "idle":
            return
        if self._returning_answer is not None:
            return                    # asked already for this session
        self._returning_state = "asking"

        def work() -> None:
            try:
                import sb
                yes = bool(sb.has_synced_settings())
            except Exception:                              # noqa: BLE001
                yes = False
            self._later(lambda: self._returning_known(yes))
        threading.Thread(target=work, daemon=True, name="wizard-returning").start()

    def _returning_known(self, yes: bool) -> None:
        self._returning_state = "idle"
        self._returning_answer = yes
        if self.name != "account" or self._account_step != "signed":
            return
        if not yes:
            note = getattr(self, "account_note", None)
            if self._account_road_taken == "signin" and note is not None and note.winfo_exists():
                note.configure(text=WORDS["account.fresh"], fg=ui.FG)
                self._fit(self.account_card)
            return
        self._returning = True
        # drawn again whole: the card's line, the button, and the step
        # count in the head ("of 2" now, the pages behind it gone)
        self._show_page()
        if self._auto_open:
            # I have an account, signed in, and the account holds
            # settings: the card promised DeskIT opens — nothing to press
            self._auto_open = False
            self._returning_go()

    def _returning_go(self) -> None:
        """[Open DeskIT] on the account page of a returning person: the
        sync consent is recorded (this card said what is stored, the
        line said what comes along), the words and settings are pulled
        now, then straight to Start's work — the app and the desk; any
        part this PC still lacks goes on downloading in the app."""
        if self._returning_state == "bringing":
            return
        self._returning_state = "bringing"
        for twin in (self.next_loud, self.next_quiet):
            twin.enable(False)
        note = getattr(self, "account_note", None)
        if note is not None and note.winfo_exists():
            note.configure(text=WORDS["account.bringing"], fg=ui.DIM)
        try:
            import consent_card as cc
            import privacy
            for kind in privacy.SYNC_KINDS:
                if not privacy.allowed(kind):
                    privacy.grant(kind, cc.card_for(kind)["text_version"])
            self.sync_wanted = True
            self._sync_shown = True
        except Exception as e:                             # noqa: BLE001
            log.warning("the wizard could not record the sync consent: %s", e)

        def work() -> None:
            lock = {}
            try:
                import sb
                # the app's own Vocab on the app's own file: without it
                # the pull skipped the words, and the desk opened with
                # none until the worker's first sync 30 s later (his
                # installed-copy walk, 2026-09-20: "again it did not
                # sync — I had to press Sync now")
                out = sb.sync_now(vocab=_live_vocab(self.cfg), reason="wizard")
                ok = bool(out) and not any(str(v).startswith("error") for v in out.values())
                lock = sb.lock_status()
            except Exception as e:                         # noqa: BLE001
                log.info("setup: the first sync did not run (%s)", e)
                ok = False
            self._later(lambda: self._returning_brought(ok, lock))
        threading.Thread(target=work, daemon=True, name="wizard-first-sync").start()

    def _returning_brought(self, ok: bool, lock: dict | None = None) -> None:
        self._returning_state = "idle"
        if self.name != "account":
            return
        if not ok:
            note = getattr(self, "account_note", None)
            if note is not None and note.winfo_exists():
                note.configure(text=WORDS["account.bring_failed"], fg=ui.AMBER)
        if (lock or {}).get("state") == "waiting":
            # the account's key is on another PC (the lock, 2026-09-21):
            # the settings came; the learned words (sealed since
            # migration 0010), what was said and the cloud keys wait for
            # that PC's approval — asked for here, now,
            # with the way to do it later
            self._link_open()
            return
        self._open_desk()           # the parts this PC lacks keep downloading in the app

    # ------------------------------------------------------- the link step
    # The account lock (2026-09-21, what Apple's "approve from another
    # device" and Bitwarden's log-in-with-device do): this PC asked to
    # join and shows a ten-character code made from its own key; the
    # other PC's card works the same code out from that key and the
    # person presses Approve there. This page waits
    # (sb.poll_lock every LINK_POLL_S), offers the recovery key for the
    # day no other device is at hand, and Later for now — the desk's Account
    # card carries the request on. Same code is this page's own press: until
    # it, nothing handed over is opened (sb.same_code), so a dishonest server
    # cannot answer the request by itself.
    LINK_POLL_S = 3.0
    #: ...and past the life of the first request: a person who walked away
    #: from this page is not worth four requests every three seconds.
    LINK_IDLE_S = 60.0

    def _link_open(self) -> None:
        self._link_state = "waiting"
        self._link_since = time.monotonic()
        self._account_show("link")
        self._link_poll_later()

    def _link_wait(self) -> float:
        import sb
        waited = time.monotonic() - getattr(self, "_link_since", time.monotonic())
        return self.LINK_POLL_S if waited < sb.PAIRING_TTL_S else self.LINK_IDLE_S

    def _account_link(self) -> None:
        import sb
        lock = sb.lock_status()
        card = self._card(self.account_holder, pad=20)
        card.pack(fill="x")
        f, bg = card.body, ui.CARD
        self._line(WORDS["account.link.title"], parent=f, bg=bg, colour=ui.FG, size=12,
                   width=INNER - 40, pady=(0, 10))
        self._line(WORDS["account.link.line"], parent=f, bg=bg, colour=ui.FG, size=10,
                   width=INNER - 40, pady=(0, 12))
        self.link_code = tk.Label(f, text=lock.get("code") or "…", bg=bg, fg=ui.FG,
                                  font=(ui.MEDIUM, 26), anchor="w")
        self.link_code.pack(fill="x", pady=(0, 6))
        self.same_button = tklook.Button(f, WORDS["account.link.same"], self._link_same, bg=bg,
                                         primary=True, w=132, h=34)
        self.same_button.pack(anchor="w", pady=(0, 8))
        self.link_line = self._line(WORDS["account.link.waiting"], parent=f, bg=bg,
                                    colour=ui.DIM, size=9, width=INNER - 40, pady=(0, 16))
        self._line(WORDS["account.link.recovery"], parent=f, bg=bg, colour=ui.FG, size=10,
                   width=INNER - 40, pady=(0, 6))
        row = tk.Frame(f, bg=bg)
        row.pack(fill="x", pady=(0, 4))
        self.recovery_box = tklook.Field(row, w=INNER - 40 - 110, h=34, bg=bg, justify="left", pt=10)
        self.recovery_box.pack(side="left")
        self.recovery_button = tklook.Button(row, WORDS["account.link.recovery.button"],
                                         self._link_recover, bg=bg, primary=False, w=96, h=34)
        self.recovery_button.pack(side="left", padx=(10, 0))
        self._line(WORDS["account.link.recovery.help"], parent=f, bg=bg, colour=ui.DIM,
                   size=9, width=INNER - 40, pady=(0, 14))
        self._line(WORDS["account.link.later.line"], parent=f, bg=bg, colour=ui.DIM,
                   size=9, width=INNER - 40, pady=(0, 0))
        self.account_card = card
        self._fit(card)
        self.recovery_box.bind_entry("<Return>", lambda _e: self._link_recover())
        self._foot(False, WORDS["account.link.later"])
        self.next.enable(True)

    def _link_cancel(self) -> None:
        """The pending poll, if any, cancelled — Back, Later, the desk
        opening, the window closing: none may fire it into a destroyed
        window."""
        if getattr(self, "_link_after", None) is not None:
            try:
                self.root.after_cancel(self._link_after)
            except Exception:                              # noqa: BLE001
                pass
            self._link_after = None

    def _link_poll_later(self) -> None:
        self._link_cancel()
        if self._closing or getattr(self, "_link_state", "idle") != "waiting":
            return
        self._link_after = self.root.after(int(self._link_wait() * 1000), self._link_poll)

    def _link_poll(self) -> None:
        self._link_after = None
        if getattr(self, "_link_state", "idle") != "waiting" or self.name != "account" \
                or self._account_step != "link":
            return

        def work() -> None:
            try:
                import sb
                lock = sb.poll_lock()
            except Exception as e:                         # noqa: BLE001
                lock = {"state": "", "error": str(e)}
            self._later(lambda: self._link_polled(lock))
        threading.Thread(target=work, daemon=True, name="wizard-link-poll").start()

    def _link_polled(self, lock: dict) -> None:
        if getattr(self, "_link_state", "idle") != "waiting" or self._account_step != "link":
            return
        code = getattr(self, "link_code", None)
        if code is not None and code.winfo_exists() and lock.get("code"):
            code.configure(text=lock["code"])
        if lock.get("state") == "have":
            self._link_done(approved=True)
            return
        same = bool(lock.get("same"))
        button = getattr(self, "same_button", None)
        if button is not None and button.winfo_exists():
            button.enable(not same)      # a request made afresh asks again
        line = getattr(self, "link_line", None)
        if line is not None and line.winfo_exists():
            if lock.get("error"):
                line.configure(text=WORDS["account.link.failed"].format(why=lock["error"])[:160], fg=ui.AMBER)
            else:
                line.configure(text=WORDS["account.link.same.done" if same else "account.link.waiting"],
                               fg=ui.DIM)
        self._link_poll_later()

    def _link_same(self) -> None:
        """[Same code]: the code this page shows is the one on the other
        device. No request and no wait in it; what was handed over is
        taken at the next poll, before or after the Approve."""
        import sb
        self._link_since = time.monotonic()      # somebody is here
        try:
            sb.same_code(self.link_code.cget("text"))
        except Exception as e:                             # noqa: BLE001
            self.link_line.configure(text=WORDS["account.link.failed"].format(why=e)[:160], fg=ui.AMBER)
            return
        self.same_button.enable(False)
        self.link_line.configure(text=WORDS["account.link.same.done"], fg=ui.DIM)

    def _link_recover(self) -> None:
        """[Open] beside the recovery key: sb.recover on a thread (half
        a second of scrypt and two requests); the outcome on the line."""
        box = getattr(self, "recovery_box", None)
        typed = box.entry.get().strip() if box is not None and box.winfo_exists() else ""
        if not typed or getattr(self, "_link_state", "idle") == "recovering":
            return
        self._link_state = "recovering"
        self.recovery_button.enable(False)
        self.link_line.configure(text=WORDS["account.link.waiting"], fg=ui.DIM)

        def work() -> None:
            try:
                import sb
                sb.recover(typed)
                self._later(lambda: self._link_done(approved=True))
            except Exception as e:                         # noqa: BLE001
                why = str(e)
                self._later(lambda: self._link_refused(why))
        threading.Thread(target=work, daemon=True, name="wizard-recover").start()

    def _link_refused(self, why: str) -> None:
        if self._account_step != "link":
            return
        self._link_state = "waiting"
        self.recovery_button.enable(True)
        self.link_line.configure(text=WORDS["account.link.failed"].format(why=why)[:160], fg=ui.RED)
        self._link_poll_later()

    def _link_done(self, approved: bool) -> None:
        """Approved, recovered, or Later: on to the desk the way the
        returning road promised."""
        self._link_state = "idle"
        self._link_cancel()
        if approved:
            line = getattr(self, "link_line", None)
            if line is not None and line.winfo_exists():
                line.configure(text=WORDS["account.link.approved"], fg=ui.GREEN)
            box = getattr(self, "recovery_box", None)
            if box is not None and box.winfo_exists():
                box.set("")
        if self.name != "account":
            return
        self._open_desk()           # the parts this PC lacks keep downloading in the app

    def _sign_in(self) -> None:
        """[Continue with Google] / [Sign in with Google]: the consent
        rows first (this card IS the consent), then the browser; the
        outcome is polled by _tick on the Tk thread. Idempotent while
        one is waiting; on the create road the name must be there."""
        if self._account_state == "waiting" or self.signin is None:
            return
        import privacy
        import sb
        box = getattr(self, "name_box", None)
        name = box.entry.get().strip() if box is not None and box.winfo_exists() else ""
        if self._account_step == "create" and not name:
            self._name_typed()
            return
        try:
            privacy.sign_in_grants()      # the account, and the sync it promises
        except Exception as e:                             # noqa: BLE001
            self.account_line.configure(text=WORDS["account.failed"].format(why=e), fg=ui.RED)
            return
        self._account_state = "waiting"
        self._account_road_taken = self._account_step
        self._account_result: dict | None = None
        self.account_name = name[:sb.NAME_MAX]
        self.account_line.configure(text=WORDS["account.waiting"], fg=ui.DIM)
        self.signin.enable(False)
        self._signin_attempt = attempt = getattr(self, "_signin_attempt", 0) + 1
        kept = self.account_name           # what the locked field says, kept as said
        self._signin_waiting(True)

        def work() -> None:
            try:
                gone = self._signout_thread
                if gone is not None and gone.is_alive():
                    gone.join(15)         # Not you? still revoking: after it
                if attempt != self._signin_attempt:
                    return                # Start again while it waited: no browser
                who = sb.sign_in_google()
                if attempt != self._signin_attempt:
                    return                # Start again left this one behind
                if kept:
                    # the name is a courtesy: a refusal is logged, the
                    # sign-in stands
                    try:
                        who["name"] = sb.set_name(kept) or who.get("name", "")
                    except Exception as e:                 # noqa: BLE001
                        log.info("setup: the name was not kept (%s)", e)
                if attempt == self._signin_attempt:
                    self._account_result = {"who": who, "attempt": attempt}
            except Exception as e:                         # noqa: BLE001
                if attempt == self._signin_attempt:
                    self._account_result = {"error": str(e), "attempt": attempt}
        threading.Thread(target=work, daemon=True, name="wizard-signin").start()

    def _account_poll(self) -> None:
        """Called from _tick while the account page is up."""
        if getattr(self, "_account_state", "idle") != "waiting":
            return
        result = getattr(self, "_account_result", None)
        if result is None:
            return
        if result.get("attempt") != getattr(self, "_signin_attempt", 0):
            if self._account_result is result:
                self._account_result = None  # an attempt Start again left behind
            return
        self._account_state = "idle"
        self._signin_waiting(False)
        if result.get("who"):
            self.result.signed_in = True
            # the sign-in road owes its promise once the server answers
            self._auto_open = self._account_road_taken == "signin"
            self._returning_answer = None
            if self.name == "account":
                self._account_show("signed", who=result["who"])
            self._came_back(result["who"])
        elif self.name == "account" and self._account_step in ("create", "signin"):
            self.account_line.configure(
                text=WORDS["account.failed"].format(why=result.get("error", "?"))[:160],
                fg=ui.RED)
            self.signin.enable(True)
            self._name_typed()

    def _came_back(self, who: dict) -> None:
        """The browser had the foreground; foreground.py (lane E) brings
        the wizard back and shows the signed-in card. Optional: a copy
        without the module still signs in."""
        try:
            import foreground
        except ImportError:
            return
        try:
            foreground.bring_back()
            foreground.signed_in_card(who.get("email") or "")
        except Exception:                                  # noqa: BLE001
            log.debug("foreground after the sign-in", exc_info=True)

    # ------------------------------------------------------------ microphone
    def _page_mic(self) -> None:
        self._head(WORDS["mic.title"], WORDS["mic.sub"])
        listing = _devices()
        if not listing:
            self._line(WORDS["mic.none"], colour=ui.RED, size=11)
            return
        rows = one_per_device(listing, self.device)
        default_key = default_device(listing, rows)
        # Every device, not the first few: a silent cap here is somebody
        # whose microphone is ninth concluding it is not supported.
        self.list_rows = len(rows)
        # the list on a pane (B+: rows in a card), the meter on the sky
        self.list_card = self._card(pad=10)
        self.list_card.pack(fill="x")
        self.list_holder = ui.Scroller(self.list_card.body, w=INNER - 30,
                                       h=self._list_height(4), bg=ui.CARD)
        self.list_holder.pack(fill="x")
        self._fit(self.list_card)
        for key, name, _api, _index in order_for(rows, self.device):
            self._device_row(self.list_holder.inner, key, name, key == default_key)
        self.list_holder.bind_wheel(self.list_holder.inner)
        self.meter_note = self.sky.label(self.body, text="", fg=ui.DIM,
                                         font=(ui.UI, 10), anchor="w")
        self.meter_note.pack(anchor="w", pady=(14, 6))
        self.meter = Meter(self.body, ui.BG, sky=self.sky)
        self.meter.pack(anchor="w")
        # The help, ONCE: one frame the warning is drawn into, emptied
        # before it is drawn again. It used to be appended to the page
        # on every warning, and picking a second device after the first
        # warning put the whole block on screen twice (2026-09-19).
        self.hint = self.sky.frame(self.body)
        self.hint.pack(fill="x", pady=(14, 0))
        self._listen()
        if microphone_allowed() is False and not self._warned:
            self._warn_silent()

    def _device_row(self, parent, key: str, name: str, default: bool) -> None:
        # `key` is the identity (what the settings store, see device_key).
        # Ten narrower than the page, because `ui.Scroller` keeps
        # ui.GUTTER px of its canvas clear on the right for the way home.
        width = INNER - 30 - ui.GUTTER
        row = tk.Canvas(parent, width=width, height=ROW_H, bd=0,
                        highlightthickness=0, cursor="hand2", bg=ui.CARD)
        row.pack(fill="x", pady=(0, 6))
        face = row.create_image(0, 0, anchor="nw",
                                image=self._row_face(width, key == self.device, row=row))
        row.create_text(18, ROW_H / 2 + 1, text=name, anchor="w",
                        fill=ui.FG, font=(ui.UI, 11))
        if default:
            row.create_text(width - 18, ROW_H / 2 + 1, text=WORDS["mic.default"],
                            anchor="e", fill=ui.DIM, font=(ui.UI, 8))
        row.bind("<Button-1>", lambda _e, k=key: self._pick(k))
        row.bind("<Enter>", lambda _e, k=key: self._hover(k, True))
        row.bind("<Leave>", lambda _e, k=key: self._hover(k, False))
        self._rows[key] = (row, face, width)

    @staticmethod
    def _row_face(width: int, chosen: bool, hot: bool = False, *, row=None):
        """B+'s list row (tklook.slip): frost and a rim at rest, a step
        brighter under the pointer, the chosen one the desk's bubble. The
        picture is made in the row's own interpreter (`row`, the canvas
        that shows it)."""
        state = "chosen" if chosen else ("hot" if hot else "rest")
        return tklook.photo(row, tklook.slip(width, ROW_H, bg=ui.CARD, state=state))

    def _hover(self, key: str, over: bool) -> None:
        row, face, width = self._rows.get(key, (None, None, 0))
        if row is not None:
            row.itemconfig(face, image=self._row_face(width, key == self.device, over, row=row))

    def _pick(self, key: str) -> None:
        if key == self.device:
            return
        self.device = key
        for other, (row, face, width) in self._rows.items():
            row.itemconfig(face, image=self._row_face(width, other == key, row=row))
        self.meter.forget()
        self._quiet_since = time.monotonic()
        self._warned = False
        self._clear_hint()
        self._listen()

    def _listen(self) -> None:
        if self.listener.listen_to(self.device):
            self.meter_note.configure(text=WORDS["mic.talk"], fg=ui.DIM)
        else:
            self.meter_note.configure(
                text=WORDS["mic.cannot"].format(error=self.listener.error),
                fg=ui.RED)

    def _refit_list(self) -> None:
        card = getattr(self, "list_card", None)
        if card is not None and self.name == "mic":
            try:
                self._fit(card)
            except tk.TclError:
                pass

    def _list_height(self, rows: int) -> int:
        return min(rows, getattr(self, "list_rows", rows)) * (ROW_H + 6) + 4

    def _clear_hint(self) -> None:
        if self.hint is not None:
            for child in self.hint.winfo_children():
                child.destroy()
        holder = getattr(self, "list_holder", None)
        if holder is not None and self.name == "mic":
            holder.resize(self._list_height(4))
            self._refit_list()

    def _warn_silent(self, text: str | None = None) -> None:
        """The trap, named, with the fix one click away.

        Silence is not an error anywhere in Windows' audio API — the
        stream opens, the callbacks arrive, every sample is zero — so
        nothing downstream can report it. Here is the only place it can be
        said before someone decides the app does not work. Drawn into the
        one hint frame, which is emptied first, so it is on screen once
        however many times it is asked for.
        """
        self._warned = True
        if self.hint is None:
            return
        self._clear_hint()
        # Room for the card: the list shows three rows instead of four
        # while the help is up (the page is 660 px tall on purpose — a
        # 720 px laptop screen with its taskbar has no more).
        holder = getattr(self, "list_holder", None)
        if holder is not None:
            holder.resize(self._list_height(3))
            self._refit_list()
        card = self._card(self.hint, pad=16)
        card.pack(fill="x")
        self._line(text or WORDS["mic.help"], parent=card.body, bg=ui.CARD,
                   colour=ui.FG, size=10, width=INNER - 36, pady=(0, 12))
        tklook.Button(card.body, WORDS["mic.open"], open_microphone_settings,
                  bg=ui.CARD, w=200).pack(anchor="w")
        self._fit(card)

    def hint_count(self) -> int:
        """How many help blocks the microphone page shows (a test's
        question; the answer is never more than one)."""
        if self.hint is None:
            return 0
        return len(self.hint.winfo_children())

    # ------------------------------------------------------- say one sentence
    def _page_say(self) -> None:
        self._head(WORDS["say.title"], WORDS["say.sub"])
        self.waiting = None
        if self._model_missing():
            # The model still coming in the background: one sentence, and
            # the strip at the top is the bar. The tick keeps the sentence
            # with the queue (_say_ready) and takes it away when it lands.
            self.waiting = self._line(WORDS[self._waiting_key()], colour=ui.AMBER,
                                      size=10, pady=(0, 12))
        # One primary button, two jobs in order: load the model, then
        # record. People do not read the small print (the owner, 1.1.1
        # walkthrough, 2026-09-19): a Record that silently spent five
        # seconds loading read as "transcription is slow".
        self.say = tklook.Button(self.body,
                             WORDS["say.button"] if self._backend is not None
                             else WORDS["say.load"],
                             self._say_action, bg=ui.BG, primary=True, w=220, h=44,
                             sky=self.sky)
        self.say.pack(anchor="w")
        self._foot(False)
        self.result_card = self._card(pad=18)
        self.result_card.pack(fill="x", pady=(16, 0))
        self.result_label = None
        self._show_sample(self._sample)
        self.status = self.sky.label(self.body, text="", fg=ui.DIM,
                               font=(ui.UI, 10), anchor="w", justify="left",
                               wraplength=INNER)
        self.status.pack(anchor="w", pady=(10, 0))
        self.cpu_note = None
        if self._sample:
            self._say_result_line(self._seconds, 0.0)
        self._say_ready()

    def _show_sample(self, text: str) -> None:
        """The transcript on its card: Hebrew, right-aligned, through the
        bitmap path; the placeholder while there is none."""
        card = self.result_card
        for child in card.body.winfo_children():
            child.destroy()
        if text:
            self.result_label = self._para(text, pt=ui.PT_WORDS, colour=ui.FG,
                                           lines=3, parent=card.body, bg=ui.CARD)
        else:
            self.result_label = self._line(WORDS["say.placeholder"], parent=card.body,
                                           bg=ui.CARD, colour=ui.DIM, size=10,
                                           width=INNER - 36)
        self._fit(card)

    def _waiting_key(self) -> str:
        run = self.downloads.runs.get("model")
        stopped = run is not None and run.state in ("offline", "failed", "paused")
        return "say.waiting.stopped" if stopped else "say.waiting"

    def _say_ready(self) -> None:
        """The record button waits for the model: a download still
        running means the backend would load a half-written folder."""
        if getattr(self, "say", None) is None:
            return
        waiting = self._model_missing()
        self.say.enable(not waiting and not self._busy)
        if waiting and not self._busy:
            self.status.configure(text="", fg=ui.DIM)
        line = getattr(self, "waiting", None)
        if line is not None:
            if not waiting:
                line.destroy()                # it landed while this page was up
                self.waiting = None
            elif line.cget("text") != WORDS[self._waiting_key()]:
                line.configure(text=WORDS[self._waiting_key()])

    def _model_missing(self) -> bool:
        """The Hebrew model is one of the parts still coming."""
        return self.downloads.has("model")

    # ------------------------------------------ "continue without trying?"
    def _should_ask(self) -> bool:
        """Next on the sentence page asks once while nothing was tried
        (the owner's Store walk, item 10: the model loaded, nothing
        recorded, and Next went straight on). Not while the model is
        still missing — there is nothing to try yet, and the page's own
        amber line already says so — and not a second time: Next pressed
        with the question up is the answer "go on"."""
        return (not self._tried and self.ask_card is None
                and not self._model_missing())

    def _say_ask(self) -> None:
        """The question INSIDE the page, where the transcript would be:
        a gold-edged card with [Try it] and [Continue without trying] —
        no window of its own, and not a button that changes its word on
        the first press (he rejected that on the desk's Stop)."""
        if self.say is None:
            return
        self.result_card.pack_forget()
        self.status.pack_forget()
        card = tklook.Card(self.body, INNER, 120, bg=ui.BG, pad=18, border=ui.ACCENT,
                           sky=self.sky)
        card.pad = 18
        card.pack(fill="x", pady=(16, 0))
        tk.Label(card.body, text=WORDS["say.ask"], bg=ui.CARD, fg=ui.FG,
                 font=(ui.UI, 11), anchor="w", justify="left",
                 wraplength=INNER - 40).pack(fill="x")
        row = tk.Frame(card.body, bg=ui.CARD)
        row.pack(fill="x", pady=(14, 0))
        self.ask_try = tklook.Button(row, WORDS["say.ask.try"], self._ask_close, bg=ui.CARD,
                                 primary=True, w=120, h=36)
        self.ask_try.pack(side="left", padx=(0, 10))
        self.ask_go = tklook.Button(row, WORDS["say.ask.go"], self._advance, bg=ui.CARD,
                                quiet=True, w=220, h=36)
        self.ask_go.pack(side="left")
        self._fit(card)
        self.ask_card = card

    def _ask_close(self) -> None:
        """[Try it] — or the page's own button pressed with the question
        up: the question goes and the page is as it was, the button that
        loads or records right above it."""
        card = self.ask_card
        if card is None:
            return
        self.ask_card = None
        try:
            card.destroy()
            self.result_card.pack(fill="x", pady=(16, 0), after=self.say)
            self.status.pack(anchor="w", pady=(10, 0), after=self.result_card)
        except tk.TclError:
            pass                              # the page went away under it

    # ------------------------------------------------------------------ keys
    def _page_keys(self) -> None:
        self._head(WORDS["keys.title"], WORDS["keys.sub"])
        card = self._card(pad=18)
        card.pack(fill="x")
        rows = list(KEY_ROWS)
        for i, (field, word) in enumerate(rows):
            row = tk.Frame(card.body, bg=ui.CARD)
            row.pack(fill="x", pady=(0, 0 if i == len(rows) - 1 else 10))
            tk.Label(row, text=WORDS[word], bg=ui.CARD, fg=ui.FG,
                     font=(ui.UI, 11), anchor="w").pack(side="left", fill="x",
                                                       expand=True)
            # The cap sits in a ring that lights gold while the wizard is
            # listening for its key — the focus ring IS the accent.
            ring = tk.Frame(row, bg=ui.CARD, highlightthickness=2,
                            highlightbackground=ui.CARD, highlightcolor=ui.CARD)
            ring.pack(side="right")
            cap = tklook.KeyCap(ring, _pretty(getattr(self.cfg, field, "") or ""),
                            lambda f=field: self._rebind(f), bg=ui.CARD, w=180)
            cap.pack()
            self.caps[field] = cap
            self.rings[field] = ring
        self._fit(card)

    def _ring(self, field: str, lit: bool) -> None:
        """The cap being listened for wears an iris ring — drawn round its
        own corners (tklook.KeyCap.lit), where a Frame's highlight was a
        square around a round cap."""
        cap = self.caps.get(field)
        if cap is not None and hasattr(cap, "lit"):
            cap.lit(lit)

    def _rebind(self, field: str) -> None:
        """A chip pressed: the wizard listens for the next key. The
        dashboard's dialog does the same dance (a modifier WAITS and is
        bound on its release if nothing else came) — the events are read
        by the same hotkey.binding_name_from_event. Nothing is paused
        first: the wizard runs before the app does."""
        if self._capturing is not None or field not in self.caps:
            return
        self._capturing = field
        self._pending = {"mod": None, "name": None}
        self.caps[field].set(WORDS["keys.press"])
        self._ring(field, True)
        self.note.configure(text=WORDS["keys.listening"], fg=ui.DIM)
        self._key_binds = (self.root.bind("<KeyPress>", self._key_down, add="+"),
                           self.root.bind("<KeyRelease>", self._key_up, add="+"))
        try:
            self.root.focus_set()
        except Exception:                                  # noqa: BLE001
            pass

    def _key_down(self, event) -> str:
        import hotkey as hotkey_mod
        if self._capturing is None:
            return "break"
        if event.keysym == "Escape":
            self._captured(None)
            return "break"
        name = hotkey_mod.binding_name_from_event(event.keysym, event.keycode)
        if hotkey_mod.is_modifier_key(event.keycode):
            self._pending = {"mod": event.keycode, "name": name}
            return "break"
        self._pending["mod"] = None       # it became half of a chord
        if not name:
            self.note.configure(text=WORDS["keys.refused"], fg=ui.AMBER)
            return "break"
        self._captured(name)
        return "break"

    def _key_up(self, event) -> str:
        """A modifier let go with nothing pressed while it was down is
        the modifier itself — `hotkey = "right ctrl"` is set this way."""
        if self._capturing is None or self._pending.get("mod") != event.keycode:
            return "break"
        name = self._pending.get("name")
        self._pending = {"mod": None, "name": None}
        if name:
            self._captured(name)
        return "break"

    def _stop_capture(self) -> None:
        if self._key_binds:
            for sequence, funcid in zip(("<KeyPress>", "<KeyRelease>"), self._key_binds):
                try:
                    self.root.unbind(sequence, funcid)
                except Exception:                          # noqa: BLE001
                    pass
            self._key_binds = ()
        self._capturing = None

    def _captured(self, key: str | None) -> None:
        field = self._capturing
        self._stop_capture()
        if field is None:
            return
        self._ring(field, False)
        if key is None:
            self.caps[field].set(_pretty(getattr(self.cfg, field, "") or ""))
            self.note.configure(text="", fg=ui.DIM)
            return
        self._apply_key(field, key)

    def _apply_key(self, field: str, key: str) -> None:
        """The same path Settings > Keys takes when the app is not
        running: with_field + check_hotkeys, then config.save under the
        dashboard's NESTED_HOTKEYS name (set_values in one-file mode). A
        collision is refused with a sentence and nothing is written."""
        key = (key or "").strip().lower()
        try:
            new = config_mod.with_field(self.cfg, field, key)
            config_mod.check_hotkeys(new)
            write_key = _write_key(field)
            if self.path is None:
                config_mod.save({write_key: key})
            else:
                config_mod.set_values(self.path, {write_key: key})
        except Exception as e:                             # noqa: BLE001
            self.caps[field].set(_pretty(getattr(self.cfg, field, "") or ""))
            self.note.configure(text=plain_refusal(e, key), fg=ui.RED)
            self._sync_snip()
            return
        self.cfg = new
        self.caps[field].set(_pretty(key))
        self._sync_snip()
        self.note.configure(
            text=WORDS["keys.saved"].format(label=_label_of(field), key=_pretty(key)),
            fg=ui.GREEN)
        log.info("setup: %s is now %r", field, key)

    # ---------------------------------------------------------------- screen
    def _page_screen(self) -> None:
        """Screenshots and recordings: the two keys, each with the folder
        its files go to (the owner's Store walk, 2026-10-03, items 11 and
        17 — he looked for where the videos and pictures are saved and
        could not find it, and chose a page of their own over a crowded
        Keys page). The keys rebind the way the Keys page's do; the
        switches and the folders are written the moment they move, like
        a key."""
        self._head(WORDS["screen.title"], WORDS["screen.sub"])
        self.screen_switches: dict[str, ui.Switch] = {}
        self.folder_labels: dict[str, tk.Label] = {}
        shot = self._card(pad=18)
        shot.pack(fill="x")
        self._screen_key(shot.body, "capture_hotkey")
        # The Snipping-Tool choice sits under the key it changes: on the
        # extras page, one page after the Keys page, it silently replaced
        # a key the person had just picked by hand (item 11's trap).
        self.screen_switches["snip"] = self._small_switch(
            shot.body, WORDS["screen.snip"], self._snip_on(), self._snip_flipped, gap=8)
        self.screen_switches["save_all"] = self._small_switch(
            shot.body, WORDS["screen.save_all"],
            bool(getattr(self.cfg.capture, "always_save", False)),
            self._save_all_flipped, gap=10)
        self._folder_row(shot.body, "pictures")
        self._fit(shot)
        record = self._card(pad=18)
        record.pack(fill="x", pady=(14, 0))
        self._screen_key(record.body, "record_hotkey")
        self._folder_row(record.body, "videos")
        self._fit(record)

    def _screen_key(self, parent, field: str) -> None:
        """One key on the screen page: its words, and a cap that listens
        when pressed — `_rebind`, the Keys page's own."""
        word = dict(SCREEN_KEYS)[field]
        row = tk.Frame(parent, bg=ui.CARD)
        row.pack(fill="x", pady=(0, 10))
        tk.Label(row, text=WORDS[word], bg=ui.CARD, fg=ui.FG,
                 font=(ui.UI, 11), anchor="w").pack(side="left", fill="x", expand=True)
        ring = tk.Frame(row, bg=ui.CARD, highlightthickness=2,
                        highlightbackground=ui.CARD, highlightcolor=ui.CARD)
        ring.pack(side="right")
        cap = tklook.KeyCap(ring, _pretty(getattr(self.cfg, field, "") or ""),
                        lambda f=field: self._rebind(f), bg=ui.CARD, w=180)
        cap.pack()
        self.caps[field] = cap
        self.rings[field] = ring

    @staticmethod
    def _small_switch(parent, text: str, value: bool, command, gap: int) -> ui.Switch:
        """A switch and one line beside it — a setting OF the key above,
        lighter than the extras page's two-line rows."""
        line = tk.Frame(parent, bg=ui.CARD)
        line.pack(fill="x", pady=(0, gap))
        switch = tklook.Switch(line, value, command, bg=ui.CARD)
        switch.pack(side="left", padx=(0, 12))
        tk.Label(line, text=text, bg=ui.CARD, fg=ui.DIM, font=(ui.UI, 10),
                 anchor="w").pack(side="left", fill="x", expand=True)
        return switch

    def _folder_row(self, parent, which: str) -> None:
        """"Saved in <the full path>" and [Browse…] — the Settings page's
        folder row, in the wizard (his ask on the first picture: a Browse
        button you can see, not a small Change link)."""
        line = tk.Frame(parent, bg=ui.CARD)
        line.pack(fill="x")
        browse = tklook.Button(line, WORDS["screen.browse"], lambda w=which: self._browse(w),
                           bg=ui.CARD, quiet=True, w=104, h=32)
        browse.pack(side="right")
        tk.Label(line, text=WORDS["screen.saved_in"], bg=ui.CARD, fg=ui.FAINT,
                 font=(ui.UI, 10), anchor="w").pack(side="left", padx=(0, 8))
        label = tk.Label(line, text="", bg=ui.CARD, fg=ui.FG, font=(ui.UI, 10), anchor="w")
        label.pack(side="left", fill="x", expand=True)
        self.folder_labels[which] = label
        self._refresh_folders()

    def _folder_of(self, which: str) -> Path:
        """Where the files of `which` land, as a full path: the pictures
        folder, or the recordings' own (empty means the pictures')."""
        cap = self.cfg.capture
        folder = cap.folder if which == "pictures" else (cap.clip_folder or cap.folder)
        return paths.resolve_folder(folder)

    def _refresh_folders(self) -> None:
        for which, label in getattr(self, "folder_labels", {}).items():
            try:
                label.configure(text=short_path(str(self._folder_of(which)), FOLDER_W))
            except tk.TclError:
                pass

    def _browse(self, which: str) -> None:
        """Windows' own folder dialog, opened where the folder is now."""
        from tkinter import filedialog
        chosen = filedialog.askdirectory(parent=self.root, initialdir=str(self._folder_of(which)),
                                         title=WORDS["screen.title"], mustexist=False)
        if chosen:
            self._set_folder(which, str(Path(chosen)))

    def _set_folder(self, which: str, folder: str) -> None:
        """The chosen folder into the settings: the pictures for the
        screenshots AND the camera's photos together (one row, one place
        to look — config.FOLLOWERS), the recordings on their own."""
        if which == "pictures":
            updates = {"capture.folder": folder, "camera.folder": folder}
        else:
            updates = {"capture.clip_folder": folder}
        if not self._write(updates):
            return
        cap = self.cfg.capture
        if which == "pictures":
            self.cfg = dataclasses.replace(
                self.cfg, capture=dataclasses.replace(cap, folder=folder),
                camera=dataclasses.replace(self.cfg.camera, folder=folder))
        else:
            self.cfg = dataclasses.replace(self.cfg, capture=dataclasses.replace(cap, clip_folder=folder))
        self._refresh_folders()
        self.note.configure(text=WORDS[f"screen.{which}"].format(path=self._folder_of(which)),
                            fg=ui.GREEN)

    def _snip_on(self) -> bool:
        return str(getattr(self.cfg, "capture_hotkey", "")).strip().lower() == SNIP_KEY

    def _snip_flipped(self, on: bool) -> None:
        """On: the screenshot key is Win+Shift+S, taken from the Snipping
        Tool; off: Ctrl+F11. Through `_apply_key`, so a clash is refused
        with the Keys page's sentence and the switch goes back."""
        key = SNIP_KEY if on else PLAIN_SNIP_KEY
        if str(getattr(self.cfg, "capture_hotkey", "")).strip().lower() != key:
            self._apply_key("capture_hotkey", key)
        self._sync_snip()

    def _sync_snip(self) -> None:
        """The switch says what the key IS — after a rebind by hand too."""
        switch = getattr(self, "screen_switches", {}).get("snip")
        if switch is not None and self.name == "screen":
            switch.set(self._snip_on())

    def _save_all_flipped(self, on: bool) -> None:
        """`capture.always_save`: off, a screenshot is on the clipboard and
        a file only when Save is pressed on its card — the Browse beside
        it still matters, it is where Save writes."""
        if not self._write({"capture.always_save": bool(on)}):
            self.screen_switches["save_all"].set(not on)
            return
        self.cfg = dataclasses.replace(
            self.cfg, capture=dataclasses.replace(self.cfg.capture, always_save=bool(on)))
        self.note.configure(text=WORDS["screen.save_all.on" if on else "screen.save_all.off"],
                            fg=ui.GREEN)

    def _write(self, updates: dict) -> bool:
        """Settings the page changed, written now: config.save on the
        layers, the line editor in one-file mode. A refusal is a red
        line at the foot and nothing changed."""
        try:
            if self.path is None:
                config_mod.save(updates)
            else:
                config_mod.set_values(self.path, updates)
        except Exception as e:                             # noqa: BLE001
            self.note.configure(text=WORDS["saved.error"].format(error=e), fg=ui.RED)
            return False
        log.info("setup: %s written", ", ".join(sorted(updates)))
        return True

    # ---------------------------------------------------------------- extras
    # ------------------------------------------------------------ cloud keys
    def _page_cloud(self) -> None:
        """The two free keys, a card each (store walk item 13, the owner's
        pick of 2026-10-03 between one card and two: "two places to put
        the keys, Groq and Gemini, each in its own card"). Each card says
        what the key UNLOCKS and what is missing without it, because most
        people skip a page like Extras and then cannot tell why F8 does
        nothing. THE SWITCH IS THE CONSENT, as on Extras: on is
        privacy.grant("cloud_text") with the card's text_version; off on
        both cards withdraws it. Under a switch that is on, the key's row
        (keyrow.KeyRow: locked dots + Change key once a key works); Next
        waits while a card is on without a working key. Because the switch
        is the consent, the page says what the consent card says first
        (2026-12-05, security audit P2): the sub line names what leaves,
        and each card carries its provider's own sentence."""
        self._head(WORDS["cloud.title"], WORDS["cloud.sub"])
        self.switches = {}
        keys = {"punctuate": _pretty(self.cfg.punctuate_hotkey) or "its key",
                "translate": _pretty(self.cfg.translate_hotkey) or "its key"}
        self.cloud_rows: dict[str, object] = {}
        self.cloud_slots: dict[str, tk.Frame] = {}
        self.cloud_cards: dict[str, ui.Card] = {}
        self.cloud_without: dict[str, tk.Label] = {}
        self.cloud_unlocks: dict[str, tk.Label] = {}
        for i, name in enumerate(("groq", "gemini")):
            card = self._card(pad=16)
            card.pack(fill="x", pady=(0, 12))
            self.cloud_cards[name] = card
            top = tk.Frame(card.body, bg=ui.CARD)
            top.pack(fill="x")
            switch = tklook.Switch(top, self.clouds[name],
                               lambda _v=None, n=name: self._cloud_flipped(n), bg=ui.CARD)
            switch.pack(side="left", padx=(0, 14), pady=(2, 0))
            self.switches[f"cloud.{name}"] = switch
            tk.Label(top, text=keyrow.PROVIDERS[name]["label"], bg=ui.CARD, fg=ui.FG,
                     font=(ui.UI, 12, "bold"), anchor="w").pack(side="left")
            tk.Label(top, text=WORDS["cloud.free"], bg=ui.CARD, fg=ui.FAINT,
                     font=(ui.UI, 9)).pack(side="right")
            # What the key unlocks, what is missing without it, and the
            # provider's own sentence about what it does with the text (the
            # consent card's TERMS block: the switch is the consent). The
            # "without" line goes while the card is on — the choice it
            # argues for is made, and its room is the key row's: with both
            # cards on the page must still show both rows (2026-12-05).
            for key, fg, size in ((f"cloud.{name}.unlocks", ui.FG, 10),
                                  (f"cloud.{name}.without", ui.DIM, 9),
                                  (f"cloud.{name}.terms", ui.DIM, 9)):
                label = tk.Label(card.body, text=WORDS[key].format(**keys), bg=ui.CARD,
                                 fg=fg, font=(ui.UI, size), anchor="w", justify="left",
                                 wraplength=INNER - 54 - 36)
                if key.endswith(".unlocks"):
                    self.cloud_unlocks[name] = label
                if key.endswith(".without"):
                    self.cloud_without[name] = label
                    if self.clouds[name]:
                        continue
                label.pack(fill="x", padx=(54, 0), pady=(2, 0))
            slot = tk.Frame(card.body, bg=ui.CARD)
            slot.pack(fill="x", padx=(54, 0))
            self.cloud_slots[name] = slot
            if self.clouds[name]:
                self._cloud_row(name)
            self._fit(card)
        self._cloud_gate()

    def _cloud_row(self, name: str) -> None:
        slot = self.cloud_slots[name]
        for child in slot.winfo_children():
            child.destroy()
        slot.configure(height=1)          # an emptied frame keeps its size
        row = keyrow.KeyRow(slot, name, width=INNER - 54 - 36, bg=ui.CARD,
                            on_state=lambda _s, _v, n=name: self._cloud_changed(n),
                            probe=self._cloud_probe, check_saved=True)
        row.pack(fill="x", pady=(8, 0))
        self.cloud_rows[name] = row

    @staticmethod
    def _cloud_probe(name: str) -> int:
        return keyrow.probe(name)

    def _cloud_changed(self, name: str) -> None:
        card = getattr(self, "cloud_cards", {}).get(name)
        if card is not None and card.winfo_exists():
            self._fit(card)
        self._cloud_gate()

    def _cloud_flipped(self, name: str) -> None:
        on = self.switches[f"cloud.{name}"].get()
        if on and not any(self.clouds.values()):
            try:
                import consent_card as cc
                import privacy
                privacy.grant("cloud_text", cc.card_for("cloud_text")["text_version"])
            except Exception as e:                         # noqa: BLE001
                log.warning("the wizard could not record the cloud consent: %s", e)
                self.switches[f"cloud.{name}"].set(False)
                return
        self.clouds[name] = on
        self.extras["cloud"] = any(self.clouds.values())
        without = getattr(self, "cloud_without", {}).get(name)
        if without is not None:
            if on:
                without.pack_forget()
            elif not without.winfo_manager():
                without.pack(fill="x", padx=(54, 0), pady=(2, 0),
                             after=self.cloud_unlocks[name])
        if on:
            self._cloud_row(name)
        else:
            slot = self.cloud_slots[name]
            for child in slot.winfo_children():
                child.destroy()
            slot.configure(height=1)
            self.cloud_rows.pop(name, None)
            if not any(self.clouds.values()):
                try:
                    import privacy
                    privacy.withdraw("cloud_text")
                except Exception:                          # noqa: BLE001
                    log.info("the cloud gate was not withdrawn", exc_info=True)
        self._fit(self.cloud_cards[name])
        self._cloud_gate()

    def _cloud_gate(self) -> None:
        """Next waits while a card is on and its key is not saved and
        working (a check with no answer counts: the cloud checks it on
        first use, as the Extras row always did)."""
        if self.name != "cloud":
            return
        waiting = testing = False
        for name, on in self.clouds.items():
            row = self.cloud_rows.get(name)
            if not on or row is None:
                continue
            if row.state == "testing":
                testing = waiting = True
            elif row.state != "locked":
                waiting = True
        for twin in (self.next_loud, self.next_quiet):
            twin.enable(not waiting)
        text = WORDS["cloud.checking" if testing else "cloud.wait"] if waiting else ""
        if self.note.cget("text") != text:
            self.note.configure(text=text, fg=ui.DIM)

    def _page_extras(self) -> None:
        self._head(WORDS["extras.title"], WORDS["extras.sub"])
        self.switches: dict[str, ui.Switch] = {}
        self.help_lines: dict[str, tk.Label] = {}
        card = self._card(pad=18)
        card.pack(fill="x")
        rows = [("awake", WORDS["extras.awake"], WORDS["extras.awake.help"]),
                ("updates", WORDS["extras.updates"], WORDS["extras.updates.help"]),
                ("claude", WORDS["extras.claude"], WORDS["extras.claude.help"])]
        # The Snipping-Tool row went to the "screen" page on 2026-10-03,
        # under the key it changes (the owner's Store walk, item 11: a key
        # picked on one page was silently replaced on the next). The cloud
        # row went to the "cloud" page the same day, a card per key
        # (item 13), and its key field with it (keyrow.KeyRow).
        self.extras_card = card
        self.claude_slot = None
        for i, (key, label, help_) in enumerate(rows):
            help_fg = None
            if key == "claude" and self._claude_state == "other":
                # Another DeskIT copy holds the door: the row says so,
                # in amber, and turning it on asks first (_claude_ask).
                help_ = WORDS["extras.claude.other"].format(folder=self._claude_other)
                help_fg = ui.AMBER
            self.switches[key] = self._switch_row(
                label, help_, self.extras[key],
                lambda _v=None, k=key: self._extra_flipped(k),
                parent=card.body, bg=ui.CARD, last=i == len(rows) - 1,
                help_fg=help_fg, name=key)
            if key == "claude":
                self.claude_slot = tk.Frame(card.body, bg=ui.CARD)
                self.claude_slot.pack(fill="x")
        self._fit(card)

    def _extra_flipped(self, key: str) -> None:
        on = self.switches[key].get()
        if key == "sync":
            self.sync_wanted = on          # written by Start, _save_sync
            return
        if key == "claude" and self._claude_state == "other":
            # Another copy's lines are in the file: on only ASKS, under
            # the row (the knob goes back until the answer); off after a
            # Yes calls the takeover off, and the other copy keeps the
            # door — the extras are written on Next, _save_extras.
            if on and not self.extras["claude"]:
                self.switches[key].set(False)
                self._claude_ask()
                return
            self._claude_slot_clear()
            self._claude_row_line(taking=on)
        self.extras[key] = on

    # ------------------------------------------- the Claude row's question
    def _claude_ask(self) -> None:
        """Under the Claude row, inside the card: the question in amber
        and its two answers, the way a cloud card opens its key row —
        never a window somewhere else (the owner's rule for every
        yes/no, 2026-09-21)."""
        slot = getattr(self, "claude_slot", None)
        if slot is None or not slot.winfo_exists():
            return
        self._claude_slot_clear()
        panel = tk.Frame(slot, bg=ui.CARD)
        panel.pack(fill="x", padx=(54, 0), pady=(2, 10))    # under the words, past the switch
        # The row above already names the copy — the question does not
        # say the path a second time.
        tk.Label(panel, text=WORDS["extras.claude.ask"],
                 bg=ui.CARD, fg=ui.AMBER, font=(ui.UI, 9), anchor="nw",
                 justify="left", wraplength=INNER - 110).pack(fill="x")
        row = tk.Frame(panel, bg=ui.CARD)
        row.pack(fill="x", pady=(6, 0))
        tklook.Button(row, WORDS["extras.claude.keep"], self._claude_keep,
                  bg=ui.CARD, quiet=True, w=100, h=34).pack(side="left", padx=(0, 10))
        tklook.Button(row, WORDS["extras.claude.take"], self._claude_take,
                  bg=ui.CARD, primary=True, w=190, h=34).pack(side="left")
        self._fit(self.extras_card)

    def _claude_keep(self) -> None:
        self._claude_slot_clear()
        self.extras["claude"] = False
        self.switches["claude"].set(False)
        self._claude_row_line(taking=False)

    def _claude_take(self) -> None:
        """Yes: the knob goes on and one line says what Next will do —
        install_hook sweeps the other copy's lines before it writes."""
        self._claude_slot_clear()
        self.extras["claude"] = True
        self.switches["claude"].set(True)
        self._claude_row_line(taking=True)
        slot = getattr(self, "claude_slot", None)
        if slot is None or not slot.winfo_exists():
            return
        tk.Label(slot, text=WORDS["extras.claude.taking"], bg=ui.CARD, fg=ui.DIM,
                 font=(ui.UI, 9), anchor="nw", justify="left", wraplength=INNER - 110
                 ).pack(fill="x", padx=(54, 0), pady=(2, 10))
        self._fit(self.extras_card)

    def _claude_row_line(self, taking: bool) -> None:
        """The row's own line: the amber warning while the other copy
        still holds the door, the plain help once the answer is Yes —
        a line that went on saying "connected to another copy" under a
        switch that was now ON would be the same lie the whole branch
        is about."""
        line = getattr(self, "help_lines", {}).get("claude")
        if line is None or not line.winfo_exists():
            return
        if taking:
            line.configure(text=WORDS["extras.claude.help"], fg=ui.DIM)
        else:
            line.configure(text=WORDS["extras.claude.other"].format(folder=self._claude_other),
                           fg=ui.AMBER)
        self._fit(self.extras_card)

    def _claude_slot_clear(self) -> None:
        slot = getattr(self, "claude_slot", None)
        if slot is None or not slot.winfo_exists():
            return
        for child in slot.winfo_children():
            child.destroy()
        slot.configure(height=1)          # an emptied frame keeps its size (the packer only
                                          # propagates while it has slaves): back to 1 px
        self._fit(self.extras_card)

    # ----------------------------------------------------------------- ready
    def _page_done(self) -> None:
        deferred = self._model_missing()
        self._head(WORDS["done.title"],
                   WORDS["done.deferred"] if deferred else WORDS["done.sub"])
        card = self._card(pad=18)
        card.pack(fill="x")
        row = tk.Frame(card.body, bg=ui.CARD)
        row.pack(fill="x", pady=(0, 16))
        tk.Label(row, text=WORDS["done.hold"], bg=ui.CARD, fg=ui.FG,
                 font=(ui.UI, 11), anchor="w").pack(side="left", fill="x", expand=True)
        tklook.KeyCap(row, _pretty(self.cfg.hotkey), bg=ui.CARD, w=180).pack(side="right")
        self.switches = {}
        # The sync row first, and only with an account to sync to: on a
        # copy without a server, or one that walked past the account
        # page (sb.REQUIRED off), there is nothing the switch could mean.
        rows = []
        if self._signed_in():
            rows.append(("sync", WORDS["done.sync"], WORDS["done.sync.help"]))
        rows += [("autostart", WORDS["done.autostart"], WORDS["done.autostart.help"]),
                 ("phone", WORDS["done.phone"], WORDS["done.phone.help"])]
        for i, (key, label, help_) in enumerate(rows):
            self.switches[key] = self._switch_row(
                label, help_,
                self.sync_wanted if key == "sync" else self.extras[key],
                lambda _v=None, k=key: self._extra_flipped(k), parent=card.body,
                bg=ui.CARD, last=i == len(rows) - 1)
        self._fit(card)

    @staticmethod
    def _signed_in() -> bool:
        """A configured project and a session: the account page's own
        test, asked again on the last page."""
        try:
            import sb
            return bool(sb.configured() and sb.user())
        except Exception:                                  # noqa: BLE001
            return False

    def _open_desk(self) -> None:
        """[Start]: the app AND the desk. Until 2026-09-19 evening the desk
        had a button of its own beside Start, and the owner pressed Start
        without it — "the model ran without the app": a dot and nothing
        to look at. One way out of the wizard, and it opens the desk."""
        self.result.open_desk = True
        self._save_sync()
        self._save_extras()
        self._finish()

    # -------------------------------------------------------- the downloads
    def _landed(self, kind: str) -> None:
        """One part arrived (downloads.Queue.on_landed, on the Tk thread —
        the tick pumps the queue): what it changes right away."""
        if kind == "pack":
            self._after_pack()
        elif kind == "recording":
            try:
                import packs
                packs.activate("recording")   # the record key works from here
            except Exception:                              # noqa: BLE001
                log.info("the Recording pack landed but was not activated", exc_info=True)
        self._say_ready()

    def _after_pack(self) -> None:
        """NVIDIA's libraries landed: the probe runs again so the tier and
        its defaults are the card's before any model loads (6.5)."""
        self.result.installed_pack = True
        try:
            import hardware
            self.facts = hardware.run_at_start()
            if self.path is None:
                self.cfg = config_mod.load_layered()
        except Exception:                                  # noqa: BLE001
            log.warning("the hardware probe failed after the pack", exc_info=True)

    # ------------------------------------------------------------- the loop
    def _tick(self) -> None:
        """The meter, the downloads, the one sentence the microphone
        page exists for — and the sign-in's outcome on the account page."""
        if self._closing:
            return
        self._drain()
        if self.name == "account":
            self._account_poll()
        try:
            if self.name == "mic" and self.meter is not None:
                level = self.listener.level()
                self.meter.show(level)
                if level >= SPEECH:
                    self._quiet_since = time.monotonic()
                    if self.hint_count():
                        self._clear_hint()       # it moved: the help was wrong
                    self.meter_note.configure(text=WORDS["mic.heard"],
                                              fg=ui.GREEN)
                elif (not self._warned
                        and self.meter.peak < SPEECH
                        and time.monotonic() - self._quiet_since > QUIET_S):
                    self._warn_silent()
            self.downloads.pump()                 # _landed hears what arrived
            self._strip_tick()
            if self.name == "say":
                self._say_ready()
        except Exception:                                  # noqa: BLE001
            log.debug("the wizard's tick tripped", exc_info=True)
        self.root.after(60, self._tick)

    def _say_action(self) -> None:
        """The button's job right now: the model first, then the sentence."""
        self._ask_close()
        if self._backend is None:
            self._load_model()
        else:
            self._record()

    def _load_model(self) -> None:
        """The app's own backend, loaded on its own thread while the page
        says so; on landing the same button becomes Record."""
        if self._busy:
            return
        self._busy = True
        self.say.enable(False)
        self.status.configure(text=WORDS["say.loading_model"], fg=ui.DIM)

        def work():
            started = time.monotonic()
            try:
                from transcribers import get_transcriber
                backend = get_transcriber(self.cfg)
            except Exception as e:                        # noqa: BLE001
                log.info("wizard: the model did not load: %r", e, exc_info=True)
                return self._later(lambda: self._model_landed(None, 0.0, str(e) or e.__class__.__name__))
            load_s = time.monotonic() - started
            reported = _reported(backend, LOAD_FIELDS)
            self._later(lambda: self._model_landed(backend, reported or load_s, ""))

        threading.Thread(target=work, daemon=True, name="setup-load").start()

    def _model_landed(self, backend, load_s: float, error: str) -> None:
        self._busy = False
        if backend is not None:
            self._backend = backend
            self._said_loaded = True
        if self.name != "say" or self.say is None:
            return                # the page moved on; the model is kept
        if backend is None:
            self._tried = True            # nothing this page can try any more
            self.status.configure(text=WORDS["say.load_failed"].format(error=error), fg=ui.RED)
            self.say.enable(True)
            return
        self.status.configure(text=WORDS["say.loaded_ready"].format(seconds=load_s), fg=ui.GREEN)
        self.say.configure_text(WORDS["say.button"])
        self._say_ready()

    def _record(self) -> None:
        if self._busy:
            return
        self._busy = True
        self._tried = True                # landed or failed, it was tried
        self.say.enable(False)
        self.status.configure(text=WORDS["say.recording"], fg=ui.DIM)
        self._show_sample("")

        def work():
            wav, _seconds = self.listener.record(TEST_S)
            if not wav:
                return self._on_result(Heard(problem=WORDS["say.nothing"]))
            self._later(lambda: self.status.configure(
                text=WORDS["say.loading"], fg=ui.DIM))
            heard, self._backend = transcribe_timed(self.cfg, wav, self._backend)
            self._on_result(heard)

        threading.Thread(target=work, daemon=True, name="setup-test").start()

    def _later(self, fn) -> None:
        """Run `fn` on the Tk thread. A queue the tick drains, not
        root.after from the worker: Tk delivers a cross-thread after()
        only inside mainloop, so a test pumping update() never saw the
        model land (2026-09-19); the queue is delivered either way."""
        if not self._closing:
            self._deferred.put(fn)

    def _drain(self) -> None:
        while True:
            try:
                fn = self._deferred.get_nowait()
            except queue.Empty:
                return
            try:
                fn()
            except Exception:                              # noqa: BLE001
                log.debug("a deferred call in the wizard tripped", exc_info=True)

    def _on_result(self, heard: Heard) -> None:
        def land():
            self._busy = False
            if self.name != "say" or self.say is None:
                return            # the page moved on while it decoded
            self.say.enable(True)
            if heard.problem:
                self.status.configure(text=heard.problem, fg=ui.RED)
            elif not heard.text:
                self.status.configure(text=WORDS["say.quiet"], fg=ui.AMBER)
            else:
                self._sample = heard.text
                self._seconds = heard.decode_s
                self._show_sample(heard.text)
                self._say_result_line(heard.decode_s, heard.load_s)
                self._save_seconds(heard.decode_s)
        self._later(land)

    def _say_result_line(self, decode_s: float, load_s: float) -> None:
        """"decoded in 0.8 s", and "model loaded in 4.2 s" once — the
        load is paid on the first sentence of a start, never per
        dictation, and a stranger reading one number would take the
        slow first one for the app's speed."""
        line = WORDS["say.heard"].format(seconds=decode_s)
        if load_s >= 0.5 and not self._said_loaded:
            self._said_loaded = True
            line += " · " + WORDS["say.loaded"].format(seconds=load_s)
        self.status.configure(text=line, fg=ui.GREEN)
        if not downloads.card_tier(self.facts) and getattr(self, "cpu_note", None) is None:
            self.cpu_note = self._line(WORDS["say.cpu"], colour=ui.DIM, size=9,
                                       pady=(6, 0))

    def _save_seconds(self, seconds: float) -> None:
        """The measured decode into the machine layer: the CPU copy on
        Home and the slowness card quote it (9.2, screen 10 and 15)."""
        if self.path is not None:
            return
        try:
            config_mod.save({"hardware.last_test_seconds": round(seconds, 2)},
                            derived=True)
        except Exception:                                  # noqa: BLE001
            log.debug("the test seconds were not written", exc_info=True)

    # ----------------------------------------------------------- navigation
    def _hidden(self, name: str) -> bool:
        """A page this person does not need: a returning account skips
        everything after the sign-in (its words and settings came down;
        the parts this PC lacks download in the background). There is no
        downloads page to hide any more (2026-10-03)."""
        return self._returning and name in ("mic", "say", "keys", "screen", "cloud", "extras", "done")

    def _back(self) -> None:
        if self.page == 0:
            return
        if self.name == "account" and self._account_back():
            return                        # one step down the page's own stack
        if self.name == "mic":
            self.listener.close()
        self.page -= 1
        while self.page > 0 and self._hidden(self.name):
            self.page -= 1
        self._show_page()

    def _next(self) -> None:
        if self.name == "account" and getattr(self, "_account_step", "") == "link":
            self._link_done(approved=False)          # Later
            return
        if self.name == "account" and self._returning:
            self._returning_go()
            return
        if self.name == "mic":
            self._save_device()
        if self.name == "done":
            self._open_desk()
            return
        if self.name == "say" and self._should_ask():
            self._say_ask()
            return
        if self.name == "extras":
            self._save_extras()
        self._advance()

    def _advance(self) -> None:
        if self.name == "mic":
            self.listener.close()
        self.page += 1
        while self.page < len(PAGES) - 1 and self._hidden(self.name):
            self.page += 1
        if self._returning and self.name == "done":
            self._open_desk()             # a returning person has nothing past the sign-in
            return
        if self.name == "say":
            # the sentence page records: the stream is opened again
            self.listener.listen_to(self.device)
        elif self.page > PAGES.index("say"):
            self.listener.close()
        self._show_page()

    def _save_device(self) -> None:
        """Write the chosen microphone, by name (device_key), and nothing
        else — to state.json through config.save (it is a STATE key), or
        through set_values in one-file mode."""
        if self.device == (self.cfg.audio.device or ""):
            return
        try:
            if self.path is None:
                config_mod.save({"audio.device": self.device})
            else:
                config_mod.set_values(self.path, {"audio.device": self.device})
            log.info("setup: microphone set to %s", self.device or "the "
                     "system default")
        except Exception as e:
            log.info("setup could not save the microphone: %r", e)
            self.note.configure(text=WORDS["saved.error"].format(error=e),
                                fg=ui.RED)

    def _save_extras(self) -> None:
        """The switches of the extras and Ready pages, each through its own
        writer and only when the person moved it: the awake hold and the
        phone listener are settings (the screenshot key is the "screen"
        page's, written the moment it moves), the update check a
        privacy switch, autostart a state key plus the Run value, the
        Claude Code door two hook lines in Claude's settings.json; the
        cloud cards wrote their consent the moment they were switched."""
        if self.path is not None:
            return
        want, shown = self.extras, self._extras_shown
        updates: dict[str, object] = {}
        if want["awake"] != shown["awake"]:
            updates["awake.hold"] = want["awake"]
        if want["phone"] != shown["phone"]:
            updates["server.enabled"] = want["phone"]
        if want["autostart"] != shown["autostart"]:
            updates["setup.autostart"] = want["autostart"]
        if want["updates"] != shown["updates"]:
            # A SWITCH, not a gate: it is written the way Settings >
            # General writes the same row — a plain [privacy] line, and
            # the process's switches re-read below. This used to call
            # privacy.grant/withdraw, which take only the seven consent
            # kinds and raise ValueError for a switch; the INFO line
            # swallowed it, so an unticked row left the weekly GET on
            # (audit 2026-09-23, A9).
            updates["privacy.update_check"] = want["updates"]
        if want["claude"] != shown["claude"]:
            try:
                import launch
                import notify_hook
                if want["claude"]:
                    # install_hook sweeps every DeskIT copy's lines first:
                    # a Yes on the row's question ends here, the other
                    # copy disconnected in the same write.
                    if self._claude_state == "other":
                        log.info("the Claude Code door moves here from %s",
                                 self._claude_other)
                    notify_hook.install_hook(notify_hook.DEFAULT_SETTINGS,
                                             python=launch.pythonw(),
                                             script=str(APP_DIR / "notify_hook.py"))
                    updates["notify.enabled"] = True
                    self._claude_state, self._claude_other = "mine", None
                else:
                    notify_hook.uninstall_hook(notify_hook.DEFAULT_SETTINGS)
                    self._claude_state, self._claude_other = "none", None
            except Exception as e:                         # noqa: BLE001
                log.info("the Claude Code door was not written: %r", e)
        try:
            if updates:
                config_mod.save(updates)
            if "privacy.update_check" in updates:
                # The wizard runs in the app's own process, before the
                # app starts: updates.py asks privacy.allowed, which
                # answers from what configure last read.
                import privacy
                privacy.configure(config_mod.load_layered())
            if want["autostart"] != shown["autostart"]:
                import autostart
                autostart.apply(want["autostart"])
        except Exception as e:                             # noqa: BLE001
            log.info("the extras were not all written: %r", e)
            self.note.configure(text=WORDS["saved.error"].format(error=e),
                                fg=ui.RED)
            return
        self._extras_shown = dict(want)

    def _save_sync(self) -> None:
        """The last page's sync row, on Start: THE ROW IS THE CONSENT, as
        the cloud switch is on the extras page — the account page said
        what is stored and where, the row's own line says what follows
        the person and how to stop it — recorded with the card's
        text_version so Settings > Privacy shows the grant like any
        other; off on a later run (the gate open) withdraws it. Nothing
        when the row was not on the page: no account, nothing to sync
        to, and a consent nobody saw is not one. The sync itself is the
        app's worker, 30 s after it starts (sb.start_worker)."""
        if "sync" not in getattr(self, "switches", {}) or self.sync_wanted == self._sync_shown:
            return
        try:
            import privacy
            if self.sync_wanted:
                import consent_card as cc
                for kind in privacy.SYNC_KINDS:
                    privacy.grant(kind, cc.card_for(kind)["text_version"])
            else:
                for kind in privacy.SYNC_KINDS:
                    privacy.withdraw(kind)
            self._sync_shown = self.sync_wanted
        except Exception as e:                             # noqa: BLE001
            log.warning("the wizard could not record the sync consent: %s", e)

    def _finish(self) -> None:
        self.result.saved = (record_done() if self.path is None
                             else mark_done(self.marker))
        self._close()

    def _close(self) -> None:
        if not self.result.saved:
            self.result.closed = True      # the X, not Start
        self._closing = True
        self.listener.close()
        if self.result.saved and not self.downloads.done and self.downloads.order:
            # Start with parts still coming: they go on in the running app
            # (main hands this to downloads.carry_on) — nobody waits here.
            self.result.downloads = self.downloads
        else:
            self.downloads.pause()    # the X: the part stays; the next start resumes
        self._link_cancel()
        try:
            self.root.destroy()
        except Exception:
            pass
        ui.forget_images()

    def run(self) -> Result:
        self.root.mainloop()
        return self.result


def _pretty(binding: str) -> str:
    import hint
    return hint.pretty(binding)


def needed(cfg, marker: Path | None = None) -> bool:
    """Has this copy never been set up?

    Either signal is enough to say "leave them alone": `setup.done` in
    state.json (what the wizard writes, D2 — read here through the
    config layers), or the marker file a one-file run or an older copy
    wrote.
    """
    marker = MARKER if marker is None else marker
    return not cfg.setup.done and not marker.exists()


def record_done() -> bool:
    """`setup.done = true` into state.json. False if it could not be
    written — in which case the wizard would come back, which is why the
    caller says so."""
    try:
        config_mod.save({"setup.done": True})
        return True
    except Exception as e:                                 # noqa: BLE001
        log.info("could not record the wizard as done: %r", e)
        return False


def mark_done(marker: Path | None = None) -> bool:
    """The marker file, for a --config one-file run (set_values is a line
    editor and cannot add a key). False if it could not be written."""
    marker = MARKER if marker is None else marker
    try:
        marker.write_text(
            "The first-run wizard has run on this copy.\n"
            "Delete this file (or run main.py --setup) to see it again.\n",
            encoding="utf-8")
        return True
    except Exception as e:
        log.info("could not write the setup marker: %r", e)
        return False


def run(cfg, path: Path | None = None,
        marker: Path | None = None, **kw) -> Result:
    """Show the wizard. Truthy if it ran to the end and saved.

    Never raises. This runs before anything else does, and a wizard that
    can stop the app from starting is worse than no wizard at all.
    """
    wizard = None
    try:
        wizard = Wizard(cfg, path, marker, **kw)
        return wizard.run()
    except Exception as e:
        log.info("the setup wizard could not run: %r", e, exc_info=True)
        return Result()
    finally:
        # Buried HERE, on the thread that owns Tcl. The wizard's widgets,
        # their PhotoImages and the consent card form reference cycles
        # that only the cyclic collector frees — and a PhotoImage whose
        # __del__ runs in a collection triggered on a DECODE thread, once
        # the app is up and its Tk is gone, aborts the whole process:
        # "Tcl_AsyncDelete: async handler deleted by the wrong thread",
        # the last line of the stranger's copy on 2026-09-19 (spawn.log),
        # 34 s into its first dictation. Two passes: finalizers make
        # garbage of their own.
        wizard = None
        gc.collect()
        gc.collect()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    run(config_mod.load_layered())
