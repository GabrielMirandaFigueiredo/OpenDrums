#!/usr/bin/env python3
"""Gera as camadas da tela Kit (correcao v0.1.6, frente Otto/Luzia):

  fundos/bg-<sala>.jpg        sala SEM kit (render Cycles com_kit=False)
  camadas/<kit>-<slot>.png    sprite da peca recortado da cena do kit
  camadas/<kit>-hardware.png  estantes/mics/banquinho/extras (diff vs
                              fundo da Sala Grande, menos as pecas)
  camadas/<kit>-frente.png    banquinho/pedais (desenhado na frente)
  manifesto.json (schema 2)   geometria POR KIT em fracoes do canvas

Causa dos 3 bugs do Gabriel na v0.1.6:
 1) cenario trocava o kit: a cena era um render unico kit-x-sala; fora
    da Sala Grande mostrava o Studio. Agora compoe fundo da sala +
    camadas do kit vigente, em qualquer sala.
 2) animacao bugando: o sprite animava POR CIMA da peca assada na cena
    (fantasma duplicado + escala fixa 1.02 com pop). Agora a peca so
    existe como sprite; anima a propria camada.
 3) hitbox dos pratos fora: o manifesto antigo tinha UMA geometria
    (cena v2, pratos altos/longe) p/ todos os kits. Agora centro/raio/
    mascara alfa vem da projecao da configuracao 3D de cada kit
    (blender/cena_kits.py + cena_sala_grande_v2.py p/ o Studio),
    mesma camera de todas as cenas: pos (0.05,-3.15,1.42), alvo
    (0.08,2.2,0.92), lente 27mm. Peca ausente no kit (ex.: crash2 do
    Garage, tom2 do Jazz) nao tem sprite nem hitbox.

Uso:
  python3 gerar-camadas-kit.py --cenas <dir com kit-*.jpg> \
      --fundos <dir com bg-<sala>.png> --out <assets/kit-real>
Os fundos sao renders Blender (Cycles, OIDN):
  salas:  cena_salas.montar(sala, com_kit=False) + renderizar(...)
  sala-grande: kit-studio.blend escondendo objetos do kit/hardware.
Saida em .b64 (padrao do repo) + manifesto.json em texto.
"""
import argparse, base64, io, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1600, 900          # resolucao de trabalho das camadas (1.25x)
CAM = np.array([0.05, -3.15, 1.42]); TGT = np.array([0.08, 2.2, 0.92])
F = TGT - CAM; F /= np.linalg.norm(F)
R = np.cross(F, [0, 0, 1]); R /= np.linalg.norm(R); U = np.cross(R, F)

def proj(p):
    d = np.asarray(p, float) - CAM; z = d @ F
    return np.array([(640 + 960 * (d @ R) / z) / 1280,
                     (360 - 960 * (d @ U) / z) / 720])

def circle(centre, radius, normal, n=96):
    normal = np.asarray(normal, float); normal /= np.linalg.norm(normal)
    a = np.cross(normal, [0, 0, 1])
    if np.linalg.norm(a) < 1e-6: a = np.array([1., 0, 0])
    a /= np.linalg.norm(a); b = np.cross(normal, a)
    return [np.asarray(centre, float) + radius * (math.cos(t) * a + math.sin(t) * b)
            for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]

def ellipse(pts):
    pp = np.array([proj(p) for p in pts])
    return pp.mean(axis=0), (pp.max(axis=0) - pp.min(axis=0)) / 2

def cymbal_geom(centre, d, tilt):
    tx, ty, tz = tilt
    Rx = np.array([[1, 0, 0], [0, math.cos(tx), -math.sin(tx)],
                   [0, math.sin(tx), math.cos(tx)]])
    Ry = np.array([[math.cos(ty), 0, math.sin(ty)], [0, 1, 0],
                   [-math.sin(ty), 0, math.cos(ty)]])
    Rz = np.array([[math.cos(tz), -math.sin(tz), 0],
                   [math.sin(tz), math.cos(tz), 0], [0, 0, 1]])
    n = Rz @ Ry @ Rx @ np.array([0, 0, 1.])
    return ellipse(circle(centre, d / 2, n))

