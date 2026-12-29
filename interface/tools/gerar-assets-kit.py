#!/usr/bin/env python3
"""Gera os assets da tela Kit real a partir dos renders existentes.

Fontes (nada e renderizado aqui; Blender nao esta nesta VM):
- Cena Sala Grande v2 (blender/preview-sala-grande-v2.png, 1280x720):
  fundo do Studio/Sala Grande e origem dos sprites recortados dos 10 slots
  (mascara geometrica calibrada sobre a cena; NAO e o sprite holdout do
  pipeline, exceto a caixa, que usa o sprite real da prova).
- blender/kits/preview-kit-*.png: cena completa de cada kit na Sala Grande
  (troca de kit visivel) e variantes reais de caixa recortadas com a
  mascara alfa do sprite da prova (mesma camera/posicao, conferido).
- blender/salas/preview-sala-*.png: cena completa do kit Studio em cada
  sala (troca de sala visivel). Combinacao kit!=Studio x sala!=Sala Grande
  nao tem render: a UI nomeia esse placeholder, nao inventa imagem.
Saida: assets/kit-real/{cenas,sprites} + manifesto.json (fracoes do canvas
1280x720, z, centro/pivo e zonas p/ hit-testing, cf. SPRITES-HITTEST.md).
"""
import json, os
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.expanduser('~/workspace/opendrums')
OUT = os.path.join(ROOT, 'interface/assets/kit-real')
os.makedirs(f'{OUT}/cenas', exist_ok=True)
os.makedirs(f'{OUT}/sprites', exist_ok=True)
W, H = 1280, 720

# ---------------------------------------------------------------- cenas
cenas = {
    'kit-studio': 'blender/preview-sala-grande-v2.png',
    'kit-arena': 'blender/kits/preview-kit-arena.png',
    'kit-rusty': 'blender/kits/preview-kit-rusty.png',
    'kit-unruly': 'blender/kits/preview-kit-unruly.png',
    'kit-jazz': 'blender/kits/preview-kit-jazz.png',
    'kit-brushes': 'blender/kits/preview-kit-brushes.png',
    'kit-metal': 'blender/kits/preview-kit-metal.png',
    'kit-extreme': 'blender/kits/preview-kit-extreme.png',
    'kit-naked': 'blender/kits/preview-kit-naked.png',
    'kit-vintage': 'blender/kits/preview-kit-vintage.png',
    'kit-garage': 'blender/kits/preview-kit-garage.png',
    'kit-percussao': 'blender/preview-percussao-sala-grande.png',
    'sala-seco': 'blender/salas/preview-sala-seco.png',
    'sala-garagem': 'blender/salas/preview-sala-garagem.png',
    'sala-estudio-pequeno': 'blender/salas/preview-sala-estudio-pequeno.png',
    'sala-estudio-principal': 'blender/salas/preview-sala-estudio-principal.png',
    'sala-clube': 'blender/salas/preview-sala-clube.png',
    'sala-igreja': 'blender/salas/preview-sala-igreja.png',
    'sala-estadio': 'blender/salas/preview-sala-estadio.png',
}
for nome, rel in cenas.items():
    im = Image.open(os.path.join(ROOT, rel)).convert('RGB')
    if im.width < W:
        im = im.resize((W, H), Image.LANCZOS)
    im.save(f'{OUT}/cenas/{nome}.jpg', quality=84, optimize=True)

# ---------------------------------------------------------------- slots
# bbox/centro medidos na v2 (grounding visual + manifesto da caixa).
# tipo: drum (pele+casco), cymbal (elipse), kick (circulo).
SLOTS = [
    # id,        z, tipo,     bbox(x0,y0,x1,y1) px@1280x720, centro(cx,cy), headCy
    ('kick',     30, 'kick',   (549, 521, 721, 683), (635, 602), 602),
    ('snare',    60, 'drum',   (405, 500, 547, 610), (476, 540), 540),
    ('tom1',     40, 'drum',   (531, 423, 623, 527), (577, 445), 445),
    ('tom2',     40, 'drum',   (625, 415, 723, 527), (674, 438), 438),
    ('tom3',     45, 'drum',   (732, 495, 852, 645), (792, 522), 522),
    ('floor',    50, 'drum',   (856, 502, 1010, 686), (933, 535), 535),
    ('hihat',    55, 'cymbal', (267, 471, 401, 513), (334, 492), 492),
    ('crash1',   20, 'cymbal', (367, 316, 494, 370), (430, 343), 343),
    ('crash2',   20, 'cymbal', (684, 293, 791, 339), (737, 316), 316),
    ('ride',     35, 'cymbal', (805, 356, 961, 423), (883, 390), 390),
]

