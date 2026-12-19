# runFullTrust — the text for Partner Center

Entered once in Partner Center, in the submission's "Submission options"
box for restricted capabilities (DISTRIBUTION_PLAN.md 10.7). Kept here so
the words the reviewer read are in the repository beside the manifest
that declares the capability.

Two versions. The box takes 500 characters at most and Partner Center
asks again with every new package, so the SHORT one is what goes in; the
long one is the full answer, for a reviewer who asks.
`test_the_store_justification_fits_partner_centers_box` counts it.

## Short (paste this)

DeskIT is push-to-talk dictation. It needs full trust for: a global keyboard hook, so the user's key records in any app, and a simulated Ctrl+V that pastes the text; screen capture, only when the user presses its key; a local listener for the user's own phone keyboard and for notifications; Windows Credential Manager, for the user's own API keys. Speech is transcribed on the PC. Every connection is listed in NETWORK.md and shown in the app. Source: https://github.com/DeskIT-app/DeskIT

## Long

DeskIT is a push-to-talk dictation tool for Windows. It needs full trust
for things a sandboxed app cannot do:

1. A global low-level keyboard hook, so the key the user chose starts and
   stops recording in any application, and simulated key input (the
   clipboard and Ctrl+V) to put the text where the cursor is.
2. Reading the pixels of the screen for the optional screenshot,
   screen-recording and ask-the-screen keys — only when the user presses
   the key for it.
3. A listener on the PC so the optional Android keyboard can send speech
   over the user's own network, and so Claude Code's hook can post a
   notification to the running app over loopback.
4. Windows Credential Manager, where the user's own API keys are kept.

Speech is transcribed on the device, and the user's voice stays there.
The app needs a DeskIT account: signing in sends account details to
DeskIT's account server, and the account's sync (one switch, on by
default) sends the user's changed settings and, sealed under a key only
the user's own devices hold, learned words, dictated text and cloud
keys. On its own the app downloads the speech model (DeskIT's release on
GitHub) and its libraries (PyPI) on the first start, and looks for a new version on
GitHub once a week (on by default, shown in the setup). Anything else
needs a consent switch that names the recipient, and every connection
the app can make is listed in NETWORK.md and shown in the app's Network
window.

Privacy policy: https://deskit-app.github.io/DeskIT/privacy
Source code: https://github.com/DeskIT-app/DeskIT
