#!/usr/bin/env python3
"""OpenDrums — pos-processo de sprite: recorte, mascara de hit-test, sombra, manifesto.

Uso compativel (prova v1):
  postprocess.py <render.png> <slot> <saida-dir> [--canvas 1280x720]
Uso lote novo (padrao visual aprovado pela frente visual):
  postprocess.py <render.png> <slot> <saida-dir> --kit rusty --peca tom22 \
      --diametro 22 --canonico 16 [--nome floor-tom22@2x.png] [--origem holdout-v2]
  postprocess.py <render.png> bg <saida-dir> --sala clube --camada bg
  postprocess.py <render.png> fg <saida-dir> --sala clube --camada fg

Entrada: render transparente (master 2x = 2560x1440), full-frame ou recortado
na regiao da peca (sidecar <render>.json do export_sprites.py diz onde a
regiao fica no canvas). Saidas: sprite recortado, <base>-hitmask.png (1/4 do
canvas, auditoria; a UI deriva do alfa em runtime), <base>-sombra.png e
entrada em manifesto.json com offset/tamanho/centro/raio em fracao do canvas
@1x, escala de tamanho real (diametro/canonico) e estatisticas de alfa.
Chave do manifesto: "<kit>/<peca>" (ou "bg/<sala>", "fg/<sala>"); sem --kit,
a chave e o slot (compatibilidade com a prova). Placeholder nunca entra aqui:
sem render, a peca fica nomeada em placeholders.json (validate.py).
"""
import json, os, sys
from PIL import Image, ImageFilter

ALFA_RECORTE = 90          # ~0,35 x 255: mesmo limiar do hit-test
PISO_RUIDO = 16            # ruido de alfa do holdout (provado 28/12)


