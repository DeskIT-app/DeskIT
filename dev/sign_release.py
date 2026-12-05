"""Sign a release's update feed on the owner's PC — the half of signed
updates that never touches GitHub (update_sig.py has the why and the
format; AGENTS.md rule 9 has where it sits in a release).

    python dev\\sign_release.py --new-key        once: make the pair
    python dev\\sign_release.py --check v1.2.3   what --sign checks, signing nothing
    python dev\\sign_release.py --sign v1.2.3    the DRAFT's latest.json
    python dev\\sign_release.py --verify v1.2.3  any release, draft or not
    python dev\\sign_release.py --check-pinned   release.yml's first gate

--new-key makes an ECDSA P-256 pair through Windows' CNG. The PRIVATE half
goes into this PC's Credential Manager under the checkout's own prefix,
as `DeskIT.dev/release-signing-key` (generic credential, this Windows
account, encrypted by Windows with DPAPI; the base64 of CNG's private
blob). Credential Manager and not a file under secrets\\, because it is the
same slot from the main checkout and from every worktree, and it
survives the checkout being wiped or cloned again. The PUBLIC half is
written into update_key.py, which is committed and shipped: every copy
built after that checks every feed against it. It refuses when a key is
already in the slot, and when update_key.py already pins a real key —
making a second key strands every copy that pins the first.

--sign <tag> downloads latest.json from that release with the gh CLI,
refuses unless the release is still a DRAFT (a published feed is what
copies are reading right now), checks the file is a feed for that very
version, signs its exact bytes, and uploads latest.json.sig beside it
(`gh release upload --clobber`), then reads both back and verifies them.

A signature says "the owner vouches for this installer", so --sign signs
only what release.yml built from main (the 2026-12-05 audit, U1/C3: until
then it countersigned whatever the draft held, 27 s after the build, so a
poisoned step or a stolen token that swapped the draft's installer and its
latest.json got a feed every copy would install). Before it reads the key
at all, it requires, and prints:
  - latest.json is the feed of exactly this tag, and its url / apk_url are
    this release's own DeskIT-Setup-<v>.exe / DeskIT-keyboard-<v>.apk;
  - both files, downloaded from the draft, have the SHA-256 (and, for the
    installer, the size) latest.json names, and so does GitHub's own digest
    of each asset and of its unversioned copy (the website's button);
  - the tag's commit, read from GitHub and not from a local tag, is on
    origin/main (fetched first);
  - `gh attestation verify` passes for both files with the signer workflow
    DeskIT-app/DeskIT/.github/workflows/release.yml, the source ref
    refs/tags/<tag>, that very commit as the source digest and a
    GitHub-hosted runner (release.yml's `release` job attests both with
    actions/attest-build-provenance).
What is left is a change merged into main itself: the commit and its
subject are printed so the owner sees what he is vouching for.

--check <tag> runs exactly those checks and signs nothing (a dry run on a
draft before --sign).

--verify <tag> runs the same checks, read-only, then reads latest.json and
latest.json.sig back from GitHub and checks them against the key
update_key.py pins. Exit 0 = built by release.yml from main AND signed,
1 = not.

--check-pinned: exit 1 while update_key.py holds the placeholder (or
anything that is not a P-256 point). release.yml runs it before it builds
anything, because a copy built with the placeholder can verify nothing
and would refuse every update for the rest of its life.

--new-key and --sign refuse to run under DESKIT_SUITE: a test never makes
or uses the owner's key. If the private key is ever lost, installed
copies stop installing updates on their own and tell the person to
download from the website (update_sig.py); that is the whole recovery.

Never imported by a product module (tests.DEV_MODULES holds the name).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO))

import update_sig  # noqa: E402

GH_REPO = "DeskIT-app/DeskIT"
#: The one workflow whose build a feed may name, as
#: `gh attestation verify --signer-workflow` takes it.
SIGNER_WORKFLOW = f"{GH_REPO}/.github/workflows/release.yml"
#: Where every asset a feed may name lives; the tag and the name follow.
DOWNLOAD_BASE = f"https://github.com/{GH_REPO}/releases/download/"
#: The checkout's origin must be this repository, in any of git's spellings.
_ORIGIN = re.compile(r"\A(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                     + re.escape(GH_REPO) + r"(?:\.git)?/?\Z", re.I)
_COMMIT = re.compile(r"\A[0-9a-f]{40}\Z")
KEY_NAME = "release-signing-key"
#: The checkout's own Credential Manager prefix (secretstore.prefix_for).
CHECKOUT_PREFIX = "DeskIT.dev"
TAG = re.compile(r"\Av\d+\.\d+\.\d+(?:-[A-Za-z0-9.]+)?\Z")
KEY_FILE = REPO / "update_key.py"
_PUBLIC_LINE = re.compile(r'^PUBLIC_KEY = "[^"\r\n]*"(?=\r?$)', re.M)
_NO_WINDOW = 0x08000000


class Refused(Exception):
    """Said and exit 2: nothing was changed."""


def _not_under_the_suite(what: str) -> None:
    if os.environ.get("DESKIT_SUITE", "").strip() == "1":
        raise Refused(f"{what} refused under DESKIT_SUITE: a test never makes or "
                      f"uses the owner's release key")


# ------------------------------------------------ the private key's slot

def _target() -> str:
    import secretstore
    if secretstore.TARGET_PREFIX != CHECKOUT_PREFIX:
        raise Refused(f"this is not the checkout's own copy (prefix "
                      f"{secretstore.TARGET_PREFIX!r}, not {CHECKOUT_PREFIX!r}); run "
                      f"it from the checkout with no DESKIT_HOME or hatch set")
    return f"{CHECKOUT_PREFIX}/{KEY_NAME}"


def _read_private() -> bytes | None:
    import pywintypes
    import win32cred
    try:
        cred = win32cred.CredRead(TargetName=_target(), Type=win32cred.CRED_TYPE_GENERIC)
    except pywintypes.error as e:
        if e.winerror == 1168:                         # ERROR_NOT_FOUND
            return None
        raise Refused(f"Credential Manager refused to read {_target()}: {e.strerror}")
    text = bytes(cred.get("CredentialBlob") or b"").decode("utf-16-le").strip("\x00").strip()
    return base64.b64decode(text, validate=True) if text else None


def _write_private(private: bytes) -> None:
    import win32cred
    win32cred.CredWrite({
        "Type": win32cred.CRED_TYPE_GENERIC,
        "TargetName": _target(),
        "UserName": "DeskIT release",
        "CredentialBlob": base64.b64encode(private).decode("ascii"),
        "Persist": win32cred.CRED_PERSIST_LOCAL_MACHINE,
        "Comment": "DeskIT: the key the owner signs every update with. Do not "
                   "delete it: without it installed copies can no longer be "
                   "updated by the app.",
    }, 0)


# ------------------------------------------------------------- gh

def _gh(*args: str) -> str:
    proc = subprocess.run(["gh", *args, "--repo", GH_REPO], capture_output=True,
                          encoding="utf-8", errors="replace", creationflags=_NO_WINDOW)
    if proc.returncode != 0:
        raise Refused(f"gh {' '.join(args[:2])} failed: "
                      f"{(proc.stderr or proc.stdout).strip()[:300]}")
    return proc.stdout


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True,
                          encoding="utf-8", errors="replace", creationflags=_NO_WINDOW)


def _git_out(*args: str) -> str:
    proc = _git(*args)
    if proc.returncode != 0:
        raise Refused(f"git {args[0]} failed: {(proc.stderr or proc.stdout).strip()[:300]}")
    return proc.stdout.strip()


def _release(tag: str) -> dict:
    if not TAG.match(tag):
        raise Refused(f"{tag!r} is not a release tag like v1.2.3")
    rel = json.loads(_gh("release", "view", tag, "--json", "tagName,isDraft,assets"))
    if rel.get("tagName") != tag:
        raise Refused(f"gh answered for {rel.get('tagName')!r}, not {tag}")
    return rel


def _fetch(tag: str, name: str, folder: Path, rel: dict | None = None) -> Path | None:
    """The asset downloaded into `folder`, or None when the release has none."""
    names = {str(a.get("name")) for a in (rel or _release(tag)).get("assets") or []}
    if name not in names:
        return None
    _gh("release", "download", tag, "--pattern", name, "--dir", str(folder), "--clobber")
    return folder / name


def _download(tag: str, name: str, folder: Path, rel: dict | None = None) -> bytes | None:
    """The asset's exact bytes, or None when the release has no such asset."""
    path = _fetch(tag, name, folder, rel)
    return None if path is None else path.read_bytes()


