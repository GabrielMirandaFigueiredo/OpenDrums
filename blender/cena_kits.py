# OpenDrums — Sala Grande + kits parametrizados (Blender 4.0)
# Base: cena_sala_grande.py (Studio vermelho aprovado). Ver secao de kits abaixo.
# Otto (modelagem) + Luzia (materiais/luz). Camera atras/acima do banquinho,
# olhando por cima do kit para plateia/cortina (conceito aprovado 28/12/2026).
# Uso: blender -b --python cena_sala_grande.py -- [--engine cycles|eevee]
#      [--samples N] [--res 1280x720] [--out caminho.png] [--blend caminho.blend]
import bpy, math, os, sys
from mathutils import Vector
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from logo_yaguarete import logo_decal
from pratos_luz import bronze_prato, malha_prato, aplicar_prato, softboxes_kit

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default
ENGINE = opt("--engine", "cycles")
SAMPLES = int(opt("--samples", "96"))
RES = opt("--res", "1280x720")
KIT = opt("--kit", "arena")
OUT = os.path.expanduser(opt("--out", f"~/workspace/opendrums/blender/kits/preview-kit-{KIT}.png"))
BLEND = os.path.expanduser(opt("--blend", f"~/workspace/opendrums/blender/kits/kit-{KIT}.blend"))
FOG = float(opt("--fog", "0.0052"))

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
CHROME= mat("Cromo", (0.82, 0.85, 0.89), 0.055, 1.0)
STEEL = mat("AcoEscuro", (0.25, 0.26, 0.28), 0.35, 1.0)
HEAD  = add_noise(mat("PelePorosa", (0.50, 0.465, 0.40), 0.88), 22, 0.08, (0.33, 0.30, 0.24), 0.45)
HEAD_K= add_noise(mat("PeleBumbo", (0.50, 0.47, 0.42), 0.84), 16, 0.07, (0.32, 0.30, 0.26), 0.4)
BRASS = bronze_prato("BronzePratoPolido", "polido")
BRASS_VARIANTES = {k: bronze_prato("BronzePrato_" + k, k) for k in ("tradicional", "escuro", "gasto")}
BLACK = mat("PretoFosco", (0.015, 0.015, 0.017), 0.55)
LEATHER = add_noise(mat("CouroBanquinho", (0.02, 0.018, 0.018), 0.42), 35, 0.18)
WOOD  = add_noise(mat("PalcoMadeira", (0.07, 0.032, 0.013), 0.44), 4, 0.12, (0.17, 0.08, 0.03), 0.65)
RUG   = add_noise(mat("Tapete", (0.022, 0.020, 0.028), 0.95), 30, 0.25, (0.07, 0.014, 0.014), 0.4)
VELVET= mat("VeludoVermelho", (0.155, 0.004, 0.008), 0.92, sheen=1.0)
SEAT  = mat("Poltrona", (0.085, 0.0035, 0.006), 0.88, sheen=0.8)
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
def drum(name, loc, diameter, depth, shell_mat, tilt_x=0.0, lugs=8, head_mat=HEAD, legs=False, hw=None):
    hw = hw or CHROME
    """Casco + peles + aros + canoas. Eixo local Z, inclinado p/ camera."""
    root = bpy.data.objects.new(name, None); scene.collection.objects.link(root)
    root.location = loc; root.rotation_euler = (tilt_x, 0, 0)
    r = diameter / 2
    parts = []
    parts.append(cyl(name+"_casco", (0, 0, 0), r, depth, shell_mat, verts=64, cap=False))
    parts.append(cyl(name+"_peleTopo", (0, 0, depth/2), r*0.985, 0.006, head_mat, verts=64))
    parts.append(cyl(name+"_peleBaixo", (0, 0, -depth/2), r*0.985, 0.006, head_mat, verts=64))
    parts.append(torus(name+"_aroTopo", (0, 0, depth/2), r*1.005, 0.011, hw))
    parts.append(torus(name+"_aroBaixo", (0, 0, -depth/2), r*1.005, 0.011, hw))
    for i in range(lugs):
        a = 2 * math.pi * i / lugs + 0.2
        x, y = math.cos(a) * (r + 0.008), math.sin(a) * (r + 0.008)
        parts.append(cyl(name+"_canoa", (x, y, 0), 0.013, depth*0.55, hw, verts=12))
        parts.append(cyl(name+"_parafuso", (x*1.01, y*1.01, depth/2 + 0.008), 0.004, 0.03, STEEL, verts=8))
    if legs:
        for a in (0.6, 2.5, 4.4):
            x, y = math.cos(a) * r * 0.95, math.sin(a) * r * 0.95
            parts.append(tube(name+"_perna", (x, y, depth*0.1), (x*1.15, y*1.15, -loc[2] + 0.02), 0.007, hw))
    for p in parts: parent_to(p, root)
    return root

