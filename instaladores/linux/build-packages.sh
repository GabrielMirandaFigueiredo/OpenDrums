#!/usr/bin/env bash
# Pacotes Linux do OpenDrums (padrao Mr. M: .deb + tar portatil).
# Uso: build-packages.sh <dist> <versao> <out> [--bleed both|none|full]
#                        [--mode per-kit|bundle|plugin-only] [--packs <dir>]
# Bleed C (padrao): escolha por kit na pagina, SEM bleed e o padrao e
# com bleed e opt-in kit a kit. Por isso o padrao aqui e
#   --mode per-kit --bleed both
# = instalador principal (plugin + Studio leve SEM bleed, ~331 MB) +
#   1 pacote por kit na variante sem bleed (-sem-bleed) e, p/ kits com
#   stems de bleed na fonte, o pacote opt-in -com-bleed. O Studio so
#   ganha pacote separado na variante com bleed (a sem ja vai inclusa).
# --bleed none|full gera so aquela variante por kit (o principal segue
# com Studio sem bleed). bundle = 1 pacote com todos os kits numa
# variante so (both vira none: bundle leve). plugin-only = principal
# (plugin + Studio sem bleed), sem pacotes opcionais.
# <dist>: OpenDrums.vst3/ e OpenDrums (standalone). <packs>: pasta com
# um subdiretorio por kit (pack ja convertido, com kit.json; diretorios
# *-sem-bleed sao ignorados - a variante sai do pack canonico).
# FLAC ja e comprimido: deb com zstd nivel 1 (rapido, ganho ~0) e tar
# de pack em .tar.zst; nada de xz/gzip lento sobre audio.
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
test -d "$DIST/OpenDrums.vst3"; test -f "$DIST/OpenDrums"
# WORK no disco da saida, NAO em /tmp: tmpfs pequeno estoura com
# packs de GBs (achado da prova Linux 28/12). Hardlinks idem.
WORK="$(mktemp -d "$OUT/.work.XXXXXX")"; trap 'rm -rf "$WORK"' EXIT