def mascara(tipo, bbox, head_cy):
    x0, y0, x1, y1 = bbox
    w, h = x1 - x0, y1 - y0
    m = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(m)
    cx, rx = w / 2, w / 2
    if tipo == 'kick':
        d.ellipse([0, 0, w - 1, h - 1], fill=255)
    elif tipo == 'cymbal':
        d.ellipse([0, 0, w - 1, h - 1], fill=255)
    else:
        ry = rx * 0.40
        hy = head_cy - y0
        d.polygon([(1, hy), (w - 2, hy), (w - 4, h - ry * 0.55),
                   (3, h - ry * 0.55)], fill=255)          # casco
        d.ellipse([0, hy - ry, w - 1, hy + ry], fill=255)  # pele
        d.ellipse([2, h - ry * 1.05, w - 3, h - 1], fill=255)  # fundo
    return m.filter(ImageFilter.GaussianBlur(1.2))

v2 = Image.open(os.path.join(ROOT, 'blender/preview-sala-grande-v2.png')).convert('RGBA')
prova = Image.open(os.path.join(ROOT, 'sprites-pipeline/prova/snare.png')).convert('RGBA')

manifesto = {'schema': 1, 'canvas1x': [W, H],
             'nota': 'fracoes do canvas 1280x720; z=maior na frente; '
                     'hit-test: alfa>0.35, maior z ganha (SPRITES-HITTEST.md §7)',
             'slots': {}, 'variantesCaixa': {}}
for sid, z, tipo, bbox, centro, head_cy in SLOTS:
    x0, y0, x1, y1 = bbox
    if sid == 'snare':
        sprite = prova.copy()  # sprite real do pipeline (holdout, prova v1)
        sprite = sprite.resize((x1 - x0, y1 - y0), Image.LANCZOS)
        origem = 'sprites-pipeline/prova/snare.png (holdout real)'
    else:
        sprite = v2.crop(bbox)
        sprite.putalpha(mascara(tipo, bbox, head_cy))
        origem = 'recorte da cena v2 com mascara geometrica (placeholder ate sprite holdout)'
    sprite.save(f'{OUT}/sprites/{sid}.png', optimize=True)
    manifesto['slots'][sid] = {
        'arquivo': f'sprites/{sid}.png', 'z': z, 'tipo': tipo, 'origem': origem,
        'offsetFracaoCanvas': [round(x0 / W, 5), round(y0 / H, 5)],
        'tamanhoFracaoCanvas': [round((x1 - x0) / W, 5), round((y1 - y0) / H, 5)],
        'centroFracaoCanvas': [round(centro[0] / W, 5), round(centro[1] / H, 5)],
        'raioFracaoCanvas': [round((x1 - x0) / 2 / W, 5),
                             round(((x1 - x0) / 2 * 0.40 if tipo == 'drum'
                                    else (y1 - y0) / 2) / H, 5)],
    }

# Variantes reais de caixa: mesmo recorte/mascara alfa nas cenas dos kits.
x0, y0, x1, y1 = [s[3] for s in SLOTS if s[0] == 'snare'][0]
alfa_caixa = prova.getchannel('A').resize((x1 - x0, y1 - y0), Image.LANCZOS)
for kit in ('arena', 'vintage', 'garage', 'naked', 'metal', 'jazz'):
    cena = Image.open(os.path.join(ROOT, f'blender/kits/preview-kit-{kit}.png')).convert('RGBA')
    cena = cena.resize((W, H), Image.LANCZOS)
    var = cena.crop((x0, y0, x1, y1))
    var.putalpha(alfa_caixa)
    var.save(f'{OUT}/sprites/snare-{kit}.png', optimize=True)
    manifesto['variantesCaixa'][kit] = f'sprites/snare-{kit}.png'

json.dump(manifesto, open(f'{OUT}/manifesto.json', 'w'), indent=1, ensure_ascii=False)
total = sum(os.path.getsize(os.path.join(dp, f))
            for dp, _, fs in os.walk(OUT) for f in fs)
print(f'assets em {OUT}: {total/1024:.0f} KB')
for dp, _, fs in os.walk(OUT):
    for f in sorted(fs):
        print(' ', os.path.relpath(os.path.join(dp, f), OUT),
              os.path.getsize(os.path.join(dp, f)) // 1024, 'KB')
