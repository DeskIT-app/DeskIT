"""What follows a person from one PC to the next, and what never leaves.

DISTRIBUTION_PLAN.md decision D31: a signed-in user sees the same
vocabulary, settings and history on every PC. Local-first — the files in
DATA_DIR stay the working copy, so dictation never waits on the network;
this module turns them into rows and rows back into files, and sb.py
carries the rows. Nothing here opens a socket, reads a key or takes a
``Config`` object: every function works on the flat dicts the files
already are, so a key field cannot be reached by accident (chapter 8.7).

Three stores, three shapes:

``settings.toml`` -> ``settings_sync`` (one jsonb blob).
    The override set minus every MACHINE-BOUND key — the [privacy] gates
    (a consent is a row in THIS PC's consent.json), the phone endpoint,
    the audio and camera devices, the hardware tier and the local
    model, every hotkey, every folder, every corner and position, the
    Ollama models this machine happens to have. ``syncable()`` is the
    rule and ``test_sync_serializer_drops_sync_false`` holds it. Last
    writer wins by the server's ``updated_at``.

``vocab.json`` -> ``vocab_sealed`` (one row per learned correction).
    Each row sealed under the account key by sb.py (migration 0010: the
    server holds a keyed hash of the heard form and a sealed value, and
    can neither read a word nor make one up; 0001's ``vocab_sync`` held
    them in the clear and is only read once more, by a copy that synced
    in it). The rows here are the words themselves, as before.
    Merged as a union keyed by what was heard: the higher ``hits`` wins,
    the newer ``meant`` wins a tie. A word forgotten here since the last
    sync (in the snapshot ``cursor.json`` keeps, gone from the file) is
    pushed as a tombstone, and a tombstone pulled from another PC
    removes the word here.

``transcripts.log`` -> ``history`` (one row per event, append-only).
    Pushed from where the cursor left off; what other PCs said is pulled
    into ``sync\\history.log`` as REMOTE lines that history.py folds into
    the Said page with the other machine's name on the row.

These files are one of each on a PC and name no owner, so what a store
may send also depends on who was here before: sb._take_over marks what
another account left behind, and the marks here are how it is recognised
without being kept a second time.

The cursors — what was last pushed and pulled — live in ``sync\\cursor.json``
under DATA_DIR, never in settings.toml (they are this PC's alone).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import paths

log = logging.getLogger("app")

# --------------------------------------------------------------- settings

#: Whole sections that describe THIS machine, not the person.
LOCAL_SECTIONS: frozenset[str] = frozenset({
    "privacy", "server", "audio", "hardware", "setup", "updates", "notify",
    "awake", "account", "sync", "tests", "local",
})
#: Top-level keys that are the machine's.
LOCAL_KEYS: frozenset[str] = frozenset({"backend", "paste_chord"})
#: A key whose last segment ends with one of these stays home: the
#: bindings, the devices, the folders, the corners, the Ollama models.
LOCAL_SUFFIXES: tuple[str, ...] = ("hotkey", "chord", "device", "folder",
                                   "_dir", "corner", "url", "ollama_model",
                                   "local_model")
#: ...and whose last segment IS one of these: positions, the port, paths.
LOCAL_LAST: frozenset[str] = frozenset({"x", "y", "scale", "port", "host",
                                        "path", "dir", "file"})
#: Keys whose VALUE can destroy or expose what is on another PC: never
#: pushed, and ignored in a pull. The blob is plaintext and the server
#: (or a stolen session) can write it (audit 2026-11-09, security-server
#: F2): `history.keep_days = 1` arriving here prunes transcripts.log to a
#: day on every installed copy at its next start, and 0 stops writing it.
#: Read 2026-11-10 over the 131 keys of defaults.toml that the rules above
#: let through; these are the ones of that kind:
#:   history.keep_days     prunes transcripts.log (history.apply)
#:   study.corpus_keep     trims corpus\ (study.Corpus)
#:   vocab.keep_audio      trims recent\, the recordings (spool.Spool)
#:   problems.keep_resolved  drops answered reports from problems.json
#:   feedback.placeholder  is PASTED at the cursor of every dictation: a
#:                         line break in it runs in a terminal
#: An allowlist of the Settings place's rows would not close it:
#: history.keep_days is one of them (Privacy > KEPT ON THIS PC).
NEVER_SYNC: frozenset[str] = frozenset({
    "history.keep_days", "study.corpus_keep", "vocab.keep_audio",
    "problems.keep_resolved", "feedback.placeholder",
})

#: The blob's cap, the migration's CHECK (64 KB).
SETTINGS_MAX_BYTES = 65536


def syncable(key: str) -> bool:
    """May this settings key leave the PC? False for everything that
    names a device, a folder, a key binding, a position, a port, the
    hardware tier or a consent — and for ``NEVER_SYNC``, whose value
    would delete or expose something on the PC it lands on."""
    key = str(key).strip()
    if not key or key in NEVER_SYNC:
        return False
    section, _, rest = key.partition(".")
    if not rest:                                   # a top-level key
        return key not in LOCAL_KEYS and not key.endswith(LOCAL_SUFFIXES)
    if section in LOCAL_SECTIONS:
        return False
    last = rest.rsplit(".", 1)[-1]
    if last in LOCAL_LAST or last.endswith(LOCAL_SUFFIXES):
        return False
    return True


def settings_payload(overrides: dict[str, object]) -> dict[str, object]:
    """The part of the override set that may travel, as one flat dict."""
    out = {k: v for k, v in overrides.items() if syncable(k)}
    if len(json.dumps(out, ensure_ascii=False).encode("utf-8")) > SETTINGS_MAX_BYTES:
        raise ValueError("the settings blob is over 64 KB — that is not a "
                         "settings file, it is something else")
    return out


#: Keys a pull never APPLIES: their value steers what this PC sends, says
#: or switches on — text that goes into a model's prompt, which provider or
#: model a request goes to, a device, an act with no press behind it, this
#: machine's graphics card, a card's keys or position, a Ctrl+C in a
#: terminal (security audit 2026-12-05, A3 and L2). The blob is plaintext
#: and any session of the account, or the server, can write it, so a value
#: that arrives for one of these is ignored and this PC keeps its own.
#:
#: TWO STEPS, because a copy from before reads the blob the old way (last
#: writer wins on the WHOLE blob: a key missing from it is reset to its
#: default there), and the owner's installed copy shares an account with
#: his Dev copy:
#:   1.0.11  a PC still PUSHES every one of these exactly as before
#:           (syncable() and settings_payload() are unchanged), so a
#:           1.0.8-1.0.10 copy that pulls sees no change at all; but no
#:           1.0.11+ copy ever applies one (applies(), merge_settings()),
#:           which closes the attack for every copy that has it.
#:           translate.target is also held to translate.LANGUAGES at the
#:           prompt, whatever the file says.
#:   1.0.12  once no copy older than 1.0.11 signs in (devices.app_version
#:           and last_seen, read on the live project before that release),
#:           the push stops too: settings_payload() filters by applies()
#:           instead of syncable() (which also stops HELD_HERE and every
#:           other key outside APPLIED), and then vocab.terms (the names a
#:           person mentions, audit P7) is no longer readable in the
#:           plaintext blob. Until then it is, as it was before.
#:
#:   the prompts       translate.target (put into the translate system
#:                     prompt word for word), vocab.terms (the decoder's seed
#:                     hotwords), vocab.max_terms and vocab.hebrew_after_hits
#:                     (how many, and which, learned words reach the
#:                     decoder's prompt: the second is the guard against
#:                     one-hit Hebrew phrases inventing words, AGENTS.md)
#:   the providers     by their shape, below: every *.prefer (which
#:                     provider goes first; "ollama" is the person's choice
#:                     that the text stays on this PC), every model id
#:                     (*_model, *.model, *.models: one provider's id goes
#:                     into the request's path), every *_fallback and
#:                     cold_to_* (each adds a second provider as a
#:                     destination); and lookup.keep_alive, how long the
#:                     local model holds this machine's graphics card
#:   the devices       capture.audio (the microphone on every screen
#:                     recording), camera.size and camera.fps (what this
#:                     camera is asked for), visual_qa.voice (a voice
#:                     installed on this PC, an argument to PowerShell)
#:   no press          visual_qa.auto_send (a spoken question goes to the
#:                     model with the screen, unconfirmed), and
#:                     visual_qa.echo_to_field (it is also typed into the
#:                     field that has the focus)
#:   this machine      the whole [room] section (this graphics card and the
#:                     games on it: a forged number unloads the models), a
#:                     card's own keys (*_key: review.accept_key ...) and its
#:                     position (card_x, card_y)
#:   a terminal        lookup.skip_consoles (false turns the lookup key's
#:                     copy into a real Ctrl+C, which stops what runs there)
#: What IS applied is a list of its own, read key by key (APPLIED, below),
#: and a key that is not on it is never applied, a new one included. This
#: module names no provider (test_sb_imports_are_narrow), which is one
#: reason the provider keys go by their shape; the other is that a NEW key
#: of these shapes is classified the moment it is written: never applied,
#: whatever its section.
STEERS: frozenset[str] = frozenset({
    "translate.target", "vocab.terms", "vocab.max_terms", "vocab.hebrew_after_hits",
    "lookup.keep_alive", "capture.audio", "camera.size", "camera.fps", "visual_qa.voice",
    "visual_qa.auto_send", "visual_qa.echo_to_field", "lookup.skip_consoles",
})
#: The shapes: a whole section...
STEERING_SECTIONS: frozenset[str] = frozenset({"room"})
#: ...a last segment that IS one of these...
STEERING_LAST: frozenset[str] = frozenset({
    "prefer", "model", "models", "target", "terms", "voice", "audio",
    "keep_alive", "auto_send", "card_x", "card_y",
})
#: ...that ends with one of these...
STEERING_SUFFIXES: tuple[str, ...] = ("_model", "_models", "_prefer", "_voice", "_fallback",
                                      "_key")
#: ...or that starts with one of these.
STEERING_PREFIXES: tuple[str, ...] = ("cold_to_",)


def steers(key: str) -> bool:
    """Does this key's value steer a prompt, a provider, a device, an act
    without a press, this machine or a terminal (``STEERS`` and its
    shapes)? A value that arrives for such a key is never applied."""
    key = str(key).strip()
    if key in STEERS:
        return True
    section, _, rest = key.partition(".")
    if rest and section in STEERING_SECTIONS:
        return True
    last = key.rsplit(".", 1)[-1]
    return (last in STEERING_LAST or last.endswith(STEERING_SUFFIXES)
            or last.startswith(STEERING_PREFIXES))


#: The keys a pull may APPLY on this PC, and no other (security review
#: 2026-12-05, X3). Until then the rule was a deny-list, "travels and does
#: not steer", so any key it had not thought of was applied, one that
#: defaults.toml does not even hold included (`capture.system_sound`, read
#: by config.py, records the PC's sound into every screen recording). Now
#: a key is applied only when it is written here, spelled exactly. Each
#: was read against one question: could a forged value send text, audio, a
#: screenshot or a key anywhere, start something without a press, change a
#: privacy choice the person made, or race the clipboard? The keys of
#: defaults.toml that travel and do not steer but failed it are HELD_HERE,
#: with the reason; every other key is treated as the STEERS keys are:
#: still pushed (step one above), never applied, this PC's value kept.
#: test_a_pull_applies_only_the_keys_read_one_by_one holds that every key
#: here is in defaults.toml, travels and does not steer, and that every key
#: of defaults.toml that travels is here, steers or is HELD_HERE, so a new
#: one fails until somebody has read it. One is in no list here on purpose:
#: [polish]'s timeout named after its first provider, because this module
#: names no provider (test_sb_imports_are_narrow). A measurement nobody
#: sets by hand, so it is simply not applied; the test names it.
APPLIED: tuple[str, ...] = (
    "auto_language", "auto_pause_fullscreen", "fallback_to_local", "indicator",
    "latch_max_seconds", "max_seconds", "min_seconds", "splash",
    "camera.copy_to_clipboard", "camera.edit_after_shot", "camera.enabled", "camera.mirror",
    "camera.timer",
    "capture.after_shot", "capture.announce", "capture.copy_clip_path",
    "capture.copy_to_clipboard", "capture.cursor", "capture.enabled", "capture.fps",
    "capture.max_minutes", "capture.quality", "capture.toast_seconds", "capture.toast_stack",
    "desk.web",
    "feedback.enabled", "feedback.retry_seconds",
    "hint.after_ms", "hint.compact", "hint.enabled", "hint.hush",
    "history.nothing_heard",
    "lookup.both_ways", "lookup.cache_entries", "lookup.dwell_ms", "lookup.hebrew_share",
    "lookup.max_chars", "lookup.max_height", "lookup.max_width", "lookup.strip_niqqud",
    "polish.cerebras_timeout_s", "polish.cloud_wait_s",
    "polish.max_wait_s", "polish.min_chars", "polish.warm_up",
    "problems.enabled", "problems.keep_audio",
    "punctuate.max_wait_s", "punctuate.nikud",
    "review.avoid_notify", "review.card_families", "review.card_seconds",
    "review.fix_in_field", "review.llm_per_day", "review.max_changes",
    "review.max_clip_seconds", "review.witness",
    "shelf.enabled", "shelf.hush_notifications", "shelf.rows",
    "study.idle_minutes", "study.llm_per_day", "study.max_clip_seconds",
    "study.read_goal_hours", "study.read_sentences",
    "translate.ollama_timeout_s", "translate.timeout_s",
    "visual_qa.cloud_timeout_s", "visual_qa.enabled", "visual_qa.max_side_px",
    "visual_qa.num_predict", "visual_qa.ollama_timeout_s", "visual_qa.speak",
    "visual_qa.warm_on_press", "visual_qa.warmup", "visual_qa.window_alpha",
    "vocab.enabled", "vocab.replace_after_hits",
)
_APPLIED: frozenset[str] = frozenset(APPLIED)

#: Keys of defaults.toml that travel and do not steer by the rules above,
#: and are still never applied from a pull, each for its reason (X3).
#: Pushed as before; this PC keeps its own value.
HELD_HERE: dict[str, str] = {
    "polish.when": "whether every dictation's text goes to a cloud model "
                   "(never -> cloud sends it all to the person's provider)",
    "punctuate.auto": "sends every dictation's text to the punctuation model, unasked",
    "review.enabled": "the second reading sends dictations' text to a model, unasked",
    "study.enabled": "the study pass sends dictations' text to a model while idle",
    "restore_delay_ms": "0 races the clipboard restore against the paste, so the "
                        "previous clipboard (a copied password) can be pasted",
    "translate.settle_ms": "0 races the copy: the key falls to select-all, and the "
                           "whole field goes to the model and is pasted over",
    "translate.max_chars": "the guard that keeps a whole document caught by "
                           "select-all from going to the model",
    "punctuate.max_chars": "the same guard for the punctuate key, which also "
                           "takes the whole field when nothing is selected",
    "capture.toast_in_shots": "false keeps the cards, and what they say, out of every "
                              "screenshot and recording (the class of capture.audio)",
    "capture.always_save": "false keeps every capture off the disk until Save: "
                           "a privacy choice by its own comment",
    "problems.shot": "a photograph of every screen in a report, which can be "
                     "uploaded to the account's server",
}


def applies(key: str) -> bool:
    """May a value for this key that arrived in a pull be written here?
    Only for a key of ``APPLIED``, spelled exactly (X3). Every other key —
    one that stays home (``syncable``), one that steers (``steers``), one
    of ``HELD_HERE``, one this version has never heard of — keeps this
    PC's own value."""
    return isinstance(key, str) and key in _APPLIED


