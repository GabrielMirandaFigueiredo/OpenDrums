#!/usr/bin/env bash
# .pkg + .dmg do OpenDrums p/ macOS (padrao Mr. M, sem notarizacao).
# Uso: build-pkg.sh <dist> <versao> <out> [--bleed both|none|full]
#                   [--mode per-kit|bundle|plugin-only] [--packs <dir>]
# Bleed C (padrao): --mode per-kit --bleed both = .pkg principal
# (plugin + Studio leve SEM bleed, ~331 MB) + 1 .pkg por kit sem bleed
# (-sem-bleed, padrao) e, p/ kits com stems de bleed, o opt-in
# -com-bleed. Studio so ganha .pkg separado com bleed (sem ja incluso).
# bundle: productbuild com escolha por kit, variante unica (both=none).
# plugin-only: so o principal. Diretorios *-sem-bleed sao ignorados.
# Biblioteca: /Library/Application Support/Yaguarete Audio/OpenDrums/packs
set -euo pipefail
DIST="${1:?dist}"; VERSION="${2:-0.1.0}"; OUT="${3:-out}"; shift 3 || true
BLEED=both; MODE=per-kit; PACKS=""
while [ $# -gt 0 ]; do case "$1" in
  --bleed) BLEED="$2"; shift 2;; --mode) MODE="$2"; shift 2;;
  --packs) PACKS="$2"; shift 2;; *) echo "arg desconhecido: $1" >&2; exit 2;;
esac; done
case "$BLEED" in both|none|full) ;; *) echo "--bleed invalido: $BLEED" >&2; exit 2;; esac
case "$MODE" in per-kit|bundle|plugin-only) ;; *) echo "--mode invalido: $MODE" >&2; exit 2;; esac
HERE="$(cd "$(dirname "$0")" && pwd)"; TOOLS="$HERE/../tools"
mkdir -p "$OUT"; OUT="$(cd "$OUT" && pwd)"
test -d "$DIST/OpenDrums.vst3"; test -d "$DIST/OpenDrums.app"
# WORK no disco da saida, NAO em /tmp: tmpfs pequeno estoura com
# packs de GBs (achado da prova Linux 28/12). Hardlinks idem.
WORK="$(mktemp -d "$OUT/.work.XXXXXX")"; trap 'rm -rf "$WORK"' EXIT
LIB="Library/Application Support/Yaguarete Audio/OpenDrums/packs"

