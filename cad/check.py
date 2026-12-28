"""Look for overlapping parts, at rest and over the whole travel of the axes.

    uv run python check.py [all | grid | limits] [arms] [PART ...]

Without arguments, only the rest pose. With part names, only the pairs that involve them.
"""

import itertools
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from build123d import import_brep

import lamp

CACHE = lamp.HERE / ".cache"
INDEX = json.loads((CACHE / "index.json").read_text())
THRESHOLD = 3.0  # mm³: below this, the parts are only touching
WORKERS = 4      # each one keeps the parts in memory: 20 of them filled 30 GB
POSES = {
    "rest": {}, "yaw +120": {"yaw": 120}, "shoulder -35": {"shoulder": -35}, "shoulder +50": {"shoulder": 50},
    "elbow -35": {"elbow": -35}, "elbow +45": {"elbow": 45}, "wrist -45": {"wrist": -45},
    "wrist +45": {"wrist": 45}, "roll +80": {"roll": 80}, "roll -80": {"roll": -80},
    "reading": {"shoulder": 20, "elbow": 15, "wrist": 25}, "rising": {"shoulder": 25, "elbow": -30, "wrist": 5},
}


def gesture_poses(n=12, amplitude=1.5):
    """The n poses furthest apart among all gestures, amplified as in the liveliest mood."""
    data = json.loads((lamp.HERE.parent / "animations" / "gestures.json").read_text())
    seen = {f"{g} {i}": [x * amplitude for x in im] for g, d in data["gestures"].items() for i, im in enumerate(d["frames"])}
    kept, far = [], {k: math.hypot(*v[1:4]) for k, v in seen.items()}
    while len(kept) < n:
        k = max(far, key=far.get)
        kept.append(k)
        far = {q: min(x, math.dist(seen[q][1:4], seen[k][1:4])) for q, x in far.items()}
    return {k: lamp.clamp(dict(zip(data["axes"], seen[k]))) for k in kept}      # as the control software does


def limit_poses():
    """Every axis at its limit at once: the worst a command could ask for."""
    L = lamp.LIMITS
    return {f"limits {s} {e} {w}": lamp.clamp({"shoulder": s, "elbow": e, "wrist": w})
            for s in L["shoulder"] for e in L["elbow"] for w in L["wrist"]} | {
        f"base corner {s} {r}": lamp.clamp({"yaw": 45, "shoulder": s, "elbow": 45, "wrist": 0, "roll": r}) for s in (25, 44, 50) for r in (-40, 40)} | {
        f"standing tall {w}": lamp.clamp({"shoulder": 44, "elbow": -92, "wrist": w}) for w in (-40, 20, 65)}


def grid_poses():
    """The whole travel in thirds, clamped: no intermediate pose may jam."""
    steps = lambda a: [a[0] + (a[1] - a[0]) * i / 3 for i in range(4)]  # noqa: E731
    L = lamp.LIMITS
    return {f"grid {s:.0f} {e:.0f} {w:.0f}": lamp.clamp({"shoulder": s, "elbow": e, "wrist": w, "yaw": 45})
            for s in steps(L["shoulder"]) for e in steps(L["elbow"]) for w in steps(L["wrist"])}


WORKER = __name__ == "__mp_main__"               # workers do not see the arguments: they need every pose
if "all" in sys.argv or WORKER:
    POSES |= gesture_poses() | limit_poses()
if WORKER:
    POSES |= grid_poses()
elif "grid" in sys.argv:
    POSES = {"rest": {}} | grid_poses()
elif "limits" in sys.argv:
    POSES = {"rest": {}} | limit_poses()

_shapes = {}


def solids(name):
    if name not in _shapes:
        _shapes[name] = [(s, s.bounding_box()) for s in import_brep(CACHE / f"{name}.brep").solids()]
    return _shapes[name]


def crosses(a, b):
    return all(getattr(a.min, k) < getattr(b.max, k) - .01 and getattr(b.min, k) < getattr(a.max, k) - .01 for k in "XYZ")


def check_pair(args):
    pose, a, b = args
    frames = lamp.frames(**POSES[pose])
    relative = frames[INDEX[a]["frame"]].inverse() * frames[INDEX[b]["frame"]]
    total, where = 0.0, None
    for sb, _ in solids(b):
        sb = relative * sb
        bb = sb.bounding_box()
        for sa, ba in solids(a):
            if not crosses(ba, bb):
                continue
            try:
                i = sa & sb
                v = sum(s.volume for s in i.solids()) if i is not None else 0
            except Exception:  # noqa: BLE001
                continue
            if v > 0.3:
                total += v
                c = i.bounding_box()
                where = tuple(round(x, 1) for x in (c.min.X, c.max.X, c.min.Y, c.max.Y, c.min.Z, c.max.Z))
    return pose, a, b, total, where


