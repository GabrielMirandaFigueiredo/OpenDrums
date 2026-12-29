# OpenDrums — salas parametrizadas (Blender 4.0, procedural, sem assets externos)
# Mesma camera atras do kit Studio vermelho da cena_sala_grande.py; cada sala
# troca cenario + luz. Sala Grande incluida p/ reuso da cena de percussao.
# Uso: blender -b --python cena_salas.py -- --sala seco|garagem|estudio-pequeno|
#      estudio-principal|clube|igreja|estadio|sala-grande|todas
#      [--samples 44] [--res 960x540] [--outdir ~/workspace/opendrums/blender/salas]
import bpy, math, os, sys
from mathutils import Vector
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from logo_yaguarete import logo_decal
from pratos_luz import bronze_prato, malha_prato, aplicar_prato, softboxes_kit

scene = None
M = {}  # materiais da cena atual

# ---------- materiais ----------
def mat(name, color, rough=0.5, metal=0.0, sheen=0.0, coat=0.0, emission=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Sheen Weight" in b.inputs: b.inputs["Sheen Weight"].default_value = sheen
    if "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value = coat
    if emission:
        b.inputs["Emission Color"].default_value = (*emission, 1)
        b.inputs["Emission Strength"].default_value = estr
    return m

def ruido(m, scale, bump=0.12, color2=None, mix=0.4):
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.02
        nt.links.new(noise.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if color2:
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*tuple(b.inputs["Base Color"].default_value)[:3], 1)
        ramp.color_ramp.elements[1].color = (*color2, 1)
        ramp.color_ramp.elements[0].position = 0.5 - mix / 2
        ramp.color_ramp.elements[1].position = 0.5 + mix / 2
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m

def mat_tijolo(name, c1, c2, argamassa):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.92
    tex = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Color1"].default_value = (*c1, 1)
    brick.inputs["Color2"].default_value = (*c2, 1)
    brick.inputs["Mortar"].default_value = (*argamassa, 1)
    for k, v in (("Scale", 1.6), ("Mortar Size", 0.012), ("Brick Width", 0.42), ("Row Height", 0.14)):
        if k in brick.inputs: brick.inputs[k].default_value = v
    nt.links.new(tex.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35
    bp.inputs["Distance"].default_value = 0.03
    nt.links.new(brick.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def init_materiais():
    M.clear()
    M['red']    = ruido(mat("VermelhoLaqueado", (0.13, 0.006, 0.010), 0.15, coat=0.9), 7, 0.05, (0.34, 0.025, 0.022), 0.7)
    M['chrome'] = mat("Cromo", (0.82, 0.85, 0.89), 0.055, 1.0)
    M['steel']  = mat("AcoEscuro", (0.25, 0.26, 0.28), 0.35, 1.0)
    M['head']   = ruido(mat("PelePorosa", (0.50, 0.465, 0.40), 0.88), 22, 0.08, (0.33, 0.30, 0.24), 0.45)
    M['head_k'] = ruido(mat("PeleBumbo", (0.50, 0.47, 0.42), 0.84), 16, 0.07, (0.32, 0.30, 0.26), 0.4)
    M['skin']   = ruido(mat("PeleNatural", (0.66, 0.55, 0.40), 0.8), 18, 0.10, (0.45, 0.34, 0.22), 0.5)
    M['brass']  = bronze_prato("BronzePratoPolido", "polido")
    M['black']  = mat("PretoFosco", (0.015, 0.015, 0.017), 0.55)
    M['leather']= ruido(mat("CouroBanquinho", (0.02, 0.018, 0.018), 0.42), 35, 0.18)
    M['stage']  = ruido(mat("PalcoMadeira", (0.07, 0.032, 0.013), 0.44), 4, 0.12, (0.17, 0.08, 0.03), 0.65)
    M['rug']    = ruido(mat("Tapete", (0.022, 0.020, 0.028), 0.95), 30, 0.25, (0.07, 0.014, 0.014), 0.4)
    M['velvet'] = mat("VeludoVermelho", (0.155, 0.004, 0.008), 0.92, sheen=1.0)
    M['seat']   = mat("Poltrona", (0.085, 0.0035, 0.006), 0.88, sheen=0.8)
    M['wall_th']= ruido(mat("ParedeTeatro", (0.10, 0.065, 0.04), 0.8), 3, 0.1, (0.20, 0.13, 0.07), 0.5)
    M['gold']   = mat("DouradoVelho", (0.45, 0.30, 0.10), 0.45, 0.85)
    M['felt']   = mat("Feltro", (0.75, 0.72, 0.66), 0.95)
    M['stick']  = mat("Baqueta", (0.72, 0.52, 0.30), 0.6)
    M['wood_conga'] = ruido(mat("MadeiraConga", (0.30, 0.13, 0.04), 0.32, coat=0.5), 5, 0.10, (0.52, 0.27, 0.09), 0.65)
    M['wood_dark']  = ruido(mat("MadeiraEscura", (0.16, 0.07, 0.025), 0.38, coat=0.4), 5, 0.10, (0.30, 0.15, 0.05), 0.6)
    M['wood_light'] = ruido(mat("MadeiraClara", (0.42, 0.30, 0.17), 0.55), 4, 0.08, (0.58, 0.44, 0.27), 0.55)
    M['wood_warm']  = ruido(mat("MadeiraQuente", (0.24, 0.11, 0.04), 0.45), 4, 0.08, (0.40, 0.20, 0.08), 0.6)
    M['carpet'] = ruido(mat("CarpeteCinza", (0.055, 0.055, 0.06), 0.98), 40, 0.3, (0.10, 0.10, 0.11), 0.4)
    M['panel_dark'] = ruido(mat("PainelEscuro", (0.035, 0.038, 0.045), 0.95), 30, 0.25)
    M['panel_blue'] = ruido(mat("PainelAzul", (0.03, 0.06, 0.11), 0.95), 30, 0.25)
    M['panel_sage'] = ruido(mat("PainelVerde", (0.09, 0.13, 0.09), 0.95), 30, 0.25)
    M['panel_sand'] = ruido(mat("PainelAreia", (0.30, 0.24, 0.16), 0.95), 30, 0.25)
    M['concrete'] = ruido(mat("Concreto", (0.16, 0.16, 0.165), 0.9), 6, 0.2, (0.24, 0.24, 0.25), 0.5)
    M['stone']  = ruido(mat("Pedra", (0.14, 0.135, 0.13), 0.9), 3, 0.3, (0.24, 0.23, 0.21), 0.6)
    M['brick']  = mat_tijolo("TijoloGaragem", (0.20, 0.05, 0.03), (0.30, 0.09, 0.05), (0.22, 0.19, 0.16))
    M['brick_dark'] = mat_tijolo("TijoloEscuro", (0.07, 0.03, 0.025), (0.12, 0.05, 0.04), (0.09, 0.08, 0.075))
    M['wall_off'] = ruido(mat("ParedeClara", (0.38, 0.34, 0.28), 0.9), 5, 0.08, (0.46, 0.42, 0.35), 0.4)
    M['glass_blue'] = mat("VidroAzul", (0.05, 0.10, 0.25), 0.25, emission=(0.15, 0.30, 0.75), estr=1.6)
    M['glass_pale'] = mat("VidroTecnica", (0.10, 0.14, 0.16), 0.2, emission=(0.45, 0.58, 0.62), estr=0.9)
    M['glass_dark'] = mat("VidroEscuro", (0.008, 0.014, 0.020), 0.08, metal=0.1, emission=(0.03, 0.06, 0.09), estr=0.35)
    M['glass_dark'].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.38
    M['lamp_warm'] = mat("LampadaQuente", (1, 0.62, 0.28), 0.4, emission=(1, 0.55, 0.22), estr=6)
    M['lamp_white'] = mat("RefletorBranco", (1, 0.95, 0.88), 0.3, emission=(1, 0.96, 0.9), estr=18)
    M['neon_pink'] = mat("NeonRosa", (0.4, 0.02, 0.15), 0.4, emission=(1, 0.10, 0.45), estr=5)
    M['screen'] = mat("TelaTecnica", (0.02, 0.08, 0.09), 0.4, emission=(0.10, 0.55, 0.55), estr=2.6)
    M['crowd1'] = mat("Publico1", (0.10, 0.10, 0.13), 0.9, emission=(0.35, 0.38, 0.5), estr=0.25)
    M['crowd2'] = mat("Publico2", (0.14, 0.08, 0.08), 0.9, emission=(0.5, 0.35, 0.3), estr=0.25)
    M['crowd3'] = mat("Publico3", (0.08, 0.11, 0.09), 0.9, emission=(0.4, 0.5, 0.42), estr=0.25)
    # Forca-tarefa HD: publico emissivo fraco nao entra na amostragem de luzes
    # (continua visivel; contribuicao vs spots de 15000 e desprezivel).
    for _k in ('crowd1', 'crowd2', 'crowd3'):
        try: M[_k].cycles.emission_sampling = 'NONE'
        except Exception: pass

def reset():
    global scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    init_materiais()

# ---------- helpers de geometria ----------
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

def sphere(name, loc, radius, material, scale=(1, 1, 1), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc, segments=32, ring_count=16, rotation=rot)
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
    cu.materials.append(M['black']); return o

def texto(name, s, loc, size, material):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; o.name = name
    o.data.body = s; o.data.size = size; o.data.align_x = 'CENTER'; o.data.align_y = 'CENTER'
    o.data.extrude = 0.015
    o.data.materials.append(material)
    return o

def lathe(name, loc, profile, material, seg=56, rot=(0, 0, 0)):
    """Solido de revolucao: profile = [(raio, z), ...] de baixo p/ cima."""
    verts, faces = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for pr, pz in profile:
            verts.append((math.cos(a) * pr, math.sin(a) * pr, pz))
    n = len(profile)
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1):
            faces.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    return link(o, material)

# ---------- tambor / prato / pedestal / mic (da base aprovada) ----------
def drum(name, loc, diameter, depth, shell_mat, tilt_x=0.0, lugs=8, head_mat=None, legs=False):
    root = bpy.data.objects.new(name, None); scene.collection.objects.link(root)
    root.location = loc; root.rotation_euler = (tilt_x, 0, 0)
    r = diameter / 2; parts = []
    parts.append(cyl(name + "_casco", (0, 0, 0), r, depth, shell_mat, verts=64, cap=False))
    parts.append(cyl(name + "_peleTopo", (0, 0, depth / 2), r * 0.985, 0.006, head_mat or M['head'], verts=64))
    parts.append(cyl(name + "_peleBaixo", (0, 0, -depth / 2), r * 0.985, 0.006, head_mat or M['head'], verts=64))
    parts.append(torus(name + "_aroTopo", (0, 0, depth / 2), r * 1.005, 0.011, M['chrome']))
    parts.append(torus(name + "_aroBaixo", (0, 0, -depth / 2), r * 1.005, 0.011, M['chrome']))
    for i in range(lugs):
        a = 2 * math.pi * i / lugs + 0.2
        x, y = math.cos(a) * (r + 0.008), math.sin(a) * (r + 0.008)
        parts.append(cyl(name + "_canoa", (x, y, 0), 0.013, depth * 0.55, M['chrome'], verts=12))
        parts.append(cyl(name + "_parafuso", (x * 1.01, y * 1.01, depth / 2 + 0.008), 0.004, 0.03, M['steel'], verts=8))
    if legs:
        for a in (0.6, 2.5, 4.4):
            x, y = math.cos(a) * r * 0.95, math.sin(a) * r * 0.95
            parts.append(tube(name + "_perna", (x, y, depth * 0.1), (x * 1.15, y * 1.15, -loc[2] + 0.02), 0.007, M['chrome']))
    for p in parts: p.parent = root
    return root

def cymbal(name, loc, diameter, tilt=(0.28, 0.1, 0)):
    me = malha_prato(name, diameter)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = tilt
    aplicar_prato(o, M['brass'])
    cyl(name + "_feltro", (loc[0], loc[1], loc[2] + 0.035), 0.016, 0.02, M['felt'], verts=16)
    cyl(name + "_borboleta", (loc[0], loc[1], loc[2] + 0.055), 0.011, 0.022, M['steel'], verts=12)
    return o

def stand(name, base, top, boom_to=None):
    bx, by = base
    for a in (0.5, 2.6, 4.7):
        tube(name + "_pe", (bx, by, 0.32), (bx + math.cos(a) * 0.34, by + math.sin(a) * 0.34, 0.01), 0.011, M['chrome'])
    tube(name + "_mastro", (bx, by, 0.05), top, 0.013, M['chrome'])
    cyl(name + "_castanha", (bx, by, 0.34), 0.028, 0.06, M['steel'], verts=16)
    if boom_to:
        tube(name + "_boom", top, boom_to, 0.009, M['chrome'])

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
        mesh=mesh, chrome=M['chrome'], steel=M['steel'])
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

# ---------- luz / camera / render ----------
def mundo(cor, forca):
    w = bpy.data.worlds.new("Mundo"); scene.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*cor, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = forca

def luz(name, typ, loc, energy, color, target=None, angle=None, size=None):
    ld = bpy.data.lights.new(name, typ); ld.energy = energy; ld.color = color
    if angle: ld.spot_size = angle; ld.spot_blend = 0.45
    if size: ld.shape = 'RECTANGLE'; ld.size = size[0]; ld.size_y = size[1]
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o); o.location = loc
    if target:
        d = Vector(target) - Vector(loc)
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(d.normalized())
    return o

def camera():
    cd = bpy.data.cameras.new("Camera"); cd.lens = 27
    cam = bpy.data.objects.new("Camera", cd); scene.collection.objects.link(cam)
    cam.location = (0.05, -3.15, 1.42)
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (Vector((0.08, 2.2, 0.92)) - Vector(cam.location)).to_track_quat('-Z', 'Y')
    scene.camera = cam

def nevoa(densidade, centro=(0, 6, 3.2), escala=(19, 24, 7.5)):
    fog = box("Nevoa", centro, escala, None)
    fm = bpy.data.materials.new("VolumeNevoa"); fm.use_nodes = True
    nt = fm.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = densidade
    vol.inputs["Color"].default_value = (0.75, 0.72, 0.78, 1)
    vol.inputs["Anisotropy"].default_value = 0.55
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    fog.data.materials.append(fm)

