#!/usr/bin/env python3
"""Prepara um pack do OpenDrums para o instalador, na variante pedida.

Uso:
  stage_pack.py <pack-dir> <dest-dir> [--bleed none|full] [--link]
Padrao SEM bleed (Bleed C); full = opt-in com bleed, kit a kit.

- full: copia o pack como esta (hardlink com --link, mesmo filesystem).
- none: remove os stems role=bleed, REESCREVE o kit.json sem eles
  (includes_bleed_stems=false), regenera manifest.sha256 e nao copia
  os FLACs de bleed. Apagar arquivo sem reescrever o kit.json quebraria
  a carga no motor (referencia pendurada) -- por isso os dois juntos.
- LICENSE.txt/NOTICE.txt sempre acompanham (atribuicao CC-BY/CC0).
- Ao final valida: todo arquivo citado no kit.json existe no destino e
  nenhum FLAC do destino ficou orfao. Falha = exit != 0.
Imprime JSON com tamanhos (bytes) da variante gerada.
"""
import argparse, hashlib, json, os, shutil, sys
from pathlib import Path

KEEP_ALWAYS = ("LICENSE.txt", "NOTICE.txt", "relatorio-conversao.json")

def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pack"); ap.add_argument("dest")
    ap.add_argument("--bleed", choices=["none", "full"], default="none",
                    help="padrao none (Bleed C); full = opt-in com bleed")
    ap.add_argument("--link", action="store_true", help="hardlink em vez de copiar (full)")
    ap.add_argument("--originals", default="",
                    help="pasta de arquivos originais intocados (ShittyKit/Garage): "
                         "copiada p/ originals/ShittyKit + MODIFICACOES-OPENDRUMS.txt")
    a = ap.parse_args()
    src, dest = Path(a.pack), Path(a.dest)
    kit = json.loads((src / "kit.json").read_text(encoding="utf-8"))
    if dest.exists() and any(dest.iterdir()):
        print(f"ERRO: destino nao vazio: {dest}", file=sys.stderr); return 2
    dest.mkdir(parents=True, exist_ok=True)

    kept, dropped, kept_bytes, dropped_bytes = [], [], 0, 0
    for piece in kit.get("pieces", []):
        for art in piece.get("articulations", []):
            for layer in art.get("layers", []):
                for take in layer.get("takes", []):
                    stems = []
                    for st in take.get("stems", []):
                        f = src / st["file"]
                        if not f.is_file():
                            print(f"ERRO: stem citado nao existe: {f}", file=sys.stderr); return 1
                        if a.bleed == "none" and st.get("role") == "bleed":
                            dropped.append(st["file"]); dropped_bytes += f.stat().st_size
                            continue
                        stems.append(st); kept.append(st["file"]); kept_bytes += f.stat().st_size
                    take["stems"] = stems
    if a.bleed == "none":
        kit["includes_bleed_stems"] = False
    kit["installer_variant"] = {"bleed": a.bleed}
    if isinstance(kit.get("counts"), dict):
        kit["counts"]["stems"] = len(kept)
        kit["counts"]["bleed_stems"] = 0 if a.bleed == "none" else len(
            [1 for p in kit["pieces"] for ar in p["articulations"]
             for la in ar["layers"] for ta in la["takes"]
             for s in ta["stems"] if s.get("role") == "bleed"])

    for rel in kept:
        d = dest / rel; d.parent.mkdir(parents=True, exist_ok=True)
        if a.link:
            try: os.link(src / rel, d); continue
            except OSError: pass
        shutil.copy2(src / rel, d)
    for name in KEEP_ALWAYS:
        if (src / name).is_file():
            shutil.copy2(src / name, dest / name)
    if a.originals:
        orig = Path(a.originals)
        if not orig.is_dir():
            print(f"ERRO: originais nao encontrados: {orig}", file=sys.stderr); return 1
        shutil.copytree(orig, dest / "originals" / "ShittyKit")
        notice = (src / "NOTICE.txt").read_text(encoding="utf-8") if (src / "NOTICE.txt").is_file() else ""
        (dest / "MODIFICACOES-OPENDRUMS.txt").write_text(
            "Modificacoes feitas pelo OpenDrums neste kit (descricao exigida\n"
            "pela CC BY 4.0 e pedida pelo autor; arquivos originais intocados\n"
            "em originals/ShittyKit/):\n\n" + notice, encoding="utf-8")
    (dest / "kit.json").write_text(json.dumps(kit, ensure_ascii=False, indent=1), encoding="utf-8")

    # manifest.sha256 regenerado sobre o que realmente vai no instalador
    # Reaproveita os hashes do manifest da fonte p/ arquivos intactos
    # (audio nao muda): re-hashear GBs a cada build e desperdicio.
    src_hashes = {}
    mf = src / "manifest.sha256"
    if mf.is_file():
        for line in mf.read_text(encoding="utf-8").splitlines():
            h, _, rel = line.partition("  ")
            if rel: src_hashes[rel.strip()] = h.strip()
    lines = []
    for p in sorted(dest.rglob("*")):
        if p.is_file() and p.name != "manifest.sha256":
            rel = p.relative_to(dest).as_posix()
            h = src_hashes.get(rel) if rel != "kit.json" else None
            lines.append(f"{h or sha256(p)}  {rel}")
    (dest / "manifest.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # validacao: referencias x disco, sem orfaos
    on_disk = {p.relative_to(dest).as_posix() for p in dest.rglob("*.flac")}
    missing, orphan = set(kept) - on_disk, on_disk - set(kept)
    if missing or orphan:
        print(f"ERRO validacao: faltando={sorted(missing)[:5]} orfaos={sorted(orphan)[:5]}",
              file=sys.stderr); return 1
    total = sum(p.stat().st_size for p in dest.rglob("*") if p.is_file())
    print(json.dumps({"kit": kit.get("id"), "bleed": a.bleed, "stems_kept": len(kept),
                      "stems_dropped": len(dropped), "audio_bytes": kept_bytes,
                      "dropped_bytes": dropped_bytes, "pack_bytes": total}))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
