"""Backend B: local transcription with faster-whisper + the ivrit-ai
Hebrew fine-tune. No network, no quota, no per-request cost.

This exists because the cloud backend has a hard free-tier ceiling
(measured 2026-08-12: 20 requests/day/model). Rotating models stretches
that, but only a local model removes the ceiling — so this is the floor the
app falls back to when every cloud model is spent, and dictation keeps
working offline.

Notes that cost real time to discover, keep them:

- The ivrit-ai fine-tune DEGRADED Whisper's language detection. language
  must always be pinned to "he"; never let it auto-detect. The model is
  Hebrew-only — English dictation would need a different model.
- Whisper only transcribes. The Gemini engine (gone since 2026-11-27)
  also cleaned up fillers, self-corrections and digits; local is rawer.
  `condition_on_previous_text=False` at least stops it looping on
  repetitions, which Whisper is prone to on hesitant speech.
- It also HALLUCINATES A TAIL: the decoder runs past the end of real
  speech and keeps producing fluent text from its training distribution.
  Because this fine-tune was trained on Knesset protocols, what comes out
  is parliamentary — observed live 2026-08-12, a dictation about adding
  cities to an app ended "...אדוני היושב-ראש, חברי הכנסת". Two defences,
  neither of which changes good transcriptions (measured): tightened
  decoder guards, and a tail-only filter for that boilerplate. Silence
  alone does NOT trigger it — that was tested and ruled out; VAD strips
  silence and clicks and the output is empty.
- ...and speech FOLLOWED by quiet does: the decoder closes it the way a
  subtitle file closes, "תודה רבה." (2026-11-29, a fresh install). Those
  words come squeezed into a few ms over the quiet, or onto the fading end
  of the last real word (2026-12-03, two in one evening), and
  invented_ending leaves them out of the text on that evidence, never on
  the words.
- The first construction used to download ~1.6 GB into the Hugging Face
  cache, so the app builds this lazily, only when it is actually needed.
  Since 2026-09-17 that is true of the checkout only (D4): an installed
  copy is handed the folder models.py downloaded and verified, and a
  folder that is not there is a typed ModelMissing BEFORE WhisperModel
  is asked for anything — the library can load, never fetch.
- THE LOAD IS NOT THE DECODE, and they are timed apart (timing,
  last_timing). Measured 2026-09-19 on the RTX with the GPU shared: a 3 s
  sentence decodes in 0.25-0.45 s warm and 12 s in 0.6-0.9 s; the Hebrew
  model loads in 4.8-7.3 s, its first inference costs another 0.5-2.3 s,
  the English detector 4.8-6.6 s more. "Transcription takes a lot of
  time" was those three, timed as if they were the decode — by the
  wizard's sentence page (8.0 s) and by the splash on every start
  (~17 s). Hence the live-settings warm-up (_warm) and english_later.
"""
from __future__ import annotations

import contextlib
import logging
import math
import re
import os
import struct
import sys
import threading
import time
import wave
from io import BytesIO
from pathlib import Path

import cleanup as cleanup_mod
import models as models_mod
import packs as packs_mod
import paths

from .base import TranscriptionError

log = logging.getLogger("app")


def _register_cuda_dlls() -> None:
    """Make the pip-installed CUDA libraries findable.

    CTranslate2 loads cublas64_12.dll / cudnn64_9.dll through the plain
    Windows DLL search path, but pip puts them under
    site-packages/nvidia/*/bin, which is not on it. Without this the model
    loads on "cuda" quite happily and then dies on the first transcription
    with "Library cublas64_12.dll is not found".
    """
    if os.name != "nt":
        return
    if not paths.PORTABLE:
        # An installed copy has no CUDA wheels in its interpreter: they
        # are the GPU pack (packs.py, plan 6.5), in a folder of their
        # own, and activate() does for it exactly what the scan below
        # does for the venv. Nothing to scan.
        packs_mod.activate("gpu")
        return
    roots = [Path(p) / "nvidia" for p in sys.path if p.endswith("site-packages")]
    roots.append(Path(sys.prefix) / "Lib" / "site-packages" / "nvidia")
    found: list[str] = []
    for root in roots:
        if root.is_dir():
            found += [str(d) for d in sorted(root.glob("*/bin"))]
    if not found:
        return
    # add_dll_directory only helps callers that use LoadLibraryEx with the
    # search-path flags; CTranslate2 uses plain LoadLibrary, which resolves
    # against PATH — so set both and let whichever applies win.
    for bin_dir in found:
        try:
            os.add_dll_directory(bin_dir)
        except OSError:
            pass
    os.environ["PATH"] = os.pathsep.join(
        dict.fromkeys(found + os.environ.get("PATH", "").split(os.pathsep)))
    log.debug("registered %d CUDA library dirs", len(found))


DETECT_RATE = 16000        # what detect_language's mel front-end expects
EARLY_SPEECH_S = 30.0      # what detect_language reads (early_language)
EARLY_MARGIN_S = 3.0       # ...and the audio after it VAD needs to agree

# THE ENGLISH ROUTE'S SECOND LOOK (2026-12-05). The detector is the general
# model's detect_language, and over a short Hebrew question it can be sure
# of English: a two-word Hebrew question (2.8 s, the installed 1.0.10) scored en
# 0.835 against the 0.80 bar, went to the general model in English, and
# that model, with nothing English to write, copied a learned term out of
# the hotword prompt: "1.0.8" was pasted, at word probabilities 0.00, 0.03,
# 0.17. Replayed on the live models: without the hotwords the English route
# wrote "moment of" (0.13, 0.56), with every term but that one, Hebrew-letter junk
# after a loop (0.27, 0.29); the Hebrew model wrote the question right at 0.99 and
# 1.00, with and without them. A second one in the same week: a 2.0 s
# Hebrew word at en 0.82, which he corrected by hand.
#
# What tells a misroute from English is the decode itself: the general
# model writing real English is sure of its words, and over Hebrew it is
# not. So an English route the DETECTOR chose (never the English key)
# whose words average under EN_DOUBT_P is decoded by the Hebrew model too,
# and the Hebrew words are kept when they average more than EN_SURER above
# the English ones (_second_look). Measured 2026-12-05 over 2,305
# recordings with the live models and no learned words: FLEURS English dev
# (394), FLEURS Hebrew dev (328) and ivrit.ai's eval-whatsapp (54), and his
# own (both copies' corpus\ and recent\, 1,529). 424 went the English
# route; the real English among them (394 public, 25 his) averaged 0.65 or
# more, every one, so none is ever looked at twice. Under 0.5 were three:
# the two misroutes above (0.34 and 0.34 without the hotwords; Hebrew 0.98
# and 0.99, so both go to Hebrew: the corrected one 3 errors -> 0), and a
# 2.5 s mixed sentence (0.46 against Hebrew's 0.63, kept English). No public
# Hebrew clip was routed English. A higher bar would have caught these two
# as well — nothing else in the 2,305 scored 0.80-0.90, and his English
# routed at 0.93 and up — but with 0.03 to spare, and a bar gives every
# English recording under it to the Hebrew model unconditionally, where
# this asks the decode.
EN_DOUBT_P = 0.5
EN_SURER = 0.2


def sureness(words) -> float | None:
    """The mean probability of a decode's words (word, start, end, p) that
    carry a letter or a digit -> None when there are none. A mark the
    decoder split off on its own ("?") says nothing about the words."""
    ps = [float(w[3]) for w in words or () if re.search(r"\w", str(w[0]))]
    return sum(ps) / len(ps) if ps else None


def _decode_pcm(wav_bytes: bytes):
    """WAV bytes -> mono float32 at 16 kHz, which is what detect_language
    wants. None only when the clip cannot be decoded at all.

    THIS USED TO RETURN None FOR ANY RATE BUT 16 kHz, and that one line
    cost a day of dictation on 2026-09-05. Switching the microphone to the
    Arctis 7 Chat headset was enough: the driver refuses 16 kHz shared-mode
    capture, so Recorder falls back to the device's own rate (recorder.py)
    and every clip recorded after 15:14 was 48 kHz. This returned None for
    all of them, transcribe() reads that as "no opinion", and the language
    stays pinned at "he" — so the Hebrew-only ivrit fine-tune was handed
    English speech and wrote fluent Hebrew nobody had said. Measured on the
    real recording: 16.8 s of "So have you finished? Please write me a
    summary in Hebrew..." shipped as "אז האם אתם עשרים? בבקשה תכניסי לי
    להגיד משהו ביברו...". Nothing anywhere said why, because a skipped
    detection was silent: the only trace was that "detected English" stops
    appearing in app.log at 15:13:40 and never comes back.

    So: resample rather than give up. The recorder's own 16 kHz mono keeps
    the plain `wave` fast path; anything else goes through PyAV, which
    ships with faster-whisper and is already what server.py does with
    whatever shape the phone recorded in.
    """
    try:
        import numpy as np
        with wave.open(BytesIO(wav_bytes), "rb") as w:
            if w.getsampwidth() == 2 and w.getframerate() == DETECT_RATE:
                data = np.frombuffer(w.readframes(w.getnframes()),
                                     dtype=np.int16)
                if w.getnchannels() == 2:
                    data = data.reshape(-1, 2).mean(axis=1)
                return (data.astype("float32") / 32768.0)
    except Exception:
        pass                    # not a WAV, or not one `wave` can open
    try:
        import pcm
        return pcm.to_float32(wav_bytes, DETECT_RATE)
    except Exception as e:
        log.warning("cannot read this clip for language detection (%s) — "
                    "it stays in the pinned language", e)
        return None


def _pcm(wav_bytes: bytes):
    """What WhisperModel.transcribe is handed: the samples, decoded by
    pcm.py, never a BytesIO — a file-like goes through faster-whisper's
    decode_audio, which is PyAV, and the installed copy ships none
    (13.4, D24). A clip that is not WAV raises pcm.NotWav with the
    Recording pack's sentence."""
    import pcm
    try:
        return pcm.to_float32(wav_bytes)
    except pcm.NotWav as e:
        raise TranscriptionError(str(e)) from e


def _silence_wav(seconds: float = 0.4, rate: int = 16000) -> bytes:
    """A tiny WAV for the warm-up inference."""
    buf = BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack("<h", 0) * int(rate * seconds))
    return buf.getvalue()

# A run this long is a decoder loop in either script — no word anywhere
# has twelve of the same letter in a row. Hebrew observed 2026-08-13 (222
# ה's); Latin on 2026-09-05, when a 73-character "Xxxxx…" came out of a
# 57 s dictation. The Hebrew-only pattern this replaces meant that one
# raised no warning at all, so the loss was found by reading.
_LOOP_RUN = re.compile(r"([א-תA-Za-z])\1{11,}")


def _looped_seconds(words) -> float:
    """How much of the recording the loop ate, from the word timings.

    A loop comes out as ONE token and the decoder does not return until it
    stops, so the gap between the end of the last real word and the end of
    that token is speech that was never written down. Measured 2026-09-05:
    'ביטחון' ended at 27.26 s, the run ended at 56.26 s, and all 29 s in
    between were gone. 0.0 when there are no timings to say.
    """
    for index, word in enumerate(words):
        if index and _LOOP_RUN.search(str(word[0] or "")):
            try:
                return max(0.0, float(word[2]) - float(words[index - 1][2]))
            except (TypeError, ValueError, IndexError):
                return 0.0
    return 0.0


# Whisper hallucinates confident text on silence; these are the stock
# phrases it emits for an empty clip. Asked of the text with its marks
# stripped from both ends, "…" (U+2026) among them: a "תודה…" is the same
# stock phrase as a "תודה." (cleanup.ELLIPSIS, 2026-11-30).
_HALLUCINATED_SILENCE = {
    "תודה", "תודה רבה", "תודה שצפיתם", "כתוביות", "בהצלחה",
    "thank you", "thanks for watching", "you",
}


