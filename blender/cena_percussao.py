# OpenDrums — kit de percussao na Sala Grande (Blender 4.0, procedural)
# Instrumentos modelados do zero seguindo o conceito aprovado 28/12/2026 e a
# LISTA-PERCUSSAO.md (cena principal): cajon centro, congas, bongos, timbales,
# cowbell, agogo, pandeiro, tamborim + maracas/claves na mesa lateral, mics.
# Cenario/luz/camera: mesmos da Sala Grande (cena_salas.montar).
# Uso: blender -b --python cena_percussao.py -- [--samples 44] [--res 960x540]
#      [--out ~/workspace/opendrums/blender/preview-percussao-sala-grande.png]
import bpy, math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import cena_salas as cs
from cena_salas import M, box, cyl, torus, sphere, tube, lathe, stand, mic
from logo_yaguarete import logo_decal

def raiz(name, loc, rot=(0, 0, 0)):
    root = bpy.data.objects.new(name, None); cs.scene.collection.objects.link(root)
    root.location = loc; root.rotation_euler = rot
    return root

def adotar(root, parts):
    for p in parts: p.parent = root
    return root

# ---------- instrumentos ----------
def conga(name, x, y, r, h):
    """Quinto/conga/tumba: casco barril torneado, pele, aro, canoas, pedestal."""
    root = raiz(name, (x, y, 0.02), rot=(0.045, 0, 0))
    prof = [(0.60 * r, 0.0), (0.86 * r, 0.07 * h), (1.05 * r, 0.36 * h),
            (1.03 * r, 0.68 * h), (0.95 * r, 0.92 * h), (0.98 * r, h)]
    parts = [lathe(name + "_casco", (0, 0, 0), prof, M['wood_conga'], seg=56),
             cyl(name + "_fundo", (0, 0, 0.012), 0.60 * r, 0.02, M['wood_dark'], verts=40),
             cyl(name + "_pele", (0, 0, h + 0.004), 0.955 * r, 0.010, M['skin'], verts=56),
             torus(name + "_aro", (0, 0, h), 1.0 * r, 0.013, M['chrome']),
             torus(name + "_anelBase", (0, 0, 0.30 * h), 1.07 * r, 0.010, M['steel'])]
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.3
        lx, ly = math.cos(a) * 1.06 * r, math.sin(a) * 1.06 * r
        parts.append(box(name + "_canoa", (lx, ly, 0.80 * h), (0.030, 0.030, 0.11),
                         M['steel'], rot=(0, 0, -a), bevel=0.006))
        parts.append(tube(name + "_tirante", (lx, ly, 0.86 * h),
                          (math.cos(a) * 1.02 * r, math.sin(a) * 1.02 * r, h + 0.01), 0.004, M['chrome']))
    for a in (0.7, 2.8, 4.9):  # pes do pedestal
        parts.append(tube(name + "_pe", (math.cos(a) * 1.05 * r, math.sin(a) * 1.05 * r, 0.30 * h),
                          (math.cos(a) * 1.55 * r, math.sin(a) * 1.55 * r, -0.01), 0.009, M['chrome']))
    return adotar(root, parts)

def tambor_metal(name, x, y, r, depth, z_topo, shell_mat, lugs=6, head_mat=None):
    """Casco cilindrico aberto embaixo (timbale/bongo/tamborim)."""
    zc = z_topo - depth / 2
    parts = [cyl(name + "_casco", (x, y, zc), r, depth, shell_mat, verts=56, cap=False),
             cyl(name + "_pele", (x, y, z_topo), r * 0.98, 0.007, head_mat or M['skin'], verts=56),
             torus(name + "_aro", (x, y, z_topo), r * 1.01, 0.010, M['chrome']),
             torus(name + "_aroBaixo", (x, y, z_topo - depth), r * 1.01, 0.008, M['chrome'])]
    for i in range(lugs):
        a = 2 * math.pi * i / lugs + 0.25
        lx, ly = x + math.cos(a) * (r + 0.010), y + math.sin(a) * (r + 0.010)
        parts.append(cyl(name + "_canoa", (lx, ly, zc), 0.010, depth * 0.6, M['chrome'], verts=10))
    return parts

