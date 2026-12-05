"""Light local cleanup for raw Whisper output.

The Gemini engine this app had until 2026-11-27 transcribed AND cleaned
in one call (its system prompt removed fillers, resolved
self-corrections, wrote digits). Whisper only transcribes, so without
this the local output would read rawer on real dictation — which is full
of "אה", "אמ" and restarted sentences.

This is deliberately CONSERVATIVE. It only removes things that are not
words, and only collapses repetitions that are exact. Anything ambiguous
(most notably "כאילו", which is a real word as often as it is filler) is
left alone unless the user opts in via config.
"""
from __future__ import annotations

import re
import unicodedata

# Pure hesitation noises — these are never meaningful words on their own.
DEFAULT_FILLERS = ("אה", "אהה", "אממ", "אמm", "המ", "המם", "אמ",
                   "אוו", "אוה", "eh", "ehm", "um", "uh", "umm")

_WORD_SEP = r"[\s,]"

# Boilerplate from the ivrit-ai fine-tune's training corpus, which is heavy
# on Knesset protocols. Whisper does not invent these out of nowhere — it
# appends them when the decoder runs past the end of real speech and keeps
# producing fluent text from its training distribution. Observed live
# 2026-08-12: a dictation about adding cities to an app ended with
# "אדוני היושב-ראש, חברי הכנסת", words that were never spoken.
#
# Every entry must be a phrase that is unmistakably parliamentary. Single
# common words ("הכנסת", "תודה רבה") are deliberately NOT here: they are
# things a person actually says, and stripping real speech is worse than
# leaving a stray hallucination in.
PARLIAMENTARY_BOILERPLATE = (
    "אדוני היושב ראש", "גברתי היושבת ראש", "כבוד היושב ראש",
    "אדוני היור", "גברתי היור", "אדוני היושב", "גברתי היושבת",
    "חברי הכנסת", "חבר הכנסת", "חברת הכנסת", "כל חברי הכנסת",
    "ישיבת הוועדה", "הישיבה נעולה", "הישיבה פתוחה",
    "אני מתכבד לפתוח את הישיבה", "תודה רבה אדוני היושב ראש",
    "בבקשה אדוני היושב ראש", "רשות הדיבור לחבר הכנסת",
)

# Tokens for phrase matching. Internal quotes are part of the token and
# then dropped, so the acronym היו"ר reduces to היור and matches however
# the model chose to punctuate it; "היושב-ראש" and "היושב ראש," reduce to
# the same two words either way.
_TOKEN = re.compile(r"[\w֐-׿]+(?:[\"'׳״][\w֐-׿]+)*")
_QUOTES = str.maketrans("", "", "\"'׳״")


def _word(token: str) -> str:
    return token.translate(_QUOTES).lower()


def _words(text: str) -> list[str]:
    return [_word(m.group(0)) for m in _TOKEN.finditer(text)]


def strip_trailing_boilerplate(
        text: str,
        phrases: tuple[str, ...] = PARLIAMENTARY_BOILERPLATE
) -> tuple[str, list[str]]:
    """Remove training-corpus boilerplate stuck to the END of a transcript.

    Returns (text, removed). Only the tail is touched, and only exact word
    sequences: the same phrase in the MIDDLE of a transcript is left alone,
    because there it is almost certainly something the user really said.
    Strips repeatedly, since the hallucination arrives as a chain
    ("אדוני היושב-ראש, חברי הכנסת" is two phrases, not one).
    """
    if not text or not text.strip():
        return text, []
    targets = [w for w in (_words(p) for p in phrases) if w]
    removed: list[str] = []
    while True:
        spans = [(m.start(), _word(m.group(0)))
                 for m in _TOKEN.finditer(text)]
        if not spans:
            break
        tail = [w for _, w in spans]
        # Longest match wins, so "תודה רבה אדוני היושב ראש" beats the
        # "אדוני היושב ראש" that sits inside it.
        best = max((t for t in targets
                    if len(t) <= len(tail) and tail[-len(t):] == t),
                   key=len, default=None)
        if best is None:
            break
        cut = spans[-len(best)][0]
        removed.insert(0, text[cut:].strip())
        text = text[:cut].rstrip().rstrip(",-–—").rstrip()
    return text, removed


