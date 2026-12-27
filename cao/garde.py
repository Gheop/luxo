"""Distance entre la tête et le socle sur toute la course permise, rotations de la base et de la tête comprises.

    uv run python garde.py

Échoue si la tête passe à moins de 5 mm. verifie.py contrôle les pièces exactes, mais sur quelques dizaines de poses.
"""
import sys
from math import radians

import lampe as l
import numpy as np


def tourne(axe, a):
    c, s, o, u = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a)
    m = [[c, o, s], [o, u, o], [-s, o, c]] if axe == "y" else [[c, -s, o], [s, c, o], [o, o, u]]
    return np.moveaxis(np.array(m), (0, 1), (-2, -1))


TOUR = np.radians(np.arange(0, 360, 10))
TETE = np.array([(x, r * np.cos(a), l.Z_TETE + r * np.sin(a)) for x, r in [(-47, 19.6), *l.PROFIL] for a in TOUR])
DEMI, HAUT = l.BASE / 2, l.Z_PONT + 0.3


def garde(lacet, epaule, coude, poignet, roulis):
    """Distance signée (mm) de la tête au socle, un pavé à coins ronds ; négative s'ils se touchent."""
    lacet, epaule, coude, poignet, roulis = (np.radians(np.asarray(v, float)) for v in (lacet, epaule, coude, poignet, roulis))
    a = tourne("z", lacet) @ tourne("y", epaule - radians(l.A_BAS))
    b = a @ tourne("y", coude + radians(l.A_BAS - l.A_HAUT))
    c = b @ tourne("y", poignet + radians(l.A_HAUT)) @ tourne("z", roulis)
    o = np.array([0, 0, l.EPAULE[1]]) + a @ np.array([l.L_BAS, 0, 0]) + b @ np.array([l.L_HAUT, 0, 0])
    q = np.einsum("...ij,kj->...ki", c, TETE) + o[..., None, :]
    xy = np.abs(q[..., :2])
    d = np.maximum(xy - (DEMI - l.R_BASE), 0)
    h = np.maximum(np.hypot(d[..., 0], d[..., 1]) - l.R_BASE, np.minimum(xy.max(-1) - DEMI, 0))
    v = q[..., 2] - HAUT
    return np.where((h < 0) & (v < 0), np.maximum(h, v), np.hypot(np.maximum(h, 0), np.maximum(v, 0))).min(-1)


if __name__ == "__main__":
    e, c, p = (x.ravel() for x in np.meshgrid(*(np.linspace(*l.LIMITES[k], 15) for k in ("epaule", "coude", "poignet")), indexing="ij"))
    c = np.clip(c, l.MIN_EPAULE_COUDE - e, l.MAX_EPAULE_COUDE - e)                         # mêmes règles que lampe.borne
    p = np.minimum(p, np.minimum(l.MAX_COUDE_POIGNET - c, l.MAX_PLONGEE - e - c))
    pire = min((garde(np.full(e.shape, la), e, c, p, np.full(e.shape, r)).min(), la, r) for la in range(0, 91, 9) for r in range(-80, 81, 10))
    print(f"{e.size * 11 * 17} poses, la tête reste à {pire[0]:.1f} mm du socle (pire : base {pire[1]}°, tête {pire[2]}°)")
    sys.exit(int(pire[0] < 5))
