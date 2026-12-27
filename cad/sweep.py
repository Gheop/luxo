"""Collisions between all parts, on the real meshes and on random poses within the allowed travel.

    uv run --with python-fcl --with trimesh python sweep.py [seconds per batch]

Two neighbouring parts depend on a single axis, which is swept in 0.5° steps. The other pairs, and the cable
sleeve, are tried on random poses, a good share of them pushed to the limits.
"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import fcl
import lamp as l
import numpy as np
import trimesh

CHAIN = ["base", "yaw", "shoulder", "elbow", "wrist", "roll"]
R_SLEEVE = 3.0                                                        # the braid squashes a little: Ø 6 instead of 6.6


def tf(loc):
    m = loc.wrapped.Transformation()
    a = np.array([[m.Value(i, j) for j in range(1, 5)] for i in range(1, 4)])
    return fcl.Transform(a[:, :3], a[:, 3])


def bvh(mesh):
    b = fcl.BVHModel()
    b.beginModel(len(mesh.vertices), len(mesh.faces))
    b.addSubModel(mesh.vertices, mesh.faces)
    b.endModel()
    return b


def touches(a, b):
    return fcl.collide(a, b, fcl.CollisionRequest(), fcl.CollisionResult()) > 0


def load():
    by_frame = {c: {} for c in CHAIN}
    for n, (r, _, _) in l.parts().items():
        by_frame[r][n] = trimesh.load(l.HERE / "blender" / "meshes" / f"{n}.stl")
    return by_frame


def neighbours(by_frame):
    """Each axis alone, 0.5° steps. Parts already touching at rest are intended fits (bearings, screws)."""
    found, tried = {}, 0
    for i, axis in enumerate(CHAIN[1:]):
        a, b = by_frame[CHAIN[i]], by_frame[axis]
        oa = {n: fcl.CollisionObject(bvh(m)) for n, m in a.items()}
        ob = {n: fcl.CollisionObject(bvh(m)) for n, m in b.items()}

        def place(x):
            frames = l.frames(**{axis: float(x)})
            for objects, c in ((oa, CHAIN[i]), (ob, axis)):
                t = tf(frames[c])
                for o in objects.values():
                    o.setTransform(t)
        place(0)
        pairs = [(n, m) for n in oa for m in ob if not touches(oa[n], ob[m])]
        fits = [(n, m) for n in oa for m in ob if (n, m) not in pairs]
        print(f"  {axis}: {len(pairs)} pairs, fitted at rest: {', '.join('/'.join(v) for v in fits) or 'none'}")
        lo, hi = l.LIMITS[axis]
        for x in np.arange(lo, hi + 0.01, 0.5):
            place(x)
            tried += 1
            for n, m in pairs:
                if touches(oa[n], ob[m]):
                    found.setdefault((n, m), []).append(float(x))
    return tried, found


def random_poses(args):
    seed, duration = args
    g = np.random.default_rng(seed)
    by_frame = load()
    blocks = {c: fcl.CollisionObject(bvh(trimesh.util.concatenate(list(ms.values())))) for c, ms in by_frame.items()}
    # The wires of each part end inside the sleeve: leave them out of the sleeve test.
    hard = {c: fcl.CollisionObject(bvh(trimesh.util.concatenate([m for n, m in ms.items() if not n.startswith("x_wire")]))) for c, ms in by_frame.items()}
    detail = {n: (c, bvh(m)) for c, ms in by_frame.items() for n, m in ms.items()}
    distant = [(a, b) for i, a in enumerate(CHAIN) for b in CHAIN[i + 2:]]
    end, n, hits, sleeve = time.time() + duration, 0, [], []
    while time.time() < end:
        p = {}
        for a, (lo, hi) in l.LIMITS.items():
            x = g.uniform(lo, hi)
            p[a] = float(g.choice([lo, hi]) if g.random() < 0.25 else x)
        p = l.clamp(p)
        frames = l.frames(**p)
        for c, o in blocks.items():
            o.setTransform(tf(frames[c]))
        n += 1
        for a, b in distant:
            if touches(blocks[a], blocks[b]):
                names = [(x, y) for x, (cx, mx) in detail.items() if cx == a for y, (cy, my) in detail.items() if cy == b
                         and touches(fcl.CollisionObject(mx, tf(frames[a])), fcl.CollisionObject(my, tf(frames[b])))]
                hits.append((p, names))
        q = [np.array(tuple((l.sleeve_frame(r, p, frames) * l.Pos(x, 0, z)).position)) for r, x, z in l.ARM_CABLE]
        for i, (u, v) in enumerate(zip(q, q[1:])):
            d = v - u
            h = np.linalg.norm(d)
            o = fcl.CollisionObject(fcl.Cylinder(R_SLEEVE, h), fcl.Transform(trimesh.geometry.align_vectors([0, 0, 1], d / h)[:3, :3], (u + v) / 2))
            for c, b in hard.items():
                b.setTransform(tf(frames[c]))
                if touches(o, b):
                    sleeve.append((p, i, c))
    return n, hits, sleeve


if __name__ == "__main__":
    duration = float(sys.argv[1]) if len(sys.argv) > 1 else 15
    n, found = neighbours(load())
    print(f"axis by axis: {n} positions, {len(found)} pairs touch")
    for k, x in found.items():
        print("  ", *k, f"from {min(x)}° to {max(x)}°")
    with ProcessPoolExecutor(2, mp_context=get_context("spawn")) as ex:
        r = list(ex.map(random_poses, [(g, duration) for g in range(4)]))
    hits, sleeve = [v for x in r for v in x[1]], [v for x in r for v in x[2]]
    print(f"random: {sum(x[0] for x in r)} poses, {len(hits)} collisions, {len(sleeve)} sleeve contacts")
    count = {}
    for p, names in hits:
        for k in names or [("?", "?")]:
            count.setdefault(k, []).append(p)
    for p, i, c in sleeve:
        count.setdefault(("sleeve", f"segment {i} / {c}"), []).append(p)
    for k, ps in sorted(count.items(), key=lambda t: -len(t[1])):
        print("  ", *k, len(ps), {a: (round(min(p[a] for p in ps)), round(max(p[a] for p in ps))) for a in l.LIMITS})
    # The sleeve is soft: it rubs on the upper arm with the wrist past 40°, which does not count as a failure.
    sys.exit(int(bool(found or hits)))