def _filler_pattern(fillers: tuple[str, ...]) -> re.Pattern:
    # Match a filler only as a WHOLE token, so "אמא" (mother) is never
    # mistaken for the filler "אמ" — and take the mark that belongs to it
    # with it: a comma, or the trailing-off a hesitation is so often
    # written with ("אה..."). Left behind, those dots joined the mark of
    # the word BEFORE the filler and outvoted it: "מה? אה... באמת" lost its
    # question mark, and once three dots are a trailing-off (ELLIPSIS
    # below), "שלום. אה... מה" would end a finished sentence in "…" (the
    # review of 2026-11-30). The price: "שלום אה... מה" is "שלום מה",
    # where it used to be "שלום. מה".
    alts = "|".join(sorted((re.escape(f) for f in fillers),
                           key=len, reverse=True))
    return re.compile(rf"(?<![\w֐-׿])(?:{alts})(?:,|\.{{3,}}|{ELLIPSIS})?"
                      rf"(?![\w֐-׿])", re.IGNORECASE)


def strip_fillers(text: str, fillers: tuple[str, ...] = DEFAULT_FILLERS) -> str:
    return _filler_pattern(fillers).sub(" ", text)


# A vocalised hesitation ("אהhhh...") has no phonetic structure, so Whisper
# has nothing correct to write for it — and once the decoder emits one ה,
# each ה makes the next more likely and it loops. Observed live 2026-08-13,
# three times, runs of up to 222 ה characters. The decoder-level guards
# don't catch it because they watch for SILENCE, and this is a sound.
_CHAR_RUN = re.compile(r"([א-ת])\1{3,}|([A-Za-z])\2{5,}")


def collapse_char_runs(text: str) -> str:
    """No word repeats one letter this many times in a row, so any such
    run is a decoder loop. Collapsed to a double, which turns 'אהההה…' into
    'אהה' — a filler strip_fillers() already knows how to drop.

    Two thresholds, because the scripts are not equally safe. Four is
    enough for Hebrew. Latin needs six: 'www' in a dictated URL must
    survive, and so must 'brrr'. Latin was excluded altogether until
    2026-09-05, when a 73-character 'Xxxxx…' run walked straight through
    into a dictation — English is not a foreign language on this
    microphone, and the decoder loops in it too.
    """
    return _CHAR_RUN.sub(lambda m: (m.group(1) or m.group(2)) * 2, text)


_REPEAT_TOKEN = re.compile(r"[\w֐-׿']+")
_REPEAT_GAP = re.compile(r"[ ,]+")
_HEBREW_LETTERS = re.compile(r"[א-ת]+")
# The one-letter prefixes a restart mid-word leaves behind ("מה ש מה
# שאנחנו"). None of them is a word on its own.
_PREFIX_LETTERS = frozenset("ושהבלכמ")
# The words a restart repeats and a sentence never doubles on purpose, so
# that a PAIR of them ("זה זה לא עובד", "the the") is still a stutter. Any
# other word needs three in a row. Left out on purpose, because doubling
# them is real speech: לא/כן/טוב/רגע ("לא לא", "כן כן"), יש ("יש! יש!"),
# עם ("עם עם ישראל"), הוא/היא/הם (the emphatic "הוא הוא"), מה ("מה מה?"),
# and in/on/for/that/had/is/so ("log in in", "turn it on on Monday", "use
# for for loops", "I know that that works", "so so").
_PAIR_STUTTERS = frozenset((
    "אני", "אתה", "את", "אנחנו", "אתם", "זה", "זאת", "של", "על", "אם",
    "כי", "גם", "רק", "אז", "אבל", "כאילו",
    "i", "the", "a", "an", "to", "and", "but", "it", "we", "you", "my",
    "of",
))


