"""Assemble la lampe articulée. Usage : blender -b -P scene.py  (écrit lampe.blend, lampe.glb et les rendus)

Dans lampe.blend, tourner les repères « axe_lacet », « axe_epaule », etc. pour poser la lampe :
le geste « curious » est déjà animé.
"""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ICI = Path(__file__).resolve().parent
MECA = json.loads((ICI.parent / "mecanique.json").read_text())
INDEX = json.loads((ICI.parent / ".cache" / "index.json").read_text())
MM = 0.001
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

COULEURS = {  # couleur linéaire, métal, rugosité
    "coque": ((0.72, 0.56, 0.38), 0, 0.48), "accent": ((0.72, 0.56, 0.38), 0, 0.48), "sombre": ((0.030, 0.032, 0.036), 0, 0.5),
    "servo": ((0.02, 0.02, 0.022), 0, 0.35), "acier": ((0.62, 0.63, 0.65), 1, 0.28), "laiton": ((0.75, 0.52, 0.22), 1, 0.3),
    "pcb": ((0.01, 0.17, 0.07), 0, 0.45), "pcb_bleu": ((0.01, 0.07, 0.30), 0, 0.45), "puce": ((0.02, 0.02, 0.02), 0, 0.4),
    "haut_parleur": ((0.05, 0.05, 0.05), 0, 0.7), "caoutchouc": ((0.015, 0.015, 0.015), 0, 0.9),
    "blanc": ((0.85, 0.85, 0.85), 0, 0.5), "camera": ((0.02, 0.02, 0.025), 0, 0.2), "led": ((1, 0.95, 0.85), 0, 0.4), "diffuseur": ((0.95, 0.93, 0.88), 0, 0.5)}