def cymbal(name, loc, diameter, tilt=(0.28, 0.1, 0)):
    """Prato v2 (pratos_luz): cupula/arco/borda por tipo, sulcos de torno,
    martelamento raso, bronze por carater do kit."""
    me = malha_prato(name, diameter)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = tilt
    aplicar_prato(o, globals().get("BRASS_ATUAL", BRASS))
    cyl(name+"_feltro", (loc[0], loc[1], loc[2] + 0.035), 0.016, 0.02, FELT, verts=16)
    cyl(name+"_borboleta", (loc[0], loc[1], loc[2] + 0.055), 0.011, 0.022, STEEL, verts=12)
    return o

HW = CHROME
def stand(name, base, top, boom_to=None):
    bx, by = base
    for a in (0.5, 2.6, 4.7):
        tube(name+"_pe", (bx, by, 0.32), (bx + math.cos(a)*0.34, by + math.sin(a)*0.34, 0.01), 0.011, HW)
    tube(name+"_mastro", (bx, by, 0.05), top, 0.013, HW)
    cyl(name+"_castanha", (bx, by, 0.34), 0.028, 0.06, STEEL, verts=16)
    if boom_to:
        tube(name+"_boom", top, boom_to, 0.009, HW)

# Microfones (Gabriel 28/12): overheads condensador diafragma grande tipo
# C414, sem cabos; demais dinamico tipo SM57. Sem logos de terceiros.
def _mic_mats():
    if "_MIC_MATS" in globals():
        try:
            _ = globals()["_MIC_MATS"]['mesh'].name
            if globals()["_MIC_MATS"]['mesh'].name in bpy.data.materials:
                return globals()["_MIC_MATS"]
        except Exception:
            pass
    def get(n, c, r, m=0.0):
        if n in bpy.data.materials: return bpy.data.materials[n]
        mm = bpy.data.materials.new(n); mm.use_nodes = True
        b = mm.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*c, 1)
        b.inputs["Roughness"].default_value = r
        b.inputs["Metallic"].default_value = m
        return mm
    mesh = get("MicGradeMetalica", (0.30, 0.31, 0.33), 0.42, 0.9)
    nt = mesh.node_tree; bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexCoord"); noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 180; noise.inputs["Detail"].default_value = 2
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    globals()["_MIC_MATS"] = dict(
        body=get("MicCorpoGrafite", (0.045, 0.047, 0.052), 0.38, 0.65),
        dark=get("MicPreto", (0.012, 0.012, 0.014), 0.5, 0.2),
        mesh=mesh, chrome=CHROME, steel=STEEL)
    return globals()["_MIC_MATS"]

def _orient(obj, d):
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    return obj