def _stutter_fragment(fragment: str, word: str) -> bool:
    """Is `fragment`, standing between two copies of a run that starts with
    `word`, the leftover of a restart rather than a word of its own?

    Only two things are: one Hebrew prefix letter, or the start of the
    repeated word itself ("אנ אני", "רוצ רוצה"). Never a Latin word, never a
    digit, never a whole Hebrew word — "one by one", "end to end", "2 x 2",
    "פנים אל פנים" and "הוא לא הוא" are phrases, and the first version of
    this function took anything of one or two characters and ate them all.
    """
    if not _HEBREW_LETTERS.fullmatch(fragment):
        return False
    if len(fragment) == 1 and fragment in _PREFIX_LETTERS:
        return True
    return len(fragment) < len(word) and word.startswith(fragment)


def _repeat_at(text: str, toks: list, i: int, n: int):
    """The span to delete when the n words at toks[i] are said again right
    after (keeping the FIRST copy), or None. toks is [(start, end, word)]."""
    def joined(a: int, b: int) -> bool:           # only spaces and commas
        return bool(_REPEAT_GAP.fullmatch(text[toks[a][1]:toks[b][0]]))

    def same_run(at: int) -> bool:
        if at + n > len(toks):
            return False
        for k in range(n):
            if toks[at + k][2].lower() != toks[i + k][2].lower():
                return False
            if k and not joined(at + k - 1, at + k):
                return False
        return True

    run = [toks[i + k][2] for k in range(n)]
    # A code, a PIN, a phone number: "4 4 7 1" and "1 1 2 2" are digits
    # said twice on purpose, never a restart.
    if any(ch.isdigit() for w in run for ch in w):
        return None
    if not all(joined(i + k, i + k + 1) for k in range(n - 1)):
        return None
    last = i + n - 1
    if last + 1 >= len(toks) or not joined(last, last + 1):
        return None
    if same_run(i + n):
        if n > 1:
            return toks[last][1], toks[i + 2 * n - 1][1]
        # One word said again. Count the whole row: a pair is a stutter
        # only for the words that never double on purpose ("לאט לאט" is
        # how Hebrew says "slowly"); three or more is a stutter or a
        # decoder loop whatever the word.
        j = i + 1
        while (j + 1 < len(toks) and toks[j + 1][2].lower() == run[0].lower()
               and joined(j, j + 1)):
            j += 1
        if j - i + 1 >= 3 or run[0].lower() in _PAIR_STUTTERS:
            return toks[last][1], toks[j][1]
        return None
    frag = i + n
    if (frag + 1 < len(toks) and joined(frag, frag + 1)
            and _stutter_fragment(toks[frag][2], run[0])
            and same_run(frag + 1)):
        return toks[last][1], toks[frag + n][1]
    return None


def collapse_repeats(text: str, max_phrase: int = 4) -> str:
    """Collapse an immediately repeated run of words.

    Covers the way people actually restart a sentence:
    "רק את מה ש רק את מה שאנחנו בנינו" -> "רק את מה שאנחנו בנינו".
    Longer phrases are tried first so the largest restart wins.

    A dangling fragment between the two copies is swallowed too, but only
    a real one (`_stutter_fragment`): a Hebrew prefix letter (ש, ה, ו, ב,
    ל, כ, מ), which a speaker who restarts mid-word leaves behind, or the
    start of the repeated word. Until 2026-09-23 any one- or two-character
    token qualified and every exact pair collapsed, so "one by one" came
    out "one", "end to end" "end", "4 4 7 1" "4 7 1", "לאט לאט" "לאט" and
    "פנים אל פנים" "פנים" — words he said, deleted before the repair pass
    or the sidecar could see them. Now a run with a digit in it is never
    touched, and a single word needs three in a row unless it is one of
    `_PAIR_STUTTERS`.
    """
    for n in range(max_phrase, 0, -1):
        toks = [(m.start(), m.end(), m.group(0))
                for m in _REPEAT_TOKEN.finditer(text)]
        i = 0
        while i + 2 * n <= len(toks):
            cut = _repeat_at(text, toks, i, n)
            if cut is None:
                i += 1
                continue
            # the same i is tried again: repeated restarts, "אני א אני אני"
            text = text[:cut[0]] + text[cut[1]:]
            toks = [(m.start(), m.end(), m.group(0))
                    for m in _REPEAT_TOKEN.finditer(text)]
    return text