def renderizar(out, samples=44, res=(960, 540), exposure=-0.25, engine='cycles'):
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = out
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = exposure
    if engine == 'eevee':
        scene.render.engine = 'BLENDER_EEVEE'
        scene.eevee.taa_render_samples = 32
        scene.eevee.use_volumetric_lights = True
        os.makedirs(os.path.dirname(out), exist_ok=True)
        bpy.ops.render.render(write_still=True)
        print("RENDER_OK", out); return
    scene.render.engine = 'CYCLES'
    cy = scene.cycles; cy.samples = samples
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'; cy.use_denoising = True
    except Exception:
        cy.use_denoising = False
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.08  # HD 29/12 qualidade prioritaria (Gabriel 02:24): samples 32 + OIDN + downscale
    cy.max_bounces = 5; cy.transparent_max_bounces = 2; cy.volume_bounces = 0
    # Forca-tarefa HD 29/12 (Zico/Luzia, Gabriel 11:19): cota da VM ~1,5 CPU,
    # threads AUTO=4 so contendem; 2 threads = mesmo resultado, menos throttle.
    # Nevoa homogenea (densidade constante): step_rate maior nao muda o haze
    # visivel apos OIDN+downscale. Sem material Transmission: fechar a porta.
    scene.render.threads_mode = 'FIXED'; scene.render.threads = 2
    cy.volume_step_rate = 10.0
    cy.transmission_bounces = 0; cy.caustics_refractive = False
    cy.device = 'CPU'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.render.render(write_still=True)
    print("RENDER_OK", out)

# ---------- piso / tapete / kit Studio (posicoes da base aprovada) ----------
def piso(material, largura=22, fundo_y=6.0, tabuas=False, tapete=True):
    box("Piso", (0, fundo_y / 2 - 2.0, -0.06), (largura, fundo_y + 4.0, 0.12), material)
    if tabuas:
        for i in range(-14, 15):
            box("TabuaLinha", (i * 0.62, fundo_y / 2 - 2.0, 0.002), (0.012, fundo_y + 3.8, 0.004), M['black'])
    if tapete:
        box("Tapete", (0.05, -0.35, 0.012), (3.6, 2.9, 0.024), M['rug'])
        box("TapeteBorda", (0.05, -0.35, 0.008), (3.8, 3.1, 0.014), M['velvet'])

def kit_studio():
    kick = drum("Bumbo", (0.05, 0.24, 0.29), 0.56, 0.46, M['red'], tilt_x=math.pi / 2, lugs=10, head_mat=M['head_k'])
    logo_decal(kick, (0, 0.56 * 0.19, 0.46 / 2 + 0.005), 0.56 * 0.46)  # onca Yaguarete na pele do bumbo
    for sx in (-1, 1):
        tube("Espora", (0.05 + sx * 0.27, 0.26, 0.33), (0.05 + sx * 0.38, 0.02, 0.01), 0.009, M['chrome'])
    drum("Tom1", (-0.15, 0.20, 0.70), 0.30, 0.22, M['red'], tilt_x=0.38, lugs=6)
    drum("Tom2", (0.19, 0.22, 0.71), 0.33, 0.24, M['red'], tilt_x=0.38, lugs=6)
    tube("SuporteTons", (0.02, 0.24, 0.52), (0.02, 0.24, 0.66), 0.016, M['chrome'])
    drum("Caixa", (-0.43, -0.30, 0.56), 0.356, 0.14, M['chrome'], tilt_x=0.10, lugs=10)
    stand("EstanteCaixa", (-0.43, -0.32), (-0.43, -0.32, 0.46))
    for a in (0.4, 2.5, 4.6):
        tube("CestaCaixa", (-0.43, -0.32, 0.46),
             (-0.43 + math.cos(a) * 0.17, -0.32 + math.sin(a) * 0.17, 0.50), 0.007, M['chrome'])
    drum("Surdo1", (0.56, -0.08, 0.45), 0.36, 0.36, M['red'], tilt_x=0.06, lugs=8, legs=True)
    drum("Surdo2", (0.94, -0.34, 0.46), 0.41, 0.40, M['red'], tilt_x=0.06, lugs=8, legs=True)
    stand("EstanteChimbal", (-0.76, -0.38), (-0.76, -0.38, 0.73))
    cymbal("ChimbalBaixo", (-0.76, -0.38, 0.745), 0.36, tilt=(math.pi - 0.05, 0.03, 0))
    cymbal("ChimbalTopo", (-0.76, -0.38, 0.78), 0.36, tilt=(0.05, 0.03, 0))
    tube("VaretaChimbal", (-0.76, -0.38, 0.73), (-0.76, -0.38, 0.94), 0.004, M['steel'])
    box("PedalChimbal", (-0.76, -0.72, 0.035), (0.09, 0.30, 0.015), M['steel'], rot=(0.16, 0, 0))
    stand("EstanteCrashL", (-0.70, 0.30), (-0.70, 0.30, 0.88), boom_to=(-0.56, 0.08, 1.02))
    cymbal("CrashEsq", (-0.56, 0.08, 1.04), 0.43, tilt=(0.34, 0.14, 0))
    stand("EstanteRide", (1.00, 0.18), (1.00, 0.18, 0.82), boom_to=(0.76, -0.06, 0.92))
    cymbal("Ride", (0.76, -0.06, 0.94), 0.51, tilt=(0.30, -0.16, 0))
    stand("EstanteCrashR", (0.50, 0.54), (0.50, 0.54, 0.92), boom_to=(0.36, 0.32, 1.08))
    cymbal("CrashDir", (0.36, 0.32, 1.10), 0.40, tilt=(0.38, -0.08, 0))
    cyl("BanquinhoAssento", (-0.22, -0.98, 0.50), 0.175, 0.10, M['leather'], verts=48)
    sphere("BanquinhoTopo", (-0.22, -0.98, 0.545), 0.175, M['leather'], scale=(1, 1, 0.30))
    cyl("BanquinhoRegulagem", (-0.22, -0.98, 0.40), 0.045, 0.09, M['steel'], verts=20)
    tube("BanquinhoManopla", (-0.22, -0.98, 0.40), (-0.08, -1.08, 0.40), 0.009, M['steel'])
    sphere("BanquinhoManoplaPonta", (-0.07, -1.085, 0.40), 0.02, M['black'])
    tube("BanquinhoMastro", (-0.22, -0.98, 0.08), (-0.22, -0.98, 0.46), 0.024, M['chrome'])
    for a in (0.3, 2.4, 4.5):
        tube("BanquinhoPe", (-0.22, -0.98, 0.28),
             (-0.22 + math.cos(a) * 0.30, -0.98 + math.sin(a) * 0.30, 0.01), 0.013, M['chrome'])
        tube("BanquinhoPeDuplo", (-0.22, -0.98, 0.24),
             (-0.22 + math.cos(a + 0.12) * 0.30, -0.98 + math.sin(a + 0.12) * 0.30, 0.01), 0.009, M['chrome'])
    box("PedalBase", (0.05, -0.40, 0.018), (0.11, 0.34, 0.012), M['steel'])
    box("PedalSapata", (0.05, -0.44, 0.055), (0.085, 0.27, 0.012), M['chrome'], rot=(0.30, 0, 0))
    for sx in (-1, 1):
        tube("PedalPoste", (0.05 + sx * 0.05, -0.25, 0.02), (0.05 + sx * 0.05, -0.25, 0.20), 0.008, M['chrome'])
    tube("PedalEixo", (-0.01, -0.25, 0.20), (0.11, -0.25, 0.20), 0.009, M['steel'])
    tube("BatedorHaste", (0.05, -0.25, 0.20), (0.05, -0.08, 0.33), 0.006, M['steel'])
    cyl("BatedorFeltro", (0.05, -0.065, 0.345), 0.026, 0.045, M['felt'], rot=(math.pi / 2 - 0.4, 0, 0), verts=20)
    for dx in (0, 0.035):
        tube("Baqueta", (0.62 + dx, -1.05, 0.035), (0.80 + dx, -0.62, 0.035), 0.008, M['stick'])
        sphere("BaquetaPonta", (0.805 + dx, -0.605, 0.035), 0.011, M['stick'], scale=(1, 1.5, 1))
    box("Toalha", (0.95, -0.85, 0.045), (0.34, 0.30, 0.07), M['black'], bevel=0.03)
    mic("MicCaixa", (-0.62, -0.08, 0.74), (-0.43, -0.30, 0.60), stand_base=(-0.82, 0.18))
    mic("MicTom1", (-0.28, 0.48, 0.94), (-0.15, 0.20, 0.76), stand_base=(-0.48, 0.80))
    mic("MicTom2", (0.34, 0.52, 0.96), (0.19, 0.22, 0.77), stand_base=(0.55, 0.85))
    mic("MicSurdo", (1.18, -0.10, 0.80), (0.94, -0.34, 0.62), stand_base=(1.38, 0.22))
    mic("OverheadL", (-0.70, 0.0, 1.72), (-0.25, 0.05, 0.65), stand_base=(-1.45, 0.30))
    mic("OverheadR", (0.95, 0.10, 1.76), (0.45, 0.05, 0.65), stand_base=(1.65, 0.45))

# ---------- pecas de cenario ----------
def caixa_sala(largura, fundo_y, altura, mat_parede, mat_teto=None, y0=-3.6):
    """Paredes fundo/laterais + teto de uma sala retangular."""
    prof = fundo_y - y0
    box("ParedeFundo", (0, fundo_y + 0.15, altura / 2), (largura + 0.6, 0.3, altura), mat_parede)
    for sx in (-1, 1):
        box("ParedeLateral", (sx * (largura / 2 + 0.15), y0 + prof / 2, altura / 2), (0.3, prof, altura), mat_parede)
    box("Teto", (0, y0 + prof / 2, altura + 0.12), (largura + 0.6, prof, 0.24), mat_teto or mat_parede)

def janela(x, y, z, w, h, mat_vidro, mat_moldura=None, divisoes=(2, 2)):
    fm = mat_moldura or M['wood_dark']
    box("JanelaVidro", (x, y, z), (w, 0.05, h), mat_vidro)
    box("JanelaMolduraT", (x, y - 0.02, z + h / 2 + 0.04), (w + 0.14, 0.09, 0.08), fm)
    box("JanelaMolduraB", (x, y - 0.02, z - h / 2 - 0.04), (w + 0.14, 0.09, 0.08), fm)
    for sx in (-1, 1):
        box("JanelaMolduraL", (x + sx * (w / 2 + 0.04), y - 0.02, z), (0.08, 0.09, h + 0.1), fm)
    for i in range(1, divisoes[0]):
        box("JanelaDivV", (x - w / 2 + w * i / divisoes[0], y - 0.03, z), (0.035, 0.06, h), fm)
    for i in range(1, divisoes[1]):
        box("JanelaDivH", (x, y - 0.03, z - h / 2 + h * i / divisoes[1]), (w, 0.06, 0.035), fm)

def paineis_fundo(y, xs, zs, mats, w=0.62, h=0.58, evitar=None):
    for iz, z in enumerate(zs):
        for ix, x in enumerate(xs):
            if evitar and abs(x - evitar[0]) < evitar[2] and abs(z - evitar[1]) < evitar[3]:
                continue
            box("PainelAcustico", (x, y, z), (w, 0.07, h), mats[(ix + iz) % len(mats)], bevel=0.015)

def ripas_madeira(x, y, z, w, h, mat_ripa=None):
    box("DifusorBase", (x, y + 0.02, z), (w, 0.04, h), M['black'])
    n = max(3, int(w / 0.09))
    for i in range(n):
        box("Ripa", (x - w / 2 + (i + 0.5) * w / n, y - 0.02, z),
            (w / n * 0.55, 0.05, h), mat_ripa or M['wood_light'])

def amp_stack(x, y, rotz=0.0):
    box("AmpCaixa", (x, y, 0.34), (0.68, 0.34, 0.68), M['black'], rot=(0, 0, rotz), bevel=0.02)
    box("AmpGrade", (x, y - 0.18, 0.30), (0.58, 0.03, 0.52), M['panel_dark'], rot=(0, 0, rotz))
    box("AmpCabecote", (x, y, 0.82), (0.62, 0.30, 0.26), M['black'], rot=(0, 0, rotz), bevel=0.02)
    sphere("AmpPiloto", (x + 0.2, y - 0.16, 0.88), 0.012, M['lamp_warm'])

# ---------- decoracao detalhada por lugar (Gabriel 28/12 23:06) ----------
# Instrumentos/amps e objetos do ambiente nas laterais/fundo, sem cobrir o
# kit nem mudar camera/ergonomia aprovadas. Sem marcas de terceiros.
def _mat_extra(nome, cor, rough=0.55, metal=0.0, coat=0.0, emission=None, estr=0.0, sheen=0.0):
    if nome in bpy.data.materials: return bpy.data.materials[nome]
    return mat(nome, cor, rough, metal, sheen=sheen, coat=coat, emission=emission, estr=estr)

