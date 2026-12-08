; Chillout Playtest Tracker - Windows installer (Inno Setup 6)
; Build: 1) PyInstaller launcher -> build\app\Chillout Playtest Tracker.exe   2) ISCC.exe installer\setup.iss -> Chillout Playtest Track\Chillout Playtest Tracker Setup.exe
; Installs per user (no admin prompt): Start menu entry, optional desktop shortcut, uninstaller.

#define AppName "Chillout Playtest Tracker"
#define AppVersion "1.1.0"
#define AppExe "Chillout Playtest Tracker.exe"

[Setup]
AppId={{FCB97239-9900-4AC9-B6E9-38BFED96D159}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName}
AppPublisher=Chillout Studio
AppPublisherURL=https://anbuh3084.github.io/playtest-tracker/
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=..\Chillout Playtest Track
OutputBaseFilename={#AppName} Setup
SetupIconFile=..\src\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
WizardStyle=modern dark
WizardImageFile=wizard_big.bmp
WizardSmallImageFile=wizard_small.bmp
Compression=lzma2
SolidCompression=yes
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"
Name: "startup"; Description: "Open the tracker when Windows starts"; GroupDescription: "Reminders:"
Name: "reminder"; Description: "Show what's done and not done every day at 5 PM"; GroupDescription: "Reminders:"

[Files]
Source: "..\build\app\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: startup

[Run]
Filename: "{app}\{#AppExe}"; Parameters: "--install-reminder"; Tasks: reminder; Flags: runhidden waituntilterminated
Filename: "{app}\{#AppExe}"; Parameters: "--remove-reminder"; Tasks: not reminder; Flags: runhidden waituntilterminated
Filename: "{app}\{#AppExe}"; Description: "Open {#AppName} now"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{app}\{#AppExe}"; Parameters: "--remove-reminder"; RunOnceId: "RemoveReminder"; Flags: runhidden waituntilterminated