# The Unicode Bidi_Control characters: ALM, LRM, RLM, the embeddings and
# overrides (LRE..RLO, PDF) and the isolates (LRI..PDI). Nobody can SAY one,
# so in a transcript each is the decoder's token and never the person's
# word — and an invisible one, pasted into a text field, quietly flips how
# the line around it is laid out. Seen 2026-10-03 on the Store copy: the
# decoder's word was U+202B (RIGHT-TO-LEFT EMBEDDING) + "שפצי"; the repair
# happened to drop it, and with the repair off it would have been pasted.
BIDI_CONTROLS = re.compile("[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]")


def strip_bidi_controls(text: str) -> str:
    """The text without a single Bidi_Control character in it."""
    return BIDI_CONTROLS.sub("", text) if text else text


# A TRAILING-OFF. Where the speaker stops in the middle of a sentence and
# goes on, the decoder writes "..." glued to the last word ("ש... בואו").
# tidy_spacing squeezed every run of marks to its last one, so the three
# dots were pasted as a full stop and a lone prefix letter as a stump
# ("ש. בואו"): 10 of the owner's last 50 dictations, in 17 places mid-
# sentence, on 2026-11-30, 7 of them after a lone prefix letter. On his
# word ("fix it so it is three dots") a run of three or more dots is
# pasted as ONE "…" (U+2026), and the letter before it stays.
#
# Measured in the same 50 sidecars' `words` (the decoder's own tokens): 18
# runs (the 17, and one that ended a dictation), every one exactly "..."
# glued to its word; no "..", no "…", no spaced dots and no other mark
# beside them. So only dots the DECODER wrote side by side count, three
# or more (mark_trailing_offs, run before anything takes a word out): two
# are a doubled full stop, and dots that meet only once the spaces or a
# filler between them are gone ("שלום. אה. אה. מה", ". . .") stay one
# full stop, as they always were. A "…" the decoder writes itself is the
# same mark. One at the very end of the text stays, as a full stop there
# always did: nothing downstream reads a transcript's last character, and
# the "..." placeholder at the cursor is erased by its own length before
# the text goes in (injector.erase_units). A text with NO word left is
# nothing, though, never a lone "…" (clean).
#
# The space before a mark is closed as it always was, except before a
# trailing-off that runs straight into a word: "רגע… …ואז" is two
# trailing-offs, the second one leading into its word, and is left so.
ELLIPSIS = "\u2026"
_MARKS = ",.!?:;" + ELLIPSIS
_SPACE_BEFORE_MARK = re.compile(
    rf"\s+(?![.{ELLIPSIS}]*{ELLIPSIS}[.{ELLIPSIS}]*[\w֐-׿])([{_MARKS}])")
_DOTS = re.compile(r"\.{3,}")
_MARK_RUN = re.compile(rf"[{_MARKS}]{{2,}}")


def mark_trailing_offs(text: str) -> str:
    """Every run of three or more dots the decoder wrote as one "…"
    (ELLIPSIS). Asked of the decoder's own text, BEFORE anything takes a
    word out of it: dots that only meet once a filler between them is gone
    ("שלום. אה. אה. מה" -> "שלום.  .  . מה") were never a trailing-off,
    and tidy_spacing squeezes them to one full stop, as it always did."""
    return _DOTS.sub(ELLIPSIS, text) if text else text


def _one_mark(run: str) -> str:
    """The one mark a run of marks is pasted as: the last of them, as it
    always was — except in a run with a trailing-off in it. There a
    question or an exclamation mark wins wherever it stands ("באמת?..."
    and "באמת...?" both say "באמת?"), and otherwise the run is the
    trailing-off: a comma, a full stop, a colon or a semicolon beside it
    never outvotes it, or "ש…, בואו" is the same stump with a comma."""
    if ELLIPSIS in run:
        strong = [ch for ch in run if ch in "?!"]
        return strong[-1] if strong else ELLIPSIS
    return run[-1]


