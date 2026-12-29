# OpenDrums — Sala Grande v2 (madrugada 28/12: luz de teatro, veludo, poltronas)
# Base v1 aprovada; ergonomia/camera identicas. Ressalvas da Severa atacadas.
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
SAMPLES = int(opt("--samples", "128"))
RES = opt("--res", "1280x720")
OUT = os.path.expanduser(opt("--out", "~/workspace/opendrums/blender/preview-sala-grande-v2.png"))
BLEND = os.path.expanduser(opt("--blend", "~/workspace/opendrums/blender/sala-grande-v2.blend"))
FOG = float(opt("--fog", "0.0032"))

# ---------- cena limpa ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- materiais (Luzia) ----------
def mat(name, color, rough=0.5, metal=0.0, sheen=0.0, clearcoat=0.0, sheen_color=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = sheen
        if "Sheen Roughness" in bsdf.inputs: bsdf.inputs["Sheen Roughness"].default_value = 0.42
        if sheen_color and "Sheen Color" in bsdf.inputs:
            bsdf.inputs["Sheen Color"].default_value = (*sheen_color, 1)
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

def add_streaks(m, sx, sy, bump=0.2, color2=None, mix=0.5):
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (sx, sy, 1)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5; noise.inputs["Detail"].default_value = 5
    nt.links.new(tex.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    if bump:
        b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = bump
        b.inputs["Distance"].default_value = 0.015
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

RED   = add_noise(mat("VermelhoLaqueado", (0.085, 0.004, 0.007), 0.13, clearcoat=0.95), 7, 0.04, (0.24, 0.016, 0.014), 0.65)
CHROME= mat("Cromo", (0.82, 0.85, 0.89), 0.055, 1.0)
STEEL = mat("AcoEscuro", (0.20, 0.21, 0.23), 0.32, 1.0)
HEAD  = add_noise(mat("PelePorosa", (0.50, 0.46, 0.39), 0.85), 22, 0.08, (0.32, 0.28, 0.22), 0.45)
HEAD_K= add_noise(mat("PeleBumbo", (0.50, 0.46, 0.41), 0.8), 16, 0.06, (0.30, 0.27, 0.23), 0.4)
BRASS = bronze_prato("BronzePratoPolido", "polido")
BLACK = mat("PretoFosco", (0.012, 0.012, 0.014), 0.55)
LEATHER = add_noise(mat("CouroBanquinho", (0.018, 0.016, 0.016), 0.38, clearcoat=0.35), 35, 0.14)
WOOD  = add_streaks(mat("PalcoMadeira", (0.034, 0.016, 0.006), 0.34, clearcoat=0.45), 2.5, 0.35, 0.10, (0.095, 0.046, 0.016), 0.6)
WOOD2 = add_streaks(mat("PalcoMadeira2", (0.026, 0.012, 0.005), 0.38, clearcoat=0.4), 2.5, 0.35, 0.10, (0.075, 0.036, 0.013), 0.6)
WOOD3 = add_streaks(mat("PalcoMadeira3", (0.044, 0.021, 0.008), 0.32, clearcoat=0.5), 2.5, 0.35, 0.10, (0.115, 0.056, 0.020), 0.6)
RUG   = add_noise(mat("Tapete", (0.016, 0.014, 0.020), 0.95), 30, 0.25, (0.050, 0.010, 0.010), 0.4)
RUG_B = mat("TapeteBordaEscura", (0.045, 0.006, 0.008), 0.92, sheen=0.6, sheen_color=(0.30, 0.03, 0.03))
VELVET= add_streaks(mat("VeludoVermelho", (0.115, 0.005, 0.008), 0.93, sheen=1.0,
                        sheen_color=(0.52, 0.045, 0.055)), 7.0, 0.30, 0.22, (0.27, 0.014, 0.018), 0.55)
VELVET_D = add_streaks(mat("VeludoEscuro", (0.048, 0.002, 0.004), 0.94, sheen=1.0,
                        sheen_color=(0.40, 0.03, 0.04)), 7.0, 0.30, 0.22, (0.13, 0.007, 0.010), 0.55)
SEATS = [add_noise(mat(f"Poltrona{i}", c, 0.88, sheen=0.85, sheen_color=(0.42, 0.035, 0.04)), 18, 0.10)
         for i, c in enumerate(((0.125, 0.006, 0.009), (0.105, 0.005, 0.007), (0.145, 0.007, 0.010)))]
SEAT  = SEATS[0]
ARM   = add_noise(mat("BracoPoltrona", (0.030, 0.014, 0.006), 0.35, clearcoat=0.5), 6, 0.08, (0.07, 0.034, 0.014), 0.5)
WALL  = add_noise(mat("ParedeTeatro", (0.048, 0.031, 0.020), 0.85), 3, 0.1, (0.095, 0.062, 0.035), 0.5)
WALL_D= add_noise(mat("ParedeEscura", (0.020, 0.014, 0.010), 0.88), 3, 0.1, (0.045, 0.030, 0.018), 0.5)
GOLD  = mat("DouradoVelho", (0.34, 0.22, 0.07), 0.48, 0.85)
FELT  = mat("Feltro", (0.68, 0.65, 0.59), 0.95)
STICK = mat("Baqueta", (0.65, 0.46, 0.26), 0.6)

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
    """Prato v2 (pratos_luz): cupula/arco/borda por tipo, sulcos, bronze B20."""
    me = malha_prato(name, diameter)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = tilt
    aplicar_prato(o, BRASS)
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
_woods = (WOOD, WOOD2, WOOD3, WOOD2)
for i in range(-14, 15):
    box("Tabua", (i * 0.62, -1.0, 0.0015), (0.60, 9.8, 0.003), _woods[i % 4])
    box("TabuaLinha", (i * 0.62 + 0.31, -1.0, 0.002), (0.010, 9.8, 0.004), WALL_D)
box("Tapete", (0.05, -0.35, 0.012), (3.6, 2.9, 0.024), RUG)
box("TapeteBorda", (0.05, -0.35, 0.008), (3.8, 3.1, 0.014), RUG_B)

# ---------- kit (Studio vermelho) ----------
# bumbo 22x18, eixo Y, pele batedora p/ camera
kick = drum("Bumbo", (0.05, 0.24, 0.29), 0.56, 0.46, RED, tilt_x=math.pi/2, lugs=10, head_mat=HEAD_K)
logo_decal(kick, (0, 0.56 * 0.19, 0.46 / 2 + 0.005), 0.56 * 0.46)  # onca Yaguarete na pele do bumbo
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
stand("EstanteChimbal", (-0.76, -0.38), (-0.76, -0.38, 0.73))
cymbal("ChimbalBaixo", (-0.76, -0.38, 0.745), 0.36, tilt=(math.pi - 0.05, 0.03, 0))
cymbal("ChimbalTopo", (-0.76, -0.38, 0.78), 0.36, tilt=(0.05, 0.03, 0))
tube("VaretaChimbal", (-0.76, -0.38, 0.73), (-0.76, -0.38, 0.94), 0.004, STEEL)
box("PedalChimbal", (-0.76, -0.72, 0.035), (0.09, 0.30, 0.015), STEEL, rot=(0.16, 0, 0))
# crashes e ride
stand("EstanteCrashL", (-0.70, 0.30), (-0.70, 0.30, 0.88), boom_to=(-0.56, 0.08, 1.02))
cymbal("CrashEsq", (-0.56, 0.08, 1.04), 0.43, tilt=(0.34, 0.14, 0))
stand("EstanteRide", (1.00, 0.18), (1.00, 0.18, 0.82), boom_to=(0.76, -0.06, 0.92))
cymbal("Ride", (0.76, -0.06, 0.94), 0.51, tilt=(0.30, -0.16, 0))
stand("EstanteCrashR", (0.50, 0.54), (0.50, 0.54, 0.92), boom_to=(0.36, 0.32, 1.08))
cymbal("CrashDir", (0.36, 0.32, 1.10), 0.40, tilt=(0.38, -0.08, 0))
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
mic("OverheadL", (-0.70, 0.0, 1.72), (-0.25, 0.05, 0.65), stand_base=(-1.45, 0.30))
mic("OverheadR", (0.95, 0.10, 1.76), (0.45, 0.05, 0.65), stand_base=(1.65, 0.45))

# cases e monitores nas laterais do palco
for sx, x in ((-1, -3.4), (1, 3.6)):
    box("Monitor", (x, 0.9, 0.22), (0.62, 0.5, 0.44), BLACK, rot=(0.5, 0, sx * 0.25), bevel=0.02)
    box("Case", (x * 1.15, 1.7, 0.32), (0.95, 0.62, 0.64), BLACK, bevel=0.02)
    box("CaseTampa", (x * 1.15, 1.7, 0.66), (0.97, 0.64, 0.05), STEEL)

# ---------- plateia ----------
def _proto(name, kind, material):
    if kind == 'back':   o = box(name, (0, 0, 0), (0.50, 0.13, 0.60), material, bevel=0.055)
    elif kind == 'cush': o = box(name, (0, 0, 0), (0.50, 0.46, 0.15), material, bevel=0.055)
    elif kind == 'roll':
        o = cyl(name, (0, 0, 0), 0.075, 0.48, material, rot=(0, math.pi/2, 0), verts=20)
    elif kind == 'arm':  o = box(name, (0, 0, 0), (0.075, 0.48, 0.085), ARM, bevel=0.032)
    elif kind == 'armleg': o = box(name, (0, 0, 0), (0.06, 0.07, 0.34), ARM, bevel=0.02)
    else:                o = box(name, (0, 0, 0), (0.40, 0.36, 0.24), WALL_D, bevel=0.02)
    o.hide_render = True; o.location = (0, -50, -10)
    return o
_protos = [ {k: _proto(f"Proto{k}{i}", k, SEATS[i]) for k in
             ('back', 'cush', 'roll', 'arm', 'armleg', 'ped')} for i in range(3) ]
# (peca, dx, dy, dz, inclinacao_x)
_parts = [('ped', 0, 0.02, 0.12, 0), ('cush', 0, -0.02, 0.32, 0.03),
          ('back', 0, 0.23, 0.64, -0.13), ('roll', 0, 0.27, 0.94, 0),
          ('arm', -0.295, 0.0, 0.58, 0), ('arm', 0.295, 0.0, 0.58, 0),
          ('armleg', -0.295, -0.17, 0.38, 0), ('armleg', 0.295, -0.17, 0.38, 0)]
for row in range(13):
    y = 6.4 + row * 1.0
    z = 0.15 + row * 0.34
    box("DegrauPlateia", (0, y + 0.25, z - 0.28), (19, 1.05, 0.55), WALL_D)
    for col in range(-13, 14):
        if col == 0:  # corredor central
            continue
        h = math.sin(row * 12.9898 + col * 78.233) * 43758.5453
        frac = h - math.floor(h)
        x = col * 0.64 + (0.16 if row % 2 else -0.05) + (frac - 0.5) * 0.02
        pr = _protos[int(frac * 3) % 3]
        yaw = (frac - 0.5) * 0.035
        for kind, dx, dy, dz, rx in _parts:
            o = pr[kind].copy(); scene.collection.objects.link(o)
            o.hide_render = False
            o.location = (x + dx, y + dy + (frac - 0.5) * 0.03, z + dz)
            base_rx = math.pi / 2 if kind == 'roll' else 0.0
            o.rotation_euler = (rx, base_rx, yaw) if kind != 'roll' else (0, math.pi/2, yaw)
            sc = 0.985 + frac * 0.03
            o.scale = (sc, sc, sc)

# ---------- arquitetura: paredes, camarotes, colunas, cortina ----------
box("ParedeFundo", (0, 21.5, 4.5), (26, 0.6, 11), WALL)
for sx in (-1, 1):
    box("ParedeLateral", (sx * 10.5, 9, 4.5), (0.6, 26, 11), WALL)
    for tier, (tz, ty) in enumerate(((2.6, 7), (4.6, 8.5))):  # camarotes
        box("Camarote", (sx * 9.4, ty, tz), (2.0, 12, 0.35), WALL)
        box("CamaroteFrente", (sx * 8.45, ty, tz + 0.55), (0.18, 12, 1.1), WALL_D)
        box("CamaroteFilete", (sx * 8.40, ty, tz + 1.12), (0.10, 12, 0.07), GOLD)
    for cy in (2.5, 7, 11.5, 16):
        cyl("Coluna", (sx * 9.6, cy, 3.4), 0.34, 6.8, WALL, verts=24)
        torus("ColunaCapitel", (sx * 9.6, cy, 6.55), 0.40, 0.09, GOLD)
        sphere("Arandela", (sx * 9.15, cy, 3.6), 0.09,
               mat("LampadaQuente", (1, 0.62, 0.28), 0.4))
        bpy.context.object.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
            "Emission Color"].default_value = (1, 0.55, 0.22, 1)
        bpy.context.object.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
            "Emission Strength"].default_value = 2.2
