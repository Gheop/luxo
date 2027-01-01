"""Parts that run into each other, on varied poses, for one pattern and one head.

    cd ../cad && uv run --with numpy --with manifold3d --with trimesh --with networkx --with shapely python ../aluna/clashes.py [PATTERN HEAD]
"""

import itertools
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import manifold3d as mf
import numpy as np
import trimesh

import sheets
from sheets import l

import check

PATTERN, HEAD = sys.argv[1:3] if len(sys.argv) > 2 else ("smooth", "cone")
INDEX = {n: d for n, d in json.loads((sheets.CACHE / "index.json").read_text()).items() if d["pattern"] in (None, PATTERN) and (not d["heads"] or HEAD in d["heads"])}
POSES = {"rest": {}} | check.limit_poses() | check.gesture_poses() | {f"roll {r} {w}": l.clamp({"roll": r, "wrist": w}) for r in (-80, -40, 40, 80) for w in (-40, 0, 65)}
dice = random.Random(7)
POSES |= {f"random {i}": l.clamp({a: dice.uniform(*v) for a, v in l.LIMITS.items()}) for i in range(25)}
solids = {}


def load(n):
    if n not in solids:
        found = []
        for m in trimesh.load(sheets.CACHE / "meshes" / f"{n}.stl").split(only_watertight=True):
            if m.volume < 0:
                m.invert()
            found.append(mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32))))
        solids[n] = [x for x in found if not x.is_empty() and x.volume() > 20]
    return solids[n]


def matrix(location):
    t = location.wrapped.Transformation()
    return np.array([[t.Value(i, j) for j in range(1, 5)] for i in range(1, 4)])


def check_pose(name):
    frames = {k: matrix(v) for k, v in l.frames(**POSES[name]).items()}
    placed, found = {n: [q.transform(frames[d["frame"]]) for q in load(n)] for n, d in INDEX.items()}, []
    for x, y in itertools.combinations(INDEX, 2):
        if INDEX[x]["frame"] == INDEX[y]["frame"] and name != "rest" or ("screws" in x + y and "servo" in x + y):
            continue
        boxes = [(q, r, q.bounding_box(), r.bounding_box()) for q in placed[x] for r in placed[y]]
        v = sum(c for c in ((q ^ r).volume() for q, r, a, b in boxes if all(a[k] < b[k + 3] and b[k] < a[k + 3] for k in range(3))) if c > .3)
        if v > 1:
            found.append((x, y, v, name))
    return found


if __name__ == "__main__":
    worst = {}
    with ProcessPoolExecutor(4, mp_context=get_context("spawn"), initializer=sys.argv.__setitem__, initargs=(slice(1, None), [PATTERN, HEAD])) as pool:
        for x, y, v, name in itertools.chain.from_iterable(pool.map(check_pose, POSES)):
            if v > worst.get((x, y), (0,))[0]:
                worst[x, y] = (round(v, 1), name)
    print(PATTERN, HEAD, len(INDEX), "parts,", len(POSES), "poses,", len(worst), "clashes")
    for pair, (v, name) in sorted(worst.items(), key=lambda k: -k[1][0]):
        print(f"  {pair[0]} / {pair[1]}: {v} mm³, {name}")
