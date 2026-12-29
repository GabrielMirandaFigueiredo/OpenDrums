"""Mixer SSL v2 - correcoes Gabriel 28/12/2026 04:12.
Materiais procedurais no padrao Mr. M (ruido em camadas: tom, grao, desgaste,
bump), knobs/painel conforme referencia SSL 9000 real, imperfeicoes de mesa
usada (arranhoes, oxidacao de beirada, plastico gasto) com variacao por seed.
Uso: blender -b -P strip_ssl_v2.py -- [seed]
"""
import bpy, math, os, sys, random
from mathutils import Vector

SEED = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else 7
rng = random.Random(SEED)
OUT = os.path.expanduser("~/workspace/opendrums/mixer/sprites-v2")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 28
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.06
scene.cycles.adaptive_min_samples = 16
scene.cycles.max_bounces = 6
scene.cycles.use_denoising = False
scene.render.film_transparent = True
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.011, 0.010, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.35

def srgb(h):
    h = h.lstrip('#'); out = []
    for i in (0, 2, 4):
        c = int(h[i:i+2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out) + (1.0,)

def node(nt, typ, **kw):
    n = nt.nodes.new(typ)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
    return n

def worn_mat(name, base_hex, metallic=0.0, rough=0.5, wear=0.5,
             scratch=0.0, oxidize=0.0, coat=0.0, seed_off=0.0):
    """Material com tom irregular, desgaste de beirada (pointiness),
    arranhoes finos (ruido esticado) e oxidacao em manchas."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; L = nt.links
    bsdf = nt.nodes["Principled BSDF"]
    tc = node(nt, "ShaderNodeTexCoord")
    # tom irregular em manchas grandes
    mp = node(nt, "ShaderNodeMapping")
    mp.inputs["Location"].default_value = (seed_off, seed_off * 1.7, 0)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    tone = node(nt, "ShaderNodeTexNoise", Scale=2.2, Detail=4.0, Roughness=0.7)
    L.new(mp.outputs["Vector"], tone.inputs["Vector"])
    ramp = node(nt, "ShaderNodeValToRGB")
    base = srgb(base_hex)
    dark = tuple(c * 0.78 for c in base[:3]) + (1,)
    lite = tuple(min(1, c * 1.18) for c in base[:3]) + (1,)
    ramp.color_ramp.elements[0].position = 0.25; ramp.color_ramp.elements[0].color = dark
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = lite
    L.new(tone.outputs["Fac"], ramp.inputs["Fac"])
    col = ramp.outputs["Color"]
    if oxidize > 0:
        geo = node(nt, "ShaderNodeNewGeometry")
        ox_noise = node(nt, "ShaderNodeTexNoise", Scale=5.0, Detail=5.0, Roughness=0.8)
        L.new(mp.outputs["Vector"], ox_noise.inputs["Vector"])
        mul = node(nt, "ShaderNodeMath"); mul.operation = 'MULTIPLY'
        L.new(geo.outputs["Pointiness"], mul.inputs[0])
        L.new(ox_noise.outputs["Fac"], mul.inputs[1])
        ramp2 = node(nt, "ShaderNodeValToRGB")
        ramp2.color_ramp.elements[0].position = 0.62; ramp2.color_ramp.elements[0].color = (0,0,0,1)
        ramp2.color_ramp.elements[1].position = 0.85
        ramp2.color_ramp.elements[1].color = (oxidize, oxidize, oxidize, 1)
        L.new(mul.outputs["Value"], ramp2.inputs["Fac"])
        mix = node(nt, "ShaderNodeMixRGB")
        mix.inputs["Color2"].default_value = srgb('#5A4030')  # marrom oxidado
        L.new(ramp2.outputs["Color"], mix.inputs["Fac"])
        L.new(col, mix.inputs["Color1"]); col = mix.outputs["Color"]
    if scratch > 0:
        mp2 = node(nt, "ShaderNodeMapping")
        mp2.inputs["Scale"].default_value = (90.0, 2.0, 1.0)  # estica: riscos verticais finos
        mp2.inputs["Location"].default_value = (seed_off * 3.1, 0, 0)
        L.new(tc.outputs["Object"], mp2.inputs["Vector"])
        scr = node(nt, "ShaderNodeTexNoise", Scale=3.0, Detail=1.0, Roughness=0.9)
        L.new(mp2.outputs["Vector"], scr.inputs["Vector"])
        ramp3 = node(nt, "ShaderNodeValToRGB")
        ramp3.color_ramp.elements[0].position = 0.86; ramp3.color_ramp.elements[0].color = (0,0,0,1)
        ramp3.color_ramp.elements[1].position = 0.93
        ramp3.color_ramp.elements[1].color = (scratch, scratch, scratch, 1)
        L.new(scr.outputs["Fac"], ramp3.inputs["Fac"])
        mix = node(nt, "ShaderNodeMixRGB")
        mix.inputs["Color2"].default_value = srgb('#B8B2A6')  # metal exposto no risco
        L.new(ramp3.outputs["Color"], mix.inputs["Fac"])
        L.new(col, mix.inputs["Color1"]); col = mix.outputs["Color"]
    L.new(col, bsdf.inputs["Base Color"])
    # roughness irregular + desgaste (beirada mais lisa/brilhante pelo uso)
    rnoise = node(nt, "ShaderNodeTexNoise", Scale=6.0, Detail=4.0, Roughness=0.75)
    L.new(mp.outputs["Vector"], rnoise.inputs["Vector"])
    rramp = node(nt, "ShaderNodeValToRGB")
    rramp.color_ramp.elements[0].color = (max(0.05, rough - 0.22),) * 3 + (1,)
    rramp.color_ramp.elements[1].color = (min(0.95, rough + 0.22),) * 3 + (1,)
    L.new(rnoise.outputs["Fac"], rramp.inputs["Fac"])
    L.new(rramp.outputs["Color"], bsdf.inputs["Roughness"])
    # micro bump de grao
    grain = node(nt, "ShaderNodeTexNoise", Scale=55.0, Detail=3.0, Roughness=0.8)
    L.new(mp.outputs["Vector"], grain.inputs["Vector"])
    bump = node(nt, "ShaderNodeBump", Strength=0.25, Distance=0.004)
    L.new(grain.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = metallic
    if coat and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.35
    return m

def simple(name, hexcol, metallic=0.0, rough=0.45, emission=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(hexcol)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if emission:
        b.inputs["Emission Color"].default_value = srgb(emission)
        b.inputs["Emission Strength"].default_value = estr
    return m

# Painel SSL real: cinza quente acastanhado, textura fina, usado
FACE   = worn_mat("faceplate", '#6E675E', metallic=0.55, rough=0.52,
                  scratch=0.55, oxidize=0.7, seed_off=SEED * 0.37)
FACE_D = worn_mat("face_dark", '#4A453F', metallic=0.5, rough=0.55,
                  scratch=0.4, oxidize=0.6, seed_off=SEED * 0.53)
# Corpo dos knobs SSL: cinza-bege alto, plastico gasto
KNOB_B = worn_mat("knob_body", '#8A8378', metallic=0.05, rough=0.42,
                  scratch=0.25, oxidize=0.35, coat=0.25, seed_off=SEED * 0.71)
BEIGE  = worn_mat("beige_btn", '#C9B992', metallic=0.0, rough=0.5,
                  scratch=0.2, oxidize=0.3, coat=0.2, seed_off=SEED * 0.91)
CHROME = worn_mat("chrome", '#A9ADB2', metallic=1.0, rough=0.3,
                  scratch=0.5, oxidize=0.5, seed_off=SEED * 1.13)
BLACK  = worn_mat("black", '#232120', metallic=0.1, rough=0.5, scratch=0.3, seed_off=SEED * 1.31)
INK    = simple("ink", '#E8E2D4', rough=0.6)       # silkscreen claro sobre painel
INK_D  = simple("ink_dark", '#2A2723', rough=0.6)
WHITE  = simple("white", '#F2EEE2', rough=0.45)
def cap_mat(name, hexcol, off):
    return worn_mat(name, hexcol, metallic=0.0, rough=0.38,
                    scratch=0.35, oxidize=0.25, coat=0.35, seed_off=off)
RED    = cap_mat("cap_red",   '#C8402A', SEED * 1.7)
GREEN  = cap_mat("cap_green", '#3E7A4A', SEED * 1.9)
BLUE   = cap_mat("cap_blue",  '#3A6EA8', SEED * 2.1)
BROWN  = cap_mat("cap_brown", '#6E4A2E', SEED * 2.3)
LBLUE  = cap_mat("cap_lblue", '#6E9CC4', SEED * 2.5)
ORANGE = cap_mat("cap_orange",'#C4742E', SEED * 2.7)
GREY_C = cap_mat("cap_grey",  '#55504A', SEED * 2.9)
LED_R  = simple("led_r", '#400A06', rough=0.3, emission='#FF2010', estr=3.0)
LED_G  = simple("led_g", '#06300C', rough=0.3, emission='#20E050', estr=2.5)
LED_Y  = simple("led_y", '#403008', rough=0.3, emission='#FFC020', estr=2.5)
LED_OFF= simple("led_off", '#1E201C', rough=0.35)

def box(name, loc, scale, material, bevel=0.004):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        mod = o.modifiers.new("bev", "BEVEL"); mod.width = bevel; mod.segments = 3
    o.data.materials.append(material)
    return o

def cyl(name, loc, radius, depth, material, verts=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc)
    o = bpy.context.active_object; o.name = name
    o.data.materials.append(material)
    for p in o.data.polygons: p.use_smooth = abs(p.normal.z) < 0.5
    bev = o.modifiers.new("bev", "BEVEL"); bev.width = 0.006; bev.segments = 2
    bev.limit_method = 'ANGLE'
    return o

def text(name, body, loc, size, material=INK, align='CENTER'):
    bpy.ops.object.text_add(location=loc)
    o = bpy.context.active_object; o.name = name
    o.data.body = body; o.data.size = size; o.data.align_x = align; o.data.align_y = 'CENTER'
    o.data.extrude = 0.0005
    o.data.materials.append(material)
    return o

W, H = 0.96, 9.6
box("faceplate", (0, 0, -0.03), (W/2, H/2, 0.03), FACE, 0.012)

def divider(y):
    box("div", (0, y, 0.0015), (W/2 - 0.04, 0.005, 0.0012), INK, 0)

def ticks(x, y, r, n=11, arc=270):
    for i in range(n):
        a = math.radians(-arc/2 + i * arc / (n - 1))
        tx, ty = x + math.sin(a) * r, y + math.cos(a) * r
        big = i in (0, n // 2, n - 1)
        t = box("tick", (tx, ty, 0.0015), (0.0045, 0.028 if big else 0.018, 0.0012), INK, 0)
        t.rotation_euler[2] = -a

def knob(name, x, y, r, cap, angle=None, depth=0.20):
    """Knob SSL: corpo alto cinza-bege, disco colorido no topo, linha branca."""
    if angle is None: angle = rng.uniform(-2.2, 2.2)
    cyl(name + "_body", (x, y, depth/2), r, depth, KNOB_B)
    cyl(name + "_cap", (x, y, depth + 0.011), r * 0.96, 0.022, cap)
    ix, iy = x + math.sin(angle) * r * 0.52, y + math.cos(angle) * r * 0.52
    ind = box(name + "_ind", (ix, iy, depth + 0.024), (0.010, r * 0.46, 0.002), WHITE, 0)
    ind.rotation_euler[2] = -angle
    ticks(x, y, r + 0.045)

def concentric(name, x, y, cap):
    """EQ SSL: anel externo Hz baixo, centro alto com disco colorido (dB)."""
    a_out, a_in = rng.uniform(-2.0, 2.0), rng.uniform(-2.0, 2.0)
    cyl(name + "_ring", (x, y, 0.05), 0.205, 0.10, KNOB_B)
    ix, iy = x + math.sin(a_out) * 0.16, y + math.cos(a_out) * 0.16
    ind = box(name + "_rind", (ix, iy, 0.102), (0.010, 0.045, 0.002), WHITE, 0)
    ind.rotation_euler[2] = -a_out
    cyl(name + "_center", (x, y, 0.11), 0.13, 0.22, KNOB_B)
    cyl(name + "_cap", (x, y, 0.231), 0.124, 0.022, cap)
    ix, iy = x + math.sin(a_in) * 0.065, y + math.cos(a_in) * 0.065
    ind = box(name + "_cind", (ix, iy, 0.244), (0.010, 0.058, 0.002), WHITE, 0)
    ind.rotation_euler[2] = -a_in
    ticks(x, y, 0.245)

def button(name, x, y, w=0.30, h=0.16, led=None, label=None):
    box(name, (x, y, 0.04), (w/2, h/2, 0.04), BEIGE, 0.014)
    if led is not None:
        cyl(name + "_led", (x - w/2 + 0.055, y + h/2 - 0.045, 0.082), 0.019, 0.008, led, 24)
    if label:
        text(name + "_lbl", label, (x + (0.03 if led is not None else 0), y - 0.005, 0.082), 0.078, INK_D)

def screw(x, y):
    cyl("screw", (x, y, 0.014), 0.036, 0.028, CHROME, 32)
    s = box("screw_slot", (x, y, 0.029), (0.027, 0.006, 0.002), INK_D, 0)
    s.rotation_euler[2] = rng.uniform(0, math.pi)

for sx in (-0.40, 0.40):
    screw(sx, 4.66); screw(sx, -4.66)

# --- Medidores
text("t_meter", "LEVEL    GR", (0, 4.52, 0.003), 0.082)
for col, (x, lit) in enumerate([(-0.18, 9), (0.18, 4)]):
    box("meter_bg", (x, 4.14, 0.004), (0.11, 0.30, 0.004), BLACK, 0.01)
    for i in range(12):
        yy = 3.88 + i * 0.047
        m = LED_OFF if i >= lit else (LED_R if i > 9 else LED_Y if i > 7 else LED_G)
        if col == 1 and i < lit: m = LED_Y
        box("led", (x, yy, 0.010), (0.085, 0.016, 0.003), m, 0.002)
divider(3.74)

# --- TRIM (secao propria, sem titulo Dynamics aqui)
text("t_trim_t", "TRIM", (0, 3.62, 0.003), 0.085)
knob("trim", 0, 3.34, 0.135, GREY_C, depth=0.18)
divider(3.08)

# --- DYNAMICS (titulo sobre a propria secao)
text("t_dyn", "DYNAMICS", (0, 2.96, 0.003), 0.09)
dyn = [("THR", -0.23, 2.64), ("RATIO", 0.23, 2.64), ("MKUP", -0.23, 2.10), ("REL", 0.23, 2.10)]
for lbl, x, y in dyn:
    knob("dyn_" + lbl, x, y, 0.145, GREY_C, depth=0.19)
    text("t_" + lbl, lbl, (x, y - 0.235, 0.003), 0.078)
button("dyn_on", -0.23, 1.68, led=LED_G, label="ON")
button("dyn_fast", 0.23, 1.68, label="FAST")
divider(1.52)

# --- EQ (so "EQ")
text("t_eq", "EQ", (0, 1.40, 0.003), 0.10)
bands = [("HF", RED, 1.02, True), ("HMF", GREEN, 0.34, False),
         ("LMF", BLUE, -0.34, False), ("LF", BROWN, -1.02, True)]
for lbl, cm, y, bell in bands:
    concentric("eq_" + lbl, -0.14, y, cm)
    text("t_" + lbl, lbl, (-0.375, y + 0.21, 0.003), 0.072)
    if bell:
        button("bell_" + lbl, 0.31, y, w=0.25, h=0.15, label="BELL")
    else:
        knob("q_" + lbl, 0.31, y, 0.10, cm, depth=0.17)
        text("t_q" + lbl, "Q", (0.31, y - 0.17, 0.003), 0.078)
button("eq_on", 0.31, -1.40, w=0.25, h=0.15, led=LED_G, label="ON")
divider(-1.58)

# --- SENDS (secao separada do pan): REV e COMP
text("t_sends", "SENDS", (0, -1.70, 0.003), 0.09)
knob("send_rev", -0.23, -2.00, 0.13, LBLUE, depth=0.18)
knob("send_comp", 0.23, -2.00, 0.13, ORANGE, depth=0.18)
text("t_rev", "REV", (-0.23, -2.22, 0.003), 0.08)
text("t_comp", "COMP", (0.23, -2.22, 0.003), 0.08)
divider(-2.36)

# --- PAN (secao propria) + fase
text("t_pan_t", "PAN", (-0.14, -2.48, 0.003), 0.09)
knob("pan", -0.14, -2.78, 0.14, GREY_C, angle=rng.uniform(-0.4, 0.4), depth=0.19)
button("phase", 0.28, -2.78, w=0.24, h=0.15, label="Ø")
text("t_phase", "PHASE", (0.28, -2.98, 0.003), 0.07)
divider(-3.12)

# --- MUTE / SOLO
button("mute", -0.23, -3.30, w=0.38, h=0.18, led=LED_OFF, label="MUTE")
button("solo", 0.23, -3.30, w=0.38, h=0.18, led=LED_Y, label="SOLO")
# Roteamento para o bus master, rotulo obvio
box("route", (0, -3.56, 0.028), (0.36, 0.08, 0.028), FACE_D, 0.012)
text("t_route", "MASTER", (0, -3.56, 0.058), 0.088, WHITE)

# --- Fader LONGO
F_TOP, F_BOT = -3.78, -5.28 + 0.85  # slot de 1.50 de comprimento util
box("fader_slot", (0, (F_TOP + F_BOT) / 2, 0.004), (0.016, (F_TOP - F_BOT) / 2, 0.004), BLACK, 0.006)
for i, db in enumerate(["+6", "0", "-5", "-10", "-20", "-40", "-inf"]):
    yy = F_TOP - i * (F_TOP - F_BOT) / 6
    box("f_tick", (-0.09, yy, 0.002), (0.032, 0.004, 0.0012), INK, 0)
    box("f_tick", (0.09, yy, 0.002), (0.032, 0.004, 0.0012), INK, 0)
    text("t_db" + db, db, (-0.23, yy, 0.003), 0.068)
cap_y = F_TOP - 0.32 * (F_TOP - F_BOT)
box("fader_cap", (0, cap_y, 0.055), (0.175, 0.08, 0.055), BEIGE, 0.018)
box("fader_line", (0, cap_y, 0.112), (0.175, 0.009, 0.002), RED, 0)

# Area da fita crepe fica livre no rodape (composta em 2D com nome a caneta)

# --- Iluminacao de estudio: key quente suave, fill fria baixa, rim
def area(name, loc, energy, color, size=5):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.color = color
    d.shape = 'RECTANGLE'; d.size = size; d.size_y = size * 2.2
    o = bpy.data.objects.new(name, d); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area("key", (-4.5, 3.0, 7), 900, (1.0, 0.86, 0.68), 6)
area("fill", (4.5, -2.0, 6), 260, (0.72, 0.82, 1.0), 6)
area("rim", (0.5, 6.5, 3.5), 650, (1.0, 0.92, 0.78), 4)

cam_d = bpy.data.cameras.new("cam"); cam_d.type = 'ORTHO'; cam_d.ortho_scale = 9.9
cam = bpy.data.objects.new("cam", cam_d); scene.collection.objects.link(cam)
cam.location = (0, 0, 12); scene.camera = cam

def render(path, rx, ry, ortho=None, camloc=None):
    if ortho: cam_d.ortho_scale = ortho
    if camloc: cam.location = camloc
    scene.render.resolution_x = rx; scene.render.resolution_y = ry
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDER", path)

render(os.path.join(OUT, f"strip-v2-seed{SEED}.png"), 240, 2475, ortho=9.9, camloc=(0, 0, 12))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "strip-ssl-v2.blend"))
print("DONE seed", SEED)
