; DeskIT — the per-user installer (DISTRIBUTION_PLAN.md 10.4, D20, D21).
;
; Compiled by the build (release.yml step 10) and by packaging\build_local.ps1:
;     ISCC.exe packaging\DeskIT.iss /DVersion=1.2.0 /DVersionInfo=1.2.0.0 /DStage=stage /DOutDir=dist
; Stage is the tree steps 1-7 assembled: python\, app\, MANIFEST.sha256.
;
; What it buys, in the order a person meets it: no UAC prompt ever
; (per-user, under %LOCALAPPDATA%\Programs\DeskIT), Hebrew or English from
; the Windows UI language with no dialog when one of them matches, one
; Start-menu shortcut with the AppUserModelID the app expects, the app
; launched straight after so the first-run wizard follows, upgrades in
; place through Restart Manager, a downgrade refused by name, and an
; uninstaller that asks once whether the person's data goes too.
;
; It downloads NOTHING (since 2026-10-03). From 2026-09-19 it had a
; Downloads page of its own — the Hebrew model, NVIDIA's libraries, the
; English detector and the Recording pack, ticked — and the Store copy,
; whose MSIX cannot download at install, had a wizard page with a
; Download button instead. The owner asked for the same thing on every
; copy: the first-run wizard downloads every part this PC can use by
; itself, in the background, with a slim bar at its top (downloads.py).
; /NODOWNLOAD is still accepted (store.yml passes it) and means nothing.

#ifndef Version
  #error Pass /DVersion=x.y.z (the VERSION file)
#endif
#ifndef VersionInfo
  #define VersionInfo Version + ".0"
#endif
#ifndef Stage
  #define Stage "stage"
#endif
#ifndef OutDir
  #define OutDir "dist"
#endif

