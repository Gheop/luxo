"""Build every part: .cache/*.brep (checks), stl/*.stl (printing), blender/meshes.

    uv run python export.py [PART ...]
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from build123d import Compound, Rot, export_brep, export_stl

import lamp

THREADED = ("light_plate", "camera_cover")     # a fine angle cuts their thread into a million triangles, for nothing
CACHE, STL, MESHES = lamp.HERE / ".cache", lamp.HERE / "stl", lamp.HERE / "blender" / "meshes"


def step(index):
    """Printed parts assembled in the rest pose, to open and measure in FreeCAD."""
    from build123d import export_step, import_brep
    frames, children = lamp.frames(), []
    for n, d in index.items():
        if not n.startswith("x_"):
            f = frames[d["frame"]] * import_brep(CACHE / f"{n}.brep")
            f.label = n
            children.append(f)
    export_step(Compound(label="lamp", children=children), lamp.HERE / "lamp.step")


def write(name):
    from build123d import import_brep
    shape = import_brep(CACHE / f"{name}.brep")
    purchased = name.startswith("x_")
    export_stl(shape, MESHES / f"{name}.stl", tolerance=0.15 if purchased else 0.05, angular_tolerance=0.4 if purchased else 0.3 if name in THREADED else 0.15)
    if not purchased:
        export_stl(shape, STL / f"{name}.stl", tolerance=0.02, angular_tolerance=0.2 if name in THREADED else 0.1)
    return name


if __name__ == "__main__":
    for d in (CACHE, STL, MESHES):
        d.mkdir(parents=True, exist_ok=True)
    parts = lamp.parts()
    chosen = sys.argv[1:] or list(parts)
    for d in (CACHE, STL, MESHES):                                    # parts that no longer exist in the model
        for f in d.glob("*.*"):
            if f.stem != "index" and f.stem not in parts:
                f.unlink()
    if "base_shell" in chosen:                                        # a corner of the base, upside down as printed: try the vents on it first
        (STL / "test").mkdir(exist_ok=True)
        corner = parts["base_shell"][2] & lamp.block(-94, -38, 38, 94, 14, 60)
        export_stl(Rot(180, 0, 0) * corner, STL / "test" / "vent_corner.stl", tolerance=0.02, angular_tolerance=0.1)
        for name, shape in lamp.clip_test().items():                  # a corner of the base, its clip and the two kinds of feet
            export_stl(shape, STL / "test" / f"{name}.stl", tolerance=0.02, angular_tolerance=0.1)
        export_stl(lamp.insert_test(), STL / "test" / "insert_test.stl", tolerance=0.02, angular_tolerance=0.1)
    if "lampshade" in chosen:
        (STL / "test").mkdir(exist_ok=True)
        for name, shape in lamp.bayonet_test().items():               # the lock between the shade and the rear shell
            export_stl(shape, STL / "test" / f"{name}.stl", tolerance=0.02, angular_tolerance=0.1)
    for n in chosen:                                                  # a floating piece would print as a loose crumb
        pieces = {"feet": 4}.get(n, 2 if n.startswith(("caps_shoulder", "caps_upper_arm")) else 1)
        if not n.startswith("x_") and len(parts[n][2].solids()) != pieces:
            sys.exit(f"{n}: {len(parts[n][2].solids())} separate pieces instead of {pieces}")
    for n in chosen:
        export_brep(Compound(parts[n][2].wrapped), CACHE / f"{n}.brep")
    index = {n: {"frame": r, "material": m, "volume_cm3": round(f.volume / 1000, 2)} for n, (r, m, f) in parts.items()}
    (CACHE / "index.json").write_text(json.dumps(index, indent=1))
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as p:
        print(len(list(p.map(write, chosen))), "parts written")
    step(index)