# ----------------------------------- what the draft is (audit U1/C3)

@dataclass(frozen=True)
class Asset:
    name: str
    sha256: str
    size: int


@dataclass(frozen=True)
class Provenance:
    """What every check found, all of it printed before anything is signed."""
    tag: str
    commit: str
    subject: str
    installer: Asset
    keyboard: Asset
    runs: tuple[str, ...]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _listed(asset: dict) -> str:
    """GitHub's own SHA-256 of an asset, as gh lists it."""
    digest = str(asset.get("digest") or "")
    if not digest.startswith("sha256:"):
        raise Refused(f"GitHub reports no SHA-256 for {asset.get('name')}: update the "
                      f"gh CLI (its asset list carries `digest`) and try again")
    return digest[len("sha256:"):].lower()


def _tag_commit(tag: str) -> str:
    """The commit the tag names ON GITHUB, never a local tag of that name."""
    origin = _git_out("remote", "get-url", "origin")
    if not _ORIGIN.match(origin):
        raise Refused(f"this checkout's origin is {origin!r}, not github.com/{GH_REPO}")
    out = _git_out("ls-remote", "origin", f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}")
    refs = {}
    for line in out.splitlines():
        sha, _, ref = line.partition("\t")
        refs[ref.strip()] = sha.strip()
    commit = refs.get(f"refs/tags/{tag}^{{}}") or refs.get(f"refs/tags/{tag}") or ""
    if not _COMMIT.match(commit):
        raise Refused(f"{tag} is not a tag on github.com/{GH_REPO}")
    return commit