def hallucination_guards(enabled: bool) -> dict:
    """Whisper's own guards, tightened. {} when they are switched off.

    The defaults are permissive (no_speech 0.6 / logprob -1.0 / compression
    2.4) and let a low-confidence trailing segment through; these tighten
    all three and turn on the purpose-built one.

    The 2026-08-12 note here read "byte-identical output on good audio, ~8%
    slower (≈0.1 s on a 40 s dictation)". BOTH HALVES WERE WRONG, and they
    were wrong because the corpus they were measured on had no long clips
    in it. Tightening the thresholds pushes windows onto faster-whisper's
    temperature fallback ladder, which SAMPLES — so the output was not
    byte-identical, it was not even reproducible run to run, and a forced
    window costs up to 6 decodes instead of 1. See temperature below, which
    is the fix and which restores both properties.

    A module-level function rather than a literal inside __init__ so a test
    can assert on it without putting a model on the GPU. Nothing pinned it
    before, and word_timestamps in particular is easy to mistake for a
    debugging leftover: hallucination_silence_threshold does not work
    without it.
    """
    if not enabled:
        return {}
    return dict(
        no_speech_threshold=0.4,
        log_prob_threshold=-0.7,
        compression_ratio_threshold=2.0,
        # No temperature ladder. The three tightened thresholds above reject
        # far more windows than stock does, and every rejection sends that
        # window down faster-whisper's fallback ladder (0.2 ... 1.0), which
        # SAMPLES. So the same audio at the same settings did not produce
        # the same text: one 25.2 s clip gave 5 DISTINCT transcripts in 5
        # runs, scoring 4, 9, 16, 33 and 3 word edits against 64 true words.
        # That is the mechanism behind "words I said are missing" — a
        # sampled window wins the fallback and its words are gone. Pinning
        # temperature makes the decode deterministic and, because a forced
        # window costs up to 6 decodes instead of 1, much faster.
        # Measured 2026-08-28, interleaved A/B over all 50 clips in recent\
        # (2478 s of audio): 144.7 s -> 59.8 s of decode, -58.7%, RTF
        # 0.058 -> 0.024; identical text on 42/50 clips, and against the
        # study-verified reading the pinned arm was CLOSER (197 edits vs
        # 224 over 2254 words). 0 decoder loops in either arm.
        # The ladder is Whisper's standard escape from a repetition loop,
        # which this repo has been bitten by twice — the loop retry in
        # _decode (the penalty, greedy, then the ladder), collapse_char_runs
        # and the loop warning all remain.
        temperature=[0.0],
        word_timestamps=True,
        hallucination_silence_threshold=2.0,
        # No penalty on the first decode. It went in at 1.15 on 2026-08-13
        # against token loops (a vocalised hesitation became 222 ה's) and
        # was "measured byte-identical on clean audio" — on short clips.
        # On natural speech it costs words, because Hebrew repeats its
        # small words and prefixes and every repeat was penalised ("את זה"
        # -> "לזה", "רעיון" -> "חיאיון"). Measured 2026-10-14 on public
        # sets (MODEL_PLAN.md finding 7, none of his recordings), 1.15 ->
        # 1.0 on this model: FLEURS dev 1210 -> 1109 words wrong, ivrit.ai
        # eval-whatsapp 875 -> 665, eval-d1 600 -> 499, the FLEURS test
        # 2679 -> 2638, the Reversim test 1265 -> 1228, Reversim dev
        # 1292 -> 1309. Without it the decoder DID loop, on 2 of 1,912
        # clips with this model and 3 with each trained one — always one
        # word over and over ("ושבע" x68, "של" x22, "זהו" x14, "רבה" x44)
        # — so the penalty is not gone: it is the first rung of the loop
        # retry (LOOP_PENALTY, _decode), where it costs nothing on the
        # clips that never loop. With the retry the FLEURS test is 2536,
        # not 2638: both of its loops come back.
        repetition_penalty=1.0,
    )


# The decode a loop is retried with first: the penalty every dictation
# carried from 2026-08-13 to 2026-10-14 (hallucination_guards says why it
# left the first decode).
LOOP_PENALTY = 1.15


def _word_loop(text: str) -> bool:
    """One word six times in a row, or a phrase of two to six words four
    times in a row: a decoder loop made of words, which `_LOOP_RUN` (one
    letter) cannot see. Over every 2026-10-14 decode, with and without the
    penalty (15,072 clip-decodes, 1,912 clips, about 7 hours of speech), it
    fired on the eight real loops without the penalty and on nothing
    anybody said."""
    words = re.findall(r"\w+", text.lower())
    for n in range(1, 7):
        need = 6 if n == 1 else 4
        for i in range(len(words) - n * need + 1):
            unit = words[i:i + n]
            if all(words[i + k * n:i + (k + 1) * n] == unit
                   for k in range(1, need)):
                return True
    return False


def _looped(text: str) -> bool:
    """Did the decoder loop, in letters or in words?"""
    return bool(_LOOP_RUN.search(text)) or _word_loop(text)


# --- the real length (2026-10-25) -------------------------------------------
# Whisper's encoder is always handed 30 s: faster-whisper's pad_or_trim pads
# every window to 3,000 mel frames, so a 3 s sentence costs the encoder what
# 30 s does. On a card that is hidden; on a processor it IS the wait — night10
# int8 on 4 threads decoded a 0-5 s FLEURS clip in 7.18 s median whatever its
# length. Handed only the clip's own frames, an untrained model loses words
# (night10: +23% / +37% words wrong on fleurs_dev / reversim_dev), and a model
# trained for it does not: night14b (FUTO's audio-context fine-tuning of
# night10, DeskIT-training\runs\night14b) scored 1,137 / 818 against night10's
# full-window 1,133 / 808, and decodes 0-5 s in 1.22 s, 5-10 s in 1.75 s,
# 10-20 s in 3.07 s on the same 4 threads (notes\DeskIT-light-plan-2026-10-22.md
# §8). So the window is shortened here, inside the one call that encodes it,
# and everything around it — VAD, the guards, the loop retry, hotwords, word
# timestamps, the rolling windows and _trim — is faster-whisper's own code,
# untouched. ONLY FOR A MODEL TRAINED FOR IT: [local] real_length decides.

#: Whisper's window, in mel frames (10 ms each).
FULL_FRAMES = 3000
#: Frames of silence after the clip's own, before rounding up to a hundred:
#: what night14b was scored with (eval_dynctx.py, +100; the training drew
#: +0-300).
MARGIN_FRAMES = 100


def real_length_frames(content: int) -> int:
    """The window a clip of `content` frames is encoded in: its own frames
    and the margin, rounded up to a hundred, never more than 30 s."""
    return min(FULL_FRAMES,
               int(math.ceil((max(0, content) + MARGIN_FRAMES) / 100.0)) * 100)


def _content_frames(features) -> int:
    """How many frames of a padded window are the recording's: everything
    up to the last frame that is not all zeros. pad_or_trim pads with exact
    zeros, and a real frame cannot be one — the extractor's floor is
    (log10 mel + 4) / 4 clamped to 8 below the loudest, so silence is a
    negative number, never 0.0 in every band."""
    import numpy as np
    active = np.any(features != 0, axis=-2)
    while active.ndim > 1:
        active = active.any(axis=0)
    hits = np.flatnonzero(active)
    return int(hits[-1]) + 1 if hits.size else 0


def _at_real_length(encode):
    """faster-whisper's WhisperModel.encode, handed each window cut back to
    real_length_frames of its content instead of the 3,000 it was padded
    to. A window of a full 30 s, or anything that is not a padded numpy
    window, goes through as it came."""
    import numpy as np

    def encode_at_real_length(features):
        if isinstance(features, np.ndarray) \
                and features.shape[-1] == FULL_FRAMES:
            want = real_length_frames(_content_frames(features))
            if want < FULL_FRAMES:
                features = features[..., :want]
        return encode(features)

    return encode_at_real_length


#: [local] real_length: off | cpu | always.
REAL_LENGTH_MODES = ("off", "cpu", "always")


# --- the empty-pass crawl (2026-11-28) ---------------------------------------
# faster-whisper's seek loop, with word timestamps on, moves the next pass to
# the end of the last word unless a pass ends on a lone timestamp — and a pass
# that decodes NOTHING (one timestamp token, no text) is not that case, so the
# next pass starts 0.1 s on, and each pass is a whole 30 s encode. Measured
# 2026-11-28 on the 127.4 s dictation of 2026-11-27 22:17, the one that waited
# 6.7 s for its paste: its 19.3 s tail ended in 2.6 s of quiet with one breath
# in it, and with the hotwords in the prompt every pass over that quiet came
# back as one timestamp — 26 empty passes 0.1 s apart, 5.45 s for the tail,
# where the same tail without hotwords was one pass, 0.54 s, and the same
# words. A pass that reached the end of the clip and decoded no text has
# already looked at everything left, so here it ends the loop the way a pass
# ending on a lone timestamp always did. [local] stop_empty_passes.
#
# ONLY a lone timestamp UNDER faster-whisper's first-timestamp cap
# (max_initial_timestamp, 1.0 s), and only where the library itself already
# moved the seek to the clip's end: a lone <|1.00|> can mean "the speech
# starts later than I may say", and a pass that the old loop would carry on
# from is not one this may end. Checked 2026-11-28 the way that could lose
# words: 60 clips cut from his recordings with 0.5/1.0/1.5/2.0 s of real
# quiet, or tonight's breath, IN FRONT of speech — at a window start, a tail
# start, inside one VAD chunk, at the clip start — identical with the stop
# on and off, 60 of 60; every lone timestamp seen there and in tonight's
# crawl was <|0.10|> on quiet after the last word, never the cap.

_tally = threading.local()
#: faster-whisper's max_initial_timestamp default, which we never change
FIRST_TIMESTAMP_CAP_S = 1.0


def _counting_generate(generate):
    """WhisperModel.generate_with_fallback, which counts a pass of the
    decode in progress (_decode's tally) and what it cost since the last
    pass ended — every pass generates once, the ones the no-speech check
    then skips included, so a skipped pass's seconds stay its own."""
    def generate_counted(*args, **kw):
        stats = getattr(_tally, "now", None)
        result = generate(*args, **kw)
        if stats is not None:
            now = time.perf_counter()
            stats["passes"] = stats.get("passes", 0) + 1
            stats["pass_s"] = now - stats.get("mark", now)
            stats["mark"] = now
        return result
    return generate_counted


def _without_empty_crawl(split, on, precision: float = 0.02):
    """WhisperModel._split_segments_by_timestamps, which counts the empty
    passes of the decode in progress (_decode's tally) and, while `on()`,
    ends the loop at one: a lone timestamp under FIRST_TIMESTAMP_CAP_S,
    no text, the seek already at the clip's end. Anything it does not
    recognise goes through untouched."""
    def split_without_crawl(*args, **kw):
        segments, seek, single = split(*args, **kw)
        try:
            tokens = kw["tokens"]
            begin = kw["tokenizer"].timestamp_begin
            if args or single or not tokens \
                    or any(t < begin for t in tokens):
                return segments, seek, single
            stats = getattr(_tally, "now", None)
            if stats is not None:
                stats["empty"] = stats.get("empty", 0) + 1
                stats["empty_s"] = stats.get("empty_s", 0.0) \
                    + stats.get("pass_s", 0.0)
            lone = len(tokens) == 1 and \
                (tokens[0] - begin) * precision < FIRST_TIMESTAMP_CAP_S
            at_end = kw["segment_size"] < FULL_FRAMES \
                and seek >= kw["seek"] + kw["segment_size"]
            if lone and at_end and on():
                if stats is not None:
                    stats["stopped"] = True
                return segments, seek, True
        except Exception:
            pass
        return segments, seek, single
    return split_without_crawl


def _decoder_tally() -> dict:
    """What the last _decode on this thread did, for last_timing: passes
    (how many times faster-whisper encoded and decoded), empty (passes
    that found no text) and their seconds, whether the crawl was stopped,
    and the loop retry's rungs and seconds. Numbers only. Read once: a
    second read, or one after a call that decoded nothing, is {}."""
    stats = dict(getattr(_tally, "last", None) or {})
    _tally.last = None
    stats.pop("mark", None)
    stats.pop("pass_s", None)
    for key in ("empty_s", "retry_s"):
        if key in stats:
            stats[key] = round(stats[key], 3)
    return stats