# Estilos de guitarra/baixo/violao (Gabriel 29/12 00:28-00:29): silhuetas
# reconheciveis Strat / Les Paul / Precision / Jazz Bass / folk / jumbo,
# SEM logos nem marcas de terceiros. Corpo/headstock = perfil 2D extrudado
# (plano XZ, frente p/ -Y, camera), captadores/ponte/controles por estilo.
_CORPOS = {
    # double cutaway, chifres assimetricos (longo a esquerda)
    'strat': [(0.00,0.150),(0.15,0.160),(0.210,0.230),(0.205,0.340),(0.165,0.410),
              (0.185,0.500),(0.140,0.560),(0.110,0.615),(0.045,0.545),(0.032,0.615),
              (-0.032,0.615),(-0.045,0.565),(-0.060,0.645),(-0.095,0.655),
              (-0.170,0.580),(-0.190,0.480),(-0.160,0.400),(-0.210,0.300),
              (-0.150,0.180)],
    # single cutaway, bout inferior redondo e largo, topo arqueado (placa)
    'lespaul': [(0.00,0.150),(0.16,0.170),(0.215,0.260),(0.200,0.380),(0.160,0.440),
                (0.170,0.520),(0.120,0.585),(0.050,0.520),(0.032,0.615),
                (-0.032,0.615),(-0.130,0.590),(-0.185,0.500),(-0.170,0.410),
                (-0.210,0.300),(-0.150,0.180)],
    # single-cut slab, bout superior pequeno
    'telecaster': [(0.00,0.150),(0.16,0.165),(0.215,0.240),(0.205,0.350),(0.175,0.420),
                   (0.185,0.500),(0.140,0.565),(0.090,0.600),(0.045,0.525),(0.032,0.615),
                   (-0.032,0.615),(-0.120,0.600),(-0.185,0.520),(-0.190,0.420),
                   (-0.205,0.300),(-0.150,0.180)],
    # offset simples, double cutaway raso
    'precision': [(0.03,0.150),(0.17,0.170),(0.220,0.250),(0.210,0.360),(0.170,0.420),
                  (0.190,0.500),(0.150,0.570),(0.100,0.600),(0.050,0.550),(0.035,0.620),
                  (-0.035,0.620),(-0.050,0.565),(-0.085,0.630),(-0.145,0.600),
                  (-0.190,0.500),(-0.165,0.410),(-0.200,0.310),(-0.160,0.200),
                  (-0.050,0.155)],
    # offset mais recortado: cintura profunda, bout inferior deslocado
    'jazzbass': [(0.06,0.145),(0.18,0.170),(0.225,0.260),(0.200,0.350),(0.145,0.400),
                 (0.175,0.490),(0.140,0.570),(0.090,0.610),(0.045,0.545),(0.035,0.625),
                 (-0.035,0.625),(-0.055,0.565),(-0.095,0.640),(-0.155,0.590),
                 (-0.200,0.470),(-0.150,0.390),(-0.205,0.290),(-0.170,0.185),
                 (-0.040,0.150)],
    # folk/dreadnought: ombros quadrados, cintura suave
    'folk': [(0.00,0.140),(0.16,0.150),(0.220,0.220),(0.215,0.340),(0.175,0.430),
             (0.180,0.540),(0.165,0.640),(0.100,0.675),(0.035,0.680),(-0.035,0.680),
             (-0.100,0.675),(-0.165,0.640),(-0.180,0.540),(-0.175,0.430),
             (-0.215,0.340),(-0.220,0.220),(-0.160,0.150)],
    # jumbo: corpo grande arredondado, cintura marcada
    'jumbo': [(0.00,0.135),(0.17,0.145),(0.240,0.230),(0.230,0.350),(0.165,0.445),
              (0.185,0.545),(0.160,0.635),(0.095,0.675),(0.035,0.680),(-0.035,0.680),
              (-0.095,0.675),(-0.160,0.635),(-0.185,0.545),(-0.165,0.445),
              (-0.230,0.350),(-0.240,0.230),(-0.170,0.145)],
}
_HEADSTOCKS = {  # (x, dz) a partir do topo do braco; sem logo
    'strat': [(-0.026,0.0),(0.026,0.0),(0.045,0.050),(0.055,0.110),(0.035,0.165),
              (-0.010,0.175),(-0.055,0.140),(-0.060,0.070),(-0.040,0.020)],
    'telecaster': [(-0.024,0.0),(0.024,0.0),(0.038,0.040),(0.042,0.090),(0.025,0.135),
                   (-0.015,0.140),(-0.045,0.105),(-0.048,0.050),(-0.035,0.015)],
    'lespaul': [(-0.028,0.0),(0.028,0.0),(0.050,0.040),(0.055,0.120),(0.042,0.175),
                (0.0,0.158),(-0.042,0.175),(-0.055,0.120),(-0.050,0.040)],
    'precision': [(-0.030,0.0),(0.030,0.0),(0.065,0.045),(0.075,0.115),(0.050,0.175),
                  (-0.020,0.185),(-0.070,0.145),(-0.075,0.070),(-0.050,0.020)],
    'jazzbass': [(-0.028,0.0),(0.028,0.0),(0.058,0.045),(0.068,0.120),(0.045,0.180),
                 (-0.018,0.190),(-0.064,0.150),(-0.068,0.070),(-0.046,0.020)],
    'folk': [(-0.028,0.0),(0.028,0.0),(0.048,0.040),(0.052,0.120),(0.040,0.170),
             (-0.040,0.170),(-0.052,0.120),(-0.048,0.040)],
    'jumbo': [(-0.028,0.0),(0.028,0.0),(0.050,0.040),(0.055,0.125),(0.042,0.175),
              (0.0,0.160),(-0.042,0.175),(-0.055,0.125),(-0.050,0.040)],
}

def _perfil(name, pts, espessura, material, y=0.0, bevel=0.006, suavizar=0):
    """Extruda perfil (x,z) em Y. Frente em y-espessura/2 (lado da camera).
    suavizar = iteracoes de Chaikin (arredonda silhueta sem mudar o desenho)."""
    for _ in range(suavizar):
        pts = [q for i, a in enumerate(pts) for q in
               ((0.75*a[0]+0.25*pts[(i+1)%len(pts)][0], 0.75*a[1]+0.25*pts[(i+1)%len(pts)][1]),
                (0.25*a[0]+0.75*pts[(i+1)%len(pts)][0], 0.25*a[1]+0.75*pts[(i+1)%len(pts)][1]))]
    n = len(pts); h = espessura / 2
    verts = [(x, y - h, z) for x, z in pts] + [(x, y + h, z) for x, z in pts]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    if material: me.materials.append(material)
    if bevel:
        mod = o.modifiers.new("bev", 'BEVEL'); mod.width = bevel; mod.segments = 2
        mod.limit_method = 'ANGLE'
    return o

def _escala_pts(pts, fx, fz, cz=0.42):
    return [(x * fx, cz + (z - cz) * fz) for x, z in pts]

def guitarra(x, y, rotz=0.0, cor=(0.35, 0.03, 0.02), baixo=False, acustica=False,
             estilo=None):
    if estilo is None:
        estilo = 'folk' if acustica else ('precision' if baixo else 'strat')
    acustica = estilo in ('folk', 'jumbo')
    baixo = estilo in ('precision', 'jazzbass')
    corpo = _mat_extra(f"Guitarra{cor}", cor, 0.22, coat=0.85)
    escuro = _mat_extra("EscalaGuitarra", (0.035, 0.02, 0.012), 0.5)
    creme = _mat_extra("CremeGuitarra", (0.72, 0.66, 0.52), 0.42)
    maple = _mat_extra("MapleGuitarra", (0.62, 0.46, 0.26), 0.45)
    ambar = _mat_extra("KnobAmbar", (0.42, 0.20, 0.03), 0.30, coat=0.6)
    L = 1.18 if baixo else 1.0
    g = bpy.data.objects.new(f"Guitarra-{estilo}", None); scene.collection.objects.link(g)
    g.location = (x, y, 0); g.rotation_euler = (-0.10, 0, rotz)
    parts = []
    def P(o): parts.append(o); return o
    pts = [(px * (1.18 if baixo else 1.05 if acustica else 1.12), pz * L) for px, pz in _CORPOS[estilo]]
    if acustica:
        esp = 0.115 if estilo == 'jumbo' else 0.105  # caixa profunda
        P(_perfil("ViolaoCorpo", pts, esp, corpo, bevel=0.012, suavizar=2))
        tampo = _mat_extra("TampoViolao", (0.55, 0.38, 0.20), 0.38, coat=0.5)
        P(_perfil("ViolaoTampo", _escala_pts(pts, 0.97, 0.985), 0.008, tampo,
                  y=-esp / 2 - 0.002, bevel=0.004, suavizar=2))
        frente = -esp / 2 - 0.008
        P(cyl("ViolaoBoca", (0, frente, 0.535), 0.052, 0.010, M['black'],
              rot=(math.pi / 2, 0, 0), verts=32))
        P(torus("ViolaoRoseta", (0, frente - 0.002, 0.535), 0.064, 0.006, M['gold'],
                rot=(math.pi / 2, 0, 0)))
        guarda = [(0.045,0.575),(0.115,0.545),(0.135,0.460),(0.095,0.395),
                  (0.045,0.430),(0.040,0.510)]
        P(_perfil("ViolaoEscudo", guarda, 0.005,
                  _mat_extra("EscudoViolao", (0.05, 0.025, 0.012), 0.35),
                  y=frente - 0.001, bevel=0.002, suavizar=2))
        if estilo == 'jumbo':  # ponte bigodinho (moustache)
            P(box("ViolaoPonteBigodinho", (0, frente - 0.004, 0.320),
                  (0.17, 0.012, 0.038), escuro, bevel=0.006))
            for sx in (-1, 1):
                P(torus("ViolaoBigodePonta", (sx * 0.095, frente - 0.004, 0.320),
                        0.020, 0.007, escuro, rot=(math.pi / 2, 0, 0)))
                P(sphere("ViolaoBigodeBola", (sx * 0.115, frente - 0.004, 0.335),
                         0.011, escuro))
        else:  # folk: ponte retangular simples
            P(box("ViolaoPonte", (0, frente - 0.004, 0.320),
                  (0.145, 0.012, 0.034), escuro, bevel=0.004))
        P(box("ViolaoSela", (0, frente - 0.012, 0.332), (0.075, 0.008, 0.008), creme))
        for i in range(6):
            P(cyl("ViolaoPino", (-0.030 + i * 0.012, frente - 0.012, 0.312),
                  0.0035, 0.008, creme, rot=(math.pi / 2, 0, 0), verts=8))
        ponte_z, corda_y = 0.332, frente - 0.016
    else:
        esp = 0.046
        P(_perfil(f"Corpo-{estilo}", pts, esp, corpo, bevel=0.009, suavizar=2))
        frente = -esp / 2
        if estilo == 'lespaul':  # binding creme + topo arqueado
            P(_perfil("LesPaulBinding", _escala_pts(pts, 1.012, 1.008), 0.010, creme,
                      y=frente + 0.004, bevel=0.003, suavizar=2))
            P(_perfil("LesPaulTopoArqueado", _escala_pts(pts, 0.94, 0.96), 0.016, corpo,
                      y=frente - 0.004, bevel=0.008, suavizar=2))
            frente -= 0.012
            guarda = [(0.035,0.600),(0.105,0.540),(0.130,0.445),(0.100,0.345),
                      (0.045,0.365),(0.038,0.500)]
            P(_perfil("LesPaulEscudo", _escala_pts(guarda, 0.82, 0.92, cz=0.47), 0.005, creme, y=frente - 0.002, bevel=0.002, suavizar=2))
        elif estilo in ('strat', 'telecaster', 'precision', 'jazzbass'):
            escudo_mat = (_mat_extra("EscudoTartaruga", (0.16, 0.06, 0.02), 0.35)
                          if estilo == 'jazzbass' else creme)
            guarda_pts = ([(-0.175,0.520),(-0.110,0.600),(-0.035,0.615),(0.035,0.615),
                           (0.055,0.525),(0.105,0.465),(0.060,0.400),(-0.025,0.420),
                           (-0.135,0.445)] if estilo == 'telecaster'
                          else _escala_pts(pts, 0.79, 0.83, cz=0.405 * L))
            P(_perfil(f"Escudo-{estilo}", guarda_pts, 0.006, escudo_mat,
                      y=frente - 0.002, bevel=0.002, suavizar=2))
            frente -= 0.005
        cap_y = frente - 0.007
        def captador(cx, cz, larg, alt, material, rot_y=0.0, polos=6):
            P(box("Captador", (cx, cap_y, cz * L), (larg, 0.014, alt), material,
                  rot=(0, rot_y, 0), bevel=0.003))
            for i in range(polos):
                dx = (i - (polos - 1) / 2) * (larg * 0.72 / max(1, polos - 1))
                P(cyl("CaptadorPolo", (cx + dx, cap_y - 0.008, cz * L + dx * math.tan(rot_y)),
                      0.0032, 0.005, M['steel'], rot=(math.pi / 2, 0, 0), verts=8))
        def knob(cx, cz, material, r=0.016):
            P(cyl("Knob", (cx, frente - 0.010, cz * L), r, 0.020, material,
                  rot=(math.pi / 2, 0, 0), verts=18))
        if estilo == 'strat':  # 3 single-coils, ponte inclinada, tremolo
            for cz, ry in ((0.520, 0.0), (0.450, 0.0), (0.378, 0.16)):
                captador(0, cz, 0.085, 0.023, creme, rot_y=ry)
            P(box("StratPonteTremolo", (0, frente - 0.005, 0.312), (0.092, 0.010, 0.068),
                  M['chrome'], bevel=0.003))
            P(tube("StratAlavanca", (0.045, frente - 0.012, 0.320),
                   (0.105, frente - 0.045, 0.395), 0.0035, M['chrome']))
            P(cyl("StratAlavancaPonta", (0.108, frente - 0.047, 0.400), 0.007, 0.030, creme,
                  rot=(0.9, 0, -0.5), verts=10))
            for cx, cz in ((0.085, 0.345), (0.120, 0.300), (0.148, 0.252)):
                knob(cx, cz, creme)
            P(box("StratSeletor", (0.105, frente - 0.006, 0.395), (0.008, 0.008, 0.045),
                  creme, rot=(0, 0.5, 0)))
            P(sphere("StratJack", (0.115, frente - 0.004, 0.205), 0.030, M['chrome'],
                     scale=(1.0, 0.18, 0.55), rot=(0, 0.6, 0)))
            ponte_z = 0.325
        elif estilo == 'telecaster':  # ponte metalica c/ captador inclinado, placa de controles
            captador(0, 0.520, 0.068, 0.020, M['chrome'])
            P(box("TelePonteMetalica", (0, frente - 0.004, 0.345), (0.105, 0.008, 0.115),
                  _mat_extra("PlacaMetalGuitarra", (0.45,0.47,0.50), 0.32, metal=0.85), bevel=0.003))
            captador(0, 0.372, 0.088, 0.026, M['black'], rot_y=0.18)
            for i in range(3):
                P(cyl("TeleSela", (-0.026 + i * 0.026, frente - 0.012, 0.315), 0.007, 0.024,
                      M['gold'], rot=(0, 0, math.pi / 2), verts=10))
            P(box("TelePlacaControles", (0.100, frente - 0.003, 0.300), (0.044, 0.006, 0.150),
                  _mat_extra("PlacaMetalGuitarra", (0.45,0.47,0.50), 0.32, metal=0.85), rot=(0, 0.30, 0), bevel=0.008))
            knob(0.088, 0.370, M['chrome'], r=0.015); knob(0.112, 0.305, M['chrome'], r=0.015)
            P(box("TeleSeletor", (0.128, frente - 0.008, 0.245), (0.007, 0.008, 0.040),
                  M['black'], rot=(0, 0.30, 0)))
            ponte_z = 0.318
        elif estilo == 'lespaul':  # 2 humbuckers, tune-o-matic + stopbar, 4 knobs
            for cz in (0.520, 0.400):
                P(box("LesPaulMoldura", (0, frente - 0.003, cz), (0.102, 0.008, 0.056),
                      creme, bevel=0.003))
                captador(0, cz, 0.090, 0.044, M['black'])
            P(box("LesPaulPonte", (0, frente - 0.008, 0.325), (0.085, 0.014, 0.020),
                  M['chrome'], bevel=0.003))
            P(cyl("LesPaulStopbar", (0, frente - 0.008, 0.278), 0.011, 0.095, M['chrome'],
                  rot=(0, 0, math.pi / 2), verts=14))
            for cx, cz in ((0.085, 0.355), (0.135, 0.330), (0.085, 0.280), (0.135, 0.255)):
                knob(cx, cz, ambar, r=0.017)
            P(cyl("LesPaulChave", (-0.115, frente - 0.010, 0.535), 0.008, 0.028, creme,
                  rot=(math.pi / 2 - 0.5, 0, 0.4), verts=10))
            ponte_z = 0.325
        elif estilo == 'precision':  # split-coil deslocado, 2 knobs
            captador(-0.030, 0.462, 0.058, 0.030, M['black'], polos=4)
            captador(0.030, 0.424, 0.058, 0.030, M['black'], polos=4)
            P(box("PrecisionPonte", (0, frente - 0.005, 0.300 * L), (0.095, 0.010, 0.055),
                  M['chrome'], bevel=0.003))
            for i in range(4):
                P(box("PrecisionSela", (-0.033 + i * 0.022, frente - 0.012, 0.312 * L),
                      (0.016, 0.010, 0.016), M['steel']))
            knob(0.095, 0.335, M['chrome']); knob(0.130, 0.285, M['chrome'])
            ponte_z = 0.312 * L
        else:  # jazzbass: 2 single-coils longos, placa de controles metalica
            captador(0, 0.500, 0.112, 0.025, M['black'], polos=8)
            captador(0, 0.390, 0.112, 0.025, M['black'], polos=8)
            P(box("JazzPonte", (0, frente - 0.005, 0.295 * L), (0.095, 0.010, 0.055),
                  M['chrome'], bevel=0.003))
            for i in range(4):
                P(box("JazzSela", (-0.033 + i * 0.022, frente - 0.012, 0.307 * L),
                      (0.016, 0.010, 0.016), M['steel']))
            P(box("JazzPlacaControles", (0.105, frente - 0.003, 0.300 * L),
                  (0.048, 0.006, 0.160), _mat_extra("PlacaMetalGuitarra", (0.45,0.47,0.50), 0.32, metal=0.85), rot=(0, 0.35, 0), bevel=0.008))
            for cx, cz in ((0.082, 0.360), (0.105, 0.300), (0.128, 0.240)):
                knob(cx, cz, M['black'], r=0.015)
            ponte_z = 0.307 * L
        corda_y = frente - 0.016
    # braco / escala / trastes / marcadores
    braco_mat = maple if estilo in ('strat', 'telecaster', 'precision', 'jazzbass') else M['wood_warm']
    escala_mat = maple if estilo in ('strat', 'telecaster') else escuro
    z0, z1 = 0.585 * L, 1.200 * L
    larg0 = 0.080 if baixo else 0.068
    P(_perfil("Braco", [(-larg0/2, z0), (larg0/2, z0), (0.021, z1), (-0.021, z1)],
              0.030, braco_mat, y=0.004, bevel=0.006))
    P(_perfil("Escala", [(-larg0/2 + 0.002, z0), (larg0/2 - 0.002, z0),
                         (0.020, z1), (-0.020, z1)], 0.009, escala_mat, y=-0.014, bevel=0.002))
    for i in range(12):
        fz = (0.635 + i * 0.046) * L
        fw = larg0 - (fz / L - 0.585) * 0.030
        P(box("Traste", (0, -0.020, fz), (fw, 0.003, 0.0035), M['chrome']))
        if i in (2, 4, 6, 8, 11):
            mz = fz + 0.023 * L
            if estilo == 'jazzbass':  # marcadores em bloco
                P(box("MarcadorBloco", (0, -0.0195, mz), (0.034, 0.002, 0.026), creme))
            elif estilo == 'lespaul' or estilo == 'jumbo':  # trapezio (aprox.)
                P(box("MarcadorTrapezio", (0, -0.0195, mz), (0.030, 0.002, 0.024), creme,
                      bevel=0.004))
            else:  # ponto
                P(cyl("MarcadorPonto", (0, -0.0195, mz), 0.005, 0.002,
                      escuro if estilo in ('strat', 'telecaster') else creme,
                      rot=(math.pi / 2, 0, 0), verts=12))
    # headstock por estilo + tarraxas (6/4 em linha ou 3+3), sem logo
    head_mat = maple if estilo in ('strat', 'telecaster', 'precision', 'jazzbass') else corpo
    hpts = [(px * 1.18, z1 + dz * L) for px, dz in _HEADSTOCKS[estilo]]
    P(_perfil(f"Headstock-{estilo}", hpts, 0.024, head_mat, y=0.002, bevel=0.005, suavizar=1))
    if estilo in ('strat', 'telecaster', 'precision', 'jazzbass'):
        n_t = 4 if baixo else 6
        for i in range(n_t):
            tz = z1 + (0.028 + i * ((0.092 if estilo == 'telecaster' else 0.135) / max(1, n_t - 1))) * L
            P(cyl("TarraxaPoste", (-0.018, -0.014, tz), 0.006, 0.018, M['chrome'],
                  rot=(math.pi / 2, 0, 0), verts=10))
            P(box("TarraxaBotao", (-0.058, 0.016, tz), (0.030, 0.008, 0.020), creme,
                  bevel=0.004))
    else:
        for i in range(3):
            for sx in (-1, 1):
                tz = z1 + (0.035 + i * 0.055) * L
                P(cyl("TarraxaPoste", (sx * 0.030, -0.014, tz), 0.006, 0.018, M['chrome'],
                      rot=(math.pi / 2, 0, 0), verts=10))
                P(box("TarraxaBotao", (sx * 0.062, 0.014, tz), (0.026, 0.008, 0.018),
                      creme, bevel=0.004))
    # cordas
    n_c = 4 if baixo else 6
    esp_c = 0.030 if baixo else 0.026
    for i in range(n_c):
        dx = (i - (n_c - 1) / 2) * (2 * esp_c / (n_c - 1))
        P(tube("Corda", (dx, corda_y, ponte_z), (dx * 0.62, -0.024, z1),
               0.0018 if baixo else 0.0011, M['chrome']))
    # suporte de chao
    for sx in (-1, 1):
        P(tube("SuporteGuitarra", (sx * 0.16, -0.16, 0.01), (sx * 0.05, 0.02, 0.30),
               0.009, M['black']))
    P(tube("SuporteGuitarraTras", (0, 0.20, 0.01), (0, 0.03, 0.42), 0.009, M['black']))
    from mathutils import Matrix
    for p in parts:
        p.parent = g; p.matrix_parent_inverse = Matrix.Identity(4)
    return g