def _on_main(tag: str, commit: str) -> str:
    """Refused unless `commit` is on origin/main, fetched now; its subject."""
    _git_out("fetch", "-q", "--no-tags", "origin", "+refs/heads/main:refs/remotes/origin/main")
    if _git("cat-file", "-e", f"{commit}^{{commit}}").returncode != 0:
        raise Refused(f"{tag}'s commit {commit[:12]} is not on origin/main: main does "
                      f"not contain it")
    rc = _git("merge-base", "--is-ancestor", commit, "refs/remotes/origin/main").returncode
    if rc == 1:
        raise Refused(f"{tag}'s commit {commit[:12]} is not on origin/main: only a tag "
                      f"on main is signed")
    if rc != 0:
        raise Refused(f"git could not tell whether {commit[:12]} is on origin/main")
    return _git_out("log", "-1", "--format=%s", commit)


def _attested(path: Path, tag: str, commit: str, sha: str) -> str:
    """Refused unless GitHub's build attestation says release.yml made this
    very file from `commit` at `tag` on a GitHub-hosted runner; the run."""
    try:
        out = _gh("attestation", "verify", str(path), "--signer-workflow", SIGNER_WORKFLOW,
                  "--source-ref", f"refs/tags/{tag}", "--source-digest", commit,
                  "--deny-self-hosted-runners", "--format", "json")
    except Refused as e:
        raise Refused(f"{path.name} has no build attestation by {SIGNER_WORKFLOW} from "
                      f"{tag} at {commit[:12]} ({e})")
    try:
        entries = json.loads(out)
    except ValueError:
        entries = None
    signer = f"https://github.com/{SIGNER_WORKFLOW}@refs/tags/{tag}"
    for entry in entries if isinstance(entries, list) else []:
        result = entry.get("verificationResult") if isinstance(entry, dict) else None
        if not isinstance(result, dict):
            continue
        cert = (result.get("signature") or {}).get("certificate") or {}
        subjects = (result.get("statement") or {}).get("subject") or []
        if (cert.get("buildSignerURI") == signer
                and cert.get("sourceRepositoryURI") == f"https://github.com/{GH_REPO}"
                and cert.get("sourceRepositoryRef") == f"refs/tags/{tag}"
                and cert.get("sourceRepositoryDigest") == commit
                and cert.get("runnerEnvironment") == "github-hosted"
                and any(isinstance(s, dict) and (s.get("digest") or {}).get("sha256") == sha
                        for s in subjects)):
            return str(cert.get("runInvocationURI") or "")
    raise Refused(f"{path.name}: no verified attestation names this file's SHA-256 as "
                  f"built by {signer} from {commit[:12]}")