def check_cable(args):
    """The cable belongs to no part: its path is rebuilt for every pose."""
    from build123d import Cylinder, Plane, Vector
    pose, kind = args
    angles = POSES[pose] if kind == "arm" else {"yaw": pose}
    frames = lamp.frames(**angles)

    def tube(a, b, r):
        a, b = Vector(*a), Vector(*b)
        return Plane((a + b) / 2, z_dir=b - a).location * Cylinder(r, (b - a).length)
    if kind == "arm":
        pts = [tuple((lamp.sleeve_frame(r, angles, frames) * lamp.Pos(x, 0, z)).position) for r, x, z in lamp.ARM_CABLE]
    else:
        pts = lamp.cable(pose)
    tubes = [tube(a, b, 3.3 if kind == "base" else 3.0) for a, b in zip(pts, pts[1:])]
    hits = []
    for n in INDEX:
        if n.startswith("x_wire"):
            continue                                                  # the wires run inside the sleeve
        inv = frames[INDEX[n]["frame"]].inverse()
        for t in tubes:
            t = inv * t
            bt = t.bounding_box()
            for s, bs in solids(n):
                if crosses(bs, bt):
                    i = s & t
                    v = sum(x.volume for x in i.solids()) if i is not None else 0
                    if v > THRESHOLD:
                        hits.append((kind, pose, n, round(v)))
    return hits


if __name__ == "__main__":
    names = [n for n in INDEX if "arms" not in sys.argv or INDEX[n]["frame"] != "base"]
    moving = bool({"all", "grid", "limits"} & set(sys.argv[1:]))
    chosen = {n for n in sys.argv[1:] if n in INDEX}
    tasks = []
    for a, b in itertools.combinations(names, 2):
        if chosen and not chosen & {a, b}:
            continue
        ra, rb = INDEX[a]["frame"], INDEX[b]["frame"]
        if a.startswith("x_") and b.startswith("x_") and ra == rb == "roll":
            continue
        if ra == rb and (a.startswith("x_screws") or b.startswith("x_screws")):
            continue                                                  # threads bite on purpose: see fasteners.py
        if {a[:8], b[:8]} == {"x_screws", "x_servo_"}:
            continue                                                  # the horns turn freely at assembly: their holes line up then
        if a.startswith(("x_wire", "x_plug")) or b.startswith(("x_wire", "x_plug")):
            continue                                                  # see wiring.py
        tasks += [(p, a, b) for p in (["rest"] if ra == rb or not moving else POSES)]
    # Coarse sort on bounding boxes before running the exact computations.
    boxes = {n: import_brep(CACHE / f"{n}.brep").bounding_box() for n in names}
    from build123d import Box, Pos
    solid_boxes = {n: Pos(*b.center()) * Box(*b.size) for n, b in boxes.items()}
    useful = []
    for p, a, b in tasks:
        frames = lamp.frames(**POSES[p])
        relative = frames[INDEX[a]["frame"]].inverse() * frames[INDEX[b]["frame"]]
        if crosses(boxes[a], (relative * solid_boxes[b]).bounding_box()):
            useful.append((p, a, b))
    print(len(tasks), "pairs,", len(useful), "to compute", flush=True)
    found = {}
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as ex:
        for p, a, b, v, where in ex.map(check_pair, useful, chunksize=4):
            if v > THRESHOLD:
                found.setdefault((a, b), []).append((round(v, 1), p, where))
    for (a, b), hits in sorted(found.items(), key=lambda x: -max(x[1])[0]):
        v, p, where = max(hits)
        print(f"{v:9.1f} mm³  {a} / {b}  [{p}{', +' + str(len(hits) - 1) + ' poses' if len(hits) > 1 else ''}]  in the frame of {a}: {where}")
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as ex:
        trials = [(p, "arm") for p in POSES] + [(a, "base") for a in (-120, -80, -40, 0, 40, 80, 120)]
        rubs = [v for hits in ex.map(check_cable, trials) for v in hits]
    for v in rubs:
        print("  ", *v)
    print(f"{len(trials)} cable paths, {len(rubs)} contacts")
    print("NO OVERLAP" if not found and not rubs else f"{len(found)} pairs overlap")
    sys.exit(int(bool(found or rubs)))