def opt(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def alfa_stats(alfa):
    """Estatisticas via histograma (leve: nao varre pixel a pixel em Python)."""
    hist = alfa.histogram()
    total = alfa.width * alfa.height
    opaco = sum(hist[ALFA_RECORTE + 1:])
    semi = sum(hist[17:ALFA_RECORTE + 1])
    return {
        "alfaMaximo": max(i for i, n in enumerate(hist) if n),
        "coberturaAlfaRegiao": round(opaco / total, 4) if total else 0,
        "semiTransparentePct": round(100.0 * semi / total, 2) if total else 0,
    }


def centroide_alfa(alfa):
    """Centroide do alfa em miniatura 1/4 (pivo aproximado p/ balanco/pulso)."""
    mini = alfa.resize((max(1, alfa.width // 4), max(1, alfa.height // 4)),
                       Image.BILINEAR)
    px = mini.load()
    sx = sy = sw = 0.0
    for y in range(mini.height):
        for x in range(mini.width):
            w = px[x, y]
            if w > ALFA_RECORTE:
                sx += x * w; sy += y * w; sw += w
    if not sw:
        return [0.5, 0.5]
    return [round(sx / sw / mini.width, 4), round(sy / sw / mini.height, 4)]


def main():
    if len(sys.argv) < 4 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); return 2 if len(sys.argv) < 4 else 0
    src, slot, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
    canvas = (1280, 720)
    if "--canvas" in sys.argv:
        canvas = tuple(int(v) for v in opt("--canvas").split("x"))
    kit, peca, sala = opt("--kit"), opt("--peca"), opt("--sala")
    camada = opt("--camada", "peca")            # peca | bg | fg
    diametro = float(opt("--diametro")) if opt("--diametro") else None
    canonico = float(opt("--canonico")) if opt("--canonico") else None
    origem = opt("--origem", "holdout")
    os.makedirs(outdir, exist_ok=True)
    im = Image.open(src).convert("RGBA")

    regiao = {"x0": 0.0, "x1": 1.0, "y0DeCima": 0.0, "y1DeCima": 1.0}
    sidecar = {}
    if os.path.exists(src + ".json"):
        sidecar = json.load(open(src + ".json"))
        regiao = sidecar.get("regiaoFracaoCanvas", regiao)
        kit = kit or sidecar.get("kit"); peca = peca or sidecar.get("peca")
        sala = sala or sidecar.get("sala")
        if diametro is None and sidecar.get("diametroPol"):
            diametro = float(sidecar["diametroPol"])

    if camada == "bg":
        nome = opt("--nome", f"sala-{sala}@2x.jpg")
        im.convert("RGB").save(os.path.join(outdir, nome), quality=88)
        chave = f"bg/{sala}"
        entrada = {"arquivo": nome, "tipo": "bg", "sala": sala, "origem": origem,
                   "tamanhoPx": list(im.size),
                   "bytes": os.path.getsize(os.path.join(outdir, nome))}
    else:
        alfa = im.getchannel("A").point(
            lambda a: 0 if a <= PISO_RUIDO else int((a - PISO_RUIDO) * 255 / (255 - PISO_RUIDO)))
        im.putalpha(alfa)
        bbox = alfa.point(lambda a: 255 if a > ALFA_RECORTE else 0).getbbox()
        if not bbox:
            sys.exit("sprite vazio: alfa todo zero (render errado ou peca fora da regiao)")
        pad = 4
        bbox_pad = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                    min(im.width, bbox[2] + pad), min(im.height, bbox[3] + pad))
        recorte = im.crop(bbox_pad)
        if opt("--nome"):
            nome = opt("--nome")
        elif camada == "fg":
            nome = f"sala-{sala}@2x.png"
        elif peca:
            nome = f"{slot}-{peca}@2x.png"
        else:
            nome = f"{slot}.png"                # compatibilidade prova v1
        recorte.save(os.path.join(outdir, nome), optimize=True)
        base = nome[:-4] if nome.endswith(".png") else nome

        # Mascara de hit-test: alfa > 0,35, 1/4 do canvas @1x (auditoria).
        mask_regiao = alfa.point(lambda a: 255 if a > ALFA_RECORTE else 0)
        mask = Image.new("L", (canvas[0] // 4, canvas[1] // 4), 0)
        mw = max(1, round((regiao["x1"] - regiao["x0"]) * canvas[0] / 4))
        mh = max(1, round((regiao["y1DeCima"] - regiao["y0DeCima"]) * canvas[1] / 4))
        mask.paste(mask_regiao.resize((mw, mh), Image.LANCZOS),
                   (round(regiao["x0"] * canvas[0] / 4),
                    round(regiao["y0DeCima"] * canvas[1] / 4)))
        mask = mask.point(lambda a: 255 if a > 127 else 0)
        mask.save(os.path.join(outdir, f"{base}-hitmask.png"), optimize=True)

        # Sombra de contato: silhueta borrada proporcional ao sprite.
        sombra = Image.new("RGBA", recorte.size, (0, 0, 0, 0))
        blur = max(2, round(recorte.width * 0.04))
        sil = recorte.getchannel("A").point(lambda a: int(a * 0.45)).filter(
            ImageFilter.GaussianBlur(blur))
        sombra.putalpha(sil)
        sombra.save(os.path.join(outdir, f"{base}-sombra.png"), optimize=True)

        def frac_x(px): return regiao["x0"] + px / im.width * (regiao["x1"] - regiao["x0"])
        def frac_y(py): return regiao["y0DeCima"] + py / im.height * (regiao["y1DeCima"] - regiao["y0DeCima"])
        offset = [round(frac_x(bbox_pad[0]), 5), round(frac_y(bbox_pad[1]), 5)]
        tamanho = [round(recorte.width / im.width * (regiao["x1"] - regiao["x0"]), 5),
                   round(recorte.height / im.height * (regiao["y1DeCima"] - regiao["y0DeCima"]), 5)]
        centro_rel = centroide_alfa(recorte.getchannel("A"))
        chave = (f"fg/{sala}" if camada == "fg"
                 else f"{kit}/{peca}" if kit and peca else slot)
        entrada = {
            "arquivo": nome, "tipo": camada, "slot": slot, "kit": kit,
            "peca": peca, "sala": sala, "origem": origem,
            "tamanhoPx": list(recorte.size),
            "offsetFracaoCanvas": offset, "tamanhoFracaoCanvas": tamanho,
            "centroFracaoCanvas": [round(offset[0] + centro_rel[0] * tamanho[0], 5),
                                   round(offset[1] + centro_rel[1] * tamanho[1], 5)],
            "raioFracaoCanvas": [round(tamanho[0] / 2, 5), round(tamanho[1] / 2, 5)],
            "pivoRelativoSprite": centro_rel,
            "diametroPol": diametro, "diametroCanonicoPol": canonico,
            "diametroAssumido": diametro is None,
            "escalaTamanhoReal": (round(diametro / canonico, 4)
                                  if diametro and canonico else None),
            "tocaBordaRecorte": bool(bbox[0] <= 0 or bbox[1] <= 0
                                     or bbox[2] >= im.width or bbox[3] >= im.height),
            "bytesPng": os.path.getsize(os.path.join(outdir, nome)),
        }
        entrada.update(alfa_stats(alfa))

    manifesto_path = os.path.join(outdir, "manifesto.json")
    manifesto = (json.load(open(manifesto_path)) if os.path.exists(manifesto_path)
                 else {"schema": 2, "canvas1x": list(canvas), "sprites": {}})
    manifesto.setdefault("sprites", {})[chave] = entrada
    json.dump(manifesto, open(manifesto_path, "w"), indent=1, ensure_ascii=False)
    print(json.dumps({chave: entrada}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
