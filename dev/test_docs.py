"""The guide's tests (DISTRIBUTION_PLAN.md chapter 14, "Tests to add"):
the two language trees are complete, every picture a page names is a
file, the privacy chapter carries plan 5.10's six checks word for word,
the key-field sentence is the app's own, the generated pages are fresh,
no page speaks the owner's words, and every screen name a page uses is
one the app draws. File checks only, no Tk — the product CI runs this
file on every push (ci.yml) and dev/tests_ops.py runs it at night.

    .venv\\Scripts\\python.exe dev\\test_docs.py
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DOCS = REPO / "docs"
sys.path.insert(0, str(REPO))

CHAPTERS = [f"{i:02d}-{name}.md" for i, name in enumerate(
    ("install", "first-run", "dictating", "privacy", "cloud", "phone", "screen",
     "your-data", "reporting", "faq"), start=1)]
PAGES = CHAPTERS + ["quickstart.md", "settings.md"]
FAILURES: list[str] = []


def check(name: str, fn) -> None:
    try:
        fn()
        print(f"  PASS  {name}")
    except AssertionError as e:
        FAILURES.append(name)
        print(f"  FAIL  {name}: {e}")
    except Exception as e:                                   # noqa: BLE001
        FAILURES.append(name)
        print(f"  FAIL  {name}: unexpected {type(e).__name__}: {e}")


def _pages(lang: str) -> dict[str, str]:
    return {name: (DOCS / lang / name).read_text("utf-8") for name in PAGES
            if (DOCS / lang / name).exists()}


def test_guide_tree_complete():
    """Both trees hold the ten chapters, quickstart.md and settings.md;
    privacy.md, terms.md, index.md and _config.yml are at the root;
    every page starts with front matter and a language switch."""
    for lang in ("he", "en"):
        missing = [n for n in PAGES if not (DOCS / lang / n).exists()]
        assert not missing, f"docs/{lang}: missing {missing}"
        for name, text in _pages(lang).items():
            assert text.startswith("---\ntitle:"), f"{lang}/{name}: no front matter"
            other = "en" if lang == "he" else "he"
            assert f"../{other}/{name[:-3]}" in text or name == "settings.md", \
                f"{lang}/{name}: no link to the {other} page"
    for name in ("privacy.md", "terms.md", "index.md", "_config.yml"):
        assert (DOCS / name).exists(), f"docs/{name} missing"


def test_screenshots_exist():
    """Every ../img/<name>.png a page references is a file; the folder
    holds nothing a page does not reference (an orphan is a retake that
    nobody linked)."""
    referenced = set()
    for lang in ("he", "en"):
        for name, text in _pages(lang).items():
            for m in re.finditer(r"\]\(\.\./img/([^)]+)\)", text):
                referenced.add(m.group(1))
                assert (DOCS / "img" / m.group(1)).exists(), \
                    f"{lang}/{name} names docs/img/{m.group(1)}, which does not exist"
    on_disk = {p.name for p in (DOCS / "img").glob("*.png")}
    assert on_disk <= referenced, f"pictures no page names: {sorted(on_disk - referenced)}"


def _normal(text: str) -> str:
    text = re.sub(r",?\s*`research/[^`]*`\s*\w*", "", text)
    return re.sub(r"\s+", " ", text).strip()


def test_privacy_chapter_matches_plan():
    """docs/en/04-privacy.md's six numbered checks equal chapter 5 §5.10's
    after whitespace normalisation (the plan's internal `research/…`
    citations aside); the closing paragraph's three sentences are there."""
    plan = (REPO / "DISTRIBUTION_PLAN.md").read_text("utf-8")
    section = plan.split("## 5.10 How a sceptic verifies each lock")[1].split("## Acceptance")[0]
    page = (DOCS / "en" / "04-privacy.md").read_text("utf-8")
    want = [_normal(m.group(0)) for m in re.finditer(r"^\d\. \*\*.*$", section, re.M)]
    have = [_normal(m.group(0)) for m in re.finditer(r"^\d\. \*\*.*$", page, re.M)]
    assert len(want) == 6 and have == want, "\n".join(
        f"{i + 1}: {'ok' if a == b else 'DIFFERS'}" for i, (a, b) in enumerate(zip(want, have)))
    for phrase in ("only the published migration", "not byte-reproducible",
                   "readable by malware running as"):
        assert phrase in page, phrase


