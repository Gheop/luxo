"""Assemble the articulated lamp: writes lamp.blend, the simulator model and, on request, the renders.

    blender -b -P scene.py [-- renders]
    blender -b -P scene.py -- aluna        only the simulator model of the aluminium study, built by ../../aluna/build.py

In lamp.blend, rotate the "axis_yaw", "axis_shoulder"... empties to pose the lamp;
the "curious" gesture is already animated.
"""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
MECH = json.loads((HERE.parent / "mechanics.json").read_text())
ALUNA = HERE.parent.parent / "aluna" / ".cache" if "aluna" in sys.argv else None      # same joints, other parts
INDEX = json.loads(((ALUNA or HERE.parent / ".cache") / "index.json").read_text())
MM = 0.001
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

COLOURS = {  # linear colour, metallic, roughness
    "shell": ((0.72, 0.56, 0.38), 0, 0.48), "accent": ((0.72, 0.56, 0.38), 0, 0.48), "dark": ((0.030, 0.032, 0.036), 0, 0.5),
    "servo": ((0.02, 0.02, 0.022), 0, 0.35), "steel": ((0.62, 0.63, 0.65), 1, 0.28), "brass": ((0.75, 0.52, 0.22), 1, 0.3),
    "pcb": ((0.01, 0.17, 0.07), 0, 0.45), "pcb_blue": ((0.01, 0.07, 0.30), 0, 0.45), "chip": ((0.02, 0.02, 0.02), 0, 0.4),
    "plug": ((0.80, 0.76, 0.62), 0, 0.5), "usb": ((0.04, 0.04, 0.05), 0, 0.5), "connector": ((0.75, 0.30, 0.03), 0, 0.4),
    "wire_servo": ((0.80, 0.25, 0.02), 0, 0.5), "wire_power": ((0.65, 0.02, 0.02), 0, 0.5), "wire_5v": ((0.80, 0.05, 0.25), 0, 0.5),
    "wire_led": ((0.05, 0.45, 0.12), 0, 0.5), "wire_usb": ((0.02, 0.15, 0.60), 0, 0.5), "wire_data": ((0.70, 0.60, 0.05), 0, 0.5),
    "speaker": ((0.05, 0.05, 0.05), 0, 0.7), "rubber": ((0.015, 0.015, 0.015), 0, 0.9),
    "alu": ((0.80, 0.81, 0.83), 1, 0.33), "disc": ((0.80, 0.81, 0.83), 1, 0.28), "opal": ((0.92, 0.90, 0.86), 0, 0.45),
    "white": ((0.85, 0.85, 0.85), 0, 0.5), "camera": ((0.02, 0.02, 0.025), 0, 0.2), "led": ((1, 0.95, 0.85), 0, 0.4), "diffuser": ((0.95, 0.93, 0.88), 0, 0.5)}


