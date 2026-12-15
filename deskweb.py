"""The desk as a web page: React in WebView2 (webdesk.py's shell), the
same five places as the Tk desk, built one at a time.

WHY (2026-10-23). After a day of cutting the Tk desk down — places kept
built, every in-place redraw under a cover, no slide — a switch back to a
place was still 150-255 ms and the owner's verdict on the result was
"everything feels laggy; you press something and the whole app seems to
reload before it shows what you pressed". Tk is one OS window per widget
and has no animation engine; the master app (dev\\master, the same shell)
switches a screen in 3.5-16 ms and slides its bar's bubble in 0.26 s of
CSS. So the desk moves onto that foundation, place by place, in the
order decided on 2026-09-22: Home, Corrections, Said, Keys, Settings.

WHAT IS HERE. All five places (2026-10-24): Home is the Model below;
each of the other four has a module of its own (`PLACES_MOD`:
desk_corrections.py, desk_said.py, desk_keys.py, desk_settings.py) and a
page of its own (web/src/places/), reached through `Api.place` — five
sessions built them at once without editing one file, and one pass made
them one desk (web/README.md). `[desk] web` opens this instead of the Tk
desk, in the checkout only (dashboard.main), until the launch
(`LAUNCHED`); the Tk desk stays the fallback wherever this window cannot
open, and `dashboard.py --tk` opens it on purpose (a mutex of its own, so
the two can stand side by side).

THE MODEL IS PYTHON, THE PICTURE IS THE PAGE. `Model.home()` answers one
question — everything Home shows, as plain data — read from the same
sources the Tk desk reads (the app's status over the pipe, review.json,
notify.json, transcripts.log, the capture folder) with the same words;
`Model.act()` does what a button asks and answers with Home again, so a
press repaints from the truth at once rather than one poll later. The
page polls `home` every 800 ms, the Tk desk's own cadence. No pixel
measuring here: a line that does not fit is cut by the page's CSS, at the
sentence's far end, which is what the Tk desk's measured trimming
approximated in the first place.

Nothing of pywebview is imported at the top (the product suite imports
every module, and CI has no pywebview); `run_window` imports webdesk.

    .venv\\Scripts\\pythonw.exe deskweb.py                 # the window
    .venv\\Scripts\\python.exe deskweb.py --shot x.png     # photographed, hidden
"""
from __future__ import annotations

import ctypes
import logging
import math
import re
import sys
import threading
import time
from pathlib import Path

# The installed interpreter runs under python311._pth, which does not put
# a script's own folder on sys.path (see main.py): the guard every script
# started by path carries, before its first import of ours.
APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import config as config_mod  # noqa: E402
import control  # noqa: E402
import history  # noqa: E402
import launch  # noqa: E402
import paths  # noqa: E402
import singleton  # noqa: E402
import summary  # noqa: E402
import version  # noqa: E402

log = logging.getLogger("app")

#: The bar's places, in the Tk desk's order (dashboard.NAV) — every one
#: drawn here.
PLACES = ("Home", "Corrections", "Said", "Keys", "Settings")
#: The line under every request to join that has an Approve (Home, the
#: Settings card; the same words in dashboard.py and desk_settings.py). The
#: name on a request is the asker's own word, and the code protects only a
#: person who is looking at the new device (audit 2026-11-09, F10).
JOIN_ONLY_IF = ("Approve only if you are adding this device yourself, right now, "
                "and its screen shows the same code.")
#: The most Home holds (dashboard.PILE_CAP).
PILE_CAP = 3
#: The page is drawn for this client area (the Tk desk's W, H).
CLIENT_W, CLIENT_H = 1160, 720

#: A mutex of its own and not the Tk desk's: `dashboard.py --tk` opens the
#: Tk desk beside this window, and with one name that launch would only
#: poke this window to the front and exit.
WEBDESK_MUTEX = paths.kernel_name(r"Local\DeskIT.webdesk")
WEBDESK_SHOW = paths.kernel_name(r"Local\DeskIT.webdesk.show")
#: The Tk desk's taskbar identity: the two desks are one app's window.
APP_ID = paths.APP_ID if paths.PACKAGED else paths.APP_ID + ".Dashboard"

#: What the page may call (webdesk's dispatcher checks this list).
CALLS = ("home", "act", "place", "ping")

#: The places drawn by modules of their own, each built by a session of its
#: own in parallel (web/README.md): the page's place call reaches them by
#: these names. Home is drawn by the Model below.
PLACES_MOD = {"corrections": "desk_corrections", "said": "desk_said",
              "keys": "desk_keys", "settings": "desk_settings"}
#: What a place call may do: read the place, or press one of its buttons.
PLACE_OPS = ("read", "act")

#: activity -> (the lamp, the word) — dashboard.LOOKS, said as the four
#: lamps B+ draws (bplus.css .lamp.listen / rec / write / idle).
LOOKS = {
    "stopped":   ("idle", "Off"),
    "starting":  ("write", "Starting"),
    "ready":     ("listen", "Listening"),
    "recording": ("rec", "Recording"),
    "locked":    ("rec", "Locked on"),
    "busy":      ("write", "Transcribing"),
    "paused":    ("idle", "Paused"),
    "off":       ("idle", "Model off"),
    "loading":   ("write", "Loading"),
}

_COUNT_WORDS = ("No", "One", "Two", "Three", "Four", "Five", "Six")
_HEBREW = re.compile(r"[֐-׿]")
#: How many words a context keeps before and after the changes. The one
#: BEFORE is short on purpose: the page cuts a line at its far end, so a
#: long lead-in would push the change itself out of sight — the very
#: thing the row exists to show (the first picture, 2026-10-23, had a
#: proposal with fourteen words in front of it and no change visible).
#: The one after is generous; CSS cuts the rest.
_HEAD_WORDS = 6
_CONTEXT_WORDS = 14
#: A context BETWEEN two changes keeps this many words, middle cut.
_BETWEEN_WORDS = 8
CAPTURE_SUFFIXES = (".png", ".jpg", ".jpeg", ".mp4")

#: The report sheet (Home's Report a problem). Where the report was made
#: from: Home is the only door on this desk. A Send waits this long for
#: the app's worker to carry the copy up before it says "on its way".
REPORT_WHERE = "Home"
REPORT_SEND_WAIT_S = 12.0
#: Home's row on a further PC (dashboard._waiting_phone says the same).
PHONE_ASK = ("It joined your account on your other PC. Allow it, and at home it dictates "
             "straight to this PC. Windows will ask you once.")
#: What the screenshot is shown as on the preview (problems.THUMB_MAX).
REPORT_THUMB_PX = 220
#: The plain words for each piece of the copy that travels — the Tk
#: Preview's file names (problems._FILE_NAMES) said as what they are.
REPORT_PIECES = {"shot.jpg": "Your screen from a moment ago",
                 "dictation.wav": "What you said — the sound",
                 "sidecar.json": "What you said — the words"}
#: The landing's words: dashboard.Dashboard.LANDING_SENTENCE / _STORED.
LANDING_SENTENCE = ("Hebrew dictation for Windows that stays on your PC. Hold a key, "
                    "speak, let go — the Hebrew lands at the cursor, in any window.")
LANDING_STORED = ("What is stored: an account id and the e-mail of the Google account "
                  "you choose; this PC's name, the app's version and Windows'. The server "
                  "is DeskIT's own (Supabase, Frankfurt). Only your voice never leaves this "
                  "PC: your learned words and settings are kept in your account, and so are "
                  "what you said and your cloud keys, locked with a key only your own devices "
                  "hold. Settings > Account > Withdraw turns this off.")
LANDING_WAITING = "Waiting for Google's sign-in page in your browser…"
#: A recovery key as a person types it: Crockford letters and digits in
#: six groups, with or without the dashes and spaces between them.
_RECOVERY_SHAPE = re.compile(r"[0-9A-Za-z][0-9A-Za-z\- ]{14,62}[0-9A-Za-z]")
#: Where a release's notes may open (dashboard._open_url).
_URL_PREFIXES = ("https://github.com/", "https://deskit-app.github.io/",
                 "https://huggingface.co/")


# ------------------------------------------------------------- the words


def count_word(n: int) -> str:
    """"Three things", not "3 things" (dashboard._count_word)."""
    return _COUNT_WORDS[n] if 0 <= n < len(_COUNT_WORDS) else str(n)


def is_rtl(text: str) -> bool:
    return bool(_HEBREW.search(str(text or "")))


def pretty_key(name: str) -> str:
    """'right ctrl' -> 'Right Ctrl'; '' -> 'off' (dashboard.pretty_key)."""
    return name.title() if name else "off"


def key_caps(name: str) -> list[str]:
    """'ctrl+alt+m' -> ['Ctrl', 'Alt', 'M'] — the caps a key is drawn as."""
    return [part.strip().title() for part in str(name or "").split("+") if part.strip()]


def human_time(seconds: float) -> str:
    seconds = int(max(0, seconds))
    if seconds < 90:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m"
    return f"{seconds // 3600}h {(seconds % 3600) // 60:02d}m"


def running_for(seconds: float) -> str:
    """The bar's word for how long the app has been up, in plain rounded
    words: "2 days", never "up 60h 22m" (the 2026-11-09 audit: the
    minutes were the developer's). Rounded DOWN — "2 days" is a floor
    that stays true for the whole of the third.

    SHORT, because it shares the state chip with the state's word: the
    chip is a fixed 208 px (bplus.css .chip, so nothing in the bar moves
    when the state changes), which leaves 160 px for the word, a 10 px
    gap and this. "on for 59 minutes" (99 px) beside "Locked on" ran the
    two together as "Locked onon for 59 minutes" (his 1.0.11 screenshot,
    2026-12-06), and beside "Transcribing" (79 px, the widest word in
    LOOKS) it spilled out of the chip. Measured in the desk's own page
    (Rubik, 12 px): "just started" 65 px, "59 min" 39, "23 hours" 50,
    "99 days" 44 — each fits beside "Transcribing" with the gap, and the
    meta, not the word, gives way with an ellipsis if one ever does
    not."""
    seconds = int(max(0, seconds))
    if seconds < 120:
        return "just started"
    if seconds < 3600:
        return f"{seconds // 60} min"
    hours = seconds // 3600
    if hours < 48:
        return "1 hour" if hours == 1 else f"{hours} hours"
    return f"{seconds // 86400} days"


#: What the learned words the decoder is handed (vocab's hotwords) are
#: called on a screen — "in the decoder's prompt" was the developer's
#: name for it (the 2026-11-09 audit). Corrections and Said, both desks.
LISTENED_FOR = "listened for as you speak"


def listens_for(cap) -> str:
    """The one sentence under the vocabulary about those words."""
    return (f"It listens for the best {cap} of them as you speak." if cap
            else "It listens for the best of them as you speak.")


def asks(row: dict) -> bool:
    """Whether a row of the pile wants an answer. A row with nothing to
    press asks nothing (the downloads row: "nothing to press"); a message
    asks only when it is a request for input — a Claude FINISH is news,
    and 87 of the last 100 cards were finishes (AGENTS.md rule 7), so
    counting them made the title say "three things want an answer" over
    one question and two pieces of news (the 2026-11-09 audit)."""
    return bool(row.get("asks", bool(row.get("buttons"))))


def stamp_of(text: str, fmt: str) -> float:
    try:
        return time.mktime(time.strptime(str(text)[:19], fmt))
    except (ValueError, TypeError, OverflowError):
        return 0.0


def ago(then: float, now: float | None = None) -> str:
    """"just now", "3 min ago", "2 h ago", "yesterday", "3 Sep"."""
    if not then:
        return ""
    gap = (time.time() if now is None else now) - then
    if gap < 60:
        return "just now"
    if gap < 3600:
        return f"{int(gap // 60)} min ago"
    if gap < 86400:
        return f"{int(gap // 3600)} h ago"
    if gap < 2 * 86400:
        return "yesterday"
    return time.strftime("%d %b", time.localtime(then)).lstrip("0")


