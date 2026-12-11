[CustomMessages]
; Copyright (c) 2026 Mr-Aurevo-X. All rights reserved.
; SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
en.NpcapMissing=Npcap was not detected.%n%nIt is optional: only the RoadWay packet capture (PCAP on alert) needs it. Npcap cannot be bundled with this installer; get it from its official site, npcap.com.%n%nOpen https://npcap.com/ now?
fr.NpcapMissing=Npcap n'a pas été détecté.%n%nIl est facultatif : seule la capture de paquets RoadWay (PCAP sur alerte) en a besoin. Npcap ne peut pas être inclus dans cet installeur ; téléchargez-le depuis son site officiel, npcap.com.%n%nOuvrir https://npcap.com/ maintenant ?

[Code]
// Hub-Reseau: detect Npcap only (never redistributed), point the user to npcap.com.
// Informational, never blocks the install; silent installs skip the prompt.
function Npcap_IsInstalled(): Boolean;
begin
  Result := RegKeyExists(HKLM, 'SOFTWARE\Npcap')
    or FileExists(ExpandConstant('{sys}\Npcap\wpcap.dll'))
    or FileExists(ExpandConstant('{commonpf64}\Npcap\NPFInstall.exe'));
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  ErrCode: Integer;
begin
  if (CurStep = ssPostInstall) and (not WizardSilent) and (not Npcap_IsInstalled()) then
  begin
    if SuppressibleMsgBox(CustomMessage('NpcapMissing'), mbInformation, MB_YESNO, IDNO) = IDYES then
      ShellExecAsOriginalUser('open', 'https://npcap.com/', '', '', SW_SHOWNORMAL, ewNoWait, ErrCode);
  end;
end;