def rainbow(tree, bsdf):
    """Colour by angle around the optical axis: the addressable LED ring, without a texture."""
    n, l = tree.nodes, tree.links
    co, sep, at = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeMath")
    minus, turn, hsv = n.new("ShaderNodeMath"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeCombineColor")
    minus.operation, minus.inputs[1].default_value = "SUBTRACT", MECH["z_head"]  # meshes in mm
    at.operation, hsv.mode = "ARCTAN2", "HSV"
    turn.inputs["From Min"].default_value, turn.inputs["From Max"].default_value = -math.pi, math.pi
    hsv.inputs[1].default_value, hsv.inputs[2].default_value = 0.97, 1
    l.new(co.outputs["Object"], sep.inputs[0])
    l.new(sep.outputs["Z"], minus.inputs[0])
    l.new(minus.outputs[0], at.inputs[0])
    l.new(sep.outputs["Y"], at.inputs[1])
    l.new(at.outputs[0], turn.inputs["Value"])
    l.new(turn.outputs["Result"], hsv.inputs[0])
    l.new(hsv.outputs[0], bsdf.inputs["Emission Color"])


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c, metal, rough = COLOURS[name]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if name == "diffuser":
        b.inputs["Emission Color"].default_value = (1, 0.80, 0.55, 1)
        b.inputs["Emission Strength"].default_value = 1.1
        b.inputs["Base Color"].default_value = (0.1, 0.1, 0.1, 1)
        b.inputs["Roughness"].default_value = 0.16
        rainbow(m.node_tree, b)
    return m


def island_material(part, kind, size, largest):
    """An STL has no colour: guess that of each component from its shape."""
    if kind == "servo":
        return "steel" if max(size) < 20.5 else "servo"
    if kind in ("pcb", "pcb_blue"):
        if largest:
            return kind
        return "steel" if max(size) > 9 and min(size) > 4 else "chip"
    if kind == "led":
        return "chip" if largest else "led"
    return kind


def islands(bm):
    left = set(bm.faces)
    while left:
        stack, island = [left.pop()], []
        while stack:
            f = stack.pop()
            island.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in left:
                        left.discard(g)
                        stack.append(g)
        yield island


# --- Joint frames --------------------------------------------------------------------------
axes = {}
root = bpy.data.objects.new("lamp", None)
scene.collection.objects.link(root)
axes["base"] = root
for name, (parent, pos, axis, rest) in MECH["joints"].items():
    o = bpy.data.objects.new(f"axis_{name}", None)
    scene.collection.objects.link(o)
    o.empty_display_size = 0.03
    o.parent = axes[parent]
    o.location = Vector(pos) * MM
    o.rotation_euler["xyz".index(axis)] = math.radians(rest)
    axes[name] = o

for name in {r for r, _ in MECH["cable"] if "*" in r}:            # frames turned by a fraction of the angle, so the sleeve wraps
    joint, part = name.split("*")
    parent, pos, axis, _ = MECH["joints"][joint]
    o = bpy.data.objects.new(f"part_{name}", None)
    scene.collection.objects.link(o)
    o.empty_display_size, o.parent, o.location = 0.005, axes[parent], Vector(pos) * MM
    k = "xyz".index(axis)
    d = o.driver_add("rotation_euler", k).driver
    v = d.variables.new()
    v.name, v.targets[0].id, v.targets[0].data_path = "a", axes[joint], f"rotation_euler[{k}]"
    d.expression = f"a * {part}"
    axes[name] = o

groups = {}
for n in ("Printed parts", "Components", "Cables", "Set"):
    groups[n] = bpy.data.collections.new(n)
    scene.collection.children.link(groups[n])

tris = 0
for name, d in INDEX.items():
    bpy.ops.wm.stl_import(filepath=str((ALUNA or HERE) / "meshes" / f"{name}.stl"), global_scale=MM)
    o = bpy.context.selected_objects[0]
    for c in list(o.users_collection):
        c.objects.unlink(o)
    purchased = name.startswith("x_")
    groups["Components" if purchased else "Printed parts"].objects.link(o)
    o.name = name
    me = o.data
    me.name = name
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    islands_found = sorted(islands(bm), key=lambda l: -sum(f.calc_area() for f in l))
    names = []
    for i, island in enumerate(islands_found):
        vs = [v.co for f in island for v in f.verts]
        size = [(max(v[k] for v in vs) - min(v[k] for v in vs)) / MM for k in range(3)]
        mat = island_material(name, d["material"], size, i == 0)
        if mat not in names:
            names.append(mat)
        for f in island:
            f.material_index = names.index(mat)
    bm.to_mesh(me)
    bm.free()
    for m in names:
        me.materials.append(material(m))
    if purchased and len(me.polygons) > 9000:
        mod = o.modifiers.new("lighten", "DECIMATE")
        mod.ratio = 9000 / len(me.polygons)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
    o.parent = axes[d["frame"]]
    tris += len(o.data.polygons)
print("TRIANGLES", tris)

bpy.ops.export_scene.gltf(filepath=str(ALUNA / "raw.glb" if ALUNA else HERE.parent.parent / "simulator" / "raw.glb"), export_format="GLB", export_yup=False,
                          export_animations=False, export_texcoords=False, export_apply=False)
if ALUNA:
    sys.exit()

# --- Cable: hooks make it follow the pose ---------------------------------
cables = groups["Cables"].objects


def point(name, frame, pos):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.004
    cables.link(e)
    e.parent = axes[frame]
    e.location = Vector(pos) * MM
    return e


bpy.context.view_layer.update()
for k, dy in enumerate((0,)):
    cu = bpy.data.curves.new("cable", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.resolution_u = "3D", 0.0033, 10
    sp = cu.splines.new("NURBS")
    sp.points.add(len(MECH["cable"]) - 1)
    sp.use_endpoint_u, sp.order_u = True, 4
    o = bpy.data.objects.new(f"cable_{k}", cu)
    cu.materials.append(material("rubber"))
    cables.link(o)
    targets = [point(f"guide_{k}_{i}", r, [p[0], p[1] + dy, p[2]]) for i, (r, p) in enumerate(MECH["cable"])]
    bpy.context.view_layer.update()
    for i, c in enumerate(targets):
        sp.points[i].co = (*c.matrix_world.translation, 1)
    for i, c in enumerate(targets):
        h = o.modifiers.new(f"follow_{i}", "HOOK")
        h.object = c
        h.vertex_indices_set([i])
        h.matrix_inverse = c.matrix_world.inverted()

# --- Sample animation -------------------------------------------------------------------------
G = json.loads((HERE.parent.parent / "animations" / "gestures.json").read_text())
gesture = G["gestures"]["curious"]
scene.render.fps = 30
for i, im in enumerate(gesture["frames"]):
    for a, v in zip(G["axes"], im):
        _, _, axis, rest = MECH["joints"][a]
        k = "xyz".index(axis)
        axes[a].rotation_euler[k] = math.radians(rest + v)
        axes[a].keyframe_insert("rotation_euler", index=k, frame=1 + i * gesture["step_ms"] * 0.030)
scene.frame_end = math.ceil(1 + len(gesture["frames"]) * gesture["step_ms"] * 0.030)
scene.frame_set(1)

# --- Set and renders ----------------------------------------------------------------------------
def pose(**v):
    for a, (_, _, axis, rest) in MECH["joints"].items():
        axes[a].rotation_euler["xyz".index(axis)] = math.radians(rest + v.get(a, 0))


me = bpy.data.meshes.new("table")
me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
table = bpy.data.objects.new("table", me)
groups["Set"].objects.link(table)
COLOURS["table"] = ((0.09, 0.06, 0.05), 0, 0.45)
me.materials.append(material("table"))
w = scene.world = bpy.data.worlds.new("room")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.47, 0.43, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.5


def light(name, kind, loc, towards, power, size, colour=(1, 1, 1)):
    l = bpy.data.lights.new(name, kind)
    l.energy, l.color = power, colour
    if kind == "AREA":
        l.size = size
    o = bpy.data.objects.new(name, l)
    groups["Set"].objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(towards) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


light("key", "AREA", (0.7, -0.9, 1.1), (0, 0, 0.2), 16, 0.6)
light("rim", "AREA", (-0.9, 0.6, 0.8), (0, 0, 0.25), 14, 0.4, (0.75, 0.88, 1))
beam = light("beam", "SPOT", (0, 0, 0), (1, 0, 0), 9, 0, (1, 0.80, 0.55))
beam.data.spot_size, beam.data.spot_blend = math.radians(100), 0.7
beam.parent = axes["roll"]
beam.location = Vector((78, 0, MECH["z_head"])) * MM
beam.rotation_euler = (0, -math.pi / 2, 0)

cam = bpy.data.objects.new("view", bpy.data.cameras.new("view"))
groups["Set"].objects.link(cam)
scene.camera = cam
cam.data.lens = 88


def view(loc, towards):
    cam.location = loc
    cam.rotation_euler = (Vector(towards) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


view((0.75, -0.95, 0.48), (0.0, 0, 0.19))
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "lamp.blend"), compress=True)

if "renders" in sys.argv:
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 48
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x, scene.render.resolution_y = 1200, 1200
    (HERE / "renders").mkdir(exist_ok=True)

    def render(name):
        scene.render.filepath = str(HERE / "renders" / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    for a in axes.values():
        a.animation_data_clear()
    pose()
    render("three-quarter")
    view((-0.95, -0.8, 0.45), (0.0, 0, 0.19))
    render("rear")
    pose(yaw=-28, shoulder=2, elbow=4, wrist=12)
    view((0.62, -1.05, 0.40), (0.0, 0, 0.2))
    render("hero")
    pose(elbow=8, wrist=12)
    cam.data.lens = 150
    view((0.42, -1.25, 0.42), (-0.045, 0, 0.165))
    render("arms")
    cam.data.lens = 88
    pose(yaw=-25, shoulder=44, elbow=-92, wrist=58)
    cam.data.lens = 70
    view((0.75, -1.15, 0.42), (0.0, 0, 0.235))
    render("standing")
    cam.data.lens = 88
    pose()
    # See-through: the printed parts turn into frosted glass.
    for m in ("shell", "accent", "dark", "diffuser"):
        mt = bpy.data.materials[m]
        mt.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.13
        mt.surface_render_method = "BLENDED"
        mt.use_transparency_overlap = False
    view((0.1, -1.25, 0.32), (0.0, 0, 0.2))
    render("see-through")
