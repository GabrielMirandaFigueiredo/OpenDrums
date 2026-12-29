#!/usr/bin/env bash
# Instala o OpenDrums p/ o usuario atual, sem sudo (padrao Mr. M):
# VST3 em ~/.vst3, standalone em ~/.local/bin/opendrums e os kits que
# vierem na pasta packs/ em ~/.local/share/opendrums/packs/<kit>.
# Kits baixados separados (opendrums-kit-<id>-sem-bleed.tar.zst e o
# padrao; -com-bleed e opt-in): extraia e rode
#   ./install.sh --pack <pasta-do-kit>
set -euo pipefail
# --pack com caminho relativo: resolver ANTES do cd (bug achado na prova).
if [ "${1:-}" = "--pack" ] && [ -n "${2:-}" ]; then
  set -- --pack "$(cd "$2" && pwd)"
fi
cd "$(dirname "$0")"
LIB="$HOME/.local/share/opendrums/packs"
if [ "${1:-}" = "--pack" ]; then
  kit="${2:?pasta do kit}"; test -f "$kit/kit.json"
  mkdir -p "$LIB"; rm -rf "$LIB/$(basename "$kit")"
  cp -r "$kit" "$LIB/"; echo "Kit instalado: $LIB/$(basename "$kit")"; exit 0
fi
mkdir -p "$HOME/.vst3" "$HOME/.local/bin" "$LIB"
rm -rf "$HOME/.vst3/OpenDrums.vst3"; cp -r "OpenDrums.vst3" "$HOME/.vst3/"
install -m 0755 "OpenDrums" "$HOME/.local/bin/opendrums"
if [ -d packs ]; then
  for kit in packs/*/; do [ -f "$kit/kit.json" ] || continue
    rm -rf "$LIB/$(basename "$kit")"; cp -r "$kit" "$LIB/"
    echo "Kit: $LIB/$(basename "$kit")"; done
fi
echo "OpenDrums instalado. Reescaneie os plugins VST3 na sua DAW."
echo "Biblioteca de kits: $LIB"