def words_learned() -> int | None:
    """How many corrections the vocabulary holds — the count only."""
    import json
    try:
        with paths.VOCAB_FILE.open(encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    entries = data.get("corrections") if isinstance(data, dict) else None
    return len(entries) if isinstance(entries, list) else None


def first_words(text: str, most: int) -> str:
    words = str(text or "").split()
    return " ".join(words) if len(words) <= most else " ".join(words[:most]) + " …"


def change_segments(text: str, changes: list) -> tuple[list[dict], int]:
    """A proposal as what the row draws, in sentence order: contexts and
    changes — {"t": "ctx", "s": ...} and {"t": "chg", "heard", "meant"} —
    with every change in its place (dashboard._change_runs, the figure
    the owner asked for on 2026-09-21). The contexts stop at the
    sentence's own ends ("from point to point", his rule of 2026-09-07)
    and at _CONTEXT_WORDS; the page's CSS cuts whatever still does not
    fit. Returns (segments, how many changes are drawn)."""
    import vocab as vocab_mod
    flat = " ".join(str(text or "").split())
    starts = [m.start() for m in vocab_mod._WORD.finditer(flat)]
    tw = vocab_mod.words(flat)
    raw = [flat[s:(starts[k + 1] if k + 1 < len(starts) else len(flat))].strip()
           for k, s in enumerate(starts)]
    low = [w.lower() for w in tw]
    placed: list = []
    for c in changes:
        heard = " ".join(str(c.get("before") or "").split())
        meant = " ".join(str(c.get("after") or "").split())
        if not heard or not meant or str(c.get("kind")) == "drop":
            continue
        span, i1, i2 = c.get("span"), None, None
        if isinstance(span, (list, tuple)) and len(span) == 2:
            try:
                i1, i2 = int(span[0]), int(span[1])
            except (TypeError, ValueError):
                i1 = i2 = None
            if i1 is not None and not (0 <= i1 < i2 <= len(tw)):
                i1 = i2 = None
        if i1 is None:
            hw = [w.lower() for w in vocab_mod.words(heard)]
            for k in range(len(low) - len(hw) + 1):
                if hw and low[k:k + len(hw)] == hw:
                    i1, i2 = k, k + len(hw)
                    break
        if i1 is None:
            i1 = i2 = len(tw)
        placed.append((i1, i2, heard, meant))
    placed.sort(key=lambda t: t[0])
    kept, end = [], 0
    for i1, i2, heard, meant in placed:
        if i1 >= end:
            kept.append((i1, i2, heard, meant))
            end = max(end, i2)
    if not kept:
        return [{"t": "ctx", "s": summary.first_sentence(text)}], 0

    def stop(word: str) -> bool:
        return bool(word) and word[-1] in summary.STOPS

    head = raw[:kept[0][0]]
    for k in range(len(head) - 1, -1, -1):
        if stop(head[k]):
            head = head[k + 1:]
            break
    tail = raw[kept[-1][1]:]
    for k, word in enumerate(tail):
        if stop(word):
            tail = tail[:k + 1]
            break
    segs: list[dict] = []
    if head:
        cut = len(head) > _HEAD_WORDS
        piece = " ".join(head[-_HEAD_WORDS:])
        segs.append({"t": "ctx", "s": ("… " + piece) if cut else piece})
    for n, (i1, i2, heard, meant) in enumerate(kept):
        if n:
            between = raw[kept[n - 1][1]:i1]
            if len(between) > _BETWEEN_WORDS:
                half = _BETWEEN_WORDS // 2
                between = between[:half] + ["…"] + between[-half:]
            if between:
                segs.append({"t": "ctx", "s": " ".join(between)})
        segs.append({"t": "chg", "heard": heard, "meant": meant})
    if tail:
        cut = len(tail) > _CONTEXT_WORDS
        piece = " ".join(tail[:_CONTEXT_WORDS])
        segs.append({"t": "ctx", "s": (piece + " …") if cut else piece})
    return segs, len(kept)


def _phone_on(reply) -> bool:
    """The footer's "phone live": the phone's door is open."""
    info = (reply or {}).get("phone")
    return bool(isinstance(info, dict) and info.get("on"))


def copy_text(text: str, secret: bool = False) -> bool:
    """Put text on the clipboard from this window's process (the Tk desk's
    clipboard_append). A secret — the recovery key — is marked for
    Windows to keep out of the clipboard history and the cloud clipboard
    (the three formats Microsoft documents for password managers), which
    the Tk desk never did."""
    try:
        import win32clipboard
        import win32con

        import injector
    except Exception:                     # noqa: BLE001
        return False
    # the desk process's own clipboard queue (AGENTS: injector._board_lock)
    # — Said's copy and this one are two threads of the same window
    with injector.board_held():
        return _copy_into(win32clipboard, win32con, text, secret)


def _copy_into(win32clipboard, win32con, text: str, secret: bool) -> bool:
    for _ in range(10):
        try:
            win32clipboard.OpenClipboard()
            break
        except Exception:                 # noqa: BLE001 — another program has it
            time.sleep(0.03)
    else:
        return False
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, str(text))
        if secret:
            for name, value in (("ExcludeClipboardContentFromMonitorProcessing", b"\0"),
                                ("CanIncludeInClipboardHistory", b"\0\0\0\0"),
                                ("CanUploadToCloudClipboard", b"\0\0\0\0")):
                win32clipboard.SetClipboardData(
                    win32clipboard.RegisterClipboardFormat(name), value)
        return True
    except Exception:                     # noqa: BLE001
        return False
    finally:
        try:
            win32clipboard.CloseClipboard()
        except Exception:                 # noqa: BLE001
            pass


def _words_of(e: Exception) -> str:
    """What a failure may say on the page: the words of an error this app
    writes for the person (sb.AccountError, updates.UpdateError), the
    type of anything else — never a path or a traceback."""
    for module, name in (("sb", "AccountError"), ("updates", "UpdateError")):
        cls = getattr(sys.modules.get(module), name, None)
        if cls is not None and isinstance(e, cls):
            return str(e)[:200]
    return type(e).__name__


# ------------------------------------------------------------- the model


def _thumb_uri(image) -> str:
    """A picture as the small PNG data URI the report's preview shows."""
    try:
        import base64
        import io
        small = image.copy()
        small.thumbnail((REPORT_THUMB_PX, REPORT_THUMB_PX))
        buf = io.BytesIO()
        small.save(buf, "PNG")
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:                     # noqa: BLE001 — a thumbnail is a bonus
        return ""


def _verb(do) -> str:
    """A press's name as app.log may print it: the desk's own verbs are
    short dotted words, and anything else the page sent is not echoed."""
    do = str(do)
    return do if len(do) <= 40 and all(c.isascii() and (c.isalnum() or c in "._")
                                       for c in do) else "a press"


def failure_reason(e: BaseException) -> str:
    """Why a press failed, for app.log: the exception's type, the OS's own
    words and number for an OSError, and where it was raised. Never
    str(e): a message can carry a word of his (a proposal's, a report's
    line) or a whole path, and app.log quotes neither (D8)."""
    parts = [type(e).__name__]
    if isinstance(e, OSError):
        number = getattr(e, "winerror", None) or e.errno
        if number:
            parts.append(f"error {number}")
        if e.strerror:
            parts.append(str(e.strerror)[:80])
    tb = e.__traceback__
    while tb is not None and tb.tb_next is not None:
        tb = tb.tb_next
    if tb is not None:
        parts.append(f"at {Path(tb.tb_frame.f_code.co_filename).name}:{tb.tb_lineno}")
    return ", ".join(parts)


