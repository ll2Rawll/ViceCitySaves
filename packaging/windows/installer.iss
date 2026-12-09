#ifndef AppVersion
  #error AppVersion must match VICECITYSAVES.json
#endif

[Setup]
AppId={{C9D4CBE3-1CC5-4EC1-8BBE-5CD78CFC59B6}
AppName=ViceCitySaves
AppVersion={#AppVersion}
AppPublisher=ViceCitySaves contributors
AppPublisherURL=https://github.com/ll2Rawll/ViceCitySaves
AppSupportURL=https://github.com/ll2Rawll/ViceCitySaves/issues
AppUpdatesURL=https://github.com/ll2Rawll/ViceCitySaves/releases/latest
DefaultDirName={localappdata}\Programs\ViceCitySaves
DefaultGroupName=ViceCitySaves
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\..\build_out\release
OutputBaseFilename=ViceCitySaves-{#AppVersion}-windows-x64-setup
SetupIconFile=..\..\assets\vicecitysaves.ico
UninstallDisplayIcon={app}\ViceCitySaves.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableWelcomePage=yes
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
CloseApplications=yes
RestartApplications=no
AppMutex=Local\ViceCitySaves-Desktop

[Files]
Source: "..\..\build_out\dist\ViceCitySaves\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\ViceCitySaves"; Filename: "{app}\ViceCitySaves.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\ViceCitySaves"; Filename: "{app}\ViceCitySaves.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\ViceCitySaves.exe"; Description: "Open ViceCitySaves"; Flags: nowait postinstall skipifsilent

; No user-data deletion: uninstalling never removes saves, backups or settings
; from %LOCALAPPDATA%\ViceCitySaves.
