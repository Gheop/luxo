"""Cherche les chevauchements entre pièces, au repos et sur toute la course des axes."""

import itertools
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from build123d import import_brep

import lampe

CACHE = lampe.ICI / ".cache"
INDEX = json.loads((CACHE / "index.json").read_text())
SEUIL = 3.0  # mm³ : en dessous, c'est un contact
POSES = {
    "repos": {}, "lacet +90": {"lacet": 90}, "épaule -35": {"epaule": -35}, "épaule +50": {"epaule": 50},
    "coude -35": {"coude": -35}, "coude +45": {"coude": 45}, "poignet -45": {"poignet": -45},
    "poignet +45": {"poignet": 45}, "roulis +80": {"roulis": 80}, "roulis -80": {"roulis": -80},
    "lit": {"epaule": 20, "coude": 15, "poignet": 25}, "se dresse": {"epaule": 25, "coude": -30, "poignet": 5},
}


def poses_gestes(n=12, ampleur=1.5):
    """Les n poses les plus éloignées les unes des autres dans tous les gestes, amplifiés comme au plus vif."""
    gestes = json.loads((lampe.ICI.parent / "animations" / "gestes.json").read_text())
    vues = {f"{g} {i}": [x * ampleur for x in im] for g, d in gestes["gestes"].items() for i, im in enumerate(d["images"])}
    pris, loin = [], {k: math.hypot(*v[1:4]) for k, v in vues.items()}
    while len(pris) < n:
        k = max(loin, key=loin.get)
        pris.append(k)
        loin = {q: min(x, math.dist(vues[q][1:4], vues[k][1:4])) for q, x in loin.items()}
    return {k: dict(zip(gestes["axes"], vues[k])) for k in pris}


def poses_coins():
    """Toutes les butées à la fois : le pire que la commande puisse demander."""
    L = lampe.LIMITES
    return {f"butées {e} {c} {p}": lampe.borne({"epaule": e, "coude": c, "poignet": p})
            for e in L["epaule"] for c in L["coude"] for p in L["poignet"]} | {
        f"coin du socle {e} {r}": lampe.borne({"lacet": 45, "epaule": e, "coude": 45, "poignet": 0, "roulis": r}) for e in (25, 44, 50) for r in (-40, 40)} | {
        f"dressée {p}": lampe.borne({"epaule": 44, "coude": -92, "poignet": p}) for p in (-40, 20, 65)}


if "tout" in sys.argv or __name__ == "__mp_main__":
    POSES |= poses_gestes() | poses_coins()
def poses_grille():
    """Toute la course par tiers, bornée : aucune pose intermédiaire ne doit coincer."""
    pas = lambda a: [a[0] + (a[1] - a[0]) * i / 3 for i in range(4)]  # noqa: E731
    L = lampe.LIMITES
    return {f"grille {e:.0f} {c:.0f} {p:.0f}": lampe.borne({"epaule": e, "coude": c, "poignet": p, "lacet": 45})
            for e in pas(L["epaule"]) for c in pas(L["coude"]) for p in pas(L["poignet"])}


if "grille" in sys.argv or __name__ == "__mp_main__":
    POSES |= poses_grille()
if "grille" in sys.argv:
    POSES = {"repos": {}} | poses_grille()
if "butées" in sys.argv:
    POSES = {"repos": {}} | poses_coins()

PERMIS = set()
PROCESSUS = 4                    # chacun garde les pièces en mémoire : à 20, 30 Go ne suffisent pas
_formes = {}


def solides(nom):
    if nom not in _formes:
        _formes[nom] = [(s, s.bounding_box()) for s in import_brep(CACHE / f"{nom}.brep").solids()]
    return _formes[nom]


def croise(a, b):
    return all(getattr(a.min, k) < getattr(b.max, k) - .01 and getattr(b.min, k) < getattr(a.max, k) - .01 for k in "XYZ")