def _provenance(tag: str, rel: dict, folder: Path) -> tuple[Provenance, bytes]:
    """Every check --sign makes before it reads the key, read-only. Returns
    what it found and latest.json's exact bytes (the bytes to sign)."""
    data = _download(tag, "latest.json", folder, rel)
    if data is None:
        raise Refused(f"{tag} has no latest.json")
    import updates
    try:
        feed = updates.Release.parse(json.loads(data.decode("utf-8")))
    except (ValueError, TypeError, UnicodeDecodeError) as e:
        raise Refused(f"{tag}'s latest.json is not a feed: {e}")
    if "v" + feed.version != tag:
        raise Refused(f"{tag}'s latest.json is the feed of {feed.version}")
    exe = f"DeskIT-Setup-{feed.version}.exe"
    apk = f"DeskIT-keyboard-{feed.version}.apk"
    if feed.url != f"{DOWNLOAD_BASE}{tag}/{exe}":
        raise Refused(f"{tag}'s latest.json sends copies to {feed.url}, not to this "
                      f"release's {exe}")
    if feed.apk_url != f"{DOWNLOAD_BASE}{tag}/{apk}" or not feed.apk_sha256:
        raise Refused(f"{tag}'s latest.json does not name this release's keyboard {apk}")
    listed = {str(a.get("name")): a for a in rel.get("assets") or [] if isinstance(a, dict)}
    wanted = ((exe, feed.sha256, feed.size, "DeskIT-Setup.exe"),
              (apk, feed.apk_sha256, None, "DeskIT-keyboard.apk"))
    for name, sha, size, copy in wanted:
        if name not in listed:
            raise Refused(f"{tag} has no {name}, which its latest.json names")
        if _listed(listed[name]) != sha:
            raise Refused(f"GitHub's digest of {name} is {_listed(listed[name])}, but "
                          f"latest.json names {sha}")
        if size is not None and int(listed[name].get("size") or 0) != size:
            raise Refused(f"{name} is {listed[name].get('size')} bytes on GitHub, but "
                          f"latest.json says {size}")
        if copy in listed and _listed(listed[copy]) != sha:
            raise Refused(f"{copy}, the website's copy, is {_listed(listed[copy])}, not "
                          f"the {name} latest.json names ({sha})")
    commit = _tag_commit(tag)
    subject = _on_main(tag, commit)
    found, runs = [], []
    for name, sha, size, _ in wanted:
        path = _fetch(tag, name, folder, rel)
        if path is None or not path.is_file():
            raise Refused(f"{name} did not download from {tag}")
        got, length = _sha256(path), path.stat().st_size
        if got != sha:
            raise Refused(f"{tag}'s {name} is {got}, but latest.json names {sha}")
        if size is not None and length != size:
            raise Refused(f"{tag}'s {name} is {length} bytes, but latest.json says {size}")
        runs.append(_attested(path, tag, commit, got))
        found.append(Asset(name, got, length))
    return Provenance(tag, commit, subject, found[0], found[1], tuple(runs)), data


def _show(p: Provenance) -> None:
    print(f"tag        {p.tag}")
    print(f"commit     {p.commit}  {p.subject}")
    print(f"           on origin/main")
    for label, a in (("installer", p.installer), ("keyboard ", p.keyboard)):
        print(f"{label}  {a.name}  {a.size} bytes")
        print(f"           sha256 {a.sha256} = latest.json = GitHub's digest")
    print(f"attested   both: {SIGNER_WORKFLOW} at refs/tags/{p.tag}, source "
          f"{p.commit[:12]}, a GitHub-hosted runner")
    for run in dict.fromkeys(p.runs):
        if run:
            print(f"           {run}")


# ------------------------------------------------------------- the verbs

