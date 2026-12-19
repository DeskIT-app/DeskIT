---
title: 10. FAQ
---

[עברית](../he/10-faq) · English

# 10. FAQ

**Windows says "protected your PC", or Defender flags the installer.**
Expected for a program not signed with a paid certificate: press **More info → Run anyway**.
Compare the SHA-256 on the release page with the file (right-click > Properties, or
`certutil -hashfile DeskIT-Setup-x.y.z.exe SHA256` in a terminal), check the VirusTotal link
on the release, and read the build attestation. If Defender quarantines the installer, restore
it from Windows Security > Protection history, then report the false positive on Microsoft's
submission form (linked from the release page) and to us with the false-positive template.
Comparable open-source dictation apps, signed ones included, get re-flagged on new releases.

**Smart App Control blocks it.**
Smart App Control allows only signed or Store apps. Use the [Store build](https://apps.microsoft.com/detail/9PCJJQV52NVZ), or
turn Smart App Control off — Windows lets you do that once.

**The model download is stuck or failed.**
Home shows the model's row with its button; a download resumes on the next start from where
it stopped. If it never finishes, **Settings > Dictation > Delete and re-download** removes the
partial folder — DeskIT never loads a partial model. A managed or filtered network may block
github.com; the **Network** place shows the refused host. This is the top issue of every
comparable app, which is why the download runs by itself in the background, says on Home how
far it is, and resumes.

**I have no NVIDIA card — does it work?**
Yes, on the processor, with a Hebrew model trained to hear a short sentence at its own length:
a 5-second sentence is text in about a second, a 20-second one in about three. Your voice never
leaves this PC: there is no cloud transcription, and a cloud key adds text features only
([chapter 5](05-cloud)). An NVIDIA card makes it faster; AMD and Intel GPUs are planned.

**The dot stays amber ("transcribing…") for a long time.**
See the previous answer: on a PC without an NVIDIA card, that is the normal speed. With an
NVIDIA card, **Settings > Dictation** says whether the card is doing the work.

**Do I need Ollama?**
No. Ollama is optional; without it the "On this computer" entries are hidden from the
provider menus and ask-the-screen offers three buttons (install Ollama / use my key / turn
this key off). If you install it, DeskIT finds it on `127.0.0.1:11434` and names a model
that fits your card.

**"Port busy", or the phone cannot connect.**
DeskIT uses port 8756 and falls through to the next free port; **Settings > Phone** shows the
one in use — paste the link again on the phone. Allow DeskIT through Windows Firewall on
Private networks (the prompt appears once).

**Nothing pastes into this one window.**
It is running as administrator; Windows blocks pasting from a normal program. The text is on
your clipboard: press Ctrl+V.

**The bar does not move / recordings are silence.**
Windows Settings > Privacy & security > Microphone > allow desktop apps; then check the
device under **Settings > General**. The wizard (`main.py --setup`) shows the bar again.

**Where are my keys, and can you see them?**
Control Panel > Credential Manager > Windows Credentials > `DeskIT/groq`, `DeskIT/gemini`.
DeskIT sends each as it is only to its provider (api.groq.com / generativelanguage.googleapis.com),
under your own account there. While your settings sync to your DeskIT account, a copy goes
there too, locked with a key only your own devices hold, so the server cannot read it;
[chapter 4](04-privacy) shows how to verify that yourself.

**What leaves my PC when everything is off?**
Never your voice. DeskIT needs an account, and while you are signed in one connection to the
account server stays open: with every cloud switch off, both syncs withdrawn and the update
check off, what passes is that something changed and which of your devices changed it, your
account's and each device's row (its name and versions), and, while a device asks to join,
its name and code — never a word you said. The **Network** place shows every request. Offline
mode, on **Settings > Privacy**, stops all of it, and dictation keeps working.

**Does the phone app send my voice through the internet?**
At home, no: phone → your PC over your own Wi-Fi, TLS to your PC's certificate. Away from home
it goes through your account, every piece locked with your account's own key, so the server
carries bytes it cannot open and your PC writes it down. Only the phone's cloud backup, when no
PC of yours answers, sends a recording to Groq or Gemini with your own key; you can turn it off
in the phone's Settings.

**How do I delete everything?**
[Chapter 8](08-your-data): the reset command, or uninstall and answer Yes to "Remove my data
too?", then remove the keys in Credential Manager.

**Can I move DeskIT to another PC?**
Sign in with the same account there: your settings, words and keys come with it (what you
said and the keys once another device of yours approves the new PC). Or copy
`%LOCALAPPDATA%\DeskIT` into the same place on the other PC; keys are never in the folder,
paste them again.

**Is it free? Is there a paid tier?**
Free and open source (Apache-2.0). The only things that can cost money are the providers'
paid tiers if you exceed their free limits under your own account.

**I found a security problem.**
`SECURITY.md`: e-mail the address there; 90-day disclosure window.