def paire(args):
    pose, a, b = args
    rep = lampe.reperes(**POSES[pose])
    la, lb = rep[INDEX[a]["repere"]], rep[INDEX[b]["repere"]]
    rel = la.inverse() * lb
    total, ou = 0.0, None
    for sb, _ in solides(b):
        sb = rel * sb
        bb = sb.bounding_box()
        for sa, ba in solides(a):
            if not croise(ba, bb):
                continue
            try:
                i = sa & sb
                v = sum(s.volume for s in i.solids()) if i is not None else 0
            except Exception:  # noqa: BLE001
                continue
            if v > 0.3:
                total += v
                c = i.bounding_box()
                ou = tuple(round(x, 1) for x in (c.min.X, c.max.X, c.min.Y, c.max.Y, c.min.Z, c.max.Z))
    return pose, a, b, total, ou


def souple(args):
    """Le câble n'est dans aucune pièce : on refait son trajet à chaque pose."""
    from build123d import Cylinder, Plane, Vector
    pose, genre = args
    angles = POSES[pose] if genre == "bras" else {"lacet": pose}
    rep = lampe.reperes(**angles)

    def tube(a, b, r):
        a, b = Vector(*a), Vector(*b)
        return Plane((a + b) / 2, z_dir=b - a).location * Cylinder(r, (b - a).length)
    if genre == "bras":
        pts = [tuple((lampe.repere_gaine(r, angles, rep) * lampe.Pos(x, 0, z)).position) for r, x, z in lampe.CABLE_BRAS]
    else:
        pts = lampe.cable(pose)
    tubes = [tube(a, b, 3.3 if genre == "socle" else 3.0) for a, b in zip(pts, pts[1:])]
    vus = []
    for n in INDEX:
        inv = rep[INDEX[n]["repere"]].inverse()
        for t in tubes:
            t = inv * t
            bt = t.bounding_box()
            for s, bs in solides(n):
                if croise(bs, bt):
                    i = s & t
                    v = sum(x.volume for x in i.solids()) if i is not None else 0
                    if v > SEUIL:
                        vus.append((genre, pose, n, round(v)))
    return vus


if __name__ == "__main__":
    noms = list(INDEX)
    choix = {n for n in sys.argv[1:] if n in INDEX}                       # seulement les couples qui touchent ces pièces
    taches = []
    for a, b in itertools.combinations(noms, 2):
        if choix and not choix & {a, b}:
            continue
        ra, rb = INDEX[a]["repere"], INDEX[b]["repere"]
        if frozenset((a, b)) in PERMIS or (a.startswith("x_") and b.startswith("x_") and ra == rb == "roulis"):
            continue
        poses = ["repos"] if ra == rb else (list(POSES) if len(sys.argv) > 1 else ["repos"])
        taches += [(p, a, b) for p in poses]
    # Tri grossier par boîtes englobantes, avant de lancer les calculs exacts.
    grosses = {n: import_brep(CACHE / f"{n}.brep").bounding_box() for n in noms}
    from build123d import Box, Pos
    bt = {n: Pos(*b.center()) * Box(*b.size) for n, b in grosses.items()}
    utiles = []
    for p, a, b in taches:
        rep = lampe.reperes(**POSES[p])
        rel = rep[INDEX[a]["repere"]].inverse() * rep[INDEX[b]["repere"]]
        if croise(grosses[a], (rel * bt[b]).bounding_box()):
            utiles.append((p, a, b))
    print(len(taches), "couples,", len(utiles), "à calculer", flush=True)
    vus = {}
    with ProcessPoolExecutor(PROCESSUS, mp_context=get_context("spawn")) as ex:
        for p, a, b, v, ou in ex.map(paire, utiles, chunksize=4):
            if v > SEUIL:
                vus.setdefault((a, b), []).append((round(v, 1), p, ou))
    for (a, b), l in sorted(vus.items(), key=lambda x: -max(x[1])[0]):
        v, p, ou = max(l)
        print(f"{v:9.1f} mm³  {a} / {b}  [{p}{', +' + str(len(l) - 1) + ' poses' if len(l) > 1 else ''}]  dans le repère de {a} : {ou}")
    with ProcessPoolExecutor(PROCESSUS, mp_context=get_context("spawn")) as ex:
        essais = [(p, "bras") for p in POSES] + [(a, "socle") for a in (-90, -45, 0, 45, 90)]
        mous = [v for l in ex.map(souple, essais) for v in l]
    for v in mous:
        print("  ", *v)
    print(f"{len(essais)} trajets de câble, {len(mous)} contacts")
    print("AUCUN CHEVAUCHEMENT" if not vus and not mous else f"{len(vus)} couples se chevauchent")
