import bpy, math, os
from mathutils import Vector

OUT = os.path.expanduser("~/workspace/opendrums/mixer/sprites")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 20
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.15
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = False
scene.render.film_transparent = True
scene.view_settings.view_transform = 'Standard'
world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.05,0.05,0.06,1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.6

def mat(name, color, metallic=0.0, rough=0.4, emission=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color,1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if emission:
        try:
            b.inputs["Emission Color"].default_value = (*emission,1)
            b.inputs["Emission Strength"].default_value = estr
        except Exception: pass
    return m

FACE   = mat("faceplate", (0.14,0.17,0.21), 0.85, 0.38)   # cinza azulado
FACE_D = mat("face_dark", (0.30,0.33,0.38), 0.85, 0.45)
CHROME = mat("chrome", (0.8,0.82,0.85), 1.0, 0.18)
BLACK  = mat("black", (0.03,0.03,0.035), 0.2, 0.45)
DARK   = mat("darkgrey", (0.10,0.10,0.11), 0.3, 0.4)
BEIGE  = mat("beige", (0.82,0.76,0.62), 0.0, 0.5)
WHITE  = mat("white", (0.95,0.95,0.93), 0.0, 0.4)
INK    = mat("ink", (0.05,0.06,0.08), 0.0, 0.6)
RED    = mat("red", (0.65,0.05,0.04), 0.1, 0.35)
GREEN  = mat("green", (0.05,0.45,0.18), 0.1, 0.35)
BLUE   = mat("blue", (0.05,0.20,0.65), 0.1, 0.35)
BROWN  = mat("brown", (0.35,0.18,0.08), 0.1, 0.35)
LBLUE  = mat("lblue", (0.35,0.60,0.85), 0.1, 0.35)
ORANGE = mat("orange", (0.85,0.42,0.08), 0.1, 0.35)
LED_R  = mat("led_r", (0.4,0.02,0.02), 0, 0.3, (1,0.05,0.02), 3.0)
LED_G  = mat("led_g", (0.02,0.3,0.05), 0, 0.3, (0.1,1,0.25), 2.5)
LED_Y  = mat("led_y", (0.4,0.3,0.02), 0, 0.3, (1,0.8,0.1), 2.5)
LED_OFF= mat("led_off", (0.08,0.10,0.08), 0, 0.3)

def box(name, loc, scale, material, bevel=0.004):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        mod = o.modifiers.new("bev","BEVEL"); mod.width = bevel; mod.segments = 2
    o.data.materials.append(material)
    return o

def cyl(name, loc, radius, depth, material, rot=(0,0,0), verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    o.data.materials.append(material)
    for p in o.data.polygons: p.use_smooth = abs(p.normal.z) < 0.5
    return o

def text(name, body, loc, size, material=INK, align='CENTER'):
    bpy.ops.object.text_add(location=loc, rotation=(0,0,0))
    o = bpy.context.active_object; o.name = name
    o.data.body = body; o.data.size = size; o.data.align_x = align; o.data.align_y = 'CENTER'
    o.data.extrude = 0.0006
    o.data.materials.append(material)
    return o

# Strip: largura 0.96, altura 8.8 (proporcao 96x880), frente em z=0
W, H = 0.96, 8.8
box("faceplate", (0,0,-0.03), (W/2, H/2, 0.03), FACE, 0.01)
# linhas divisorias silkscreen
def divider(y):
    box("div", (0,y,0.001), (W/2-0.05, 0.006, 0.001), INK, 0)

def knob(name, x, y, r, cap_mat, angle=0.6, depth=0.11):
    cyl(name+"_body", (x,y,depth/2), r, depth, DARK)
    cyl(name+"_cap", (x,y,depth+0.012), r*0.82, 0.024, cap_mat)
    # indicador branco
    ix = x + math.sin(angle)*r*0.55; iy = y + math.cos(angle)*r*0.55
    ind = box(name+"_ind", (ix,iy,depth+0.026), (0.008, r*0.30, 0.002), WHITE, 0)
    ind.rotation_euler[2] = -angle

def concentric(name, x, y, cap_mat, a_out=-0.7, a_in=0.5):
    cyl(name+"_ring", (x,y,0.045), 0.21, 0.09, DARK)          # anel Hz
    ix = x + math.sin(a_out)*0.165; iy = y + math.cos(a_out)*0.165
    ind = box(name+"_rind", (ix,iy,0.092), (0.009,0.045,0.002), WHITE, 0); ind.rotation_euler[2] = -a_out
    cyl(name+"_center", (x,y,0.085), 0.135, 0.17, BLACK)      # centro dB alto
    cyl(name+"_cap", (x,y,0.182), 0.115, 0.024, cap_mat)
    ix = x + math.sin(a_in)*0.07; iy = y + math.cos(a_in)*0.07
    ind = box(name+"_cind", (ix,iy,0.196), (0.008,0.038,0.002), WHITE, 0); ind.rotation_euler[2] = -a_in
    # escala de ticks
    for i in range(11):
        a = math.radians(-135 + i*27)
        tx = x + math.sin(a)*0.27; ty = y + math.cos(a)*0.27
        t = box(name+"_tick", (tx,ty,0.002), (0.004,0.02,0.001), INK, 0); t.rotation_euler[2] = -a

def button(name, x, y, w=0.30, h=0.15, led=None, label=None):
    box(name, (x,y,0.035), (w/2,h/2,0.035), BEIGE, 0.012)
    if led is not None:
        cyl(name+"_led", (x-w/2+0.05, y+h/2-0.04, 0.072), 0.018, 0.006, led)
    if label:
        text(name+"_lbl", label, (x, y, 0.073), 0.075)

def screw(x,y):
    cyl("screw", (x,y,0.012), 0.035, 0.024, CHROME)
    box("screw_slot", (x,y,0.026), (0.026,0.006,0.002), DARK, 0)

for sx in (-0.40,0.40):
    screw(sx, 4.28); screw(sx,-4.28)

# Medidores LED (nivel + GR)
text("t_meter","LEVEL   GR",(0,4.12,0.004),0.085)
for col,(x,lit) in enumerate([(-0.18,9),(0.18,4)]):
    box("meter_bg",(x,3.72,0.004),(0.11,0.30,0.004),BLACK,0.008)
    for i in range(12):
        yy = 3.46 + i*0.047
        m = LED_OFF if i>=lit else (LED_R if i>9 else LED_Y if i>7 else LED_G)
        if col==1 and i<lit: m = LED_Y
        box("led",(x,yy,0.010),(0.085,0.016,0.003),m,0.002)
divider(3.32)

# TRIM (pendente Gabriel)
knob("trim", -0.20, 3.02, 0.14, DARK, 0.2)
text("t_trim","TRIM",(-0.20,2.80,0.004),0.085)
text("t_dyn","DYNAMICS",(0.16,3.06,0.004),0.085)
divider(2.68)

# Dynamics 2x2
dyn = [("THR",-0.23,2.38,-0.9),("RATIO",0.23,2.38,0.4),("MKUP",-0.23,1.86,0.7),("REL",0.23,1.86,-0.3)]
for lbl,x,y,a in dyn:
    knob("dyn_"+lbl, x, y, 0.155, BLACK, a)
    text("t_"+lbl, lbl, (x,y-0.24,0.004), 0.08)
button("dyn_on", -0.23, 1.42, led=LED_G, label="ON")
button("dyn_fast", 0.23, 1.42, label="FAST")
divider(1.24)

# EQ 4 bandas concentricas
text("t_eq","EQUALISATION",(0,1.10,0.004),0.085)
bands = [("HF",RED,0.78,True),("HMF",GREEN,0.10,False),("LMF",BLUE,-0.58,False),("LF",BROWN,-1.26,True)]
for lbl,cm,y,bell in bands:
    concentric("eq_"+lbl, -0.13, y, cm)
    text("t_"+lbl, lbl, (-0.40,y+0.16,0.004), 0.09)
    if bell:
        button("bell_"+lbl, 0.30, y, w=0.26, h=0.14, label="BELL")
    else:
        knob("q_"+lbl, 0.30, y, 0.105, cm, -0.5, depth=0.09)
        text("t_q"+lbl,"Q",(0.30,y-0.18,0.004),0.08)
button("eq_on", 0.30, -1.62, w=0.26, h=0.14, led=LED_G, label="ON")
divider(-1.80)

# Sends + pan + fase
text("t_sends","SENDS",(-0.23,-1.94,0.004),0.08)
knob("send_rev", -0.36, -2.22, 0.125, LBLUE, 0.8, depth=0.09)
knob("send_par", -0.10, -2.22, 0.125, ORANGE, -0.6, depth=0.09)
text("t_rev","REV",(-0.36,-2.42,0.004),0.075); text("t_par","PAR",(-0.10,-2.42,0.004),0.075)
knob("pan", 0.24, -2.22, 0.14, DARK, 0.0, depth=0.10)
text("t_pan","PAN",(0.24,-2.44,0.004),0.08)
button("phase", 0.24, -1.94, w=0.24, h=0.13, label="Ø")
divider(-2.58)

# CUT / SOLO / saida
button("cut", -0.23, -2.76, w=0.38, h=0.17, led=LED_OFF, label="CUT")
button("solo", 0.23, -2.76, w=0.38, h=0.17, led=LED_Y, label="SOLO")
box("route",(0,-3.02,0.025),(0.34,0.075,0.025),FACE_D,0.01)
text("t_route","MST",(0,-3.02,0.052),0.09,WHITE)

# Fader
box("fader_slot",(0,-3.62,0.004),(0.018,0.42,0.004),BLACK,0.006)
for i,db in enumerate(["+6","0","-5","-10","-20","-40"]):
    yy = -3.24 - i*0.15
    box("f_tick",(-0.10,yy,0.002),(0.035,0.004,0.001),INK,0)
    box("f_tick",(0.10,yy,0.002),(0.035,0.004,0.001),INK,0)
    text("t_db"+db, db, (-0.22,yy,0.004), 0.07)
box("fader_cap",(0,-3.48,0.05),(0.17,0.075,0.05),BEIGE,0.015)
box("fader_line",(0,-3.48,0.102),(0.17,0.008,0.002),RED,0)

# Plaqueta
box("nameplate",(0,-4.14,0.012),(0.40,0.09,0.012),BLACK,0.008)
text("t_name","SNARE",(0,-4.14,0.026),0.11,WHITE)

# Luzes: key quente esquerda, fill fria direita, rim topo
def area(name, loc, energy, color, size=4):
    d = bpy.data.lights.new(name,'AREA'); d.energy=energy; d.color=color; d.shape='RECTANGLE'
    d.size=size; d.size_y=size*2
    o = bpy.data.objects.new(name,d); scene.collection.objects.link(o); o.location=loc
    o.rotation_euler = (Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area("key", (-3.5,2.5,6), 650, (1.0,0.88,0.72))
area("fill", (3.5,-1,5), 350, (0.75,0.85,1.0))
area("top", (0,5,4), 500, (1.0,0.95,0.85))

cam_d = bpy.data.cameras.new("cam"); cam_d.type='ORTHO'; cam_d.ortho_scale = 9.1
cam = bpy.data.objects.new("cam", cam_d); scene.collection.objects.link(cam)
cam.location = (0,0,10); scene.camera = cam

def render(path, rx, ry, ortho=None, camloc=None):
    if ortho: cam_d.ortho_scale = ortho
    if camloc: cam.location = camloc
    scene.render.resolution_x = rx; scene.render.resolution_y = ry
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDER", path)

render(os.path.join(OUT,"strip-completa.png"), 256, 2347, ortho=9.1, camloc=(0,0,10))

# Sprites individuais: isolar grupos por nome
all_objs = [o for o in scene.objects if o.type in ('MESH','FONT')]
def sprite(prefixes, fname, cx, cy, ortho, rx, ry):
    for o in all_objs:
        o.hide_render = not any(o.name.startswith(p) for p in prefixes)
    render(os.path.join(OUT,fname), rx, ry, ortho=ortho, camloc=(cx,cy,10))
    for o in all_objs: o.hide_render = False

sprite(["eq_HF"], "knob-eq-hf.png", -0.13, 0.78, 0.72, 288, 288)
sprite(["eq_HMF"], "knob-eq-hmf.png", -0.13, 0.10, 0.72, 288, 288)
sprite(["eq_LMF"], "knob-eq-lmf.png", -0.13, -0.58, 0.72, 288, 288)
sprite(["eq_LF"], "knob-eq-lf.png", -0.13, -1.26, 0.72, 288, 288)
sprite(["dyn_THR"], "knob-dynamics.png", -0.23, 2.38, 0.52, 208, 208)
sprite(["send_rev"], "knob-send-rev.png", -0.36, -2.22, 0.42, 168, 168)
sprite(["send_par"], "knob-send-par.png", -0.10, -2.22, 0.42, 168, 168)
sprite(["pan"], "knob-pan.png", 0.24, -2.22, 0.46, 184, 184)
sprite(["cut"], "botao-bege.png", -0.23, -2.76, 0.55, 220, 110)
sprite(["fader_cap","fader_line"], "fader-cap.png", 0, -3.48, 0.55, 220, 110)
sprite(["faceplate"], "faceplate.png", 0, 0, 9.1, 256, 2347)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"strip-ssl.blend"))
print("DONE")
