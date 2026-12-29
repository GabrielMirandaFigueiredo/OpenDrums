# OpenDrums — pratos + luz v2 (Gabriel 28/12 23:02: focar iluminacao dos
# kits e visual dos pratos antes de subir ao GitHub).
# Otto (geometria) + Luzia (material/luz) + Vera (controles/posicoes).
# Modulo compartilhado por cena_kits.py, cena_sala_grande_v2.py e cena_salas.py
# para o prato ser o MESMO objeto visual em kit, sala e percussao.
import bpy, math

# Variantes de bronze por carater do kit. Valores em linear, propositalmente
# menos saturados que o v1 (0.72,0.45,0.13 / bump 0.55), que lia "folha de
# ouro". Prato real B20: dourado quente, cupula mais polida, arco com sulcos
# de torno e martelamento raso e irregular, borda fina com brilho de fio.
VARIANTES = {
    # nome: (base, patina, rough_cupula, rough_arco, martelo_bump)
    "polido":      ((0.46, 0.28, 0.09), (0.62, 0.42, 0.16), 0.18, 0.33, 0.10),
    "tradicional": ((0.46, 0.285, 0.095), (0.60, 0.40, 0.16), 0.22, 0.38, 0.16),
    "escuro":      ((0.34, 0.205, 0.070), (0.47, 0.31, 0.12), 0.30, 0.46, 0.20),
    "gasto":       ((0.38, 0.24, 0.095),  (0.30, 0.20, 0.10), 0.38, 0.54, 0.24),
}

