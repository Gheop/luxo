"""Build every part of Aluna: .cache/*.brep (checks), .cache/meshes (simulator) and ../simulator/aluna.json.

    cd ../cad && uv run python export.py && uv run --with numpy --with shapely python ../aluna/build.py
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from build123d import Compound, export_brep, export_stl

import heads
import patterns
import sheets


def write(name, frame, material, shape, used_by, pattern):
    shape = shape if isinstance(shape, Compound) else Compound(shape.wrapped)
    bought = name.startswith("x_")
    export_brep(shape, sheets.CACHE / f"{name}.brep")
    export_stl(shape, sheets.CACHE / "meshes" / f"{name}.stl", tolerance=.15 if bought else .04, angular_tolerance=.4 if bought else .12)
    return name, {"frame": frame, "material": material, "volume_cm3": round(shape.volume / 1000, 2), "solids": len(shape.solids()), "pattern": pattern, "heads": used_by}


def job(name):
    """One pattern, or `None` for the parts that do not depend on it."""
    if name is None:
        return [write(n, *v, None) for n, v in (sheets.parts() | heads.parts()).items()]
    return [write(f"{n}__{name}", *v, name) for n, v in (patterns.parts(name) | heads.pattern_parts(name)).items()]


if __name__ == "__main__":
    (sheets.CACHE / "meshes").mkdir(parents=True, exist_ok=True)
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        index = dict(sum(pool.map(job, [None, *patterns.NAMES]), []))
    (sheets.CACHE / "index.json").write_text(json.dumps(index, indent=1))
    shown = {"cable": [[f, [x, 0, round(z, 2)]] for f, x, z in sheets.CABLE], "x_moon": heads.X_MOON + sheets.T + 14,
             "parts": {n: [d["pattern"], d["heads"]] for n, d in index.items()}}
    (sheets.HERE.parent / "simulator" / "aluna.json").write_text(json.dumps(shown) + "\n")
    print(len(index), "parts")