def mic(name, pos, target, stand_base=None, boom_from=None):
    """Overhead = condensador grande (corpo retangular largo, grade frontal,
    shockmount elastico), sem cabo solto. Demais = dinamico fino tipo SM57."""
    pos, d = Vector(pos), (Vector(target) - Vector(pos)).normalized()
    MM = _mic_mats(); overhead = name.lower().startswith("overhead")
    if overhead:
        # eixo local Z aponta p/ o kit; X horizontal (largura do corpo)
        x = Vector((0, 0, 1)).cross(d)
        x = x.normalized() if x.length > 0.01 else Vector((1, 0, 0))
        y = d.cross(x).normalized()
        root = bpy.data.objects.new(name, None); scene.collection.objects.link(root)
        from mathutils import Matrix
        m = Matrix.Identity(4)
        m.col[0][:3], m.col[1][:3], m.col[2][:3] = x, y, d
        m.col[3][:3] = pos
        root.matrix_world = m
        bpy.context.view_layer.update()
        parts = [
            box(name+"_corpo", (0, 0, -0.035), (0.078, 0.038, 0.105), MM['body'], bevel=0.010),
            box(name+"_grade", (0, 0, 0.055), (0.072, 0.034, 0.085), MM['mesh'], bevel=0.012),
            box(name+"_anel", (0, 0, 0.008), (0.082, 0.042, 0.012), MM['steel'], bevel=0.004),
            cyl(name+"_conector", (0, 0, -0.105), 0.011, 0.035, MM['dark'], verts=16),
            torus(name+"_shockmount", (0, 0, -0.01), 0.068, 0.006, MM['dark']),
        ]
        for sx in (-1, 1):
            for sz in (-1, 1):
                parts.append(tube(name+"_elastico", (sx*0.066, 0, -0.01),
                                  (sx*0.036, 0, -0.01 + sz*0.045), 0.0022, MM['dark']))
        parts.append(tube(name+"_bracoShock", (0, 0, -0.078), (0, 0, -0.16), 0.007, MM['steel']))
        for p in parts:  # coords locais: inversa identidade
            p.parent = root; p.matrix_parent_inverse = Matrix.Identity(4)
        mount = pos - d * 0.16
    else:
        _orient(cyl(name+"_corpo", pos - d*0.02, 0.0165, 0.125, MM['body'], verts=24), d)
        _orient(cyl(name+"_colar", pos + d*0.045, 0.019, 0.014, MM['dark'], verts=24), d)
        _orient(sphere(name+"_grade", pos + d*0.082, 0.025, MM['mesh'], scale=(1, 1, 1.35)), d)
        _orient(cyl(name+"_conector", pos - d*0.095, 0.010, 0.028, MM['dark'], verts=16), d)
        mount = pos - d * 0.07
    if stand_base:
        top = boom_from or (stand_base[0], stand_base[1], pos[2] - 0.25)
        stand(name+"_pedestal", stand_base, top, boom_to=mount)
    # Cabos (Gabriel 28/12): nada solto/pendurado — enrolado com capricho
    # descendo pelo pedestal, preso com velcro, bobina arrumada no pe.
    if stand_base:
        bx, by = stand_base
        top_z = top[2]
        pts = [tuple(mount),
               ((mount[0]+bx)/2, (mount[1]+by)/2, (mount[2]+top_z)/2 - 0.03)]
        turns = max(2.0, (top_z - 0.38) / 0.24); steps = 56
        for i in range(steps + 1):
            t = i / steps; a = t * turns * 2 * math.pi
            pts.append((bx + math.cos(a)*0.026, by + math.sin(a)*0.026,
                        top_z - t * max(0.1, top_z - 0.38)))
        for i in range(25):  # bobina no chao ao pe do tripé
            t = i / 24; a = t * 2.2 * 2 * math.pi
            r = 0.16 - t * 0.05
            pts.append((bx + 0.20 + math.cos(a)*r, by - 0.12 + math.sin(a)*r, 0.018))
        cable(name+"_caboEnrolado", pts, radius=0.0045)
        for vz in (top_z - 0.12, max(0.45, top_z*0.55)):  # tiras de velcro
            torus(name+"_velcro", (bx, by, vz), 0.020, 0.007, MM['dark'])

# ---------- palco / tapete ----------
box("Palco", (0, -1.0, -0.06), (22, 10, 0.12), WOOD)
# tabuas: linhas escuras finas sobre o palco
for i in range(-14, 15):
    box("TabuaLinha", (i * 0.62, -1.0, 0.002), (0.012, 9.8, 0.004), BLACK)
box("Tapete", (0.05, -0.35, 0.012), (3.6, 2.9, 0.024), RUG)
box("TapeteBorda", (0.05, -0.35, 0.008), (3.8, 3.1, 0.014), VELVET)

