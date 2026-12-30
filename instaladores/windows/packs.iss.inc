; GERADO por tools/gen_windows_include.py - nao editar a mao.
[Components]
Name: "plugin"; Description: "Plugin VST3 + standalone"; Types: full compact custom; Flags: fixed
Name: "kit_studio_kit"; Description: "Kit Studio Kit - sem bleed, incluso (316 MB)"; Types: full compact custom; Flags: fixed

[Files]
Source: "{#StagedDir}\packs\studio-kit\*"; DestDir: "{commonappdata}\Yaguarete Audio\OpenDrums\packs\studio-kit"; Components: kit_studio_kit; Flags: recursesubdirs createallsubdirs ignoreversion