kit_ids() {
  [ -n "$PACKS" ] || return 0
  for kit in "$PACKS"/*/; do
    [ -f "$kit/kit.json" ] || continue
    id="$(basename "$kit")"
    case "$id" in *-sem-bleed) continue;; esac
    echo "$id"
  done
}
has_bleed() {
  python3 - "$PACKS/$1/kit.json" <<'PYEOF'
import json, sys
kit = json.load(open(sys.argv[1], encoding="utf-8"))
n = sum(1 for pc in kit.get("pieces", []) for ar in pc.get("articulations", [])
        for la in ar.get("layers", []) for ta in la.get("takes", [])
        for st in ta.get("stems", []) if st.get("role") == "bleed")
sys.exit(0 if n else 1)
PYEOF
}
# build_kit_pkg <id> <none|full> <arquivo.pkg de saida>
build_kit_pkg() {
  local id="$1" variant="$2" dest="$3" suffix=sem-bleed
  [ "$variant" = full ] && suffix=com-bleed
  ORIG=""; [ "$id" = garage-kit ] && [ -d "$PACKS/garage-originals" ] && ORIG="--originals $PACKS/garage-originals"
  python3 "$TOOLS/stage_pack.py" "$PACKS/$id" "$WORK/staged-$id-$variant/$id" \
    --bleed "$variant" $ORIG >&2
  local KR="$WORK/root-$id-$variant"; mkdir -p "$KR/$LIB"
  cp -R "$WORK/staged-$id-$variant/$id" "$KR/$LIB/"
  pkgbuild --root "$KR" --identifier "com.yaguareteaudio.opendrums.kit.$id.$suffix" \
    --version "$VERSION" --install-location / "$dest"
  # Nao acumular staged+root de cada kit (2 copias por kit/variante):
  # com 14 kits isso estoura o disco do runner (IO error na v0.1.4).
  rm -rf "$WORK/staged-$id-$variant" "$KR"
}

# Principal: plugin + Studio sem bleed (Bleed C), sempre.
ROOT="$WORK/root-plugin"
mkdir -p "$ROOT/Library/Audio/Plug-Ins/VST3" "$ROOT/Applications"
cp -R "$DIST/OpenDrums.vst3" "$ROOT/Library/Audio/Plug-Ins/VST3/"
cp -R "$DIST/OpenDrums.app" "$ROOT/Applications/"
[ -d "$DIST/OpenDrums.component" ] && {
  mkdir -p "$ROOT/Library/Audio/Plug-Ins/Components"
  cp -R "$DIST/OpenDrums.component" "$ROOT/Library/Audio/Plug-Ins/Components/"; }
if [ -n "$PACKS" ] && [ -f "$PACKS/studio-kit/kit.json" ] && [ "$MODE" != bundle ]; then
  python3 "$TOOLS/stage_pack.py" "$PACKS/studio-kit" "$WORK/staged-studio-incluso/studio-kit" \
    --bleed none >&2
  mkdir -p "$ROOT/$LIB"; cp -R "$WORK/staged-studio-incluso/studio-kit" "$ROOT/$LIB/"
elif [ "$MODE" != bundle ]; then
  echo "AVISO: sem studio-kit em --packs; principal sai so com o plugin" >&2
fi
pkgbuild --root "$ROOT" --identifier com.yaguareteaudio.opendrums.plugin \
  --version "$VERSION" --install-location / "$WORK/plugin.pkg"
rm -rf "$ROOT" "$WORK/staged-studio-incluso"

if [ "$MODE" = per-kit ]; then
  cp "$WORK/plugin.pkg" "$OUT/OpenDrums-macOS.pkg"; rm -f "$WORK/plugin.pkg"
  for id in $(kit_ids); do
    VARIANTS=""
    [ "$BLEED" != full ] && [ "$id" != studio-kit ] && VARIANTS="none"
    [ "$BLEED" != none ] && VARIANTS="$VARIANTS full"
    for variant in $VARIANTS; do
      suffix=sem-bleed; [ "$variant" = full ] && suffix=com-bleed
      if [ "$variant" = full ] && ! has_bleed "$id"; then
        echo "kit $id: fonte sem bleed, sem pacote com-bleed" >&2; continue
      fi
      build_kit_pkg "$id" "$variant" "$OUT/opendrums-kit-$id-$suffix.pkg"
    done
  done
elif [ "$MODE" = plugin-only ]; then
  cp "$WORK/plugin.pkg" "$OUT/OpenDrums-macOS.pkg"; rm -f "$WORK/plugin.pkg"
else
  # bundle: variante unica (both = sem bleed, leve); escolha por kit
  # na instalacao personalizada. Studio entra como kit desmarcavel aqui.
  VARIANT=none; [ "$BLEED" = full ] && VARIANT=full
  KIT_PKGS=()
  for id in $(kit_ids); do
    [ "$id" = garage-kit ] && continue # Garage: opcional separado, fora do bundle
    build_kit_pkg "$id" "$VARIANT" "$WORK/kit-$id.pkg"
    KIT_PKGS+=("$id")
  done
  DIST_XML="$WORK/distribution.xml"
  { echo '<?xml version="1.0" encoding="utf-8"?>'
    echo '<installer-gui-script minSpecVersion="1">'
    echo '  <title>OpenDrums</title>'
    echo '  <options customize="allow" require-scripts="false"/>'
    echo '  <choices-outline>'
    echo '    <line choice="plugin"/>'
    for id in "${KIT_PKGS[@]:-}"; do [ -n "$id" ] && echo "    <line choice=\"kit-$id\"/>"; done
    echo '  </choices-outline>'
    echo '  <choice id="plugin" title="Plugin VST3/AU + standalone" enabled="false"><pkg-ref id="com.yaguareteaudio.opendrums.plugin"/></choice>'
    for id in "${KIT_PKGS[@]:-}"; do [ -n "$id" ] && \
      echo "  <choice id=\"kit-$id\" title=\"Kit $id\"><pkg-ref id=\"com.yaguareteaudio.opendrums.kit.$id.$([ "$VARIANT" = full ] && echo com-bleed || echo sem-bleed)\"/></choice>"; done
    echo '  <pkg-ref id="com.yaguareteaudio.opendrums.plugin" version="'"$VERSION"'">plugin.pkg</pkg-ref>'
    for id in "${KIT_PKGS[@]:-}"; do [ -n "$id" ] && \
      echo "  <pkg-ref id=\"com.yaguareteaudio.opendrums.kit.$id.$([ "$VARIANT" = full ] && echo com-bleed || echo sem-bleed)\" version=\"$VERSION\">kit-$id.pkg</pkg-ref>"; done
    echo '</installer-gui-script>'
  } > "$DIST_XML"
  productbuild --distribution "$DIST_XML" --package-path "$WORK" "$OUT/OpenDrums-macOS.pkg"
fi

# DMG so com o principal: copiar TODOS os .pkg de kits duplicava GBs
# e estourou o disco/IO do runner na v0.1.4. Kits sao assets separados.
DMG_DIR="$WORK/dmg"; mkdir -p "$DMG_DIR"; cp "$OUT/OpenDrums-macOS.pkg" "$DMG_DIR/"
df -h "$OUT" || true
cat > "$DMG_DIR/LEIA-ME.txt" <<'EOF'
OpenDrums para macOS
1. Abra o .pkg principal neste DMG (plugin + Studio sem bleed) e
   os .pkg dos kits opcionais baixados separadamente (-sem-bleed e o padrao; -com-bleed e
   opt-in, com vazamento entre microfones e download maior).
   VST3/AU em /Library/Audio/Plug-Ins, standalone em /Applications,
   kits em /Library/Application Support/Yaguarete Audio/OpenDrums/packs.
2. Sem assinatura/notarizacao da Apple: botao direito -> Abrir, ou
   Ajustes do Sistema -> Privacidade e Seguranca -> "Abrir mesmo assim".
3. Reescaneie os plugins na sua DAW.
EOF
hdiutil create -volname "OpenDrums" -srcfolder "$DMG_DIR" -ov -format UDZO \
  "$OUT/OpenDrums-macOS.dmg"
ls -lh "$OUT"