# ---------- kits parametrizados (frente 2, madrugada 28/12/2026) ----------
# Mesma Sala Grande / camera / ergonomia da base aprovada; varia material do
# casco, tamanhos/configuracao, ferragens, peles e extras por kit.
# Uso: blender -b --python cena_kits.py -- --kit arena [--samples 48]
#      [--res 960x540] [--out caminho.png] [--blend caminho.blend]
HEAD_DARK = add_noise(mat("PeleEscura", (0.035, 0.035, 0.04), 0.62), 20, 0.08, (0.09, 0.09, 0.10), 0.5)
HEAD_WORN = add_noise(mat("PeleGasta", (0.48, 0.42, 0.33), 0.9), 18, 0.14, (0.26, 0.21, 0.15), 0.6)
HW_AGED = mat("FerragemEnvelhecida", (0.30, 0.24, 0.18), 0.48, 1.0)
HW_BLACK = mat("FerragemPreta", (0.03, 0.03, 0.035), 0.42, 0.9)
HW_RED = mat("FerragemVermelhoEscuro", (0.045, 0.003, 0.004), 0.45, 0.7)
BRONZE_SNARE = add_noise(mat("CaixaBronze", (0.30, 0.16, 0.06), 0.34, 1.0), 30, 0.2, (0.48, 0.28, 0.12), 0.5)

def shell(name, c1, c2, rough, coat=0.0, metal=0.0, scale=7, bump=0.06, mix=0.65):
    return add_noise(mat(name, c1, rough, metal, clearcoat=coat), scale, bump, c2, mix)

KITS = {
 # nome: casco, caixa(None=casco), ferragem, pele, bumbo(d,prof), tons[(d,prof)],
 #       surdos[(d,prof)], caixa_tam(d,prof), extras
 "arena":   dict(shell=shell("ArenaAzulProfundo", (0.004,0.012,0.085), (0.012,0.055,0.30), 0.16, coat=0.9),
                 snare=BRONZE_SNARE, hw=CHROME, head=HEAD, kick=(0.61,0.46),
                 toms=[(0.28,0.21),(0.305,0.23),(0.33,0.25)], floors=[(0.41,0.38),(0.46,0.42)],
                 snare_sz=(0.356,0.165), extras=[]),
 "rusty":   dict(shell=shell("RustyFerrugem", (0.085,0.030,0.012), (0.30,0.105,0.032), 0.74, scale=9, bump=0.38, mix=0.85),
                 snare=None, hw=HW_AGED, head=HEAD_WORN, kick=(0.56,0.42),
                 toms=[(0.30,0.24),(0.33,0.26)], floors=[(0.38,0.38),(0.43,0.42)],
                 snare_sz=(0.356,0.165), extras=[]),
 "unruly":  dict(shell=shell("UnrulyVerdeOliva", (0.032,0.042,0.011), (0.115,0.135,0.040), 0.68, scale=8, bump=0.32, mix=0.8),
                 snare=None, hw=HW_AGED, head=HEAD_WORN, kick=(0.56,0.42),
                 toms=[(0.30,0.23),(0.33,0.25)], floors=[(0.38,0.38),(0.43,0.42)],
                 snare_sz=(0.356,0.14), extras=[]),
 "jazz":    dict(shell=shell("JazzMadeiraNatural", (0.40,0.26,0.135), (0.63,0.46,0.27), 0.38, coat=0.35, scale=5, bump=0.08, mix=0.6),
                 snare=None, hw=CHROME, head=HEAD, kick=(0.46,0.36),
                 toms=[(0.25,0.20)], floors=[(0.33,0.33)],
                 snare_sz=(0.33,0.127), extras=[]),
 "brushes": dict(shell=shell("BrushesAmbar", (0.28,0.105,0.018), (0.56,0.27,0.065), 0.30, coat=0.6, scale=6, bump=0.07),
                 snare=CHROME, hw=CHROME, head=HEAD, kick=(0.46,0.36),
                 toms=[(0.25,0.20),(0.28,0.22)], floors=[(0.36,0.36)],
                 snare_sz=(0.356,0.14), extras=["brushes"]),
 "metal":   dict(shell=shell("MetalPretoFosco", (0.007,0.007,0.008), (0.030,0.030,0.034), 0.52, scale=10, bump=0.10, mix=0.5),
                 snare=None, hw=HW_BLACK, head=HEAD_DARK, kick=(0.56,0.46),
                 toms=[(0.28,0.22),(0.305,0.24)], floors=[(0.38,0.38),(0.43,0.42)],
                 snare_sz=(0.356,0.165), extras=["double_pedal","extra_cymbals"]),
 "extreme": dict(shell=shell("ExtremeGrafite", (0.016,0.016,0.020), (0.038,0.004,0.004), 0.38, metal=0.3, scale=8, bump=0.12, mix=0.35),
                 snare=None, hw=HW_RED, head=HEAD_DARK, kick=(0.58,0.46),
                 toms=[(0.30,0.24),(0.33,0.26)], floors=[(0.41,0.40),(0.46,0.44)],
                 snare_sz=(0.356,0.19), extras=["china","splash"]),
 "naked":   dict(shell=shell("NakedBrancoCru", (0.70,0.64,0.54), (0.84,0.80,0.70), 0.82, scale=6, bump=0.10, mix=0.55),
                 snare=None, hw=CHROME, head=HEAD, kick=(0.56,0.42),
                 toms=[(0.30,0.22),(0.33,0.24)], floors=[(0.36,0.36),(0.41,0.40)],
                 snare_sz=(0.356,0.14), extras=[]),
 "vintage": dict(shell=shell("VintageDouradoEnvelhecido", (0.36,0.24,0.075), (0.66,0.49,0.19), 0.44, metal=0.55, scale=60, bump=0.28, mix=0.7),
                 snare=None, hw=HW_AGED, head=HEAD_WORN, kick=(0.51,0.36),
                 toms=[(0.28,0.21),(0.305,0.23)], floors=[(0.36,0.36),(0.41,0.40)],
                 snare_sz=(0.356,0.14), extras=[]),
 "garage":  dict(shell=shell("GarageGasto", (0.30,0.022,0.014), (0.78,0.72,0.62), 0.76, scale=4.5, bump=0.34, mix=0.85),
                 snare=None, hw=HW_AGED, head=HEAD_WORN, kick=(0.457,0.36),   # 18"
                 toms=[(0.305,0.23)], floors=[(0.356,0.36)],                  # 12" / 14"
                 snare_sz=(0.356,0.127), extras=["reduced"]),                 # 14x5"
}
if KIT not in KITS:
    raise SystemExit(f"kit desconhecido: {KIT} (opcoes: {', '.join(KITS)})")
