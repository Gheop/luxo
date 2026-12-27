"""Collisions entre toutes les pièces, sur les maillages réels et des poses tirées au hasard dans la course permise.

    uv run --with python-fcl --with trimesh python balayage.py [secondes par processus]

Deux pièces voisines ne dépendent que d'un axe : on le parcourt par pas de 0,5°. Les autres couples, et la gaine,
sont essayés sur des poses au hasard, dont une bonne part poussée aux butées.
"""
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import fcl
import lampe as l
import numpy as np
import trimesh

CHAINE = ["base", "lacet", "epaule", "coude", "poignet", "roulis"]
R_GAINE = 3.0                                                         # la tresse s'écrase un peu : Ø 6 au lieu de 6,6


def tf(loc):
    m = loc.wrapped.Transformation()
    a = np.array([[m.Value(i, j) for j in range(1, 5)] for i in range(1, 4)])
    return fcl.Transform(a[:, :3], a[:, 3])


def bvh(maille):
    b = fcl.BVHModel()
    b.beginModel(len(maille.vertices), len(maille.faces))
    b.addSubModel(maille.vertices, maille.faces)
    b.endModel()
    return b


def touche(a, b):
    return fcl.collide(a, b, fcl.CollisionRequest(), fcl.CollisionResult()) > 0


def charge():
    reperes = {n: r for n, (r, _, _) in l.pieces().items()}
    par = {c: {} for c in CHAINE}
    for n, r in reperes.items():
        par[r][n] = trimesh.load(l.ICI / "blender" / "maillages" / f"{n}.stl")
    return par


def borne_ok(p):
    q = l.borne(p)
    return {a: q[a] for a in l.LIMITES}


def voisins(par):
    """Chaque axe seul, pas de 0,5°. Les pièces déjà en contact au repos sont les ajustements voulus (roulements, vis)."""
    vus, essais = {}, 0
    for i, axe in enumerate(CHAINE[1:]):
        a, b = par[CHAINE[i]], par[axe]
        oa = {n: fcl.CollisionObject(bvh(m)) for n, m in a.items()}
        ob = {n: fcl.CollisionObject(bvh(m)) for n, m in b.items()}

        def place(x):
            rep = l.reperes(**{axe: float(x)})
            for os, c in ((oa, CHAINE[i]), (ob, axe)):
                t = tf(rep[c])
                for o in os.values():
                    o.setTransform(t)
        place(0)
        couples = [(n, m) for n in oa for m in ob if not touche(oa[n], ob[m])]
        voulus = [(n, m) for n in oa for m in ob if (n, m) not in couples]
        print(f"  {axe} : {len(couples)} couples, ajustés au repos : {', '.join('/'.join(v) for v in voulus) or 'aucun'}")
        lo, hi = l.LIMITES[axe]
        for x in np.arange(lo, hi + 0.01, 0.5):
            place(x)
            essais += 1
            for n, m in couples:
                if touche(oa[n], ob[m]):
                    vus.setdefault((n, m), []).append(float(x))
    return essais, vus


def hasard(args):
    graine, duree = args
    g = np.random.default_rng(graine)
    par = charge()
    blocs = {c: fcl.CollisionObject(bvh(trimesh.util.concatenate(list(ms.values())))) for c, ms in par.items()}
    detail = {n: (c, bvh(m)) for c, ms in par.items() for n, m in ms.items()}
    loin = [(a, b) for i, a in enumerate(CHAINE) for b in CHAINE[i + 2:]]
    fin, n, vus, gaine = time.time() + duree, 0, [], []
    while time.time() < fin:
        p = {}
        for a, (lo, hi) in l.LIMITES.items():
            x = g.uniform(lo, hi)
            p[a] = float(g.choice([lo, hi]) if g.random() < 0.25 else x)
        p = borne_ok(p)
        rep = l.reperes(**p)
        for c, o in blocs.items():
            o.setTransform(tf(rep[c]))
        n += 1
        for a, b in loin:
            if touche(blocs[a], blocs[b]):
                noms = [(x, y) for x, (cx, mx) in detail.items() if cx == a for y, (cy, my) in detail.items() if cy == b
                        and touche(fcl.CollisionObject(mx, tf(rep[a])), fcl.CollisionObject(my, tf(rep[b])))]
                vus.append((p, noms))
        q = [np.array(tuple((l.repere_gaine(r, p, rep) * l.Pos(x, 0, z)).position)) for r, x, z in l.CABLE_BRAS]
        for i, (u, v) in enumerate(zip(q, q[1:])):
            d = v - u
            h = np.linalg.norm(d)
            o = fcl.CollisionObject(fcl.Cylinder(R_GAINE, h), fcl.Transform(trimesh.geometry.align_vectors([0, 0, 1], d / h)[:3, :3], (u + v) / 2))
            for c, b in blocs.items():
                if touche(o, b):
                    gaine.append((p, i, c))
    return n, vus, gaine


if __name__ == "__main__":
    duree = float(sys.argv[1]) if len(sys.argv) > 1 else 40
    n, vus = voisins(charge())
    print(f"axe par axe : {n} positions, {len(vus)} couples se touchent")
    for k, x in vus.items():
        print("  ", *k, f"de {min(x)}° à {max(x)}°")
    with ProcessPoolExecutor(10, mp_context=get_context("spawn")) as ex:
        r = list(ex.map(hasard, [(g, duree) for g in range(10)]))
    touches, gaine = [v for x in r for v in x[1]], [v for x in r for v in x[2]]
    print(f"au hasard : {sum(x[0] for x in r)} poses, {len(touches)} collisions, {len(gaine)} contacts de gaine")
    compte = {}
    for p, noms in touches:
        for k in noms or [("?", "?")]:
            compte.setdefault(k, []).append(p)
    for p, i, c in gaine:
        compte.setdefault(("gaine", f"segment {i} / {c}"), []).append(p)
    for k, ps in sorted(compte.items(), key=lambda t: -len(t[1])):
        print("  ", *k, len(ps), {a: (round(min(p[a] for p in ps)), round(max(p[a] for p in ps))) for a in l.LIMITES})
    sys.exit(int(bool(vus or touches or gaine)))