def test_key_field_sentence_quoted():
    """The storage sentence quoted in 04-privacy.md and 05-cloud.md (both
    languages) equals docs/strings/keys.json's, which the generator
    exported from secretstore.storage_sentence — the string the Privacy
    tab draws in the released app, however it was downloaded (the Dev
    checkout names its own entry, DeskIT.dev/groq)."""
    import secretstore
    keys = json.loads((DOCS / "strings" / "keys.json").read_text("utf-8"))
    assert keys["groq"] == secretstore.storage_sentence("groq", secretstore.RELEASE_PREFIX)
    assert "Windows Credentials > DeskIT/groq)" in keys["groq"], keys["groq"]
    for lang in ("en", "he"):
        for name in ("04-privacy.md", "05-cloud.md"):
            text = (DOCS / lang / name).read_text("utf-8")
            assert f"> {keys['groq']}" in text, f"{lang}/{name} does not quote the sentence"


def test_settings_doc_fresh():
    """dev/gen_settings_doc.py --check: the committed docs/en/settings.md,
    docs/he/settings.md and docs/strings/* are what the generator writes
    for this defaults.toml; every line the Settings place draws and every
    key the Keys place owns appears once on the English page, no state
    key appears, and nothing else from the file does — the measurements
    are the developer's (2026-09-18)."""
    out = subprocess.run([sys.executable, str(REPO / "dev" / "gen_settings_doc.py"), "--check"],
                         capture_output=True, encoding="utf-8", errors="replace", cwd=str(REPO))
    assert out.returncode == 0, f"stale generated pages:\n{out.stdout}{out.stderr}"
    import config as config_mod
    import dashboard
    import settings as settings_mod
    page = (DOCS / "en" / "settings.md").read_text("utf-8")
    sections = settings_mod.read(REPO / "defaults.toml")
    drawn = set(settings_mod.friendly_paths()) | dashboard._keys_screen_paths()
    for section in sections:
        for s in section.settings:
            n = page.count(f"| `{s.path}` —")
            if config_mod.is_state_key(s.path):
                assert n == 0, f"state key {s.path} on the settings page"
            elif s.path in drawn:
                assert n == 1, f"{s.path} appears {n} times"
            else:
                assert n == 0, f"{s.path} is not drawn, but is on the page"


def test_settings_doc_hebrew_gaps_listed():
    """A key with no Hebrew sentence in settings.he.json falls back to
    English on the Hebrew page and is listed in settings.he.gaps.txt."""
    gaps = (DOCS / "strings" / "settings.he.gaps.txt").read_text("utf-8").splitlines()[1:]
    he_map = {}
    he_path = DOCS / "strings" / "settings.he.json"
    if he_path.exists():
        he_map = json.loads(he_path.read_text("utf-8"))
    en = (DOCS / "en" / "settings.md").read_text("utf-8")
    he = (DOCS / "he" / "settings.md").read_text("utf-8")
    for key in gaps:
        assert key not in he_map, f"{key} listed as a gap but translated"
        row_en = next(l for l in en.splitlines() if l.startswith(f"| `{key}` —"))
        row_he = next(l for l in he.splitlines() if l.startswith(f"| `{key}` —"))
        assert row_en.split("|")[2] == row_he.split("|")[2], f"{key}: the fallback differs"


def test_retention_sentence_matches_defaults():
    """docs/strings/retention.md is the generator's sentence for this
    defaults.toml, and 08-your-data.md quotes it in both languages."""
    sys.path.insert(0, str(REPO / "dev"))
    import gen_settings_doc
    sentence = gen_settings_doc.retention_sentence()
    assert (DOCS / "strings" / "retention.md").read_text("utf-8").strip() == sentence
    for lang in ("en", "he"):
        assert f"> {sentence}" in (DOCS / lang / "08-your-data.md").read_text("utf-8"), lang


def test_faq_has_no_owner_words():
    """No guide page speaks of Push, Undo, nightly tests, the Saturday
    routine, branches, problems.md or .env — the owner's machinery
    (D15) never reaches a reader."""
    bad = ("Push", "Undo", "nightly", "Saturday", "branch", "problems.md", ".env")
    for lang in ("he", "en"):
        for name, text in _pages(lang).items():
            if name == "settings.md":
                # generated from the file: a default value may hold any
                # word (local.initial_prompt names git's), the prose may not
                text = "\n".join(l for l in text.splitlines() if not l.startswith("| `"))
            for word in bad:
                assert word not in text, f"{lang}/{name} says {word!r}"