def bongos(x, y):
    stand("PedestalBongos", (x, y + 0.05), (x, y + 0.05, 0.60))
    parts = []
    parts += tambor_metal("BongoMacho", x - 0.105, y, 0.095, 0.175, 0.815, M['wood_dark'], lugs=5)
    parts += tambor_metal("BongoHembra", x + 0.118, y, 0.110, 0.185, 0.825, M['wood_dark'], lugs=5)
    parts.append(box("BongosBloco", (x + 0.006, y, 0.735), (0.055, 0.10, 0.13), M['wood_dark'], bevel=0.01))
    parts.append(tube("BongosSuporte", (x, y + 0.05, 0.60), (x, y, 0.68), 0.012, M['chrome']))
    return parts

def timbales(x, y):
    stand("PedestalTimbales", (x, y + 0.08), (x, y + 0.08, 0.58))
    parts = []
    parts += tambor_metal("TimbaleAgudo", x - 0.185, y, 0.165, 0.17, 0.80, M['chrome'], lugs=6)
    parts += tambor_metal("TimbaleGrave", x + 0.195, y, 0.180, 0.17, 0.80, M['chrome'], lugs=6)
    parts.append(tube("TimbalesBarra", (x - 0.185, y + 0.05, 0.60), (x + 0.195, y + 0.05, 0.60), 0.011, M['chrome']))
    parts.append(tube("TimbalesMastro", (x, y + 0.08, 0.58), (x, y + 0.05, 0.62), 0.013, M['chrome']))
    return parts

def cajon(x, y):
    root = raiz("Cajon", (x, y, 0.02), rot=(0, 0, -0.035))
    parts = [box("CajonCorpo", (0, 0, 0.26), (0.365, 0.365, 0.52), M['wood_conga'], bevel=0.012),
             box("CajonTapa", (0, -0.186, 0.26), (0.34, 0.012, 0.495), M['wood_light'], bevel=0.006),
             # topo em madeira escura: fundo p/ a onca dourada ler sob a luz
             # quente (sobre o wood_warm claro o traco dourado sumia)
             box("CajonTopo", (0, 0, 0.523), (0.35, 0.35, 0.012),
                 M.get('wood_cajon_topo') or M['wood_dark'], bevel=0.006)]
    for dx in (-0.145, 0.145):  # parafusos da tapa
        for dz in (0.05, 0.19, 0.34, 0.475):
            parts.append(cyl("CajonParafuso", (dx, -0.195, dz), 0.006, 0.006, M['steel'],
                             rot=(math.pi / 2, 0, 0), verts=10))
    for dx in (-0.14, 0.14):
        for dy in (-0.14, 0.14):
            parts.append(box("CajonPe", (dx, dy, -0.008), (0.05, 0.05, 0.025), M['black']))
    adotar(root, parts)
    # onca Yaguarete no TOPO do cajon (pedido Gabriel 28/12): na tapa so
    # orelhas/olhos apareciam, pois o cajon baixo/perto da camera sai do
    # quadro embaixo. Deitada no topo (superficie z=0.529), inteira visivel
    # na camera atras do kit; orelhas p/ a plateia (+Y), leitura p/ o jogador.
    logo = logo_decal(root, (0, 0, 0.531), 0.29)
    logo.visible_shadow = False  # plano transparente nao pode sombrear o topo (retangulo no Cycles)
    # clone do material so p/ este decalque: menos metalico = dourado mais
    # saturado sob o spot de topo (o material compartilhado do kit nao muda)
    mat = logo.data.materials[0].copy(); logo.data.materials[0] = mat
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.62
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    # emissao fraca na cor da arte: segura o dourado sob o spot de topo,
    # que especularmente lavava o traco p/ branco-rosado
    tex = next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
    for nome in ("Emission Color", "Emission"):
        if nome in bsdf.inputs:
            mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs[nome])
            break
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.22
    return root