def arc_en_ciel(arbre, bsdf):
    """Couleur selon l'angle autour de l'axe optique : l'anneau de LED adressables, sans texture."""
    n, l = arbre.nodes, arbre.links
    co, sep, at = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeMath")
    moins, tour, hsv = n.new("ShaderNodeMath"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeCombineColor")
    moins.operation, moins.inputs[1].default_value = "SUBTRACT", MECA["z_tete"]  # maillages en mm
    at.operation, hsv.mode = "ARCTAN2", "HSV"
    tour.inputs["From Min"].default_value, tour.inputs["From Max"].default_value = -math.pi, math.pi
    hsv.inputs[1].default_value, hsv.inputs[2].default_value = 0.97, 1
    l.new(co.outputs["Object"], sep.inputs[0])
    l.new(sep.outputs["Z"], moins.inputs[0])
    l.new(moins.outputs[0], at.inputs[0])
    l.new(sep.outputs["Y"], at.inputs[1])
    l.new(at.outputs[0], tour.inputs["Value"])
    l.new(tour.outputs["Result"], hsv.inputs[0])
    l.new(hsv.outputs[0], bsdf.inputs["Emission Color"])


def matiere(nom):
    m = bpy.data.materials.get(nom)
    if m:
        return m
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c, metal, rug = COULEURS[nom]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rug
    if nom == "diffuseur":
        b.inputs["Emission Color"].default_value = (1, 0.80, 0.55, 1)
        b.inputs["Emission Strength"].default_value = 1.1
        b.inputs["Base Color"].default_value = (0.1, 0.1, 0.1, 1)
        b.inputs["Roughness"].default_value = 0.16
        arc_en_ciel(m.node_tree, b)
    return m


def matiere_ilot(piece, genre, taille, plus_gros):
    """Un STL n'a pas de couleur : on devine celle de chaque composant d'après sa forme."""
    if genre == "servo":
        return "acier" if max(taille) < 20.5 else "servo"
    if genre in ("pcb", "pcb_bleu"):
        if plus_gros:
            return genre
        return "acier" if max(taille) > 9 and min(taille) > 4 else "puce"
    if genre == "led":
        return "puce" if plus_gros else "led"
    return genre


def ilots(bm):
    reste = set(bm.faces)
    while reste:
        pile, lot = [reste.pop()], []
        while pile:
            f = pile.pop()
            lot.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in reste:
                        reste.discard(g)
                        pile.append(g)
        yield lot


# --- Repères articulés ---------------------------------------------------------------------
axes = {}
racine = bpy.data.objects.new("lampe", None)
scene.collection.objects.link(racine)
axes["base"] = racine
for nom, (parent, pos, axe, repos) in MECA["articulations"].items():
    o = bpy.data.objects.new(f"axe_{nom}", None)
    scene.collection.objects.link(o)
    o.empty_display_size = 0.03
    o.parent = axes[parent]
    o.location = Vector(pos) * MM
    o.rotation_euler["xyz".index(axe)] = math.radians(repos)
    axes[nom] = o

for nom in {r for r, _ in MECA["cable"] if "*" in r}:            # repères tournés d'une fraction de l'angle : la gaine s'enroule
    art, part = nom.split("*")
    parent, pos, axe, _ = MECA["articulations"][art]
    o = bpy.data.objects.new(f"part_{nom}", None)
    scene.collection.objects.link(o)
    o.empty_display_size, o.parent, o.location = 0.005, axes[parent], Vector(pos) * MM
    k = "xyz".index(axe)
    d = o.driver_add("rotation_euler", k).driver
    v = d.variables.new()
    v.name, v.targets[0].id, v.targets[0].data_path = "a", axes[art], f"rotation_euler[{k}]"
    d.expression = f"a * {part}"
    axes[nom] = o

groupes = {}
for n in ("Pièces imprimées", "Composants", "Câbles", "Décor"):
    groupes[n] = bpy.data.collections.new(n)
    scene.collection.children.link(groupes[n])

tris = 0
for nom, d in INDEX.items():
    bpy.ops.wm.stl_import(filepath=str(ICI / "maillages" / f"{nom}.stl"), global_scale=MM)
    o = bpy.context.selected_objects[0]
    for c in list(o.users_collection):
        c.objects.unlink(o)
    achat = nom.startswith("x_")
    groupes["Composants" if achat else "Pièces imprimées"].objects.link(o)
    o.name = nom
    me = o.data
    me.name = nom
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    lots = sorted(ilots(bm), key=lambda l: -sum(f.calc_area() for f in l))
    noms = []
    for i, lot in enumerate(lots):
        vs = [v.co for f in lot for v in f.verts]
        taille = [(max(v[k] for v in vs) - min(v[k] for v in vs)) / MM for k in range(3)]
        mat = matiere_ilot(nom, d["matiere"], taille, i == 0)
        if mat not in noms:
            noms.append(mat)
        for f in lot:
            f.material_index = noms.index(mat)
    bm.to_mesh(me)
    bm.free()
    for m in noms:
        me.materials.append(matiere(m))
    if achat and len(me.polygons) > 9000:
        mod = o.modifiers.new("allège", "DECIMATE")
        mod.ratio = 9000 / len(me.polygons)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
    o.parent = axes[d["repere"]]
    tris += len(o.data.polygons)
print("TRIANGLES", tris)

bpy.ops.export_scene.gltf(filepath=str(ICI.parent.parent / "simulateur" / "brut.glb"), export_format="GLB", export_yup=False,
                          export_animations=False, export_texcoords=False, export_apply=False)

# --- Câble : il suit la pose par crochets ---------------------------------
liens = groupes["Câbles"].objects


def point(nom, repere, pos):
    e = bpy.data.objects.new(nom, None)
    e.empty_display_size = 0.004
    liens.link(e)
    e.parent = axes[repere]
    e.location = Vector(pos) * MM
    return e


bpy.context.view_layer.update()
for k, dy in enumerate((0,)):
    cu = bpy.data.curves.new("cable", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.resolution_u = "3D", 0.0033, 10
    sp = cu.splines.new("NURBS")
    sp.points.add(len(MECA["cable"]) - 1)
    sp.use_endpoint_u, sp.order_u = True, 4
    o = bpy.data.objects.new(f"cable_{k}", cu)
    cu.materials.append(matiere("caoutchouc"))
    liens.link(o)
    cibles = [point(f"guide_{k}_{i}", r, [p[0], p[1] + dy, p[2]]) for i, (r, p) in enumerate(MECA["cable"])]
    bpy.context.view_layer.update()
    for i, c in enumerate(cibles):
        sp.points[i].co = (*c.matrix_world.translation, 1)
    for i, c in enumerate(cibles):
        h = o.modifiers.new(f"suit_{i}", "HOOK")
        h.object = c
        h.vertex_indices_set([i])
        h.matrix_inverse = c.matrix_world.inverted()

# --- Animation d'exemple ----------------------------------------------------------------------
G = json.loads((ICI.parent.parent / "animations" / "gestes.json").read_text())
geste = G["gestes"]["curious"]
scene.render.fps = 30
for i, im in enumerate(geste["images"]):
    for a, v in zip(G["axes"], im):
        _, _, axe, repos = MECA["articulations"][a]
        k = "xyz".index(axe)
        axes[a].rotation_euler[k] = math.radians(repos + v)
        axes[a].keyframe_insert("rotation_euler", index=k, frame=1 + i * geste["pas_ms"] * 0.030)
scene.frame_end = math.ceil(1 + len(geste["images"]) * geste["pas_ms"] * 0.030)
scene.frame_set(1)

# --- Décor et rendus ----------------------------------------------------------------------------
def pose(**v):
    for a, (_, _, axe, repos) in MECA["articulations"].items():
        axes[a].rotation_euler["xyz".index(axe)] = math.radians(repos + v.get(a, 0))


me = bpy.data.meshes.new("table")
me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
table = bpy.data.objects.new("table", me)
groupes["Décor"].objects.link(table)
COULEURS["table"] = ((0.09, 0.06, 0.05), 0, 0.45)
me.materials.append(matiere("table"))
w = scene.world = bpy.data.worlds.new("pièce")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.47, 0.43, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.5


def lumiere(nom, genre, loc, vers, puissance, taille, couleur=(1, 1, 1)):
    l = bpy.data.lights.new(nom, genre)
    l.energy, l.color = puissance, couleur
    if genre == "AREA":
        l.size = taille
    o = bpy.data.objects.new(nom, l)
    groupes["Décor"].objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(vers) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


lumiere("principale", "AREA", (0.7, -0.9, 1.1), (0, 0, 0.2), 16, 0.6)
lumiere("contour", "AREA", (-0.9, 0.6, 0.8), (0, 0, 0.25), 14, 0.4, (0.75, 0.88, 1))
faisceau = lumiere("faisceau", "SPOT", (0, 0, 0), (1, 0, 0), 9, 0, (1, 0.80, 0.55))
faisceau.data.spot_size, faisceau.data.spot_blend = math.radians(100), 0.7
faisceau.parent = axes["roulis"]
faisceau.location = Vector((78, 0, MECA["z_tete"])) * MM
faisceau.rotation_euler = (0, -math.pi / 2, 0)

cam = bpy.data.objects.new("vue", bpy.data.cameras.new("vue"))
groupes["Décor"].objects.link(cam)
scene.camera = cam
cam.data.lens = 88


def vue(loc, vers):
    cam.location = loc
    cam.rotation_euler = (Vector(vers) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


vue((0.75, -0.95, 0.48), (0.0, 0, 0.19))
bpy.ops.wm.save_as_mainfile(filepath=str(ICI / "lampe.blend"), compress=True)

if "rendus" in sys.argv:
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 48
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x, scene.render.resolution_y = 1200, 1200
    (ICI / "rendus").mkdir(exist_ok=True)

    def rend(nom):
        scene.render.filepath = str(ICI / "rendus" / f"{nom}.png")
        bpy.ops.render.render(write_still=True)
    for a in axes.values():
        a.animation_data_clear()
    pose()
    rend("trois_quarts")
    vue((-0.95, -0.8, 0.45), (0.0, 0, 0.19))
    rend("arriere")
    pose(lacet=-28, epaule=2, coude=4, poignet=12)
    vue((0.62, -1.05, 0.40), (0.0, 0, 0.2))
    rend("heros")
    pose(coude=8, poignet=12)
    cam.data.lens = 150
    vue((0.42, -1.25, 0.42), (-0.045, 0, 0.165))
    rend("bras")
    cam.data.lens = 88
    pose(lacet=-25, epaule=44, coude=-92, poignet=58)
    cam.data.lens = 70
    vue((0.75, -1.15, 0.42), (0.0, 0, 0.235))
    rend("dressee")
    cam.data.lens = 88
    pose()
    # Transparent : les pièces imprimées deviennent du verre dépoli.
    for m in ("coque", "accent", "sombre", "diffuseur", "blanc"):
        mt = bpy.data.materials[m]
        mt.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.13
        mt.surface_render_method = "BLENDED"
        mt.use_transparency_overlap = False
    vue((0.1, -1.25, 0.32), (0.0, 0, 0.2))
    rend("transparent")