def new_key() -> int:
    _not_under_the_suite("--new-key")
    if not update_sig.pinned_problem() or update_sig.PLACEHOLDER not in update_sig.pinned():
        raise Refused("update_key.py already pins a key. If its private half is "
                      "truly lost, put the placeholder line back in update_key.py by "
                      "hand first: every installed copy will then have to be "
                      "downloaded again from the website.")
    if _read_private() is not None:
        raise Refused(f"{_target()} already holds a key: a second one would strand "
                      f"every copy that pins the first")
    private, public = update_sig.new_pair()
    _write_private(private)
    if _read_private() != private:
        raise Refused("the key did not read back from Credential Manager the same")
    text = KEY_FILE.read_bytes().decode("utf-8")       # its line ends as they are
    if len(_PUBLIC_LINE.findall(text)) != 1:
        raise Refused("update_key.py does not have exactly one PUBLIC_KEY line")
    KEY_FILE.write_bytes(_PUBLIC_LINE.sub(f'PUBLIC_KEY = "{public}"', text)
                         .encode("utf-8"))
    del private
    print(f"the private key is in Credential Manager as {_target()}")
    print(f"the public key is in {KEY_FILE.name}: {public}")
    print("commit update_key.py; every copy built after that checks updates against it")
    return 0


def sign(tag: str) -> int:
    _not_under_the_suite("--sign")
    rel = _release(tag)
    if not rel.get("isDraft"):
        raise Refused(f"{tag} is already published: copies are reading its feed now; "
                      f"only a draft is signed")
    problem = update_sig.pinned_problem()
    if problem:
        raise Refused(f"update_key.py: {problem}")
    with tempfile.TemporaryDirectory() as d:
        # Every check first, read-only; the key is read only once they all
        # passed, and it signs the very bytes they checked.
        prov, data = _provenance(tag, rel, Path(d))
        _show(prov)
        private = _read_private()
        if private is None:
            raise Refused(f"no signing key in {_target()}: run --new-key first, once")
        if update_sig.public_of(private) != update_sig.pinned():
            raise Refused("the key in Credential Manager is not the one update_key.py "
                          "pins: copies would not accept this signature")
        sig = update_sig.sign(private, data)
        del private
        update_sig.verify(data, sig)
        out = Path(d) / "latest.json.sig"
        out.write_bytes(sig.encode("ascii"))
        _gh("release", "upload", tag, str(out), "--clobber")
    print(f"signed {tag}: latest.json.sig uploaded")
    return verify(tag)


def check(tag: str) -> int:
    """What --sign checks, and nothing signed: exit 0 when all of it holds."""
    rel = _release(tag)
    with tempfile.TemporaryDirectory() as d:
        prov, _ = _provenance(tag, rel, Path(d))
    _show(prov)
    print(f"{tag}: built by release.yml from main{' (still a draft)' if rel.get('isDraft') else ''};"
          f" nothing was signed")
    return 0


def verify(tag: str) -> int:
    rel = _release(tag)
    with tempfile.TemporaryDirectory() as d:
        try:
            prov, data = _provenance(tag, rel, Path(d))
        except Refused as e:
            print(f"{tag}: NOT what release.yml built from main: {e}")
            return 1
        sig = _download(tag, "latest.json.sig", Path(d), rel)
    _show(prov)
    try:
        update_sig.verify(data, sig)
    except update_sig.FeedSignatureError as e:
        print(f"{tag}: NOT signed for installed copies: {e}")
        return 1
    print(f"{tag}: latest.json is signed by the key update_key.py pins"
          f"{' (still a draft)' if rel.get('isDraft') else ''}")
    return 0


def check_pinned() -> int:
    problem = update_sig.pinned_problem()
    if problem:
        print(f"update_key.py: {problem}. Run dev/sign_release.py --new-key on the "
              f"owner's PC and commit update_key.py before building a release: a "
              f"copy built without a key can never install an update.")
        return 1
    print(f"update_key.py pins {update_sig.pinned()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--new-key", action="store_true")
    g.add_argument("--check", metavar="TAG")
    g.add_argument("--sign", metavar="TAG")
    g.add_argument("--verify", metavar="TAG")
    g.add_argument("--check-pinned", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(errors="replace")       # a commit subject in any script
    except (AttributeError, ValueError):
        pass
    try:
        if a.new_key:
            return new_key()
        if a.check:
            return check(a.check)
        if a.sign:
            return sign(a.sign)
        if a.verify:
            return verify(a.verify)
        return check_pinned()
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