def tidy_spacing(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    text = _SPACE_BEFORE_MARK.sub(r"\1", text)
    text = _MARK_RUN.sub(lambda m: _one_mark(m.group(0)), text)
    return text.strip(" ,")


def _has_words(text: str) -> bool:
    """A letter or a digit anywhere. Marks and spaces alone are not
    something a person said."""
    return any(ch.isalnum() for ch in text)


def clean(text: str, fillers: tuple[str, ...] = DEFAULT_FILLERS,
          collapse: bool = True) -> str:
    """Full pass. Returns "" unchanged for empty input."""
    if not text or not text.strip():
        return ""
    text = strip_bidi_controls(text)
    out = mark_trailing_offs(text)   # before fillers: only the decoder's
    out = collapse_char_runs(out)    # before fillers: 'אהההה…' -> 'אהה'
    out = strip_fillers(out, fillers)
    if collapse:
        out = collapse_repeats(out)
    out = tidy_spacing(out)
    if _has_words(out):
        return out
    # Never hand back an empty string for input that had real content —
    # better a messy transcript than a silently dropped one: the text as
    # it came, tidied, when it had words in it (every one a filler, say).
    # And nothing at all when it had none: a lone "…" or "." is no word,
    # and a lone "…" reads as the "..." this app puts at the cursor while
    # it works ("not finished"). main.py takes "" as no speech, and clears
    # that marker.
    return tidy_spacing(mark_trailing_offs(text)) if _has_words(text) else ""


# ----------------------------------------------------- a model's own marks

#: Characters that are not words and still do something where they land
#: (2026-12-05 audit, L1). The repair pass, the punctuation pass and the
#: translation compare WORDS — polish._is_safe, punctuate.is_safe — so a
#: reply could carry a line break, a tab or a control character the
#: dictation never had, and all three paste at the cursor: a line break
#: pasted into a console is Enter (half a dictated command runs), in a chat
#: box it sends the message. Unicode's own categories decide, not a list:
#: every control (Cc: C0, DEL, C1 — CR, LF, TAB, NEL among them), every
#: format character (Cf: the bidi embeddings, overrides and isolates
#: U+202A-E and U+2066-9, LRM/RLM, the zero-widths, the soft hyphen, the
#: tag characters that hide text from a reader) and the two separators
#: (Zl, Zp: U+2028, U+2029).
_MARK_CATEGORIES = frozenset(("Cc", "Cf", "Zl", "Zp"))


def _is_mark(ch: str) -> bool:
    return unicodedata.category(ch) in _MARK_CATEGORIES


def _spacing(ch: str) -> bool:
    """A mark that stood BETWEEN two words: dropped, it would glue them."""
    return unicodedata.category(ch) in ("Cc", "Zl", "Zp")


def no_new_marks(original: str, reply: str) -> str:
    """`reply` with every mark (_MARK_CATEGORIES) the ORIGINAL did not
    have taken out — the guard every model reply passes before it can be
    pasted (polish.Polisher.polish, punctuate.Punctuator.punctuate,
    translate.Translator.translate).

    Counted per character: a reply keeps as many of each mark (a line
    break, a tab) as the text it was given had, the first ones it wrote;
    any more are not the user's. A spacing mark (a line break, a tab, any
    other control) becomes ONE space between words and nothing beside a
    space or at either end; an invisible one (Cf) is simply dropped.
    Nothing else is touched — house rule 3: this only takes out what the
    user did not dictate, never a letter of what he did."""
    if not reply:
        return reply
    allowed: dict[str, int] = {}
    for ch in original or "":
        if _is_mark(ch):
            allowed[ch] = allowed.get(ch, 0) + 1
    out: list[str] = []
    gap = False                      # a spacing mark waiting for a word
    for ch in reply:
        if _is_mark(ch):
            if allowed.get(ch, 0) > 0:
                allowed[ch] -= 1
            else:
                gap = gap or _spacing(ch)
                continue
        if gap:
            if out and not out[-1].isspace() and not ch.isspace():
                out.append(" ")
            gap = False
        out.append(ch)
    return "".join(out)