cfg = KITS[KIT]
BRASS_ATUAL = BRASS_VARIANTES.get({"jazz": "tradicional", "brushes": "tradicional",
    "vintage": "gasto", "garage": "gasto", "rusty": "gasto", "unruly": "escuro",
    "metal": "escuro", "extreme": "escuro"}.get(KIT, ""), BRASS)
SHELL, HW = cfg["shell"], cfg["hw"]
SNARE_MAT = cfg["snare"] or SHELL
HEAD_M = cfg["head"]
HEAD_KM = HEAD_DARK if HEAD_M is HEAD_DARK else (HEAD_WORN if HEAD_M is HEAD_WORN else HEAD_K)

kd, kdep = cfg["kick"]
kick_y, kick_z = 0.02 + kdep/2, kd/2 + 0.01
kick_root = drum("Bumbo", (0.05, kick_y, kick_z), kd, kdep, SHELL, tilt_x=math.pi/2, lugs=10, head_mat=HEAD_KM, hw=HW)
# logo Yaguarete na pele visivel do bumbo, acima do ponto do batedor (sem cobrir furo)
logo_decal(kick_root, (0, kd * 0.19, kdep / 2 + 0.005), kd * 0.46)
for sx in (-1, 1):
    tube("Espora", (0.05 + sx*(kd/2-0.01), kick_y+0.02, kick_z+0.04),
         (0.05 + sx*(kd/2+0.10), 0.02, 0.01), 0.009, HW)
if KIT == "garage":  # furo gasto na pele do bumbo
    cyl("FuroBumbo", (0.16, 0.012, 0.20), 0.045, 0.008, BLACK, rot=(math.pi/2, 0, 0), verts=24)