def bronze_prato(name, variante="polido"):
    """Bronze B20 procedural: sulcos concentricos de torno (bump + roughness),
    martelamento raso em duas escalas, patina suave. Coordenadas de objeto:
    o prato nasce centrado na origem, entao o raio XY da os aneis."""
    base, patina, rough_bell, rough_bow, hammer = VARIANTES.get(variante, VARIANTES["polido"])
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = 1.0
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.45
    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex.outputs["Object"], sep.inputs["Vector"])
    # raio = sqrt(x^2+y^2)
    def mathnode(op, a=None, b=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        if a is not None:
            if hasattr(a, "name") or hasattr(a, "links"): nt.links.new(a, n.inputs[0])
            else: n.inputs[0].default_value = a
        if b is not None:
            if hasattr(b, "links"): nt.links.new(b, n.inputs[1])
            else: n.inputs[1].default_value = b
        return n.outputs[0]
    x2 = mathnode('MULTIPLY', sep.outputs["X"], sep.outputs["X"])
    y2 = mathnode('MULTIPLY', sep.outputs["Y"], sep.outputs["Y"])
    raio = mathnode('SQRT', mathnode('ADD', x2, y2))
    # sulcos de torno: seno do raio, espacamento ~2.6 mm, amplitude pequena
    sulco = mathnode('SINE', mathnode('MULTIPLY', raio, 2 * math.pi / 0.0026))
    # mascara: sulcos so no arco (fora da cupula, antes da borda)
    masc = nt.nodes.new("ShaderNodeMapRange")
    masc.inputs["From Min"].default_value = 0.045
    masc.inputs["From Max"].default_value = 0.085
    masc.inputs["To Min"].default_value = 0.0
    masc.inputs["To Max"].default_value = 1.0
    masc.clamp = True
    nt.links.new(raio, masc.inputs["Value"])
    sulco_m = mathnode('MULTIPLY', sulco, masc.outputs["Result"])
    # martelamento: ruido de escala media (marcas de ~2-4 cm), raso
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 26
    noise.inputs["Detail"].default_value = 4
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    noise2 = nt.nodes.new("ShaderNodeTexNoise")
    noise2.inputs["Scale"].default_value = 90
    noise2.inputs["Detail"].default_value = 3
    nt.links.new(tex.outputs["Object"], noise2.inputs["Vector"])
    # altura = martelo (dominante, raso) + sulco fino
    altura = mathnode('ADD',
                      mathnode('MULTIPLY', noise.outputs["Fac"], hammer),
                      mathnode('MULTIPLY', sulco_m, 0.055))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(altura, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    # cor: base -> patina pelo ruido fino, variacao contida
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*base, 1)
    ramp.color_ramp.elements[1].color = (*patina, 1)
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[1].position = 0.78
    nt.links.new(noise2.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    # roughness: cupula polida -> arco; sulco e martelo modulam de leve
    rough_ramp = nt.nodes.new("ShaderNodeMapRange")
    rough_ramp.inputs["From Min"].default_value = 0.03
    rough_ramp.inputs["From Max"].default_value = 0.11
    rough_ramp.inputs["To Min"].default_value = rough_bell
    rough_ramp.inputs["To Max"].default_value = rough_bow
    rough_ramp.clamp = True
    nt.links.new(raio, rough_ramp.inputs["Value"])
    rough = mathnode('ADD', rough_ramp.outputs["Result"],
                     mathnode('MULTIPLY', noise.outputs["Fac"], 0.07))
    nt.links.new(rough, bsdf.inputs["Roughness"])
    return m

def perfil_prato(diameter, tipo="crash"):
    """Perfil (raio_rel, z_m) com cupula definida, ombro, arco e borda.
    China: flange virada para cima. Hi-hat: cupula menor, arco mais plano."""
    s = diameter / 0.45
    if tipo == "china":
        pts = [(0.0, 0.026), (0.10, 0.025), (0.20, 0.019), (0.30, 0.011),
               (0.45, 0.004), (0.62, 0.0), (0.78, -0.003), (0.88, 0.002),
               (0.95, 0.012), (1.0, 0.026)]
    elif tipo == "hihat":
        pts = [(0.0, 0.020), (0.10, 0.019), (0.20, 0.014), (0.30, 0.008),
               (0.48, 0.003), (0.70, 0.0), (0.88, -0.003), (1.0, -0.007)]
    elif tipo == "ride":
        pts = [(0.0, 0.034), (0.09, 0.033), (0.17, 0.027), (0.25, 0.018),
               (0.38, 0.010), (0.55, 0.004), (0.75, -0.001), (0.90, -0.006),
               (1.0, -0.013)]
    elif tipo == "splash":
        pts = [(0.0, 0.022), (0.12, 0.020), (0.24, 0.013), (0.42, 0.005),
               (0.68, 0.0), (0.88, -0.004), (1.0, -0.009)]
    else:  # crash
        pts = [(0.0, 0.030), (0.09, 0.029), (0.17, 0.023), (0.26, 0.015),
               (0.42, 0.007), (0.62, 0.001), (0.80, -0.003), (0.92, -0.008),
               (1.0, -0.015)]
    return [(pr, pz * s) for pr, pz in pts]

def tipo_do_nome(name):
    n = name.lower()
    if "china" in n: return "china"
    if "chimbal" in n or "hihat" in n or "hat" in n: return "hihat"
    if "ride" in n: return "ride"
    if "splash" in n: return "splash"
    return "crash"

def malha_prato(name, diameter, tipo=None, seg=128):
    """Malha do prato com martelamento geometrico raso e deterministico
    (amplitude < 0.5 mm, so no arco) para o brilho quebrar como metal real
    sem virar casca de laranja."""
    tipo = tipo or tipo_do_nome(name)
    prof = perfil_prato(diameter, tipo)
    R = diameter / 2
    verts, faces = [], []
    seed = sum(ord(c) for c in name) * 0.37
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for pr, pz in prof:
            dent = 0.0
            if 0.30 < pr < 0.92:
                masc = math.sin((pr - 0.30) / 0.62 * math.pi)
                dent = 0.00042 * masc * (
                    math.sin(a * 7 + pr * 21 + seed) * 0.6 +
                    math.sin(a * 13 - pr * 34 + seed * 2.1) * 0.4)
            verts.append((math.cos(a) * pr * R, math.sin(a) * pr * R, pz + dent))
    n = len(prof)
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1):
            faces.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    return me

def aplicar_prato(obj, material):
    sol = obj.modifiers.new("sol", 'SOLIDIFY'); sol.thickness = 0.0013
    sol.offset = -0.5
    bev = obj.modifiers.new("borda", 'BEVEL'); bev.width = 0.0006; bev.segments = 2
    obj.data.materials.append(material)
    for p in obj.data.polygons: p.use_smooth = True
    return obj

def softbox(name, loc, size, color, strength, target=(0.05, 0.0, 0.65)):
    """Cartao emissivo invisivel para a camera: existe so no reflexo.
    E o que da a faixa especular alongada de estudio em casco laqueado,
    cromo e prato — luz pontual sozinha vira pontinho estourado."""
    from mathutils import Vector
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.object; o.name = name
    o.dimensions = (size[0], size[1], 0)
    d = Vector(target) - Vector(loc)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    m = bpy.data.materials.new(name + "Mat"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    o.data.materials.append(m)
    o.visible_camera = False
    o.visible_shadow = False
    o.visible_diffuse = False
    o.visible_volume_scatter = False
    return o

def softboxes_kit(prefixo="Softbox", quente=3.4, frio=1.9):
    """Rig de reflexo do kit: softbox grande acima/frente (faixa nos cascos
    e pratos), tiras laterais (fio de luz em cromo/borda de prato) e cartao
    baixo frontal (preenche pele do bumbo sem achatar)."""
    softbox(prefixo + "Topo", (0.1, -0.9, 4.4), (4.6, 1.7), (1.0, 0.82, 0.62), quente)
    softbox(prefixo + "Esq", (-3.4, -0.6, 2.0), (0.55, 2.6), (0.75, 0.85, 1.0), frio,
            target=(-0.3, 0.0, 0.8))
    softbox(prefixo + "Dir", (3.6, -0.4, 2.1), (0.55, 2.6), (1.0, 0.85, 0.66), frio,
            target=(0.4, 0.0, 0.8))
    softbox(prefixo + "Frente", (0.0, -3.4, 1.15), (3.2, 0.8), (1.0, 0.88, 0.74),
            quente * 0.34, target=(0.05, 0.0, 0.55))