def cowbell(x, y, z, rotz=0.25, s=1.0):
    """Sino trapezoidal de metal, boca p/ a esquerda/camera."""
    hw_m, hh_m, hw_b, hh_b, d = 0.058*s, 0.040*s, 0.037*s, 0.027*s, 0.085*s
    verts = [(-d, -hw_m, -hh_m), (-d, hw_m, -hh_m), (-d, hw_m, hh_m), (-d, -hw_m, hh_m),
             (d, -hw_b, -hh_b), (d, hw_b, -hh_b), (d, hw_b, hh_b), (d, -hw_b, hh_b)]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    me = bpy.data.meshes.new("Cowbell"); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new("Cowbell", me); cs.scene.collection.objects.link(o)
    o.location = (x, y, z); o.rotation_euler = (0, 0.06, rotz)
    sol = o.modifiers.new("sol", 'SOLIDIFY'); sol.thickness = 0.003
    cs.link(o, M.get('cowbell_mat') or M['chrome'], smooth=False)
    box("CowbellBoca", (x - d * math.cos(rotz) - 0.004, y + d * math.sin(rotz), z),
        (0.008, hw_m * 1.7, hh_m * 1.7), M['black'], rot=(0, 0, rotz))
    tube("CowbellSuporte", (x + 0.07, y + 0.03, z - 0.02), (x + 0.10, y + 0.05, z - 0.16), 0.008, M['steel'])
    return o

def agogo(x, y, z):
    """Dois sinos metalicos ligados por haste curva."""
    for dx, r, dep, tilt in ((-0.055, 0.034, 0.13, 0.42), (0.060, 0.044, 0.16, -0.42)):
        cyl("AgogoSino", (x + dx, y, z), r, dep, M['gold'], rot=(0, tilt, 0), verts=28, cap=False)
        sphere("AgogoTopo", (x + dx - math.sin(tilt) * dep / 2, y, z + math.cos(tilt) * dep / 2),
               r * 0.55, M['gold'], scale=(1, 1, 0.7))
        cyl("AgogoBoca", (x + dx + math.sin(tilt) * dep / 2, y, z - math.cos(tilt) * dep / 2),
            r * 0.92, 0.006, M['black'], rot=(0, tilt, 0), verts=28)
    tube("AgogoHaste1", (x - 0.085, y, z + 0.075), (x, y, z + 0.13), 0.007, M['steel'])
    tube("AgogoHaste2", (x + 0.09, y, z + 0.09), (x, y, z + 0.13), 0.007, M['steel'])
    tube("AgogoPendura", (x, y, z + 0.13), (x - 0.02, y + 0.04, z + 0.26), 0.006, M['steel'])

def pandeiro(x, y, z):
    stand("PedestalPandeiro", (x, y + 0.06), (x, y + 0.06, z - 0.10))
    root = raiz("Pandeiro", (x, y, z), rot=(0.95, 0, 0.15))
    r = 0.132
    parts = [cyl("PandeiroAro", (0, 0, 0), r, 0.048, M['wood_dark'], verts=56, cap=False),
             cyl("PandeiroPele", (0, 0, 0.026), r * 0.98, 0.006, M['skin'], verts=56),
             torus("PandeiroBorda", (0, 0, 0.026), r * 1.0, 0.007, M['chrome'])]
    for i in range(5):  # platinelas
        a = 2 * math.pi * i / 5 + 0.5
        for dz in (-0.010, 0.008):
            parts.append(cyl("Platinela", (math.cos(a) * (r + 0.004), math.sin(a) * (r + 0.004), dz),
                             0.022, 0.004, M['brass'], rot=(0, math.pi / 2, -a), verts=20))
    return adotar(root, parts)

def mesa_lateral(x, y):
    box("MesaTopo", (x, y, 0.565), (0.64, 0.46, 0.035), M['black'], bevel=0.01)
    for dx in (-0.27, 0.27):
        for dy in (-0.18, 0.18):
            tube("MesaPe", (x + dx, y + dy, 0.55), (x + dx * 1.18, y + dy * 1.25, 0.01), 0.011, M['chrome'])
    tube("MesaTravessa", (x - 0.32, y - 0.22, 0.16), (x + 0.32, y - 0.22, 0.16), 0.008, M['chrome'])
    # tamborim sobre a mesa
    tambor_metal("Tamborim", x + 0.14, y + 0.03, 0.076, 0.052, 0.638, M['chrome'], lugs=6)
    # maracas deitadas
    for i, (mx, my, ang) in enumerate(((x - 0.17, y - 0.10, 0.5), (x - 0.10, y - 0.145, 0.28))):
        dx, dy = math.sin(ang), -math.cos(ang)
        sphere("Maraca", (mx, my, 0.628), 0.046, M['maraca'], scale=(0.92, 1.30, 0.92),
               rot=(0, 0, -ang))
        tube("MaracaCabo", (mx + dx * 0.045, my + dy * 0.045, 0.612),
             (mx + dx * 0.19, my + dy * 0.19, 0.600), 0.011, M['wood_light'])
    # shaker
    cyl("Shaker", (x + 0.25, y - 0.13, 0.645), 0.032, 0.13, M['steel'], verts=24)