#: Where a person is offered a road to the PC: the desk's screens, the
#: wizard, the cards and the phone app, words and code alike.
_SCREEN_FILES = ("dashboard.py", "deskweb.py", "firstrun.py", "settings.py")
_SCREEN_TREES = (("web/src", (".ts", ".tsx")), ("android/app/src/main", (".kt", ".xml")))


def _screens_naming_tailscale() -> list[str]:
    paths = [REPO / name for name in _SCREEN_FILES]
    paths += sorted(REPO.glob("desk_*.py")) + sorted(REPO.glob("*_card.py"))
    for folder, suffixes in _SCREEN_TREES:
        if (REPO / folder).exists():
            paths += sorted(p for p in (REPO / folder).rglob("*") if p.suffix in suffixes)
    return [str(p.relative_to(REPO)) for p in paths
            if p.is_file() and "tailscale" in p.read_text("utf-8", errors="replace").lower()]


def test_the_guide_names_no_tailscale_road():
    """No guide page names Tailscale, or a ts.net address, while nothing a
    person sees offers that road.

    Until 1.0.7 the phone chapter told people to install Tailscale on both
    devices, run `tailscale serve` and paste a link. The phone now joins
    the account and finds its PC by itself (PHONE_LINK_PLAN.md stages 1-3),
    and no screen hands out a link to paste. What the code still keeps of
    the old road (the phone's pasted line beside the door, Link.Pasted, and
    the loopback door `tailscale serve` used to front) serves only a phone
    set up before, until stage 6 takes it out. A guide page that names
    Tailscale sends a new person down a road no screen offers. The
    privacy policy and the terms are read too: they make promises about the
    same road.

    The test cannot tell a screen's words from a comment in the same file,
    so it does not try. Any mention in a screen's file fails it, comment or
    not, and the failure names the file: reword the comment, or, if a
    Tailscale road really comes back as something a person is offered,
    change this test together with the guide. The first version stepped
    aside quietly whenever a screen's file named Tailscale, so one comment
    would have switched it off without a word (a review, 2026-11-28)."""
    offered = _screens_naming_tailscale()
    assert not offered, (
        f"a screen's file names Tailscale: {', '.join(offered)}. Reword it if it is a "
        "comment; if a person is offered that road again, change this test with the guide")
    pages = {f"{lang}/{name}": text for lang in ("he", "en")
             for name, text in _pages(lang).items()}
    for name in ("privacy.md", "terms.md"):
        pages[name] = (DOCS / name).read_text("utf-8")
    for where, text in pages.items():
        low = text.lower()
        for word in ("tailscale", "ts.net"):
            assert word not in low, f"{where} names {word!r}, a road no screen offers"


def test_guide_uses_screen_names():
    """Every "Settings > X" and "Dashboard > X" a page names is a tab or a
    place the app draws (settings.TABS, dashboard.NAV), and the block
    titles named in capitals are ones the tabs carry — so a renamed
    screen fails the docs build. The step after a tab is never another
    tab, and the app's own words exported for the guide (docs/strings)
    are held to the same: "Settings > Privacy > Account" passed this
    test for a fortnight after Account became a tab of its own, because
    only the first step was read and the strings not at all (the Store
    walk, 2026-10-03)."""
    import settings as settings_mod
    src = (REPO / "dashboard.py").read_text("utf-8")
    nav = re.findall(r'\("([a-z]+)", "([A-Za-z]+)"\)', src.split("NAV = (")[1].split(")\n")[0])
    places = {label for _key, label in nav}
    tabs = {tab.name for tab in settings_mod.TABS}
    blocks = {g.title for tab in settings_mod.TABS for g in tab.groups}
    blocks |= {"YOUR CLOUD KEYS", "EVERY CONNECTION", "THE LOCK"}
    # Windows' own Settings pages the guide sends people to
    windows = {"Apps", "Privacy & security", "System", "Languages & input"}
    known = sorted(tabs | windows, key=len, reverse=True)
    pattern = ("Settings > (" + "|".join(re.escape(k) for k in known)
               + r"|[A-Z][A-Za-z]+)(?: > ([A-Z][A-Za-z]+))?")

    def steps(where: str, text: str) -> None:
        for m in re.finditer(pattern, text):
            tab, then = m.group(1), m.group(2)
            assert tab in known, \
                f"{where}: Settings > {tab} is not a tab ({sorted(tabs)})"
            assert not (tab in tabs and then in tabs), \
                f"{where}: Settings > {tab} > {then} — {then} is a tab of its own"

    for path in sorted((DOCS / "strings").glob("*.json")):
        steps(f"strings/{path.name}", path.read_text("utf-8"))
    for lang in ("he", "en"):
        for name, text in _pages(lang).items():
            steps(f"{lang}/{name}", text)
            for m in re.finditer(r"Dashboard > ([A-Z][A-Za-z]+)", text):
                assert m.group(1) in places, f"{lang}/{name}: Dashboard > {m.group(1)}"
            for m in re.finditer(r"\*\*([A-Z]{4,}(?: [A-Z]+)+)\*\*", text):
                assert m.group(1) in blocks, f"{lang}/{name}: block {m.group(1)!r}"


