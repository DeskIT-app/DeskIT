# DeskIT

<div dir="rtl">

**הקלדה קולית בעברית בכל תוכנה ב־Windows, לא רק בתוך קלוד או ג'מיני. חינם.** ה־Win+H שעברית מעולם לא קיבלה.

מחזיקים מקש, מדברים, משחררים — הטקסט העברי מופיע אצל הסמן, בכל חלון. התמלול רץ על
המחשב שלך עם המודל העברי של ivrit.ai. הקול שלך נשאר במחשב הזה, אלא אם תוסיף אותו לדיווח על בעיה.
התחברות שולחת את פרטי החשבון שלך; הסנכרון שולח את ההגדרות שלך. מילים שנלמדו, מה שאמרת ומפתחות ענן מסונכרנים נעולים, למכשירים שלך בלבד. כל דבר אחר שלך יוצא רק כשאתה מפעיל אותו בעצמך. אפשר לראות כל בקשה. קוד פתוח, Apache-2.0.

## להתקין

- **[להוריד את המתקין](https://github.com/DeskIT-app/DeskIT/releases/latest/download/DeskIT-Setup.exe)** — `DeskIT-Setup.exe`, בערך 60 מגה־בייט
  ([דף הגרסה](https://github.com/DeskIT-app/DeskIT/releases/latest): ה־SHA-256, סריקת VirusTotal, ה־attestation). מותקן למשתמש שלך בלבד, בלי סיסמת מנהל.
- **[דרך Microsoft Store](https://apps.microsoft.com/detail/9PCJJQV52NVZ)** — אותה אפליקציה, חתומה על ידי מיקרוסופט, בלי אזהרה של חלונות; החנות מעדכנת אותה.

צריך חשבון גוגל כדי להיכנס: הוא שומר את המילים וההגדרות שלך בין המחשבים שלך.

חלונות 10 (1809 ומעלה) או 11, 64 ביט. בהפעלה הראשונה אשף קצר ומודל העברית יורד פעם אחת
(1.6 ג'יגה־בייט). כרטיס NVIDIA הופך את התמלול למיידי; בלעדיו זה עובד, לאט יותר.
חלונות עשוי להזהיר פעם אחת שהמתקין לא חתום — [למה, ומה לעשות](https://deskit-app.github.io/DeskIT/he/01-install);
[Code signing policy](CODE_SIGNING_POLICY.md).

## המדריך

**[התחלה מהירה](https://deskit-app.github.io/DeskIT/he/quickstart)** — חמישה צעדים. הגרסה
הארוכה: [המדריך המלא](https://deskit-app.github.io/DeskIT/) — התקנה, הפעלה ראשונה, הכתבה,
[פרטיות ואיך לבדוק בעצמך](https://deskit-app.github.io/DeskIT/he/04-privacy), תכונות ענן,
מקלדת הטלפון, צילומי מסך, הנתונים שלך, שאלות ותשובות.

## פרטיות

הקול שלך נשאר במחשב; התמלול אף פעם לא עובר לענן. דסק-איט צריך חשבון: ההתחברות שולחת את פרטי
החשבון שלך, וחיבור אחד לשרת החשבון נשאר פתוח כל עוד אתה מחובר. ההתחברות גם מדליקה את הסנכרון,
ואפשר לבטל אותו: ההגדרות ששינית עוברות כמו שהן, והמילים שנלמדו, מה שאמרת ומפתחות הענן שלך עוברים
נעולים במפתח שרק המכשירים שלך מחזיקים. תכונות ששולחות טקסט או תמונה של המסך לשירות בענן — תיקון
מילים, תרגום, מה־שכתוב־על־המסך — כבויות עד שתדליק אותן עם מפתח משלך, במתג או בכרטיס שאומרים מה
נשלח ולאן. המפתח שלך נשמר במנהל האישורים של חלונות ולא בשום קובץ; דסק-איט שולח אותו רק לספק שלו,
ועותק נעול לחשבון שלך כל עוד הסנכרון פועל. הרשימה המלאה של השרתים שהאפליקציה
בכלל מסוגלת לדבר איתם: [NETWORK.md](NETWORK.md). [מדיניות הפרטיות](https://deskit-app.github.io/DeskIT/privacy) ·
[תנאי השימוש](https://deskit-app.github.io/DeskIT/terms).

## משהו לא עובד?

**Ctrl+Alt+R** בכל מקום פותח תיבת דיווח קטנה; הדיווח נשמר במחשב הזה עם המסך, ההכתבה
האחרונה וההגדרות. כדי שנראה אותו:
[פותחים דיווח כאן](https://github.com/DeskIT-app/DeskIT/issues/new/choose) — הטופס מבקש את
בלוק האבחון (הגדרות, האפליקציה, "Copy diagnostics"), שאינו מכיל תמלולים ולא מפתחות ואפשר
לקרוא אותו לפני שמדביקים. בעיות אבטחה: [SECURITY.md](SECURITY.md).

</div>

---

**Hebrew voice typing in every Windows program, not only inside Claude or Gemini. Free.** The Win+H that Hebrew never got.

Hold a key, speak, release — the Hebrew text lands at your cursor in any window.
Transcription runs on your machine with ivrit.ai's Hebrew model. Your voice stays on this PC, unless you add it to a problem report.
Signing in sends your account details; the sync sends your settings. Learned words, what you said and cloud keys sync locked, for your devices only. Anything else of yours leaves only when you turn it on yourself. Every request can be seen. Open source, Apache-2.0.

## Install

- **[Download the installer](https://github.com/DeskIT-app/DeskIT/releases/latest/download/DeskIT-Setup.exe)** — `DeskIT-Setup.exe`, about 60 MB
  ([the release page](https://github.com/DeskIT-app/DeskIT/releases/latest): SHA-256, the VirusTotal scan, the attestation). Installs for your user only, no admin password.
- **[From the Microsoft Store](https://apps.microsoft.com/detail/9PCJJQV52NVZ)** — the same app, signed by Microsoft, so Windows shows no warning; the Store keeps it updated.

You need a Google account to sign in: it keeps your learned words and settings in step between your PCs.

Windows 10 (1809+) or 11, 64-bit. The first start is a short wizard, and meanwhile DeskIT
downloads the Hebrew model by itself, in the background (1.6 GB, once, from DeskIT's own release on
GitHub; on an NVIDIA card its libraries too, from PyPI). An NVIDIA card makes transcription
instant; without one a short sentence takes a second or two on a recent processor.
Windows may warn once that the installer is unsigned —
[why, and what to do](https://deskit-app.github.io/DeskIT/en/01-install); [Code signing policy](CODE_SIGNING_POLICY.md).

## The guide

**[Quick start](https://deskit-app.github.io/DeskIT/en/quickstart)** — five steps. The long
version: [the full guide](https://deskit-app.github.io/DeskIT/) — install, first run, dictating,
[privacy and how to check it yourself](https://deskit-app.github.io/DeskIT/en/04-privacy), cloud
features, the phone keyboard, screenshots, your data, FAQ.

## Privacy

Your voice stays on the PC; transcription never goes to the cloud. DeskIT needs an account:
signing in sends your account details, and one connection to the account server stays open
while you are signed in. Signing in also turns on the sync, which you can withdraw: your changed
settings travel as they are, and your learned words, what you said and your cloud keys travel
locked with a key only your own devices hold. Features that send text or a picture of the
screen to a cloud service — word repair, translation, what's-on-my-screen — stay off until you
turn them on with a key of your own, on a switch or a card that says what is sent where. Your key
lives in Windows Credential Manager, never in a file; DeskIT sends it only to its provider, and a
locked copy to your account while the sync is on. Every host the app is able to talk to at all:
[NETWORK.md](NETWORK.md). [Privacy policy](https://deskit-app.github.io/DeskIT/privacy) ·
[Terms](https://deskit-app.github.io/DeskIT/terms).

## Something wrong?

**Ctrl+Alt+R** anywhere opens a small report box; the report is saved on this PC with the
screen, the last dictation and your settings. For us to see it:
[open an issue](https://github.com/DeskIT-app/DeskIT/issues/new/choose) — the form asks for
the diagnostics block (Settings › The app › "Copy diagnostics"), which holds no transcripts
and no keys and can be read before pasting. Security: [SECURITY.md](SECURITY.md).

## For developers

The code is the product: a Python tree run by a stock python.org interpreter, no freezing,
every installed file listed in `MANIFEST.sha256` and reproducible from the tag. Start with
[AGENTS.md](AGENTS.md) (how the program is put together and the rules it keeps), then
[dev/README-dev.md](dev/README-dev.md) (the owner's working notes: every feature with its
measurements, the config reference, the dev checkout) and
[DISTRIBUTION_PLAN.md](DISTRIBUTION_PLAN.md) (how it ships, decisions D1–D36). Tests:
`python tests.py --no-screen`. Licence: [Apache-2.0](LICENSE); the name and mark:
[TRADEMARK.md](TRADEMARK.md); third-party notices ship in every install.