# --- the invented ending (2026-11-29) ----------------------------------------
# Whisper's best-known invention: speech, then quiet, then the end of the clip,
# and the decoder writes the closing line of a subtitle file. On 2026-11-29 at
# 21:13 a fresh 1.0.8 install (the public model, no learned words) pasted
# "... תודה רבה." under a 7.55 s latched dictation whose speech ended at 3.62 s
# and was followed by 3.9 s of near-digital silence (10 ms peaks <= 0.0001).
# The sidecar's own words say what happened: the two words were stamped at
# 3.82-3.86 s (p 0.35) and 3.86-3.88 s (p 0.90), 40 and 20 ms long, over that
# silence; raw == text, no repair, no vocabulary. Decoded again on the card
# with the same settings they come back to the hundredth, as a segment of
# their own at avg_logprob -0.92. Two decodes of the second reading did not
# hear them.
#
# faster-whisper has a guard for exactly this (hallucination_silence_threshold)
# and it could not fire: it drops a segment it scores as anomalous (its
# word_anomaly_score: under 0.133 s or under p 0.15) only when there is
# silence on BOTH sides of it, and an invented ending is glued to the last real
# word (0.22 s here). At the end of a recording the silence before it is the
# half that cannot be had, so this holds the ending to the other evidence the
# decoder and the audio give. An ending comes in one of two shapes:
#   1. every word of the trailing run was SQUEEZED by the aligner (shorter
#      than SQUEEZED_S) — a real last word has the quiet after it to stretch
#      into — and the run is anomalous by faster-whisper's own test (its
#      scores add up to at least one a word, or three in all); or
#   2. the decoder's LAST segment, after another, at most DOUBTED_WORDS words
#      in DOUBTED_S, is one it DOUBTS: its avg_logprob is under the bar the
#      guards hold a whole window to (DOUBTED_LOGPROB) — it only passed
#      because it shared its window with real speech;
# and, either way, both of these must hold too:
#   - the audio under it is QUIET (quiet_bar: the median 10 ms peak under
#     rolling.py's FLOOR, 0.003, whatever the clip's loud level) — a real
#     word is said over sound, a soft one too;
#   - something real stays before it: a dictation is never emptied by this.
# NOT a word list (AGENTS.md: he does end sentences with "תודה" and "בבקשה"):
# the same words said aloud are long, confident and loud, and stay. Hebrew
# decodes only (what it was measured on); and a cut the whole-text checks
# after it would then eat (a stock phrase for silence, the boilerplate) is
# not made. The words it takes go to transcripts.log as a DROPPED line.
#
# Measured 2026-11-29. Over the 65 live decodes in both copies' recent\ (3,306
# words, the GPU's own) it fires once, on that recording. The shortest real
# LAST word there is 80 ms; but 361 of the 3,306 real words are stamped over
# quiet by the median (a word's span takes in the pause beside it), so quiet
# alone is never enough, and neither is faster-whisper's segment test alone:
# in a re-decode one real last segment of his scored anomalous by it (a 20 ms
# "היא" and a p 0.16 "last" among nine real words). On the card at the live
# settings, 2,318 decodes — his recordings as they were and each followed by
# those 3.9 s of silence, 114 public FLEURS and WhatsApp clips with the same
# quiet, the public model with and without hotwords and prompt, and 15
# trained models — it dropped 24 endings, 17 of them a polite closing, and
# not one word the truth has (his live text, or the reference). The median
# under every one was 0.003 or less (0.0029 at most); with the clip-relative
# bar alone there were 27, the other 3 over 0.003-0.045, which is where a
# soft said ending sits. Real short last segments had avg_logprob -0.28 at
# worst; invented ones -0.53 to -0.99. The 12 polite closings it left were
# over sound, at -0.53 to -0.69, or stretched over seconds with VAD off:
# left in rather than risk a said one.
# [local] drop_invented_ending; the sidecar's `words` keep them (the decoder's
# own output is never filtered), only the text loses them.
#
# What it missed, 2026-12-02/03, three pastes on his installed copy (1.0.8
# and 1.0.10, the public model), each never said and heard by none of the
# second reading's three witnesses:
#   - "... מהבור תודה רבה." (25.7 s, latched, a rolling tail decoded alone
#     as a 4.55 s clip). The run was squeezed and anomalous — but it was
#     stamped at 24.92-25.04 s, over the FADING END of "מהבור" (10 ms peaks
#     0.044 -> 0.011; the sound is gone by 25.09 and the last 0.57 s is
#     digital zero), so the quiet test called it said. The real word's own
#     aligned end was 24.91-24.92 in every other decode of it.
#   - "... שבת בערב נכון." (37.1 s, a 15.2 s tail): one word, 0.10 s at p
#     0.46, the same way on the end of "בערב". Neither shape saw it: a lone
#     0.10 s word scores 0.49 by faster-whisper's test, and the sidecar keeps
#     no segment scores.
#   - "... 1.0.10 1.5 מיליארד שקל נתניהו" (5.1 s, latched, after a loop
#     retry; S4 of the 1.0.10 hunt): the run over the quiet was found and
#     dropped, but it stops at the first word the aligner did not squeeze —
#     ".5" got 0.24 s, over 0.0005 audio at p 0.22 — so "1.5" stayed.
# Also, a word of exactly 0.10 s was squeezed or not by float noise
# (25.04 - 24.94 < 0.1, 36.58 - 36.48 > 0.1): durations are on the 10 ms
# grid now, and 0.10 is squeezed.
# So, three additions, each needing what the shapes above need besides:
#   - CRAMMED ONTO THE END OF THE SOUND passes for quiet: a squeezed run (or
#     the lone word below) whose sound is gone within DECAY_S of its end,
#     with at least AFTER_QUIET_S of the clip after it. A real squeezed word
#     in running speech has speech after it; this asks for none. But a real
#     LAST word can be squeezed onto the end of the sound too (40 of them
#     below, 12 ending the sound), so here the run must also begin with a
#     word the decoder doubts (under CRAMMED_P), and it is counted from that
#     word on: a confident short word before it is not taken with it.
#   - THE LONE CRAMMED WORD: the last word alone, at most SQUEEZED_S long
#     and under LOW_P, over quiet or crammed onto the end of the sound.
#   - THE WALK BACK: once an ending is found, the words before it that the
#     decoder doubts (under LOW_P) AND that have no sound under them go
#     with it (every 10 ms under the bar, not the median: _walk_back) — a
#     lone mark only together with such a word, never a rolling tail's lead
#     (that belongs to the window before), and never the last real word of
#     the text's own. An ending that is all empty tokens (S4's last one is
#     an empty word) is no invented word, and starts no walk.
# Measured 2026-12-05 over every decode with its audio still on disk: the
# 2026-11-29 card's stored GPU decodes (1,656 of the 2,318: 50 of his 64
# recordings are still in the Dev's recent\, the 114 public clips), and the
# 83 live sidecars of both copies with witnesses. Not one real word taken;
# beside the three cases, one more ending dropped (a doubled "תודה רבה" of
# night16's). Of 1,578 real LAST words there, none was under p 0.5; of
# 35,308 real words before the last, 83 were 0.10 s or less AND under 0.5.
# The review of that change found a real confident short last word ("... לא",
# 0.06 s, p 0.95, the sound ending 0.05 s after it) dropped by the crammed
# test on duration alone — which would reverse a sentence — hence CRAMMED_P;
# its re-review three more: a real doubted short word before it (NO_TIME_S),
# an empty token counted as evidence, and a real confident 0.10 s word at
# the head of a run over the quiet (the 10 ms grid let it in; a head said
# over sound that the decoder is sure of now leaves the run).
#
# What the walk back left, 2026-12-18, one paste on the installed 1.0.12: a
# seven-word closing in the parliament's style after the speech had ended,
# heard by none of the three witnesses. Its last five words were a squeezed
# run over the quiet and went; the two before them were pasted. The decoder
# doubted both (p 0.21 and 0.36), but the aligner gave each real time (0.78
# and 0.30 s, each after a gap: 0.36 and 0.46 s from the end of the word
# before it), so no shape took them, and the walk stopped at the first one:
# "no sound at all" failed on a click (1 and 3 of their 10 ms chunks at or
# over the bar, 0.0087 at most, in a room at 0.0001).
# So the walk back has a SECOND WAY to take a doubted word (under LOW_P):
# the aligner stamped it AFTER A PAUSE (PAUSE_BEFORE_S from the end of the
# word before it) and there is NO MORE THAN A CLICK of sound under it
# (CLICK_S in all). The walk still ends at the first word the decoder is
# sure of, inside the text's own words, with a real word left.
# Measured 2026-12-19 over every stored decode that has word times and its
# audio: 104 (the 50 + 50 sidecars of both copies' recent\ and the four
# cases kept from 12-02/03/07), 46 min, no new decoding. One decode changes,
# that one (5 words -> 7); no word a witness heard is taken. And every one
# of the 5,305 words the guard keeps (after a decode's first) as if an
# invented ending followed it: the second way takes none. Of the 82 under
# p 0.5, the least sound under one is 0.06 s; of the 11 of them after such
# a pause, 0.06 to 0.57 s — and 4 of those are over quiet by the median
# (the aligner stretched them back over the pause), which is why the test
# counts the sound and does not take the median. 45 real words have 0.03 s
# of sound or less under their stamps (the aligner misplaced them), 6 of
# them after a pause: those 6 at p 0.78 or more, so LOW_P is what keeps
# them. Moving one number at a time, the first real word is taken at 0.06 s
# of sound, or with LOW_P over 0.78; a gap of 0.1 s takes none. The
# invented words this rests on are two, from one recording.

#: Seconds after the end of a squeezed run the sound may still be fading
#: (the first clip: 0.05 s over the bar after the run, then zero).
DECAY_S = 0.15
#: ...and the clip must go on at least this long after the run, so that
#: "the sound ends there" is something the audio says.
AFTER_QUIET_S = 0.2
#: A word the decoder gives less than this is one it doubts. Real LAST
#: words measured 2026-12-05: none under it in 1,578.
LOW_P = 0.5
#: A run crammed onto the end of the sound must begin with a word the
#: decoder gives less than this. Real LAST words measured 2026-12-05 (1,573
#: with the truth to say so): 1 under 0.6, 3 under 0.7; the 40 the aligner
#: squeezed all 0.997 or more, 12 of them ending the sound. The first clip's
#: "תודה" had 0.518.
CRAMMED_P = 0.6
#: ...but a word between LOW_P and CRAMMED_P heads such a run only when the
#: aligner gave it no real time: at most this long. Of the 20 real squeezed
#: words under p 0.6 measured 2026-12-05, none was; the first clip's "תודה"
#: had 0.02 s. (The re-review's "... זה לא", a real 0.06 s "זה" at p 0.55
#: before a real "לא", stays.)
NO_TIME_S = 0.03
#: The walk back, its second way (2026-12-19): a doubted word the aligner
#: stamped at least this long after the end of the word before it stands
#: after a pause. The two invented ones measured 0.36 and 0.46 s; no real
#: word under LOW_P measured that day had a gap between 0.10 and 0.44.
PAUSE_BEFORE_S = 0.3
#: ...and it has no more sound under it than this, in all: a click, not a
#: syllable. The two invented ones had 0.01 and 0.03 s; no real word under
#: LOW_P measured that day had less than 0.06 s.
CLICK_S = 0.03

#: A word the aligner gave less time than this was squeezed. faster-whisper's
#: word_anomaly_score starts counting under 0.133 s and reaches half a point
#: here.
SQUEEZED_S = 0.1
#: A last segment whose avg_logprob is under this is one the decoder doubts:
#: hallucination_guards' log_prob_threshold, the bar a whole window is held
#: to. Real short last segments measured -0.28 at worst, invented ones -0.53
#: to -0.99 (2026-11-29, 2,318 decodes on the card).
DOUBTED_LOGPROB = -0.7
#: ...and it is short: at most this many words, in at most this long.
DOUBTED_WORDS = 3
DOUBTED_S = 1.0
#: 10 ms, the chunk rolling.py measures quiet in.
CHUNK_S = 0.01
#: Tokens faster-whisper leaves out of its anomaly score (transcribe.py's
#: `punctuation`): a lone mark is neither evidence for nor against.
_PUNCTUATION = "\"'“¿([{-\"'.。,，!！?？:：”)]}、"