# cortina com dobras (deslocamento senoidal)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 20.6, 4.6), rotation=(math.pi/2, 0, 0))
curtain = bpy.context.object; curtain.name = "Cortina"; curtain.dimensions = (15, 9.2, 0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
sub = curtain.modifiers.new("sub", 'SUBSURF'); sub.levels = 5
bpy.context.view_layer.objects.active = curtain
bpy.ops.object.modifier_apply(modifier="sub")
for v in curtain.data.vertices:
    t = (4.6 - v.co.y) / 9.2  # 0 topo -> 1 base
    amp = 0.55 + 0.65 * t
    v.co.z += amp * (math.sin(v.co.x * 4.1 + math.sin(v.co.x * 0.9) * 0.8) * 0.30
                     + math.sin(v.co.x * 10.7 + 1.3) * 0.075
                     + math.sin(v.co.x * 23.0) * 0.022)
    v.co.x *= 1.0 - 0.03 * (1 - t)  # leve franzido no topo
link(curtain, VELVET)
box("BandoCortina", (0, 20.4, 9.0), (15.5, 0.5, 1.5), VELVET_D, bevel=0.25)
box("FranjaDourada", (0, 20.25, 8.22), (15.2, 0.12, 0.10), GOLD)
for sx in (-1, 1):  # pernas laterais da cortina
    box("CortinaLateral", (sx * 7.15, 20.35, 4.4), (1.1, 0.55, 8.8), VELVET_D, bevel=0.28)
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
        "Emission Strength"].default_value = 22

