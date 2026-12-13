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
Source: "..\..\build_out\cache\MicrosoftEdgeWebview2Setup.exe"; Flags: dontcopy

[Icons]
Name: "{autoprograms}\ViceCitySaves"; Filename: "{app}\ViceCitySaves.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\ViceCitySaves"; Filename: "{app}\ViceCitySaves.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\ViceCitySaves.exe"; Description: "Open ViceCitySaves"; Flags: nowait postinstall skipifsilent

; No user-data deletion: uninstalling never removes saves, backups or settings
; from %LOCALAPPDATA%\ViceCitySaves.

[Code]
#include "legacy-host.iss"

function HasWebView2: Boolean;
var
  Version: String;
  Key: String;
begin
  Key := 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
  Result := (RegQueryStringValue(HKCU, Key, 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0')) or
            (RegQueryStringValue(HKLM32, Key, 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0')) or
            (RegQueryStringValue(HKLM64, Key, 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0'));
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ExitCode: Integer;
begin
  Result := '';
  UpgradingLegacyHost := IsLegacyInstall;
  if not HasWebView2 then begin
    WizardForm.StatusLabel.Caption := 'Setting up the ViceCitySaves app window...';
    ExtractTemporaryFile('MicrosoftEdgeWebview2Setup.exe');
    if not Exec(ExpandConstant('{tmp}\MicrosoftEdgeWebview2Setup.exe'), '/silent /install', '', SW_HIDE,
                ewWaitUntilTerminated, ExitCode) then
      Result := 'Windows could not start the app-window component setup. Please run setup again.'
    else if not HasWebView2 then
      Result := 'The app-window component could not be installed. Connect to the internet and run setup again. Your saves have not been changed.';
  end;
end;