def merge_settings(local: dict[str, object], remote: dict[str, object]) -> dict[str, object]:
    """The override set this PC should hold after a pull: its own value
    for every key a pull does not apply — its machine-bound keys, every key
    that steers, every key held here and every key outside ``APPLIED``
    (what arrived for one is ignored, audit 2026-12-05 and X3) — and the
    other PC's applicable ones IN PLACE of its own (last writer wins on the
    whole blob, so a key the other PC reset to its default disappears here
    too)."""
    kept = {k: v for k, v in local.items() if not applies(k)}
    kept.update({k: v for k, v in remote.items() if applies(k)})
    return kept


# ------------------------------------------------------------------ vocab

_STAMP = "%Y-%m-%d %H:%M:%S"


def _iso(local_stamp: str | None) -> str | None:
    """vocab.json's 'YYYY-mm-dd HH:MM:SS' (local time) -> ISO 8601 UTC."""
    if not local_stamp:
        return None
    try:
        when = datetime.strptime(str(local_stamp), _STAMP)
    except ValueError:
        return None
    return when.astimezone(timezone.utc).isoformat(timespec="seconds")


def _local_stamp(iso: str | None) -> str:
    """The way back: an ISO timestamp -> vocab.json's local stamp."""
    if not iso:
        return time.strftime(_STAMP)
    try:
        when = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return time.strftime(_STAMP)
    return when.astimezone().strftime(_STAMP)