def amp_combo(x, y, rotz=0.0, cor=(0.02, 0.02, 0.022), escala=1.0):
    gabinete = _mat_extra(f"AmpGabinete{cor}", cor, 0.62)
    grade = ruido(_mat_extra(f"AmpGrade{cor}", (0.10, 0.085, 0.06), 0.95), 90, 0.35)
    g = bpy.data.objects.new("AmpCombo", None); scene.collection.objects.link(g)
    g.location = (x, y, 0); g.rotation_euler = (0, 0, rotz); g.scale = (escala,) * 3
    parts = [box("AmpCaixa", (0, 0, 0.30), (0.62, 0.30, 0.60), gabinete, bevel=0.025),
             box("AmpGradeFrente", (0, -0.155, 0.27), (0.54, 0.02, 0.42), grade),
             cyl("AmpFalante", (0, -0.145, 0.27), 0.17, 0.015, M['panel_dark'], rot=(math.pi / 2, 0, 0), verts=36),
             torus("AmpFalanteAnel", (0, -0.160, 0.27), 0.17, 0.012, M['black']),
             box("AmpPainel", (0, -0.150, 0.545), (0.54, 0.02, 0.085), M['gold']),
             box("AmpAlca", (0, 0, 0.635), (0.24, 0.045, 0.03), M['black'], bevel=0.01)]
    for i in range(6):
        parts.append(cyl("AmpKnob", (-0.20 + i * 0.07, -0.168, 0.545), 0.016, 0.025, M['black'],
                         rot=(math.pi / 2, 0, 0), verts=14))
    parts.append(sphere("AmpPiloto", (0.23, -0.168, 0.545), 0.011, M['lamp_warm']))
    for sx in (-1, 1):
        for sz in (0.04, 0.56):
            parts.append(box("AmpCanto", (sx * 0.30, -0.145, sz), (0.045, 0.03, 0.045), M['chrome']))
    from mathutils import Matrix
    for p in parts:
        p.parent = g; p.matrix_parent_inverse = Matrix.Identity(4)
    return g

def teclado(x, y, rotz=0.0):
    g = bpy.data.objects.new("Teclado", None); scene.collection.objects.link(g)
    g.location = (x, y, 0); g.rotation_euler = (0, 0, rotz)
    parts = [box("TecladoCorpo", (0, 0, 0.78), (1.25, 0.34, 0.10), M['black'], bevel=0.02),
             box("TecladoPainel", (0, 0.10, 0.845), (1.18, 0.12, 0.02), M['panel_dark']),
             box("TecladoTela", (-0.35, 0.10, 0.86), (0.24, 0.09, 0.012), M['screen'])]
    for i in range(36):
        parts.append(box("TeclaBranca", (-0.56 + i * 0.032, -0.085, 0.838), (0.029, 0.15, 0.018), M['felt']))
    for i in range(25):
        if i % 7 in (2, 6): continue
        parts.append(box("TeclaPreta", (-0.545 + i * 0.045, -0.045, 0.852), (0.018, 0.09, 0.022), M['black']))
    for sx in (-1, 1):
        parts.append(tube("TecladoPe", (sx * 0.52, -0.22, 0.01), (sx * 0.30, 0.10, 0.74), 0.014, M['steel']))
        parts.append(tube("TecladoPe2", (sx * 0.52, 0.22, 0.01), (sx * 0.30, -0.10, 0.74), 0.014, M['steel']))
    from mathutils import Matrix
    for p in parts:
        p.parent = g; p.matrix_parent_inverse = Matrix.Identity(4)
    return g

def estante_partitura(x, y, rotz=0.0):
    tube("EstantePartituraMastro", (x, y, 0.02), (x, y, 1.12), 0.009, M['black'])
    for a in (0.4, 2.5, 4.6):
        tube("EstantePartituraPe", (x, y, 0.28), (x + math.cos(a) * 0.26, y + math.sin(a) * 0.26, 0.01), 0.007, M['black'])
    box("Partitura", (x, y - 0.03, 1.22), (0.46, 0.015, 0.34), M['felt'], rot=(-0.42, 0, rotz))
    for i in range(5):
        box("PartituraLinha", (x, y - 0.055 - i * 0.004, 1.13 + i * 0.045), (0.38, 0.004, 0.006),
            M['panel_dark'], rot=(-0.42, 0, rotz))

def quadro(x, y, z, w, h, cor, rotz=0.0):
    box("QuadroMoldura", (x, y, z), (w + 0.08, 0.045, h + 0.08), M['wood_dark'], rot=(0, 0, rotz))
    box("QuadroArte", (x, y - 0.028, z), (w, 0.02, h),
        _mat_extra(f"Quadro{cor}", cor, 0.7), rot=(0, 0, rotz))

def disco_ouro(x, y, z):
    box("DiscoMoldura", (x, y, z), (0.62, 0.045, 0.62), M['black'])
    cyl("DiscoOuro", (x, y - 0.035, z + 0.06), 0.19, 0.015, M['gold'], rot=(math.pi / 2, 0, 0), verts=40)
    cyl("DiscoRotulo", (x, y - 0.045, z + 0.06), 0.06, 0.016, M['velvet'], rot=(math.pi / 2, 0, 0), verts=28)
    box("DiscoPlaca", (x, y - 0.04, z - 0.22), (0.34, 0.015, 0.07), M['gold'])

def planta(x, y, escala=1.0):
    cyl("VasoPlanta", (x, y, 0.24 * escala), 0.23 * escala, 0.48 * escala, M['panel_sand'], verts=24)
    tube("PlantaTronco", (x, y, 0.45 * escala), (x, y, 0.95 * escala), 0.025 * escala, M['wood_dark'])
    verde = _mat_extra("FolhaVerde", (0.035, 0.13, 0.045), 0.75)
    for a in range(9):
        ang = a * 0.72
        sphere("FolhaPlanta", (x + math.cos(ang) * 0.27 * escala, y + math.sin(ang) * 0.27 * escala,
                               (1.08 + (a % 3) * 0.17) * escala), 0.21 * escala, verde,
               scale=(0.5, 0.5, 1.2), rot=(0.5 * math.cos(ang), 0.5 * math.sin(ang), 0))

def pedalboard(x, y, rotz=0.0):
    g = bpy.data.objects.new("Pedalboard", None); scene.collection.objects.link(g)
    g.location = (x, y, 0.02); g.rotation_euler = (0, 0, rotz)
    cores = [(0.4, 0.03, 0.02), (0.02, 0.15, 0.4), (0.45, 0.3, 0.02), (0.03, 0.3, 0.08), (0.25, 0.05, 0.35)]
    parts = [box("PedalboardBase", (0, 0, 0.02), (0.72, 0.34, 0.035), M['black'], rot=(0.10, 0, 0))]
    for i, cor in enumerate(cores):
        px = -0.27 + i * 0.135
        parts.append(box("PedalEfeito", (px, 0, 0.065), (0.105, 0.20, 0.045),
                         _mat_extra(f"Pedal{cor}", cor, 0.35, metal=0.4), rot=(0.10, 0, 0), bevel=0.012))
        parts.append(sphere("PedalLED", (px, -0.07, 0.095), 0.008, M['lamp_warm']))
        parts.append(cyl("PedalKnob", (px, 0.06, 0.095), 0.013, 0.02, M['black'], verts=12))
    from mathutils import Matrix
    for p in parts:
        p.parent = g; p.matrix_parent_inverse = Matrix.Identity(4)

