"""Check that no printed part can fall off: pull each one by up to 1.5 mm in 6 directions and see what stops it.

    uv run --with manifold3d --with trimesh --with networkx python hold.py [PART ...]

A part is held in one direction when something blocks it, and that thing is held too, up to the main part of its frame
or to a servo horn. A screw is held by the part it is threaded into.
So a stack of loose parts that leaves together is found as well. Friction does not count: a part that only
friction holds must be listed in PRESSED, with the reason. Run export.py first.
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import manifold3d
import trimesh

from fittings import joints

HERE = Path(__file__).resolve().parent
INDEX = json.loads((HERE / ".cache" / "index.json").read_text())
STEPS, ENOUGH = (0.5, 1.0, 1.5), 0.4           # mm (a short step too: a thin catch would be jumped over), and mm³ more than at rest
DIRECTIONS = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}
SOFT = ("x_wire", "x_plug", "sleeve")         # they hold nothing
# What the lamp is built around, for each frame: a part is held when it cannot leave these.
ANCHOR = {"base": "base_shell", "yaw": "column", "shoulder": "lower_arm", "elbow": "upper_arm", "wrist": "neck", "roll": "lampshade"}
PRESSED = {
    # Purchased parts held by something this script does not see: another frame, a nut, a strip of tape
    "x_servo_shoulder": "bolted to the hubs, which turn in the bearings", "x_servo_elbow": "bolted to the hubs, which turn in the bearings",
    **{f"x_bearing_{j}_{s}": "between the body and the lower arm" for j in ("shoulder", "elbow") for s in ("left", "right")},
    "x_thrust_bearing": "between the base and the column", "x_dc_jack": "its nut", "x_dc_jack_nut": "its thread",
    "x_led_ring": "double-sided tape", "x_level_shifter": "double-sided tape",
    # Printed parts
    "heel": "4 ribs to crush", "column_cap": "4 ribs to crush, and its own weight"} | {
    f"caps_{a}_{b}": "pin pressed into its hole" for a in ("shoulder", "neck", "upper_arm") for b in ("left", "right")}

SCREWED = {f"x_screws_{n}": j[4] for n, j in joints().items()}        # screws -> what they are threaded into
HORNS = {"x_servo_wrist_horn_left": "x_servo_wrist", "x_servo_wrist_horn_right": "x_servo_wrist"}    # fixed on their shaft

_shapes = {}


def shape(n):
    if n not in _shapes:
        whole = trimesh.load(HERE / "blender" / "meshes" / f"{n}.stl")
        whole.merge_vertices()
        _shapes[n] = []
        for m in whole.split(only_watertight=False):
            try:
                _shapes[n].append(manifold3d.Manifold(manifold3d.Mesh(m.vertices.astype("f4"), m.faces.astype("u4"))))
            except manifold3d.ManifoldError:              # crumbs of a purchased board: left out, so they hold nothing
                if not n.startswith("x_"):
                    sys.exit(f"{n}: the mesh is not closed")
    return _shapes[n]


def common(a, b, d=(0, 0, 0)):
    v = 0.0
    for s in shape(a):
        s = s.translate(d)
        p = s.bounding_box()
        for t in shape(b):
            q = t.bounding_box()
            if all(p[k] < q[k + 3] and q[k] < p[k + 3] for k in range(3)):
                v += (s ^ t).volume()
    return v


def pair(ab):
    """Directions in which b stops a. The other way round, a stops b in the opposite direction."""
    a, b = ab
    rest = common(a, b)
    return a, b, [n for n, d in DIRECTIONS.items() if any(common(a, b, tuple(step * k for k in d)) > rest + ENOUGH for step in STEPS)]


if __name__ == "__main__":
    jobs = []
    for f in ANCHOR:
        names = [n for n, d in INDEX.items() if d["frame"] == f and not n.startswith(SOFT)]
        jobs += [(a, b) for i, a in enumerate(names) for b in names[i + 1:] if not (a.startswith("x_") and b.startswith("x_") and "screws" not in a + b)]
    chosen, back = sys.argv[1:], {"+": "-", "-": "+"}
    if chosen:
        frames = {INDEX[n]["frame"] for n in chosen}
        jobs = [j for j in jobs if INDEX[j[0]]["frame"] in frames]
    stops = {}                                # (part, direction) -> what blocks it
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as pool:
        for a, b, ways in pool.map(pair, jobs, chunksize=4):
            for w in ways:
                stops.setdefault((a, w), set()).add(b)
                stops.setdefault((b, back[w[0]] + w[1]), set()).add(a)
    for n in {n for pair in jobs for n in pair}:
        into = HORNS.get(n) or next((t for s, t in SCREWED.items() if n.startswith(s)), None)
        if into:
            into = "horn" if into.startswith("horn") else into
            for w in DIRECTIONS:
                stops.setdefault((n, w), set()).add(into)
                stops.setdefault((into, w), set()).add(n)
    bad = 0
    for n, d in INDEX.items():
        if n.startswith((*SOFT, "x_screws")) or n in ANCHOR.values() or (chosen and n not in chosen):
            continue
        free, by = [], set()
        for w in DIRECTIONS:
            seen, todo = {n}, [n]
            while todo:
                for m in stops.get((todo.pop(), w), ()):
                    if m not in seen:
                        seen.add(m)
                        todo.append(m)
            by |= stops.get((n, w), set())
            if not seen & {ANCHOR[d["frame"]], "horn"}:
                free.append(w)
        verdict = "held" if not free else PRESSED.get(n, "")
        bad += not verdict
        print(f"{n:24} {verdict or 'LOOSE':38} {' '.join(free):12} by {', '.join(sorted(by))}")
    print("every part is held" if not bad else f"{bad} parts can fall off")
    sys.exit(bool(bad))
