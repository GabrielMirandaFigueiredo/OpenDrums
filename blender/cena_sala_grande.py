# OpenDrums — Sala Grande + Studio Kit (cena procedural, Blender 4.0)
# Otto (modelagem) + Luzia (materiais/luz). Camera atras/acima do banquinho,
# olhando por cima do kit para plateia/cortina (conceito aprovado 28/12/2026).
# Uso: blender -b --python cena_sala_grande.py -- [--engine cycles|eevee]
#      [--samples N] [--res 1280x720] [--out caminho.png] [--blend caminho.blend]
import bpy, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default
ENGINE = opt("--engine", "cycles")
SAMPLES = int(opt("--samples", "96"))
RES = opt("--res", "1280x720")
OUT = os.path.expanduser(opt("--out", "~/workspace/opendrums/blender/preview-sala-grande-v1.png"))
BLEND = os.path.expanduser(opt("--blend", "~/workspace/opendrums/blender/sala-grande.blend"))
FOG = float(opt("--fog", "0.009"))

# ---------- cena limpa ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- materiais (Luzia) ----------
def mat(name, color, rough=0.5, metal=0.0, sheen=0.0, clearcoat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = sheen
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = clearcoat
    return m

def add_noise(m, scale, bump=0.15, color2=None, mix=0.35):
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    if bump:
        b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = bump
        b.inputs["Distance"].default_value = 0.02
        nt.links.new(noise.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    if color2:
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        base = tuple(bsdf.inputs["Base Color"].default_value)[:3]
        ramp.color_ramp.elements[0].color = (*base, 1)
        ramp.color_ramp.elements[1].color = (*color2, 1)
        ramp.color_ramp.elements[0].position = 0.5 - mix / 2
        ramp.color_ramp.elements[1].position = 0.5 + mix / 2
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return m

RED   = add_noise(mat("VermelhoLaqueado", (0.13, 0.006, 0.010), 0.15, clearcoat=0.9), 7, 0.05, (0.34, 0.025, 0.022), 0.7)
CHROME= mat("Cromo", (0.9, 0.92, 0.95), 0.08, 1.0)
STEEL = mat("AcoEscuro", (0.25, 0.26, 0.28), 0.35, 1.0)
HEAD  = add_noise(mat("PelePorosa", (0.62, 0.58, 0.50), 0.85), 22, 0.10, (0.40, 0.36, 0.29), 0.45)
HEAD_K= add_noise(mat("PeleBumbo", (0.62, 0.58, 0.52), 0.8), 16, 0.08, (0.38, 0.35, 0.30), 0.4)
BRASS = add_noise(mat("BronzeMartelado", (0.72, 0.45, 0.13), 0.28, 1.0), 55, 0.55, (0.95, 0.68, 0.28), 0.5)
BLACK = mat("PretoFosco", (0.015, 0.015, 0.017), 0.55)
LEATHER = add_noise(mat("CouroBanquinho", (0.02, 0.018, 0.018), 0.42), 35, 0.18)
WOOD  = add_noise(mat("PalcoMadeira", (0.07, 0.032, 0.013), 0.30), 4, 0.12, (0.17, 0.08, 0.03), 0.65)
RUG   = add_noise(mat("Tapete", (0.022, 0.020, 0.028), 0.95), 30, 0.25, (0.07, 0.014, 0.014), 0.4)
VELVET= mat("VeludoVermelho", (0.30, 0.008, 0.014), 0.9, sheen=1.0)
SEAT  = mat("Poltrona", (0.13, 0.005, 0.008), 0.85, sheen=0.8)
WALL  = add_noise(mat("ParedeTeatro", (0.10, 0.065, 0.04), 0.8), 3, 0.1, (0.20, 0.13, 0.07), 0.5)
GOLD  = mat("DouradoVelho", (0.45, 0.30, 0.10), 0.45, 0.85)
FELT  = mat("Feltro", (0.75, 0.72, 0.66), 0.95)
STICK = mat("Baqueta", (0.72, 0.52, 0.30), 0.6)

# ---------- helpers de geometria (Otto) ----------
def link(obj, material=None, smooth=True):
    if material: obj.data.materials.append(material)
    if smooth and hasattr(obj.data, "polygons"):
        for p in obj.data.polygons: p.use_smooth = True
    return obj

def cyl(name, loc, radius, depth, material, rot=(0, 0, 0), verts=40, cap=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
        end_fill_type='NGON' if cap else 'NOTHING', location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; return link(o, material)

def box(name, loc, scale, material, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new("bev", 'BEVEL'); mod.width = bevel; mod.segments = 3
    return link(o, material, smooth=bool(bevel))

def torus(name, loc, major, minor, material, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
        major_segments=64, minor_segments=12, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; return link(o, material)

def sphere(name, loc, radius, material, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc, segments=32, ring_count=16)
    o = bpy.context.object; o.name = name; o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return link(o, material)

def tube(name, p1, p2, radius, material):
    p1, p2 = Vector(p1), Vector(p2)
    mid = (p1 + p2) / 2; d = p2 - p1
    o = cyl(name, mid, radius, d.length, material, verts=16)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return o

def cable(name, points, radius=0.006):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = radius; cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(points) - 1)
    for bp, co in zip(sp.bezier_points, points):
        bp.co = co; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cu); scene.collection.objects.link(o)
    cu.materials.append(BLACK); return o

def parent_to(child, parent):
    child.parent = parent  # coords locais do filho ja sao relativas a raiz

# ---------- tambor generico ----------
def drum(name, loc, diameter, depth, shell_mat, tilt_x=0.0, lugs=8, head_mat=HEAD, legs=False):
    """Casco + peles + aros + canoas. Eixo local Z, inclinado p/ camera."""
    root = bpy.data.objects.new(name, None); scene.collection.objects.link(root)
    root.location = loc; root.rotation_euler = (tilt_x, 0, 0)
    r = diameter / 2
    parts = []
    parts.append(cyl(name+"_casco", (0, 0, 0), r, depth, shell_mat, verts=64, cap=False))
    parts.append(cyl(name+"_peleTopo", (0, 0, depth/2), r*0.985, 0.006, head_mat, verts=64))
    parts.append(cyl(name+"_peleBaixo", (0, 0, -depth/2), r*0.985, 0.006, head_mat, verts=64))
    parts.append(torus(name+"_aroTopo", (0, 0, depth/2), r*1.005, 0.011, CHROME))
    parts.append(torus(name+"_aroBaixo", (0, 0, -depth/2), r*1.005, 0.011, CHROME))
    for i in range(lugs):
        a = 2 * math.pi * i / lugs + 0.2
        x, y = math.cos(a) * (r + 0.008), math.sin(a) * (r + 0.008)
        parts.append(cyl(name+"_canoa", (x, y, 0), 0.013, depth*0.55, CHROME, verts=12))
        parts.append(cyl(name+"_parafuso", (x*1.01, y*1.01, depth/2 + 0.008), 0.004, 0.03, STEEL, verts=8))
    if legs:
        for a in (0.6, 2.5, 4.4):
            x, y = math.cos(a) * r * 0.95, math.sin(a) * r * 0.95
            parts.append(tube(name+"_perna", (x, y, depth*0.1), (x*1.15, y*1.15, -loc[2] + 0.02), 0.007, CHROME))
    for p in parts: parent_to(p, root)
    return root

def cymbal(name, loc, diameter, tilt=(0.28, 0.1, 0)):
    """Prato torneado: perfil com cupula, sulcos via bump do material."""
    prof = [(0.0, 0.030), (0.18, 0.028), (0.30, 0.016), (0.55, 0.006), (0.82, 0.0), (1.0, -0.012)]
    R = diameter / 2; seg = 72
    verts, faces = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for pr, pz in prof:
            verts.append((math.cos(a)*pr*R, math.sin(a)*pr*R, pz * (diameter/0.45)))
    n = len(prof)
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1):
            faces.append((i*n+k, j*n+k, j*n+k+1, i*n+k+1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = tilt
    sol = o.modifiers.new("sol", 'SOLIDIFY'); sol.thickness = 0.0016
    link(o, BRASS)
    cyl(name+"_feltro", (loc[0], loc[1], loc[2] + 0.035), 0.016, 0.02, FELT, verts=16)
    cyl(name+"_borboleta", (loc[0], loc[1], loc[2] + 0.055), 0.011, 0.022, STEEL, verts=12)
    return o

def stand(name, base, top, boom_to=None):
    bx, by = base
    for a in (0.5, 2.6, 4.7):
        tube(name+"_pe", (bx, by, 0.32), (bx + math.cos(a)*0.34, by + math.sin(a)*0.34, 0.01), 0.011, CHROME)
    tube(name+"_mastro", (bx, by, 0.05), top, 0.013, CHROME)
    cyl(name+"_castanha", (bx, by, 0.34), 0.028, 0.06, STEEL, verts=16)
    if boom_to:
        tube(name+"_boom", top, boom_to, 0.009, CHROME)

def mic(name, pos, target, stand_base=None, boom_from=None):
    d = (Vector(target) - Vector(pos)).normalized()
    body = cyl(name+"_corpo", pos, 0.021, 0.15, BLACK, verts=20)
    body.rotation_mode = 'QUATERNION'
    body.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    grille = sphere(name+"_grade", Vector(pos) + d * 0.085, 0.026, STEEL, scale=(1, 1, 1.25))
    grille.rotation_mode = 'QUATERNION'
    grille.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    if stand_base:
        top = boom_from or (stand_base[0], stand_base[1], pos[2] - 0.25)
        stand(name+"_pedestal", stand_base, top, boom_to=Vector(pos) - d * 0.08)
    cable(name+"_cabo", [tuple(Vector(pos) - d*0.08),
          (pos[0] + 0.15, pos[1] - 0.1, max(0.25, pos[2] - 0.55)),
          (pos[0] + 0.35, pos[1] - 0.45, 0.02),
          (pos[0] + 0.9, pos[1] - 0.9, 0.015)])

# ---------- palco / tapete ----------
box("Palco", (0, -1.0, -0.06), (22, 10, 0.12), WOOD)
# tabuas: linhas escuras finas sobre o palco
for i in range(-14, 15):
    box("TabuaLinha", (i * 0.62, -1.0, 0.002), (0.012, 9.8, 0.004), BLACK)
box("Tapete", (0.05, -0.35, 0.012), (3.6, 2.9, 0.024), RUG)
box("TapeteBorda", (0.05, -0.35, 0.008), (3.8, 3.1, 0.014), VELVET)

# ---------- kit (Studio vermelho) ----------
# bumbo 22x18, eixo Y, pele batedora p/ camera
kick = drum("Bumbo", (0.05, 0.24, 0.29), 0.56, 0.46, RED, tilt_x=math.pi/2, lugs=10, head_mat=HEAD_K)
for sx in (-1, 1):  # esporas
    tube("Espora", (0.05 + sx*0.27, 0.26, 0.33), (0.05 + sx*0.38, 0.02, 0.01), 0.009, CHROME)
# tons sobre o bumbo, inclinados p/ o baterista
drum("Tom1", (-0.15, 0.20, 0.70), 0.30, 0.22, RED, tilt_x=0.38, lugs=6)
drum("Tom2", (0.19, 0.22, 0.71), 0.33, 0.24, RED, tilt_x=0.38, lugs=6)
tube("SuporteTons", (0.02, 0.24, 0.52), (0.02, 0.24, 0.66), 0.016, CHROME)
# caixa cromada 14x5.5 a esquerda
drum("Caixa", (-0.43, -0.30, 0.56), 0.356, 0.14, CHROME, tilt_x=0.10, lugs=10)
stand("EstanteCaixa", (-0.43, -0.32), (-0.43, -0.32, 0.46))
for a in (0.4, 2.5, 4.6):
    tube("CestaCaixa", (-0.43, -0.32, 0.46),
         (-0.43 + math.cos(a)*0.17, -0.32 + math.sin(a)*0.17, 0.50), 0.007, CHROME)
# surdos a direita
drum("Surdo1", (0.56, -0.08, 0.45), 0.36, 0.36, RED, tilt_x=0.06, lugs=8, legs=True)
drum("Surdo2", (0.94, -0.34, 0.46), 0.41, 0.40, RED, tilt_x=0.06, lugs=8, legs=True)
# chimbal
stand("EstanteChimbal", (-0.82, -0.40), (-0.82, -0.40, 0.74))
cymbal("ChimbalBaixo", (-0.82, -0.40, 0.755), 0.36, tilt=(math.pi - 0.05, 0.03, 0))
cymbal("ChimbalTopo", (-0.82, -0.40, 0.79), 0.36, tilt=(0.05, 0.03, 0))
tube("VaretaChimbal", (-0.82, -0.40, 0.74), (-0.82, -0.40, 0.96), 0.004, STEEL)
box("PedalChimbal", (-0.82, -0.74, 0.035), (0.09, 0.30, 0.015), STEEL, rot=(0.16, 0, 0))
# crashes e ride
stand("EstanteCrashL", (-0.80, 0.42), (-0.80, 0.42, 1.02), boom_to=(-0.66, 0.22, 1.16))
cymbal("CrashEsq", (-0.66, 0.22, 1.18), 0.43, tilt=(0.34, 0.14, 0))
stand("EstanteRide", (1.12, 0.30), (1.12, 0.30, 0.92), boom_to=(0.88, 0.05, 1.02))
cymbal("Ride", (0.88, 0.05, 1.04), 0.51, tilt=(0.30, -0.16, 0))
stand("EstanteCrashR", (0.58, 0.68), (0.58, 0.68, 1.08), boom_to=(0.44, 0.48, 1.24))
cymbal("CrashDir", (0.44, 0.48, 1.26), 0.40, tilt=(0.38, -0.08, 0))
# banquinho primeiro plano
cyl("BanquinhoAssento", (-0.22, -0.98, 0.50), 0.175, 0.10, LEATHER, verts=48)
sphere("BanquinhoTopo", (-0.22, -0.98, 0.545), 0.175, LEATHER, scale=(1, 1, 0.30))
cyl("BanquinhoRegulagem", (-0.22, -0.98, 0.40), 0.045, 0.09, STEEL, verts=20)
tube("BanquinhoManopla", (-0.22, -0.98, 0.40), (-0.08, -1.08, 0.40), 0.009, STEEL)
sphere("BanquinhoManoplaPonta", (-0.07, -1.085, 0.40), 0.02, BLACK)
tube("BanquinhoMastro", (-0.22, -0.98, 0.08), (-0.22, -0.98, 0.46), 0.024, CHROME)
for a in (0.3, 2.4, 4.5):
    tube("BanquinhoPe", (-0.22, -0.98, 0.28),
         (-0.22 + math.cos(a)*0.30, -0.98 + math.sin(a)*0.30, 0.01), 0.013, CHROME)
    tube("BanquinhoPeDuplo", (-0.22, -0.98, 0.24), (-0.22 + math.cos(a+0.12)*0.30, -0.98 + math.sin(a+0.12)*0.30, 0.01), 0.009, CHROME)
# pedal do bumbo
box("PedalBase", (0.05, -0.40, 0.018), (0.11, 0.34, 0.012), STEEL)
box("PedalSapata", (0.05, -0.44, 0.055), (0.085, 0.27, 0.012), CHROME, rot=(0.30, 0, 0))
for sx in (-1, 1):
    tube("PedalPoste", (0.05 + sx*0.05, -0.25, 0.02), (0.05 + sx*0.05, -0.25, 0.20), 0.008, CHROME)
tube("PedalEixo", (-0.01, -0.25, 0.20), (0.11, -0.25, 0.20), 0.009, STEEL)
tube("BatedorHaste", (0.05, -0.25, 0.20), (0.05, -0.08, 0.33), 0.006, STEEL)
cyl("BatedorFeltro", (0.05, -0.065, 0.345), 0.026, 0.045, FELT, rot=(math.pi/2 - 0.4, 0, 0), verts=20)
# baquetas e toalha no chao
for i, dx in enumerate((0, 0.035)):
    tube("Baqueta", (0.62 + dx, -1.05, 0.035), (0.80 + dx, -0.62, 0.035), 0.008, STICK)
    sphere("BaquetaPonta", (0.805 + dx, -0.605, 0.035), 0.011, STICK, scale=(1, 1.5, 1))
box("Toalha", (0.95, -0.85, 0.045), (0.34, 0.30, 0.07), BLACK, bevel=0.03)

# microfones
mic("MicCaixa", (-0.62, -0.08, 0.74), (-0.43, -0.30, 0.60), stand_base=(-0.82, 0.18))
mic("MicTom1", (-0.28, 0.48, 0.94), (-0.15, 0.20, 0.76), stand_base=(-0.48, 0.80))
mic("MicTom2", (0.34, 0.52, 0.96), (0.19, 0.22, 0.77), stand_base=(0.55, 0.85))
mic("MicSurdo", (1.18, -0.10, 0.80), (0.94, -0.34, 0.62), stand_base=(1.38, 0.22))
mic("MicBumbo", (0.28, -0.36, 0.28), (0.06, 0.0, 0.29), stand_base=(0.54, -0.58))
mic("OverheadL", (-0.70, 0.0, 1.72), (-0.25, 0.05, 0.65), stand_base=(-1.45, 0.30))
mic("OverheadR", (0.95, 0.10, 1.76), (0.45, 0.05, 0.65), stand_base=(1.65, 0.45))

# cases e monitores nas laterais do palco
for sx, x in ((-1, -3.4), (1, 3.6)):
    box("Monitor", (x, 0.9, 0.22), (0.62, 0.5, 0.44), BLACK, rot=(0.5, 0, sx * 0.25), bevel=0.02)
    box("Case", (x * 1.15, 1.7, 0.32), (0.95, 0.62, 0.64), BLACK, bevel=0.02)
    box("CaseTampa", (x * 1.15, 1.7, 0.66), (0.97, 0.64, 0.05), STEEL)

# ---------- plateia ----------
seat_back = box("PoltronaEncostoProto", (0, 0, 0), (0.52, 0.13, 0.62), SEAT, bevel=0.05)
seat_cush = box("PoltronaAssentoProto", (0, 0, 0), (0.52, 0.48, 0.14), SEAT, bevel=0.05)
for row in range(13):
    y = 6.4 + row * 1.0
    z = 0.15 + row * 0.34
    box("DegrauPlateia", (0, y + 0.25, z - 0.28), (19, 1.05, 0.55), WALL)
    for col in range(-13, 14):
        if col == 0:  # corredor central
            continue
        x = col * 0.64 + (0.16 if row % 2 else -0.05)
        for proto, dz, dy, rx in ((seat_back, 0.62, 0.22, -0.12), (seat_cush, 0.30, -0.02, 0)):
            o = proto.copy(); scene.collection.objects.link(o)
            o.location = (x, y + dy, z + dz); o.rotation_euler = (rx, 0, 0)
seat_back.hide_render = seat_cush.hide_render = True
seat_back.location = seat_cush.location = (0, -50, -10)

# ---------- arquitetura: paredes, camarotes, colunas, cortina ----------
box("ParedeFundo", (0, 21.5, 4.5), (26, 0.6, 11), WALL)
for sx in (-1, 1):
    box("ParedeLateral", (sx * 10.5, 9, 4.5), (0.6, 26, 11), WALL)
    for tier, (tz, ty) in enumerate(((2.6, 7), (4.6, 8.5))):  # camarotes
        box("Camarote", (sx * 9.4, ty, tz), (2.0, 12, 0.35), WALL)
        box("CamaroteFrente", (sx * 8.45, ty, tz + 0.55), (0.18, 12, 1.1), GOLD)
    for cy in (2.5, 7, 11.5, 16):
        cyl("Coluna", (sx * 9.6, cy, 3.4), 0.34, 6.8, WALL, verts=24)
        torus("ColunaCapitel", (sx * 9.6, cy, 6.55), 0.40, 0.09, GOLD)
        sphere("Arandela", (sx * 9.15, cy, 3.6), 0.09,
               mat("LampadaQuente", (1, 0.62, 0.28), 0.4))
        bpy.context.object.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
            "Emission Color"].default_value = (1, 0.55, 0.22, 1)
        bpy.context.object.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
            "Emission Strength"].default_value = 6
# cortina com dobras (deslocamento senoidal)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 20.6, 4.6), rotation=(math.pi/2, 0, 0))
curtain = bpy.context.object; curtain.name = "Cortina"; curtain.dimensions = (15, 9.2, 0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
sub = curtain.modifiers.new("sub", 'SUBSURF'); sub.levels = 5
bpy.context.view_layer.objects.active = curtain
bpy.ops.object.modifier_apply(modifier="sub")
for v in curtain.data.vertices:
    v.co.z += math.sin(v.co.x * 3.4) * 0.34 + math.sin(v.co.x * 9.0) * 0.07
link(curtain, VELVET)
box("BandoCortina", (0, 20.4, 9.0), (15.5, 0.5, 1.5), VELVET, bevel=0.25)
for sx in (-1, 1):
    cyl("ColunaProscenio", (sx * 7.6, 19.8, 4.4), 0.45, 8.8, GOLD, verts=28)
box("VigaProscenio", (0, 19.8, 9.1), (16.5, 0.7, 1.1), WALL)
box("Teto", (0, 9, 10.2), (22, 27, 0.5), WALL)
# trelica de luz sobre a plateia
tube("Trelica", (-6, 6.5, 8.6), (6, 6.5, 8.6), 0.05, STEEL)
for lx in (-4.5, -2.2, 0, 2.2, 4.5):
    cyl("Refletor", (lx, 6.5, 8.35), 0.14, 0.34, BLACK, rot=(0.9, 0, 0), verts=20)
    sphere("LenteRefletor", (lx, 6.32, 8.22), 0.11, mat("Lente", (1, 0.8, 0.55), 0.3))
    bpy.context.object.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
        "Emission Color"].default_value = (1, 0.78, 0.5, 1)
    bpy.context.object.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
        "Emission Strength"].default_value = 14

# nevoa leve: volume de baixa densidade sobre palco/plateia
fog = box("Nevoa", (0, 6, 3.2), (19, 24, 7.5), None)
fm = bpy.data.materials.new("VolumeNevoa"); fm.use_nodes = True
fnt = fm.node_tree; fnt.nodes.clear()
out = fnt.nodes.new("ShaderNodeOutputMaterial")
vol = fnt.nodes.new("ShaderNodeVolumePrincipled")
vol.inputs["Density"].default_value = FOG
vol.inputs["Color"].default_value = (0.75, 0.72, 0.78, 1)
vol.inputs["Anisotropy"].default_value = 0.55
fnt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
fog.data.materials.append(fm)

# ---------- luzes (Luzia): quente no kit, rim azul, spots da sala ----------
world = bpy.data.worlds.new("Mundo"); scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.008, 0.012, 0.03, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.22

def light(name, typ, loc, energy, color, target=None, angle=None, size=None):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    if angle: ld.spot_size = angle; ld.spot_blend = 0.45
    if size: ld.shape = 'RECTANGLE'; ld.size = size[0]; ld.size_y = size[1]
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o); o.location = loc
    if target:
        d = Vector(target) - Vector(loc)
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(d.normalized())
    return o