def rack_outboard(x, y, rotz=0.0):
    box("Rack", (x, y, 0.62), (0.58, 0.42, 1.24), M['black'], rot=(0, 0, rotz), bevel=0.02)
    for i in range(7):
        z = 0.18 + i * 0.155
        box("RackUnidade", (x, y - 0.22, z), (0.50, 0.02, 0.12),
            [M['steel'], M['panel_dark'], M['gold']][i % 3], rot=(0, 0, rotz))
        for j in range(4):
            cyl("RackKnob", (x - 0.17 + j * 0.10, y - 0.24, z), 0.014, 0.02, M['black'],
                rot=(math.pi / 2, 0, 0), verts=12)
        sphere("RackLED", (x + 0.20, y - 0.24, z + 0.03), 0.008,
               M['lamp_warm'] if i % 2 else M['screen'])

def fone_suporte(x, y):
    tube("FoneSuporte", (x, y, 0.02), (x, y, 1.05), 0.011, M['black'])
    torus("FoneArco", (x, y, 1.16), 0.105, 0.014, M['black'], rot=(0, math.pi / 2, 0))
    for sx in (-1, 1):
        cyl("FoneConcha", (x + sx * 0.105, y, 1.08), 0.055, 0.045, M['leather'],
            rot=(0, math.pi / 2, 0), verts=24)

def placa_texto(txt, x, y, z, tamanho, matl):
    box("PlacaFundo", (x, y + 0.02, z), (len(txt) * tamanho * 0.72 + 0.12, 0.04, tamanho * 1.5), M['black'])
    texto("PlacaTexto", txt, (x, y - 0.01, z), tamanho, matl)


# ---------- as 7 salas (+ Sala Grande p/ reuso) ----------
def sala_seco():
    piso(M['carpet'], largura=7, fundo_y=3.2, tapete=False)
    box("TapeteBooth", (0.05, -0.35, 0.012), (3.4, 2.8, 0.024), M['rug'])
    caixa_sala(6.2, 3.2, 2.75, M['panel_dark'], M['panel_dark'])
    # metade inferior forrada de carpete (fundo e laterais)
    box("CarpeteParedeFundo", (0, 3.16, 0.42), (6.2, 0.06, 0.84), M['carpet'])
    for sx in (-1, 1):
        box("CarpeteParedeLateral", (sx * 3.06, 0.4, 0.42), (0.06, 5.6, 0.84), M['carpet'])
    # placas acusticas + difusores de madeira no fundo
    paineis_fundo(3.14, [-2.55, -1.85, -1.15, -0.45, 0.25, 0.95], [1.25, 1.95, 2.55],
                  [M['panel_dark'], M['panel_blue'], M['panel_dark']])
    ripas_madeira(-2.2, 3.12, 1.95, 0.62, 1.95)
    ripas_madeira(0.6, 3.12, 1.95, 0.62, 1.95)
    # placas nas laterais
    for sx in (-1, 1):
        for iz, z in enumerate((1.25, 1.95, 2.55)):
            for iy, y in enumerate((-0.6, 0.35, 1.3, 2.25)):
                box("PainelLateral", (sx * 3.05, y, z), (0.07, 0.82, 0.58),
                    [M['panel_dark'], M['panel_blue']][(iy + iz) % 2], bevel=0.015)
    # janelinha para a tecnica
    janela(2.15, 3.17, 1.85, 1.05, 0.85, M['glass_pale'], M['steel'], divisoes=(2, 1))
    box("MesaTecnicaBooth", (2.15, 3.45, 0.85), (1.1, 0.4, 0.08), M['black'])
    box("MonitorBooth", (2.15, 3.5, 1.25), (0.55, 0.04, 0.34), M['screen'])
    # placa no teto
    box("PainelTeto", (0, 0.2, 2.68), (2.6, 2.2, 0.08), M['panel_dark'], bevel=0.02)
    # decoracao booth: fone, partitura, violao, placa REC, relogio, mesinha
    fone_suporte(-2.55, 1.55); estante_partitura(-2.15, 0.55, 0.3)
    guitarra(2.62, 2.35, -0.35, cor=(0.42, 0.22, 0.08), estilo='folk')
    placa_texto("REC", -1.55, 3.10, 2.52, 0.17, _mat_extra("NeonVermelho", (0.4,0.02,0.02), 0.4, emission=(1,0.08,0.05), estr=4))
    cyl("RelogioBooth", (1.15, 3.13, 2.45), 0.17, 0.035, M['felt'], rot=(math.pi/2,0,0), verts=32)
    tube("RelogioPonteiro", (1.15, 3.10, 2.45), (1.22, 3.10, 2.56), 0.006, M['black'])
    tube("RelogioPonteiro2", (1.15, 3.10, 2.45), (1.06, 3.10, 2.40), 0.006, M['black'])
    cyl("MesinhaBooth", (-2.55, 0.15, 0.55), 0.26, 0.035, M['wood_dark'], verts=28)
    tube("MesinhaPe", (-2.55, 0.15, 0.02), (-2.55, 0.15, 0.54), 0.018, M['steel'])
    cyl("GarrafaAgua", (-2.48, 0.10, 0.68), 0.035, 0.22, M['glass_pale'], verts=16)
    box("CadernoBooth", (-2.62, 0.22, 0.585), (0.22, 0.30, 0.018), M['felt'], rot=(0,0,0.4))
    torus("CaboEnroladoBooth", (2.45, 0.35, 0.035), 0.20, 0.028, M['black'])
    mundo((0.02, 0.02, 0.025), 0.15)
    luz("KeyNeutra", 'AREA', (0.3, -1.7, 2.45), 300, (1, 0.88, 0.74), target=(0.1, 0.2, 0.6), size=(2.6, 1.6))
    luz("TopoBooth", 'POINT', (0, 1.2, 2.5), 26, (1, 0.85, 0.68))
    luz("JanelaLuz", 'POINT', (2.15, 2.7, 1.85), 9, (0.65, 0.8, 0.85))
    return 0.25

def sala_garagem():
    piso(M['concrete'], largura=11, fundo_y=4.6)
    caixa_sala(8.6, 4.6, 3.3, M['brick'], M['concrete'])
    for by in (-1.2, 0.8, 2.8):  # vigas do teto
        box("Viga", (0, by, 3.18), (8.6, 0.18, 0.24), M['wood_dark'])
    janela(-2.5, 4.57, 2.05, 1.5, 1.15, M['glass_blue'], M['wood_dark'], divisoes=(3, 2))
    # poster e prateleira na parede
    box("Poster", (2.35, 4.56, 1.95), (0.85, 0.03, 1.15), M['panel_sand'], rot=(0, 0, 0.03))
    box("PosterArte", (2.35, 4.54, 2.05), (0.62, 0.02, 0.7), M['velvet'], rot=(0, 0, 0.03))
    box("Prateleira", (3.55, 4.35, 1.45), (1.3, 0.35, 0.05), M['wood_dark'])
    for i, dx in enumerate((-0.4, -0.1, 0.25)):
        cyl("Lata", (3.55 + dx, 4.35, 1.60), 0.07, 0.24, [M['steel'], M['red'], M['panel_blue']][i], verts=18)
    amp_stack(-3.3, 2.6, 0.25)
    amp_stack(3.35, 2.9, -0.2)
    for i, (x, y, z, s) in enumerate(((-3.6, 0.9, 0.26, 0.52), (-3.55, 0.85, 0.76, 0.44), (3.7, 1.1, 0.3, 0.6))):
        box("CaixaPapelão", (x, y, z), (s, s, s * 0.95), M['panel_sand'], rot=(0, 0, 0.15 * i), bevel=0.015)
    # bicicleta encostada (silhueta simples) a direita
    for wx in (3.15, 3.95):
        torus("RodaBike", (wx, 3.9, 0.34), 0.33, 0.02, M['black'], rot=(0, math.pi / 2, 0))
    tube("QuadroBike", (3.15, 3.9, 0.34), (3.62, 3.9, 0.78), 0.022, M['red'])
    tube("QuadroBike2", (3.95, 3.9, 0.34), (3.62, 3.9, 0.78), 0.022, M['red'])
    tube("QuadroBike3", (3.62, 3.9, 0.78), (3.88, 3.9, 0.86), 0.022, M['red'])
    # lampada pendurada ambar
    tube("FioLampada", (0.4, 1.6, 3.3), (0.4, 1.6, 2.72), 0.008, M['black'])
    sphere("LampadaGaragem", (0.4, 1.6, 2.62), 0.075, M['lamp_warm'])
    cyl("CupulaLampada", (0.4, 1.6, 2.72), 0.16, 0.10, M['steel'], verts=24)
    # decoracao garagem: bancada/ferramentas, pneus+roda, guitarra/baixo/amps
    guitarra(-2.85, 3.55, 0.30, cor=(0.38, 0.04, 0.03), estilo='strat')
    guitarra(2.55, 3.75, -0.25, cor=(0.03, 0.10, 0.30), estilo='precision')
    amp_combo(-2.15, 3.15, 0.18); amp_combo(3.05, 2.15, -0.30, cor=(0.16,0.09,0.04), escala=1.15)
    pedalboard(-2.45, 2.15, 0.35)
    # bancada com painel de ferramentas (pegboard) a esquerda
    box("Bancada", (-3.55, 3.85, 0.46), (1.15, 0.55, 0.08), M['wood_warm'], bevel=0.015)
    for dx in (-0.48, 0.48):
        box("BancadaPerna", (-3.85 + dx, 3.55, 0.22), (0.07, 0.48, 0.44), M['steel'])
    box("Pegboard", (-3.85, 4.42, 1.72), (1.25, 0.045, 1.25), M['panel_sand'])
    for i in range(5):  # chaves inglesas / alicates simplificados
        fx = -4.32 + i * 0.24
        box("FerramentaCabo", (fx, 4.38, 1.78), (0.035, 0.025, 0.34), M['steel'])
        torus("FerramentaBoca", (fx, 4.38, 1.99), 0.045, 0.014, M['chrome'])
    for i, cor in enumerate(((0.4,0.03,0.02),(0.02,0.15,0.4),(0.45,0.3,0.02),(0.03,0.3,0.08))):
        fx = -4.28 + i * 0.28
        cyl("ChaveFendaCabo", (fx, 4.38, 1.38), 0.024, 0.13, _mat_extra(f"Cabo{cor}", cor, 0.4), verts=12)
        tube("ChaveFendaHaste", (fx, 4.38, 1.30), (fx, 4.38, 1.12), 0.006, M['chrome'])
    box("CaixaFerramentas", (-3.95, 3.45, 0.63), (0.52, 0.28, 0.24), M['red'], bevel=0.02)
    torus("CaixaFerramentasAlca", (-3.95, 3.45, 0.79), 0.11, 0.014, M['steel'], rot=(0, math.pi/2, 0))
    tube("MarteloCabo", (-3.45, 3.62, 0.53), (-3.20, 3.45, 0.53), 0.016, M['wood_warm'])
    box("MarteloCabeca", (-3.16, 3.43, 0.55), (0.13, 0.045, 0.045), M['steel'])
    # pneus empilhados + roda de carro encostada a direita
    for i in range(3):
        torus("Pneu", (-3.58, 3.95, 0.17 + i * 0.27), 0.27, 0.115, M['black'])
    torus("RodaCarroPneu", (-2.12, 4.30, 0.36), 0.30, 0.105, M['black'], rot=(0.18, 0, 0))
    cyl("RodaCarroAro", (-2.12, 4.24, 0.36), 0.20, 0.09, M['chrome'], rot=(math.pi/2 - 0.18, 0, 0), verts=28)
    for a in range(5):
        ang = a * 1.257
        tube("RodaCarroRaio", (-2.12, 4.18, 0.36),
             (-2.12 + math.cos(ang) * 0.17, 4.18, 0.36 + math.sin(ang) * 0.17), 0.020, M['steel'])
    cyl("RodaCarroCubo", (-2.12, 4.17, 0.36), 0.055, 0.06, M['steel'], rot=(math.pi/2, 0, 0), verts=18)
    # escada, skate, capacete, galao, prateleiras com caixas
    for sx in (-1, 1):
        tube("EscadaLateral", (-4.05 + sx * 0.22, 1.35, 0.02), (-4.05 + sx * 0.22, 1.85, 2.15), 0.022, M['steel'])
    for i in range(6):
        tube("EscadaDegrau", (-4.27, 1.40 + i * 0.075, 0.28 + i * 0.32), (-3.83, 1.40 + i * 0.075, 0.28 + i * 0.32), 0.016, M['steel'])
    box("Skate", (3.55, 0.55, 0.10), (0.22, 0.80, 0.025), M['red'], rot=(0.0, 0.0, 0.5), bevel=0.02)
    sphere("Capacete", (-3.35, 1.55, 0.14), 0.14, M['panel_blue'], scale=(1, 1, 0.78))
    cyl("Galao", (4.05, 1.75, 0.24), 0.15, 0.48, M['red'], verts=20)
    for nivel, z in enumerate((1.95, 2.45)):
        box("PrateleiraGaragem", (3.45, 4.38, z), (1.55, 0.34, 0.045), M['wood_dark'])
        for i in range(3):
            box("CaixaPrateleira", (2.95 + i * 0.48, 4.38, z + 0.17), (0.40, 0.30, 0.30),
                [M['panel_sand'], M['panel_blue'], M['panel_sage']][(i + nivel) % 3], bevel=0.012)
    quadro(0.65, 4.55, 2.35, 0.75, 1.0, (0.05, 0.08, 0.20), rotz=-0.02)
    placa_texto("GARAGEM", -0.75, 4.52, 2.72, 0.20, _mat_extra("NeonAzul", (0.02,0.1,0.3), 0.4, emission=(0.15,0.45,1), estr=3.2))
    mundo((0.01, 0.015, 0.04), 0.2)
    luz("KeyAmbar", 'AREA', (0.4, -1.6, 3.4), 380, (1, 0.66, 0.34), target=(0.1, 0.2, 0.6), size=(3.0, 2.0))
    luz("LampadaPonto", 'POINT', (0.4, 1.6, 2.55), 60, (1, 0.62, 0.28))
    luz("JanelaAzul", 'AREA', (-2.5, 4.3, 2.05), 130, (0.30, 0.48, 1.0), target=(0, 0, 0.7), size=(1.5, 1.15))
    return 0.12