def word_anomaly(start: float, end: float, probability: float) -> float:
    """faster-whisper's word_anomaly_score, the score its own
    hallucination_silence_threshold judges a segment by."""
    duration = float(end) - float(start)
    score = 0.0
    if float(probability) < 0.15:
        score += 1.0
    if duration < 0.133:
        score += (0.133 - duration) * 15
    if duration > 2.0:
        score += duration - 2.0
    return score


def chunk_peaks(audio) -> list[float]:
    """The loudest sample of every 10 ms of a 16 kHz float32 clip."""
    import numpy as np
    samples = np.abs(np.asarray(audio, dtype=np.float32).reshape(-1))
    size = int(16000 * CHUNK_S)
    whole = len(samples) // size
    peaks = samples[:whole * size].reshape(whole, size).max(axis=1).tolist() \
        if whole else []
    if len(samples) > whole * size:
        peaks.append(float(samples[whole * size:].max()))
    return peaks


def _mark(word) -> bool:
    """A lone punctuation token."""
    text = str(word[0]).strip()
    return bool(text) and all(ch in _PUNCTUATION for ch in text)


def _length(word) -> float:
    """How long the aligner gave a word, on the 10 ms grid its times are
    on: 25.04 - 24.94 and 36.58 - 36.48 are both 0.10, which float
    subtraction makes 0.0999... and 0.1000...1."""
    return round(float(word[2]) - float(word[1]), 2)


def _squeezed_run(words) -> int:
    """Shape 1: the trailing run every word of which the aligner squeezed,
    when faster-whisper's own test calls the run anomalous -> its length
    (lone marks after it included), 0 when there is none."""
    run = 0
    counted: list[tuple] = []
    for word in reversed(words):
        if _mark(word):
            run += 1                     # a lone mark goes with the run
            continue
        try:
            start, end, p = float(word[1]), float(word[2]), float(word[3])
            length = _length(word)
        except (TypeError, ValueError, IndexError):
            return 0
        if length > SQUEEZED_S:
            break
        run += 1
        counted.append((start, end, p))
    if not counted:
        return 0
    return run if _anomalous(counted[::-1]) else 0


def _anomalous(timed) -> bool:
    """faster-whisper's own test of a run of (start, end, probability), in
    order: its first 8 words score at least one a word, or three in all."""
    ordered = timed[:8]                  # faster-whisper scores the first 8
    score = sum(word_anomaly(*w) for w in ordered)
    return bool(ordered) and (score >= 3 or score + 0.01 >= len(ordered))


def _crammed_run(words) -> int:
    """The squeezed run as the crammed test takes it (invented_ending): from
    its first word the decoder doubts (under LOW_P, or under CRAMMED_P with
    no real time, NO_TIME_S) to the end -> its
    length, lone marks after it included, when faster-whisper's test calls
    that part anomalous; 0 when there is none. A confident word before the
    doubted one is left out of it, and an empty word is not doubt."""
    run, taken, timed = 0, 0, []
    for word in reversed(words):
        if _mark(word) or not str(word[0]).strip():
            run += 1                     # an empty word is no evidence
            continue
        try:
            start, end, p = float(word[1]), float(word[2]), float(word[3])
            length = _length(word)
        except (TypeError, ValueError, IndexError):
            return 0
        if length > SQUEEZED_S:
            break
        run += 1
        timed.append((start, end, p))
        if p < LOW_P or (p < CRAMMED_P and length <= NO_TIME_S):
            taken, part = run, len(timed)
    if not taken:
        return 0
    return taken if _anomalous(timed[:part][::-1]) else 0


def _lone_word(words) -> int:
    """The last word alone (lone marks and empty words after it included),
    squeezed and doubted — at most SQUEEZED_S long and under LOW_P -> its
    count, 0 when it is not. faster-whisper's score calls such a word
    normal (0.49 at 0.10 s); it is asked for more of the audio instead
    (invented_ending)."""
    run = 0
    for word in reversed(words):
        if _mark(word) or not str(word[0]).strip():
            run += 1
            continue
        try:
            if _length(word) <= SQUEEZED_S and float(word[3]) < LOW_P:
                return run + 1
        except (TypeError, ValueError, IndexError):
            pass
        return 0
    return 0


def _ends_the_sound(peaks, stop: float, bar: float) -> bool:
    """Whether the sound is gone within DECAY_S of `stop` (seconds) and the
    clip goes on, quiet, for at least AFTER_QUIET_S after that: a run over
    the last of the sound, with no speech after it."""
    after = peaks[max(0, int(math.ceil(stop / CHUNK_S - 1e-6))):]
    fading = int(round(DECAY_S / CHUNK_S))
    if len(after) < fading + int(round(AFTER_QUIET_S / CHUNK_S)):
        return False
    loud = [i for i, peak in enumerate(after) if peak >= bar]
    return not loud or loud[-1] < fading