tom_xy = {1: [(-0.14, 0.16)], 2: [(-0.15, 0.20), (0.19, 0.22)],
          3: [(-0.35, 0.24), (-0.02, 0.29), (0.33, 0.24)]}[len(cfg["toms"])]
tom_z = max(0.60, kick_z + kd/2 + 0.09)
for i, ((td, tdep), (tx, ty)) in enumerate(zip(cfg["toms"], tom_xy)):
    drum(f"Tom{i+1}", (tx, ty, tom_z), td, tdep, SHELL, tilt_x=0.38, lugs=6, head_mat=HEAD_M, hw=HW)
tube("SuporteTons", (0.02, 0.24, kick_z + kd/2 - 0.05), (0.02, 0.24, tom_z - 0.05), 0.016, HW)

sd, sdep = cfg["snare_sz"]
drum("Caixa", (-0.43, -0.30, 0.56), sd, sdep, SNARE_MAT, tilt_x=0.10, lugs=10, head_mat=HEAD_M, hw=HW)
stand("EstanteCaixa", (-0.43, -0.32), (-0.43, -0.32, 0.46))
for a in (0.4, 2.5, 4.6):
    tube("CestaCaixa", (-0.43, -0.32, 0.46),
         (-0.43 + math.cos(a)*0.17, -0.32 + math.sin(a)*0.17, 0.50), 0.007, HW)

floor_xy = {1: [(0.52, -0.12)], 2: [(0.56, -0.08), (0.94, -0.34)]}[len(cfg["floors"])]
for i, ((fd, fdep), (fx, fy)) in enumerate(zip(cfg["floors"], floor_xy)):
    drum(f"Surdo{i+1}", (fx, fy, fdep/2 + 0.09), fd, fdep, SHELL, tilt_x=0.06,
         lugs=8, head_mat=HEAD_M, legs=True, hw=HW)

# chimbal / crashes / ride — ajuste Gabriel 28/12 15:30: em TODOS os kits
# pratos mais baixos e mais perto do kit (estavam afastados). Tres faixas:
# padrao, baixa (tambores menores) e extra (Jazz direita + ride do Garage,
# onde a ausencia de tons aumenta a impressao de distancia — 15:30/15:31).
stand("EstanteChimbal", (-0.76, -0.38), (-0.76, -0.38, 0.73))
cymbal("ChimbalBaixo", (-0.76, -0.38, 0.745), 0.36, tilt=(math.pi - 0.05, 0.03, 0))
cymbal("ChimbalTopo", (-0.76, -0.38, 0.78), 0.36, tilt=(0.05, 0.03, 0))
tube("VaretaChimbal", (-0.76, -0.38, 0.73), (-0.76, -0.38, 0.94), 0.004, STEEL)
box("PedalChimbal", (-0.76, -0.72, 0.035), (0.09, 0.30, 0.015), STEEL, rot=(0.16, 0, 0))
CYM_LOW = KIT in ("jazz", "brushes", "vintage", "garage")
crash_l = (-0.52, 0.02, 0.98) if CYM_LOW else (-0.56, 0.08, 1.04)
crash_l_base = (-0.66, 0.24) if CYM_LOW else (-0.70, 0.30)
stand("EstanteCrashL", crash_l_base, (*crash_l_base, crash_l[2] - 0.16),
      boom_to=(crash_l[0], crash_l[1], crash_l[2] - 0.02))
cymbal("CrashEsq", crash_l, 0.43, tilt=(0.34, 0.14, 0))
ride_d = 0.46 if "reduced" in cfg["extras"] else 0.51
if KIT in ("jazz", "garage"):      # aproximacao extra a direita
    ride, ride_base = (0.62, -0.16, 0.88), (0.86, 0.06)
elif CYM_LOW:
    ride, ride_base = (0.70, -0.12, 0.90), (0.94, 0.12)
else:
    ride, ride_base = (0.76, -0.06, 0.94), (1.00, 0.18)
stand("EstanteRide", ride_base, (*ride_base, ride[2] - 0.12),
      boom_to=(ride[0], ride[1], ride[2] - 0.02))