def drum_geom(centre, d, depth, tilt_x):
    axis = np.array([0, -math.sin(tilt_x), math.cos(tilt_x)])
    top = np.asarray(centre, float) + axis * depth / 2
    bot = np.asarray(centre, float) - axis * depth / 2
    ct, rt = ellipse(circle(top, d / 2, axis))
    cb, rb = ellipse(circle(bot, d / 2, axis))
    return ct, rt, cb, rb

# ---- configuracao 3D por kit (espelho de blender/cena_kits.py) ----
# kick(d,prof) toms[(d,prof)] floors[(d,prof)] snare(d,prof) extras
KITS = {
 "studio":  dict(kick=(0.56,0.46), toms=[(0.30,0.22),(0.33,0.24)],
                 floors=[(0.36,0.36),(0.41,0.40)], snare=(0.356,0.14), extras=[]),
 "arena":   dict(kick=(0.61,0.46), toms=[(0.28,0.21),(0.305,0.23),(0.33,0.25)],
                 floors=[(0.41,0.38),(0.46,0.42)], snare=(0.356,0.165), extras=[]),
 "rusty":   dict(kick=(0.56,0.42), toms=[(0.30,0.24),(0.33,0.26)],
                 floors=[(0.38,0.38),(0.43,0.42)], snare=(0.356,0.165), extras=[]),
 "unruly":  dict(kick=(0.56,0.42), toms=[(0.30,0.23),(0.33,0.25)],
                 floors=[(0.38,0.38),(0.43,0.42)], snare=(0.356,0.14), extras=[]),
 "jazz":    dict(kick=(0.46,0.36), toms=[(0.25,0.20)],
                 floors=[(0.33,0.33)], snare=(0.33,0.127), extras=[]),
 "brushes": dict(kick=(0.46,0.36), toms=[(0.25,0.20),(0.28,0.22)],
                 floors=[(0.36,0.36)], snare=(0.356,0.14), extras=["brushes"]),
 "metal":   dict(kick=(0.56,0.46), toms=[(0.28,0.22),(0.305,0.24)],
                 floors=[(0.38,0.38),(0.43,0.42)], snare=(0.356,0.165),
                 extras=["double_pedal","extra_cymbals"]),
 "extreme": dict(kick=(0.58,0.46), toms=[(0.30,0.24),(0.33,0.26)],
                 floors=[(0.41,0.40),(0.46,0.44)], snare=(0.356,0.19),
                 extras=["china","splash"]),
 "naked":   dict(kick=(0.56,0.42), toms=[(0.30,0.22),(0.33,0.24)],
                 floors=[(0.36,0.36),(0.41,0.40)], snare=(0.356,0.14), extras=[]),
 "vintage": dict(kick=(0.51,0.36), toms=[(0.28,0.21),(0.305,0.23)],
                 floors=[(0.36,0.36),(0.41,0.40)], snare=(0.356,0.14), extras=[]),
 "garage":  dict(kick=(0.457,0.36), toms=[(0.305,0.23)],
                 floors=[(0.356,0.36)], snare=(0.356,0.127), extras=["reduced"]),
}
SLOTS = ["kick","snare","tom1","tom2","tom3","floor","hihat","crash1","crash2","ride"]
Z = dict(kick=30, snare=60, tom1=40, tom2=41, tom3=45, floor=50,
         hihat=55, crash1=20, crash2=18, ride=34)

