; Instalador do OpenDrums para Windows (Inno Setup 6), padrao Mr. M.
; Compilado pelo CI: ISCC /DSourceDir=<dist> /DStagedDir=<staged>
;   /DAppVersion=<versao> OpenDrums.iss
; SourceDir: OpenDrums.vst3 (pasta) + OpenDrums.exe. StagedDir\packs\<kit>:
; packs ja na variante escolhida (tools/stage_pack.py --bleed none|full);
; a lista de componentes vem de packs.iss.inc (gen_windows_include.py).
; Bleed C (decisao de Gabriel): instalador principal = plugin + Studio
; leve SEM bleed (componente fixo, tipo compact); kits opcionais saem
; um .exe por kit e variante (-sem-bleed padrao, -com-bleed opt-in),
; compilados pelo workflow com StagedDir de 1 kit. Bundle (todos os
; kits num .exe) segue possivel com StagedDir completo, variante unica.
; FLAC ja e comprimido: Compression=zip (rapido). lzma2 sobre audio
; custaria muito tempo de build p/ ~0-3% -- nao usar sem medir.
#ifndef SourceDir
  #define SourceDir "..\..\dist"
#endif
#ifndef StagedDir
  #define StagedDir "..\..\staged"
#endif
#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
; AppId NOVO e proprio (nao reutilizar o do Mr. M). Gerado p/ este rascunho;
; congelar antes da 1a release publica -- trocar depois quebra upgrade.
AppId={{7C4E91A2-3B5D-4F08-9A6E-2D1C8B5F0E47}
AppName=OpenDrums
AppVersion={#AppVersion}
AppPublisher=Yaguareté Audio
DefaultDirName={autopf}\OpenDrums
DefaultGroupName=OpenDrums
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
OutputDir=.
#ifndef OutputName
  #define OutputName "OpenDrums-Windows-Installer"
#endif
OutputBaseFilename={#OutputName}
Compression=zip
SolidCompression=no
WizardStyle=modern
UninstallDisplayName=OpenDrums {#AppVersion}
; Icone oficial aprovado por Gabriel em 31/12/2026 (opcao 3).
; OpenDrums.ico versionado como .b64 e decodificado pelo workflow
; antes do ISCC (ao lado deste .iss).
SetupIconFile=OpenDrums.ico
UninstallDisplayIcon={app}\OpenDrums.ico

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Types]
Name: "full"; Description: "Completa (plugin + Studio + kits deste instalador)"
Name: "compact"; Description: "Plugin + Studio sem bleed (kits opcionais depois, um a um)"
Name: "custom"; Description: "Personalizada"; Flags: iscustom

[Tasks]
Name: "desktopicon"; Description: "Criar atalho do standalone na área de trabalho"; GroupDescription: "Atalhos:"; Flags: unchecked

#include "packs.iss.inc"

[Files]
Source: "{#SourceDir}\OpenDrums.vst3\*"; DestDir: "{commoncf}\VST3\OpenDrums.vst3"; Components: plugin; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "{#SourceDir}\OpenDrums.exe"; DestDir: "{app}"; Components: plugin; Flags: ignoreversion
Source: "OpenDrums.ico"; DestDir: "{app}"; Components: plugin; Flags: ignoreversion

[Icons]
Name: "{group}\OpenDrums (standalone)"; Filename: "{app}\OpenDrums.exe"; IconFilename: "{app}\OpenDrums.ico"
Name: "{autodesktop}\OpenDrums"; Filename: "{app}\OpenDrums.exe"; IconFilename: "{app}\OpenDrums.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\OpenDrums.exe"; Description: "Abrir o OpenDrums standalone agora"; Flags: nowait postinstall skipifsilent unchecked