def sala_estudio_pequeno():
    piso(M['wood_light'], largura=10, fundo_y=4.3, tabuas=True)
    caixa_sala(8.0, 4.3, 3.15, M['wall_off'], M['wall_off'])
    # parede do fundo em madeira clara com paineis de tecido
    box("ParedeMadeiraClara", (0, 4.24, 1.55), (8.0, 0.08, 3.1), M['wood_light'])
    paineis_fundo(4.16, [-3.1, -2.25, 2.25, 3.1], [1.15, 2.0, 2.8],
                  [M['panel_sage'], M['panel_sand'], M['panel_blue']], w=0.74, h=0.74)
    ripas_madeira(-1.05, 4.15, 1.95, 0.95, 2.5, M['wood_light'])
    ripas_madeira(1.05, 4.15, 1.95, 0.95, 2.5, M['wood_light'])
    paineis_fundo(4.16, [0], [2.75], [M['panel_sand']], w=1.1, h=0.55)
    # laterais: paineis + luminarias de parede
    for sx in (-1, 1):
        for iy, y in enumerate((0.2, 1.6, 3.0)):
            box("PainelLateralEst", (sx * 3.94, y, 1.85), (0.07, 1.05, 1.5),
                [M['panel_sand'], M['panel_sage']][iy % 2], bevel=0.02)
        box("ArandelaEst", (sx * 3.88, 2.3, 2.55), (0.08, 0.3, 0.12), M['lamp_warm'])
    # sofa e planta ao fundo (laterais)
    box("Sofa", (-3.15, 3.55, 0.42), (1.5, 0.62, 0.5), M['panel_sage'], bevel=0.08)
    box("SofaEncosto", (-3.15, 3.82, 0.78), (1.5, 0.18, 0.55), M['panel_sage'], bevel=0.08)
    cyl("Vaso", (3.3, 3.6, 0.25), 0.24, 0.5, M['panel_sand'], verts=24)
    for a in range(7):
        ang = a * 0.9
        sphere("Folha", (3.3 + math.cos(ang) * 0.22, 3.6 + math.sin(ang) * 0.22, 0.95 + (a % 3) * 0.14),
               0.20, M['panel_sage'], scale=(0.55, 0.55, 1.15), rot=(0.4 * math.cos(ang), 0.4 * math.sin(ang), 0))
    # decoracao estudio pequeno: guitarra/baixo/teclado/amp, estante, disco
    guitarra(-2.95, 3.45, 0.32, cor=(0.05, 0.25, 0.28), estilo='lespaul')
    guitarra(-2.35, 3.70, 0.18, cor=(0.45, 0.20, 0.05), estilo='jumbo')
    guitarra(3.05, 3.55, -0.30, cor=(0.10, 0.10, 0.12), estilo='jazzbass')
    amp_combo(2.45, 3.35, -0.22, cor=(0.20, 0.12, 0.05))
    teclado(-3.25, 1.55, 0.42); pedalboard(2.85, 2.15, -0.35)
    estante_partitura(2.35, 1.15, -0.3); fone_suporte(-2.45, 1.05)
    disco_ouro(-3.35, 4.20, 2.25); quadro(3.45, 4.20, 2.30, 0.70, 0.92, (0.30, 0.16, 0.05))
    # estante de livros/discos a esquerda
    box("EstanteLivros", (-3.75, 2.55, 0.95), (0.42, 0.34, 1.9), M['wood_dark'])
    _cores_livro = [(0.4,0.05,0.04),(0.04,0.15,0.35),(0.45,0.32,0.05),(0.05,0.3,0.12),(0.3,0.08,0.3),(0.5,0.42,0.3)]
    for nivel in range(4):
        z = 0.32 + nivel * 0.44
        box("EstantePrateleira", (-3.75, 2.36, z), (0.40, 0.30, 0.03), M['wood_light'])
        for i in range(7):
            box("Livro", (-3.90 + i * 0.05, 2.36, z + 0.17), (0.038, 0.22, 0.31),
                _mat_extra(f"Livro{_cores_livro[(i+nivel)%6]}", _cores_livro[(i+nivel)%6], 0.75),
                rot=(0, 0, 0.05 if i == 6 else 0))
    # luminaria de piso + tapete extra + cases
    tube("LuminariaPe", (3.65, 1.35, 0.02), (3.65, 1.35, 1.55), 0.014, M['black'])
    cyl("LuminariaCupula", (3.65, 1.35, 1.62), 0.19, 0.24, M['panel_sand'], verts=28)
    sphere("LuminariaLampada", (3.65, 1.35, 1.55), 0.045, M['lamp_warm'])
    box("CaseGuitarra", (-3.45, 0.55, 0.55), (0.42, 0.18, 1.10), M['black'], rot=(0, 0, 0.16), bevel=0.03)
    box("CaseGuitarra2", (3.55, 0.75, 0.55), (0.42, 0.18, 1.10), M['leather'], rot=(0, 0, -0.14), bevel=0.03)
    mundo((0.05, 0.05, 0.055), 0.3)
    luz("KeyNeutra", 'AREA', (0.3, -1.7, 3.6), 430, (1, 0.90, 0.78), target=(0.1, 0.2, 0.6), size=(3.2, 2.0))
    luz("TetoEst", 'AREA', (0, 2.2, 3.05), 260, (1, 0.92, 0.82), target=(0, 1.2, 0), size=(3.6, 1.6))
    return 0.27

def sala_estudio_principal():
    piso(M['wood_warm'], largura=12, fundo_y=5.6, tabuas=True)
    caixa_sala(10.0, 5.6, 3.7, M['wood_warm'], M['wood_dark'])
    # ripas verticais nas laterais do fundo
    for sx in (-1, 1):
        ripas_madeira(sx * 3.6, 5.52, 1.85, 2.2, 3.3, M['wood_warm'])
        box("PainelLateralPrincipal", (sx * 4.94, 2.6, 1.9), (0.07, 2.4, 2.0), M['wood_dark'], bevel=0.02)
        box("ArandelaPrincipal", (sx * 4.86, 1.2, 2.6), (0.08, 0.34, 0.12), M['lamp_warm'])
    # janela grande para a tecnica com console atras
    janela(0, 5.55, 2.05, 3.6, 1.55, M['glass_dark'], M['wood_dark'], divisoes=(3, 1))
    box("ConsoleTecnica", (0, 5.95, 0.95), (2.6, 0.7, 0.75), M['black'])
    box("ConsoleTopo", (0, 5.85, 1.38), (2.6, 0.55, 0.08), M['steel'], rot=(-0.25, 0, 0))
    for i in range(14):  # medidores acesos do console
        box("Medidor", (-1.05 + i * 0.16, 5.78, 1.47), (0.05, 0.02, 0.09),
            M['lamp_warm'] if i % 3 else M['screen'])
    for sx in (-1, 1):
        box("MonitorTecnica", (sx * 0.85, 5.98, 1.85), (0.72, 0.05, 0.44), M['screen'])
        box("CaixaSoffit", (sx * 2.35, 5.5, 3.05), (0.55, 0.25, 0.75), M['black'], bevel=0.03)
        cyl("WooferSoffit", (sx * 2.35, 5.36, 2.95), 0.19, 0.04, M['panel_dark'], rot=(math.pi / 2, 0, 0), verts=28)
        cyl("TweeterSoffit", (sx * 2.35, 5.36, 3.32), 0.06, 0.04, M['steel'], rot=(math.pi / 2, 0, 0), verts=18)
    # gobos / biombos laterais
    for sx in (-1, 1):
        box("Biombo", (sx * 3.35, 2.1, 0.85), (0.09, 1.5, 1.7), M['wood_warm'], rot=(0, 0, sx * 0.35), bevel=0.02)
        box("BiomboPainel", (sx * 3.31, 2.1, 0.95), (0.05, 1.25, 1.35), M['panel_sand'], rot=(0, 0, sx * 0.35))
    # decoracao estudio principal: piano, rack de guitarras, baixo/amp, outboard
    # piano de cauda simplificado a esquerda
    box("PianoCorpo", (-3.85, 3.15, 0.72), (1.35, 1.55, 0.28), M['black'], rot=(0, 0, 0.38), bevel=0.06)
    box("PianoTampa", (-4.05, 3.45, 1.18), (1.25, 1.35, 0.045), M['black'], rot=(0.0, -0.48, 0.38), bevel=0.02)
    box("PianoTeclas", (-3.45, 2.48, 0.72), (1.15, 0.30, 0.07), M['felt'], rot=(0, 0, 0.38))
    for dx, dy in ((-0.5, -0.6), (0.5, -0.6), (0.1, 0.65)):
        tube("PianoPe", (-3.85 + dx, 3.15 + dy, 0.02), (-3.85 + dx, 3.15 + dy, 0.60), 0.045, M['black'])
    box("PianoBanco", (-3.30, 2.05, 0.47), (0.85, 0.32, 0.09), M['leather'], rot=(0, 0, 0.38), bevel=0.03)
    # rack com 3 guitarras + baixo a direita
    for i, (dx, cor, estilo) in enumerate(((0, (0.38,0.04,0.03), 'strat'), (0.48, (0.04,0.12,0.35), 'telecaster'),
                                          (0.96, (0.45,0.28,0.06), 'lespaul'), (1.44, (0.08,0.08,0.10), 'precision'))):
        guitarra(3.05 + dx * 0.72, 4.55 - dx * 0.10, -0.30, cor=cor, estilo=estilo)
    amp_stack(4.35, 3.15, -0.35); amp_combo(-4.35, 1.35, 0.40, cor=(0.18,0.10,0.04), escala=1.2)
    teclado(3.85, 1.45, -0.45); rack_outboard(-4.45, 4.55, 0.25); pedalboard(-3.55, 0.85, 0.4)
    estante_partitura(2.75, 0.95, -0.35); fone_suporte(-2.75, 1.05); planta(4.55, 0.55, 1.15)
    disco_ouro(-2.85, 5.50, 2.55); disco_ouro(2.85, 5.50, 2.55)
    placa_texto("ON AIR", 0, 5.50, 3.28, 0.20, _mat_extra("NeonVermelho2", (0.4,0.02,0.02), 0.4, emission=(1,0.08,0.05), estr=4))
    # sofa produtor + luminaria lava
    box("SofaPrincipal", (4.25, 5.05, 0.42), (1.65, 0.65, 0.5), M['leather'], rot=(0,0,-0.2), bevel=0.08)
    box("SofaPrincipalEncosto", (4.35, 5.32, 0.80), (1.65, 0.18, 0.58), M['leather'], rot=(0,0,-0.2), bevel=0.08)
    cyl("LavaBase", (-4.55, 2.55, 0.30), 0.09, 0.60, M['steel'], verts=18)
    sphere("LavaVidro", (-4.55, 2.55, 0.82), 0.085,
           _mat_extra("LavaLaranja", (0.4,0.1,0.01), 0.3, emission=(1,0.32,0.04), estr=2.2), scale=(1,1,1.9))
    mundo((0.03, 0.022, 0.015), 0.22)
    luz("KeyQuente", 'AREA', (-1.2, -2.0, 4.0), 1150, (1, 0.74, 0.48), target=(0.1, 0.2, 0.6), size=(3.5, 2.2))
    luz("FundoQuente", 'AREA', (0, 4.6, 3.3), 200, (1, 0.70, 0.42), target=(0, 5.6, 1.6), size=(5, 1.6))
    luz("TecnicaFria", 'POINT', (0, 6.4, 2.4), 75, (0.55, 0.75, 0.9))
    return 0.30