def vocab_rows(corrections: list[dict], snapshot: dict | None = None) -> list[dict]:
    """Every learned correction as a row, plus a tombstone for each word
    the snapshot remembers and the file no longer holds (forgotten here
    since the last sync). ``vocab_changed`` picks what to push."""
    rows: list[dict] = []
    seen: set[str] = set()
    for entry in corrections:
        heard = str(entry.get("heard") or "").strip()
        meant = str(entry.get("meant") or "").strip()
        hits = int(entry.get("hits", 1) or 0)
        # hits == 0 is study.py's own inference (learn_auto): a machine's
        # guess stays on that machine; a person's correction travels.
        if not heard or not meant or hits <= 0:
            continue
        key = heard.lower()
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "heard": heard[:200],
            "meant": meant[:200],
            "hits": min(hits, 1_000_000),
            "last_used": _iso(entry.get("last")),
            "deleted": False,
        })
    for key in (snapshot or {}):
        if key.lower() not in seen:
            rows.append({"heard": key[:200], "meant": "", "hits": 0,
                         "last_used": None, "deleted": True})
    return rows


def merge_vocab(corrections: list[dict], remote: list[dict]) -> tuple[list[dict], int]:
    """The local list after the other PCs' rows are folded in, and how
    many entries changed. A remote tombstone removes the word; a remote
    row with more hits wins; equal hits, the newer ``last_used`` wins
    ``meant``; a word this PC never heard of is added. Auto-learned
    fields (study.py's ``auto_hits``, ``auto_srcs``, ``glossary_only``)
    are this machine's evidence and are kept as they are."""
    by_key: dict[str, dict] = {}
    for entry in corrections:
        by_key.setdefault(str(entry.get("heard") or "").strip().lower(), entry)
    changed = 0
    out = list(corrections)
    for row in remote:
        heard = str(row.get("heard") or "").strip()
        if not heard:
            continue
        key = heard.lower()
        mine = by_key.get(key)
        if row.get("deleted"):
            if mine is not None:
                out = [e for e in out if e is not mine]
                by_key.pop(key, None)
                changed += 1
            continue
        meant = str(row.get("meant") or "").strip()
        if not meant:
            continue
        hits = int(row.get("hits") or 0)
        stamp = _local_stamp(row.get("last_used"))
        if mine is None:
            entry = {"heard": heard, "meant": meant, "hits": hits, "last": stamp}
            out.append(entry)
            by_key[key] = entry
            changed += 1
            continue
        my_hits = int(mine.get("hits", 1) or 0)
        newer = bool(row.get("last_used")) and stamp > str(mine.get("last") or "")
        if hits > my_hits:
            mine["hits"] = hits
            mine["meant"] = meant
            mine["last"] = max(stamp, str(mine.get("last") or ""))
            changed += 1
        elif hits == my_hits and newer and meant != mine.get("meant"):
            mine["meant"] = meant
            mine["last"] = stamp
            changed += 1
    return out, changed


