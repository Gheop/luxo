"""Couples aux servos et stabilité, calculés sur la vraie géométrie."""

import json
import math

from build123d import CenterOf, Vector, import_brep

import lampe

G = 9.81
CACHE = lampe.ICI / ".cache"
INDEX = json.loads((CACHE / "index.json").read_text())
# Masses des composants en grammes ; * = estimée, à peser à la réception.
ACHATS = {"x_servo_lacet": 55, "x_servo_epaule": 55, "x_servo_coude": 55, "x_servo_poignet": 55, "x_servo_roulis": 55,
          "x_raspberry_pi_5": 46, "x_respeaker_carte": 25, "x_respeaker_micros": 8, "x_adaptateur_servo": 15,
          "x_convertisseur_5v": 8, "x_haut_parleur": 125, "x_anneau_led": 20, "x_camera": 20}  # les 8 derniers : *
DENSITE = 1.27 * 0.75    # PETG, parois pleines et 25 % de remplissage : estimation
VISSERIE = 1.08          # vis, inserts et câbles, répartis
ORDRE = ["base", "lacet", "epaule", "coude", "poignet", "roulis"]


def masses():
    m = []
    for n, d in INDEX.items():
        f = import_brep(CACHE / f"{n}.brep")
        c = f.center(CenterOf.MASS) if len(f.solids()) < 5 else f.bounding_box().center()
        g = ACHATS.get(n) or d["volume_cm3"] * (7.85 if d["matiere"] == "acier" else DENSITE)
        m.append((n, d["repere"], g * VISSERIE, Vector(c)))
    return m


M = masses()


def etat(pose):
    rep = lampe.reperes(**pose)
    pts = [(r, g, (rep[r] * lampe.Pos(*c)).position) for _, r, g, c in M]
    tot = sum(g for _, g, _ in pts)
    cog = sum((p * g for _, g, p in pts), Vector()) / tot
    r = {}
    for axe in ("epaule", "coude", "poignet"):
        o = rep[axe].position
        r[axe] = sum(g * G * (p.X - o.X) for q, g, p in pts if ORDRE.index(q) >= ORDRE.index(axe)) / 1e6  # N·m
    return r, cog, tot


if __name__ == "__main__":
    g = json.loads((lampe.ICI.parent / "animations" / "gestes.json").read_text())
    poses = {"repos": {}}
    for n, d in g["gestes"].items():
        for i, im in enumerate(d["images"][::3]):
            poses[f"{n} {i * 3}"] = lampe.borne({a: 1.5 * x for a, x in zip(g["axes"], im)})
    for e in lampe.LIMITES["epaule"]:
        for c in lampe.LIMITES["coude"]:
            for p in lampe.LIMITES["poignet"]:
                poses[f"butées {e}/{c}/{p}"] = lampe.borne({"epaule": e, "coude": c, "poignet": p})
    calc = {n: (p, *etat(p)) for n, p in poses.items()}
    for r in ORDRE:
        print(f"  {r:8}{sum(m[2] for m in M if m[1] == r):7.0f} g")
    print(f"  total   {calc['repos'][3]:7.0f} g ; au repos, centre de gravité x = {calc['repos'][2].X:.0f}, z = {calc['repos'][2].Z:.0f} mm")
    for nom, choix in (("gestes", [n for n in calc if "but" not in n]), ("butées", [n for n in calc if "but" in n])):
        for a in ("epaule", "coude", "poignet"):
            n = max(choix, key=lambda n: abs(calc[n][1][a]))
            v = calc[n][1][a]
            print(f"  {nom} {a:8} pire {v / .0981:+5.1f} kg·cm ({n}), au repos {calc['repos'][1][a] / .0981:+5.1f}")
        x = [calc[n][2].X for n in choix]
        print(f"  {nom} : centre de gravité de {min(x):+.0f} à {max(x):+.0f} mm, les pieds sont à ±62")
