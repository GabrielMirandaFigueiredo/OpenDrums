#!/usr/bin/env python3
"""CI: baixa a fonte publica de um kit, converte o pack e empacota.

Motivo: o archive de packs tem ~9,3 GB e o browser nao aceita upload
das partes de 1,9 GB. Em vez de hospedar packs, o GitHub Actions baixa
cada fonte oficial (commit/zip pinado, o mesmo usado na conversao local
de 28/12/2026), roda o conversor existente e publica um tar.zst por kit
como asset de prerelease. Nenhum upload gigante manual.

Uso (na raiz do repo, com ~/workspace/opendrums -> raiz do repo, porque
os conversores usam ROOT = ~/workspace/opendrums):
  python3 conversao/ci_packs.py list
  python3 conversao/ci_packs.py all <kit>     # fetch + convert + pack
  python3 conversao/ci_packs.py fetch|convert|pack <kit>

Saida de `pack`: dist-packs/opendrums-pack-<kit>.tar.zst (partido em
.part00/.part01... se passar de 1900 MB, limite de asset do GitHub).
O tar contem <kit>/ na raiz (+ garage-originals/ no garage-kit), pronto
para extrair em packs-src/ no job de instaladores.

Dependencias do runner: git, curl, unzip, tar+zstd, ffmpeg,
python3-numpy, libsndfile1 (vera/pack_writer usa ctypes libsndfile).
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Os conversores (dora/luzia/vera/ciro/otto) usam ROOT fixo
# ~/workspace/opendrums: leem fontes/ e escrevem packs/ LA, nao na
# raiz do checkout. Se esse caminho ja existe como diretorio real
# (dev local, checkout em repo-staging/), fontes/packs sao os dele --
# validar/empacotar ROOT/packs olharia um pack antigo/inexistente.
# Se nao existe (runner do Actions), main() cria symlink
# ~/workspace/opendrums -> ROOT e os dois caminhos coincidem.
CANONICAL = Path.home() / "workspace/opendrums"
WORK = CANONICAL if CANONICAL.is_dir() else ROOT
FONTES = WORK / "fontes"
PACKS = WORK / "packs"
DIST = ROOT / "dist-packs"
SPLIT_BYTES = 1900 * 1024 * 1024


def gh(repo, sha, dest):
    return {"type": "git", "repo": repo, "sha": sha, "dest": dest}


# kit -> fonte pinada + comando(s) de conversao (relativos a ROOT)
KITS = {
    "studio-kit": {
        "src": gh("sfzinstruments/DrumGizmo.DRSKit",
                  "b01448990a31f722542f1812e56159a97a6a2a82", "drskit-sfz"),
        "convert": [
            ["python3", "conversao/converter.py", "drskit",
             "--fonte", "fontes/drskit-sfz", "--saida", "packs/studio-kit",
             "--jobs", "4"],
            ["python3", "calibracao/aplicar_calibracao.py", "packs/studio-kit"],
        ],
    },
    "arena-kit": {
        "src": gh("sfzinstruments/DrumGizmo.MuldjordKit",
                  "fc165714974aa843125ce88597f341b31376e1d5", "muldjordkit-sfz"),
        "convert": [["python3", "conversao/kits/ciro/converter_arena.py"]],
    },
    "jazz-kit": {
        "src": gh("sfzinstruments/virtuosity_drums",
                  "9f04cf9a734527edfbb0a4eee1f674e45bbf71bc", "virtuosity-drums"),
        "convert": [["python3", "conversao/kits/ciro/converter_jazz.py"]],
    },
    "rusty-kit": {
        "src": gh("sfzinstruments/karoryfer.big-rusty-drums",
                  "f07ce00df34a46b6b08375be56fe116cf15782bc", "big-rusty-drums"),
        "convert": [["python3", "conversao/kits/dora/converter_rusty.py"]],
    },
    "unruly-kit": {
        "src": gh("sfzinstruments/karoryfer.unruly-drums",
                  "9bf75c2a1392f190cd1c264645653629f0b3a097", "unruly-drums"),
        "convert": [["python3", "conversao/kits/dora/converter_unruly.py"]],
    },
    "vintage-kit": {
        "src": gh("sfzinstruments/karoryfer.gogodze-phu-vol-ii",
                  "69a0274cdc39c99c3098cde1bc3789690de86d62", "gogodze-phu-vol-ii"),
        "convert": [["python3", "conversao/kits/dora/converter_vintage.py"]],
    },
    "brushes-kit": {
        "src": gh("sfzinstruments/karoryfer.swirly-drums",
                  "c40dafe0011cb2e54c0c220ff0fa308a11fc60f5", "swirly-drums"),
        "convert": [["python3", "conversao/kits/vera/converter_brushes.py"]],
    },
    "naked-kit": {
        "src": gh("sfzinstruments/WilkinsonAudio.NakedDrums",
                  "407732a548606ac715ad8f3fbac63d9f4df77c0d", "naked-drums"),
        "convert": [["python3", "conversao/kits/vera/converter_naked.py"]],
    },
    "frankensnare": {
        "src": gh("sfzinstruments/karoryfer.frankensnare",
                  "9151c2d79fcbb73c65d63f78918d4ba7abc91a81", "frankensnare-src"),
        "tarball": "frankensnare.tar.gz",  # conversor registra o tamanho
        "convert": [["python3", "conversao/kits/luzia/converter_frankensnare.py"]],
    },
    "hat-with-the-phat": {
        "src": gh("sfzinstruments/Karoryfer.TheHatWithThePhat",
                  "afa76f2c9c88e2e27d72a0c2216b1eae3c47b835", "hat-with-the-phat-src"),
        "tarball": "hat-with-the-phat.tar.gz",
        "convert": [["python3", "conversao/kits/luzia/converter_hat.py"]],
    },
    "metal-kit": {
        "src": {"type": "zip",
                "url": "https://drumgizmo.org/kits/CrocellKit/CrocellKit1_1.zip",
                "md5": "fa2be0f847bcd8ddef3830c1523690d3",
                "bytes": 5646502341,
                "dest": "metal-kit/extraido"},
        "license_seed": True,  # otto le packs/studio-kit/LICENSE.txt (CC BY)
        "convert": [["python3", "conversao/kits/otto/converter_otto.py",
                     "metal", "--jobs", "4"]],
    },
    "garage-kit": {
        "src": {"type": "zip",
                "url": "https://drumgizmo.org/kits/ShittyKit/ShittyKit1_2.zip",
                "md5": "cbab008a3a4413c6e85b1439d36fe63f",
                "bytes": 369655148,
                "dest": "garage-kit/extraido"},
        "license_seed": True,
        "originals": "garage-kit/extraido/ShittyKit",
        "convert": [["python3", "conversao/kits/otto/converter_otto.py",
                     "garage", "--jobs", "4"]],
    },
    "extreme-kit": {
        "src": {"type": "zip-keep",
                "url": "https://drumgizmo.org/kits/Aasimonster/aasimonster2_1.zip",
                "bytes": 2416291882,
                "dest": "extreme-kit/aasimonster2_1.zip"},
        "convert": [["python3", "conversao/kits/luzia/converter_extreme.py",
                     "--jobs", "4"]],
    },
    "percussao": {
        "src": {"type": "percussao"},
        "convert": [["python3", "conversao/converter_percussao.py"]],
    },
}

VCSL_SHA = "7f9e4b50cf48d03092cbcb8091c77bc67cd81409"
VCSL_SPARSE = [
    "Idiophones/Struck Idiophones/Agogo Bells",
    "Idiophones/Struck Idiophones/Bell Tree",
    "Idiophones/Struck Idiophones/Brake Drum",
    "Idiophones/Struck Idiophones/Cabasa",
    "Idiophones/Struck Idiophones/Cajon",
    "Idiophones/Struck Idiophones/Claps",
    "Idiophones/Struck Idiophones/Claves",
    "Idiophones/Struck Idiophones/Cowbells",
    "Idiophones/Struck Idiophones/Finger Cymbals",
    "Idiophones/Struck Idiophones/Flexatone",
    "Idiophones/Struck Idiophones/Guiro",
    "Idiophones/Struck Idiophones/Mark Trees",
    "Idiophones/Struck Idiophones/Ratchet",
    "Idiophones/Struck Idiophones/Shaker, Large",
    "Idiophones/Struck Idiophones/Shaker, Small",
    "Idiophones/Struck Idiophones/Slapstick",
    "Idiophones/Struck Idiophones/Sleigh Bells",
    "Idiophones/Struck Idiophones/Tambourine 1",
    "Idiophones/Struck Idiophones/Tambourine 2",
    "Idiophones/Struck Idiophones/Triangles",
    "Idiophones/Struck Idiophones/Vibraslap",
    "Idiophones/Struck Idiophones/Woodblock",
    "Membranophones/Other Membranophones/Ocean Drum",
    "Membranophones/Struck Membranophones/Bongos",
    "Membranophones/Struck Membranophones/Conga",
    "Membranophones/Struck Membranophones/Darbuka",
    "Membranophones/Struck Membranophones/Frame Drum",
]
FREEPATS_SHA = "e54eb2912a0d6d4444ab205d52f778e27da0fc96"


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def fetch_git(repo, sha, dest, sparse=None):
    if (dest / ".git").is_dir():
        head = subprocess.run(["git", "-C", str(dest), "rev-parse", "HEAD"],
                              capture_output=True, text=True)
        if head.stdout.strip() == sha:
            print(f"{dest}: ja no commit pinado")
            return
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    run(["git", "init", "-q", str(dest)])
    run(["git", "-C", str(dest), "remote", "add", "origin",
         f"https://github.com/{repo}.git"])
    if sparse:
        run(["git", "-C", str(dest), "sparse-checkout", "init", "--cone"])
        run(["git", "-C", str(dest), "sparse-checkout", "set", *sparse])
    run(["git", "-C", str(dest), "fetch", "-q", "--depth", "1", "origin", sha])
    run(["git", "-C", str(dest), "checkout", "-q", "FETCH_HEAD"])


def download(url, dest, expect_bytes=None, md5=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and expect_bytes and dest.stat().st_size == expect_bytes:
        print(f"{dest}: ja baixado ({expect_bytes} bytes)")
    else:
        # drumgizmo.org e lento em conexao unica (~20 MB/min medido);
        # aria2 com 8 conexoes/ranges quando disponivel, curl senao.
        if shutil.which("aria2c"):
            run(["aria2c", "-x8", "-s8", "-k", "16M", "--continue=true",
                 "--max-tries=5", "-d", str(dest.parent),
                 "-o", dest.name, url])
        else:
            run(["curl", "-fL", "--retry", "5", "--retry-delay", "10",
                 "-C", "-", "-o", str(dest), url])
    size = dest.stat().st_size
    if expect_bytes and size != expect_bytes:
        sys.exit(f"ERRO: {dest} tem {size} bytes, esperado {expect_bytes}")
    if md5:
        h = hashlib.md5()
        with open(dest, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 22), b""):
                h.update(chunk)
        if h.hexdigest() != md5:
            sys.exit(f"ERRO: md5 de {dest} = {h.hexdigest()}, esperado {md5}")
        print(f"md5 ok: {dest.name}")


def fetch(kit):
    cfg = KITS[kit]
    src = cfg["src"]
    FONTES.mkdir(exist_ok=True)
    if src["type"] == "git":
        dest = FONTES / src["dest"]
        fetch_git(src["repo"], src["sha"], dest)
        if cfg.get("tarball"):
            tb = FONTES / cfg["tarball"]
            if not tb.is_file():
                # conversor so registra o tamanho do tarball da fonte;
                # gera do checkout pinado (sem .git) em vez de baixar
                # o codeload de novo.
                with tarfile.open(tb, "w:gz") as tar:
                    for p in sorted(dest.iterdir()):
                        if p.name != ".git":
                            tar.add(p, arcname=p.name)
    elif src["type"] in ("zip", "zip-keep"):
        zip_path = FONTES / Path(src["url"]).name
        if src["type"] == "zip-keep":
            zip_path = FONTES / src["dest"]
        download(src["url"], zip_path, src.get("bytes"), src.get("md5"))
        if src["type"] == "zip":
            dest = FONTES / src["dest"]
            if not dest.is_dir():
                dest.mkdir(parents=True)
                run(["unzip", "-q", str(zip_path), "-d", str(dest)])
            # libera disco (Crocell: zip 5,6 GB + extraido 8,4 GB)
            zip_path.unlink(missing_ok=True)
    elif src["type"] == "percussao":
        fetch_git("sgossner/VCSL", VCSL_SHA, FONTES / "vcsl", VCSL_SPARSE)
        fetch_git("freepats/world-percussion", FREEPATS_SHA,
                  FONTES / "freepats-world-percussion")
    if cfg.get("license_seed"):
        # otto usa o texto integral CC BY 4.0 de packs/studio-kit/
        lic = PACKS / "studio-kit" / "LICENSE.txt"
        if not lic.is_file():
            lic.parent.mkdir(parents=True, exist_ok=True)
            run(["curl", "-fsL", "-o", str(lic),
                 "https://raw.githubusercontent.com/sfzinstruments/"
                 "DrumGizmo.DRSKit/"
                 "b01448990a31f722542f1812e56159a97a6a2a82/LICENSE"])


def convert(kit):
    cfg = KITS[kit]
    for cmd in cfg["convert"]:
        run(cmd, cwd=ROOT)
    if cfg.get("originals"):
        orig_src = FONTES / cfg["originals"]
        orig_dst = PACKS / "garage-originals"
        if orig_dst.exists():
            shutil.rmtree(orig_dst)
        shutil.copytree(orig_src, orig_dst)
        print(f"garage-originals: {orig_src} -> {orig_dst}")
    pack = PACKS / kit
    if not (pack / "kit.json").is_file():
        sys.exit(f"ERRO: conversao nao gerou {pack}/kit.json")
    run(["python3", "conversao/validar_pack.py", str(pack)], cwd=ROOT)


def pack(kit):
    DIST.mkdir(exist_ok=True)
    out = DIST / f"opendrums-pack-{kit}.tar.zst"
    members = [kit] + (["garage-originals"] if kit == "garage-kit" else [])
    for m in members:
        if not (PACKS / m).is_dir():
            sys.exit(f"ERRO: {PACKS / m} nao existe; rode convert antes")
    run(["tar", "--zstd", "-cf", str(out), "-C", str(PACKS), *members])
    size = out.stat().st_size
    print(f"{out.name}: {size} bytes ({size / 1e6:.1f} MB)")
    if size > SPLIT_BYTES:
        run(["split", "-b", str(SPLIT_BYTES), "-d", str(out),
             str(out) + ".part"])
        out.unlink()
        for p in sorted(DIST.glob(out.name + ".part*")):
            print(f"  {p.name}: {p.stat().st_size} bytes")


def ensure_canonical_link():
    """Sem ~/workspace/opendrums (runner), aponta-o para o checkout,
    para os conversores lerem/escreverem no mesmo lugar que este
    script baixa (fontes/) e valida/empacota (packs/)."""
    if CANONICAL.is_dir():
        return
    CANONICAL.parent.mkdir(parents=True, exist_ok=True)
    if CANONICAL.is_symlink() or CANONICAL.exists():
        CANONICAL.unlink()
    CANONICAL.symlink_to(ROOT, target_is_directory=True)
    print(f"symlink {CANONICAL} -> {ROOT}")


def main(argv):
    ensure_canonical_link()
    if len(argv) < 2 or argv[1] == "list":
        print("\n".join(sorted(KITS)))
        return 0
    action, kit = argv[1], argv[2] if len(argv) > 2 else None
    if kit not in KITS:
        sys.exit(f"kit desconhecido: {kit} (use: {', '.join(sorted(KITS))})")
    if action in ("fetch", "all"):
        fetch(kit)
    if action in ("convert", "all"):
        convert(kit)
    if action in ("pack", "all"):
        pack(kit)
    if action not in ("fetch", "convert", "pack", "all"):
        sys.exit(f"acao desconhecida: {action}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