# ---------- veio de madeira / surdo / estante / luz v2 (28/12 noite) ----------
def madeira_veio(name, c1, c2, rough=0.34, coat=0.5):
    """Veio vertical: ruido esticado em Z + linhas de onda distorcidas."""
    m = cs.mat(name, c1, rough, coat=coat)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (9, 9, 0.55)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.2; noise.inputs["Detail"].default_value = 7
    noise.inputs["Roughness"].default_value = 0.78
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.32; ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].position = 0.68; ramp.color_ramp.elements[1].color = (*c2, 1)
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = 'BANDS'; wave.bands_direction = 'X'
    wave.inputs["Scale"].default_value = 26; wave.inputs["Distortion"].default_value = 7
    wave.inputs["Detail"].default_value = 4; wave.inputs["Detail Scale"].default_value = 2.0
    wramp = nt.nodes.new("ShaderNodeValToRGB")
    wramp.color_ramp.elements[0].position = 0.42; wramp.color_ramp.elements[0].color = (0.55, 0.42, 0.34, 1)
    wramp.color_ramp.elements[1].position = 0.58; wramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = 'MULTIPLY'; mix.inputs["Fac"].default_value = 0.55
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.22
    bp.inputs["Distance"].default_value = 0.012
    L = nt.links.new
    L(tex.outputs["Object"], mp.inputs["Vector"]); L(mp.outputs["Vector"], noise.inputs["Vector"])
    L(tex.outputs["Object"], wave.inputs["Vector"])
    L(noise.outputs["Fac"], ramp.inputs["Fac"]); L(wave.outputs["Fac"], wramp.inputs["Fac"])
    L(ramp.outputs["Color"], mix.inputs["Color1"]); L(wramp.outputs["Color"], mix.inputs["Color2"])
    L(mix.outputs["Color"], b.inputs["Base Color"])
    L(noise.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def aplicar_veios():
    M['wood_conga'] = madeira_veio("MadeiraCongaVeio", (0.20, 0.075, 0.02), (0.55, 0.30, 0.10), 0.30, 0.55)
    M['wood_dark']  = madeira_veio("MadeiraEscuraVeio", (0.09, 0.04, 0.012), (0.32, 0.16, 0.05), 0.36, 0.45)
    M['wood_light'] = madeira_veio("MadeiraClaraVeio", (0.30, 0.17, 0.07), (0.62, 0.44, 0.22), 0.42, 0.35)
    M['wood_warm']  = madeira_veio("MadeiraQuenteVeio", (0.16, 0.06, 0.018), (0.46, 0.23, 0.08), 0.38, 0.45)
    # topo do cajon bem escuro e fosco: fundo p/ a onca dourada (o topo
    # horizontal recebe o TopoKit de frente e qualquer madeira media lava)
    M['wood_cajon_topo'] = madeira_veio("MadeiraTopoCajonEscura", (0.030, 0.012, 0.004),
                                         (0.105, 0.045, 0.016), 0.54, 0.15)

def surdo(x, y):
    """Surdo 18\" (lista aprovada; troca 20\" na biblioteca): casco fundo, 8 canoas, pes."""
    r, depth, z_topo = 0.229, 0.42, 0.74
    tambor_metal("Surdo", x, y, r, depth, z_topo, M['wood_warm'], lugs=8)
    cyl("SurdoPeleBaixo", (x, y, z_topo - depth), r * 0.98, 0.007, M['skin'], verts=56)
    for a in (0.6, 2.5, 4.4):
        tube("SurdoPe", (x + math.cos(a) * r * 0.98, y + math.sin(a) * r * 0.98, 0.42),
             (x + math.cos(a) * r * 1.22, y + math.sin(a) * r * 1.22, 0.01), 0.008, M['chrome'])

def estante_pequenos(x, y):
    """Estante de pequenos (lista): woodblocks, cabasa, guiros, triangulo,
    tambourine meia-lua, castanholas, claves, egg shaker. 2 prateleiras."""
    for dx in (-0.38, 0.38):
        for dy in (-0.16, 0.16):
            tube("EstantePe", (x + dx, y + dy, 0.02), (x + dx, y + dy, 0.98), 0.011, M['chrome'])
    for z in (0.52, 0.94):
        box("EstantePrateleira", (x, y, z), (0.84, 0.38, 0.03), M['black'], bevel=0.008)
    tube("EstanteBarraTriangulo", (x - 0.38, y - 0.16, 0.98), (x - 0.52, y - 0.16, 0.98), 0.008, M['chrome'])
    zt, zb = 0.955, 0.535  # topo das prateleiras
    # woodblocks agudo/grave (caixa com fenda)
    for dx, w, h in ((-0.28, 0.16, 0.075), (-0.28, 0.20, 0.095)):
        zz = zt if w < 0.18 else zb
        box("Woodblock", (x + dx, y + 0.05, zz + h / 2), (w, 0.11, h), M['wood_dark'], bevel=0.012)
        box("WoodblockFenda", (x + dx, y - 0.008, zz + h * 0.62), (w * 0.72, 0.012, 0.016), M['black'])
    # cabasa: corpo esferico texturizado + cabo
    sphere("Cabasa", (x - 0.02, y + 0.04, zt + 0.075), 0.068, M['steel'], scale=(1, 1, 1.12))
    cyl("CabasaCabo", (x - 0.02, y + 0.04, zt + 0.175), 0.016, 0.07, M['wood_dark'], verts=16)
    # guiros curto/longo deitados com frisos
    for dx, ln in ((0.20, 0.20), (0.20, 0.30)):
        zz = zt if ln < 0.25 else zb
        cyl("Guiro", (x + dx, y + 0.03, zz + 0.042), 0.040, ln, M['wood_light'],
            rot=(0, math.pi / 2, 0), verts=28)
        for i in range(7):
            torus("GuiroFriso", (x + dx - ln / 2 + ln * (i + 0.5) / 7, y + 0.03, zz + 0.042),
                  0.041, 0.0028, M['wood_dark'], rot=(0, math.pi / 2, 0))
    # tambourine meia-lua apoiada (aro + platinelas)
    root = raiz("TambourineMeiaLua", (x + 0.02, y - 0.10, zb + 0.10), rot=(1.25, 0, 0.2))
    parts = [cyl("TambourineAro", (0, 0, 0), 0.105, 0.035, M['wood_dark'], verts=40, cap=False)]
    for i in range(6):
        a = math.pi * (0.08 + 0.84 * i / 5)
        parts.append(cyl("TambourinePlatinela", (math.cos(a) * 0.108, math.sin(a) * 0.108, 0),
                         0.018, 0.004, M['brass'], rot=(0, math.pi / 2, -a), verts=16))
    adotar(root, parts)
    # castanholas + claves + egg shaker na prateleira de baixo
    for dx in (-0.06, 0.005):
        sphere("Castanhola", (x + dx, y - 0.12, zb + 0.022), 0.034, M['wood_dark'], scale=(1, 1, 0.55))
    for dx in (0.0, 0.035):
        tube("Clave", (x - 0.36 + dx, y - 0.13, zb + 0.012), (x - 0.20 + dx, y - 0.05, zb + 0.012),
             0.011, M['wood_warm'])
    sphere("EggShaker", (x + 0.34, y - 0.11, zt + 0.045), 0.040, M['maraca'], scale=(0.9, 0.9, 1.25))
    # triangulo pendurado na barra lateral + batedor
    tx, ty, tz = x - 0.50, y - 0.16, 0.80
    tube("TrianguloFio", (tx, ty, 0.98), (tx, ty, tz + 0.085), 0.0025, M['black'])
    tube("Triangulo1", (tx, ty, tz + 0.085), (tx - 0.075, ty, tz - 0.055), 0.006, M['chrome'])
    tube("Triangulo2", (tx, ty, tz + 0.085), (tx + 0.075, ty, tz - 0.055), 0.006, M['chrome'])
    tube("Triangulo3", (tx - 0.070, ty, tz - 0.055), (tx + 0.070, ty, tz - 0.055), 0.006, M['chrome'])
    tube("TrianguloBatedor", (tx - 0.10, ty - 0.02, tz + 0.02), (tx - 0.13, ty - 0.02, tz - 0.13),
         0.004, M['steel'])

def luz_sala_grande_v2():
    """Troca a luz v1 (fundo rosa estourado) pela da cena_sala_grande_v2.py."""
    ajustes = {  # nome: (energia, cor, angulo ou None)
        "KeyQuente": (680, (1, 0.76, 0.52), None), "TopoKit": (1650, (1, 0.80, 0.56), 0.58),
        "RimAzulL": (2050, (0.38, 0.55, 1.0), 0.55), "RimAzulR": (2050, (0.38, 0.55, 1.0), 0.55),
        "CortinaLuz": (820, (1, 0.66, 0.46), None), "PlateiaFraca": (55, (1, 0.64, 0.38), None)}
    for o in bpy.data.objects:
        if o.type != 'LIGHT':
            continue
        if o.name in ajustes:
            e, c, ang = ajustes[o.name]; o.data.energy = e; o.data.color = c
            if ang: o.data.spot_size = ang; o.data.spot_blend = 0.35
        elif o.name.startswith("SpotSala"):
            o.data.energy = 3600; o.data.color = (1, 0.84, 0.62)
            o.data.spot_size = 0.27; o.data.spot_blend = 0.28
    cs.luz("HaloAzulFundo", 'SPOT', (0, 13.5, 8.2), 2400, (0.35, 0.52, 1.0),
           target=(0.1, 0, 0.7), angle=0.52)
    for sx in (-1, 1):
        cs.luz(f"AzulCortina{sx}", 'SPOT', (sx * 8.5, 13, 6.5), 1400, (0.35, 0.52, 1.0),
               target=(sx * 5.5, 20.6, 4.0), angle=0.6)
    cs.luz("PlateiaAzul", 'POINT', (0, 9, 6.0), 42, (0.25, 0.42, 1.0))
    cs.luz("Ribalta", 'POINT', (0, 4.9, 0.35), 110, (1, 0.62, 0.34))
    w = cs.scene.world
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.007, 0.02, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.14
    for nome, cor in (("VeludoVermelho", (0.115, 0.005, 0.008)), ("Poltrona", (0.048, 0.003, 0.005))):
        m = bpy.data.materials.get(nome)
        if m: m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*cor, 1)
    nevoa = bpy.data.objects.get("Nevoa")
    if nevoa and nevoa.data.materials:
        for n in nevoa.data.materials[0].node_tree.nodes:
            if n.type == 'VOLUME_PRINCIPLED': n.inputs["Density"].default_value = 0.0032
    return 0.05