def kit_pieces(kit):
    """slot -> (tipo, centro3d, d, prof/tilt) das pecas VISIVEIS do kit."""
    cfg = KITS[kit]; out = {}
    kd, kdep = cfg["kick"]
    if kit == "studio":
        out["kick"] = ("kick", (0.05, 0.24, 0.29), kd, kdep)
        tom_xy = [(-0.15,0.20),(0.19,0.22)]; tom_z = [0.70,0.71]
        floor_xy = [(0.56,-0.08),(0.94,-0.34)]; floor_z = [0.45,0.46]
    else:
        ky, kz = 0.02 + kdep/2, kd/2 + 0.01
        out["kick"] = ("kick", (0.05, ky, kz), kd, kdep)
        tom_xy = {1:[(-0.14,0.16)], 2:[(-0.15,0.20),(0.19,0.22)],
                  3:[(-0.35,0.24),(-0.02,0.29),(0.33,0.24)]}[len(cfg["toms"])]
        tom_z = [max(0.60, kz + kd/2 + 0.09)] * len(cfg["toms"])
        floor_xy = {1:[(0.52,-0.12)], 2:[(0.56,-0.08),(0.94,-0.34)]}[len(cfg["floors"])]
        floor_z = [f[1]/2 + 0.09 for f in cfg["floors"]]
    sd, sdep = cfg["snare"]
    out["snare"] = ("drum", (-0.43,-0.30,0.56), sd, (sdep, 0.10))
    # tons suspensos -> tom1, tom2, tom3 (3o tom do Arena)
    for i, ((td, tdep), (tx, ty)) in enumerate(zip(cfg["toms"], tom_xy)):
        out[["tom1","tom2","tom3"][i]] = ("drum", (tx,ty,tom_z[i]), td, (tdep,0.38))
    # surdos -> tom3/floor; surdo unico -> floor (tom3 ausente).
    # Arena (3 tons + 2 surdos): Surdo1 fica na camada hardware (sem slot).
    if len(cfg["floors"]) == 1:
        fd, fdep = cfg["floors"][0]
        out["floor"] = ("drum", (*floor_xy[0], floor_z[0]), fd, (fdep,0.06))
    elif len(cfg["toms"]) < 3:
        for slot, (fd, fdep), xy, fz in zip(["tom3","floor"], cfg["floors"],
                                            floor_xy, floor_z):
            out[slot] = ("drum", (*xy, fz), fd, (fdep,0.06))
    else:
        fd, fdep = cfg["floors"][1]
        out["floor"] = ("drum", (*floor_xy[1], floor_z[1]), fd, (fdep,0.06))
    # pratos (posicoes de cena_kits.py; Studio = padrao)
    low = kit in ("jazz","brushes","vintage","garage")
    out["hihat"] = ("hihat", (-0.76,-0.38,0.78), 0.36, (0.05,0.03,0))
    crash_l = (-0.52,0.02,0.98) if low else (-0.56,0.08,1.04)
    out["crash1"] = ("cymbal", crash_l, 0.43, (0.34,0.14,0))
    if kit in ("jazz","garage"):
        ride, ride_d = (0.62,-0.16,0.88), (0.46 if kit=="garage" else 0.51)
    elif low:
        ride, ride_d = (0.70,-0.12,0.90), 0.51
    else:
        ride, ride_d = (0.76,-0.06,0.94), 0.51
    out["ride"] = ("cymbal", ride, ride_d, (0.30,-0.16,0))
    if "reduced" not in cfg["extras"]:       # Garage nao tem crash direito
        if kit == "jazz":   crash_r = (0.26,0.18,1.00)
        elif low:           crash_r = (0.32,0.26,1.04)
        else:               crash_r = (0.36,0.32,1.10)
        out["crash2"] = ("cymbal", crash_r, 0.40, (0.38,-0.08,0))
    return out