light("KeyQuente", 'AREA', (0.4, -1.6, 4.6), 520, (1, 0.72, 0.45), target=(0.1, 0.2, 0.6), size=(3.5, 2.2))
light("TopoKit", 'SPOT', (0, 1.8, 6.5), 2600, (1, 0.78, 0.52), target=(0.1, 0, 0.6), angle=0.85)
light("RimAzulL", 'SPOT', (-6.5, 5.5, 4.2), 3200, (0.25, 0.45, 1.0), target=(0, 0, 0.8), angle=0.7)
light("RimAzulR", 'SPOT', (6.5, 5.5, 4.2), 3200, (0.25, 0.45, 1.0), target=(0, 0, 0.8), angle=0.7)
for i, lx in enumerate((-4.5, -2.2, 0, 2.2, 4.5)):
    light(f"SpotSala{i}", 'SPOT', (lx, 6.5, 8.4), 5200, (1, 0.82, 0.58),
          target=(lx * 0.35, -0.5, 0.4), angle=0.34)
light("CortinaLuz", 'AREA', (0, 15.5, 6.5), 1400, (1, 0.62, 0.42), target=(0, 20.6, 4.2), size=(9, 4))
light("PlateiaFraca", 'POINT', (0, 11, 7.5), 120, (1, 0.66, 0.4))

