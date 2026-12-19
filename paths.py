"""Where the app's files live: the code in one place, a person's data in another.

Until 2026-09-17 every store the app owns — the vocabulary it learned, the
recordings it kept, the transcript history, the bug list, the phone token,
the API keys — sat BESIDE THE CODE, because the only copy of the app was
the owner's own checkout and that folder was both the program and the
person. That cannot survive a second user: an installed program lives in
a folder it may not write to, two Windows accounts on one PC would share
one history, and an update that replaces the program folder would take
the vocabulary with it. DISTRIBUTION_PLAN.md chapters 1-4 hold the whole
argument; decisions D1, D4, D5 and D30 are what this module implements.

So there are two roots, resolved ONCE at import, and every module that
used to build a store path from its own ``Path(__file__)`` asks here
instead:

``APP_DIR``
    The folder holding ``main.py``: code, ``fonts\\``, ``skin\\``, the
    icon, and ``defaults.toml`` — the tracked configuration document.
    Read-only once installed. A person's own changes go to
    ``settings.toml`` and ``state.json`` in ``DATA_DIR`` (config.py,
    "the three layers"); ``LEGACY_CONFIG`` is only where ``--migrate``
    looks for a pre-2026-09-17 ``config.toml``.

``DATA_DIR``
    Everything personal. ``%LOCALAPPDATA%\\DeskIT`` for an installed copy
    — one folder to find, one folder to delete, and it never roams to a
    company server the way ``%APPDATA%`` would.

PORTABLE MODE IS THE OWNER'S MACHINE, UNCHANGED. If any of these holds —
``DESKIT_PORTABLE=1`` in the environment, a ``portable.txt`` beside
``main.py``, or a ``.git`` beside ``main.py`` — then ``DATA_DIR`` IS
``APP_DIR`` and every named path below resolves to exactly the file it
resolved to before this module existed: ``recent\\`` stays ``recent\\``,
``transcripts.log`` stays in the folder, ``.env`` keeps supplying keys.
Nothing moves on its own; ``deskit --migrate`` (chapter 3.8, a later
commit) is the only thing that ever carries data across, and only when
asked. The checkout is also "DeskIT Dev" (D30): the same code with a
``dev`` mark on its kernel names, so the released copy and this one can
be installed side by side.

The installed layout groups the stores so a person can read the folder:
``audio\\`` for the recordings, ``logs\\`` for the logs, ``phone\\`` for the
pairing, ``secrets\\`` for DPAPI blobs, ``cache\\`` and ``tmp\\`` for what
may be deleted at any time. The portable layout keeps the flat names.
Both are listed side by side in ``_LAYOUTS`` below, which is the one place
the difference lives.

``DESKIT_HOME`` is the test hatch: it points ``DATA_DIR`` at a folder of
the tester's choosing with the INSTALLED layout, so the product suite can
exercise that layout without touching anyone's real data folder.

``DESKIT_STRANGER=1`` beside it is the stranger hatch (2026-09-19): the
checkout then runs as an INSTALLED copy — no ``DEVELOPER``, no
``PORTABLE``, so the model is looked for under ``DATA_DIR`` and not in
the global cache, the ``.env`` and the bare key names are not read, the
owner-only surfaces are hidden, and the kernel names carry ``.test``
so the copy collides with neither the release nor DeskIT Dev. It is
how the owner walks the first run a stranger walks, from the checkout,
with the checkout's code (``dev\\stranger.py``). Ignored without
``DESKIT_HOME``: the checkout's own data is never the stranger's.

Nothing here creates a folder at import. ``ensure()`` does, and ``main.py``
calls it before the first log line, so ``app.log`` never meets a folder
that is not there.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
#: The stand-ins for what the installed copy does not ship (vendor/av,
#: 13.4) — LAST on sys.path, so a real package anywhere wins.
VENDOR_DIR = APP_DIR / "vendor"
if str(VENDOR_DIR) not in sys.path:
    sys.path.append(str(VENDOR_DIR))

_HOME_OVERRIDE = os.environ.get("DESKIT_HOME", "").strip()

#: The stranger hatch: this checkout run as an installed copy, against
#: the DESKIT_HOME folder. Only WITH that folder — without one it would
#: turn the owner's own data into an installed tree in place.
STRANGER: bool = (bool(_HOME_OVERRIDE)
                  and os.environ.get("DESKIT_STRANGER", "").strip() == "1")

#: The checkout. ``.git`` is a folder in a normal clone and a FILE in a git
#: worktree; ``exists()`` answers both, ``is_dir()`` would not.
DEVELOPER: bool = (APP_DIR / ".git").exists() and not STRANGER

#: Today's layout, beside the code. DEVELOPER implies PORTABLE (D4); the
#: reverse is not true — a copy run from a USB stick is portable without
#: any owner-only surface.
PORTABLE: bool = not STRANGER and (
    os.environ.get("DESKIT_PORTABLE", "").strip() == "1"
    or (APP_DIR / "portable.txt").exists()
    or DEVELOPER
)

if _HOME_OVERRIDE:
    DATA_DIR = Path(_HOME_OVERRIDE).expanduser().resolve()
    _LAYOUT = "installed"
elif PORTABLE:
    DATA_DIR = APP_DIR
    _LAYOUT = "portable"
else:
    _local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    DATA_DIR = Path(_local) / "DeskIT"
    _LAYOUT = "installed"

#: Whether the flat beside-the-code names are in use. Read by the few
#: places that must know (the migrate command, the Files card).
FLAT: bool = _LAYOUT == "portable"

#: The checkout's OWN data, beside its code: the owner's transcripts,
#: recordings and read-aloud pairs — training data for the Hebrew model,
#: never pruned and never reset (migrate.TRAINING_DATA, history.apply).
#: False under DESKIT_HOME, so a test's scratch folder is ordinary data.
OWNER_DATA: bool = DEVELOPER and FLAT

# name -> (portable relative path, installed relative path), both under
# DATA_DIR. The left column is what the app wrote before 2026-09-17, so
# the owner's checkout keeps every file where it is (D4).
_LAYOUTS: dict[str, tuple[str, str]] = {
    "LEGACY_CONFIG":   ("config.toml",        "config.toml"),
    "SETTINGS_FILE":   ("settings.toml",      "settings.toml"),
    "STATE_FILE":      ("state.json",         "state.json"),
    "CONSENT_FILE":    ("consent.json",       "consent.json"),
    "SETUP_MARKER":    (".setup-done",        ".setup-done"),
    "VOCAB_FILE":      ("vocab.json",         "vocab.json"),
    "REVIEW_FILE":     ("review.json",        "review.json"),
    "PROBLEMS_FILE":   ("problems.json",      "problems.json"),
    "PROBLEMS_DIR":    ("problems",           "problems"),
    "OUTBOX_DIR":      ("problems/outbox",    "problems/outbox"),
    "QUESTIONS_FILE":  ("questions.json",     "questions.json"),
    "NOTIFY_FILE":     ("notify.json",        "notify.json"),
    "LOOKUP_CACHE":    ("lookup_cache.json",  "lookup_cache.json"),
    "AWAKE_STATE":     ("awake_state.json",   "awake_state.json"),
    "LOGS_DIR":        ("",                   "logs"),
    "APP_LOG":         ("app.log",            "logs/app.log"),
    "TRANSCRIPTS_LOG": ("transcripts.log",    "logs/transcripts.log"),
    "NOTIFY_LOG":      ("notify.log",         "logs/notify.log"),
    "AWAKE_LOG":       ("awake.log",          "logs/awake.log"),
    "NETWORK_LOG":     ("network.log",        "logs/network.log"),
    "SPAWN_LOG":       ("spawn.log",          "logs/spawn.log"),
    "RECENT_DIR":      ("recent",             "audio/recent"),
    "PENDING_DIR":     ("pending",            "audio/pending"),
    "CORPUS_DIR":      ("corpus",             "corpus"),
    "READ_DIR":        ("corpus/read",        "corpus/read"),
    "MODELS_DIR":      ("models",             "models"),
    "PACKS_DIR":       ("packs",              "packs"),
    "PHONE_DIR":       ("",                   "phone"),
    "PHONE_TOKEN":     ("server_token.txt",   "phone/server_token.txt"),
    "SECRETS_DIR":     ("secrets",            "secrets"),
    "SYNC_DIR":        ("sync",               "sync"),
    "CACHE_DIR":       ("cache",              "cache"),
    "CUES_DIR":        ("cues",               "cache/cues"),
    "TMP_DIR":         ("tmp",                "tmp"),
}

_col = 0 if FLAT else 1


def _rel(name: str) -> Path:
    parts = _LAYOUTS[name][_col]
    return DATA_DIR / parts if parts else DATA_DIR


LEGACY_CONFIG = _rel("LEGACY_CONFIG")
SETTINGS_FILE = _rel("SETTINGS_FILE")
STATE_FILE = _rel("STATE_FILE")
CONSENT_FILE = _rel("CONSENT_FILE")
SETUP_MARKER = _rel("SETUP_MARKER")
VOCAB_FILE = _rel("VOCAB_FILE")
REVIEW_FILE = _rel("REVIEW_FILE")
PROBLEMS_FILE = _rel("PROBLEMS_FILE")
PROBLEMS_DIR = _rel("PROBLEMS_DIR")
OUTBOX_DIR = _rel("OUTBOX_DIR")
#: Inside the outbox: the reports of an account that has left this PC, one
#: folder per account (sb._reports_wait). A name and not a store: the two
#: modules that read the outbox both have to know it, because a report gone
#: from the top of it otherwise reads as sent (problems.sync_outbox).
OUTBOX_WAITING = "waiting"
QUESTIONS_FILE = _rel("QUESTIONS_FILE")
NOTIFY_FILE = _rel("NOTIFY_FILE")
LOOKUP_CACHE = _rel("LOOKUP_CACHE")
AWAKE_STATE = _rel("AWAKE_STATE")
LOGS_DIR = _rel("LOGS_DIR")
APP_LOG = _rel("APP_LOG")
TRANSCRIPTS_LOG = _rel("TRANSCRIPTS_LOG")
NOTIFY_LOG = _rel("NOTIFY_LOG")
AWAKE_LOG = _rel("AWAKE_LOG")
NETWORK_LOG = _rel("NETWORK_LOG")
#: What a child started by launch.spawn() wrote to stderr before it died
#: — the one trace of a desk or an app that never came up.
SPAWN_LOG = _rel("SPAWN_LOG")
RECENT_DIR = _rel("RECENT_DIR")
PENDING_DIR = _rel("PENDING_DIR")
CORPUS_DIR = _rel("CORPUS_DIR")
READ_DIR = _rel("READ_DIR")
MODELS_DIR = _rel("MODELS_DIR")
PACKS_DIR = _rel("PACKS_DIR")
PHONE_DIR = _rel("PHONE_DIR")
PHONE_TOKEN = _rel("PHONE_TOKEN")
SECRETS_DIR = _rel("SECRETS_DIR")
SYNC_DIR = _rel("SYNC_DIR")
CACHE_DIR = _rel("CACHE_DIR")
CUES_DIR = _rel("CUES_DIR")
#: WebView2's user data folder for the web desk (webdesk.py): the browser
#: process's own files, an InPrivate profile on top, so nothing a page
#: stores outlives the window. A cache — may be deleted at any time, and
#: nothing deletes it on its own. Installed: cache\webview. In the flat
#: layout NOT beside the code: the checkout grows no folder the app did
#: not make before paths.py existed (D4) — the spike's `cache\webview`
#: there failed test_paths_installed_layout_through_deskit_home the first
#: time a web desk ran from a checkout (2026-10-23) — so it is the OS's
#: temp folder, which a cache may live in.
WEBVIEW_DIR = (Path(os.environ.get("TEMP") or os.environ.get("TMP") or str(DATA_DIR))
               / "DeskIT.dev-webview" if FLAT else CACHE_DIR / "webview")
TMP_DIR = _rel("TMP_DIR")

#: The tracked configuration document: every key with its measurement
#: comments, the source the Settings page is generated from, and the
#: bottom layer of config.load_layered(). The app never writes it.
DEFAULTS_FILE = APP_DIR / "defaults.toml"
#: One line, SemVer, the number every screen and report prints;
#: the build copies it beside the code (chapter 11). version.py reads it.
VERSION_FILE = APP_DIR / "VERSION"
#: The models an installed copy may download: repo, pinned commit, every
#: file with its size, SHA-256 and URL (chapter 6.4, D13). Written by the
#: owner (`dev\models_release.py lock`), shipped beside the code, read by
#: models.py.
MODELS_LOCK = APP_DIR / "models.lock"
#: The wheels an installed copy may download per pack (chapter 6.5):
#: version, file, PyPI URL, size, SHA-256, licence links. `packs.py
#: --lock` writes it from the owner's venv; packs.py reads it.
PACKS_LOCK = APP_DIR / "packs.lock"
#: The phone keyboard this build was released with (12.8, 12.9): the APK's
#: asset name, versionCode and SHA-256, written by release.yml from the
#: signing job before the manifest; read by server.api_version. Absent in a
#: checkout and in a build without a keyboard — then the phone is sent to
#: the latest release's page, never to a file that may not exist.
KEYBOARD_FILE = APP_DIR / "keyboard.json"

#: Read-only assets that stay with the code in every layout.
FONTS_DIR = APP_DIR / "fonts"
SKIN_DIR = APP_DIR / "skin"
ICON_ICO = APP_DIR / "icon.ico"
ICON_PNG = APP_DIR / "icon.png"
#: The web desk's built pages (`npm run build` in web\, webdesk.py). The
#: sources under web\ never ship (.gitattributes); a release that ships
#: the web desk builds this folder in CI and places it here.
WEB_DIST = APP_DIR / "web" / "dist"

# ---- D30: the checkout is "DeskIT Dev" and never collides with the release

#: The suffix that keeps the checkout's kernel objects apart from the
#: installed copy's: ``""`` for a release, ``".dev"`` for DeskIT Dev,
#: ``".test"`` for the stranger's copy — beside both of the others.
DEV_SUFFIX: str = ".dev" if DEVELOPER else ".test" if STRANGER else ""

#: What the window titles, the dot tooltip and the dashboard bar append.
#: Nothing for the stranger's copy: the stranger sees no tag.
DEV_TAG: str = "Dev" if DEVELOPER else ""

def _package_family() -> str:
    """The MSIX package family this process runs inside — the Store copy
    (DISTRIBUTION_PLAN.md 10.7) and every process it starts — or "".
    Asked of Windows, not of the CHANNEL word: the word says how a copy
    came, this says whether Windows is virtualising its AppData and its
    registry right now. A private kernel32 handle (the argtypes trap)."""
    try:
        import ctypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        size = ctypes.c_uint32(0)
        # 122 = ERROR_INSUFFICIENT_BUFFER: there IS a package, this long.
        # 15700 = APPMODEL_ERROR_NO_PACKAGE: a plain process.
        if k32.GetCurrentPackageFamilyName(ctypes.byref(size), None) != 122:
            return ""
        buf = ctypes.create_unicode_buffer(size.value)
        if k32.GetCurrentPackageFamilyName(ctypes.byref(size), buf) != 0:
            return ""
        return buf.value
    except (OSError, AttributeError, ImportError):
        return ""            # Windows before 8, or no kernel32 to ask


#: "YoavShimron.DeskITApp_d0r2ms77220w6" inside the Store package, "" in
#: every other copy.
PACKAGE_FAMILY: str = _package_family()
PACKAGED: bool = bool(PACKAGE_FAMILY)
#: The package's application id (packaging/store/AppxManifest.xml).
PACKAGE_APP: str = "DeskIT"

#: AppUserModelID for the taskbar: neutral (D5), and distinct for Dev.
#: Inside the package it is the package's own — family!application — so
#: the windows group under the Start tile and a pin launches the package.
APP_ID: str = (f"{PACKAGE_FAMILY}!{PACKAGE_APP}" if PACKAGED
               else "DeskIT.Dev" if DEVELOPER
               else "DeskIT.Test" if STRANGER else "DeskIT.App")

# ---- the channel this copy came through (chapter 10 §10.4, chapter 11)

CHANNELS = ("github", "winget", "store")
#: One word, written by the installer beside python\ and app\ (never
#: inside app\, which the archive fills): github, winget or store.
CHANNEL_FILE = APP_DIR.parent / "CHANNEL"


def read_channel(path: Path | None = None) -> tuple[str, str]:
    """`(channel, note)`: the word in the file, or github with a note
    saying why — a missing file is the checkout or a hand-made tree, an
    unknown word is a broken install. Never raises."""
    path = CHANNEL_FILE if path is None else path
    try:
        word = path.read_text("utf-8").strip().lower()
    except FileNotFoundError:
        return "github", ""
    except OSError as e:
        return "github", f"CHANNEL unreadable ({e}); assuming github"
    if word in CHANNELS:
        return word, ""
    return "github", f"CHANNEL says {word!r}, not one of {CHANNELS}; assuming github"


CHANNEL, CHANNEL_NOTE = read_channel()

#: The public site (GitHub Pages of the repository, D26): the guide,
#: the privacy policy and the terms live under it — one prefix for
#: the wizard's links, About, the winget manifest and the listings.
PAGES_URL = "https://deskit-app.github.io/DeskIT"


def short(path) -> str:
    """A path the way a size line prints it: `%LOCALAPPDATA%\DeskIT\models\…`
    for the per-user tree, the app folder's name for the checkout's own
    tree, the full path otherwise."""
    text = str(path)
    app = str(APP_DIR)
    if text.lower().startswith(app.lower().rstrip("\\") + "\\"):
        return APP_DIR.name + text[len(app.rstrip("\\")):]
    local = os.environ.get("LOCALAPPDATA") or ""
    if local and text.lower().startswith(local.lower().rstrip("\\") + "\\"):
        return "%LOCALAPPDATA%" + text[len(local.rstrip("\\")):]
    return text


def kernel_name(base: str) -> str:
    """``Local\\DeskIT.instance`` → ``Local\\DeskIT.dev.instance`` for Dev.

    The insertion point is after the app's own name, so the family of
    names stays sortable and the release's names are untouched.
    """
    if not DEV_SUFFIX:
        return base
    head, sep, tail = base.partition("DeskIT")
    if not sep:
        return base + DEV_SUFFIX
    return f"{head}{sep}{DEV_SUFFIX}{tail}"


# ---- folders

#: The data sub-folders that must exist before the app writes anything.
#: In the flat (portable) layout only the three folders the app ALREADY
#: made for itself before this module existed — a checkout must not grow
#: new untracked folders just because paths.py knows their names (D4).
_ENSURE_INSTALLED = ("LOGS_DIR", "RECENT_DIR", "PENDING_DIR", "PROBLEMS_DIR",
                     "CACHE_DIR", "TMP_DIR")
_ENSURE_FLAT = ("RECENT_DIR", "PENDING_DIR", "PROBLEMS_DIR")


def ensure() -> Path:
    """Create ``DATA_DIR`` and the sub-folders the app writes into at start.

    Idempotent and cheap; never raises for a folder that already exists.
    Returns ``DATA_DIR`` so a caller can log it in one line.
    """
    for name in (_ENSURE_FLAT if FLAT else _ENSURE_INSTALLED):
        _rel(name).mkdir(parents=True, exist_ok=True)
    return DATA_DIR


#: Windows' own folders a setting may start with, as ``{pictures}/DeskIT``
#: (the KNOWNFOLDERID GUIDs). Since 2026-10-03 the pictures and the
#: recordings go there by default: the old ``captures`` sat under
#: ``DATA_DIR``, which nobody finds, and which a Store uninstall deletes
#: with the app — the person's own screenshots and videos with it (the
#: owner's Store walk, item 17). A full-trust package writes these real
#: folders, not a virtualised copy, and they outlive an uninstall.
KNOWN_FOLDERS = {"pictures": "33E28130-4E1E-4676-835A-98395C3BC3BB",
                 "videos": "18989B1D-99B5-455B-841C-AB7C74E4DDFC"}
_FALLBACK_FOLDERS = {"pictures": "Pictures", "videos": "Videos"}


def known_folder(name: str) -> Path:
    """Where Windows keeps `name` ("pictures", "videos") for this user —
    SHGetKnownFolderPath, so a Pictures folder moved to another drive or
    into OneDrive is the one answered. ``~\\Pictures`` when the call fails.

    A private ``WinDLL``: declaring argtypes on ``ctypes.windll.shell32``
    would change them for every module (AGENTS, the capture.py trap)."""
    guid = KNOWN_FOLDERS[name]
    try:
        import ctypes
        import uuid

        class GUID(ctypes.Structure):
            _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16),
                        ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]

        u = uuid.UUID(guid)
        g = GUID(u.fields[0], u.fields[1], u.fields[2],
                 (ctypes.c_ubyte * 8)(*u.bytes[8:]))
        shell = ctypes.WinDLL("shell32")
        ole = ctypes.WinDLL("ole32")
        shell.SHGetKnownFolderPath.argtypes = [
            ctypes.POINTER(GUID), ctypes.c_uint32, ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_wchar_p)]
        shell.SHGetKnownFolderPath.restype = ctypes.c_long
        out = ctypes.c_wchar_p()
        hr = shell.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(out))
        try:
            if hr == 0 and out.value:
                return Path(out.value)
        finally:
            ole.CoTaskMemFree(out)
    except Exception:                                      # noqa: BLE001
        pass
    return Path.home() / _FALLBACK_FOLDERS[name]


def resolve_folder(folder: str | os.PathLike) -> Path:
    """A user-typed folder: absolute stays; relative is under ``DATA_DIR``;
    ``{pictures}/…`` and ``{videos}/…`` start in Windows' own folders.

    Used for ``[capture] folder`` and friends. Relative to the DATA folder
    and not the working directory, because the app is launched from a
    shortcut, a .vbs and a scheduled task, and all three have different
    ideas about the working directory. In portable mode ``DATA_DIR`` is the
    code folder, which is exactly what those settings meant before.
    """
    text = os.fspath(folder)
    for name in KNOWN_FOLDERS:
        mark = "{" + name + "}"
        if text.lower().startswith(mark):
            rest = text[len(mark):].lstrip("/\\")
            base = known_folder(name)
            return base / rest if rest else base
    path = Path(text).expanduser()
    if not path.is_absolute():
        path = DATA_DIR / path
    return path


def _windows_folder(call: str, fallback: str) -> Path:
    """GetSystemDirectoryW / GetWindowsDirectoryW, through a private
    ``WinDLL`` (argtypes on ``ctypes.windll`` leak into every module), with
    the environment only when the call fails."""
    try:
        import ctypes

        buf = ctypes.create_unicode_buffer(520)
        n = getattr(ctypes.WinDLL("kernel32"), call)(buf, len(buf))
        if 0 < n < len(buf):
            return Path(buf.value[:n])
    except Exception:                                      # noqa: BLE001
        pass
    root = os.environ.get("SystemRoot") or os.environ.get("windir") or r"C:\Windows"
    return Path(root) / fallback if fallback else Path(root)


def system_tool(*parts: str) -> str:
    """The full path of a program Windows keeps in System32 —
    ``system_tool("powercfg.exe")``,
    ``system_tool("WindowsPowerShell", "v1.0", "powershell.exe")``.

    Never a bare name (2026-12-05 audit, W4): CreateProcess looks for a
    bare name in the folder of the exe that runs us (``python\\`` beside
    ``app\\`` on an installed copy) and in the CURRENT DIRECTORY before it
    reaches System32, so a ``powershell.exe`` in either would run as this
    user instead of Windows' own."""
    return str(_windows_folder("GetSystemDirectoryW", "System32").joinpath(*parts))