# ---------- cena ----------
def montar_percussao():
    cs.montar('sala-grande', com_kit=False)
    exposure = luz_sala_grande_v2()
    aplicar_veios()
    M['cowbell_mat'] = cs.mat("CowbellEscovado", (0.52, 0.53, 0.55), 0.34, metal=0.92)
    M['maraca'] = cs.ruido(cs.mat("MaracaPintada", (0.38, 0.14, 0.03), 0.45, coat=0.5),
                           26, 0.15, (0.10, 0.05, 0.02), 0.55)
    # congas em arco a esquerda (quinto, conga, tumba)
    conga("Quinto", -0.98, 0.30, 0.140, 0.73)
    conga("Conga", -0.58, 0.04, 0.150, 0.75)
    conga("Tumba", -0.14, 0.16, 0.160, 0.76)
    bongos(0.40, 0.02)
    timbales(0.98, -0.02)
    surdo(1.33, -0.70)
    estante_pequenos(1.56, 0.44)
    cajon(0.04, -0.92)  # maior e mais perto da camera (conceito aprovado)
    # cowbell visivel a esquerda, boca p/ camera; agogo acima/atras, sem esconder
    stand("PedestalSinos", (-1.34, -0.42), (-1.34, -0.42, 0.96))
    cowbell(-1.30, -0.80, 1.07, rotz=0.55, s=1.35)
    agogo(-1.06, -0.30, 0.96)
    pandeiro(-1.16, -0.88, 0.72)
    mesa_lateral(-0.84, -1.10)
    # baquetas no chao + toalha
    for dx in (0, 0.035):
        tube("Baqueta", (0.58 + dx, -1.30, 0.035), (0.78 + dx, -0.92, 0.035), 0.008, M['stick'])
        sphere("BaquetaPonta", (0.785 + dx, -0.885, 0.035), 0.011, M['stick'], scale=(1, 1.5, 1))
    box("Toalha", (-0.35, -1.22, 0.045), (0.34, 0.30, 0.07), M['black'], bevel=0.03)
    # microfones
    mic("MicCongas", (-0.52, -0.38, 0.98), (-0.50, 0.08, 0.76), stand_base=(-0.78, -0.62))
    mic("MicBongos", (0.62, -0.34, 1.02), (0.42, 0.02, 0.82), stand_base=(0.84, -0.55))
    mic("MicTimbales", (1.30, -0.36, 1.02), (1.01, -0.02, 0.80), stand_base=(1.78, -1.08))
    mic("MicSurdo", (1.33, -1.14, 0.92), (1.33, -0.72, 0.74), stand_base=(1.66, -1.34))
    mic("MicCajon", (0.44, -1.46, 0.34), (0.10, -1.14, 0.28), stand_base=(0.68, -1.58))
    mic("OverheadL", (-0.85, 0.05, 1.72), (-0.45, 0.10, 0.75), stand_base=(-1.58, 0.42))
    mic("OverheadR", (1.00, 0.12, 1.76), (0.60, 0.05, 0.75), stand_base=(2.08, 0.10))
    return exposure

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    def opt(name, default):
        return argv[argv.index(name) + 1] if name in argv else default
    samples = int(opt("--samples", "44"))
    w, h = (int(x) for x in opt("--res", "960x540").lower().split("x"))
    out = os.path.expanduser(opt("--out", "~/workspace/opendrums/blender/preview-percussao-sala-grande.png"))
    exposure = montar_percussao()
    if opt("--engine", "cycles") == "cycles-rapido":
        sc = cs.scene
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = 'PNG'
        sc.render.filepath = out
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'None'
        sc.view_settings.exposure = exposure
        sc.render.engine = 'CYCLES'
        cy = sc.cycles; cy.samples = samples
        cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
        cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.05
        cy.max_bounces = 3; cy.diffuse_bounces = 2; cy.glossy_bounces = 2
        cy.transparent_max_bounces = 2; cy.volume_bounces = 0
        cy.volume_step_rate = 5.0
        cy.adaptive_min_samples = 4
        for o in bpy.data.objects:  # sombra so nas luzes principais (velocidade)
            if o.type == 'LIGHT' and not o.name.startswith(("KeyQuente", "TopoKit", "SpotSala")):
                o.data.use_shadow = False
        if "--sem-nevoa" in argv:
            n = bpy.data.objects.get("Nevoa")
            if n: n.hide_render = True
        cy.device = 'CPU'
        os.makedirs(os.path.dirname(out), exist_ok=True)
        bpy.ops.render.render(write_still=True)
        print("RENDER_OK", out)
    elif opt("--engine", "cycles") == "eevee":  # preview rapido (Cycles+nevoa e lento em CPU)
        sc = cs.scene
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = 'PNG'
        sc.render.filepath = out
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'None'
        sc.view_settings.exposure = exposure
        sc.render.engine = 'BLENDER_EEVEE'
        sc.eevee.taa_render_samples = samples
        sc.eevee.use_volumetric_lights = True
        sc.eevee.shadow_cube_size = '1024'
        sc.eevee.shadow_cascade_size = '1024'
        os.makedirs(os.path.dirname(out), exist_ok=True)
        bpy.ops.render.render(write_still=True)
        print("RENDER_OK", out)
    else:
        cs.renderizar(out, samples, (w, h), exposure)

if __name__ == "__main__":
    main()