# Lista ids canonicos (sem os *-sem-bleed locais).
kit_ids() {
  [ -n "$PACKS" ] || return 0
  for kit in "$PACKS"/*/; do
    [ -f "$kit/kit.json" ] || continue
    id="$(basename "$kit")"
    case "$id" in *-sem-bleed) continue;; esac
    echo "$id"
  done
}
# stage_one <id> <none|full> <dest-packs-dir>; ecoa stems_dropped.
stage_one() {
  # Garage/ShittyKit (decisao Gabriel 29/12): download opcional separado,
  # com originais intocados + descricao das modificacoes no pacote.
  ORIG=""; [ "$1" = garage-kit ] && [ -d "$PACKS/garage-originals" ] && ORIG="--originals $PACKS/garage-originals"
  python3 "$TOOLS/stage_pack.py" "$PACKS/$1" "$3/$1" --bleed "$2" --link $ORIG \
    > "$WORK/stage-$1-$2.json"
  python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['stems_dropped'])" \
    "$WORK/stage-$1-$2.json"
}
# has_bleed <id>: fonte tem stems role=bleed? (senao com/sem = identicos)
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
make_deb() { # $1=pkgroot $2=nome $3=descricao $4=depends-extra $5=arquivo (opcional)
  local pkg="$1"
  mkdir -p "$pkg/DEBIAN"
  cat > "$pkg/DEBIAN/control" <<EOF
Package: $2
Version: $VERSION
Section: sound
Priority: optional
Architecture: amd64
Depends: libasound2, libfreetype6, libx11-6, libxext6, libxinerama1, libxrandr2, libxcursor1, libgl1$4
Maintainer: Yaguareté Audio
Description: $3
EOF
  # chmod numerico nao limpa setgid herdado (workspace 2770): g-s explicito,
  # senao o dpkg-deb recusa o DEBIAN (2755) e o payload vai com setgid.
  find "$pkg" -type d -exec chmod 0755 {} + -exec chmod g-s {} +
  local file="${5:-$2_${VERSION}_amd64.deb}"
  dpkg-deb --build --root-owner-group -Zzstd -z1 "$pkg" "$OUT/$file" >/dev/null
  echo "deb: $OUT/$file $(du -h "$OUT/$file" | cut -f1)"
}
install_icons() { # $1 = prefixo share (ex.: $root/usr/share ou ~/.local/share)
  # Icone oficial aprovado 31/12/2026; PNGs .b64 no repo.
  local src="$HERE/../../interface/assets/icon" s
  for s in 512 256 128 64 48 32; do
    mkdir -p "$1/icons/hicolor/${s}x${s}/apps"
    python3 -c "import base64,sys; open(sys.argv[2],'wb').write(base64.b64decode(open(sys.argv[1],'rb').read()))" \
      "$src/opendrums-icon-$s.png.b64" "$1/icons/hicolor/${s}x${s}/apps/opendrums.png"
  done
}
plugin_root() { # $1 = raiz do pacote (deb)
  mkdir -p "$1/usr/lib/vst3" "$1/usr/bin" "$1/usr/share/applications" "$1/usr/share/doc/opendrums"
  install_icons "$1/usr/share"
  cp -r "$DIST/OpenDrums.vst3" "$1/usr/lib/vst3/"
  install -m 0755 "$DIST/OpenDrums" "$1/usr/bin/opendrums"
  cat > "$1/usr/share/applications/opendrums.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=OpenDrums
Comment=Bateria acustica virtual (Yaguarete Audio)
Exec=opendrums
Icon=opendrums
Terminal=false
Categories=AudioVideo;Audio;Music;
EOF
  echo "OpenDrums $VERSION - veja o README do repositorio." > "$1/usr/share/doc/opendrums/README.txt"
}
# Studio leve sem bleed dentro do pacote principal (deb e portatil).
stage_studio_incluso() { # $1 = .../packs de destino
  mkdir -p "$1"
  if [ -n "$PACKS" ] && [ -f "$PACKS/studio-kit/kit.json" ]; then
    stage_one studio-kit none "$1" >/dev/null
  else
    echo "AVISO: sem studio-kit em --packs; principal sai so com o plugin" >&2
  fi
}
portable_root() { # $1 = pasta portatil
  mkdir -p "$1"
  cp -r "$DIST/OpenDrums.vst3" "$1/"; install -m 0755 "$DIST/OpenDrums" "$1/OpenDrums"
  cp "$HERE/install.sh" "$1/install.sh"; chmod +x "$1/install.sh"
  mkdir -p "$1/icons"
  python3 -c "import base64,sys; [open(f'{sys.argv[2]}/opendrums-{s}.png','wb').write(base64.b64decode(open(f'{sys.argv[1]}/opendrums-icon-{s}.png.b64','rb').read())) for s in (512,256,128,64,48,32)]" \
    "$HERE/../../interface/assets/icon" "$1/icons"
}

if [ "$MODE" = bundle ]; then
  VARIANT=none; [ "$BLEED" = full ] && VARIANT=full
  [ "$BLEED" = both ] && echo "bundle: variante unica sem bleed (com bleed e opt-in por kit)" >&2
  PKG="$WORK/deb"; plugin_root "$PKG"
  mkdir -p "$PKG/usr/share/opendrums/packs"
  for id in $(kit_ids); do [ "$id" = garage-kit ] && continue; stage_one "$id" "$VARIANT" "$PKG/usr/share/opendrums/packs" >/dev/null; done # Garage fora do bundle/principal
  make_deb "$PKG" opendrums "OpenDrums - bateria acustica virtual VST3 + standalone + kits ($VARIANT bleed)" "" "OpenDrums-Linux.deb"
  PORT="$WORK/OpenDrums-Linux"; portable_root "$PORT"
  mkdir -p "$PORT/packs"
  for id in $(kit_ids); do [ "$id" = garage-kit ] && continue; stage_one "$id" "$VARIANT" "$PORT/packs" >/dev/null; done
  tar --zstd -cf "$OUT/OpenDrums-Linux.tar.zst" -C "$WORK" OpenDrums-Linux
  echo "tar: $OUT/OpenDrums-Linux.tar.zst $(du -h "$OUT/OpenDrums-Linux.tar.zst" | cut -f1)"
else
  # Principal: plugin + Studio sem bleed (Bleed C), sempre.
  PKG="$WORK/deb-plugin"; plugin_root "$PKG"
  stage_studio_incluso "$PKG/usr/share/opendrums/packs"
  make_deb "$PKG" opendrums "OpenDrums - bateria acustica virtual VST3 + standalone + Studio sem bleed" "" "OpenDrums-Linux.deb"
  PORT="$WORK/OpenDrums-Linux"; portable_root "$PORT"
  stage_studio_incluso "$PORT/packs"
  tar --zstd -cf "$OUT/OpenDrums-Linux.tar.zst" -C "$WORK" OpenDrums-Linux
  echo "tar: $OUT/OpenDrums-Linux.tar.zst $(du -h "$OUT/OpenDrums-Linux.tar.zst" | cut -f1)"
  if [ "$MODE" = per-kit ]; then
    for id in $(kit_ids); do
      # Variantes deste kit: sem bleed e o padrao; com bleed, opt-in.
      # Studio sem bleed ja vai no principal: so o opt-in vira pacote.
      VARIANTS=""
      [ "$BLEED" != full ] && [ "$id" != studio-kit ] && VARIANTS="none"
      [ "$BLEED" != none ] && VARIANTS="$VARIANTS full"
      for variant in $VARIANTS; do
        suffix=sem-bleed; [ "$variant" = full ] && suffix=com-bleed
        if [ "$variant" = full ] && ! has_bleed "$id"; then
          echo "kit $id: fonte sem bleed, sem pacote com-bleed" >&2; continue
        fi
        STAGE="$WORK/staged-$id-$variant"; mkdir -p "$STAGE"
        stage_one "$id" "$variant" "$STAGE" >/dev/null
        KP="$WORK/deb-$id-$variant"; mkdir -p "$KP/usr/share/opendrums/packs"
        cp -rl "$STAGE/$id" "$KP/usr/share/opendrums/packs/" 2>/dev/null || cp -r "$STAGE/$id" "$KP/usr/share/opendrums/packs/"
        make_deb "$KP" "opendrums-kit-$id-$suffix" "OpenDrums - kit $id ($suffix)" ", opendrums"
        tar --zstd -cf "$OUT/opendrums-kit-$id-$suffix.tar.zst" -C "$STAGE" "$id"
        echo "tar: $OUT/opendrums-kit-$id-$suffix.tar.zst $(du -h "$OUT/opendrums-kit-$id-$suffix.tar.zst" | cut -f1)"
        # Pack puro universal (.zip stored): download+instalacao
        # INTERNA do plugin em Windows/macOS/Linux (v0.1.8), sem
        # instalador externo. FLAC ja e comprimido: ZIP_STORED.
        python3 - "$STAGE" "$id" "$OUT/opendrums-kit-$id-$suffix.zip" <<'PYEOF'
import os, sys, zipfile
stage, pack, out = sys.argv[1], sys.argv[2], sys.argv[3]
with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
    for dp, dn, fn in os.walk(os.path.join(stage, pack)):
        dn.sort()
        for name in sorted(fn):
            full = os.path.join(dp, name)
            z.write(full, os.path.relpath(full, stage))
print("zip:", out, os.path.getsize(out))
PYEOF
      done
    done
  fi
fi
ls -lh "$OUT"