def vocab_snapshot(corrections: list[dict]) -> dict[str, dict]:
    """What the file holds right now, keyed by the heard form — the
    memory that turns a later absence into a tombstone and an unchanged
    row into nothing to push."""
    out: dict[str, dict] = {}
    for e in corrections:
        heard = str(e.get("heard") or "").strip()
        hits = int(e.get("hits", 1) or 0)
        if heard and str(e.get("meant") or "").strip() and hits > 0:
            out[heard] = {"hits": hits, "meant": str(e.get("meant") or "").strip()}
    return out


def vocab_changed(rows: list[dict], snapshot: dict | None) -> list[dict]:
    """The rows worth pushing: new since the snapshot, changed since it,
    or a tombstone. With no snapshot (the first sync) every row goes."""
    if not snapshot:
        return [r for r in rows if not r.get("deleted")]
    out: list[dict] = []
    for row in rows:
        if row.get("deleted"):
            out.append(row)
            continue
        was = snapshot.get(row["heard"])
        if was is None or int(was.get("hits", -1)) != row["hits"]                 or str(was.get("meant") or "") != row["meant"]:
            out.append(row)
    return out


# ------------------------------------------- what another account left here

def mark(*parts) -> str:
    """One setting or one word pair as 16 hex digits: state.json keeps a
    list to look things up in (sb._take_over), and a list that only has to
    answer "was this here?" need not say any of it."""
    body = json.dumps(parts, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


def word_mark(entry: dict) -> str:
    """A learned pair, or a row of one. ``hits`` is left out: the same pair
    with another count is still the same word."""
    return mark(str(entry.get("heard") or "").strip().lower(),
                str(entry.get("meant") or "").strip())


def setting_marks(overrides: dict[str, object]) -> list[str]:
    """Every key of the override set that may travel, with its value."""
    return sorted(mark(k, v) for k, v in overrides.items() if syncable(k))


# ---------------------------------------------------------------- history

#: The event kinds that travel (history.KINDS minus errors and discards,
#: which are this machine's noise).
HISTORY_KINDS: tuple[str, ...] = ("dictation", "translate", "punctuate",
                                  "lookup", "learned")
HISTORY_BATCH = 500
TEXT_MAX = 4000
#: The ``source`` a phone seals into a history row when the cloud backup
#: carried the dictation (PHONE_LINK_PLAN.md stage 2b): what was said, its
#: recording deleted on the phone, the text alone sent on to the PCs.
CLOUD_SOURCE = "phone-cloud"
#: How such a row's engine reads in a REMOTE line, ahead of the engine:
#: ``cloud:<engine>``. history.py takes it off again and marks the row.
CLOUD_ENGINE = "cloud:"


def _stamped(events):
    """The events a row is made of, oldest first, each with the stamp its
    row carries (``history_rows`` says why two can differ from the log)."""
    last: dict[str, datetime] = {}                     # kind -> the ts just used
    for ev in sorted(events, key=lambda e: e.when):
        if ev.kind not in HISTORY_KINDS or not (ev.text or "").strip():
            continue
        when = ev.when.astimezone(timezone.utc).replace(
            microsecond=ev.when.microsecond // 1000 * 1000)
        prev = last.get(ev.kind)
        if prev is not None and when <= prev:
            when = prev + timedelta(milliseconds=1)
        last[ev.kind] = when
        yield ev, when


def history_floor(events) -> str | None:
    """The stamp of the newest row these events make, or None for none."""
    newest = max((when for _ev, when in _stamped(events)), default=None)
    return newest.isoformat(timespec="milliseconds") if newest else None


def history_rows(events, device_id: str, after: str | None) -> list[dict]:
    """The rows this PC pushes: every event newer than ``after`` (an ISO
    stamp, or None for all of them), oldest first, at most one batch.

    A row is keyed on the server by (device, ts, kind), so two events
    of one kind must never share a ``ts``. The log's milliseconds are
    kept, and an event stamped like the one before it (two second-
    reading verdicts accepted in one press land in the same
    millisecond) is moved one millisecond later — deterministically,
    from the file's order, so a re-push after a lost cursor lands on
    the same rows. Until 2026-09-20 the stamp was whole seconds and
    every batch with such a pair was refused as a whole ("ON CONFLICT
    DO UPDATE command cannot affect row a second time"): the owner's
    Dev copy pushed nothing for two days.
    """
    rows: list[dict] = []
    since = _parse_iso(after)
    for ev, when in _stamped(events):
        if since is not None and when <= since:
            continue
        rows.append({
            "device_id": device_id,
            "ts": when.isoformat(timespec="milliseconds"),
            "kind": ev.kind,
            "text": str(ev.text)[:TEXT_MAX],
            "raw": (str(ev.source)[:TEXT_MAX] if ev.source and ev.source != ev.text
                    else None),
            "engine": str(ev.engine or "")[:32],
            "seconds": (float(ev.seconds) if ev.seconds is not None else None),
        })
        if len(rows) >= HISTORY_BATCH:
            break
    return rows


def _parse_iso(text: str | None) -> datetime | None:
    if not text:
        return None
    try:
        when = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when


def remote_line(row: dict, device_name: str) -> str:
    """One row of another PC as a transcripts.log line history.py reads:
    ``<local stamp> | REMOTE | <kind> | <device> | <engine> | <seconds>s | <text>``,
    the text's newlines kept, on ONE line (history.one_line escapes and marks
    it; 2026-12-05 audit I1 — a raw line break let a text start a record of
    its own on the Said page). The other fields are one-line words: no pipe,
    no line break, no control or invisible mark (_field).
    A learned row's text is written ``<raw> || <text>`` — what was shown
    and what it was fixed to, the CORRECTED line's shape — so the pair
    reaches the Corrections page's Lately list on this PC too. A phone's
    dictation the cloud carried (``source`` CLOUD_SOURCE) has its engine
    written ``cloud:<engine>``, so the Said page can say so."""
    when = _parse_iso(row.get("ts")) or datetime.now(timezone.utc)
    local = when.astimezone()
    stamp = local.strftime("%Y-%m-%d %H:%M:%S") + f",{local.microsecond // 1000:03d}"
    kind = _field(row.get("kind") or "dictation")
    device = _field(device_name or "another PC")[:40]
    engine = _field(row.get("engine") or "")
    if row.get("source") == CLOUD_SOURCE:
        engine = CLOUD_ENGINE + engine
    seconds = row.get("seconds")
    secs = f"{float(seconds):.1f}s" if seconds is not None else ""
    text = str(row.get("text") or "")
    if kind == "learned" and row.get("raw") and " || " not in text:
        text = f"{row['raw']} || {text}"
    import history
    return history.one_line(stamp, f"REMOTE | {kind} | {device} | {engine} | {secs} | {text}")


def _field(value) -> str:
    """A middle field of a REMOTE line: the device's name and the engine are
    plain text on the server (devices.name, history.engine), so a pipe, a
    line break, a control or an invisible mark in them must not move a
    field or start a line. Each is a space; runs of space are one."""
    import unicodedata
    text = "".join(" " if c == "|" or unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp")
                   else c for c in str(value))
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------- cursors

def cursor_path() -> Path:
    return paths.SYNC_DIR / "cursor.json"


def remote_history_path() -> Path:
    return paths.SYNC_DIR / "history.log"


def read_cursor() -> dict:
    try:
        data = json.loads(cursor_path().read_text("utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_cursor(cursor: dict) -> None:
    path = cursor_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".json.{os.getpid()}.new")
    tmp.write_text(json.dumps(cursor, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   "utf-8")
    os.replace(tmp, path)


def append_remote_history(lines: list[str]) -> int:
    """The pulled rows onto sync\\history.log; how many were written."""
    if not lines:
        return 0
    path = remote_history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        for line in lines:
            fh.write(line + "\n")
    return len(lines)


def forget_remote() -> bool:
    """The other PCs' lines alone (the lock changed: they come down
    again, sealed under the new key). True if there was a file."""
    try:
        remote_history_path().unlink()
        return True
    except FileNotFoundError:
        return False
    except OSError as e:
        log.warning("sync: could not remove %s (%s)", remote_history_path().name, e)
        return False


def forget_all() -> list[str]:
    """Sign-out / delete-account: the cursors and the other PCs' lines
    go; this PC's own files are untouched. Returns what was removed."""
    gone: list[str] = []
    for path in (cursor_path(), remote_history_path()):
        try:
            path.unlink()
            gone.append(path.name)
        except FileNotFoundError:
            pass
        except OSError as e:
            log.warning("sync: could not remove %s (%s)", path.name, e)
    return gone


__all__ = [
    "syncable", "settings_payload", "merge_settings",
    "vocab_rows", "merge_vocab", "vocab_snapshot", "vocab_changed",
    "mark", "word_mark", "setting_marks",
    "history_rows", "history_floor", "remote_line", "HISTORY_KINDS", "HISTORY_BATCH",
    "read_cursor", "write_cursor", "append_remote_history", "forget_all", "forget_remote",
    "cursor_path", "remote_history_path",
]
