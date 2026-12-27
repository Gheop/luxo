"""Check that every plug and wire has room among the parts of its own frame. sweep.py covers the moving ones.

    uv run --with python-fcl --with trimesh python wiring.py [FRAME ...]
"""

import json
import sys

import fcl
import numpy as np
import trimesh

import lamp as l

TOUCH = 0.35  # mm: silicone insulation squashes at least this much


def bvh(mesh):
    b = fcl.BVHModel()
    b.beginModel(len(mesh.vertices), len(mesh.faces))
    b.addSubModel(mesh.vertices, mesh.faces)
    b.endModel()
    return fcl.CollisionObject(b)


if __name__ == "__main__":
    index = json.loads((l.HERE / ".cache" / "index.json").read_text())
    mesh = {n: trimesh.load(l.HERE / "blender" / "meshes" / f"{n}.stl") for n in index}
    solid = {n: bvh(m) for n, m in mesh.items()}
    count = bad = 0
    for w, d in index.items():
        if not w.startswith(("x_wire", "x_plug")) or (sys.argv[1:] and d["frame"] not in sys.argv[1:]):
            continue
        thin = mesh[w].copy()
        thin.merge_vertices()
        thin.vertices = thin.vertices - thin.vertex_normals * TOUCH
        shrunk = bvh(thin)
        for n in index:
            if index[n]["frame"] != d["frame"] or n.startswith(("x_wire", "x_plug")):
                continue
            count += 1
            r = fcl.CollisionResult()
            if fcl.collide(shrunk, solid[n], fcl.CollisionRequest(num_max_contacts=2000, enable_contact=True), r):
                p = np.array([c.pos for c in r.contacts])
                bad += 1
                print(f"{w} / {n}: {len(p)} contacts, x {p[:, 0].min():.1f}..{p[:, 0].max():.1f}  y {p[:, 1].min():.1f}..{p[:, 1].max():.1f}  z {p[:, 2].min():.1f}..{p[:, 2].max():.1f}")
    print(f"{count} pairs, {bad} without enough room")
    sys.exit(int(bool(bad)))