cymbal("Ride", ride, ride_d, tilt=(0.30, -0.16, 0))
if "reduced" not in cfg["extras"]:
    if KIT == "jazz":              # crash direito BEM mais perto
        crash_r, crash_r_base = (0.26, 0.18, 1.00), (0.40, 0.40)
    elif CYM_LOW:
        crash_r, crash_r_base = (0.32, 0.26, 1.04), (0.46, 0.48)
    else:
        crash_r, crash_r_base = (0.36, 0.32, 1.10), (0.50, 0.54)
    stand("EstanteCrashR", crash_r_base, (*crash_r_base, crash_r[2] - 0.18),
          boom_to=(crash_r[0], crash_r[1], crash_r[2] - 0.02))
    cymbal("CrashDir", crash_r, 0.40, tilt=(0.38, -0.08, 0))
if "extra_cymbals" in cfg["extras"]:  # metal: crash extra + china + splash
    stand("EstanteCrashL2", (-1.02, 0.62), (-1.02, 0.62, 1.04), boom_to=(-0.88, 0.42, 1.16))
    cymbal("CrashEsq2", (-0.88, 0.42, 1.18), 0.40, tilt=(0.36, 0.18, 0))
    stand("EstanteChina", (1.20, 0.56), (1.20, 0.56, 1.00), boom_to=(1.05, 0.34, 1.12))
    cymbal("China", (1.05, 0.34, 1.14), 0.45, tilt=(0.52, -0.20, 0))
    stand("EstanteSplash", (0.02, 0.72), (0.02, 0.72, 0.96), boom_to=(0.02, 0.52, 1.06))
    cymbal("Splash", (0.02, 0.52, 1.08), 0.25, tilt=(0.30, 0.05, 0))
if "china" in cfg["extras"]:
    stand("EstanteChina", (1.20, 0.56), (1.20, 0.56, 1.00), boom_to=(1.05, 0.34, 1.12))
    cymbal("China", (1.05, 0.34, 1.14), 0.45, tilt=(0.52, -0.20, 0))
if "splash" in cfg["extras"]:
    stand("EstanteSplash", (-0.02, 0.72), (-0.02, 0.72, 0.94), boom_to=(-0.02, 0.52, 1.03))
    cymbal("Splash", (-0.02, 0.52, 1.05), 0.25, tilt=(0.30, 0.05, 0))

# banquinho primeiro plano (inalterado)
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

# pedal do bumbo (+ escravo do pedal duplo no metal)
box("PedalBase", (0.05, -0.40, 0.018), (0.11, 0.34, 0.012), STEEL)
box("PedalSapata", (0.05, -0.44, 0.055), (0.085, 0.27, 0.012), HW, rot=(0.30, 0, 0))
for sx in (-1, 1):
    tube("PedalPoste", (0.05 + sx*0.05, -0.25, 0.02), (0.05 + sx*0.05, -0.25, 0.20), 0.008, HW)
tube("PedalEixo", (-0.01, -0.25, 0.20), (0.11, -0.25, 0.20), 0.009, STEEL)
tube("BatedorHaste", (0.05, -0.25, 0.20), (0.05, -0.08, 0.33), 0.006, STEEL)
cyl("BatedorFeltro", (0.05, -0.065, 0.345), 0.026, 0.045, FELT, rot=(math.pi/2 - 0.4, 0, 0), verts=20)
if "double_pedal" in cfg["extras"]:
    box("PedalDuploBase", (-0.34, -0.52, 0.018), (0.11, 0.34, 0.012), STEEL, rot=(0, 0, 0.35))
    box("PedalDuploSapata", (-0.36, -0.56, 0.055), (0.085, 0.27, 0.012), HW, rot=(0.30, 0, 0.35))
    tube("PedalDuploEixo", (-0.30, -0.38, 0.10), (-0.02, -0.27, 0.14), 0.008, STEEL)
    tube("Batedor2Haste", (-0.01, -0.25, 0.20), (-0.03, -0.08, 0.33), 0.006, STEEL)
    cyl("Batedor2Feltro", (-0.035, -0.065, 0.345), 0.026, 0.045, FELT, rot=(math.pi/2 - 0.4, 0, 0), verts=20)