def sala_clube():
    piso(M['stage'], largura=14, fundo_y=7.2, tabuas=True)
    caixa_sala(12.0, 7.2, 4.4, M['brick_dark'], M['black'])
    # letreiro neon e cortina lateral do palco
    texto("LetreiroNeon", "CLUBE", (0, 7.05, 3.15), 0.85, M['neon_pink'])
    for sx in (-1, 1):
        box("CortinaClube", (sx * 4.6, 6.9, 2.0), (1.7, 0.18, 4.0), M['velvet'], bevel=0.12)
    # mesas redondas com vela + cadeiras
    for (x, y) in ((-3.1, 3.4), (3.1, 3.4), (-2.0, 4.9), (2.0, 4.9), (-3.9, 5.6), (3.9, 5.6), (0, 6.0)):
        cyl("MesaClube", (x, y, 0.74), 0.42, 0.04, M['wood_dark'], verts=32)
        tube("PeMesa", (x, y, 0.02), (x, y, 0.72), 0.03, M['steel'])
        cyl("Vela", (x, y, 0.82), 0.035, 0.09, M['lamp_warm'], verts=14)
        for a in (0.6, 2.7, 4.8):
            cx, cy2 = x + math.cos(a) * 0.68, y + math.sin(a) * 0.68
            box("CadeiraClube", (cx, cy2, 0.46), (0.42, 0.42, 0.06), M['black'], rot=(0, 0, -a), bevel=0.02)
            box("CadeiraEncosto", (cx + math.cos(a) * 0.2, cy2 + math.sin(a) * 0.2, 0.78),
                (0.42, 0.06, 0.6), M['black'], rot=(0, 0, -a + math.pi / 2), bevel=0.02)
    # cordao de lampadas
    for fila, y in enumerate((2.6, 4.4, 6.2)):
        for i in range(15):
            x = -4.9 + i * 0.7
            z = 3.55 - 0.35 * math.sin(math.pi * i / 14) - fila * 0.12
            sphere("Lampadinha", (x, y, z), 0.035, M['lamp_warm'])
    # canhoes de luz coloridos visiveis
    for sx, cor in ((-1, (1, 0.15, 0.5)), (1, (0.15, 0.55, 1))):
        cyl("CanhaoClube", (sx * 3.4, 5.8, 3.9), 0.11, 0.3, M['black'], rot=(0.9, 0, sx * 0.4), verts=18)
        luz("SpotCor", 'SPOT', (sx * 3.4, 5.8, 3.85), 2600, cor, target=(sx * 0.4, 0, 0.7), angle=0.55)
    # decoracao clube: bar, mais mesas/cadeiras, palco com amps/guitarras
    guitarra(-2.95, 2.05, 0.38, cor=(0.40, 0.05, 0.22), estilo='telecaster')
    guitarra(2.95, 2.05, -0.38, cor=(0.03, 0.08, 0.28), estilo='jazzbass')
    amp_stack(-3.65, 2.65, 0.35); amp_stack(3.65, 2.65, -0.35)
    teclado(-3.85, 0.95, 0.55); estante_partitura(2.65, 0.85, -0.4)
    # bar lateral direito com prateleiras de garrafas e banquetas
    box("BarBalcao", (5.15, 4.55, 0.55), (0.75, 3.4, 1.10), M['wood_dark'], bevel=0.03)
    box("BarTampo", (5.08, 4.55, 1.13), (0.92, 3.55, 0.06), M['wood_warm'], bevel=0.02)
    for nivel, z in enumerate((1.75, 2.25, 2.75)):
        box("BarPrateleira", (5.72, 4.55, z), (0.30, 3.2, 0.045), M['wood_dark'])
        for i in range(11):
            cor = [(0.05,0.3,0.08),(0.4,0.12,0.02),(0.05,0.12,0.4),(0.45,0.35,0.05),(0.35,0.04,0.12)][(i+nivel)%5]
            by = 3.15 + i * 0.28
            cyl("GarrafaBar", (5.70, by, z + 0.16), 0.042, 0.27,
                _mat_extra(f"Garrafa{cor}", cor, 0.15, coat=0.7), verts=14)
            cyl("GarrafaGargalo", (5.70, by, z + 0.34), 0.014, 0.10,
                _mat_extra(f"Garrafa{cor}", cor, 0.15, coat=0.7), verts=10)
    for i in range(5):
        by = 3.25 + i * 0.65
        cyl("BanquetaBar", (4.55, by, 0.78), 0.19, 0.07, M['velvet'], verts=24)
        tube("BanquetaPe", (4.55, by, 0.02), (4.55, by, 0.75), 0.025, M['chrome'])
        cyl("CopoBar", (5.02, by + 0.12, 1.22), 0.035, 0.11, M['glass_pale'], verts=14)
    # mais mesas/cadeiras nas laterais proximas (sem tapar o kit)
    for (x, y) in ((-4.35, 2.15), (4.15, 1.55), (-4.55, 4.55), (-3.55, 6.15), (3.55, 6.15)):
        cyl("MesaClubeExtra", (x, y, 0.74), 0.42, 0.04, M['wood_dark'], verts=32)
        tube("PeMesaExtra", (x, y, 0.02), (x, y, 0.72), 0.03, M['steel'])
        cyl("VelaExtra", (x, y, 0.82), 0.035, 0.09, M['lamp_warm'], verts=14)
        for a in (0.4, 2.2, 3.9, 5.6):
            cx, cy2 = x + math.cos(a) * 0.70, y + math.sin(a) * 0.70
            box("CadeiraClubeExtra", (cx, cy2, 0.46), (0.42, 0.42, 0.06), M['velvet'], rot=(0, 0, -a), bevel=0.02)
            box("CadeiraEncostoExtra", (cx + math.cos(a) * 0.2, cy2 + math.sin(a) * 0.2, 0.78),
                (0.42, 0.06, 0.6), M['velvet'], rot=(0, 0, -a + math.pi / 2), bevel=0.02)
    # globo espelhado, posters, neon circular, cardapio
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.34, location=(0, 4.6, 3.75))
    _globo = bpy.context.object; _globo.name = "GloboEspelhado"
    link(_globo, _mat_extra("EspelhoGlobo", (0.75,0.78,0.85), 0.08, metal=1.0), smooth=False)
    tube("GloboCabo", (0, 4.6, 4.05), (0, 4.6, 4.4), 0.008, M['black'])
    quadro(-5.72, 5.55, 2.45, 0.85, 1.15, (0.35, 0.06, 0.18))
    quadro(-5.72, 3.85, 2.35, 0.75, 1.0, (0.04, 0.18, 0.30))
    torus("NeonCircular", (-3.35, 7.02, 3.05), 0.42, 0.022,
          _mat_extra("NeonRosaTubo", (0.4,0.02,0.15), 0.4, emission=(1,0.10,0.45), estr=5))
    torus("NeonCircular2", (3.35, 7.02, 3.05), 0.42, 0.022,
          _mat_extra("NeonAzulTubo", (0.02,0.1,0.3), 0.4, emission=(0.15,0.5,1), estr=5))
    box("CardapioClube", (-4.95, 6.55, 1.05), (0.62, 0.05, 1.05), M['panel_dark'], rot=(0, 0, 0.25))
    for i in range(6):
        box("CardapioLinha", (-4.98, 6.51, 1.38 - i * 0.13), (0.44, 0.015, 0.035), M['felt'], rot=(0, 0, 0.25))
    planta(-5.25, 1.15, 1.2); planta(5.35, 6.55, 1.1)
    mundo((0.008, 0.008, 0.02), 0.15)
    luz("KeyClube", 'AREA', (0.4, -1.7, 4.0), 420, (1, 0.72, 0.46), target=(0.1, 0.2, 0.6), size=(3.2, 2.0))
    luz("FundoClube", 'POINT', (0, 5.8, 3.0), 70, (1, 0.35, 0.55))
    nevoa(0.006, centro=(0, 3.4, 2.0), escala=(11, 11, 4.2))
    return 0.05

def sala_igreja():
    piso(M['stone'], largura=12, fundo_y=10.4, tapete=True)
    for i in range(-6, 7):  # juntas do piso de pedra
        box("JuntaPedra", (i * 0.9, 4.2, 0.002), (0.02, 12.5, 0.004), M['black'])
    caixa_sala(11.0, 10.4, 7.6, M['stone'], M['stone'])
    # vitrais no fundo: grade de vidros coloridos emissivos
    cores = [(0.10, 0.22, 0.75), (0.65, 0.08, 0.10), (0.85, 0.55, 0.12),
             (0.12, 0.45, 0.55), (0.45, 0.12, 0.60), (0.80, 0.70, 0.30)]
    mats_vitral = [mat(f"Vitral{i}", tuple(c * 0.35 for c in cor), 0.35, emission=cor, estr=1.35)
                   for i, cor in enumerate(cores)]
    for wx in (-3.1, 0, 3.1):
        box("VitralMoldura", (wx, 10.32, 3.9), (1.55, 0.12, 4.6), M['stone'])
        for col in range(3):
            for row in range(7):
                box("VidroVitral", (wx - 0.42 + col * 0.42, 10.24, 2.05 + row * 0.56),
                    (0.36, 0.05, 0.50), mats_vitral[(col * 3 + row + int(wx)) % 6])
        cyl("VitralArco", (wx, 10.24, 6.05), 0.62, 0.05, mats_vitral[2], rot=(math.pi / 2, 0, 0), verts=32)
    # colunas e arcos laterais + janelas altas
    for sx in (-1, 1):
        for cy in (1.5, 4.5, 7.5):
            cyl("ColunaIgreja", (sx * 4.9, cy, 3.4), 0.34, 6.8, M['stone'], verts=24)
            torus("CapitelIgreja", (sx * 4.9, cy, 6.6), 0.42, 0.10, M['stone'])
            box("BaseColuna", (sx * 4.9, cy, 0.25), (0.9, 0.9, 0.5), M['stone'])
        for wy in (3.0, 6.0):
            box("JanelaAlta", (sx * 5.42, wy, 5.2), (0.06, 1.1, 2.2), M['glass_pale'])
    # bancos (pews) com corredor central
    for row in range(5):
        y = 2.6 + row * 1.35
        for sx in (-1, 1):
            x = sx * 2.55
            box("BancoIgreja", (x, y, 0.46), (3.4, 0.5, 0.09), M['wood_dark'], bevel=0.02)
            box("BancoEncosto", (x, y + 0.30, 0.82), (3.4, 0.09, 0.72), M['wood_dark'], bevel=0.02)
            for dx in (-1.55, 1.55):
                box("BancoPe", (x + dx, y, 0.24), (0.12, 0.55, 0.48), M['wood_dark'])
    # altar simples ao fundo e velas
    box("Altar", (0, 9.3, 0.55), (2.6, 0.9, 1.1), M['stone'], bevel=0.03)
    box("ToalhaAltar", (0, 9.25, 1.13), (2.7, 1.0, 0.06), M['felt'])
    for sx in (-1, 1):
        tube("Castical", (sx * 1.05, 9.25, 1.16), (sx * 1.05, 9.25, 1.55), 0.02, M['gold'])
        sphere("ChamaVela", (sx * 1.05, 9.25, 1.62), 0.028, M['lamp_warm'], scale=(1, 1, 1.7))
    # decoracao igreja: orgao, piano, flores, hinarios, banners, candelabros
    for sx in (-1, 1):  # tubos do orgao nas laterais do fundo
        for i in range(7):
            h = 2.2 + 1.5 * math.sin(math.pi * i / 6)
            cyl("TuboOrgao", (sx * (4.05 + i * 0.17), 9.85, 1.15 + h / 2), 0.062, h, M['chrome'], verts=18)
        box("OrgaoBase", (sx * 4.55, 9.85, 0.65), (1.35, 0.55, 1.3), M['wood_dark'], bevel=0.03)
    box("PianoIgreja", (-3.95, 1.85, 0.72), (1.25, 1.45, 0.28), M['black'], rot=(0, 0, 0.42), bevel=0.06)
    box("PianoIgrejaTampa", (-4.12, 2.12, 1.15), (1.15, 1.25, 0.045), M['black'], rot=(0, -0.45, 0.42), bevel=0.02)
    box("PianoIgrejaTeclas", (-3.58, 1.25, 0.72), (1.05, 0.28, 0.07), M['felt'], rot=(0, 0, 0.42))
    guitarra(3.95, 1.95, -0.42, cor=(0.42, 0.22, 0.08), estilo='folk')
    guitarra(3.30, 1.70, -0.32, cor=(0.36, 0.30, 0.22), estilo='strat')
    amp_combo(4.35, 2.85, -0.4, cor=(0.16,0.09,0.04))
    teclado(3.85, 0.85, -0.5)
    for row in range(5):  # hinarios nos bancos
        y = 2.6 + row * 1.35
        for sx in (-1, 1):
            for dx in (-1.15, -0.35, 0.55, 1.25):
                box("Hinario", (sx * 2.55 + dx, y + 0.12, 0.56), (0.17, 0.24, 0.045),
                    _mat_extra(f"Hinario{(row+int(dx*10))%3}", [(0.3,0.03,0.03),(0.03,0.1,0.3),(0.08,0.25,0.1)][(row + int(abs(dx*10))) % 3], 0.7),
                    rot=(0, 0, 0.12 * ((row + int(dx * 10)) % 3 - 1)))
    for sx in (-1, 1):  # banners e arranjos de flores
        box("BannerIgreja", (sx * 2.15, 10.18, 3.55), (0.72, 0.045, 2.5),
            _mat_extra(f"Banner{sx}", (0.16,0.03,0.22) if sx < 0 else (0.03,0.16,0.10), 0.9, sheen=0.7))
        box("BannerFranja", (sx * 2.15, 10.16, 2.32), (0.72, 0.05, 0.09), M['gold'])
        cyl("VasoFlores", (sx * 1.75, 8.55, 0.42), 0.20, 0.84, M['gold'], verts=22)
        for a in range(8):
            ang = a * 0.79
            sphere("Flor", (sx * 1.75 + math.cos(ang) * 0.17, 8.55 + math.sin(ang) * 0.17, 1.02 + (a % 3) * 0.10),
                   0.085, _mat_extra(f"Flor{a%3}", [(0.55,0.08,0.12),(0.75,0.65,0.55),(0.55,0.35,0.05)][a % 3], 0.8))
        tube("Candelabro", (sx * 2.45, 8.35, 0.02), (sx * 2.45, 8.35, 1.45), 0.022, M['gold'])
        for dx in (-0.16, 0, 0.16):
            cyl("VelaCandelabro", (sx * 2.45 + dx, 8.35, 1.58), 0.022, 0.24, M['felt'], verts=12)
            sphere("ChamaCandelabro", (sx * 2.45 + dx, 8.35, 1.75), 0.020, M['lamp_warm'], scale=(1,1,1.7))
    box("CruzAltarV", (0, 9.55, 1.62), (0.07, 0.05, 0.72), M['gold'])
    box("CruzAltarH", (0, 9.55, 1.74), (0.42, 0.05, 0.07), M['gold'])
    mundo((0.02, 0.022, 0.03), 0.25)
    luz("KeyIgreja", 'AREA', (0.4, -1.8, 4.6), 460, (1, 0.80, 0.60), target=(0.1, 0.2, 0.6), size=(3.5, 2.2))
    luz("LuzLateralVitral", 'SPOT', (-5.2, 5.5, 5.6), 3600, (1, 0.84, 0.62), target=(0.6, 1.0, 0.4), angle=0.62)
    luz("FundoIgreja", 'AREA', (0, 8.2, 5.0), 520, (0.75, 0.80, 1.0), target=(0, 10.4, 3.6), size=(7, 4))
    nevoa(0.005, centro=(0, 4.6, 2.8), escala=(10.5, 14, 6))
    return 0.08