class Model:
    """Home, as data, and what its buttons do. One per window; the
    page's calls arrive on threads of their own, so every public method
    holds the lock."""

    def __init__(self, send=None) -> None:
        self._send = send or control.send
        self._lock = threading.RLock()
        self.status: dict = {}
        self.running = False
        self.phone_live = False
        self._silent_since: float | None = None
        self._busy_until = 0.0
        self._log: list = []
        self._log_stamp = None
        self._capture_seen = None
        #: notification ids a ✕ here took off, until the file agrees
        self._gone: set = set()
        #: consents he said Not now to, and the last key-less press he
        #: waved away — this window's memory, as in the Tk desk
        self._consent_later: set = set()
        #: the last `review_absorb` sent (a test joins it)
        self.absorb: threading.Thread | None = None
        self._needs_key_later = 0.0
        #: a store's rows, kept until its file (or the minute, which the
        #: "3 min ago" words move with) changes: the proposals were 5.6 ms
        #: of a 13 ms poll, read and tokenised again every 800 ms
        self._kept: dict[str, tuple] = {}
        #: the report sheet while it is up (report.open .. report.close):
        #: the screen as it was a moment before, in memory only
        self._report: dict | None = None
        #: reports the report key left for their preview that this window
        #: has put up (dashboard._previewed): once per report, and the
        #: problems.json it last looked in, so a poll reads it only when
        #: it changed
        self._previewed: set[str] = set()
        self._waiting_stamp = None
        #: the account lock's answers on Home: the recovery key just made
        #: (memory only, never logged, until Done), the field for typing
        #: one, and "Sign out of every PC?" asked on the changed-lock row
        self._lock_fresh = ""
        self._lock_typing = False
        self._lock_asking = False
        #: Download and install, under way: the words the row says
        self._update_line = ""
        #: the landing's own sign-in, with nothing running: its line
        self._landing_line: tuple[str, str] = ("", "")
        self._signing = False
        #: sb.py's word on the session when the app does not answer, and
        #: when it was asked (a DPAPI read; not every 800 ms)
        self._signed_out_seen = (0.0, False)

    def _cached(self, name: str, path: Path, build) -> list[dict]:
        try:
            st = path.stat()
            stamp = (st.st_size, st.st_mtime_ns)
        except OSError:
            stamp = None
        key = (stamp, int(time.time() // 60), frozenset(self._gone))
        kept = self._kept.get(name)
        if kept is not None and kept[0] == key:
            return kept[1]
        rows = build()
        self._kept[name] = (key, rows)
        return rows

    # -- reading

    def _poll(self) -> None:
        reply = self._send("status", timeout_ms=1200)
        if reply is None and singleton.is_running():
            if self._silent_since is None:
                self._silent_since = time.monotonic()
            reply = {"ok": True, "stage": "starting", "activity": "starting",
                     "silent_s": time.monotonic() - self._silent_since}
        else:
            self._silent_since = None
        if time.monotonic() >= self._busy_until or reply is None:
            # Within a second of a press the app may not have caught up,
            # and a status from before the press would flip the button
            # back for one frame (dashboard._refresh).
            self.phone_live = _phone_on(reply)
            self.status = reply or {}
            self.running = bool(reply) and self.status.get("stage") == "running"
        stamp = history.stamp()
        if stamp != self._log_stamp:
            self._log_stamp = stamp
            try:
                self._log = history.load(100)
            except Exception:             # noqa: BLE001 — a log being rotated
                pass

    def _keys(self) -> dict:
        keys = self.status.get("keys")
        if keys:
            return keys
        try:
            cfg = config_mod.load_layered()
        except Exception:                 # noqa: BLE001
            return {}
        return {name: getattr(cfg, name) for name, _label in config_mod.HOTKEY_FIELDS}

    def _activity(self) -> str:
        s = self.status
        starting = bool(s) and s.get("stage") == "starting"
        model = s.get("model") or "on"
        return ("ready" if starting and s.get("silent_s", 0) > 45 else
                "starting" if starting else
                "stopped" if not s else
                "off" if model == "off" and not s.get("paused") else
                "loading" if model in ("loading", "unloading") else
                s.get("activity") or "ready")

    def _bar(self) -> dict:
        s = self.status
        activity = self._activity()
        lamp, word = LOOKS.get(activity, LOOKS["ready"])
        model = s.get("model") or "on"
        uptime = s.get("uptime_s")
        awake = (s.get("awake") or {}) if self.running else {}
        # A pause outranks the model's word: the keys are dead while it
        # stands, model or no model, and this is the button that lifts it.
        run = ("Start" if not s else
               "Resume" if s.get("paused") else
               "Start" if model == "off" else
               "Loading…" if model in ("loading", "unloading") else "Pause")
        return {
            "lamp": lamp, "word": word,
            "meta": running_for(uptime) if uptime else "not running",
            "run": run,
            # Stop only while there is a model to stop (his rule of
            # 2026-09-07). Screens off asks for no model, so it stays for
            # as long as the app answers (dashboard._paint_bar_buttons,
            # his word of 2026-11-06).
            "stop": bool(s) and model not in ("off", "unloading"),
            "screens": "Screens on" if awake.get("dark") else "Screens off",
            "screens_up": self.running,
            # whether a hold key would be heard right now: Home says
            # "hold ... and speak" only then
            "hears": bool(s) and model == "on" and not s.get("paused"),
            "dev": "DEV" if paths.DEVELOPER else "",
        }

    # -- the pile

    def _notify_rows(self) -> list[dict]:
        return self._cached("notify", paths.NOTIFY_FILE, self._read_notify)

    def _review_rows(self) -> list[dict]:
        return self._cached("review", paths.REVIEW_FILE, self._read_review)

    def _read_notify(self) -> list[dict]:
        try:
            import notify as notify_mod
            store = notify_mod.Store(paths.NOTIFY_FILE)
            unread = [i for i in store.recent(30) if not i.get("seen")]
        except Exception:                 # noqa: BLE001 — absent or broken
            return []
        if self._gone:
            self._gone &= {i.get("id") for i in unread}
            unread = [i for i in unread if i.get("id") not in self._gone]
        rows = []
        for item in unread:
            ident = item.get("id")
            at = stamp_of(item.get("at", ""), "%Y-%m-%dT%H:%M:%S")
            who = str(item.get("label") or item.get("source") or "")
            body = " ".join(str(item.get("body") or "").split())[:600]
            title = " ".join(str(item.get("title") or "").split())[:200]
            rows.append({
                "id": f"notify:{ident}", "kind": "notify", "at": at,
                "source": str(item.get("source") or ""),
                # only a request for input waits on him; a finish is news
                "asks": str(item.get("kind") or "info") == "input",
                "tone": {"done": "ok", "input": "q", "error": "bad"}.get(
                    str(item.get("kind") or "info"), "q"),
                "glyph": "bell",
                "title": title or who or "A message",
                "meta": "  ·  ".join(b for b in (who if title else "", ago(at)) if b),
                "text": body or title, "rtl": is_rtl(body or title),
                "buttons": [{"label": "Go there", "tone": "quiet",
                             "act": "notify.open", "arg": ident},
                            {"label": "✕", "tone": "close",
                             "act": "notify.dismiss", "arg": ident}],
            })
        return rows

    def _read_review(self) -> list[dict]:
        try:
            import review as review_mod
            pending = review_mod.Store(paths.REVIEW_FILE).pending()
        except Exception:                 # noqa: BLE001
            return []
        rows = []
        for item in pending:
            sid = str(item.get("id", ""))
            at = stamp_of(item.get("when", ""), "%Y-%m-%d %H:%M:%S")
            changes = [c for c in (item.get("changes") or []) if isinstance(c, dict)]
            heard_text = " ".join(str(item.get("text") or "").split())
            proposed = " ".join(str(item.get("proposed") or "").split()) or heard_text
            row = {"id": f"review:{sid}", "kind": "review", "at": at,
                   "tone": "q", "glyph": "edit", "title": "Second reading",
                   "rtl": is_rtl(heard_text or proposed),
                   # No, then Yes: Yes is the right-hand one, as on the
                   # card and the shelf (review_card's ONE DECISION,
                   # 2026-11-27)
                   "buttons": [{"label": "No", "tone": "quiet",
                                "act": "review.rejected", "arg": sid},
                               {"label": "Yes", "tone": "primary",
                                "act": "review.accepted", "arg": sid}]}
            count = (f"{count_word(len(changes)).lower()} word"
                     f"{'' if len(changes) == 1 else 's'}")
            first = changes[0] if changes else {}
            why = " ".join(str(first.get("why") or "").split())
            if not changes:
                row.update(meta=ago(at), text=summary.first_sentence(proposed))
            elif not str(first.get("after") or "").strip() or str(first.get("kind")) == "drop":
                goes = first_words(" ".join(str(first.get("before") or "").split()), 5)
                where = self._sentence_around(heard_text, goes.split(" …")[0])
                row.update(meta=f"{count} to delete  ·  {ago(at)}",
                           segs=[{"t": "drop", "s": goes}, {"t": "ctx", "s": where}],
                           text=where, note=why)
            else:
                segs, shown = change_segments(heard_text, changes)
                left = len(changes) - shown
                row.update(meta=f"{count} changed  ·  {ago(at)}", segs=segs,
                           text=heard_text,
                           note="  ·  ".join(b for b in (
                               why, f"and {count_word(left).lower()} more change"
                                    f"{'' if left == 1 else 's'} in the sentence"
                               if left else "") if b))
            rows.append(row)
        return rows

    @staticmethod
    def _sentence_around(text: str, word: str) -> str:
        for piece in summary.sentences(text):
            if word and word in piece:
                return piece
        return summary.first_sentence(text)

    @staticmethod
    def _consents_asking() -> list[str]:
        """The gates whose words changed since he said yes (privacy.stale)."""
        try:
            import privacy
            privacy.configure(config_mod.load_layered())
            return list(privacy.stale())
        except Exception:                 # noqa: BLE001
            return []

    def _consent_rows(self) -> list[dict]:
        try:
            import consent_card as cc
            import privacy
            privacy.configure(config_mod.load_layered())
            stale = [k for k in privacy.stale() if k not in self._consent_later]
        except Exception:                 # noqa: BLE001
            return []
        rows, now = [], self._stamp()
        for asked in cc.asked_again(stale):
            arg = ",".join(asked["kinds"])
            rows.append({
                "id": f"consent:{asked['kinds'][0]}", "kind": "consent", "at": now + 3,
                "tone": "warn", "glyph": "globe",
                "title": asked["title"], "meta": "the words changed",
                "text": asked["text"], "rtl": False, "note": asked["note"],
                "buttons": [{"label": "Turn on", "tone": "primary",
                             "act": "consent.on", "arg": arg},
                            {"label": "Not now", "tone": "quiet",
                             "act": "consent.later", "arg": arg}],
            })
        return rows

    def _needs_key_rows(self) -> list[dict]:
        words = {"translate": ("Translate", "translate_hotkey"),
                 "punctuate": ("Punctuate", "punctuate_hotkey")}
        needs = (self.status.get("needs_key") or {}) if self.running else {}
        pressed = {f: float(t) for f, t in needs.items()
                   if f in words and float(t) > self._needs_key_later}
        if not pressed:
            return []
        keys = self._keys()
        named = []
        for feature in ("translate", "punctuate"):
            if feature in pressed:
                word, field = words[feature]
                binding = str(keys.get(field) or "")
                named.append(f"{word} ({pretty_key(binding)})" if binding else word)
        when = max(pressed.values())
        return [{
            "id": "keys", "kind": "keys", "at": when, "tone": "warn", "glyph": "key",
            "title": "Your cloud keys", "meta": ago(when),
            "text": f"{' and '.join(named)} {'needs' if len(named) == 1 else 'need'} "
                    "a free cloud key — Gemini or Groq",
            "rtl": False,
            "note": (f"Pressed at {time.strftime('%H:%M', time.localtime(when))}; your text "
                     "was left as it was. A key takes a minute, with no credit card."),
            # Add a key is a way in, not a press: Settings > Privacy in
            # this window (dashboard._needs_key_go), where YOUR CLOUD KEYS is
            "buttons": [{"label": "Add a key", "tone": "primary", "act": "",
                         "go": "settings/privacy"},
                        {"label": "Not now", "tone": "quiet", "act": "keys.later", "arg": when}],
        }]

    def _update_release(self):
        """(updates.status(), the release it offers) — or (None, None)
        when there is nothing to offer: no newer version, the Store
        channel, the check off, offline (dashboard._waiting_update)."""
        try:
            import updates
            s = updates.status()
        except Exception:                 # noqa: BLE001
            return None, None
        rel = s.get("available")
        if rel is None or s.get("mode") in ("store", "off", "offline"):
            return None, None
        return s, rel

    @staticmethod
    def _too_old_for(release) -> bool:
        """11.10: this copy's files are too old for the release
        (dashboard._too_old_for)."""
        try:
            import migrations
            return bool(migrations.too_old_for(release.min_config_version))
        except Exception:                 # noqa: BLE001
            return False

    def _update_rows(self) -> list[dict]:
        """dashboard._waiting_update, with its buttons: Download and
        install (never in the checkout, which pulls), or the winget
        one-liner on that channel, or — for the one release this copy
        cannot go straight to — its notes."""
        s, rel = self._update_release()
        if rel is None:
            return []
        row = {"id": "update", "kind": "update", "at": self._stamp(), "tone": "q",
               "glyph": "download", "title": "A newer version", "meta": "", "rtl": False}
        if not getattr(rel, "checked", False) and not s.get("winget_command"):
            # the feed's signature did not verify (updates.py): news, never
            # a download — the website is the way to it
            import updates
            row.update(tone="warn",
                       text=f"DeskIT {rel.version} is out. {updates.UNCHECKED_WORDS}",
                       note="Your copy keeps working as it is.",
                       buttons=[{"label": "Open the website", "tone": "primary",
                                 "act": "update.site"}])
            return [row]
        if self._too_old_for(rel):
            row.update(tone="warn",
                       text=f"DeskIT {rel.version} is available, but this copy's settings are "
                            f"too old to go straight to it — install the intermediate version "
                            f"the release notes name first.",
                       note="Your data folder is untouched either way.",
                       buttons=[{"label": "Release notes", "tone": "primary",
                                 "act": "update.notes"}])
            return [row]
        when = f", {rel.published[:10]}" if rel.published else ""
        buttons: list[dict] = []
        if self._update_line:
            pass                          # under way: the line says how far
        elif s.get("winget_command"):
            buttons.append({"label": "Copy the winget command", "tone": "primary",
                            "act": "update.winget"})
        elif not paths.DEVELOPER:
            buttons.append({"label": "Download and install", "tone": "primary",
                            "act": "update.install"})
        row.update(text=f"DeskIT {rel.version} is available ({rel.size / 1_048_576:.0f} MB"
                        f"{when}) — you have {s.get('running', '')}.",
                   note=self._update_line or self._update_failed
                        or "Downloaded from GitHub and checked against its SHA-256 before the "
                           "installer runs; your data folder is untouched.",
                   buttons=buttons)
        return [row]

    def _hardware_rows(self) -> list[dict]:
        """dashboard._waiting_hardware, with its buttons: each step runs
        in a process of its own (launch.run_step — `main.py
        --download-model` or `--install-pack gpu`), as the Tk desk's do."""
        rows, now = [], self._stamp()
        dl = self.status.get("downloads") if self.running else None
        downloading = False
        if dl and dl.get("state") in ("running", "waiting"):
            parts = dl.get("parts") or {}
            downloading = "model" in parts
            pct = int(round(float(dl.get("fraction") or 0) * 100))
            why = " ".join(str(dl.get("why") or "").split())
            if dl.get("offline"):
                text = "Downloading app parts — waiting for the connection"
            elif why:
                # a part failed and waits for its retry (a certificate that
                # could not be checked, say): its reason, not a % that stands
                text = f"Downloading app parts — trying again: {why}"
            else:
                text = f"Downloading app parts — {pct}%"
            rows.append({
                "id": "downloads", "kind": "hardware", "at": now, "tone": "q", "glyph": "chip",
                "title": "This computer", "meta": "",
                "text": text,
                "rtl": False,
                "note": ("Once, in the background. Dictation starts the moment the "
                         "Hebrew model lands." if parts.get("model") not in (None, "done")
                         else "Once, in the background — nothing to press."),
                "buttons": []})
        try:
            import hardware as hardware_mod
            changed = str(hardware_mod.recorded().get("tier_changed") or "")
        except Exception:                 # noqa: BLE001
            changed = ""
        if not paths.PORTABLE:
            try:
                import models as models_mod
                model_name = config_mod.load_layered().local.model
                model = models_mod.state(model_name)
            except Exception:             # noqa: BLE001
                models_mod, model_name, model = None, "", "unknown"
            try:
                import packs as packs_mod
                pack = packs_mod.standing("gpu")
            except Exception:             # noqa: BLE001
                pack = "unknown"
            if model in ("absent", "incomplete", "stale") and not downloading:
                size, whence = "", "github.com"
                try:
                    e = models_mod.entry(model_name)
                    size = f" ({models_mod.human(e.bytes)})" if e else ""
                    whence = e.host if e else whence
                except Exception:         # noqa: BLE001
                    pass
                said = {"absent": f"The Hebrew model is not on this PC yet{size} — "
                                  "dictation waits for it.",
                        "incomplete": "The Hebrew model's download did not finish — "
                                      "it continues from where it stopped.",
                        "stale": "The Hebrew model on this PC is from an older "
                                 "release — download the new one."}[model]
                rows.append({
                    "id": "model", "kind": "hardware", "at": now, "tone": "warn",
                    "glyph": "chip", "title": "This computer", "meta": "", "text": said,
                    "rtl": False,
                    "note": f"Downloaded once, from {whence}, into the app's folder.",
                    "buttons": [{"label": "Download" if model == "absent" else "Continue",
                                 "tone": "primary", "act": "hardware.model"}]})
            if pack.startswith("failed:"):
                rows.append({
                    "id": "pack", "kind": "hardware", "at": now, "tone": "bad",
                    "glyph": "chip", "title": "This computer", "meta": "",
                    "text": f"Your NVIDIA card was found but GPU speed could not start "
                            f"({pack[7:]}).",
                    "rtl": False, "note": "Dictation works on the processor meanwhile.",
                    "buttons": [{"label": "Retry", "tone": "quiet", "act": "hardware.retry"},
                                {"label": "Reinstall", "tone": "quiet",
                                 "act": "hardware.reinstall"},
                                {"label": "Remove the pack", "tone": "quiet",
                                 "act": "hardware.remove"}]})
        if changed:
            rows.append({
                "id": "tier", "kind": "hardware", "at": now, "tone": "q", "glyph": "chip",
                "title": "This computer", "meta": "",
                "text": f"Your hardware changed: DeskIT now runs {changed}.",
                "rtl": False,
                "note": "The speed settings for this tier were applied; yours were left alone.",
                "buttons": [{"label": "OK", "tone": "quiet", "act": "hardware.seen"}]})
        return rows

    def _lock_info(self) -> dict:
        """The account's lock as the app reports it, or {} when nothing
        is running or nobody is signed in (dashboard._waiting_lock)."""
        if not self.running:
            return {}
        account = self.status.get("account") or {}
        if not account.get("signed_in"):
            return {}
        return dict(account.get("lock") or {})

    def _lock_rows(self) -> list[dict]:
        """dashboard._waiting_lock and _lock_changed_rows, with their
        answers on the rows (the owner, 2026-09-21: "not outside DeskIT —
        inside, on Home"): another device asking to join, with its code
        and Approve / Not now; this PC waiting for another device of the
        account, with the code — and the recovery key typed into the row;
        a fresh recovery key, shown once, until Done; the changed lock's
        It wasn't me / It was me; and while the account has none, Make a
        recovery key, once a sync is on or the account has a phone (a lock
        held with both syncs off asks nothing: ``quiet``)."""
        lock = self._lock_info()
        if not lock:
            self._lock_typing = self._lock_asking = False
            return []
        now = self._stamp()
        rows: list[dict] = []

        def row(ident: str, at: float, tone: str, text: str, note: str,
                buttons: list[dict], title: str = "Your account", **extra) -> dict:
            return {"id": ident, "kind": "lock", "at": at, "tone": tone, "glyph": "key",
                    "title": title, "meta": "", "text": text, "rtl": False, "note": note,
                    "buttons": buttons, **extra}

        if self._lock_fresh:
            rows.append(row(
                "lock:fresh", now + 2, "warn", "keep it somewhere safe, it is shown once",
                "With it, a PC with no other device of yours at hand can open your account. "
                "Making a new one replaces it.",
                [{"label": "Copy", "tone": "primary", "act": "lock.copy"},
                 {"label": "Done", "tone": "quiet", "act": "lock.done"}],
                title="Your recovery key", code=self._lock_fresh))
        rows += self._lock_changed_rows(lock, now, row)
        for ask in lock.get("pending") or []:
            ident = str(ask.get("id") or "")
            name = str(ask.get("name") or "Another device")
            if ask.get("twins"):
                # two open requests from one PC: one of them is somebody
                # else's copy (the audit's A74) — nothing to approve
                rows.append(row(
                    f"lock:ask:{ident}", now + 1, "bad",
                    f"Two requests say they are {name} — neither can be approved",
                    f"One of them is not yours. On {name}, sign out and sign in again to "
                    "ask afresh. Nobody of yours asking right now? Settings > Account > "
                    "Sign out of every PC — it ends every session of your account, "
                    "anyone else's too.",
                    [{"label": "Not now", "tone": "quiet", "act": "lock.decline",
                      "arg": ident}]))
                continue
            rows.append(row(
                f"lock:ask:{ident}", now + 1, "warn",
                f"{name} asks to join your account — its screen must show "
                f"{ask.get('code') or '?'}",
                # two lines on Home: the rule first, what it hands over after
                f"{JOIN_ONLY_IF} It then opens what you said and your cloud keys.",
                [{"label": "Approve", "tone": "primary", "act": "lock.approve", "arg": ident},
                 {"label": "Not now", "tone": "quiet", "act": "lock.decline", "arg": ident}]))
        if lock.get("state") == "waiting":
            code = lock.get("code") or "…"
            note = ("Open the desk on your other PC, or open DeskIT on your phone. If it shows "
                    "this code, press Approve there and Same code here, in either order.")
            if lock.get("same"):
                note = ("Now press Approve there: the desk on your other PC, or DeskIT on your "
                        "phone. Until then what you said and your cloud keys stay locked.")
            if lock.get("error"):
                note = f"{lock['error']}  ·  {note}"
            if self._lock_typing:
                rows.append(row(
                    "lock:waiting", now, "warn",
                    f"Waiting for another device of yours to approve this PC — its screen must show "
                    f"{code}",
                    "Your recovery key — 24 letters and digits in six groups:",
                    [{"label": "Open", "tone": "primary", "act": "lock.recover"},
                     {"label": "Cancel", "tone": "quiet", "act": "lock.cancel"}],
                    field="recovery"))
            else:
                buttons = [{"label": "Type the recovery key", "tone": "quiet", "act": "lock.type"}]
                if not lock.get("same"):
                    buttons.insert(0, {"label": "Same code", "tone": "primary", "act": "lock.same",
                                       "arg": lock.get("code")})
                rows.append(row(
                    "lock:waiting", now, "warn",
                    (f"You pressed Same code for {code} — waiting for your other device to "
                     "approve this PC" if lock.get("same") else
                     f"Waiting for another device of yours to approve this PC — its screen must "
                     f"show {code}"), note, buttons))
        else:
            self._lock_typing = False
            if lock.get("state") == "have" and lock.get("recovery") is False \
                    and not self._lock_fresh and not lock.get("quiet"):
                rows.append(row(
                    "lock:recovery", 0.0, "q",
                    "Make a recovery key — so a new PC of yours can open your account when "
                    "this one is gone",
                    "DeskIT makes it (24 characters) and shows it once; you keep it. What you "
                    "said and your cloud keys are locked with a key only your devices hold — "
                    "without another device or the recovery key, a new PC cannot open them.",
                    [{"label": "Make a recovery key", "tone": "primary",
                      "act": "lock.recovery_new"}]))
        return rows

    def _phone_rows(self) -> list[dict]:
        """A further PC of the account: one row, and the door binds on Allow,
        so Windows' dialog follows a press (dashboard._waiting_phone)."""
        info = (self.status or {}).get("phone")
        if not isinstance(info, dict) or not info.get("ask"):
            return []
        name = str((info.get("phones") or [{}])[0].get("name") or "Your phone")
        return [{"id": "phone:allow", "kind": "phone", "at": self._stamp() + 1, "tone": "q",
                 "glyph": "phone", "title": name, "meta": "",
                 "text": "Your phone can use this PC too", "rtl": False,
                 "note": PHONE_ASK,
                 "buttons": [{"label": "Allow", "tone": "primary", "act": "phone.allow"},
                             {"label": "Not now", "tone": "quiet", "act": "phone.notnow"}]}]

    def _lock_changed_rows(self, lock: dict, now: float, row) -> list[dict]:
        """dashboard._lock_changed_rows: the account's lock changed
        somewhere else. [It was me] asks to join the new lock; [It wasn't
        me] keeps everything and then offers the way out — Put my lock
        back, and Sign out of every PC, asked here in the row (the Tk
        desk asks it on Settings > Account) and never pressed for him."""
        if lock.get("state") != "changed":
            self._lock_asking = False
            return []
        ch = lock.get("changed") or {}
        if not ch.get("refused"):
            self._lock_asking = False
            return [row(
                "lock:changed", now + 3, "bad",
                "The lock of your account changed — not on this PC. Was it you?",
                "Until you answer, what you said and your cloud keys stop syncing, both ways; "
                "this PC keeps its key. It was you: this PC asks to join the new lock — "
                "approve it from another device of yours or type the recovery key. It wasn't: "
                "nothing here changes.",
                [{"label": "It wasn't me", "tone": "primary", "act": "lock.answer", "arg": "no"},
                 {"label": "It was me", "tone": "quiet", "act": "lock.answer", "arg": "yes"}])]
        if self._lock_asking:
            return [row(
                "lock:changed", now + 3, "bad",
                "Sign out of every PC? Each one, this one too, stops dictating until you "
                "sign in on it again.",
                "It ends every session of your account, anyone else's too. Sign in again "
                "here, then put your lock back.",
                [{"label": "Sign out of every PC", "tone": "primary",
                  "act": "lock.signout_all"},
                 {"label": "Stay signed in", "tone": "quiet", "act": "lock.signout_keep"}])]
        buttons = [{"label": "Sign out of every PC", "tone": "quiet", "act": "lock.signout_ask"}]
        if ch.get("mine"):                # a key here to put back
            buttons.insert(0, {"label": "Put my lock back", "tone": "primary",
                               "act": "lock.restore"})
        return [row(
            "lock:changed", now + 3, "bad",
            "Not you — this PC kept its key. What you said and your keys stay paused",
            "Sign out of every PC ends every session of your account, anyone else's too. "
            "Sign in again here, then put your lock back — syncing starts again under this "
            "PC's key.", buttons)]

    def _banner(self) -> dict | None:
        """dashboard._lock_banner: one line over every place but Home
        while the lock needs the person (the owner, 2026-09-21: "something
        on every screen, up top") — another device asking, with Approve / Not
        now; two requests from one name, or a lock changed elsewhere,
        with the way to Home; this PC waiting, with its code. Home
        carries the same as a row, so the frame does not draw it there."""
        lock = self._lock_info()
        if not lock:
            return None
        pending = lock.get("pending") or []
        home = {"label": "Home", "tone": "quiet", "act": "", "go": "home"}
        if lock.get("state") == "changed" and not (lock.get("changed") or {}).get("refused"):
            return {"text": "The lock of your account changed — not on this PC. "
                            "Answer on Home.", "buttons": [home]}
        if pending and pending[0].get("twins"):
            name = pending[0].get("name") or "another device"
            return {"text": f"Two requests say they are {name} — neither can be approved. "
                            f"See Home.", "buttons": [home]}
        if pending:
            ask = pending[0]
            ident = str(ask.get("id") or "")
            return {"text": f"{ask.get('name') or 'Another device'} asks to join your account — "
                            f"only if you are adding it right now: its screen shows "
                            f"{ask.get('code') or '?'}",
                    "buttons": [{"label": "Approve", "tone": "primary", "act": "lock.approve",
                                 "arg": ident},
                                {"label": "Not now", "tone": "quiet", "act": "lock.decline",
                                 "arg": ident}]}
        if lock.get("state") == "waiting":
            return {"text": f"Waiting for another device of yours to approve this PC — its "
                            f"screen must show {lock.get('code') or '…'}",
                    "buttons": [] if lock.get("same") else [home]}
        return None

    def _stamp(self) -> float:
        """The one "now" of this read of the pile. Rows that are about
        the present (a consent, the lock, the update, this computer) are
        stamped with it, so two of them tie the same way on every poll —
        each stamping its own time.time() swapped the update row and the
        model row between reads whenever the clock did or did not move
        between them (probed 2026-10-24)."""
        return self._now or time.time()

    _now = 0.0

    def pile(self) -> list[dict]:
        self._now = time.time()
        items: list[dict] = []
        for part in (self._consent_rows, self._lock_rows, self._phone_rows, self._update_rows,
                     self._needs_key_rows, self._hardware_rows, self._notify_rows,
                     self._review_rows):
            try:
                # copies: the lit button is decided below, per pile, and a
                # kept row must not carry one pile's decision into the next
                items += [{**row, "buttons": [dict(b) for b in row.get("buttons", ())]}
                          for row in part()]
            except Exception as e:        # noqa: BLE001 — one source, not the page
                log.warning("web desk: %s failed: %s", part.__name__, type(e).__name__)
        if any(r["kind"] == "lock" for r in items):
            # the app's own knock for the same question is the lock row's
            items = [r for r in items
                     if not (r["kind"] == "notify" and r.get("source") == "account")]
        items.sort(key=lambda r: r.get("at", 0.0), reverse=True)
        # ONE LIT BUTTON ACROSS THE PILE: the newest keeps it, every later
        # primary is drawn quiet and still answers the same way
        lit = False
        for row in items:
            for b in row.get("buttons", ()):
                if b["tone"] == "primary":
                    if lit:
                        b["tone"] = "quiet"
                    lit = True
        return items

    # -- the rest of Home

    def _last_capture(self):
        try:
            # resolved the way capture.py saves into it: the default is
            # "{pictures}/DeskIT", and as a bare Path that folder never
            # existed, so a copy on the default never showed a picture
            named = str(getattr(config_mod.load_layered().capture, "folder", "") or "")
            folder = paths.resolve_folder(named) if named else None
        except Exception:                 # noqa: BLE001
            return None
        if not folder or not folder.is_dir():
            return None
        try:
            seen = (str(folder), folder.stat().st_mtime_ns, time.strftime("%Y-%m-%d"))
        except OSError:
            return None
        if self._capture_seen is not None and self._capture_seen[0] == seen:
            return self._capture_seen[1]
        try:
            shots = [f for f in folder.iterdir()
                     if f.is_file() and f.suffix.lower() in CAPTURE_SUFFIXES]
        except OSError:
            return None
        found = None
        if shots:
            stamps = {f: f.stat().st_mtime for f in shots}
            newest = max(shots, key=stamps.__getitem__)
            midnight = time.mktime(time.strptime(time.strftime("%Y-%m-%d"), "%Y-%m-%d"))
            found = (newest, stamps[newest], sum(1 for f in shots if stamps[f] >= midnight))
        self._capture_seen = (seen, found)
        return found

    #: how far back _said_today reads on a day the page's hundred events do
    #: not reach the start of: his busiest day held 114 dictations (the
    #: 2026-11-09 audit), and the hundred events are every kind together
    TODAY_MOST = 2000

    def _said_today(self) -> int:
        """Today's dictations. The page holds the last hundred events of
        every kind, so on a day busier than that a count of them stopped
        at whatever share of the day fit — the Said door said fewer than
        were said. Read further back then, once per change of the log."""
        today = time.strftime("%Y-%m-%d")
        key = (self._log_stamp, today, len(self._log))
        if self._said_seen is not None and self._said_seen[0] == key:
            return self._said_seen[1]
        events = self._log
        if len(events) >= 100 and events[-1].when.strftime("%Y-%m-%d") == today:
            try:
                events = history.load(self.TODAY_MOST)
            except Exception:             # noqa: BLE001 — a log being rotated
                pass
        n = sum(1 for e in events
                if e.kind == "dictation" and e.when.strftime("%Y-%m-%d") == today)
        self._said_seen = (key, n)
        return n

    _said_seen = None

    def _rest(self) -> list[dict]:
        """The rest of the DAY: what he said, took and looked up today.
        It showed the newest of each whatever its date, so a quiet day
        read as a picture from 2026-10-24 beside "0 today" and yesterday's
        lookup (the 2026-11-09 audit). A line with nothing from today is
        not drawn; the page says so when none is."""
        today = time.strftime("%Y-%m-%d")
        lines = []
        said = next((e for e in self._log if e.kind == "dictation"), None)
        if said is not None and said.when.strftime("%Y-%m-%d") == today:
            lines.append({"label": "Said", "when": said.when.strftime("%H:%M"),
                          "text": said.text or "", "rtl": is_rtl(said.text),
                          "meta": f"{self._said_today()} today", "go": "Said"})
        took = self._last_capture()
        if took is not None and time.strftime("%Y-%m-%d", time.localtime(took[1])) == today:
            path, when, day = took
            lines.append({"label": "Took", "when": time.strftime("%H:%M", time.localtime(when)),
                          "text": f"{path.name}  ·  in {path.parent.name}\\", "rtl": False,
                          "meta": f"{day} today", "act": "open.capture"})
        looked = next((e for e in self._log if e.kind == "lookup"), None)
        if looked is not None and looked.when.strftime("%Y-%m-%d") == today:
            text = looked.text or looked.source or ""
            lines.append({"label": "Looked up", "when": looked.when.strftime("%H:%M"),
                          "text": text, "rtl": is_rtl(text), "meta": "—", "go": "Said"})
        return lines

    #: the rows of the pile whose answer is on the Settings place: the
    #: update (About), the model and the graphics card (Dictation), a
    #: missing cloud key (Privacy)
    SETTINGS_KINDS = ("update", "hardware", "keys")

    def _doors(self, items: list[dict]) -> list[dict]:
        """Each door's number is what its place holds NOW. Keys said
        len(HOTKEY_FIELDS) and Settings len(TABS) — 16 and 8 on every
        day of the year, and 16 was not even true: a key turned off is
        not lit on the board (the 2026-11-09 audit). Keys counts the
        bindings set, which is what the board lights (keycaps.bindings
        skips an empty one); Settings counts what waits for him there."""
        learned = words_learned()
        proposals = sum(1 for i in items if i["kind"] == "review")
        tail = ("the words it has learned" if learned is None
                else f"the {learned} words learned so far")
        bound = sum(1 for raw in self._keys().values() if str(raw or "").strip())
        waiting = sum(1 for i in items if i["kind"] in self.SETTINGS_KINDS and asks(i))
        return [
            {"place": "Corrections", "glyph": "edit", "n": proposals, "w": "corrections",
             "note": (f"waiting for a yes or no, and {tail}" if proposals
                      else f"nothing to look at, and {tail}")},
            {"place": "Said", "glyph": "history", "n": self._said_today(), "w": "said today",
             "note": "the last hundred of them, with the search over them"},
            {"place": "Keys", "glyph": "keyboard", "n": bound,
             "w": "keys", "note": "every one of them lit on a drawn keyboard"},
            {"place": "Settings", "glyph": "settings", "n": waiting, "w": "to look at",
             "note": ("waiting there, and everything you can change, in plain words"
                      if waiting else
                      "nothing waiting, and everything you can change, in plain words")},
        ]

    def _strip(self) -> dict:
        awake = (self.status.get("awake") or {}) if self.running else {}
        if not self.running:
            sentence = "Nothing is running, so nothing is holding the machine awake."
        elif awake.get("dark"):
            since = awake.get("since") or awake.get("hold_since")
            sentence = (f"The screens are off since "
                        f"{time.strftime('%H:%M', time.localtime(since))}. The machine "
                        "stays awake." if since else
                        "The screens are off. The machine stays awake.")
        elif awake.get("held"):
            sentence = "The machine stays awake while this runs."
        else:
            sentence = "The machine sleeps on its own timer."
        model = self.status.get("model") or "on"
        if self.running and model != "on" and not self.status.get("paused"):
            sentence = ("The model is off — every key that needs no model works; "
                        "Start loads it again." if model == "off" else
                        "The model is loading — every key that needs no model "
                        "already works.")
        facts = [f"DeskIT {paths.DEV_TAG} {version.VERSION}".replace("  ", " ")]
        if version.BRANCH:
            facts.append(f"running {version.BRANCH}")
        learned = words_learned()
        if learned is not None:
            facts.append(f"{learned} words learned")
        return {"awake": sentence, "phone": self.phone_live, "facts": facts}

    def _head(self, items: list[dict]) -> tuple[str, str]:
        """The title counts what ASKS (see asks()); the line under it
        says whether what he can see is all of the pile, finishes and
        all, which stay in it."""
        count = len(items)
        wanted = sum(1 for i in items if asks(i))
        told = count - wanted             # here to read, asking nothing
        head = ("Nothing is waiting." if not count else
                "Nothing wants an answer." if not wanted else
                f"{count_word(wanted)} thing{'' if wanted == 1 else 's'} "
                f"want{'s' if wanted == 1 else ''} an answer.")
        extra = count - PILE_CAP
        more = f"{count_word(told).lower()} more to read"
        sub = ("Nothing else on the desk needs you right now." if not count else
               f"The newest {count_word(PILE_CAP).lower()} are here, and "
               f"{count_word(extra).lower()} more {'is' if extra == 1 else 'are'} waiting."
               if count > PILE_CAP else
               ("It is here, and nothing else needs you right now." if count == 1 else
                "They are all here, and nothing else needs you right now.") if not told else
               (f"{count_word(count)} thing{'' if count == 1 else 's'} "
                f"{'is' if count == 1 else 'are'} here to read, and nothing else needs you "
                f"right now.") if not wanted else
               f"{'It is' if wanted == 1 else 'They are'} here with {more}, and nothing "
               f"else needs you right now.")
        return head, sub

    def _held(self) -> str:
        info = (self.status.get("notify") or {}) if self.running else {}
        try:
            held = int(info.get("held") or 0)
        except (TypeError, ValueError):
            held = 0
        return (f"{held} finish{'es' if held > 1 else ''} held until the session that "
                "sent them goes quiet. They will arrive here, not on your screen."
                if held else "")

    # -- the report sheet (dashboard._report, _file_report, _report_preview)

    @staticmethod
    def _problems_cfg():
        try:
            cfg = config_mod.load_layered()
        except Exception:                 # noqa: BLE001
            return None, None
        return cfg, getattr(cfg, "problems", None)

    @staticmethod
    def _last_dictation() -> tuple[dict | None, float]:
        """The recording a report is probably about — the newest wav in
        recent\\ (dashboard._last_dictation: the status pipe carries only
        when-and-how-long, so the evidence comes off the disk) — and when
        it was made."""
        try:
            wavs = [(p.stat().st_mtime, p) for p in paths.RECENT_DIR.glob("*.wav")]
        except OSError:
            return None, 0.0
        if not wavs:
            return None, 0.0
        when, newest = max(wavs)
        return {"wav": str(newest)}, when

    def _report_open(self) -> str:
        """Report a problem: THE SCREEN FIRST, before there is a sheet to
        photograph (dashboard._report, main._problem_ask) — the press
        lands here before the page draws the sheet, so the picture is
        the desk and whatever is around it as they were. Grabbed now,
        encoded to JPEG on a thread of its own (350 ms of LANCZOS at
        4480x1440, which the sheet need not wait for); kept in this
        process's memory and written nowhere unless the report is sent."""
        cur = self._report
        if cur is not None and cur.get("item") and cur.get("stage") in ("waiting", "consent"):
            # a report already filed is up (the key's, or this desk's at its
            # consent): a new sheet over it would drop it unanswered, and
            # _previewed means it would not come back in this window
            return "a report is waiting for its answer on Home — Send or Keep it first"
        cfg, pcfg = self._problems_cfg()
        if pcfg is not None and not getattr(pcfg, "enabled", True):
            return "[problems] enabled is false — nothing is being reported or written"
        image = None
        if getattr(pcfg, "shot", True):
            try:
                from PIL import ImageGrab
                image = ImageGrab.grab(all_screens=True).convert("RGB")
            except Exception as e:        # noqa: BLE001 — a report with no picture is a report
                log.debug("could not photograph the screen for a report: %s", type(e).__name__)
        last, made = self._last_dictation()
        report = {"stage": "write", "image": image, "jpeg": None, "last": last,
                  "made": made, "item": "", "since": 0.0, "done": None, "preview": None,
                  "max_side": int(getattr(pcfg, "max_side_px", 0) or 1344)}
        if image is not None:
            def encode() -> None:
                try:
                    import visual_qa as visual_qa_mod
                    report["jpeg"] = visual_qa_mod.encode_jpeg(image, report["max_side"])
                except Exception as e:    # noqa: BLE001
                    log.debug("could not encode the report's picture: %s", type(e).__name__)
            report["encoder"] = threading.Thread(target=encode, daemon=True,
                                                 name="report-shot")
            report["encoder"].start()
        self._report = report
        return ""

    def _report_jpeg(self) -> bytes | None:
        report = self._report or {}
        encoder = report.get("encoder")
        if encoder is not None:
            encoder.join(5)
        return report.get("jpeg")

    def _report_when(self) -> str:
        made = (self._report or {}).get("made") or 0.0
        if not made:
            return ""
        same_day = time.strftime("%Y-%m-%d", time.localtime(made)) == time.strftime("%Y-%m-%d")
        return time.strftime("%H:%M" if same_day else "%d %b, %H:%M",
                             time.localtime(made)).lstrip("0")

    def _report_attach(self, attach: bool) -> dict:
        """The single switch as problems.ATTACH's four toggles: the
        recording, its words and the picture go together or not at all;
        the settings snapshot (model names and switches, never a key —
        problems.env's whitelist) always, as attach_defaults has it."""
        report = self._report or {}
        return {"shot": bool(attach and report.get("image") is not None),
                "recording": bool(attach and report.get("last")),
                "transcript": bool(attach and report.get("last")),
                "settings": True}

    def _report_view(self) -> dict | None:
        """What the page draws of the sheet — words and flags, never the
        picture's bytes (its thumbnail rides only with a preview)."""
        report = self._report
        if report is None:
            return None
        if report["stage"] == "sending":
            self._report_settle()
        has_shot = report.get("image") is not None
        has_said = bool(report.get("last"))
        when = self._report_when()
        if has_said and has_shot:
            label = "Attach my last dictation and a picture of the screen"
            on = (f"Sends what you said at {when} (words and sound) and your screen from "
                  "a moment ago.")
        elif has_said:
            label, on = "Attach my last dictation", \
                f"Sends what you said at {when} (words and sound)."
        elif has_shot:
            label, on = "Attach a picture of the screen", "Sends your screen from a moment ago."
        else:
            label = on = ""
        import problems
        view = {"stage": report["stage"], "attach": label, "on": on,
                "off": "Sends only what you typed, with this copy's version and settings.",
                "limit": int(problems.TEXT_MAX), "done": report.get("done"),
                "preview": report.get("preview")}
        if report["stage"] == "waiting":
            view["item"] = str(report.get("item") or "")
        if report["stage"] == "consent":
            import consent_card as cc
            card = cc.card_for("report_upload")
            blocks = dict(cc.TEXTS["report_upload"].get("blocks") or ())
            view["consent"] = {
                "title": card.get("title") or cc.TEXTS["report_upload"]["title"],
                "lines": [{"k": k, "v": str(blocks[k])}
                          for k in (cc.WHAT, cc.WHOM, cc.ACCOUNT, cc.OFF) if blocks.get(k)]}
        return view

    def _report_item(self, text: str, attach: bool) -> dict:
        """The report as it would be stored, for a preview made before
        anything is filed (problems.sizes_before_filing's own idea)."""
        import problems
        cfg, _pcfg = self._problems_cfg()
        report = self._report or {}
        last = report.get("last") if attach else None
        item = {"kind": "wrong" if attach else "other", "where": REPORT_WHERE,
                "text": str(text), "shot": "", "dictation": {}, "env": {}}
        try:
            item["dictation"] = problems.dictation(last, paths.DATA_DIR)
            item["env"] = problems.env(cfg)
        except Exception:                 # noqa: BLE001
            pass
        return item

    def _report_preview(self, text: str, attach: bool) -> dict:
        """dashboard._report_preview, before filing: each piece that
        would leave with its size, and the exact row (problems.payload,
        through the redactor), so what is shown is what the outbox would
        carry. Read-only: the sheet's own text and switch are what
        change it."""
        import problems
        import problem_card
        toggles = self._report_attach(attach)
        row, files = problems.payload(self._report_item(text, attach), toggles,
                                      app_dir=paths.DATA_DIR)
        jpeg = self._report_jpeg() if toggles["shot"] else None
        pieces = []
        if jpeg:
            files = [{"name": "shot.jpg", "bytes": len(jpeg)}] + files
            row["attachments"] = ["shot.jpg"] + list(row.get("attachments") or [])
        text_row = problems.preview_text(row)
        pieces.append({"what": "What you typed, with this copy's version and settings",
                       "size": problem_card.size_word(len(text_row.encode("utf-8")))})
        for f in files:
            pieces.append({"what": REPORT_PIECES.get(str(f.get("name")), str(f.get("name"))),
                           "size": problem_card.size_word(int(f.get("bytes") or 0))})
        image = (self._report or {}).get("image")
        thumb = _thumb_uri(image) if toggles["shot"] and image is not None else ""
        return {"pieces": pieces, "row": text_row, "thumb": thumb}

    @staticmethod
    def _stored_preview(item: dict, attach: dict) -> dict:
        """The same preview for a report that is already FILED (the report
        key's, waiting): the pieces and the exact row from the stored row
        and its toggles as he left them (problems.payload — what the
        outbox gets), the pinned picture small."""
        import problems
        import problem_card
        row, files = problems.payload(item, attach, app_dir=paths.DATA_DIR)
        text_row = problems.preview_text(row)
        pieces = [{"what": "What you typed, with this copy's version and settings",
                   "size": problem_card.size_word(len(text_row.encode("utf-8")))}]
        thumb = ""
        for f in files:
            name = str(f.get("name"))
            pieces.append({"what": REPORT_PIECES.get(name, name),
                           "size": problem_card.size_word(int(f.get("bytes") or 0))})
            if name == "shot.jpg" and not thumb:
                try:
                    from PIL import Image
                    with Image.open(str(f.get("path"))) as shot:
                        thumb = _thumb_uri(shot.convert("RGB"))
                except Exception:         # noqa: BLE001 — a thumbnail is a bonus
                    thumb = ""
        return {"pieces": pieces, "row": text_row, "thumb": thumb}

    def _report_waiting(self) -> None:
        """A report the report key left for its preview (main._problem_file:
        Send ticked on the ctrl+alt+r card marks the row PREVIEW and opens
        the desk; dashboard._preview_if_waiting). The app is another
        process, so the row is the message: whenever problems.json changed
        and no sheet is up, Home looks for the newest such row and puts the
        sheet up on it at once — every piece and the exact row, then Send
        or Keep on this PC, as the Tk desk's Preview does. Once per report
        in this window: one he walks away from is kept on this PC (the Tk
        rule: closing is keeping) and never comes back by itself.

        Until 1.0.10 only the Tk desk looked, and the web desk every copy
        opens did not, so a report the person had sent waited for ever
        and never reached the outbox (the bug hunt, S1)."""
        if self._report is not None:
            return
        import problems
        path = paths.DATA_DIR / problems.STORE_NAME
        try:
            st = path.stat()
            stamp = (st.st_size, st.st_mtime_ns)
        except OSError:
            return
        if stamp == self._waiting_stamp:
            return
        try:
            item = problems.awaiting_preview(problems.Store(path))
        except Exception as e:            # noqa: BLE001 — a store being written
            log.info("web desk: could not look for a report awaiting its preview: %s",
                     type(e).__name__)
            return
        # stamped only after a read that worked: a store caught mid-write is
        # looked at again on the next poll, not when problems.json next changes
        self._waiting_stamp = stamp
        ident = str((item or {}).get("id") or "")
        if not ident or ident in self._previewed:
            return
        self._previewed.add(ident)
        attach = item.get("attach") if isinstance(item.get("attach"), dict) \
            else problems.attach_defaults(str(item.get("kind") or ""))
        try:
            preview = self._stored_preview(item, attach)
        except Exception as e:            # noqa: BLE001
            log.warning("web desk: report preview failed: %s", type(e).__name__)
            preview = None
        # the card asked for the gate before its box could be ticked; if it
        # was withdrawn since, the sheet asks again, with the gate's words
        stage = "waiting" if self._upload_allowed() else "consent"
        self._report = {"stage": stage, "image": None, "jpeg": None, "last": None,
                        "made": 0.0, "item": ident, "since": 0.0, "done": None,
                        "preview": preview, "toggles": attach, "max_side": 0}
        log.info("web desk: report %s is waiting for its preview — shown on Home", ident)

    def _report_send(self, arg) -> str:
        """[Send]: the report is FILED here first, always, exactly as the
        Tk desk files it (problems.record — the context, the pinned wav
        and picture, the settings), and then the copy that travels: into
        the outbox at once when the report_upload gate is open, or — when
        it is shut — the sheet asks, with the gate's own card words and
        the pieces that would leave (never a card beside the dot: his
        rule, no floating cards for questions)."""
        import problems
        report = self._report
        if report is None or report["stage"] != "write":
            return "the report box is not open"
        if not isinstance(arg, dict) or set(arg) - {"text", "attach"}:
            return "that report could not be read"
        text, attach = arg.get("text"), arg.get("attach")
        if not isinstance(text, str) or not isinstance(attach, bool) \
                or len(text) > 4 * problems.TEXT_MAX:
            return "that report could not be read"
        toggles = self._report_attach(attach)
        cfg, _pcfg = self._problems_cfg()
        jpeg = self._report_jpeg() if toggles["shot"] else None
        allowed = self._upload_allowed()
        preview = None
        if not allowed:
            # the card's own words say "only what the report's preview
            # showed": the pieces go on the question, made while the
            # picture is still in hand
            try:
                preview = self._report_preview(text, attach)
            except Exception as e:        # noqa: BLE001
                log.warning("web desk: report preview failed: %s", type(e).__name__)
        try:
            item = problems.record(paths.DATA_DIR,
                                   {"where": REPORT_WHERE, "kind": "wrong" if attach else "other",
                                    "text": text},
                                   cfg=cfg, last=report.get("last") if attach else None,
                                   jpeg=jpeg)
        except ValueError:
            return "nothing was typed — say what is wrong and send it again"
        except Exception as e:            # noqa: BLE001
            log.warning("web desk: could not file a report: %s", type(e).__name__)
            return f"could not file that ({type(e).__name__})"
        # filed: the picture's bytes are on disk now, or were not asked for
        report.update(image=None, jpeg=None, preview=preview, item=str(item.get("id", "")),
                      toggles=toggles)
        if allowed:
            return self._report_queue()
        store = problems.Store(paths.DATA_DIR / problems.STORE_NAME)
        problems.mark_preview(store, report["item"], toggles)
        # this sheet's own question, not one the report key left: never
        # put up again by _report_waiting
        self._previewed.add(report["item"])
        report["stage"] = "consent"
        return ""

    @staticmethod
    def _upload_allowed() -> bool:
        try:
            import privacy
            privacy.configure(config_mod.load_layered())
            return bool(privacy.allowed("report_upload"))
        except Exception:                 # noqa: BLE001
            return False

    def _report_queue(self) -> str:
        """The copy that travels into problems\\outbox\\ (problems.queue)
        and the app's worker told to carry it up now (account nudge)."""
        import problems
        report = self._report
        store = problems.Store(paths.DATA_DIR / problems.STORE_NAME)
        item = store.get(report["item"])
        if not item or problems.queue(store, item, report.get("toggles") or {},
                                      app_dir=paths.DATA_DIR) is None:
            report.update(stage="done", done={
                "tone": "bad", "text": "Could not queue the report — it stays on this PC."})
            return ""
        report.update(stage="sending", since=time.monotonic(), preview=None,
                      done={"tone": "q", "text": "Sending…"})
        if self.running:
            self._send("account", timeout_ms=1500, do="nudge")
        return ""

    def _report_settle(self) -> None:
        """While the copy is on its way: read the outbox's verdict back
        (problems.sync_outbox — the app's worker removes a payload it
        sent, writes .failed beside one the server refused) and say it
        the moment it is known, or that it waits for the connection."""
        import problems
        report = self._report
        try:
            store = problems.Store(paths.DATA_DIR / problems.STORE_NAME)
            problems.sync_outbox(store, app_dir=paths.DATA_DIR)
            state = str((store.get(report["item"]) or {}).get("sent") or "")
        except Exception:                 # noqa: BLE001
            state = ""
        if state == problems.SENT:
            done = {"tone": "ok", "text": "Thanks — it reached the developer."}
        elif state == problems.FAILED:
            done = {"tone": "bad", "text": "It could not be sent — it stays on this PC."}
        elif time.monotonic() - report["since"] > REPORT_SEND_WAIT_S or not self.running:
            done = {"tone": "ok", "text": "Thanks — it goes to the developer as soon as "
                                          "DeskIT is online."}
        else:
            return
        report.update(stage="done", done=done)

    def _report_do(self, do: str, arg) -> str:
        report = self._report
        if do == "report.open":
            return self._report_open()
        if do in ("report.cancel", "report.close"):
            # Cancel drops the picture unseen; Close is after the answer.
            # A filed report still asking is KEPT: a preview walked away
            # from must not turn into an upload (dashboard._report_preview)
            if report is not None and report["stage"] in ("consent", "waiting"):
                import problems
                problems.keep_local(problems.Store(paths.DATA_DIR / problems.STORE_NAME),
                                    report["item"])
            self._report = None
            return ""
        if report is None:
            return "the report box is not open"
        if do == "report.preview":
            if report["stage"] not in ("write", "consent") or not isinstance(arg, dict) \
                    or set(arg) - {"text", "attach"} \
                    or not isinstance(arg.get("text", ""), str) \
                    or len(arg.get("text", "")) > 2400 \
                    or not isinstance(arg.get("attach", False), bool):
                return "that preview could not be made"
            if report["stage"] == "consent":
                return ""                 # the consent step shows its own pieces
            try:
                report["preview"] = self._report_preview(arg.get("text", ""),
                                                         arg.get("attach", False))
            except Exception as e:        # noqa: BLE001
                log.warning("web desk: report preview failed: %s", type(e).__name__)
                return f"could not build the preview ({type(e).__name__})"
            return ""
        if do == "report.send":
            return self._report_send(arg)
        if do == "report.go":
            # Send on a report the key filed: the gate was open, so the
            # copy goes into the outbox now (dashboard's finish(True))
            if report["stage"] != "waiting":
                return "nothing is waiting for that answer"
            if not self._upload_allowed():
                # withdrawn in Settings > Privacy since the sheet went up:
                # asked again at the press, as the desk's own Send does
                report["stage"] = "consent"
                return ""
            return self._report_queue()
        if do in ("report.consent", "report.keep"):
            if report["stage"] not in ("consent", "waiting") \
                    or (do == "report.consent" and report["stage"] != "consent"):
                return "nothing is waiting for that answer"
            import problems
            if do == "report.keep":
                store = problems.Store(paths.DATA_DIR / problems.STORE_NAME)
                problems.keep_local(store, report["item"])
                report.update(stage="done", preview=None, done={
                    "tone": "ok", "text": "Kept on this PC — nothing was sent."})
                return ""
            # [Turn on] under the card's own words: the gate this sheet
            # asked about and no other, at the words it showed
            try:
                import consent_card as cc
                import privacy
                privacy.grant("report_upload", cc.card_for("report_upload")["text_version"])
            except Exception as e:        # noqa: BLE001
                log.warning("could not record the consent for report_upload: %s",
                            type(e).__name__)
                return "could not record that"
            return self._report_queue()
        return f"{do!r} is not a desk action"

    # -- the account lock's answers (dashboard._lock_do and its neighbours)

    @staticmethod
    def _offered(rows) -> set:
        """The acts the buttons of these rows carry right now."""
        return {b.get("act") for r in rows() for b in r.get("buttons", ())}

    def _lock_do(self, do: str, arg) -> str:
        lock = self._lock_info()
        if not self.running or not lock:
            return "start dictation first — the lock lives in the running app"
        # the page names the button; it answers only while its row offers
        # it (Put my lock back, Sign out of every PC, a recovery key...)
        if do not in ("lock.approve", "lock.decline") and do not in self._offered(self._lock_rows):
            return "that is not on Home right now"
        if do == "lock.copy":
            return ("copied — paste it somewhere safe, then press Done"
                    if copy_text(self._lock_fresh, secret=True)
                    else "could not reach the clipboard — write it down")
        if do == "lock.done":
            self._lock_fresh = ""
            return ""
        if do in ("lock.type", "lock.cancel"):
            self._lock_typing = do == "lock.type"
            return ""
        if do in ("lock.signout_ask", "lock.signout_keep"):
            self._lock_asking = do == "lock.signout_ask"
            return ""
        if do in ("lock.approve", "lock.decline"):
            # the page names the request: only one the app reported, by id
            asks = {str(a.get("id")): a for a in (lock.get("pending") or []) if a.get("id")}
            ident = arg if isinstance(arg, str) else ""
            if ident not in asks or (do == "lock.approve" and asks[ident].get("twins")):
                return "that request is not here any more"
            verb = do.split(".", 1)[1]
            return self._said(self._ask("account", do=verb, kind=ident),
                              "approving" if verb == "approve" else "declined")
        if do == "lock.same":
            # the code this row showed, or nothing: a request made afresh
            # meanwhile has another
            if lock.get("state") != "waiting" or not arg or arg != lock.get("code"):
                return "the code changed — look at it again"
            return self._said(self._ask("account", do="same_code", kind=arg), "noted")
        if do == "lock.recover":
            # the typed key goes to the app over the pipe and nowhere
            # else: never a note, never a log line, never kept here
            typed = " ".join(arg.split()) if isinstance(arg, str) else ""
            if not typed:
                return "type the recovery key first"
            if lock.get("state") != "waiting" or not _RECOVERY_SHAPE.fullmatch(typed):
                del typed
                return "that is not a recovery key — 24 letters and digits in six groups"
            self._lock_typing = False
            reply = self._ask("account", do="recover", kind=typed)
            del typed
            return self._said(reply, "opened")
        if do == "lock.answer":
            if arg not in ("yes", "no") or lock.get("state") != "changed":
                return "that question is not waiting"
            return self._said(self._ask("account", do="lock_answer", kind=arg),
                              "asked" if arg == "yes" else "kept")
        if do == "lock.restore":
            return self._said(self._ask("account", do="lock_restore"), "put back")
        if do == "lock.signout_all":
            if not self._lock_asking:
                return "that question is not waiting"
            self._lock_asking = False
            return self._said(self._ask("account", do="signout_all"),
                              "signing out of every PC")
        if do == "lock.recovery_new":
            # the one answer that carries a secret: shown once, kept in
            # this window's memory until Done
            reply = self._ask("account", do="recovery_new")
            if not reply or not reply.get("ok") or not reply.get("recovery"):
                return self._said(reply, "that did not work")
            self._lock_fresh = str(reply["recovery"])
            return "your recovery key is shown once — copy it somewhere safe"
        return f"{do!r} is not a desk action"

    # -- the sign-in landing (dashboard._landing, _screen_landing)

    def _signed_out(self) -> bool:
        """With the app silent: is there no account on this PC? sb.py's
        own word (dashboard._locked_now) — the session blob is this
        user's — asked at most every three seconds."""
        at, said = self._signed_out_seen
        if time.monotonic() - at < 3.0:
            return said
        try:
            import sb
            said = bool(sb.REQUIRED and sb.configured() and not sb.signed_in())
        except Exception:                 # noqa: BLE001
            said = False
        self._signed_out_seen = (time.monotonic(), said)
        return said

    def _landing(self) -> dict:
        """The line under Sign in with Google: the app's account status
        (the browser wait, the last error) when it runs — the window's
        own sign-in's when it does not (dashboard._paint_landing)."""
        line, tone = self._landing_line
        info = self.status.get("account") if self.status else None
        if info is not None:
            if info.get("busy") == "waiting for the browser":
                line, tone = LANDING_WAITING, "q"
            elif info.get("last_error"):
                said = str(info["last_error"])
                try:
                    import sb
                    gone = (sb.GONE_ELSEWHERE, sb.GONE_WORDS, sb.SESSION_WENT)
                except Exception:         # noqa: BLE001
                    gone = ()
                line = said[:200] if said in gone else f"Not signed in: {said}"[:200]
                tone = "warn"
        return {"title": f"DeskIT {paths.DEV_TAG}".strip(), "sentence": LANDING_SENTENCE,
                "stored": LANDING_STORED, "line": line, "tone": tone}

    def _landing_sign_in(self) -> str:
        """[Sign in with Google] (dashboard._landing_sign_in): through
        the running app when there is one — it holds the session and
        unlocks itself; in this window's process when there is none, the
        wizard's own way (the consent rows, then the browser and the
        loopback listener). Either way the next poll sees the session."""
        locked = bool(self.status.get("locked")) if self.status else self._signed_out()
        if not locked:
            return "this PC is signed in already"
        if self.status:
            self._busy_until = time.monotonic() + 1
            return self._said(self._ask("account", do="google"), "opening the browser")
        if self._signing:
            return ""
        self._signing = True
        self._landing_line = (LANDING_WAITING, "q")

        def work() -> None:
            try:
                import privacy
                import sb
                privacy.sign_in_grants()      # the account, and the sync it promises
                who = sb.sign_in_google()
                with self._lock:
                    self._landing_line = (f"Signed in as {who.get('email')}"
                                          if who and who.get("email") else "Signed in", "ok")
            except Exception as e:            # noqa: BLE001
                with self._lock:
                    self._landing_line = (f"Not signed in: {_words_of(e)}"[:200], "warn")
            finally:
                with self._lock:
                    self._signing = False
                    self._signed_out_seen = (0.0, False)
        threading.Thread(target=work, daemon=True, name="landing-signin").start()
        return ""

    # -- the update's own buttons (dashboard._update_install and friends)

    def _update_do(self, do: str) -> str:
        s, rel = self._update_release()
        if rel is None:
            return "there is no newer version to get"
        if do not in self._offered(self._update_rows):
            if self._update_line:
                return ""                 # under way: the row says how far
            return "this copy does not install releases" if do == "update.install" \
                else "that is not on Home right now"
        if do == "update.notes":
            url = str(getattr(rel, "notes_url", "") or "")
            if not url.startswith(_URL_PREFIXES):
                return "the release notes are not on a page this desk opens"
            import webbrowser
            webbrowser.open(url)
            return ""
        if do == "update.site":
            import updates
            import webbrowser
            webbrowser.open(updates.WEBSITE)
            return ""
        if do == "update.winget":
            command = str(s.get("winget_command") or "")
            if not command:
                return "this copy did not come from winget"
            return f"copied: {command}" if copy_text(command) else "could not reach the clipboard"
        if do == "update.install":
            if paths.DEVELOPER or s.get("winget_command") or self._too_old_for(rel):
                return "this copy does not install releases"
            if self._update_line:
                return ""
            self._update_line = f"downloading DeskIT {rel.version}…"
            self._update_failed = ""

            def work() -> None:
                import updates

                def progress(done: int, total: int) -> None:
                    pct = int(done * 100 / total) if total else 0
                    with self._lock:
                        self._update_line = f"downloading DeskIT {rel.version}… {pct}%"
                try:
                    path = updates.download(rel, on_progress=progress)
                    with self._lock:
                        self._update_line = "Installing… DeskIT will close and reopen"
                    updates.install(path, rel, quit_app=singleton.request_quit)
                except Exception as e:    # noqa: BLE001
                    with self._lock:
                        self._update_line = ""
                        self._update_failed = _words_of(e)
                    log.warning("web desk: the update did not install: %s", type(e).__name__)
                    return
                # the installer closes every window anyway (Restart Manager)
                time.sleep(1.5)
                close = self.close_window
                if close is not None:
                    close()
            threading.Thread(target=work, daemon=True, name="update-install").start()
            return f"downloading DeskIT {rel.version}…"
        return f"{do!r} is not a desk action"

    #: set by run_window: closes this desk's window (after an install)
    close_window = None
    _update_failed = ""

    def home(self) -> dict:
        with self._lock:
            self._poll()
            return self._home()

    def _home(self) -> dict:
        items = self.pile()
        head, sub = self._head(items)
        keys = self._keys()
        # the app's word when it answers; sb.py's own when it does not
        locked = bool(self.status.get("locked")) if self.status else self._signed_out()
        if not locked:
            self._report_waiting()
        _cfg, pcfg = self._problems_cfg()
        return {
            "ok": True,
            "locked": locked,
            "landing": self._landing() if locked else None,
            "report": self._report_view(),
            "report_on": bool(getattr(pcfg, "enabled", True)),
            "banner": None if locked else self._banner(),
            "bar": self._bar(),
            "head": head, "sub": sub,
            "pile": items[:PILE_CAP],
            "unread": sum(1 for i in items if i["kind"] == "notify"),
            "dismiss_key": key_caps(keys.get("dismiss_hotkey", "")),
            "hold_key": pretty_key(str(keys.get("hotkey", ""))),
            "held": self._held(),
            "doors": self._doors(items),
            "rest": self._rest(),
            "strip": self._strip(),
            "places": list(PLACES),
        }

    # -- doing

    def act(self, do: str, arg=None) -> dict:
        """One button. Answers {"ok", "note", "home"}: the note is the
        line the page shows for a moment, and home is the page again,
        read after the press."""
        with self._lock:
            if self._log_stamp is None:   # a press before the first read
                self._poll()
            try:
                note = self._do(str(do), arg)
            except Exception as e:        # noqa: BLE001 — words, not a traceback
                # Until 1.0.10 nothing reached app.log (the bug hunt, M1):
                # the bridge answered the type and the log stayed empty
                log.info("web desk: %s failed: %s", _verb(do), failure_reason(e))
                note = f"that did not work ({type(e).__name__})"
            # whatever the press wrote is read again, whatever its stat says
            self._kept.clear()
            home = self._home()
            return {"ok": True, "note": note or "", "home": home}

    def _ask(self, command: str, **args):
        self._busy_until = time.monotonic() + 1
        reply = self._send(command, timeout_ms=4000, **args)
        # the reply is the state after the press: take it now
        if isinstance(reply, dict) and reply.get("ok"):
            fresh = self._send("status", timeout_ms=1200)
            if isinstance(fresh, dict):
                self.phone_live = _phone_on(fresh)
                self.status = fresh
                self.running = self.status.get("stage") == "running"
        return reply

    @staticmethod
    def _said(reply, done: str) -> str:
        if reply is None:
            return "dictation is not running"
        if not reply.get("ok"):
            return str(reply.get("error") or "that did not work")
        return str(reply.get("message") or done)

    @staticmethod
    def _notify_id(arg) -> int | None:
        """A notification's id as the page sent it: a whole number, or
        nothing. The app reads an id that will not survive int() as NO id,
        and no id means every card (main.py's `notify` verb) — so a
        malformed one from the page would turn "this one" into "all of
        them", and must never reach the pipe."""
        if isinstance(arg, bool):
            return None
        if isinstance(arg, int):
            return arg
        if isinstance(arg, str) and arg.strip().isdigit() and len(arg) < 20:
            return int(arg)
        return None

    def _do(self, do: str, arg) -> str:
        if do in ("phone.allow", "phone.notnow"):
            if do not in self._offered(self._phone_rows):
                return "that question is not waiting"
            return self._said(self._ask("phone", do=do.split(".", 1)[1]), "")
        if do in ("notify.dismiss", "notify.open"):
            ident = self._notify_id(arg)
            if ident is None:
                return "that message is not here"
        if do == "notify.dismiss":
            if not self.running:
                try:
                    import notify as notify_mod
                    notify_mod.Store(paths.NOTIFY_FILE).mark_seen([ident])
                except Exception as e:    # noqa: BLE001
                    return f"could not mark that seen ({type(e).__name__})"
                return ""
            # the row goes with the press, not with the app's answer
            self._gone.add(ident)
            reply = self._ask("notify", do="dismiss", id=ident)
            if reply is None or not reply.get("ok"):
                self._gone.discard(ident)
                return self._said(reply, "")
            return ""
        if do == "notify.open":
            if not self.running:
                return "nothing is running — start it to reach what sent that"
            return self._said(self._ask("notify", do="open", id=ident), "")
        if do == "notify.dismiss_all":
            try:
                import notify as notify_mod
                self._gone |= {i.get("id") for i in
                               notify_mod.Store(paths.NOTIFY_FILE).recent(30)
                               if not i.get("seen")}
            except Exception:             # noqa: BLE001
                pass
            if not self.running:
                try:
                    import notify as notify_mod
                    notify_mod.Store(paths.NOTIFY_FILE).mark_seen()
                except Exception as e:    # noqa: BLE001
                    return f"could not mark them seen ({type(e).__name__})"
                return "all marked seen"
            reply = self._ask("notify", do="dismiss")
            if reply is None or not reply.get("ok"):
                self._gone.clear()
            return self._said(reply, "all marked seen")
        if do in ("review.accepted", "review.rejected"):
            verdict = do.split(".", 1)[1]
            try:
                import review as review_mod
                item = review_mod.Store(paths.REVIEW_FILE).decide(str(arg), verdict,
                                                                  by="dashboard")
            except Exception as e:        # noqa: BLE001
                return f"could not save that ({type(e).__name__})"
            if item is None:
                return "that one was already decided"
            # off this thread, as Corrections and the Tk desk's _ask: the
            # row is already gone from the answer, and a busy app must not
            # hold the window's lock (the 800 ms poll waits on it)
            self.absorb = threading.Thread(
                target=lambda: self._send("review_absorb", timeout_ms=1500),
                daemon=True, name="home-absorb")
            self.absorb.start()
            return "accepted — the app will learn it" if verdict == "accepted" else "rejected"
        if do == "run":
            return self._run()
        if do == "stop":
            return self._said(self._ask("unload"),
                              "unloading the model — every key that needs no model "
                              "keeps working")
        if do == "screens":
            reply = self._ask("screens", do="toggle")
            dark = ((reply or {}).get("awake") or {}).get("dark")
            return self._said(reply, "screens off — they stay off until you tap again"
                              if dark else "screens on")
        if do == "consent.on":
            # The kind comes from the page: only a gate this desk is asking
            # about again (its words changed, not waved away) may be granted
            # here — the Tk desk binds it from its own row. privacy.grant
            # takes any known kind, and a gate opens only through its card.
            try:
                import privacy
                privacy.configure(config_mod.load_layered())
                waiting = [k for k in privacy.stale() if k not in self._consent_later]
            except Exception as e:        # noqa: BLE001
                log.warning("could not read the consents: %s", type(e).__name__)
                return "could not record that"
            kinds = arg.split(",") if isinstance(arg, str) else [""]
            if not all(kind in waiting for kind in kinds):
                return "that consent is not waiting for an answer"
            try:
                for kind in kinds:
                    privacy.grant(kind)
            except Exception as e:        # noqa: BLE001
                log.warning("could not record the consent for %s: %s", kinds,
                            type(e).__name__)
                return "could not record that"
            return "turned on"
        if do == "consent.later":
            # only a gate that is asking: the page cannot grow this set
            kinds = arg.split(",") if isinstance(arg, str) else [""]
            if all(kind in self._consents_asking() for kind in kinds):
                self._consent_later.update(kinds)
            return ""
        if do == "keys.later":
            try:
                later = float(arg)
            except (TypeError, ValueError):
                return ""
            if math.isfinite(later):
                self._needs_key_later = later
            return ""
        if do.startswith("hardware.") and do not in self._offered(self._hardware_rows):
            # the page names the button; it works only while its row is
            # up — Remove the pack deletes 1.4 GB of a pack that runs
            return "that is not on Home right now"
        if do == "hardware.seen":
            try:
                import hardware as hardware_mod
                hardware_mod.clear_change()
            except Exception:             # noqa: BLE001
                pass
            return ""
        if do in ("hardware.model", "hardware.reinstall"):
            # a step in a process of its own — this window cannot host
            # the step's Tk root (dashboard._hardware_step)
            flag, name = (("--download-model", None) if do == "hardware.model"
                          else ("--install-pack", "gpu"))
            return ("the download window is opening…" if launch.run_step(flag, name)
                    else "could not start the download window")
        if do in ("hardware.retry", "hardware.remove"):
            try:
                import packs as packs_mod
                if do == "hardware.retry":
                    packs_mod.clear_failure("gpu")
                    return "GPU speed will be tried again at the next start"
                packs_mod.remove("gpu")
                # turned off by hand: the background downloads never fetch it again
                packs_mod.decline("gpu")
            except Exception as e:        # noqa: BLE001
                return f"could not do that ({type(e).__name__})"
            return "faster dictation is off — Settings > Dictation offers it again"
        if do in ("report.open", "report.cancel", "report.close", "report.preview",
                  "report.send", "report.consent", "report.keep", "report.go"):
            return self._report_do(do, arg)
        if do in ("lock.copy", "lock.done", "lock.type", "lock.cancel", "lock.approve",
                  "lock.decline", "lock.same", "lock.recover", "lock.answer", "lock.restore",
                  "lock.signout_ask", "lock.signout_keep", "lock.signout_all",
                  "lock.recovery_new"):
            return self._lock_do(do, arg)
        if do in ("update.notes", "update.winget", "update.install", "update.site"):
            return self._update_do(do)
        if do == "landing.signin":
            return self._landing_sign_in()
        if do == "open.capture":
            took = self._last_capture()
            if took is None or not launch.open_path(took[0].parent):
                return "could not open the folder"
            return ""
        return f"{do!r} is not a desk action"

    def _run(self) -> str:
        """Start, Resume, Pause — one button, three words
        (dashboard._toggle_pause)."""
        if not self.status:
            if singleton.is_running():
                return "it is already running"
            self._busy_until = time.monotonic() + 2
            return ("starting — the keys in a moment, the model in about 25 seconds"
                    if launch.start_app() else "could not launch main.py — see app.log")
        model = self.status.get("model") or "on"
        if self.status.get("paused"):
            reply = self._ask("toggle")
            return self._said(reply, "paused" if (reply or {}).get("paused")
                              else "listening again")
        if model in ("loading", "unloading"):
            return "the model is on its way — a moment"
        if model == "off":
            return self._said(self._ask("load"), "loading the model — about 25 seconds")
        reply = self._ask("toggle")
        return self._said(reply, "paused" if (reply or {}).get("paused") else "listening again")


# --------------------------------------------------------------- the Api


class Api:
    """What the page may ask — flat, the four names in CALLS and nothing
    else public (webdesk's dispatcher getattr's the name it is given)."""

    CALLS = CALLS

    def __init__(self, model: Model | None = None) -> None:
        self._model = model or Model()
        #: one Place per window and per place, built on its first call
        self._places: dict = {}
        self._places_lock = threading.Lock()

    def home(self):
        return self._model.home()

    def act(self, do: str, arg=None):
        return self._model.act(do, arg)

    def place(self, name: str, op: str = "read", args=None):
        """One call to a place's module (PLACES_MOD): "read" is
        Place.read(**args), "act" is Place.act(do, arg) with args {do,
        arg}. Anything else is refused in words, and a place that raises
        answers {ok: False, error: <the exception's type>} — never a
        traceback to the page, and never more than the type in app.log."""
        name, op = str(name or ""), str(op or "")
        if name not in PLACES_MOD:
            return {"ok": False, "error": f"{name[:40]!r} is not a desk place"}
        if op not in PLACE_OPS:
            return {"ok": False, "error": f"{op[:40]!r} is not a place call"}
        args = {} if args is None else args
        if not isinstance(args, dict):
            return {"ok": False, "error": "a place call's args are a dict"}
        if op == "act" and (not isinstance(args.get("do"), str) or set(args) - {"do", "arg"}):
            return {"ok": False, "error": "a place's act takes do and arg"}
        try:
            place = self._place(name)
            if op == "read":
                return place.read(**args)
            return place.act(args["do"], args.get("arg"))
        except Exception as e:            # noqa: BLE001 — the page gets words, not a traceback
            log.warning("web desk: %s %s failed: %s", name, op, type(e).__name__)
            return {"ok": False, "error": type(e).__name__}

    def _place(self, name: str):
        """The place's module, imported on its first call, and its one
        Place for this window — handed the Model's pipe function, so a
        test's or a probe's stubbed pipe is the place's pipe too."""
        import importlib
        with self._places_lock:
            place = self._places.get(name)
            if place is None:
                module = importlib.import_module(PLACES_MOD[name])
                place = self._places[name] = module.Place(self._model._send)
            return place

    def ping(self):
        return {"ok": True}


# ------------------------------------------------------------ the window


def ready() -> bool:
    """Whether this PC can open the web desk: pages built, WebView2 and
    .NET there (webdesk.precheck, registry only), pywebview importable."""
    import importlib.util
    try:
        if not (paths.WEB_DIST / "index.html").is_file():
            return False
        if importlib.util.find_spec("webview") is None:
            return False
        import webdesk
        return webdesk.precheck().ok
    except Exception:                     # noqa: BLE001
        return False


#: THE LAUNCH — the one line the session that ships the web desk flips,
#: now that every place is here (the owner, 2026-09-22: one launch,
#: never a half-moved window in a release). Every copy carries
#: this window already — pywebview and its four in requirements.lock,
#: web\dist built into app\web\dist by release.yml — so this line decides
#: only whether it opens.
#:   False: the checkout's desk, and only when `[desk] web` asks.
#:   True (since 2026-10-24, on his "works"): the desk on every copy.
#:   `[desk] web = false` written ABOVE
#:   defaults.toml — settings.toml or state.json — still opens the Tk
#:   desk; defaults.toml's `false` no longer does. The Tk desk stays the
#:   fallback wherever this one cannot open — ready() says no (no pages,
#:   no pywebview, no WebView2 or .NET 4.6.2), or run_window answers 2/3
#:   and dashboard.main opens Tk in its place.
LAUNCHED = True


def _own_choice() -> bool | None:
    """`[desk] web` as the layers above defaults.toml say it — state.json
    over settings.toml, the order config.layered_data merges them — or
    None when neither says (defaults.toml is the developer's, not a
    choice). Only a real bool counts."""
    for read, path in ((config_mod.read_state, paths.STATE_FILE),
                       (config_mod.read_settings, paths.SETTINGS_FILE)):
        value = read(path).get("desk.web")
        if isinstance(value, bool):
            return value
    return None


def wanted() -> bool:
    """Whether the desk opens as this page: before LAUNCHED, `[desk] web`
    in the checkout only; after it, every copy unless settings.toml or
    state.json says no — and in both, only where the window can open."""
    try:
        if LAUNCHED:
            if _own_choice() is False:
                return False
        elif not paths.DEVELOPER or not config_mod.load_layered().desk.web:
            return False
    except Exception:                     # noqa: BLE001
        return False
    return ready()


def _dark_caption(form) -> None:
    """The title bar the colour of the page (dashboard._dark_caption,
    in B+'s ground and ink): immersive dark mode, the caption colour,
    the caption text — COLORREF, so the bytes are the hex reversed."""
    try:
        hwnd = int(form.Handle.ToInt64())
        for attribute, value in ((20, 1), (35, 0x140A08), (36, 0xF7EDEF)):
            payload = ctypes.c_int(value)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attribute,
                                                       ctypes.byref(payload), 4)
    except Exception:                     # noqa: BLE001 — Windows 10: a pale bar
        pass


def _client_size(form) -> None:
    """The page is drawn for CLIENT_W x CLIENT_H: the window is sized by
    its client area, whatever this PC's frame and scale add round it."""
    try:
        from System.Drawing import Size
        scale = form.DeviceDpi / 96.0
        form.ClientSize = Size(int(CLIENT_W * scale), int(CLIENT_H * scale))
    except Exception:                     # noqa: BLE001
        pass


def _set_taskbar_relaunch(hwnd: int) -> bool:
    """What pinning this window should MEAN (dashboard._set_taskbar_relaunch,
    the same four properties on the form's own hwnd): the process is
    pythonw.exe, so without them a pin comes up with Python's icon, says
    "Python" and opens a bare interpreter. The relaunch command is the
    desk's own launcher (launch.dashboard_command), which opens this
    window when [desk] web asks for it and the Tk desk otherwise. Set
    before the window is shown: the shell reads them when the pin is
    made. Not inside the Store package, whose tile is the package's."""
    if paths.PACKAGED or not hwnd:
        return False
    try:
        from ctypes import POINTER, wintypes

        from comtypes import COMMETHOD, GUID, HRESULT, IUnknown

        class PROPERTYKEY(ctypes.Structure):
            _fields_ = [("fmtid", GUID), ("pid", wintypes.DWORD)]

        class PROPVARIANT(ctypes.Structure):
            # only the VT_LPWSTR shape of the union — all this ever holds
            _fields_ = [("vt", wintypes.USHORT), ("r1", wintypes.USHORT),
                        ("r2", wintypes.USHORT), ("r3", wintypes.USHORT),
                        ("pwszVal", wintypes.LPWSTR), ("pad", ctypes.c_void_p)]

        class IPropertyStore(IUnknown):
            _iid_ = GUID("{886d8eeb-8cf2-4446-8d02-cdba1dbdcf99}")
            _methods_ = [
                COMMETHOD([], HRESULT, "GetCount", (["out"], POINTER(wintypes.DWORD), "count")),
                COMMETHOD([], HRESULT, "GetAt", (["in"], wintypes.DWORD, "index"),
                          (["out"], POINTER(PROPERTYKEY), "key")),
                COMMETHOD([], HRESULT, "GetValue", (["in"], POINTER(PROPERTYKEY), "key"),
                          (["out"], POINTER(PROPVARIANT), "value")),
                COMMETHOD([], HRESULT, "SetValue", (["in"], POINTER(PROPERTYKEY), "key"),
                          (["in"], POINTER(PROPVARIANT), "value")),
                COMMETHOD([], HRESULT, "Commit"),
            ]

        store = POINTER(IPropertyStore)()
        if ctypes.windll.shell32.SHGetPropertyStoreForWindow(
                ctypes.c_void_p(hwnd), ctypes.byref(IPropertyStore._iid_),
                ctypes.byref(store)) != 0:
            return False
        fmtid = GUID("{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}")
        command = " ".join(f'"{part}"' for part in launch.dashboard_command())
        for pid, text in ((5, APP_ID),                              # ...ID
                          (2, command),                             # ...RelaunchCommand
                          (4, "DeskIT"),                            # ...RelaunchDisplayName
                          (3, f"{paths.ICON_ICO},0")):              # ...RelaunchIcon
            value = PROPVARIANT()
            value.vt, value.pwszVal = 31, text                      # VT_LPWSTR
            store.SetValue(PROPERTYKEY(fmtid, pid), value)
        store.Commit()
        return True
    except Exception as e:                # noqa: BLE001
        log.debug("relaunch properties not set: %s", type(e).__name__)
        return False


def _on_form(form) -> None:
    _dark_caption(form)
    _client_size(form)
    try:
        _set_taskbar_relaunch(int(form.Handle.ToInt64()))
    except Exception:                     # noqa: BLE001
        pass


def _watch_show(desk_handle: dict, stop: threading.Event) -> None:
    """A second launch pokes WEBDESK_SHOW: the window comes to the front."""
    sig = singleton.Signal(WEBDESK_SHOW)
    user32 = ctypes.WinDLL("user32")
    try:
        while not stop.is_set():
            if not sig.wait(400):
                continue
            desk = desk_handle.get("desk")
            if desk is None or desk.edge is None:
                continue
            try:
                hwnd = desk.hwnd()
                user32.ShowWindow(hwnd, 9)            # SW_RESTORE
                user32.SetForegroundWindow(hwnd)
            except Exception:             # noqa: BLE001
                pass
    finally:
        sig.close()


def run_window(*, api: Api | None = None, route: str = "", on_ready=None,
               hidden: bool = False, storage=None, watch_show: bool = False) -> int:
    """Open the desk and block until it closes (webdesk.run's codes: 0 ran,
    2 no WebView2, 3 no pages). `storage`: the browser's folder, when not
    paths.WEBVIEW_DIR — which the owner's own desk holds while it is open,
    and a second browser on it fails with 0x800700AA. `watch_show`: come
    to the front when a second launch pokes WEBDESK_SHOW — only for the
    window that holds the mutex (main): the event is auto-reset and its
    name is the checkout's in a worktree too, so a shot or a probe that
    waited on it could swallow the poke meant for his own desk."""
    import webdesk
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:                     # noqa: BLE001
        pass
    handle: dict = {}
    stop = threading.Event()
    if watch_show:
        threading.Thread(target=_watch_show, args=(handle, stop), daemon=True,
                         name="webdesk-show").start()

    def ready_then(desk):
        handle["desk"] = desk
        if on_ready is not None:
            on_ready(desk)

    def grab():
        # webdesk.run builds its Desk before it blocks; hand it to the
        # show watcher as soon as it exists
        while not stop.is_set():
            desk = getattr(webdesk.run, "last", None)
            if desk is not None:
                handle["desk"] = desk
                return
            time.sleep(0.05)

    if watch_show:
        threading.Thread(target=grab, daemon=True, name="webdesk-grab").start()
    api = api or Api()

    def close_window() -> None:
        desk = getattr(webdesk.run, "last", None)
        if desk is not None:
            try:
                desk.close()
            except Exception:             # noqa: BLE001
                pass
    api._model.close_window = close_window
    try:
        return webdesk.run(route=route, title=f"DeskIT {paths.DEV_TAG}".strip(),
                           api=api, width=CLIENT_W + 16, height=CLIENT_H + 39,
                           icon=paths.ICON_ICO if paths.ICON_ICO.is_file() else None,
                           on_form=_on_form, resizable=False, hidden=hidden,
                           storage=storage,
                           on_ready=ready_then if on_ready is not None else None)
    finally:
        stop.set()


def bring_up_the_keys() -> bool:
    """Nothing running when the desk opens: the app comes up behind it,
    as dashboard.bring_up_the_keys does for the Tk desk."""
    try:
        if singleton.is_running():
            return False
        return bool(launch.start_app())
    except Exception:                     # noqa: BLE001
        return False


def _shot(path: str, place: str):
    """on_ready for --shot: wait for Home's first answer, photograph the
    page, print one JSON line, close."""
    def on_ready(desk):
        import json
        note: dict = {}
        try:
            if place and place != "Home":
                desk.js("window.location.hash = " + json.dumps("#/" + place.lower()))
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                if desk.js("document.body.dataset.read === '1'") is True:
                    break
                time.sleep(0.1)
            desk.wait_ready(10)
            time.sleep(0.4)
            note["client"] = desk.js("[document.documentElement.clientWidth, "
                                     "document.documentElement.clientHeight]")
            note["capture"] = desk.capture(path)
        except Exception as e:            # noqa: BLE001
            note["error"] = f"{type(e).__name__}: {e}"
        note.update(errors=desk.errors, dropped=list(desk.dropped), blocked=list(desk.blocked))
        print(json.dumps(note, ensure_ascii=False, default=str)[:2000])
    return on_ready


def main(argv=None) -> int:
    """The web desk, once. A second launch brings the first to the front.
    Returns webdesk.run's code, so dashboard.main can fall back to Tk."""
    import argparse
    parser = argparse.ArgumentParser(description="DeskIT's desk as a web page.")
    parser.add_argument("--shot", help="photograph the page into this PNG, hidden, and close")
    parser.add_argument("--place", default="Home", help="open on this place")
    ns = parser.parse_args(argv)
    route = "" if ns.place == "Home" else ns.place.lower()
    if ns.shot:
        # A photograph is not the desk: no mutex — a worktree's name is the
        # checkout's, so with his desk open the shot would only raise HIS
        # window — and a browser folder of its own, which his desk holds.
        import shutil
        import tempfile
        storage = tempfile.mkdtemp(prefix="DeskIT-shot-")
        try:
            return run_window(route=route, on_ready=_shot(ns.shot, ns.place),
                              storage=storage)
        finally:
            # the browser's processes let go of the folder a moment after
            # the window has closed
            for _ in range(50):
                shutil.rmtree(storage, ignore_errors=True)
                if not Path(storage).exists():
                    break
                time.sleep(0.1)
    try:
        lock = singleton.InstanceLock(WEBDESK_MUTEX)
    except singleton.AlreadyRunning:
        singleton.signal(WEBDESK_SHOW)
        return 0
    try:
        bring_up_the_keys()
        code = run_window(route=route, watch_show=True)
        if code == 0:
            # THE X CLOSES EVERYTHING — his rule of 2026-09-19, and the Tk
            # desk's (_close): the window a person opened, closed, is
            # Quit DeskIT. Not when it could not open (2, 3): then the
            # Tk desk opens in its place and the app must stay.
            singleton.request_quit()
        return code
    finally:
        lock.release()


if __name__ == "__main__":
    raise SystemExit(main())