def _quiet_under(peaks, begin: float, stop: float, bar: float,
                 whole: bool = False):
    """Whether the median 10 ms peak from `begin` to `stop` is under `bar`
    (`whole`: every one of them) -> True / False, None when the span is
    past the end of the audio."""
    stop = max(stop, begin + CHUNK_S)
    first = max(0, int(begin / CHUNK_S + 1e-6))
    last = min(len(peaks), int(math.ceil(stop / CHUNK_S - 1e-6)))
    under = sorted(peaks[first:last])
    if not under:
        return None
    return (under[-1] if whole else under[len(under) // 2]) < bar


def _doubted_segment(words, segments) -> int:
    """Shape 2: the decoder's LAST segment, after one at least, short, and
    one it doubts as a whole — its avg_logprob under the bar the guards
    hold a whole window to -> its word count, 0 when there is none.
    `segments`: (avg_logprob, word count) per segment, in order, the
    counts adding up to `words`."""
    spoken = [(lp, n) for lp, n in (segments or []) if n]
    if len(spoken) < 2 or sum(n for _, n in spoken) != len(words):
        return 0
    logprob, count = spoken[-1]
    if logprob is None or count > DOUBTED_WORDS:
        return 0
    try:
        tail = words[-count:]
        if float(logprob) >= DOUBTED_LOGPROB or \
                float(tail[-1][2]) - float(tail[0][1]) > DOUBTED_S:
            return 0
    except (TypeError, ValueError, IndexError):
        return 0
    return count


def invented_ending(words, peaks, segments=None, own=None) -> int:
    """How many of the last `words` ((word, start, end, probability), times
    in seconds from the start of the audio) are an ending the decoder
    invented over the quiet, or onto the fading end of the last real word
    -> 0 when there is none. `peaks` is the audio
    as chunk_peaks gives it, or a callable that returns that list: it is
    asked for only once the words themselves already look invented, so a
    dictation that ends in speech costs nothing. `segments`, when given,
    is (avg_logprob, word count) per segment of the decode, for the
    second shape. `own`: how many of the last `words` are the text's own
    (a rolling tail's, without its lead) — the walk back stays inside
    them. The block above says what each condition is for."""
    words = list(words or [])
    lone = _lone_word(words)
    run = max(_squeezed_run(words), lone, _doubted_segment(words, segments))
    crammed = max(_crammed_run(words), lone)
    if not run and not crammed:
        return 0
    audio: dict = {}

    def said_nothing(count: int, onto_the_end: bool) -> bool:
        # over quiet, or (onto_the_end) over the last of the sound
        if not count or count >= len(words) or not _real_before(words, count):
            return False                 # nothing real would be left
        timed = [w for w in words[-count:] if not _mark(w)] or words[-count:]
        try:
            begin = min(float(w[1]) for w in timed)
            stop = max(max(float(w[2]) for w in timed), begin + CHUNK_S)
        except (TypeError, ValueError, IndexError):
            return False
        if "peaks" not in audio:
            got = peaks() if callable(peaks) else peaks
            audio["peaks"] = list(got or [])
            audio["bar"] = quiet_bar(audio["peaks"]) if audio["peaks"] else 0
        if not audio["peaks"]:
            return False
        quiet = _quiet_under(audio["peaks"], begin, stop, audio["bar"])
        if quiet is None:
            return False                 # stamped past the end of the audio
        return quiet or (onto_the_end and _ends_the_sound(
            audio["peaks"], stop, audio["bar"]))

    if said_nothing(run, False):
        found = _without_said_head(words, run, audio["peaks"], audio["bar"])
    elif said_nothing(crammed, True):
        found = crammed
    else:
        return 0                         # said over sound: a real word
    if not any(str(w[0]).strip() for w in words[-found:] if not _mark(w)):
        return found                     # empty tokens: no word to walk from
    return _walk_back(words, found, audio["peaks"], audio["bar"], own)


def _without_said_head(words, run: int, peaks, bar: float) -> int:
    """A run found over the quiet without its leading words the decoder is
    sure of (CRAMMED_P) that were said over sound -> the run that is
    left: "... אמרתי לא תודה רבה." with a real 0.10 s "לא" at p 0.98 at the
    head of the squeezed run over the quiet (the re-review, 2026-12-05)."""
    while run > 1:
        head = words[-run]
        if _mark(head) or not str(head[0]).strip():
            return run
        try:
            if float(head[3]) < CRAMMED_P or _quiet_under(
                    peaks, float(head[1]), float(head[2]), bar) is not False:
                return run
        except (TypeError, ValueError, IndexError):
            return run
        run -= 1
    return run


def _walk_back(words, run: int, peaks, bar: float, own=None) -> int:
    """The walk back from an ending of `run` words: the words before it the
    decoder doubts (under LOW_P) with no sound at all under them go with
    it, a lone mark only together with such a word -> the new run. It
    stays inside the last `own` words (the text's own) and leaves a real
    word of them. No sound at all, not the median: a real doubted word
    stretched over the pause after it still has its own sound under it
    (measured 2026-12-05: of the real words under p 0.5 over quiet by the
    median, 27, six had none; S4's ".5" and "1" had 0.0005 at most).
    Or, the second way (2026-12-19): a doubted word stamped after a pause
    (_after_a_pause) with a click of sound under it at most
    (_only_a_click). The first word the decoder is sure of ends it."""
    scope = words[len(words) - own:] if own and own < len(words) else words
    while True:
        step = 1
        while run + step < len(scope) and _mark(scope[-run - step]):
            step += 1                    # marks go with the word before them
        if run + step >= len(scope) or not _real_before(scope, run + step):
            return run
        at = len(words) - run - step
        word = words[at]
        try:
            if float(word[3]) >= LOW_P:
                return run               # the first word it is sure of
            begin, stop = float(word[1]), float(word[2])
            if not _quiet_under(peaks, begin, stop, bar, whole=True) and \
                    not (_after_a_pause(words, at)
                         and _only_a_click(peaks, begin, stop, bar)):
                return run
        except (TypeError, ValueError, IndexError):
            return run
        run += step


def _after_a_pause(words, at: int) -> bool:
    """Whether the aligner stamped words[at] at least PAUSE_BEFORE_S after
    the end of the word before it (a lone mark and an empty token are not
    a word). Times are on the 10 ms grid: 4.5 - 4.2 is 0.30."""
    for before in reversed(words[:at]):
        if _mark(before) or not str(before[0]).strip():
            continue
        return round(float(words[at][1]) - float(before[2]), 2) \
            >= PAUSE_BEFORE_S
    return False


def _only_a_click(peaks, begin: float, stop: float, bar: float) -> bool:
    """Whether the sound from `begin` to `stop` is a click at most: no more
    than CLICK_S of its 10 ms chunks at or over `bar`, wherever they are.
    False when the span is past the end of the audio."""
    stop = max(stop, begin + CHUNK_S)
    first = max(0, int(begin / CHUNK_S + 1e-6))
    last = min(len(peaks), int(math.ceil(stop / CHUNK_S - 1e-6)))
    under = peaks[first:last]
    if not under:
        return False
    return sum(1 for peak in under if peak >= bar) \
        <= int(round(CLICK_S / CHUNK_S))


def _real_before(words, run: int) -> bool:
    """Whether a real word stays before the last `run` of `words`."""
    return any(str(w[0]).strip() and not _mark(w)
               for w in words[:len(words) - run])


def quiet_bar(peaks) -> float:
    """What the audio under an ending must stay below: rolling.py's quiet
    bar (RATIO of the clip's own loud level) AND its absolute FLOOR,
    whichever is lower — which is the FLOOR, 0.003, since the relative bar
    is never under it. Relative alone let a loud clip's 0.045 through
    (8% of 0.58), where a softly said real ending sits; his room is
    0.0000-0.0009 and the 21:13 ending sat on 0.0000-0.0001."""
    from rolling import FLOOR, quiet_threshold
    return min(FLOOR, quiet_threshold(peaks))


def real_length_on(mode: str, device: str) -> bool:
    """Whether a model on `device` is decoded at the real length: "cpu"
    only on the processor (the CPU tier), "always" on a card too."""
    return mode == "always" or (mode == "cpu" and device == "cpu")


class LocalWhisperTranscriber:
    name = "local"

    # Class-level defaults, not just __init__ ones: the test suite builds
    # instances with __new__ to reach single methods without loading a
    # model, and those must transcribe too.
    _beam_size = 5
    #: The English detector's state: "" (none configured), "loading"
    #: (on its thread, english_later), "ready", "failed", "closed" (it
    #: landed after close() and was dropped), "aside" (room for a game,
    #: english_aside).
    english_state = ""
    _said_loading = False
    _closed = False
    #: Room for a game asked the detector to stand aside (english_aside).
    _english_aside = False
    _english_thread: threading.Thread | None = None
    #: The Hebrew model is encoded at the clip's own length, not 30 s
    #: (real_length_on). The English detector never is: it was not
    #: trained for it.
    at_real_length = False
    #: [local] stop_empty_passes (_without_empty_crawl): set by the
    #: builder (transcribers._local), asked at every pass.
    stop_empty_passes = True
    #: [local] drop_invented_ending (invented_ending): set by the builder,
    #: asked at every decode that reaches the end of a recording.
    drop_invented_ending = True
    #: The words the last live decode's invented ending took off its text,
    #: "" when none — main.py writes them to transcripts.log (DROPPED), the
    #: way the sidecar keeps last_words.
    last_dropped = ""
    #: Where the seconds went, for the log and the wizard: the ivrit
    #: load, its warm-up, the English load and ITS warm-up — each alone,
    #: so a slow start can be read instead of guessed at.
    timing: dict = {}
    #: The LAST transcribe(): detect_s (the language pass, 0.0 when
    #: none ran) and decode_s (the decoder alone). What the wizard's
    #: sentence page shows is decode_s — the load is not the decode.
    last_timing: dict = {}

    def _load(self, model_name: str):
        """Second model, loaded lazily and sharing the device we settled on.
        On an installed copy the detector, too, must be on disk and
        verified (models.source); a missing one is Hebrew-only, said
        once by the caller, never a download. In the checkout one the
        global cache holds whole is its folder too (models.cached): no
        revision request to huggingface.co at every load."""
        source = models_mod.source(model_name)
        from faster_whisper import WhisperModel
        # the Hebrew model's number format, whatever the ladder settled
        # on: until 2026-10-23 this was float16 on a card whatever the
        # setting said, 1 GB of the app's graphics memory for nothing
        # (the detector at int8_float16: +1.4% words wrong over the six
        # public sets as a Hebrew witness, each set inside the spread)
        compute = getattr(self, "_compute", None) or \
            ("float16" if self.device == "cuda" else "int8")
        log.info("loading English model %s on %s (%s)...", model_name,
                 self.device, compute)
        return self._no_crawl(WhisperModel(source, device=self.device,
                                           compute_type=compute))

    def _no_crawl(self, model):
        """`model` with the empty-pass crawl stopped while
        stop_empty_passes is on (_without_empty_crawl). A model without
        the method (another faster-whisper) is left as it is."""
        split = getattr(model, "_split_segments_by_timestamps", None)
        if callable(split):
            model._split_segments_by_timestamps = _without_empty_crawl(
                split, lambda: bool(self.stop_empty_passes),
                float(getattr(model, "time_precision", 0.02) or 0.02))
        generate = getattr(model, "generate_with_fallback", None)
        if callable(generate):
            model.generate_with_fallback = _counting_generate(generate)
        return model

    def _load_english(self) -> None:
        """The detector, loaded and warmed, into self._english — on the
        constructor's thread (english_later=False) or its own. Never
        raises: a detector that will not load is Hebrew-only, said once.
        A transcriber closed while the load was still running (the desk's
        Stop, the wizard moving on) drops the result instead of keeping
        1.6 GB on the card for an object nobody holds."""
        started = time.perf_counter()
        try:
            english = self._load(self._english_model_name)
            load_s = time.perf_counter() - started
            self._warm_detector(english)
            warm_s = time.perf_counter() - started - load_s
        except Exception as e:
            log.warning("English model unavailable (%s) — Hebrew only; "
                        "short English phrases may be transliterated", e)
            self.english_state = "failed"
            return
        # A new dict, never an update in place: the class carries an
        # empty one for instances built with __new__.
        self.timing = {**self.timing, "english_load_s": round(load_s, 2),
                       "english_warm_s": round(warm_s, 2)}
        if self._closed:
            self.english_state = "closed"
            log.info("English model loaded after this transcriber was "
                     "closed — dropped")
            return
        if self._english_aside:
            self.english_state = "aside"
            log.info("English model loaded while it was asked to stand "
                     "aside — dropped")
            return
        self._english = english
        self.english_state = "ready"
        log.info("English model ready on %s (load %.1f s, warm-up %.1f s)"
                 "%s", self.device, load_s, warm_s,
                 " — Hebrew or English from here"
                 if self._english_thread is not None else "")

    def wait_for_english(self, timeout: float | None = None) -> bool:
        """Whether the detector is there, after waiting up to `timeout`
        for a load still on its thread. For the tests and for whoever
        can afford to wait; the live path never calls this."""
        thread = self._english_thread
        if thread is not None:
            thread.join(timeout)
        return self._english is not None

    def close(self) -> None:
        """Nothing to release on the ivrit model — CTranslate2 frees it
        with the object — only the word to a detector load still on its
        thread that its result is not wanted (see _load_english)."""
        self._closed = True

    def english_aside(self) -> bool:
        """Room for a game (room.py, rung 2): the English detector off the
        card, the Hebrew model left where it is. A decode already running
        keeps its own reference and finishes; the next dictation is
        Hebrew. A load still on its thread drops what it brings. False
        when there was no detector to take (none configured, or it failed)."""
        if not self._english_model_name or self.english_state == "failed":
            return False
        self._english_aside = True
        self._english = None
        self.english_state = "aside"
        return True

    def english_back(self) -> None:
        """The detector back, on a thread of its own (english_later's
        path): a dictation in the seconds before it lands is Hebrew."""
        if not self._english_aside:
            return
        self._english_aside = False
        if self._english is not None or self._closed:
            return
        self.english_state = "loading"
        self._said_loading = False
        self._english_thread = threading.Thread(
            target=self._load_english, daemon=True, name="english-model")
        self._english_thread.start()

    def _detector(self):
        """The English model, or None — and, while it is still on its
        way (english_later), None with ONE log line saying so: the
        dictation that lands in those seconds is Hebrew, as it was
        before the detector existed, and never waits for the load."""
        detector = self._english
        if detector is None and self.english_state == "loading" \
                and not self._said_loading:
            self._said_loading = True
            log.info("the English detector is still loading — this "
                     "dictation is Hebrew")
        return detector

    def _pick_language(self, audio) -> str:
        """Detect the language, but bias hard towards Hebrew.

        Two measured facts drive this (2026-08-12):

        1. The ivrit fine-tune CANNOT detect language — it answers
           "he" with probability 1.00 for everything, including pure
           English. So detection must run on the general model, never on
           the Hebrew one.
        2. The general model, left to decide freely, mangles very short
           Hebrew: 3 of 15 one-second clips came back Portuguese, Russian
           and Dutch. Every such failure was low-confidence (0.16-0.73)
           while correct Hebrew sat at 0.84-1.00, and English was 1.00.

        Hence: English only when the general model is confident, Hebrew for
        everything else. Hebrew is what gets spoken here almost always, and
        a transliterated English word is a far smaller loss than a Hebrew
        sentence rendered as Russian.

        Re-measured 2026-08-20 over the 50 real recordings in recent\\, this
        time comparing what each model ACTUALLY produced rather than trusting
        the label: 8 clips crossed the 0.8 bar and all 8 were genuinely
        English (6 strictly better this way — "מקמיני" -> "Mac mini" — and 2
        identical), while every Hebrew recording stayed Hebrew. That is what
        allows the main hotkey to leave the language unset by default; see
        Config.auto_language.
        """
        detector = self._english
        if detector is None:
            return self._language
        try:
            lang, prob, _ = detector.detect_language(audio=audio,
                                                     vad_filter=True)
        except Exception as e:
            log.debug("language detection failed (%s) — using Hebrew", e)
            return self._language
        if lang == "en" and prob >= self._english_threshold:
            log.info("detected English (%.2f) — using the general model",
                     prob)
            return "en"
        if lang != self._language:
            log.info("detected %s (%.2f) — below the bar, using %s", lang,
                     prob, self._language)
        return self._language

    def __init__(self, model: str, language: str, device: str = "auto",
                 cleanup: bool = True, extra_fillers: tuple = (),
                 english_model: str = "", english_threshold: float = 0.8,
                 initial_prompt: str = "", guard_hallucinations: bool = True,
                 boilerplate: tuple = cleanup_mod.PARLIAMENTARY_BOILERPLATE,
                 hotwords=None, beam_size: int = 5,
                 compute_type: str = "auto", cpu_threads: int = 0,
                 english_later: bool = False, real_length: str = "off"):
        """`english_later`: load the English detector on a thread of its
        own AFTER this returns, so the app is usable the moment the
        Hebrew model is — measured 2026-09-19, the detector's load is
        4.8-6.6 s of a 13 s construction on the RTX, and every start
        paid it behind the splash. False (the default) loads it here,
        as always: the wizard's test sentence and --benchmark want the
        whole backend before they time anything.

        `real_length` ([local] real_length, REAL_LENGTH_MODES): the
        Hebrew model encoded at the clip's own length on the device the
        ladder settles on, when real_length_on says so."""
        self.timing = {}
        self.last_timing = {}
        self._english_thread = None
        began = time.perf_counter()
        _register_cuda_dlls()
        # Where the weights come from (models.py, plan 6.4): the hub name
        # and the global cache in the checkout, the verified folder on an
        # installed copy — asked BEFORE faster_whisper is imported, since
        # the environment models.env() sets is read once, at that import,
        # and a model that is not there must be said here, typed, and
        # never fetched by the library.
        models_mod.env()
        source = models_mod.source(model)
        try:
            from faster_whisper import WhisperModel
        except ImportError as e:
            raise TranscriptionError(
                "the local backend needs faster-whisper: run "
                r".venv\Scripts\pip install faster-whisper") from e
        self.timing["import_s"] = round(time.perf_counter() - began, 2)

        if not language:
            raise TranscriptionError(
                "local.language must be pinned (the ivrit-ai fine-tune's "
                "language autodetect is unreliable)")
        self._language = language
        # Whisper transcribes but does not tidy (the Gemini engine's prompt
        # did both, until it left on 2026-11-27). Without this the output
        # visibly regresses on real dictation (fillers, restarted sentences).
        self._cleanup = cleanup
        self._fillers = cleanup_mod.DEFAULT_FILLERS + tuple(extra_fillers)
        # The Hebrew fine-tune transliterates short pure-English utterances
        # ("Should it work?" -> "שיידי וורק"). A general model handles those
        # perfectly, so English is routed to one when clearly detected.
        self._english_model_name = english_model
        self._english_threshold = english_threshold
        self._english = None
        # Without this the decoder drops the English half of a mixed
        # sentence outright; with it, both halves survive and Hebrew-only
        # accuracy improves too (10.8% -> 9.6% WER, measured).
        self._initial_prompt = initial_prompt or None
        # The learned vocabulary (vocab.py), and the reason it is a CALLABLE
        # rather than a string: it changes every time the user corrects
        # something, and this object outlives any one dictation.
        #
        # It is a separate parameter from initial_prompt because the two
        # reach different parts of the audio. Measured 2026-08-14 by spying
        # on WhisperModel.get_prompt over 125 s of real speech: with
        # condition_on_previous_text=False (set below), initial_prompt is
        # dropped after the FIRST 30-second window — it survived in 1 of 5
        # windows — while hotwords is re-injected per window and survived in
        # 6 of 6. Long dictations are exactly where names garble worst, so
        # the vocabulary has to travel by the mechanism that gets there.
        # They coexist: the prompt becomes " HOTWORDS INITIAL_PROMPT".
        self._hotwords = hotwords
        self._boilerplate = tuple(boilerplate)
        # Decoder beam width. 5 is what this always ran; [local] beam_size
        # exists so a faster width (2, or 1 = greedy) can be measured with
        # --benchmark and kept only if the WER trade is worth it.
        self._beam_size = max(1, int(beam_size))
        self.last_removed: list[str] = []
        # The decoder's own opinion of every word of the LAST live
        # transcription: (word, start, end, probability). Read by main.py
        # right after the call and kept in the recording's sidecar for
        # the second reading (review.py), which uses it to tell an
        # invented ending from a real one. Instance state like
        # last_removed, and for the same reason the study decodes never
        # touch it.
        self.last_words: list[tuple] = []
        self.last_windows: list = []
        self._guards = hallucination_guards(guard_hallucinations)

        # The ladder, unless the probe (hardware.py, plan 6.3) or the
        # person named a number format: then that format on the device
        # asked for, and int8 on the processor underneath. On a card it
        # tries int8_float16 first since 2026-10-23: the same words as
        # float16 on all six public sets (night10, 6,351 against 6,362
        # words wrong, every set inside the run-to-run spread), half the
        # graphics memory (one model 1,214 MB against 2,238 with CUDA's
        # context, measured), ~12% more decode time — ~0.04 s on a short
        # dictation. A card that cannot do int8 refuses it at once and
        # gets float16. notes\DeskIT-light-plan-2026-10-22.md has the table.
        if compute_type and compute_type != "auto":
            first = "cpu" if device == "cpu" else "cuda"
            attempts = [(first, compute_type)]
            if first == "cuda" and compute_type == "int8_float16":
                attempts.append(("cuda", "float16"))
            if first != "cpu":
                attempts.append(("cpu", "int8"))
        else:
            card = [("cuda", "int8_float16"), ("cuda", "float16")]
            attempts = (card + [("cpu", "int8")] if device == "auto" else
                        card if device == "cuda" else [(device, "int8")])
        threads = {"cpu_threads": int(cpu_threads)} if cpu_threads else {}
        last: Exception | None = None
        for i, (dev, compute) in enumerate(attempts):
            started = time.perf_counter()
            try:
                candidate = WhisperModel(source, device=dev,
                                         compute_type=compute, **threads)
                self._no_crawl(candidate)
                shorter = real_length_on(real_length, dev)
                if shorter:
                    # before the warm-up, so the probe runs the encode
                    # every dictation will
                    candidate.encode = _at_real_length(candidate.encode)
                load_s = time.perf_counter() - started
                # Constructing on "cuda" succeeds even when the CUDA math
                # libraries are missing — the failure only surfaces on the
                # first real inference. Force that here, so a broken GPU
                # falls back to CPU now instead of breaking every dictation.
                self._warm(candidate, language)
                warm_s = time.perf_counter() - started - load_s
            except Exception as e:                 # no GPU, no kernels, OOM
                last = e
                log.info("local model cannot use %s (%s) — %s", dev, compute,
                         str(e).splitlines()[0][:120])
                if dev == "cuda" and not paths.PORTABLE \
                        and not any(d == "cuda" for d, _ in attempts[i + 1:]) \
                        and packs_mod.state("gpu") in ("ok", "stale"):
                    # the pack is there and does not run: written down
                    # for the tier and the Home card (6.9), until the
                    # next install or removal — and only after the LAST
                    # card rung, since a card that merely refuses int8
                    # runs float16 fine
                    packs_mod.note_failure("gpu", str(e))
                continue
            self._model = candidate
            self.device = dev
            self._compute = compute
            self.at_real_length = shorter
            self.timing["load_s"] = round(load_s, 2)
            self.timing["warm_s"] = round(warm_s, 2)
            log.info("local model %s ready on %s (%s%s) — load %.1f s, "
                     "warm-up %.1f s", model, dev, compute,
                     ", real length" if shorter else "", load_s, warm_s)
            break
        else:
            raise TranscriptionError(
                f"could not load the local model {model!r}: {last}")

        # The language DETECTOR for every utterance, not just a backup
        # transcriber — so never on demand, where the first dictation
        # after login would pay for it: here, before this returns, or
        # (english_later) on a thread that starts now and lands while
        # the rest of the app comes up. A dictation in the seconds
        # before it lands is Hebrew (see _detector) and never waits.
        if self._english_model_name and not english_later:
            self.english_state = "loading"
            self._load_english()
        # Written before the thread starts: from then on the thread is
        # the only writer of self.timing (it replaces the dict).
        self.timing["ready_s"] = round(time.perf_counter() - began, 2)
        if self._english_model_name and english_later:
            self.english_state = "loading"
            self._english_thread = threading.Thread(
                target=self._load_english, daemon=True,
                name="english-model")
            self._english_thread.start()

    def _warm(self, model, language: str) -> None:
        """The first inference, at load and not on the first dictation —
        WITH THE LIVE SETTINGS. Measured 2026-09-19 on the RTX: the bare
        decode this used to be paid the CUDA warm-up (0.5-2.3 s) but the
        first real decode still cost 0.65 s against 0.24 s warm, because
        vad_filter=True builds the Silero session on first use and the
        word-timestamp alignment has a first call of its own. Two passes,
        for the reason _warm_detector gives: VAD strips silence to
        nothing, so the guarded decode runs WITHOUT it (encoder, decoder,
        alignment) and a second pass WITH it builds the VAD. Both are the
        probe: a device that cannot run them cannot dictate either, and
        raising here is what sends the ladder to the next rung."""
        audio = _pcm(_silence_wav())
        list(model.transcribe(audio, language=language, vad_filter=False,
                              beam_size=self._beam_size,
                              condition_on_previous_text=False,
                              **self._guards)[0])
        list(model.transcribe(audio, language=language,
                              vad_filter=True)[0])

    def rewarm(self) -> float:
        """The load-time warm-ups again, on the models already loaded —
        for a person coming back to a machine that pushed them out of
        memory meanwhile (wake.py has the 11.8 s this paid on 2026-10-20).
        The detector first, as a dictation runs them. Seconds taken; a
        failure raises, like the load's probe — the caller logs it."""
        started = time.perf_counter()
        if getattr(self, "_english", None) is not None:
            self._warm_detector()
        self._warm(self._model, self._language)
        return time.perf_counter() - started

    def _warm_detector(self, detector=None) -> None:
        """Pay the first-inference cost at startup, not on the first
        dictation.

        Detection is a full encoder pass, and the first one on a freshly
        loaded model costs ~2 s against ~0.18 s warm (measured 2026-08-20
        over the recordings in recent\\). With the language left unset by
        default, that first pass falls on a real dictation — so it is spent
        here instead, where the user is already waiting for the models.
        Silence is enough: nothing is read from the result.

        Both passes matter. vad_filter=True loads Silero, which is its own
        first-call cost; vad_filter=False guarantees the encoder actually
        runs, because VAD strips silence down to nothing. Never fatal — a
        warm-up that fails only means the first dictation is slow.

        `detector` is the model to warm before it is installed as
        self._english (english_later); without it, self._english.
        """
        audio = _decode_pcm(_silence_wav())
        detector = self._english if detector is None else detector
        if audio is None or detector is None:
            return
        for vad in (True, False):
            try:
                detector.detect_language(audio=audio, vad_filter=vad)
            except Exception as e:
                log.debug("detector warm-up (vad=%s) skipped: %s", vad, e)

    def _current_hotwords(self) -> str | None:
        """Resolve the vocabulary for this one request.

        Never fatal: a broken vocabulary must cost accuracy, not dictation.
        faster-whisper ignores hotwords when `prefix` is set (it is not
        here) and truncates the string at 223 tokens.
        """
        source = self._hotwords
        if source is None:
            return None
        try:
            text = source() if callable(source) else str(source)
        except Exception as e:
            log.warning("could not build the hotword list (%s) — "
                        "transcribing without it", e)
            return None
        return text.strip() or None

    def study_decode(self, wav_bytes: bytes, *, beam_size: int | None = None,
                     hotwords: str | None = None, temperature=None,
                     general: bool = False) -> str:
        """One EXTRA opinion about a recording, for the study pass
        (study.py). Same guards, same tail-boilerplate and filler cleanup
        as the live path — the candidates must live in the same text space
        as the transcript they are compared against.

        Differences from transcribe(), each deliberate:
        - no hotwords unless asked: the study wants opinions UNBIASED by
          the learned vocabulary, so a hotword the live pass emitted
          unbidden cannot confirm itself;
        - `general=True` decodes on the second resident model ([local]
          english_model, a general multilingual fine-tune) with no Hebrew
          initial_prompt and with the language DETECTED rather than pinned
          — different training data, independent errors, and an opinion
          about which language this was at all;
        - touches NO instance state (last_removed, last_warning): those
          slots belong to the live path, which may be serving a dictation
          on another thread while this runs.
        """
        model = self._model
        chosen = self._language
        if general:
            if self._english is None:
                raise TranscriptionError(
                    "the English model is still loading — no second "
                    "opinion this time"
                    if self.english_state == "loading" else
                    "no general model loaded for a second opinion")
            model = self._english
            # ...and it is allowed to disagree about the LANGUAGE, which
            # is the whole point of asking it. Pinned to Hebrew like the
            # other two plans, the second reading could not report "this
            # was English" even in principle — on 2026-09-05 an English
            # dictation shipped as invented Hebrew, all three decodes were
            # asked in Hebrew, they agreed 23% with the transcript, and
            # the reading proposed nothing. Same detector as the live
            # path, so the bar it has to clear is the measured one.
            audio = _decode_pcm(wav_bytes)
            if audio is not None:
                chosen = self._pick_language(audio)
        kwargs = dict(
            language=chosen,
            vad_filter=True,
            beam_size=(self._beam_size if beam_size is None
                       else max(1, int(beam_size))),
            condition_on_previous_text=False,
            initial_prompt=None if general else self._initial_prompt,
            hotwords=(hotwords or None),
            **self._guards,
        )
        if temperature is not None:
            kwargs["temperature"] = temperature
        try:
            segments, _info = model.transcribe(_pcm(wav_bytes), **kwargs)
            segments = list(segments)
            text = " ".join(s.text.strip() for s in segments).strip()
        except Exception as e:
            raise TranscriptionError(f"study decode failed: {e}") from e
        # the live path's own check, so a witness that invented the same
        # ending cannot vouch for it (review.tail_drop) — the Hebrew
        # plans only: the general model's witness is left as it heard
        if not general:
            words = self._words_of(segments)
            text, _dropped = self._ending(
                words, wav_bytes, segments, chosen, text,
                lambda n: _text_keeping(segments, len(words) - n),
                quiet=True)
        if text.strip(" .,!?\u2026").lower() in _HALLUCINATED_SILENCE:
            return ""
        if self._boilerplate:
            text, _removed = cleanup_mod.strip_trailing_boilerplate(
                text, self._boilerplate)
        return self.clean_text(text)

    def _choose(self, wav_bytes: bytes, language: str | None):
        """Which model and language a recording gets -> (model, code).

        `language` is the caller's explicit choice (a dedicated hotkey).
        It always wins — detection only runs when nothing was specified.
        The seconds the detection took go to last_timing["detect_s"].
        """
        model, chosen = self._model, self._language
        detector = self._detector()
        detect_s = 0.0
        if language == "en" and detector is not None:
            model, chosen = detector, "en"
        elif language in (None, "") and detector is not None:
            started = time.perf_counter()
            audio = _decode_pcm(wav_bytes)
            if audio is not None and self._pick_language(audio) == "en":
                model, chosen = detector, "en"
            detect_s = time.perf_counter() - started
        elif language:
            chosen = language
        self.last_timing = {"detect_s": round(detect_s, 3), "decode_s": 0.0}
        return model, chosen

    def early_language(self, wav_bytes: bytes, lock=None) -> str | None:
        """The release's language decision, made while the key is still
        held -> "en" / "he", or None when it cannot be made yet.

        The release asks the detector about the WHOLE recording, and
        faster-whisper's detect_language reads only the first 30 s of the
        speech its VAD keeps (language_detection_segments = 1). So once
        the recording so far holds EARLY_SPEECH_S of speech, and
        EARLY_MARGIN_S of audio after the point where it got there (VAD
        closes a stretch of speech only after 2 s of quiet and pads it by
        0.4 s, so a prefix decides that 30 s exactly as the whole
        recording does), the answer is already the release's — and the
        release need not spend 0.2-0.4 s asking. Measured 2026-11-28 on
        479 recordings (the 50 in recent\\, the corpus's 28 English and
        301 mixed clips, 100 Hebrew ones), replayed through the Roller as
        they arrived (at most rolling.DECIDE_TRIES asks): it answered
        early on 75 and agreed with the release on all 75, the 3 English
        and 65 mixed among them, while every
        shorter prefix (the first 5/10/15/20 s, the first rolling window,
        everything before the tail) got English and mixed clips wrong,
        both ways. [local] early_language. `lock`, when given, is held
        for the detector's own pass only: the VAD and the count run
        without it, so nothing waits on them."""
        # self._english, never _detector(): the one "still loading" line
        # belongs to the release, which may decide differently
        if self._english is None:
            return None
        audio = _decode_pcm(wav_bytes)
        if audio is None:
            return None
        import numpy as np
        from faster_whisper.vad import collect_chunks, get_speech_timestamps
        need, total = EARLY_SPEECH_S * DETECT_RATE, 0
        speech = get_speech_timestamps(audio)          # detect_language's own
        for chunk in speech:
            length = chunk["end"] - chunk["start"]
            if total + length >= need:
                break
            total += length
        else:
            return None
        if len(audio) < chunk["start"] + (need - total) \
                + EARLY_MARGIN_S * DETECT_RATE:
            return None
        # what detect_language(audio, vad_filter=True) would hand its
        # encoder, made here outside the lock: the same chunks, collected
        # the same way, so only the detector's own pass holds the model
        pieces, _ = collect_chunks(audio, speech)
        with lock if lock is not None else contextlib.nullcontext():
            detector = self._english
            if detector is None:
                return None
            try:
                lang, prob, _ = detector.detect_language(
                    audio=np.concatenate(pieces, axis=0), vad_filter=False)
            except Exception as e:
                log.debug("early language check failed (%s)", e)
                return None
        # _pick_language's rule, without its log lines: those are said at
        # the release, and only when this answer is the one it uses
        return "en" if lang == "en" and prob >= self._english_threshold \
            else self._language

    def _decode(self, model, chosen: str, wav_bytes: bytes):
        """One decode with the live settings, and the retry after a loop
        -> (segments, text). Raises whatever faster-whisper raises."""
        def decode(**over):
            kwargs = dict(
                language=chosen,     # never None: see _pick_language
                vad_filter=True,
                beam_size=self._beam_size,
                condition_on_previous_text=False,
                # The Hebrew prompt would only confuse the English
                # model.
                initial_prompt=None if chosen == "en"
                else self._initial_prompt,
                # Hotwords go to BOTH models, unlike initial_prompt.
                # That one is a Hebrew sentence and means nothing to a
                # general English model; this is a list of names
                # ("Expo Go", "EAS"), and an English utterance is if
                # anything the MORE likely place for them to be
                # spoken.
                hotwords=self._current_hotwords(),
                **self._guards,
            )
            kwargs.update(over)      # the retry overrides, one dict
            segments, _info = model.transcribe(_pcm(wav_bytes),
                                               **kwargs)
            got = list(segments)
            return got, " ".join(s.text.strip() for s in got).strip()

        # What this decode did, pass by pass (_without_empty_crawl), for
        # the stages line: read back by _decoder_tally on this thread.
        stats: dict = {"mark": time.perf_counter()}
        _tally.now = stats
        try:
            segs, text = self._decode_and_retry(decode, stats)
        finally:
            _tally.now = None
            _tally.last = stats
        if stats.get("stopped"):
            # counted, never a word: so a decode that came back empty
            # after it says why (D8)
            log.info("decoder: ended at an empty last pass — %d pass(es), "
                     "%d empty (%.2f s), %d word(s)",
                     stats.get("passes", 0), stats.get("empty", 0),
                     stats.get("empty_s", 0.0), len(text.split()))
        return segs, text

    def _decode_and_retry(self, decode, stats: dict):
        """_decode's body: the decode, and the loop retry after it."""
        segs, text = decode()
        if _looped(text):
            began = time.perf_counter()
            # The words a loop swallows are NOT gone — this file used
            # to say they were, and it was wrong. Measured 2026-09-05
            # on the 57 s clip whose 73-character "Xxxxx…" ate 29 s:
            # every re-decode came back without the loop and WITH the
            # missing sentences (beam 1: 128 words, the ladder:
            # 114-125, the general model: 132, against 63 for the
            # looping one). One extra decode, only ever after a loop,
            # buys back half a minute of speech.
            #
            # Greedy first, ladder second, and that order is the whole
            # design. Beam search is what gets stuck; dropping to beam
            # 1 takes a different path through the same pinned
            # temperature, so it is DETERMINISTIC and it is cheaper
            # than the decode that just failed. The ladder samples —
            # three runs of it on that clip recovered 69, 114 and 124
            # words — so it stays the last rung, for the loop that
            # greedy decoding cannot shake either.
            #
            # And in front of both, since 2026-10-14, the repetition
            # penalty the first decode no longer carries
            # (hallucination_guards): the loop it lets through is one
            # WORD over and over, and on the clip where the decode
            # without it looped ("זהו" x14) the decode with it did not.
            # Every rung keeps it — the two below were measured with it.
            pen = dict(repetition_penalty=LOOP_PENALTY)
            for rung in (pen,
                         dict(pen, beam_size=1),
                         dict(pen, temperature=[0.0, 0.2, 0.4, 0.6, 0.8,
                                                1.0])):
                retry_segs, retry = decode(**rung)
                stats["retries"] = stats.get("retries", 0) + 1
                stats["retry_s"] = time.perf_counter() - began
                if retry and not _looped(retry):
                    log.warning("decoder loop — recovered with %s "
                                "(%d words for %d)",
                                "beam 1" if "beam_size" in rung
                                else "the temperature ladder"
                                if "temperature" in rung
                                else "the repetition penalty",
                                len(retry.split()), len(text.split()))
                    segs, text = retry_segs, retry
                    break
        return segs, text

    def _ending(self, words, wav_bytes: bytes, segs, language: str,
                text: str, cut_text, quiet: bool = False,
                shown=None) -> tuple[str, str]:
        """A decode that reached the END of its recording, without its
        invented ending (invented_ending) -> (text, the dropped words as
        one string, "" when nothing was dropped). `words` are the words of
        `segs` (the decode's segments), times from the start of
        `wav_bytes`; `text` is the decode's text and `cut_text(n)` the
        same text without its last n words. `shown`: the words `text` is
        made of, when that is fewer than `words` (a rolling tail's lead is
        decoded but belongs to the window before) — the dropped string
        names only those the cut takes from `text`.

        Left as it came: while [local] drop_invented_ending is off; for a
        language the guard was not measured on (Hebrew only — an English
        decode and the general model's witness are untouched); and when
        the checks after it (_settle's: the loop cut, a stock phrase for
        silence, the boilerplate tail) would leave nothing of the words
        the cut leaves but something of the text with the ending — a said
        "תודה רבה" plus an invented word would otherwise paste nothing.
        Never fatal: a guard that fails costs nothing but itself. `quiet`
        keeps the log line out (the second reading's decodes: their
        dictation was pasted)."""
        if not self.drop_invented_ending or not words or language != "he":
            return text, ""

        def peaks():
            return chunk_peaks(_pcm(wav_bytes))
        try:
            segments = [(getattr(s, "avg_logprob", None),
                         len(getattr(s, "words", None) or []))
                        for s in segs]
            count = invented_ending(
                words, peaks, segments,
                own=None if shown is None else len(shown))
            if not count:
                return text, ""
            cut = cut_text(count)
            # a cut that leaves words the checks would then take, where
            # they would have left some of the uncut text: not made. A cut
            # that leaves no words at all (a rolling tail that was all
            # ending) loses nothing real — the real words are before it
            if cut.strip() and not self._left_by_checks(cut) \
                    and self._left_by_checks(text):
                if not quiet:
                    log.info("decoder: an invented-looking ending of %d "
                             "word(s) kept — without it the checks after "
                             "it would take the whole text", count)
                return text, ""
        except Exception as e:
            log.debug("invented-ending check skipped (%s)", e)
            return text, ""
        shown = words if shown is None else list(shown)
        gone = shown[-min(count, len(shown)):] if shown else []
        if not quiet and gone:
            # counted, never a word (D8): the words go to transcripts.log
            # (main.App._note_dropped) and stay in the sidecar's `words`
            log.info("decoder: dropped an invented ending — %d word(s) in "
                     "%.2f s at the end, over quiet", len(gone),
                     max(0.0, float(gone[-1][2]) - float(gone[0][1])))
        dropped = cleanup_mod.strip_bidi_controls(
            " ".join(str(w[0]).strip() for w in gone)).strip()
        return cut, dropped

    def _left_by_checks(self, text: str) -> str:
        """What _settle's whole-text checks would leave of `text`, in its
        order — the loop cut, a stock phrase for silence, the boilerplate
        tail — with none of its log lines: asked before the checks run."""
        text = _LOOP_RUN.sub(" ", text)
        if text.strip(" .,!?\u2026").lower() in _HALLUCINATED_SILENCE:
            return ""
        if self._boilerplate:
            text, _removed = cleanup_mod.strip_trailing_boilerplate(
                text, self._boilerplate)
        return text.strip()

    @staticmethod
    def _words_of(segs) -> list[tuple]:
        """(word, start, end, probability) per word, times in seconds
        from the start of the clip that was decoded.

        Where an invented tail sits, every word is stamped into the last
        few ms at zero duration and p < 0.6, while the words really
        spoken are 0.89-1.00 — measured 2026-09-02 on the 2.8 s clip that
        grew 24 words. word_timestamps is already on for the silence
        guard; this only keeps what it computed.
        getattr: the test suite's segment stand-ins carry text only, and
        a decoder that could not time its words has still transcribed.
        """
        return [(w.word.strip(), round(float(w.start), 2),
                 round(float(w.end), 2),
                 round(float(w.probability), 3))
                for s in segs
                for w in (getattr(s, "words", None) or [])]

    def _settle(self, words: list, text: str):
        """The checks a decoded stretch gets before it can be trusted:
        the loop warning and cut, the stock phrases for silence, the
        boilerplate tail. -> rolling.Window with times still relative to
        the clip decoded (the caller places it)."""
        from rolling import Window
        warning = None
        # A long letter-run means the decoder looped, and while it loops
        # the audio keeps advancing — so the words spoken during it are
        # not in the text. Reaching HERE means the retry above looped too,
        # which is the only case left where they are really unrecoverable.
        # Say so immediately rather than let the loss be found in reading.
        loop = _LOOP_RUN.search(text)
        if loop:
            lost = _looped_seconds(words)
            span = f"{lost:.0f} s of " if lost else ""
            warning = (f"the model looped mid-recording — {span}"
                       "words around it are lost; re-dictate that "
                       "part")
            log.warning("decoder loop: %d×%r swallowed %s— and the retry "
                        "looped too", len(loop.group(0)),
                        loop.group(1), f"{lost:.1f} s " if lost else "")
            # Cut the run rather than paste it. collapse_char_runs would
            # leave a two-letter stub, and a stub sitting in the middle of
            # a sentence reads as a word the user said; the warning above
            # is what carries the loss, not a piece of the loop.
            text = _LOOP_RUN.sub(" ", text)
        if text.strip(" .,!?\u2026").lower() in _HALLUCINATED_SILENCE:
            return Window(0.0, 0.0, "", words, [], warning)
        removed: list[str] = []
        if self._boilerplate:
            text, removed = cleanup_mod.strip_trailing_boilerplate(
                text, self._boilerplate)
            if removed:
                log.warning("dropped hallucinated tail (never spoken, comes "
                            "from the fine-tune's Knesset training data): %s",
                            " | ".join(removed))
        return Window(0.0, 0.0, text, words, list(removed), warning)

    def transcribe(self, wav_bytes: bytes,
                   language: str | None = None, *,
                   detected: bool = False) -> str:
        """`language` is the caller's explicit choice (a dedicated hotkey).
        It always wins — detection only runs when nothing was specified.
        `detected`: `language` is the detector's own answer, given earlier
        (transcribe_with_head), so an English one gets the second look an
        English route detected here gets (_second_look); the English key's
        never does. Afterwards last_timing says what the detection and the
        decode each cost — the decode alone is what a page may call
        "took"."""
        try:
            model, chosen = self._choose(wav_bytes, language)
            started = time.perf_counter()
            segs, text = self._decode(model, chosen, wav_bytes)
            if chosen == "en" and model is not self._model \
                    and (detected or not language):
                segs, text, chosen = self._second_look(segs, text,
                                                       wav_bytes)
            self.last_timing["decode_s"] = round(
                time.perf_counter() - started, 3)
            self.last_timing.update(_decoder_tally())
        except Exception as e:
            raise TranscriptionError(f"local transcription failed: {e}") from e
        words = self._words_of(segs)
        text, dropped = self._ending(
            words, wav_bytes, segs, chosen, text,
            lambda n: _text_keeping(segs, len(words) - n))
        window = self._settle(words, text)
        self.last_words = window.words
        self.last_removed = window.removed
        self.last_warning = window.warning
        self.last_windows = []
        self.last_dropped = dropped
        text = window.text
        if not text:
            return ""        # treated as "no speech"
        return self.clean_text(text)

    def _second_look(self, segs, text: str, wav_bytes: bytes):
        """An English route the detector chose, looked at once more
        (EN_DOUBT_P) -> (segs, text, language). When the general model
        doubted its own words, the Hebrew model decodes the recording too,
        with the live settings, and its words win only when they are surer
        by EN_SURER; otherwise the English decode stands as it came. Never
        fatal: a Hebrew decode that fails leaves the English one."""
        sure = sureness(self._words_of(segs))
        if sure is None or sure >= EN_DOUBT_P:
            return segs, text, "en"
        try:
            he_segs, he_text = self._decode(self._model, self._language,
                                            wav_bytes)
        except Exception as e:
            log.debug("the second look at an English route failed (%s)", e)
            return segs, text, "en"
        he_sure = sureness(self._words_of(he_segs))
        if he_sure is not None and he_sure > sure + EN_SURER:
            # counted, never a word (D8)
            log.info("detected English, but the general model doubted its "
                     "words (p %.2f) and the %s model did not (p %.2f) — "
                     "using %s", sure, self._language, he_sure,
                     self._language)
            return he_segs, he_text, self._language
        log.info("detected English; the general model doubted its words "
                 "(p %.2f) and the %s model was no surer (p %s) — kept "
                 "English", sure, self._language,
                 "-" if he_sure is None else f"{he_sure:.2f}")
        return segs, text, "en"

    def clean_text(self, text: str) -> str:
        """The filler cleanup a transcript gets on its way out — the same
        one, so a stretch repaired while the key is held (main.App
        ._polish_window) starts from the text the whole recording would
        have. The bidi controls go whether the cleanup is on or off: they
        are the decoder's, never something said (cleanup.BIDI_CONTROLS)."""
        if self._cleanup and text:
            return cleanup_mod.clean(text, self._fillers)
        return cleanup_mod.strip_bidi_controls(text)

    # -- the rolling transcriber (rolling.py) --

    @property
    def can_overlap(self) -> bool:
        """Whether a window can be decoded with its neighbours' audio
        around it and trimmed back by word times — which needs the word
        timestamps the hallucination guards switch on."""
        return bool(self._guards.get("word_timestamps"))

    def decode_window(self, wav_bytes: bytes, lead_s: float = 0.0,
                      keep_s: float | None = None):
        """One settled stretch of a recording STILL IN PROGRESS, decoded
        exactly as the whole recording would be: the Hebrew model with
        the language pinned, the same prompt, hotwords, beam and guards,
        the same loop retry and the same checks after. -> rolling.Window

        WITH ITS NEIGHBOURS AROUND IT. `wav_bytes` may carry `lead_s` of
        the audio before the stretch and anything after it; only the
        words whose middle falls inside [lead_s, lead_s + keep_s) are
        kept, and their times are moved so 0 is the stretch's start.
        Measured 2026-09-13 on the gold clips: cut bare, a window that
        ended "מופיע לי" grew a "תודה" and the next one lost its soft
        first words to VAD; with a second of context either side the
        decoder sees what the whole recording would have shown it at
        that point, and the boundary falls in a pause where no word can
        be on both sides.

        Hebrew always. The English decision is made on the whole
        recording when the key goes up (transcribe_with_head), as it
        always was; a window that turns out to have been English is
        thrown away there. Touches no instance state: the last_* slots
        belong to the live path, which may be finishing the previous
        dictation on the worker while this runs.
        """
        try:
            segs, text = self._decode(self._model, self._language,
                                      wav_bytes)
        except Exception as e:
            raise TranscriptionError(f"local transcription failed: {e}") from e
        decoded = words = self._words_of(segs)
        trimmed = bool((lead_s or keep_s is not None) and words)
        if trimmed:
            words, text = _trim(segs, lead_s, keep_s)
        # keep_s None: the stretch runs to the end of the recording (the
        # tail, transcribe_with_head), the one window an ending can be
        # invented at; a window in the middle has speech after it. Asked
        # of every word the decode wrote, the lead's included, so the
        # real words before the ending may sit in the lead.
        dropped = ""
        if keep_s is None:
            text, dropped = self._ending(
                decoded, wav_bytes, segs, self._language, text,
                (lambda n: _trim(segs, lead_s, keep_s, drop_last=n)[1])
                if trimmed else
                (lambda n: _text_keeping(segs, len(decoded) - n)),
                shown=words)
        window = self._settle(words, text)
        window.dropped = dropped
        return window

    def transcribe_with_head(self, wav_bytes: bytes, head,
                             language: str | None = None) -> str:
        """The whole recording, given the windows already decoded from
        its head while it was being spoken (rolling.Head). Only the tail
        after `head.end_s` is decoded now — with LEAD_S of what came
        before it for context, trimmed back by word times like any
        window — and the text is the windows and the tail, joined,
        through the same cleanup as transcribe().

        A tail shorter than MIN_TAIL_S is not decoded alone — Whisper
        invents on very short clips — but together with the window
        before it, which is decoded again in its place.
        """
        from rolling import LEAD_S, MIN_TAIL_S
        early = None if language else getattr(head, "language", None)
        if early == "en" and self._english is None:
            # the English model went aside (room for a game) after it
            # answered: English to the Hebrew model is the one thing worse
            # than asking again, so the release decides, as always
            early = None
        try:
            model, chosen = self._choose(wav_bytes, language or early)
            if early:
                self.last_timing["early_language"] = early
                log.info("language decided while you spoke: %s", early)
        except Exception as e:
            raise TranscriptionError(f"local transcription failed: {e}") from e
        if model is not self._model or chosen != self._language:
            # English, or a language the windows were not decoded in.
            # The whole recording, the old way — these are short.
            log.info("rolling: the recording is not %s — decoding it whole",
                     self._language)
            text = self.transcribe(wav_bytes, language=chosen,
                                   detected=not language)
            if early:
                self.last_timing["early_language"] = early
            return text
        total_s = _wav_seconds(wav_bytes)
        windows = list(head.windows)
        start = float(head.end_s)
        if windows and total_s - start < MIN_TAIL_S:
            start = windows.pop().start_s
        lead = min(start, LEAD_S) if self.can_overlap else 0.0
        began = time.perf_counter()
        try:
            tail = _slice_wav(wav_bytes, start - lead)
            if tail is not None and _wav_seconds(tail) - lead >= 0.05:
                last = self.decode_window(tail, lead, None)
                last.start_s, last.end_s = start, total_s
                windows.append(last)
        except Exception as e:
            raise TranscriptionError(f"local transcription failed: {e}") from e
        self.last_timing["decode_s"] = round(time.perf_counter() - began, 3)
        self.last_timing.update(_decoder_tally())
        self.last_words = [(word, round(begin + w.start_s, 2),
                            round(end + w.start_s, 2), p)
                           for w in windows
                           for word, begin, end, p in w.words]
        self.last_removed = [r for w in windows for r in w.removed]
        self.last_dropped = " ".join(w.dropped for w in windows
                                     if getattr(w, "dropped", ""))
        self.last_warning = next((w.warning for w in windows if w.warning),
                                 None)
        # The windows as they went into this text, the tail's included,
        # for the repair pass to see which of them it has already done.
        self.last_windows = windows
        text = " ".join(w.text for w in windows if w.text).strip()
        if not text:
            return ""
        return self.clean_text(text)


def _text_keeping(segs, keep: int) -> str:
    """The text of `segs` with only their first `keep` words: every segment
    before the cut whole, as the decoder wrote it, and the one the cut goes
    through rebuilt from its own words the way _trim rebuilds a window."""
    parts: list[str] = []
    seen = 0
    for s in segs:
        ws = list(getattr(s, "words", None) or [])
        if seen + len(ws) <= keep:
            parts.append(str(s.text).strip())
            seen += len(ws)
            continue
        if keep > seen:
            parts.append("".join(str(w.word) for w in ws[:keep - seen]).strip())
        break
    return " ".join(p for p in parts if p).strip()


def _trim(segs, lead_s: float, keep_s: float | None, drop_last: int = 0):
    """Keep the words whose MIDDLE lies in [lead_s, lead_s + keep_s), re-
    timed so the stretch starts at 0, and the text rebuilt from them
    -> (words, text). `drop_last` leaves that many of the last kept words
    out of the text only (invented_ending): the words stay the decoder's.

    The middle, not the start: the boundary sits in a pause, so a word's
    middle is well clear of it on one side or the other, while its start
    or end may sit a few ms either way between two decodes of the same
    audio — and a word that both neighbours drop is a word lost.

    The text is the words' own strings run together, not joined with
    spaces: faster-whisper keeps each word's leading space in `word`, and
    a token it split at punctuation ("'ר" after "בפיצ") has none — so
    joining with spaces put one inside the word.
    """
    end = None if keep_s is None else lead_s + keep_s
    kept: list[tuple] = []
    raw: list[str] = []
    for s in segs:
        for w in (getattr(s, "words", None) or []):
            begin, stop = float(w.start), float(w.end)
            middle = (begin + stop) / 2
            if middle < lead_s or (end is not None and middle >= end):
                continue
            kept.append((w.word.strip(), round(begin - lead_s, 2),
                         round(stop - lead_s, 2),
                         round(float(w.probability), 3)))
            raw.append(str(w.word))
    if drop_last > 0:
        raw = raw[:max(0, len(raw) - drop_last)]
    return kept, "".join(raw).strip()


def _wav_seconds(wav_bytes: bytes) -> float:
    """Length of a WAV in seconds; 0.0 for anything `wave` cannot open."""
    try:
        with wave.open(BytesIO(wav_bytes), "rb") as w:
            return w.getnframes() / float(w.getframerate() or 1)
    except Exception:
        return 0.0


def _slice_wav(wav_bytes: bytes, start_s: float) -> bytes | None:
    """The WAV from `start_s` to its end, as a WAV of its own. None when
    the input is not a WAV `wave` can read."""
    try:
        with wave.open(BytesIO(wav_bytes), "rb") as w:
            rate, width, channels = (w.getframerate(), w.getsampwidth(),
                                     w.getnchannels())
            first = max(0, min(w.getnframes(), int(start_s * rate)))
            w.setpos(first)
            pcm = w.readframes(w.getnframes() - first)
    except Exception:
        return None
    out = BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(pcm)
    return out.getvalue()