def test_the_pages_say_what_really_leaves():
    """The promises the security audit of 2026-12-05 found the code does
    not keep (P1, P4, P5, P9, P10, P12), held gone, and the facts that
    replaced them held there: DeskIT needs an account and keeps one
    connection open; the sync is on from the sign-in; the downloads and the
    update check go out by themselves; a cloud key's locked copy goes to
    the account; nothing on the server is deleted on a schedule; the
    phone's backup names Gemini's free-tier terms."""
    def text(rel: str) -> str:
        return " ".join((REPO / rel).read_text("utf-8").split())

    gone = {
        "docs/privacy.md": ("Voluntary:", "Off until asked once", "idle anonymous accounts 12 months",
                            "monthly backup 3 months", "<the Gemini unpaid-tier",
                            "is sent to that one provider only", "keep_audio = 20",
                            "dictation is unaffected", "Settings > Your data",
                            # sync.STEERS: 1.0.11 still pushes them (#87)
                            "which stay on each PC"),
        "docs/terms.md": ("the optional account", "checkbox", "Never shown to a user who stays local",
                          "keeps working locally either way"),
        "README.md": ("with your tick", "Voice and text stay on the PC"),
        "NETWORK.md": ("the optional account", "step itself is the consent", "(asked once)"),
        "docs/en/10-faq.md": ("Nothing — not even the update check", "the download asks first",
                              "They go only to api.groq.com"),
        "docs/he/10-faq.md": ("כלום — אפילו לא בדיקת העדכונים", "ההורדה שואלת", "הם הולכים רק"),
        "docs/en/04-privacy.md": ("optional account", '"never leaves your PC to us"'),
        "docs/he/04-privacy.md": ("האופציונלי", "ואף פעם לא נשלח למפתח התוכנה"),
        "docs/en/05-cloud.md": ("one request to api.github.com", "Nothing is sent until you press"),
        "docs/strings/retention.md": ("Nothing on any server",),
    }
    for rel, phrases in gone.items():
        page = text(rel)
        for phrase in phrases:
            assert phrase not in page, f"{rel} still says {phrase!r}"
    there = {
        "docs/privacy.md": ("DeskIT needs an account to dictate", "one connection to that server stays open",
                            "user agent", "Hugging Face", "files.pythonhosted.org", "On by default",
                            "people at Google may review it", "Nothing on the server is deleted on a schedule",
                            "the length of the dictation", "a copy goes to your account too",
                            "corpus_keep", "the server can read them",
                            "a copy from 1.0.11 on never takes them from the account"),
        "docs/terms.md": ("Today DeskIT needs a signed-in account to dictate",),
        "packaging/store/justification.md": ("The app needs a DeskIT account",
                                             "downloads the speech model (DeskIT's release on GitHub)"),
        "README.md": ("DeskIT needs an account", "from DeskIT's own release on GitHub",
                      "דסק-איט צריך חשבון"),
        "docs/en/06-phone.md": ("people at Google may review it",),
        "docs/he/06-phone.md": ("ואנשים בגוגל עשויים לעבור עליה",),
        "docs/en/10-faq.md": ("DeskIT needs an account",),
        "docs/he/10-faq.md": ("דסק-איט צריך חשבון",),
    }
    for rel, phrases in there.items():
        page = text(rel)
        for phrase in phrases:
            assert phrase in page, f"{rel} does not say {phrase!r}"


