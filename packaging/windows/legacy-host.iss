// The old Python GUI lived under the private bundle, never under the user's
// WebView2 profile. Detect it before setup replaces ViceCitySaves.exe.
var
  UpgradingLegacyHost: Boolean;

function IsLegacyInstall: Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\ViceCitySaves.exe')) and
            not FileExists(ExpandConstant('{app}\ViceCityEngine.exe')) and
            FileExists(ExpandConstant('{app}\app\VICECITYSAVES.json')) and
            FileExists(ExpandConstant('{app}\app\pywebview-6.2.1.dist-info\METADATA'));
end;

procedure RemoveLegacyFile(const RelativePath: String);
var
  Base, Filename, Dir: String;
  Info: TFindRec;
  IsLink: Boolean;
begin
  Base := ExpandConstant('{app}\app');
  Filename := Base + '\' + RelativePath;
  if not FileExists(Filename) then Exit;

  // Skip junctions and symlinks in an existing installation.
  Dir := Filename;
  while Length(Dir) >= Length(Base) do begin
    if not FindFirst(Dir, Info) then Exit;
    IsLink := (Info.Attributes and FILE_ATTRIBUTE_REPARSE_POINT) <> 0;
    FindClose(Info);
    if IsLink then Exit;
    Dir := ExtractFileDir(Dir);
  end;

  if not DeleteFile(Filename) then begin
    Log('Could not remove obsolete desktop component ' + Filename);
    Exit;
  end;
  Dir := ExtractFileDir(Filename);
  while Length(Dir) > Length(Base) do begin
    if not RemoveDir(Dir) then Exit;
    Dir := ExtractFileDir(Dir);
  end;
end;

procedure RemoveLegacyMetadata(const Package: String);
begin
  RemoveLegacyFile(Package + '\INSTALLER');
  RemoveLegacyFile(Package + '\METADATA');
  RemoveLegacyFile(Package + '\RECORD');
  RemoveLegacyFile(Package + '\WHEEL');
  RemoveLegacyFile(Package + '\REQUESTED');
  RemoveLegacyFile(Package + '\entry_points.txt');
  RemoveLegacyFile(Package + '\top_level.txt');
  RemoveLegacyFile(Package + '\licenses\LICENSE');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  // Wait for a successful install before retiring the 1.1.1 host. Only remove
  // named components and empty directories, leaving unrelated files alone.
  if (CurStep <> ssPostInstall) or not UpgradingLegacyHost then Exit;
  RemoveLegacyFile('pythonnet\runtime\Python.Runtime.dll');
  RemoveLegacyFile('clr_loader\ffi\dlls\amd64\ClrLoader.dll');
  RemoveLegacyFile('clr_loader\ffi\dlls\x86\ClrLoader.dll');
  RemoveLegacyFile('webview\py.typed');
  RemoveLegacyFile('webview\js\api.js');
  RemoveLegacyFile('webview\js\customize.js');
  RemoveLegacyFile('webview\js\finish.js');
  RemoveLegacyFile('webview\js\state.js');
  RemoveLegacyFile('webview\js\lib\dom_json.js');
  RemoveLegacyFile('webview\js\lib\polyfill.js');
  RemoveLegacyFile('webview\lib\Microsoft.Web.WebView2.Core.dll');
  RemoveLegacyFile('webview\lib\Microsoft.Web.WebView2.WinForms.dll');
  RemoveLegacyFile('webview\lib\WebBrowserInterop.x64.dll');
  RemoveLegacyFile('webview\lib\WebBrowserInterop.x86.dll');
  RemoveLegacyFile('webview\lib\pywebview-android.jar');
  RemoveLegacyFile('webview\lib\runtimes\win-arm64\native\WebView2Loader.dll');
  RemoveLegacyFile('webview\lib\runtimes\win-x64\native\WebView2Loader.dll');
  RemoveLegacyFile('webview\lib\runtimes\win-x86\native\WebView2Loader.dll');
  RemoveLegacyMetadata('bottle-0.13.5.dist-info');
  RemoveLegacyMetadata('clr_loader-0.2.10.dist-info');
  RemoveLegacyMetadata('proxy_tools-0.1.0.dist-info');
  RemoveLegacyMetadata('pythonnet-3.0.5.dist-info');
  RemoveLegacyMetadata('pywebview-6.2.1.dist-info');
  RemoveLegacyMetadata('typing_extensions-4.16.0.dist-info');
end;