def mask_for(kind, centre, d, extra):
    """Mascara alfa (W x H) + centro/raio da zona de articulacao."""
    m = Image.new("L", (W, H), 0); dr = ImageDraw.Draw(m)
    def ell(c, r, grow=1.0):
        dr.ellipse([(c[0]-r[0]*grow)*W, (c[1]-r[1]*grow)*H,
                    (c[0]+r[0]*grow)*W, (c[1]+r[1]*grow)*H], fill=255)
    if kind in ("cymbal", "hihat"):
        c, r = cymbal_geom(centre, d, extra)
        ell(c, r, 1.015)
        if kind == "hihat":   # prato de baixo + vareta
            c2, r2 = cymbal_geom((centre[0], centre[1], 0.745), d,
                                 (math.pi-0.05, 0.03, 0))
            ell(c2, r2, 1.015)
            dr.rectangle([(c[0]-0.002)*W, (c[1]-0.055)*H,
                          (c[0]+0.002)*W, (c[1]+0.01)*H], fill=255)
        else:                 # feltro/borboleta acima do sino
            dr.ellipse([(c[0]-0.008)*W, (c[1]-r[1]-0.022)*H,
                        (c[0]+0.008)*W, (c[1]-r[1]+0.012)*H], fill=255)
        return m, c, r
    if kind == "kick":
        depth = extra
        front = (centre[0], centre[1]-depth/2, centre[2])
        back = (centre[0], centre[1]+depth/2, centre[2])
        cf, rf = ellipse(circle(front, d/2, (0,-1,0)))
        cb, rb = ellipse(circle(back, d/2, (0,-1,0)))
        dr.polygon([(cf[0]-rf[0])*W,(cf[1])*H,(cb[0]-rb[0])*W,(cb[1])*H,
                    (cb[0]+rb[0])*W,(cb[1])*H,(cf[0]+rf[0])*W,(cf[1])*H], fill=255)
        ell(cb, rb, 1.01); ell(cf, rf, 1.025)   # aro + canoas
        return m, cf, rf
    depth, tilt = extra
    ct, rt, cb, rb = drum_geom(centre, d, depth, tilt)
    grow = 1.07               # canoas/parafusos fora do casco
    dr.polygon([(ct[0]-rt[0]*grow)*W, ct[1]*H, (cb[0]-rb[0]*grow)*W, cb[1]*H,
                (cb[0]+rb[0]*grow)*W, cb[1]*H, (ct[0]+rt[0]*grow)*W, ct[1]*H],
               fill=255)
    ell(cb, rb, grow); ell(ct, rt, grow)
    return m, ct, rt

def save_b64(img, path, fmt, **kw):
    buf = io.BytesIO(); img.save(buf, fmt, **kw)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".b64", "w") as fh:
        fh.write(base64.b64encode(buf.getvalue()).decode())
    return len(buf.getvalue())