def test_the_store_justification_fits_partner_centers_box():
    """Partner Center's runFullTrust box takes 500 characters and asks
    again with every package (2026-12-15: the text kept for it was 1,600).
    The short version in justification.md is one paragraph, so nothing is
    added or lost in the paste, and it names the same four reasons as the
    long one."""
    page = (REPO / "packaging" / "store" / "justification.md").read_text("utf-8")
    short = page.split("## Short (paste this)")[1].split("## Long")[0].strip()
    assert 0 < len(short) <= 500, f"{len(short)} characters"
    assert "\n" not in short, "the short version is one paragraph"
    for reason in ("keyboard hook", "screen capture", "listener", "Windows Credential Manager"):
        assert reason in short, reason


def test_the_site_carries_a_content_policy():
    """GitHub Pages sends no header but HSTS, so the site's content policy
    is a meta tag in the layout and in keyboard.html (security audit
    2026-12-05, B2): no script from anywhere, and every image, style and
    font from the site itself (plus site.css's data: grain). It holds only
    while the pages load nothing else, so this walks them: no script,
    frame, object, embed or form in any page, and every src, every <link>
    and every url() in a stylesheet is the site's own or data:."""
    base = ("default-src 'none'; img-src 'self' data:; style-src 'self'{}; "
            "font-src 'self'; base-uri 'none'; form-action 'none'")
    # keyboard.html draws itself from one <style> block of its own: inline
    # styles there, and nowhere else (they can style, never run)
    want = {"_layouts/default.html": base.format(""),
            "keyboard.html": base.format(" 'unsafe-inline'")}
    heads = {name: (DOCS / name).read_text("utf-8") for name in want}
    for name, text in heads.items():
        policies = re.findall(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', text)
        assert policies == [want[name]], (name, policies)
        assert '<meta name="referrer" content="no-referrer">' in text, name
        head = text.split("</head>")[0]
        meta = head.index("Content-Security-Policy")
        for tag in ("<link", "<style", "<script"):
            assert tag not in head[:meta], f"{name}: {tag} before the policy"
    pages = dict(heads)
    for path in sorted(DOCS.rglob("*")):
        rel = path.relative_to(DOCS).as_posix()
        if path.suffix in (".md", ".html", ".css") and not rel.startswith(("distplan/", "strings/")):
            pages[rel] = path.read_text("utf-8")
    foreign = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//)", re.I)
    for rel, text in pages.items():
        low = text.lower()
        for tag in ("<script", "<iframe", "<object", "<embed", "<form", "<base", "<meta http-equiv=\"refresh"):
            assert tag not in low, f"{rel} has {tag}"
        for src in re.findall(r'\ssrc="([^"]*)"', text):
            assert not foreign.match(src.strip()), f"{rel}: src {src}"
        for link in re.findall(r"<link\b[^>]*>", text):
            href = re.search(r'href="([^"]*)"', link)
            assert href and not foreign.match(href.group(1).strip()), f"{rel}: {link}"
        for url in re.findall(r"url\(\s*['\"]?([^'\")]*)", text):
            url = url.strip()
            assert url.startswith(("data:", "#")) or not foreign.match(url), f"{rel}: url({url})"
        for img in re.findall(r"!\[[^\]]*\]\(([^)\s]*)", text):
            assert not foreign.match(img), f"{rel}: image {img}"
        if rel != "keyboard.html" and rel.endswith((".md", ".html")):
            # the layout's policy has no 'unsafe-inline': a style attribute,
            # a <style> block or an aligned table column (kramdown writes
            # style="text-align") would be dropped by the browser
            assert "<style" not in low and " style=" not in low, f"{rel} styles inline"
            aligned = re.search(r"^\s*\|?(\s*:?-+:?\s*\|)*\s*:-+|-+:\s*\|", text, re.M)
            assert not aligned, f"{rel} aligns a table column"


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    picks = [a for a in sys.argv[1:] if not a.startswith("-")]
    if picks:
        tests = [(n, f) for n, f in tests if any(p in n for p in picks)]
    print(f"running {len(tests)} tests", flush=True)
    for test_name, fn in tests:
        check(test_name, fn)
    if FAILURES:
        print(f"\n{len(FAILURES)} FAILED: {', '.join(FAILURES)}")
        sys.exit(1)
    print("\nall tests passed")
