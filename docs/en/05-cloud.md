---
title: 5. Cloud features
---

[עברית](../he/05-cloud) · English

# 5. Cloud features

**The two-sentence version.** Everything works without the cloud; the cloud features are
extras that run under *your own* free key from Groq or Google, and nothing is sent until you
turn them on yourself: with a provider's switch on the setup's **Cloud keys** page, which says
beside it what leaves and what the provider says, or with **Turn on** on **Settings > Privacy**,
which shows the consent card first. A key press never turns one on.

## What each feature sends

| feature | what leaves this PC | to whom |
|---|---|---|
| Fix misheard words (the repair pass) | nothing: it is off unless you turn it on (**Settings > Dictation**, *Fix misheard words with a model*). On, the text of what you just said and up to 60 learned word pairs that appear in it | Groq, under your Groq key (or Google under your Gemini key) |
| Punctuation, translation, lookup | the text or the selection | the same |
| The second reading's cloud pass | every pasted dictation once more, in the background (the second reading is on by default) | the same |
| The "Claude finished" card, if you connected Claude Code | the head and the tail of the message Claude Code finished with (up to 5,000 characters), so the card can say it in one sentence; never stored | Groq only |
| Ask the screen | a JPEG of the region you selected (long side at most 1344 px), your question, earlier questions and answers in the same card | Groq or Google, under your key |
| Weekly update check (on by default) | nothing about you: a few requests a week to api.github.com, github.com and its download host | GitHub |

Your voice never leaves this PC: no feature here sends a recording, and nothing on the PC
transcribes in the cloud.

Each of these but the update check is a **gate** on
**Settings > Privacy > WHAT MAY LEAVE THIS PC**. A gate opens only by your own press — the setup's switch, or **Turn on** and its consent
card — never from the settings file, and closes at once from the same tab. The card carries the
provider's own sentence about your data, and your yes is recorded with the version of those
words; when they change, Home asks you again.

![The consent card for text](../img/05-consent-cloud-text.png)

## Getting a free key

**Groq first.** One Groq key unlocks the repair pass, punctuation, lookup and translation (it
goes first for translation). Create it at
[console.groq.com](https://console.groq.com) (free tier, no credit card).

**Gemini** for translation (with both keys Groq goes first, and Gemini answers when Groq
cannot) and ask-the-screen, at
[aistudio.google.com/apikey](https://aistudio.google.com/apikey) (free, no credit card).

The wizard asks for both on its **Cloud keys** page ([chapter 2](02-first-run)). Afterwards:
**Settings > Privacy > YOUR CLOUD KEYS**. Paste the key into the masked field and press
**Save key**: the key is stored and checked with the provider at once. A key that works is
shown as a row of dots — never the key itself — with **Change key** beside it; Change opens an
empty field with **Save** and **Cancel**, Cancel keeps the saved key, and a new key the
provider refuses gives the saved one back. **Remove** deletes it. The sentence under each
field:

> This key is stored in Windows Credential Manager on this PC (Control Panel > Credential Manager > Windows Credentials > DeskIT/groq). DeskIT sends it as it is only to api.groq.com. While your settings sync to your account, a copy goes to your account too, locked with a key only your own devices hold. It is never written to a file, a log or a report — see Settings > Privacy > EVERY CONNECTION for every request.

[Chapter 4](04-privacy) shows how to check that sentence yourself in two minutes.

![The YOUR CLOUD KEYS block](../img/05-your-cloud-keys.png)

## The providers' own words

The consent card quotes them, and so does this page, because a paraphrase is a promise DeskIT
cannot keep on someone else's behalf:

- **Groq** (Services Agreement, 2026-06-22): Groq is "not permitted to use Inputs or Outputs
  for training"; nothing is retained by default, abuse-monitoring logs up to 30 days unless
  you enable Zero Data Retention in the Groq console; 18 and over.
- **Google, Gemini API free tier** (terms, 2026-04-28): your content is used "to provide,
  improve, and develop Google products"; "human reviewers may read, annotate, and process
  your API input and output"; "Do not submit sensitive, confidential, or personal information
  to the Unpaid Services"; the free tier is not offered in the EEA, the UK and Switzerland;
  18 and over.

DeskIT does not geolocate: whether you are in one of those places is yours to observe.

## Limits and the meter

The free tiers have daily limits (Groq: thousands of requests a day; Gemini: fewer). When a
provider refuses, the feature falls back to the local path or says so; nothing is queued for
later. What you can be charged for: only a paid plan you opened yourself with the provider.
DeskIT has no paid tier and no account with the providers.

## Turning it off

**Settings > Privacy**, the gate's button: off is immediate and tears the connection down.
**Offline mode**, on the same tab, refuses every host except this computer's own
(`127.0.0.1`: Ollama, the phone, the hook) whatever the gates say; dictation keeps working.
