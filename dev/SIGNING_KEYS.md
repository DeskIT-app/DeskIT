# DeskIT's two release keys: custody, loss, leak

A short, public plan (security audit 2026-12-05, finding U2). No secret is
in this file; where each key sits is said only as far as AGENTS.md rule 9
already says it.

| | The update-feed key | The keyboard keystore |
|---|---|---|
| What it signs | `latest.json` of every release (`latest.json.sig`) | the Android keyboard APK |
| Kind | ECDSA P-256, made by `dev\sign_release.py --new-key` | RSA 4096 PKCS#12, made by `dev\keyboard_key.py --new` |
| Who trusts it | every installed PC copy: the public half is pinned in `update_key.py` | every phone: Android takes an update only under the same key; `android\release-cert.sha256` pins it for the build |
| Private half | the owner's Credential Manager on his PC, nowhere else | the keystore outside every checkout + its passphrase in Credential Manager, and the GitHub repository secrets `ANDROID_KEYSTORE_B64` / `ANDROID_KEYSTORE_PASSWORD` (release.yml's `signing` job) |
| Backup tool | none today | `keyboard_key.py --backup FOLDER`, `--restore KEYSTORE PASSPHRASE_FILE` |

What a thief needs. The update key alone ships nothing: a copy installs only
an installer whose SHA-256 a signed feed names, from this repository's
releases, so the thief also needs write access to the GitHub releases. The
keyboard key alone reaches no phone either: a phone hears of a new keyboard
from a PC, which believes `apk_url` only from a signed feed. So the GitHub
account is the wall in front of both keys, and its credentials are part of
the custody (below).

## If the update key is LOST

What copies do: they keep working and keep looking. A new feed no longer
verifies, so the update row on Home and Settings says the update could not
be checked and offers the website (`updates.UNCHECKED_WORDS`, `update.site`);
nothing is downloaded or installed. The winget channel is not affected.

1. Put the placeholder line back in `update_key.py` by hand
   (`PUBLIC_KEY = "PLACEHOLDER"`): `--new-key` refuses while a real key is
   pinned, on purpose.
2. `python dev\sign_release.py --new-key` on the signing PC: a new pair, the
   private half in Credential Manager, `update_key.py` rewritten.
3. Commit `update_key.py` on a branch, PR, merge, tag `vX.Y.Z` on main.
   release.yml builds (`--check-pinned` passes again).
4. `python dev\sign_release.py --check vX.Y.Z`, then `--sign vX.Y.Z`, then
   publish the draft.
5. Every copy built before step 3 must be installed once more from the
   website (or winget). Say so in the release notes. That is the whole
   recovery: there is no way to reach those copies' pin from outside.

## If the update key LEAKS (or the PC that holds it is compromised)

1. Close the GitHub door first, because that is what the key needs:
   `gh auth logout` on every PC, revoke every personal access token and
   session at github.com > Settings, check collaborators, deploy keys,
   Actions secrets and the rulesets (`gh api repos/DeskIT-app/DeskIT/rulesets`).
   Immutable releases are on (2026-12-05), so a PUBLISHED release's assets
   cannot be swapped; a new tag and release can still be made by anyone with
   write.
2. Then make the leaked key useless, by the LOST path above: placeholder,
   `--new-key`, a release, every copy re-installed from the website. A copy
   that is never re-installed still trusts the leaked key, but only a GitHub
   writer can serve it anything.
3. A smoother rotation, with no re-install, needs a code change that is not
   made yet: `update_key.py` pinning a list and `update_sig.verify` taking
   any of it, and `sign_release.py` able to sign one release with the OLD
   key. Then: release N pins old + new and is signed with the old key
   (copies take it and now trust both); release N+1 pins only the new one
   and is signed with it; the old private half is deleted. Ask for it before
   it is needed: it only helps copies that installed release N.

## If the keyboard keystore is LOST

What phones do: the keyboard they have keeps working; no update can reach
them, because Android refuses an APK under another key.

1. Restore it, from either backup:
   `python dev\keyboard_key.py --restore KEYSTORE PASSPHRASE_FILE`, then
   `--check` (it opens, it is the pinned key, the secrets exist), and
   `--secrets` if GitHub lost them.
2. Only with no backup at all: remove `android\release-cert.sha256` and the
   two repository secrets by hand, run `python dev\keyboard_key.py --new`,
   commit the new pin, release. Every phone must uninstall the keyboard and
   install the new one (a new app identity to Android), and sign in again.

## If the keyboard keystore LEAKS

It lives in two places (the owner's PC and GitHub's repository secrets), so
a leak can come from either. Rotate the GitHub credentials as in the update
key's step 1, and check every workflow that can read secrets. A new key
strands every phone (LOST, step 2); Android 9 and later can instead follow a
signed key-rotation lineage (APK Signature Scheme v3, `apksigner rotate`),
which this repository has no tooling for yet; phones on Android 8 (minSdk 26)
would still need the re-install. Decide between the two before releasing.

## Custody: the owner's choices

1. **A copy of the update key off this PC.** Today there is none, and
   `sign_release.py` has no `--backup` / `--restore` (keyboard_key.py has
   both): one dead disk is the LOST path for every copy. A backup verb that
   mirrors keyboard_key.py's (the key and its wrapping passphrase kept
   apart, for example a USB stick in a drawer and a password manager) is
   a small change to ask for.
2. **A second PC that can sign**, restored from that backup: a release does
   not wait for one machine.
3. **The key off the everyday account.** Any process running as the owner's
   Windows user can read a generic credential without a prompt. Stronger:
   a non-exportable key in the TPM (Microsoft Platform Crypto Provider) or a
   hardware token, used with a Windows Hello prompt, or a separate offline
   Windows account or machine for signing. A non-exportable key has no
   backup, so pair it with the list pin of the LEAK section, step 3.
4. **Keep the GitHub write token away from the signing step.** The signing
   PC holds a gh login that can upload release assets. Log gh out after a
   release, or give it a fine-grained token for this repository only,
   `contents: write`, expiring in days.
5. **Before every `--sign`**, read what it prints: the tag, the commit and
   its subject on main, both SHA-256 and the attestation's run. Since
   2026-12-05 it refuses anything release.yml did not build from main, so
   what is left to judge is whether that commit is one you meant to ship.
