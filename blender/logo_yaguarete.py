# OpenDrums — decalque da logo Yaguareté Audio (rosto da onça dourado).
# Fonte: ~/workspace/minimoog-vst3/docs/logo/logo-opcao1.png (logo do Mr. M),
# convertida para logo-yaguarete-alpha.png (dourado com alfa) nesta pasta.
# Uso nas cenas: logo_decal(parent, loc_local, altura_m, rot_euler_local)
import bpy, os

_DIR = os.path.dirname(os.path.abspath(__file__))
_IMG = os.path.join(_DIR, "logo-yaguarete-alpha.png")
_ASPECT = 692 / 860  # largura/altura da arte recortada
_mat = None


def _material():
    global _mat
    if _mat is not None:
        return _mat
    m = bpy.data.materials.new("LogoYaguarete")
    m.use_nodes = True
    m.blend_method = 'BLEND'
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Metallic"].default_value = 0.35
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(_IMG)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    _mat = m
    return m


def logo_decal(parent, loc, height, rot=(0, 0, 0), name="LogoYaguarete"):
    """Plano com a onça, filho de `parent`, em coords locais do pai.
    O plano nasce no XY local (normal +Z); ajuste `rot` p/ a superfície."""
    bpy.ops.mesh.primitive_plane_add(location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = (height * _ASPECT, height, 0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler = rot
    o.data.materials.append(_material())
    if parent is not None:
        o.parent = parent
    return o