# ---------- camera ----------
cam_data = bpy.data.cameras.new("Camera"); cam_data.lens = 27
cam = bpy.data.objects.new("Camera", cam_data); scene.collection.objects.link(cam)
cam.location = (0.05, -3.15, 1.42)
target = Vector((0.08, 2.2, 0.92))
cam.rotation_mode = 'QUATERNION'
cam.rotation_quaternion = (target - Vector(cam.location)).to_track_quat('-Z', 'Y')
# mantem horizonte nivelado (roll zero)
scene.camera = cam

# ---------- render ----------
w, h = (int(x) for x in RES.lower().split("x"))
scene.render.resolution_x, scene.render.resolution_y = w, h
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = OUT
scene.view_settings.view_transform = 'Filmic'
scene.view_settings.look = 'Medium High Contrast'
scene.view_settings.exposure = -0.35
if ENGINE == "eevee":
    scene.render.engine = 'BLENDER_EEVEE'
    try:
        scene.eevee.taa_render_samples = 32
        scene.eevee.use_volumetric_lights = True
    except Exception:
        pass
else:
    scene.render.engine = 'CYCLES'
    cy = scene.cycles
    cy.samples = SAMPLES
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'; cy.use_denoising = True
    except Exception:
        cy.use_denoising = False
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.04
    cy.max_bounces = 6; cy.transparent_max_bounces = 4
    cy.volume_bounces = 1
    cy.device = 'CPU'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
bpy.ops.render.render(write_still=True)
print("RENDER_OK", OUT)
