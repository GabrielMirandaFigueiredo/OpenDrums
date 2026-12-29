"""Compoe a tela Mixer v5 (v4 aprovada + logo Yaguarete na barra superior): strips renderizadas (seeds variadas = desgaste
nao padronizado), laterais de madeira com veio procedural, fita crepe com
nome escrito a caneta embaixo de cada strip."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, random, math
import numpy as np

BASE = os.path.expanduser("~/workspace/opendrums/mixer")
SPR = os.path.join(BASE, "sprites-v4")
rng = random.Random(42)

names = ["Kick", "Snare", "Tom 1", "Tom 2", "Floor", "HiHat", "Crash", "Ride"]
buses = ["Comp", "Reverb", "Master"]
labels = names + buses

strips = []
for i in range(len(labels)):
    seed_cycle = [1, 2, 3]
    p = os.path.join(SPR, f"strip-v4-seed{seed_cycle[i % len(seed_cycle)]}.png")
    if not os.path.exists(p):
        p = os.path.join(SPR, "strip-v4-seed7.png")
    s = Image.open(p).convert("RGBA")
    s = s.crop(s.getbbox())
    strips.append(s)

SH = 920
strips = [s.resize((int(s.width * SH / s.height), SH), Image.LANCZOS) for s in strips]
SW = strips[0].width
wood, top = 0, 66  # sem lateral de madeira (Gabriel 28/12 15:16)
W = wood * 2 + SW * len(labels) + 6
H = top + SH + 14

# fundo escuro de estudio com vinheta
img = Image.new("RGB", (W, H), (18, 17, 16))

def wood_panel(w, h, seed):
    r = np.random.default_rng(seed)
    x = np.linspace(0, 1, w)[None, :].repeat(h, 0)
    y = np.linspace(0, 1, h)[:, None].repeat(w, 1)
    warp = np.sin(y * 9 + r.normal(0, 1)) * 0.012 + np.sin(y * 23) * 0.005
    grain = 0.5 + 0.5 * np.sin((x + warp) * 46 + np.sin(y * 4) * 2.2)
    grain = grain ** 1.6
    streak = r.normal(0, 0.05, (h, w)).cumsum(0) / 60.0
    v = 0.55 + 0.45 * grain + streak
    # paleta nogueira do Mr. M
    dark = np.array([30, 16, 8]); mid = np.array([92, 54, 28]); lite = np.array([122, 80, 46])
    rgb = np.where(v[..., None] < 0.6,
                   dark + (mid - dark) * (v[..., None] / 0.6),
                   mid + (lite - mid) * ((v[..., None] - 0.6) / 0.4))
    # brilho de verniz gasto: faixa suave de luz
    sheen = np.exp(-((x - 0.35) ** 2) / 0.03) * 22
    rgb = np.clip(rgb + sheen[..., None], 0, 255).astype(np.uint8)
    return Image.fromarray(rgb, "RGB")

img.paste(wood_panel(wood, H, 11), (0, 0))
img.paste(wood_panel(wood, H, 23), (W - wood, 0))

d = ImageDraw.Draw(img)
d.rectangle([wood, 0, W - wood, top], fill=(14, 14, 16))
f_top = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 25)
# Logo Yaguarete (rosto da onca dourado do Mr. M) na barra superior, ao
# lado das abas (escolha de Gabriel 28/12 15:20). Alfa extraido do fundo
# preto por luminancia, cor dourada original preservada.
logo_src = Image.open(os.path.expanduser(
    "~/workspace/minimoog-vst3/docs/logo/logo-opcao1.png")).convert("RGB")
la = np.asarray(logo_src).astype(np.float32)
lum = la.max(axis=2)
alpha = np.clip((lum - 18) * 255.0 / 90.0, 0, 255).astype(np.uint8)
logo = Image.fromarray(np.dstack([np.asarray(logo_src), alpha]), "RGBA")
logo = logo.crop(logo.getbbox())
logo_h = 52
logo = logo.resize((int(logo.width * logo_h / logo.height), logo_h), Image.LANCZOS)
img.paste(logo, (wood + 14, (top - logo_h) // 2), logo)
d.text((wood + 14 + logo.width + 16, 19), "Kit    Grooves    Mixer    Settings", font=f_top, fill=(232, 222, 200))
d.text((W - wood - 320, 19), "Sala Grande  ●━━○", font=f_top, fill=(238, 178, 88))

hand = os.path.join(BASE, "fonts", "Caveat-Bold.ttf")

def tape_label(text, w, seed):
    """Fita crepe: bege amarelado, bordas rasgadas, textura, nome a caneta."""
    r = random.Random(seed)
    h = 36
    t = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
    td = ImageDraw.Draw(t)
    # poligono com bordas irregulares (rasgo)
    pts = []
    for i in range(9):
        pts.append((4 + i * w / 8, 4 + r.uniform(-2.5, 2.5)))
    for i in range(8, -1, -1):
        pts.append((4 + i * w / 8, 4 + h + r.uniform(-2.5, 2.5)))
    tone = (214 + r.randint(-10, 8), 198 + r.randint(-10, 6), 158 + r.randint(-12, 4), 242)
    td.polygon(pts, fill=tone)
    # fibras e manchas da fita
    for _ in range(70):
        fx, fy = r.uniform(4, w + 4), r.uniform(4, h + 4)
        c = (tone[0] + r.randint(-26, 18), tone[1] + r.randint(-24, 14), tone[2] + r.randint(-20, 10), 90)
        td.line([(fx, fy), (fx + r.uniform(2, 7), fy + r.uniform(-1, 1))], fill=c, width=1)
    for _ in range(5):  # sujeira de estudio
        fx, fy = r.uniform(6, w), r.uniform(6, h)
        td.ellipse([fx, fy, fx + r.uniform(4, 14), fy + r.uniform(2, 5)], fill=(120, 100, 70, 26))
    # nome a caneta esferografica azul-preta, leve tremida
    size = 34 if len(text) <= 6 else 29
    f = ImageFont.truetype(hand, size)
    tw = td.textlength(text, font=f)
    tx, ty = (w + 8 - tw) / 2, (h + 8 - size) / 2 - 4
    ink = (28, 32, 74, 235)
    for dx, dy in [(0, 0)]:
        td.text((tx + dx, ty + dy), text, font=f, fill=ink)
    t = t.rotate(r.uniform(-1.6, 1.6), resample=Image.BICUBIC, expand=True)
    return t

x = wood
for i, (s, label) in enumerate(zip(strips, labels)):
    img.paste(s, (x, top), s)
    if i >= len(names):
        dd = ImageDraw.Draw(img)
        dd.rectangle([x, top, x + SW - 1, top + SH - 1], outline=(238, 178, 88), width=2)
    tape = tape_label(label, SW - 14, seed=100 + i * 17)
    img.paste(tape, (x + (SW - tape.width) // 2, top + SH - tape.height - 6), tape)
    x += SW

# vinheta suave
vig = Image.new("L", (W, H), 0)
vd = ImageDraw.Draw(vig)
vd.ellipse([-W * 0.25, -H * 0.35, W * 1.25, H * 1.35], fill=255)
vig = vig.filter(ImageFilter.GaussianBlur(120))
black = Image.new("RGB", (W, H), (6, 6, 7))
img = Image.composite(img, black, vig.point(lambda v: int(90 + v * 0.65)))

out = os.path.join(BASE, "mixer-realista-v5.png")
img.save(out)
print(out, img.size)
