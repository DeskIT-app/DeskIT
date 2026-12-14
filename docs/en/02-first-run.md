---
title: 2. First run
---

[עברית](../he/02-first-run) · English

# 2. First run

**The tour.** When the wizard closes, a small card appears beside the dot in the corner
of the screen, with a beak pointing at it. Four cards, one sentence each: the dot and its
colours, the key (drawn, with the binding you chose), what a click on the dot opens, and
done. **הבא** (next) moves on, **דלג** (skip) closes it — and a skipped tour does not come
back by itself. To see it again: Settings > About > **Show the tour**. This page is the
long version of those four cards.

**The two-sentence version.** The first start opens a short wizard; only a few pages ask
you anything (which microphone, where screenshots and recordings go, the cloud keys and the
optional extras) and every other page is **Next**. It runs once; `main.py --setup` from the install folder runs
it again. Everything DeskIT needs downloads by itself, in the background, from the first
second — see [The downloads](#the-downloads).

![Welcome](../img/02-welcome.png)

## Welcome

Four sentences about what leaves this PC — your voice stays on this PC, unless you add it to a
problem report; signing in sends your account details and the sync sends your settings; learned
words, what you said and cloud keys sync locked, for your devices only; anything else of yours
leaves only when you turn it on yourself — and a link,
**How to check this yourself**, to [chapter 4](04-privacy). **Next**.

![Your account](../img/02-account.png)

## Your account

Two cards, one question each. There is no way past this page without an account.

**New to DeskIT?** — **Create an account**. A field for your name (what DeskIT calls you —
the account needs one, so **Continue with Google** wakes once you have typed it), what the
account is for (your learned words and settings follow you to any PC you sign in on), what is
stored (the id and e-mail of the Google account you pick, the name you type), and that only
your voice never leaves this PC: your learned words and settings are kept in your account, and
so are what you said and your cloud keys, locked with a key only your own devices hold (the last
page turns this off). **Continue with Google** opens the browser once; this
PC remembers you until you sign out, and the rest of the setup follows.

**Used DeskIT before?** — **I have an account**. **Sign in with Google** with the account you
used on the other PC, and that is all: your learned words, settings and what you said come
down and DeskIT opens by itself — no microphone, sentence, keys or extras pages; whatever this PC still lacks
downloads in the background. The microphone and the keys are the usual ones until you
change them in Settings. What you said and your cloud keys are locked with a key only your
own devices hold, so one more step: the page shows a ten-character code and waits; open the
desk on your other PC, or DeskIT on your phone, where the same code shows. Press **Approve**
there and **Same code** here, in either order. Everything locked then arrives here too. No
other device at hand? Type the recovery key DeskIT made for you
(Settings > Account > The lock, on any PC that is in). Or **Later**: DeskIT works meanwhile
with your words and settings, and the desk's Account card keeps the code.

Picked the wrong card? A link under each one leads to the other, and **Back** goes back to
the two cards, not to Welcome. Signed in as the wrong person? **Not you? Sign out** under the
signed-in card (or **Back**) signs this PC out — your other PCs stay signed in — and shows the
two cards again. Created an account with a Google account that already holds DeskIT settings?
The page says *Welcome back* and the button says **Open DeskIT**. Signed in with one that holds
nothing yet? It says so, and **Continue** runs the ordinary setup.

## Microphone

![Microphone](../img/02-microphone.png)

Every input device Windows knows, the one Windows calls the default already selected, and a
bar under the list. **Speak. The bar should move.** If it moves, everything downstream is a
detail.

If it does not move, the reason is almost always Windows' own microphone privacy switch, not a
fault: Windows lets desktop apps be blocked from the microphone and then hands them perfect
silence, without an error. The wizard reads that switch before the bar is even drawn and, when
it is off, says so and offers **Open the Windows setting** (Settings > Privacy & security >
Microphone > *Let desktop apps access your microphone*). Turn it on, come back, speak again.

Pick another row if you have more than one microphone. **Next** saves the choice.

## The downloads

There is no page for them. The moment the wizard opens, DeskIT starts downloading every part
this computer can use — the Hebrew model (1.6 GB), the Recording pack for the record and
camera keys (28 MB), and on an NVIDIA card its libraries (1.4 GB) and, on a larger card, the
English detector (1.6 GB) — in the background, once. The only sign is a slim bar at the top of
every page, **Downloading app parts**; it goes when everything has landed, and a click on the
words opens [the table of what each part is](01-install#downloads). Without a connection the
bar says so and DeskIT keeps trying by itself.

Whatever is still coming when you press **Start** goes on downloading in the app, and **Home**
says how far it is. A copy whose installer already downloaded everything shows no bar at all.

## Say one sentence

![Say one sentence](../img/02-say.png)

**Record 3 seconds**, speak, and read what came back — through the real backend, the same one
every later dictation uses. The line under it says how long the transcription took; on a PC
without an NVIDIA card that number is the speed to expect. The button waits while the model is
still downloading; **Next** goes on without it. Pressed before you tried anything, **Next** asks
once, on the page itself — *Are you sure you want to continue without trying the model?* —
with **Try it** (back to the page) and **Continue without trying** (straight on).

## Keys

![Keys](../img/02-keys.png)

The keyboard keys DeskIT listens to — hold, latch, punctuate, ask the screen, translate — as
they are now. These are hotkeys, not API keys; the cloud keys have a page of their own, two on. Change them
later on the dashboard's **Keys** place.

## Screenshots and recordings

![Screenshots and recordings](../img/02-screen.png)

The two screen keys, each with the folder its files go to ([chapter 7](07-screen)):

- **Take a screenshot** — Win+Shift+S, with **Use Win+Shift+S** under it: on, Windows' own
  Snipping Tool stops answering that shortcut while DeskIT runs; off, the key is Ctrl+F11.
  **Save every screenshot** — off: a screenshot goes to the clipboard, and to the folder only
  when you press Save on its card; on: every one is saved as well.
- **Record the screen** — Ctrl+F12, tap again to stop. A recording is always saved.

Under each, **Saved in** and the full path — Windows' own **Pictures\DeskIT** and
**Videos\DeskIT** unless you pick another with **Browse…**. They are ordinary folders: easy to
find, and they stay when DeskIT is uninstalled. Camera photos go with the screenshots. Every
change here is written the moment you make it; **Settings > General** changes the folders later.

## Cloud keys

![Cloud keys](../img/02-cloud.png)

Two cards, **Groq** and **Gemini**, one free key each (no credit card). Each card says what
its key unlocks and what you do without it:

- **Groq** fixes the words it misheard, puts in punctuation (Ctrl+F2) and translates what you
  select (F8). Without it, what you say is pasted exactly as heard and those two keys do
  nothing.
- **Gemini** translates what you select (F8) when Groq cannot answer. Without it, Groq
  translates alone; with neither key, F8 does nothing.

A card's switch is the consent to send text to the cloud, so the page says what you agree to
before you turn one on: the line above the cards says what leaves (what you dictate or
select, each pasted dictation again for the second reading, and Claude Code's last message
for its card — never your voice, always under your own key), and each card carries its
provider's own sentence about what it does with it ([chapter 5](05-cloud) quotes them whole).
The switch opens the key's field under it, with the way to a free key; while a card is on,
its *Without it* line gives the field its room. **Save key** checks the key with the
provider at once; a key that works is drawn as a row of dots with **Change key** beside it.
**Change key** opens an empty field with **Save** and **Cancel** — Cancel keeps the saved key,
and a new key the provider refuses gives the saved one back. **Next** waits while a card is on
without a working key. Skip both and the keys can be added later in **Settings > Privacy**;
the first time you press F8 or Ctrl+F2 without one, Home says which key to add and where.

## Optional extras

![Optional extras](../img/02-extras.png)

Three switches, each one thing that leaves this PC or changes Windows. They are drawn as they
stand and written only if you move them:

| switch | what it does |
|---|---|
| Keep this PC awake while DeskIT runs | On. Windows does not sleep while DeskIT runs; Settings > General turns it off. |
| Check for updates weekly | On. A few requests to GitHub once a week, no identifier. |
| Connect Claude Code | Off. Two hook lines in `~/.claude/settings.json`: when Claude Code finishes or asks, DeskIT shows a card and plays a cue. One copy of DeskIT at a time: if another copy on this PC is connected, the row says so and turning it on asks first — answer *Yes, connect this one* and the other is disconnected. |

## Ready

![Ready](../img/02-done.png)

The hotkey to hold, and three switches asked once:

- **Keep my words, settings and what I said in my account** — on. The words DeskIT
  learned from you, the settings you changed, the text of what you said and your cloud keys
  follow you to any PC you sign in on, so it hears you your way from the first sentence and
  the Said page is the same page there. What you said and the keys leave locked with a key
  only your own devices hold; the server cannot read them. Never your voice. To turn it off later:
  Settings > Account > **Withdraw** on *Syncing settings and words* and on *Syncing what
  you said* — each has its own row, so the history can go off alone; **Turn on** on the
  same row asks again. The row appears only when you signed in on the account page.
- **Start with Windows** — off. A Run entry for your user; that start opens no window, only
  the dot.
- **Dictate from your phone** — off ([chapter 6](06-phone)).

**Start** starts DeskIT and opens the desk. Whatever is still downloading goes on in the app,
and Home says how far it is.