def windows_tool(name: str) -> str:
    """The full path of a program in the Windows folder itself
    (``explorer.exe``), for the same reason as ``system_tool``."""
    return str(_windows_folder("GetWindowsDirectoryW", "").joinpath(name))


def powershell() -> str:
    """Windows PowerShell 5.1 by full path (the WinRT projection lives
    there; pwsh 7 has none)."""
    return system_tool("WindowsPowerShell", "v1.0", "powershell.exe")


#: Where NVIDIA's driver puts nvidia-smi: System32 since the R418-era
#: DCH drivers (this PC, 2026-12-05), the NVSMI folder before them.
NVSMI_FOLDER = (r"NVIDIA Corporation", "NVSMI")


def nvidia_smi() -> str:
    """nvidia-smi by full path: System32 first, then the old NVSMI folder
    under Program Files. When neither holds it, the System32 path anyway —
    running it raises FileNotFoundError, which every caller already reads
    as "no NVIDIA card" — and never the bare name, whose search would
    reach ``PATH``, which the GPU pack prepends with a folder of its own
    (packs.activate)."""
    first = system_tool("nvidia-smi.exe")
    if os.path.isfile(first):
        return first
    for env in ("ProgramW6432", "ProgramFiles"):
        base = os.environ.get(env)
        if base:
            old = os.path.join(base, *NVSMI_FOLDER, "nvidia-smi.exe")
            if os.path.isfile(old):
                return old
    return first


def describe() -> str:
    """One line for a log or the Files card."""
    mode = "portable" if FLAT else "installed"
    if DEVELOPER:
        mode = "developer (DeskIT Dev)"
    elif STRANGER:
        mode = "stranger (the checkout run as an installed copy)"
    return f"{mode}: code {APP_DIR}, data {DATA_DIR}"
