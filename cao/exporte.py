"""Fabrique toutes les pièces : .cache/*.brep (vérification), stl/*.stl (impression), blender/maillages."""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from build123d import Compound, export_brep, export_stl

import lampe

CACHE, STL, MAIL = lampe.ICI / ".cache", lampe.ICI / "stl", lampe.ICI / "blender" / "maillages"


def step(index):
    """Les pièces imprimées assemblées au repos, pour les ouvrir et les coter dans FreeCAD."""
    from build123d import export_step, import_brep
    rep, enfants = lampe.reperes(), []
    for n, d in index.items():
        if not n.startswith("x_"):
            f = rep[d["repere"]] * import_brep(CACHE / f"{n}.brep")
            f.label = n
            enfants.append(f)
    export_step(Compound(label="lampe", children=enfants), lampe.ICI / "lampe.step")


def ecrit(nom):
    from build123d import import_brep
    forme = import_brep(CACHE / f"{nom}.brep")
    achat = nom.startswith("x_")
    export_stl(forme, MAIL / f"{nom}.stl", tolerance=0.15 if achat else 0.05, angular_tolerance=0.4 if achat else 0.15)
    if not achat:
        export_stl(forme, STL / f"{nom}.stl", tolerance=0.02, angular_tolerance=0.1)
    return nom


if __name__ == "__main__":
    for d in (CACHE, STL, MAIL):
        d.mkdir(parents=True, exist_ok=True)
    tout = lampe.pieces()
    choix = sys.argv[1:] or list(tout)
    for d in (CACHE, STL, MAIL):                                      # pièces disparues du modèle
        for f in d.glob("*.*"):
            if f.stem != "index" and f.stem not in tout:
                f.unlink()
    for n in choix:
        export_brep(Compound(tout[n][2].wrapped), CACHE / f"{n}.brep")
    index = {n: {"repere": r, "matiere": m, "volume_cm3": round(f.volume / 1000, 2)} for n, (r, m, f) in tout.items()}
    (CACHE / "index.json").write_text(json.dumps(index, indent=1))
    with ProcessPoolExecutor(8, mp_context=get_context("spawn")) as p:
        print(len(list(p.map(ecrit, choix))), "pièces écrites")
    step(index)