def sala_estadio():
    piso(M['stage'], largura=30, fundo_y=6.0, tabuas=True)
    # arquibancada em degraus com publico (pontos)
    protos = [box(f"PublicoProto{i}", (0, -50, -10), (0.16, 0.12, 0.30), M[f'crowd{i + 1}'], bevel=0.04)
              for i in range(3)]
    for tier in range(9):
        y = 6.2 + tier * 1.15
        z = 0.55 + tier * 0.62
        box("DegrauArena", (0, y + 0.4, z - 0.35), (30, 1.25, 0.72), M['concrete'])
        for col in range(46):
            if (col * 7 + tier * 3) % 11 == 0:
                continue
            x = -13.5 + col * 0.6 + ((tier % 2) * 0.18)
            o = protos[(col + tier) % 3].copy(); scene.collection.objects.link(o)
            o.location = (x, y + 0.15, z + 0.18)
    for p in protos: p.hide_render = True
    # faixa / banner da arena
    box("BannerArena", (0, 6.05, 1.15), (16, 0.10, 0.85), M['panel_blue'])
    texto("BannerTexto", "ARENA", (0, 5.96, 1.15), 0.55, M['lamp_white'])
    box("MuroArena", (0, 5.55, 0.4), (30, 0.25, 0.8), M['concrete'])
    # torres de refletores
    for sx in (-1, 1):
        tx, ty = sx * 8.6, 8.5
        tube("TorreRefletor", (tx, ty, 0), (tx, ty, 8.6), 0.14, M['steel'])
        tube("TorreDiagonal", (tx, ty, 3.0), (tx + sx * 0.9, ty + 0.6, 0), 0.07, M['steel'])
        box("GradeRefletores", (tx, ty - 0.25, 9.0), (1.9, 0.22, 1.15), M['black'],
            rot=(0.35, 0, sx * -0.18), bevel=0.03)
        for gx in (-0.6, 0, 0.6):
            for gz in (-0.3, 0.3):
                sphere("LampadaArena", (tx + gx, ty - 0.42, 9.0 + gz), 0.13, M['lamp_white'])
        luz("RefletorArena", 'SPOT', (tx, ty - 0.4, 9.0), 15000, (0.92, 0.96, 1.0),
            target=(0, 0, 0.6), angle=0.5)
    # telão lateral
    box("Telao", (-7.6, 12.5, 5.6), (3.4, 0.25, 2.1), M['screen'], rot=(0, 0, 0.28), bevel=0.04)
    box("Telao2", (7.6, 12.5, 5.6), (3.4, 0.25, 2.1), M['screen'], rot=(0, 0, -0.28), bevel=0.04)
    # decoracao estadio: PA line array, amps/guitarras, barreiras, bandeiras
    guitarra(-3.15, 2.35, 0.38, cor=(0.40, 0.04, 0.03), estilo='lespaul')
    guitarra(3.15, 2.35, -0.38, cor=(0.03, 0.08, 0.30), estilo='precision')
    amp_stack(-3.95, 3.05, 0.35); amp_stack(3.95, 3.05, -0.35)
    teclado(-4.35, 1.15, 0.55)
    for sx in (-1, 1):  # line array pendurado
        tube("TrussPA", (sx * 5.6, 3.4, 0.02), (sx * 5.6, 3.4, 5.6), 0.055, M['steel'])
        tube("TrussPADiag", (sx * 5.6, 3.4, 2.6), (sx * 6.5, 4.3, 0.02), 0.035, M['steel'])
        for i in range(6):
            box("LineArray", (sx * 5.6, 3.30, 5.25 - i * 0.34), (0.78, 0.48, 0.30), M['black'],
                rot=(0.10 + i * 0.055, 0, sx * -0.12), bevel=0.025)
            cyl("LineArrayFalante", (sx * 5.6, 3.04, 5.25 - i * 0.34), 0.115, 0.03, M['panel_dark'],
                rot=(math.pi/2, 0, 0), verts=24)
        box("Subwoofer", (sx * 5.55, 3.15, 0.42), (1.05, 0.75, 0.84), M['black'], bevel=0.03)
        cyl("SubFalante", (sx * 5.55, 2.75, 0.42), 0.30, 0.04, M['panel_dark'], rot=(math.pi/2,0,0), verts=32)
    for i in range(9):  # barreiras de protecao em frente a arquibancada
        x = -6.4 + i * 1.6
        box("Barreira", (x, 5.05, 0.55), (1.5, 0.06, 1.05), M['steel'], bevel=0.015)
        for dx in (-0.55, 0, 0.55):
            tube("BarreiraGrade", (x + dx, 5.01, 0.10), (x + dx, 5.01, 1.0), 0.016, M['chrome'])
    for i, cor in enumerate(((0.45,0.05,0.05),(0.04,0.15,0.45),(0.5,0.38,0.04),(0.04,0.35,0.12),(0.35,0.06,0.4))):
        x = -7.2 + i * 3.6  # bandeiras na arquibancada
        tube("MastroBandeira", (x, 10.8, 4.6), (x, 10.8, 7.0), 0.025, M['steel'])
        box("Bandeira", (x + 0.55, 10.8, 6.55), (1.05, 0.03, 0.68),
            _mat_extra(f"Bandeira{cor}", cor, 0.9, sheen=0.5), rot=(0, 0.10, 0.05))
    for i in range(7):  # placas laterais genericas (sem marca)
        cor = [(0.04,0.15,0.45),(0.45,0.05,0.05),(0.5,0.4,0.05),(0.04,0.35,0.15)][i % 4]
        box("PlacaArena", (-7.5 + i * 2.5, 5.38, 0.42), (2.3, 0.06, 0.72),
            _mat_extra(f"Placa{cor}", cor, 0.5, emission=tuple(c*0.55 for c in cor), estr=0.7))
    mundo((0.004, 0.008, 0.028), 0.35)
    luz("KeyArena", 'AREA', (0.4, -1.8, 4.8), 480, (1, 0.86, 0.70), target=(0.1, 0.2, 0.6), size=(3.5, 2.2))
    luz("RimArenaL", 'SPOT', (-6.5, 5.5, 4.6), 2300, (0.45, 0.62, 1.0), target=(0, 0, 0.8), angle=0.7)
    luz("RimArenaR", 'SPOT', (6.5, 5.5, 4.6), 2300, (0.45, 0.62, 1.0), target=(0, 0, 0.8), angle=0.7)
    nevoa(0.004, centro=(0, 5, 3.0), escala=(24, 20, 8))
    return 0.02

def sala_grande():
    """Cenario/luz aprovados da base (plateia, cortina, camarotes, nevoa)."""
    piso(M['stage'], largura=22, fundo_y=6.0, tabuas=True)
    for sx, x in ((-1, -3.4), (1, 3.6)):
        box("Monitor", (x, 0.9, 0.22), (0.62, 0.5, 0.44), M['black'], rot=(0.5, 0, sx * 0.25), bevel=0.02)
        box("Case", (x * 1.15, 1.7, 0.32), (0.95, 0.62, 0.64), M['black'], bevel=0.02)
        box("CaseTampa", (x * 1.15, 1.7, 0.66), (0.97, 0.64, 0.05), M['steel'])
    # decoracao sala grande: estantes/cadeiras de orquestra, contrabaixo, amps discretos
    for sx in (-1, 1):
        for i in range(3):
            ex, ey = sx * (2.85 + i * 0.62), 1.55 + i * 0.55
            estante_partitura(ex, ey, sx * -0.35)
            box("CadeiraOrquestra", (ex + sx * 0.12, ey + 0.42, 0.46), (0.44, 0.44, 0.06), M['wood_dark'], bevel=0.02)
            box("CadeiraOrquestraEncosto", (ex + sx * 0.12, ey + 0.64, 0.80), (0.44, 0.06, 0.62), M['wood_dark'], bevel=0.02)
    guitarra(-4.65, 2.75, 0.45, cor=(0.30, 0.14, 0.05), estilo='jazzbass')
    guitarra(4.65, 2.75, -0.45, cor=(0.42, 0.22, 0.08), estilo='jumbo')
    amp_combo(-4.15, 1.75, 0.42, cor=(0.14,0.08,0.04))
    amp_combo(4.15, 1.75, -0.42, cor=(0.14,0.08,0.04))
    for i in range(13):  # ribalta: fileira de lampadas na beira do palco
        sphere("RibaltaLampada", (-4.8 + i * 0.8, 4.55, 0.16), 0.055, M['lamp_warm'])
        cyl("RibaltaBase", (-4.8 + i * 0.8, 4.55, 0.07), 0.045, 0.12, M['gold'], verts=14)
    seat_back = box("PoltronaEncostoProto", (0, -50, -10), (0.52, 0.13, 0.62), M['seat'], bevel=0.05)
    seat_cush = box("PoltronaAssentoProto", (0, -50, -10), (0.52, 0.48, 0.14), M['seat'], bevel=0.05)
    for row in range(13):
        y = 6.4 + row * 1.0
        z = 0.15 + row * 0.34
        box("DegrauPlateia", (0, y + 0.25, z - 0.28), (19, 1.05, 0.55), M['wall_th'])
        for col in range(-13, 14):
            if col == 0:
                continue
            x = col * 0.64 + (0.16 if row % 2 else -0.05)
            for proto, dz, dy, rx in ((seat_back, 0.62, 0.22, -0.12), (seat_cush, 0.30, -0.02, 0)):
                o = proto.copy(); scene.collection.objects.link(o)
                o.location = (x, y + dy, z + dz); o.rotation_euler = (rx, 0, 0)
    seat_back.hide_render = seat_cush.hide_render = True
    box("ParedeFundo", (0, 21.5, 4.5), (26, 0.6, 11), M['wall_th'])
    for sx in (-1, 1):
        box("ParedeLateral", (sx * 10.5, 9, 4.5), (0.6, 26, 11), M['wall_th'])
        for tz, ty in ((2.6, 7), (4.6, 8.5)):
            box("Camarote", (sx * 9.4, ty, tz), (2.0, 12, 0.35), M['wall_th'])
            box("CamaroteFrente", (sx * 8.45, ty, tz + 0.55), (0.18, 12, 1.1), M['gold'])
        for cy in (2.5, 7, 11.5, 16):
            cyl("Coluna", (sx * 9.6, cy, 3.4), 0.34, 6.8, M['wall_th'], verts=24)
            torus("ColunaCapitel", (sx * 9.6, cy, 6.55), 0.40, 0.09, M['gold'])
            sphere("Arandela", (sx * 9.15, cy, 3.6), 0.09, M['lamp_warm'])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 20.6, 4.6), rotation=(math.pi / 2, 0, 0))
    curtain = bpy.context.object; curtain.name = "Cortina"; curtain.dimensions = (15, 9.2, 0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    sub = curtain.modifiers.new("sub", 'SUBSURF'); sub.levels = 5
    bpy.context.view_layer.objects.active = curtain
    bpy.ops.object.modifier_apply(modifier="sub")
    for v in curtain.data.vertices:
        v.co.z += math.sin(v.co.x * 3.4) * 0.34 + math.sin(v.co.x * 9.0) * 0.07
    link(curtain, M['velvet'])
    box("BandoCortina", (0, 20.4, 9.0), (15.5, 0.5, 1.5), M['velvet'], bevel=0.25)
    for sx in (-1, 1):
        cyl("ColunaProscenio", (sx * 7.6, 19.8, 4.4), 0.45, 8.8, M['gold'], verts=28)
    box("VigaProscenio", (0, 19.8, 9.1), (16.5, 0.7, 1.1), M['wall_th'])
    box("Teto", (0, 9, 10.2), (22, 27, 0.5), M['wall_th'])
    tube("Trelica", (-6, 6.5, 8.6), (6, 6.5, 8.6), 0.05, M['steel'])
    for lx in (-4.5, -2.2, 0, 2.2, 4.5):
        cyl("Refletor", (lx, 6.5, 8.35), 0.14, 0.34, M['black'], rot=(0.9, 0, 0), verts=20)
        sphere("LenteRefletor", (lx, 6.32, 8.22), 0.11, M['lamp_warm'])
    nevoa(0.009)
    mundo((0.008, 0.012, 0.03), 0.22)
    luz("KeyQuente", 'AREA', (-1.4, -2.2, 4.4), 560, (1, 0.76, 0.52), target=(0.1, 0.2, 0.6), size=(4.2, 2.6))
    luz("FillFrio", 'AREA', (2.6, -2.8, 1.7), 80, (0.72, 0.84, 1.0), target=(0.1, 0.1, 0.7), size=(3.0, 1.8))
    luz("TopoKit", 'SPOT', (0, 2.4, 6.5), 1650, (1, 0.80, 0.56), target=(0.1, 0, 0.6), angle=0.60)
    luz("RimAzulL", 'SPOT', (-6.5, 5.5, 4.2), 2050, (0.38, 0.55, 1.0), target=(0, 0, 0.8), angle=0.7)
    luz("RimAzulR", 'SPOT', (6.5, 5.5, 4.2), 2050, (0.38, 0.55, 1.0), target=(0, 0, 0.8), angle=0.7)
    for i, lx in enumerate((-4.5, -2.2, 0, 2.2, 4.5)):
        luz(f"SpotSala{i}", 'SPOT', (lx, 6.5, 8.4), 3600, (1, 0.84, 0.62),
            target=(lx * 0.35, -0.5, 0.4), angle=0.34)
    luz("CortinaLuz", 'AREA', (0, 15.5, 6.5), 820, (1, 0.66, 0.46), target=(0, 20.6, 4.2), size=(9, 4))
    luz("PlateiaFraca", 'POINT', (0, 11, 7.5), 120, (1, 0.66, 0.4))
    return 0.05

SALAS = {
    'seco': sala_seco,
    'garagem': sala_garagem,
    'estudio-pequeno': sala_estudio_pequeno,
    'estudio-principal': sala_estudio_principal,
    'clube': sala_clube,
    'igreja': sala_igreja,
    'estadio': sala_estadio,
    'sala-grande': sala_grande,
}
SETE_SALAS = ['seco', 'garagem', 'estudio-pequeno', 'estudio-principal', 'clube', 'igreja', 'estadio']

def montar(nome, com_kit=True):
    reset()
    exposure = SALAS[nome]()
    _sb = {'seco': (2.6, 1.4), 'garagem': (2.2, 1.2), 'estudio-pequeno': (3.2, 1.6),
           'estudio-principal': (4.2, 2.0), 'clube': (3.0, 1.8), 'igreja': (3.4, 2.2),
           'estadio': (3.6, 2.4), 'sala-grande': (3.4, 1.9)}[nome]
    softboxes_kit(quente=_sb[0], frio=_sb[1])
    if com_kit:
        kit_studio()
    camera()
    return exposure

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    def opt(name, default):
        return argv[argv.index(name) + 1] if name in argv else default
    sala = opt("--sala", "todas")
    samples = int(opt("--samples", "44"))
    w, h = (int(x) for x in opt("--res", "960x540").lower().split("x"))
    outdir = os.path.expanduser(opt("--outdir", "~/workspace/opendrums/blender/salas"))
    nomes = SETE_SALAS if sala == "todas" else [sala]
    for nome in nomes:
        exposure = montar(nome)
        renderizar(os.path.join(outdir, f"preview-sala-{nome}.png"), samples, (w, h), exposure, opt("--engine", "cycles"))

if __name__ == "__main__":
    main()