# baquetas no chao + toalha (inalterados); vassourinhas na caixa (brushes)
for i, dx in enumerate((0, 0.035)):
    tube("Baqueta", (0.62 + dx, -1.05, 0.035), (0.80 + dx, -0.62, 0.035), 0.008, STICK)
    sphere("BaquetaPonta", (0.805 + dx, -0.605, 0.035), 0.011, STICK, scale=(1, 1.5, 1))
box("Toalha", (0.95, -0.85, 0.045), (0.34, 0.30, 0.07), BLACK, bevel=0.03)
if "brushes" in cfg["extras"]:
    for j, (ox, ang) in enumerate(((-0.05, 0.5), (0.03, 0.72))):
        hx, hy, hz = -0.43 + ox, -0.42, 0.645
        fx, fy = hx + math.sin(ang)*0.20, hy + math.cos(ang)*0.20
        tube("VassourinhaCabo", (hx - math.sin(ang)*0.10, hy - math.cos(ang)*0.10, hz), (fx, fy, hz), 0.007, STICK)
        for k in range(9):  # leque de fios
            spread = (k - 4) * 0.055
            tube("VassourinhaFio", (fx, fy, hz),
                 (fx + math.sin(ang+spread)*0.11, fy + math.cos(ang+spread)*0.11, hz + 0.004), 0.0013, STEEL)

# microfones
mic("MicCaixa", (-0.62, -0.08, 0.74), (-0.43, -0.30, 0.60), stand_base=(-0.82, 0.18))
if "reduced" not in cfg["extras"]:
    mic("MicTom1", (-0.28, 0.48, 0.94), (-0.15, 0.20, 0.76), stand_base=(-0.48, 0.80))
    if len(cfg["toms"]) > 1:
        mic("MicTom2", (0.34, 0.52, 0.96), (0.19, 0.22, 0.77), stand_base=(0.55, 0.85))
    mic("MicSurdo", (1.18, -0.10, 0.80), (0.94, -0.34, 0.62), stand_base=(1.38, 0.22))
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
world.node_tree.nodes["Background"].inputs[1].default_value = 0.13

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

light("KeyQuente", 'AREA', (-1.4, -2.2, 4.4), 560, (1, 0.76, 0.52), target=(0.1, 0.2, 0.6), size=(4.2, 2.6))
light("FillFrio", 'AREA', (2.6, -2.8, 1.7), 80, (0.72, 0.84, 1.0), target=(0.1, 0.1, 0.7), size=(3.0, 1.8))
softboxes_kit()
light("TopoKit", 'SPOT', (0, 2.4, 6.5), 1650, (1, 0.80, 0.56), target=(0.1, 0, 0.6), angle=0.66)
light("RimAzulL", 'SPOT', (-6.5, 5.5, 4.2), 2050, (0.38, 0.55, 1.0), target=(0, 0, 0.8), angle=0.58)
light("RimAzulR", 'SPOT', (6.5, 5.5, 4.2), 2050, (0.38, 0.55, 1.0), target=(0, 0, 0.8), angle=0.58)
for i, lx in enumerate((-4.5, -2.2, 0, 2.2, 4.5)):
    light(f"SpotSala{i}", 'SPOT', (lx, 6.5, 8.4), 3600, (1, 0.84, 0.62),
          target=(lx * 0.35, -0.5, 0.4), angle=0.34)
light("CortinaLuz", 'AREA', (0, 15.5, 6.5), 850, (1, 0.66, 0.46), target=(0, 20.6, 4.2), size=(9, 4))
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
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'None'
scene.view_settings.exposure = -0.28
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
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.08  # HD 29/12 qualidade prioritaria (Gabriel 02:24): samples 32 + OIDN + downscale
    cy.max_bounces = 5; cy.transparent_max_bounces = 2
    cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 2
    cy.volume_bounces = 0; cy.sample_clamp_indirect = 5.0
    cy.caustics_reflective = False; cy.caustics_refractive = False; cy.blur_glossy = 1.0
    try: cy.volume_step_rate = 3.0
    except Exception: pass
    cy.device = 'CPU'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
bpy.ops.render.render(write_still=True)
print("RENDER_OK", OUT)