def crop_layer(scene_rgb, alpha):
    """Recorta bbox do alfa; devolve (img RGBA, rect em fracoes)."""
    bbox = alpha.getbbox()
    if bbox is None: return None, None
    img = scene_rgb.convert("RGBA"); img.putalpha(alpha)
    img = img.crop(bbox)
    arr = np.asarray(img).copy()
    arr[arr[..., 3] < 10, :3] = 0   # RGB sob alfa ~0 so infla o PNG
    img = Image.fromarray(arr)
    w, h = alpha.size
    rect = [bbox[0]/w, bbox[1]/h, (bbox[2]-bbox[0])/w, (bbox[3]-bbox[1])/h]
    return img, rect

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cenas", required=True)
    ap.add_argument("--fundos", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pular-sprites", action="store_true",
                    help="reusa sprites ja gerados (so fundos/hardware)")
    ap.add_argument("--pular-fundos", action="store_true",
                    help="reusa fundos ja gerados (so hardware/manifesto)")
    args = ap.parse_args()
    rooms = ["seco","garagem","estudio-pequeno","estudio-principal",
             "clube","sala-grande","igreja","estadio"]
    manifesto = {"schema": 2, "canvas": [1280, 720],
                 "nota": "camadas: fundo da sala (sem kit) + hardware + "
                         "sprites por kit/slot; geometria projetada da "
                         "config 3D de cada kit (gerar-camadas-kit.py)",
                 "fundos": {}, "kits": {}}
    total = 0
    for room in rooms:
        if args.pular_fundos:
            manifesto["fundos"][room] = f"fundos/bg-{room}.jpg"
            continue
        # Fundo final: cena HD da sala (com o Studio) com a area do kit
        # substituida pelo render sem kit. O render local nao tem OIDN
        # (build sem OpenImageDenoiser): samples baixos + mediana, e a
        # area ruidosa fica quase toda atras do kit composto.
        bg = Image.open(os.path.join(args.fundos, f"bg-{room}.png")).convert("RGB")
        bg = bg.resize((1280, 720), Image.LANCZOS)
        cena_nome = "kit-studio.jpg" if room == "sala-grande" else f"sala-{room}.jpg"
        cena = Image.open(os.path.join(args.cenas, cena_nome)).convert("RGB")
        cena = cena.resize((1280, 720), Image.LANCZOS)
        diff = np.abs(np.asarray(cena).astype(np.int16)
                      - np.asarray(bg).astype(np.int16)).max(axis=2)
        mask = Image.fromarray(
            (np.clip((diff.astype(np.float32) - 16) / 36.0, 0, 1) * 255)
            .astype(np.uint8)).filter(ImageFilter.MaxFilter(9)) \
                             .filter(ImageFilter.GaussianBlur(3))
        bg_soft = Image.blend(bg, bg.filter(ImageFilter.MedianFilter(5))
                                     .filter(ImageFilter.GaussianBlur(1.0)), 0.75)
        bg = Image.composite(bg_soft, cena, mask)
        n = save_b64(bg, os.path.join(args.out, "fundos", f"bg-{room}.jpg"),
                     "JPEG", quality=90)
        manifesto["fundos"][room] = f"fundos/bg-{room}.jpg"; total += n
        print(f"fundo {room}: {n//1024} KB")
    bg_sg = Image.open(os.path.join(args.fundos, "bg-sala-grande.png")) \
                 .convert("RGB").resize((W, H), Image.LANCZOS)
    bg_arr = np.asarray(bg_sg).astype(np.int16)

    for kit in list(KITS) + ["percussao"]:
        scene = Image.open(os.path.join(args.cenas, f"kit-{kit}.jpg")) \
                     .convert("RGB").resize((W, H), Image.LANCZOS)
        entry = {"slots": {}}
        pieces_mask = Image.new("L", (W, H), 0)
        if kit != "percussao":
            for slot, (kind, centre, d, extra) in kit_pieces(kit).items():
                mask, c, r = mask_for(kind, centre, d, extra)
                mask = mask.filter(ImageFilter.GaussianBlur(1.2))
                pieces_mask = Image.fromarray(np.maximum(
                    np.asarray(pieces_mask), np.asarray(mask)))
                img, rect = crop_layer(scene, mask)
                if not args.pular_sprites:
                    n = save_b64(img, os.path.join(
                        args.out, "camadas", f"{kit}-{slot}.png"), "PNG")
                    total += n
                entry["slots"][slot] = {
                    "arquivo": f"camadas/{kit}-{slot}.png", "presente": True,
                    "rect": [round(v,5) for v in rect],
                    "centro": [round(float(c[0]),5), round(float(c[1]),5)],
                    "raio": [round(float(r[0]),5), round(float(r[1]),5)],
                    "z": Z[slot]}
            for slot in SLOTS:
                entry["slots"].setdefault(slot, {"presente": False, "z": Z[slot]})
        # hardware/frente: diff contra o fundo da Sala Grande. Ganho por
        # canal casado nos pixels de diff baixo (a cena HD e o render
        # local diferem em exposicao/ruido; sem isso o alfa vira um veu
        # da Sala Grande sobre qualquer sala) + limiar alto + regiao.
        scene_arr = np.asarray(scene).astype(np.float32)
        raw = np.abs(scene_arr - bg_arr).max(axis=2)
        quiet = raw < 24
        gain = np.ones(3, np.float32)
        if quiet.sum() > 1000:
            for ch in range(3):
                denom = bg_arr[..., ch][quiet].mean()
                if denom > 4:
                    gain[ch] = np.clip(
                        scene_arr[..., ch][quiet].mean() / denom, 0.8, 1.25)
        diff = np.abs(scene_arr - bg_arr * gain).max(axis=2)
        diff = np.asarray(Image.fromarray(
            np.clip(diff, 0, 255).astype(np.uint8))
            .filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)
        alpha = np.clip((diff - 34) / 52.0, 0, 1) ** 1.4 * 255
        region = Image.new("L", (W, H), 0); rd = ImageDraw.Draw(region)
        rd.ellipse([0.04*W, 0.16*H, 0.96*W, 1.06*H], fill=255)
        region = region.filter(ImageFilter.GaussianBlur(18))
        alpha = alpha * (np.asarray(region).astype(np.float32) / 255.0)
        alpha_img = Image.fromarray(alpha.astype(np.uint8)) \
                         .filter(ImageFilter.GaussianBlur(1.0))
        if kit != "percussao":
            # pecas sao sprites proprios: fora do hardware (dilatado)
            pm_arr = np.asarray(pieces_mask)
            dil = pm_arr.copy()
            for dy in (-4,-2,0,2,4):
                for dx in (-4,-2,0,2,4):
                    dil = np.maximum(dil, np.roll(np.roll(pm_arr, dy, 0), dx, 1))
            pm = Image.fromarray(dil)
            alpha_img = Image.fromarray(np.minimum(
                np.asarray(alpha_img), 255 - np.asarray(pm)))
        # frente: banquinho/pedais/baquetas (regiao inferior central)
        frente_mask = Image.new("L", (W, H), 0); fd = ImageDraw.Draw(frente_mask)
        fd.ellipse([0.30*W, 0.80*H, 0.52*W, 1.02*H], fill=255)   # banquinho
        fd.rectangle([0.44*W, 0.88*H, 0.56*W, H], fill=255)      # pedal bumbo
        fd.rectangle([0.56*W, 0.88*H, 0.82*W, H], fill=255)      # baquetas/toalha
        frente_alpha = Image.fromarray(np.minimum(
            np.asarray(alpha_img), np.asarray(frente_mask)))
        back_alpha = Image.fromarray(np.minimum(
            np.asarray(alpha_img), 255 - np.asarray(frente_mask)))
        # hardware/frente em 1280x720 (canvas base): estantes finas nao
        # precisam de 1.25x e o PNG fica bem menor.
        scene_hw = scene.resize((1280, 720), Image.LANCZOS)
        for name, a in (("hardware", back_alpha), ("frente", frente_alpha)):
            img, rect = crop_layer(scene_hw, a.resize((1280, 720),
                                                      Image.LANCZOS))
            if img is None: continue
            n = save_b64(img, os.path.join(
                args.out, "camadas", f"{kit}-{name}.png"), "PNG")
            total += n
            entry[name] = f"camadas/{kit}-{name}.png"
            entry[name + "Rect"] = [round(v,5) for v in rect]
            print(f"{kit}-{name}: {img.size} {n//1024} KB")
        manifesto["kits"][kit] = entry
        print(f"kit {kit}: {sum(1 for s in entry['slots'].values() if s.get('presente'))} pecas")
    with open(os.path.join(args.out, "manifesto.json"), "w") as fh:
        json.dump(manifesto, fh, indent=1, ensure_ascii=False)
    print(f"TOTAL assets: {total/1e6:.1f} MB (antes do b64)")

if __name__ == "__main__":
    main()
