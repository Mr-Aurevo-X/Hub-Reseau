[UninstallDelete]
Type: filesandordirs; Name: "{app}\WebView2"

[Code]
// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (C) 2026 Mr-Aurevo-X
//
// Included by app.iss (installer.json "customIss").
// The hub runs as administrator, so it is installed only in Program Files, which
// programs without admin rights cannot change. Versions up to 2.0.6 let the user pick
// another folder. Such an install is removed first: by its own uninstaller when it is
// also under Program Files, otherwise the user is asked to uninstall it, because its
// uninstaller sits in a folder anyone can change and must not run as administrator.
// The settings in %LOCALAPPDATA%\Mr-Aurevo-X are never touched.

#define CustomPrepare

function HubReseauUninstKey(): String;
begin
  Result := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\' + '{' + '{#AppGuid}' + '}_is1';
end;

function HubReseau_PreviousInstall(var UninstallExe: String): String;
var
  Dir, Cmd: String;
begin
  Result := '';
  UninstallExe := '';
  if not RegQueryStringValue(HKLM64, HubReseauUninstKey, 'Inno Setup: App Path', Dir) then
    if not RegQueryStringValue(HKLM32, HubReseauUninstKey, 'Inno Setup: App Path', Dir) then
      if not RegQueryStringValue(HKCU, HubReseauUninstKey, 'Inno Setup: App Path', Dir) then
        Exit;
  if RegQueryStringValue(HKLM64, HubReseauUninstKey, 'UninstallString', Cmd) or
     RegQueryStringValue(HKLM32, HubReseauUninstKey, 'UninstallString', Cmd) or
     RegQueryStringValue(HKCU, HubReseauUninstKey, 'UninstallString', Cmd) then
    UninstallExe := RemoveQuotes(Cmd);
  Result := RemoveBackslashUnlessRoot(Dir);
end;

function HubReseau_IsUnder(const Path, Parent: String): Boolean;
var
  P, R: String;
begin
  P := Lowercase(AddBackslash(Path));
  R := Lowercase(AddBackslash(Parent));
  Result := (R <> '\') and (Copy(P, 1, Length(R)) = R);
end;

function HubReseau_Message(const OldDir: String; InProgramFiles: Boolean): String;
begin
  if ActiveLanguage() = 'fr' then
  begin
    if InProgramFiles then
      Result := 'L''ancienne version install' + #$00E9 + 'e dans ' + OldDir + ' n''a pas pu ' + #$00EA + 'tre d' + #$00E9 + 'sinstall' + #$00E9 + 'e.'
    else
      Result := 'Une ancienne version est install' + #$00E9 + 'e dans ' + OldDir + ', un dossier modifiable sans droits administrateur.';
    Result := Result + #13#10 + 'D' + #$00E9 + 'sinstallez-la depuis Param' + #$00E8 + 'tres > Applications, puis relancez ce programme. Vos r' + #$00E9 + 'glages sont conserv' + #$00E9 + 's.';
  end
  else
  begin
    if InProgramFiles then
      Result := 'The older version installed in ' + OldDir + ' could not be uninstalled.'
    else
      Result := 'An older version is installed in ' + OldDir + ', a folder that programs without administrator rights can change.';
    Result := Result + #13#10 + 'Uninstall it from Settings > Apps, then run this setup again. Your settings are kept.';
  end;
end;

function Custom_Prepare(): String;
var
  OldDir, UninstallExe: String;
  InProgramFiles: Boolean;
  RC: Integer;
begin
  Result := '';
  OldDir := HubReseau_PreviousInstall(UninstallExe);
  if (OldDir = '') or (CompareText(OldDir, RemoveBackslashUnlessRoot(ExpandConstant('{app}'))) = 0) then
    Exit;
  Log('Hub-Reseau: previous install in ' + OldDir);
  InProgramFiles := HubReseau_IsUnder(OldDir, ExpandConstant('{commonpf64}')) or
               HubReseau_IsUnder(OldDir, ExpandConstant('{commonpf32}'));
  if InProgramFiles and HubReseau_IsUnder(UninstallExe, OldDir) and FileExists(UninstallExe) then
  begin
    if Exec(UninstallExe, '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE, ewWaitUntilTerminated, RC) then
      Log(Format('Hub-Reseau: old uninstaller exit code %d', [RC]))
    else
      Log('Hub-Reseau: unable to start the old uninstaller: ' + SysErrorMessage(RC));
    if not FileExists(AddBackslash(OldDir) + '{#ExeName}') then
      Exit;
  end;
  Result := HubReseau_Message(OldDir, InProgramFiles);
end;