# nevoa: camada densa atras do kit (feixes visiveis) + haze leve no palco
def fog_volume(name, loc, scale, density, color):
    o = box(name, loc, scale, None)
    fm = bpy.data.materials.new(name + "Mat"); fm.use_nodes = True
    fnt = fm.node_tree; fnt.nodes.clear()
    out = fnt.nodes.new("ShaderNodeOutputMaterial")
    vol = fnt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = density
    vol.inputs["Color"].default_value = (*color, 1)
    vol.inputs["Anisotropy"].default_value = 0.68
    fnt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    o.data.materials.append(fm)
    return o
fog_volume("NevoaSala", (0, 9.0, 3.4), (19, 17, 7.6), FOG, (0.72, 0.73, 0.80))
fog_volume("NevoaPalco", (0, -0.6, 1.6), (13, 5.5, 3.6), FOG * 0.18, (0.74, 0.72, 0.78))

# ---------- luzes (Luzia): quente no kit, rim azul, spots da sala ----------
world = bpy.data.worlds.new("Mundo"); scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.007, 0.02, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.14

def light(name, typ, loc, energy, color, target=None, angle=None, size=None, blend=0.35):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    if angle: ld.spot_size = angle; ld.spot_blend = blend; ld.shadow_soft_size = 0.06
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
light("TopoKit", 'SPOT', (0, 2.4, 6.5), 1650, (1, 0.80, 0.56), target=(0.1, 0, 0.6), angle=0.58, blend=0.45)
light("RimAzulL", 'SPOT', (-6.5, 5.5, 4.2), 2050, (0.38, 0.55, 1.0), target=(0, 0, 0.8), angle=0.55, blend=0.3)
light("RimAzulR", 'SPOT', (6.5, 5.5, 4.2), 2050, (0.38, 0.55, 1.0), target=(0, 0, 0.8), angle=0.55, blend=0.3)
light("HaloAzulFundo", 'SPOT', (0, 13.5, 8.2), 2400, (0.35, 0.52, 1.0), target=(0.1, 0, 0.7), angle=0.52, blend=0.35)
for i, lx in enumerate((-4.5, -2.2, 0, 2.2, 4.5)):
    light(f"SpotSala{i}", 'SPOT', (lx, 6.5, 8.4), 3600, (1, 0.84, 0.62),
          target=(lx * 0.35, -0.5, 0.4), angle=0.27, blend=0.28)
light("CortinaLuz", 'AREA', (0, 15.5, 6.5), 820, (1, 0.66, 0.46), target=(0, 20.6, 4.2), size=(9, 4))
for sx in (-1, 1):
    light(f"AzulCortina{sx}", 'SPOT', (sx * 8.5, 13, 6.5), 1400, (0.35, 0.52, 1.0),
          target=(sx * 5.5, 20.6, 4.0), angle=0.6, blend=0.5)
light("PlateiaFraca", 'POINT', (0, 11, 7.5), 95, (1, 0.64, 0.38))
light("PlateiaAzul", 'POINT', (0, 9, 6.0), 42, (0.25, 0.42, 1.0))
light("Ribalta", 'POINT', (0, 4.9, 0.35), 110, (1, 0.62, 0.34))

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
    cy.max_bounces = 5; cy.transparent_max_bounces = 4
    cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 2
    cy.volume_bounces = 0
    cy.sample_clamp_indirect = 5.0
    try: cy.volume_step_rate = 6.0
    except Exception: pass
    try: cy.denoising_prefilter = 'ACCURATE'
    except Exception: pass
    cy.device = 'CPU'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
bpy.ops.render.render(write_still=True)
print("RENDER_OK", OUT)