[Setup]
; Fixed forever: Inno's upgrade-in-place key. A new version with the same
; AppId replaces the files in the same folder and keeps one Apps entry.
AppId={{9DE44D29-7270-4406-B00A-E6517B5629CE}
AppName=DeskIT
AppVersion={#Version}
VersionInfoVersion={#VersionInfo}
VersionInfoProductName=DeskIT
; the binary fields must be numbers (1.0.9.1 for 1.0.9-beta.1: Inno refused
; "1.0.9-beta.1" here on the first beta, 2026-11-30); the text field says it
VersionInfoProductVersion={#VersionInfo}
VersionInfoProductTextVersion={#Version}
AppPublisher=DeskIT
AppPublisherURL=https://github.com/DeskIT-app/DeskIT
AppSupportURL=https://github.com/DeskIT-app/DeskIT
AppUpdatesURL=https://github.com/DeskIT-app/DeskIT/releases
DefaultDirName={localappdata}\Programs\DeskIT
DisableDirPage=yes
UsePreviousAppDir=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
CloseApplications=yes
RestartApplications=yes
CloseApplicationsFilter=*.exe,*.dll,*.pyd
SetupLogging=yes
Compression=lzma2/ultra64
SolidCompression=yes
ShowLanguageDialog=auto
; Every relative path here — the stage, the icon, the output folder —
; is read from the repository root, where both builds run and where
; /DStage and /DOutDir point; the compiler's own base is the script's
; folder (dry run #4 looked for packaging\stage).
SourceDir=..
OutputDir={#OutDir}
OutputBaseFilename=DeskIT-Setup-{#Version}
SetupIconFile={#Stage}\app\icon.ico
UninstallDisplayIcon={app}\app\icon.ico
UninstallDisplayName=DeskIT
AppVerName=DeskIT {#Version}
; B+, the app's look (2026-10-24): Inno's own dark style on the desk's
; night, the desk's sky behind every page (WizardBackImageFile, new in
; Inno 6.7 — the build's runner has 6.7.1), no bevels. The pictures are
; drawn at build time by dev\make_wizard_images.py (never committed); Inno
; picks the size that fits the DPI. The side picture is the mark and the
; name on a clear PNG, so the sky runs on behind it without a seam.
; The Welcome page carries the three privacy sentences and, with the
; Ready page gone, its button is already Install: Welcome > Installing
; > Finished, two clicks.
#if Ver < EncodeVer(6, 7, 0)
  #error The look needs Inno Setup 6.7 or newer (WizardBackImageFile)
#endif
WizardStyle=modern dark hidebevels
WizardBackColor=#0b0d19
WizardBackImageFile=packaging\wizard\back-432.png,packaging\wizard\back-576.png,packaging\wizard\back-720.png,packaging\wizard\back-864.png,packaging\wizard\back-922.png,packaging\wizard\back-1066.png,packaging\wizard\back-1148.png
WizardImageFile=packaging\wizard\side-314.png,packaging\wizard\side-386.png,packaging\wizard\side-459.png,packaging\wizard\side-556.png,packaging\wizard\side-604.png
WizardSmallImageFile=packaging\wizard\small-55.png,packaging\wizard\small-64.png,packaging\wizard\small-83.png,packaging\wizard\small-92.png,packaging\wizard\small-110.png,packaging\wizard\small-119.png,packaging\wizard\small-138.png
DisableWelcomePage=no
DisableReadyPage=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "hebrew"; MessagesFile: "compiler:Languages\Hebrew.isl"

[Messages]
english.SetupWindowTitle=%1
english.WelcomeLabel1=Welcome to DeskIT
english.WelcomeLabel2=Hebrew dictation that stays on this PC.%n%nDeskIT installs for your user only, without an administrator password. On the first start a short wizard sets up the microphone and the key, while DeskIT downloads the Hebrew model (1.6 GB, once) in the background.%n%nYour voice stays on this PC, unless you add it to a problem report. Signing in sends your account details; the sync sends your settings. Learned words, what you said and cloud keys sync locked, for your devices only. Anything else of yours leaves only when you turn it on yourself.
english.ButtonNext=&Install
english.ClickNext=Click Install to continue, or Cancel to exit.
english.FinishedHeadingLabel=DeskIT is installed
english.FinishedLabel=Start it now: the first-run wizard takes about a minute.
english.ClickFinish=Click Finish to exit Setup.
hebrew.SetupWindowTitle=%1
hebrew.WelcomeLabel1=ברוכים הבאים ל־DeskIT
hebrew.WelcomeLabel2=הכתבה בעברית שנשארת במחשב הזה.%n%nDeskIT מותקן למשתמש שלך בלבד, בלי סיסמת מנהל. בהפעלה הראשונה אשף קצר מגדיר את המיקרופון ואת המקש, ובינתיים DeskIT מוריד ברקע את המודל העברי (1.6 ג'יגה־בייט, פעם אחת).%n%nהקול שלך נשאר במחשב הזה, אלא אם תוסיף אותו לדיווח על בעיה. התחברות שולחת את פרטי החשבון שלך; הסנכרון שולח את ההגדרות שלך. מילים שנלמדו, מה שאמרת ומפתחות ענן מסונכרנים נעולים, למכשירים שלך בלבד. כל דבר אחר שלך יוצא רק כשאתה מפעיל אותו בעצמך.
hebrew.ButtonNext=&התקנה
hebrew.ClickNext=לחץ על 'התקנה' כדי להמשיך, או על 'ביטול' כדי לצאת.
hebrew.FinishedHeadingLabel=DeskIT מותקן
hebrew.FinishedLabel=אפשר להפעיל עכשיו: אשף ההפעלה הראשונה לוקח כדקה.
hebrew.ClickFinish=לחץ על סיום כדי לצאת מההתקנה.

[CustomMessages]
english.LaunchNow=Start DeskIT now
english.DeleteDataQuestion=Also delete your settings, history and downloaded models?%n%nKeep them if you plan to install DeskIT again.
english.KeepData=&Keep
english.DeleteData=&Delete
english.Downgrade=DeskIT %1 is already installed; this installer is version %2.%n%nTo go back to an older version, uninstall DeskIT first, then run the older installer (its link is in the release notes).
hebrew.LaunchNow=להפעיל את DeskIT עכשיו
hebrew.DeleteDataQuestion=למחוק גם את ההגדרות, ההיסטוריה והמודלים שהורדו?%n%nאם בכוונתך להתקין את DeskIT שוב, עדיף להשאיר אותם.
hebrew.KeepData=&להשאיר
hebrew.DeleteData=&למחוק
hebrew.Downgrade=DeskIT %1 כבר מותקן; קובץ ההתקנה הזה הוא גרסה %2.%n%nכדי לחזור לגרסה ישנה יותר, הסר את DeskIT ואז הפעל את קובץ ההתקנה הישן (הקישור נמצא בהערות הגרסה).

; One DeskIT per PC: the Store copy is asked about before anything is
; installed (its words, its kernel32 call and OneCopyOk are in there).
#include "one_copy.iss"

[Files]
; Everything the build staged: python\, app\, MANIFEST.sha256. ignoreversion
; because .py files carry no version resource and must always be replaced.
Source: "{#Stage}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[InstallDelete]
; A file the new tree no longer has must not survive an upgrade: Inno
; replaces files, it does not remove the ones that went away. app\ is
; the product's source and is rebuilt whole. python\ is left as it is
; for now: chapter 6's packs will add wheels there that an upgrade must
; keep, and the rule for the base's own dist-info records comes with them.
Type: filesandordirs; Name: "{app}\app"

[Icons]
; The Start-menu entry and a desktop icon, both with the AppUserModelID
; the app sets on its own windows (D5), so the taskbar shows DeskIT rather
; than pythonw. The desktop icon since 1.1.1: the owner closed the 1.1.0
; install and could not find it again (2026-09-19) — the Start menu alone
; is not where people look. No Startup-folder entry: "Start with Windows"
; is the app's own switch. The desktop icon is made once: Inno deletes and
; recreates every icon on an upgrade, and Explorer then drops the new file
; on its next free cell — the owner's first update (1.0.1 -> 1.0.2,
; 2026-09-21) moved DeskIT from beside its siblings to the far column. A
; shortcut that is there is left where it is (it points at {app}, which
; never moves), one the person deleted stays deleted, and the uninstaller
; takes it (the UninstallDelete entry) whether or not this run made it.
Name: "{userprograms}\DeskIT"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\deskit.pyw"""; WorkingDir: "{app}"; IconFilename: "{app}\app\icon.ico"; AppUserModelID: "DeskIT.App"
Name: "{userdesktop}\DeskIT"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\deskit.pyw"""; WorkingDir: "{app}"; IconFilename: "{app}\app\icon.ico"; AppUserModelID: "DeskIT.App"; Check: not FileExists(ExpandConstant('{userdesktop}\DeskIT.lnk'))

[Run]
; The first-run wizard follows the install. /NOLAUNCH (winget, the smoke
; test) leaves the box out; a silent install never launches — except the
; app's own update (it passes /RELAUNCH=1): the app has already
; left through its own quit path before Setup starts, so Restart Manager
; has nothing of it to restart, and the owner's first update ended with
; nothing on the screen (2026-09-21). That entry opens it again when the
; files are in place; the first start after says "Updated to DeskIT x".
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\deskit.pyw"""; WorkingDir: "{app}"; Description: "{cm:LaunchNow}"; Flags: postinstall nowait skipifsilent; Check: not NoLaunch
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\app\deskit.pyw"""; WorkingDir: "{app}"; Flags: nowait; Check: Relaunch

[UninstallDelete]
; The whole folder: CHANNEL, __pycache__ and pack-installed wheels were
; not in [Files] and would otherwise stay behind.
Type: filesandordirs; Name: "{app}"
; The desktop icon an upgrade did not make (its Icons entry is skipped
; when it exists) is not in this install's own uninstall log; it goes
; with the rest.
Type: files; Name: "{userdesktop}\DeskIT.lnk"

[Code]
const
  RunKey = 'Software\Microsoft\Windows\CurrentVersion\Run';
  RunValue = 'DeskIT';

function NoLaunch: Boolean;
begin
  Result := ExpandConstant('{param:NOLAUNCH|no}') <> 'no';
end;

{ /RELAUNCH=1: the app's own update asks to be opened again at the end
  (see [Run]); nobody else passes it. }
function Relaunch: Boolean;
begin
  Result := ExpandConstant('{param:RELAUNCH|no}') <> 'no';
end;

{ The channel this copy came through: github (default), winget (the manifest
  passes /CHANNEL=winget), store (the MSIX build writes its own). The app
  reads CHANNEL beside its tree at start; a missing or unknown word reads
  as github. (No brace inside a brace comment: the first close brace ends
  it — dry run #5.) }
function ChannelWord: String;
begin
  Result := Lowercase(ExpandConstant('{param:CHANNEL|github}'));
  if (Result <> 'github') and (Result <> 'winget') and (Result <> 'store') then
    Result := 'github';
end;

{ MAJOR.MINOR.PATCH as one comparable number; a -beta.N suffix is ignored,
  so a beta of the same numbers neither upgrades nor downgrades a release. }
function VersionNumber(S: String): Integer;
var
  Parts: TArrayOfString;
  I, Dash: Integer;
  Core, Piece: String;
begin
  Result := 0;
  Dash := Pos('-', S);
  if Dash > 0 then Core := Copy(S, 1, Dash - 1) else Core := S;
  Piece := '';
  SetArrayLength(Parts, 0);
  for I := 1 to Length(Core) do
  begin
    if Core[I] = '.' then
    begin
      SetArrayLength(Parts, GetArrayLength(Parts) + 1);
      Parts[GetArrayLength(Parts) - 1] := Piece;
      Piece := '';
    end
    else
      Piece := Piece + Core[I];
  end;
  SetArrayLength(Parts, GetArrayLength(Parts) + 1);
  Parts[GetArrayLength(Parts) - 1] := Piece;
  if GetArrayLength(Parts) >= 3 then
    Result := StrToIntDef(Parts[0], 0) * 1000000 + StrToIntDef(Parts[1], 0) * 1000 + StrToIntDef(Parts[2], 0);
end;

function InstalledVersion: String;
var
  Key: String;
begin
  Result := '';
  Key := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\' + ExpandConstant('{#SetupSetting("AppId")}') + '_is1';
  if not RegQueryStringValue(HKCU, Key, 'DisplayVersion', Result) then
    Result := '';
end;

{ The Store copy first (one_copy.iss: one DeskIT per PC), then a
  downgrade is refused by name (D21: rollback is uninstall, then the
  older installer, whose link the release notes carry). }
function InitializeSetup: Boolean;
var
  Have: String;
begin
  Result := True;
  Have := InstalledVersion;
  if not OneCopyOk(Have <> '') then
  begin
    Result := False;
    Exit;
  end;
  if (Have <> '') and (VersionNumber(Have) > VersionNumber('{#Version}')) then
  begin
    SuppressibleMsgBox(FmtMessage(CustomMessage('Downgrade'), [Have, '{#Version}']), mbError, MB_OK, IDOK);
    Result := False;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    SaveStringToFile(ExpandConstant('{app}\CHANNEL'), ChannelWord(), False);
  end;
end;

{ One question, Keep by default (and the only answer a silent uninstall
  gives): Delete runs the app's own whole-PC delete (--everything: the
  keys, the Run value, the hook lines, the folder with the models - plan
  D9; the plain --reset-data kept the settings, the keys and the models
  until 2026-09-20). Either way the Run value goes - a stale autostart
  pointing at nothing is the bug people report. }
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Answer, ResultCode: Integer;
  Py, Entry: String;
begin
  if CurUninstallStep <> usUninstall then
    Exit;
  RegDeleteValue(HKCU, RunKey, RunValue);
  { the button labels stay on the call's line: a line that begins with
    "[" is a section tag to the compiler, even inside [Code] (dry run #3) }
  Answer := SuppressibleTaskDialogMsgBox('', CustomMessage('DeleteDataQuestion'), mbConfirmation, MB_YESNO, [
    CustomMessage('DeleteData'), CustomMessage('KeepData')], IDNO, IDNO);
  if Answer = IDYES then
  begin
    Py := ExpandConstant('{app}\python\pythonw.exe');
    Entry := ExpandConstant('{app}\app\deskit.pyw');
    Exec(Py, '"' + Entry + '" --reset-data --yes --everything', ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, ResultCode);
  end;
end;
