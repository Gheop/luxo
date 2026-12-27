"""Maquette cotée de la lampe. Unités : mm. Table en z = 0, la lampe regarde vers +X.

Chaque pièce est dessinée dans le repère de son articulation (voir REPERES), pour que la pose
ne change jamais les pièces. Les entraxes et la hauteur de l'épaule sont ceux de la lampe
d'Autonomous (Apache-2.0) : ses animations restent utilisables.
"""

import math
import sys
from pathlib import Path

from build123d import (Align, Axis, Box, Compound, Cone, Cylinder, Location, Plane, Polyline, Pos, Rot, Sphere, Spline,
                       Line, export_step, export_stl, extrude, fillet, import_brep, make_face, revolve,
                       RectangleRounded, Circle, Rectangle)

ICI = Path(__file__).resolve().parent
BAS = (Align.CENTER, Align.CENTER, Align.MIN)

# --- Cotes de référence -------------------------------------------------------------------
EPAULE = (0.0, 96.76)            # x, z
COUDE = (-95.12, 195.38)
POIGNET = (-22.40, 261.23)
L_BAS = math.dist(EPAULE, COUDE)       # 137,0
L_HAUT = math.dist(COUDE, POIGNET)     # 98,1
A_BAS = math.degrees(math.atan2(COUDE[1] - EPAULE[1], COUDE[0] - EPAULE[0]))
A_HAUT = math.degrees(math.atan2(POIGNET[1] - COUDE[1], POIGNET[0] - COUDE[0]))

# Servo ST3215, plan Waveshare : axe à 10,11 du bord, corps de 45,22 × 24,72, palonniers à ±18,53
S_AV, S_AR, S_L, FACE = 10.11, 35.11, 24.72, 18.525
FACE_G = 18.72                   # le palonnier entraîné dépasse de 0,2 mm de plus que l'autre
JEU = 0.25                       # jeu d'impression autour des composants
VIS = 14 / 2                     # rayon de perçage des palonniers (4 × M3)
# Roulement 6804 : 20 × 32 × 7
RI, RE, RL = 10.0, 16.0, 7.0
Y_ROUL = 17.8                    # début du roulement ; il finit à 24,8
Y_CORPS = 24.8                   # demi-largeur de la colonne et du bras haut
Y_PLAT, E_PLAT = 25.3, 5.4       # plaques du bras bas
R_CORPS = 20.5                   # demi-hauteur des corps autour des roulements

BASE, R_BASE, E_BASE = 186.0, 30.0, 3.0
Z_FOND, Z_PONT = 6.0, 58.7
Z_BUTEE, H_BUTEE = 49.7, 5.04     # butée AXK4565 : 45 × 65, 3 mm + 2 rondelles de 1 mm
R_CUVETTE = 34.6
MICROS = (-52.5, -52.5)
HP = (56.0, -56.0)
Z_CARTES = 24.4                  # dessous des circuits imprimés

Z_PALONNIER_TETE = 44.0          # au-dessus de l'axe du poignet
Z_TETE = Z_PALONNIER_TETE + FACE # axe optique

# Courses permises, en degrés autour du repos. Vérifiées sans collision par verifie.py.
LIMITES = {"lacet": (-90, 90), "epaule": (-22, 50), "coude": (-92, 45), "poignet": (-40, 65), "roulis": (-80, 80)}
MIN_EPAULE_COUDE = -57           # bras haut à 9° au-delà de la verticale : plus loin, la lampe pencherait en arrière
MAX_EPAULE_COUDE = 70            # sinon, base tournée de 45°, l'abat-jour entre dans un coin du socle (voir garde.py)
MAX_COUDE_POIGNET, MAX_PLONGEE = 60, 95  # au-delà, l'abat-jour touche les bras ou le socle


def cyl_y(r, y0, y1, x=0.0, z=0.0):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))


def cyl_x(r, x0, x1, y=0.0, z=0.0):
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))


def cyl_z(r, z0, z1, x=0.0, y=0.0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, abs(z1 - z0))


def boite(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def prisme(cote, rayon, z0, z1):
    return Pos(0, 0, z0) * extrude(RectangleRounded(cote, cote, rayon), z1 - z0)


def percages(n=4, r=VIS, phase=0):
    return [(r * math.cos(math.radians(phase + 360 * i / n)), r * math.sin(math.radians(phase + 360 * i / n)))
            for i in range(n)]


def logement_servo(entree):
    """Tunnel où le servo glisse, axe de sortie Y, corps vers +X. entree = "avant" (côté axe) ou "arriere".

    Les palonniers se montent ensuite par les côtés, à travers le logement du roulement.
    """
    x0, x1 = (-60, S_AR + JEU) if entree == "avant" else (-S_AV - JEU, 120)
    g0, g1 = (-60, S_AR + JEU) if entree == "avant" else (-9.6, 120)
    return (boite(x0, x1, -16.8, 16.8, -S_L / 2 - JEU, S_L / 2 + JEU) + boite(g0, g1, -19.4, 19.4, -9.8, 9.8)
            + cyl_y(10.6, -Y_CORPS - 1, Y_CORPS + 1))


def vis_servo(tout=False):
    """Vis M2 à travers les flancs, dans les trous du servo. Le corps n'est pas symétrique : 29,0 à gauche, 32,75 à droite."""
    v = None
    for y, xs in ((1, (29.0, 8.3)), (-1, (32.75, 8.3))):
        for x in xs if tout else xs[:1]:             # ceux de 8,3 mm sont sous les roulements
            for z in (-10.2, 10.2):
                t = cyl_y(1.1, y * 15, y * 40, x, z) + cyl_y(2.2, y * 19.6, y * 40, x, z)
                v = t if v is None else v + t
    return v


def alesages_roulements():
    return cyl_y(RE + 0.05, Y_ROUL - 0.1, Y_CORPS + 1) + cyl_y(RE + 0.05, -Y_CORPS - 1, -Y_ROUL + 0.1)


def adoucit(piece, aretes, rayons=(3.0, 2.0, 1.2)):
    """Arrondit ce que le noyau accepte, en essayant le plus grand rayon d'abord."""
    for r in rayons:
        try:
            p = fillet(aretes, r)
            if p.is_valid and len(p.solids()) == 1:
                return p
        except Exception:  # noqa: BLE001, S110
            pass
    print("arrondi refusé", len(aretes))
    return piece


# --- Socle --------------------------------------------------------------------------------
def socle():
    s = prisme(BASE, R_BASE, Z_FOND + 3, Z_PONT)
    s = fillet(s.faces().sort_by(Axis.Z)[-1].edges(), 4)
    s -= prisme(BASE - 2 * E_BASE, R_BASE - E_BASE, 0, Z_PONT - E_BASE)
    s += cyl_z(R_CUVETTE + 2.4, Z_BUTEE - 3, Z_PONT - 1)
    s -= cyl_z(R_CUVETTE, Z_BUTEE, Z_PONT + 1)
    s -= cyl_z(22.7, 0, Z_BUTEE + 1) + boite(15, 36, -10, 10, 40, Z_BUTEE - 1.4)  # prise du servo de lacet
    for x in (-42, 43):                                              # fixation du berceau de lacet
        for y in (-12, 12):
            s += cyl_z(4.2, Z_BUTEE - 3, Z_PONT - 1, x, y)
            s -= cyl_z(2.1, Z_BUTEE - 4, Z_BUTEE + 3, x, y)
    for x in (-75, 75):                                              # vis du fond
        for y in (-75, 75):
            pied = cyl_z(4.5, Z_FOND + 3, 19, x, y) + Pos(x, y, 19) * Cone(4.5, 0.2, 5, align=BAS)
            coin = boite(min(x, x * 1.3), max(x, x * 1.3), min(y, y * 1.3), max(y, y * 1.3), Z_FOND + 3, 19)
            s += pied + (coin & prisme(BASE - 1, R_BASE - .5, 0, 60))
            s -= cyl_z(2.1, 0, Z_FOND + 10, x, y)
    # Micros : 4 évents au droit des capsules, 3 colonnettes pour la carte
    mx, my = MICROS
    for dx, dy in percages(r=22 * math.sqrt(2)):
        s -= cyl_z(1.25, 40, 70, mx + dx, my + dy)
    for a in (45, 165, 285):
        px, py = mx + 31.25 * math.cos(math.radians(a)), my + 31.25 * math.sin(math.radians(a))
        s += cyl_z(3.0, Z_PONT - E_BASE - 1.6, Z_PONT - 1, px, py)
        s -= cyl_z(1.25, Z_PONT - E_BASE - 2, Z_PONT - 1.2, px, py)
    # Grille du haut-parleur, percée en couronnes
    hx, hy = HP
    s -= cyl_z(1.4, 40, 70, hx, hy)
    for r, n in ((5, 6), (10, 12), (15, 18), (20, 24)):
        for x, y in percages(n, r):
            s -= cyl_z(1.4, 40, 70, hx + x, hy + y)
    for a in (45, 225):                                              # vis du haut-parleur
        px, py = hx + 30.0 * math.cos(math.radians(a)), hy + 30.0 * math.sin(math.radians(a))
        s += cyl_z(3.2, Z_PONT - E_BASE - 1.5, Z_PONT - 1, px, py)
        s -= cyl_z(1.25, Z_PONT - E_BASE - 2, Z_PONT - 1.2, px, py)
    # Face arrière : prise 12 V, interrupteur, coupure micro et caméra
    s -= cyl_x(4.1, -100, -80, 0, 30)
    s -= boite(-100, -80, 14, 33.2, 23.5, 36.5)
    s -= cyl_x(3.1, -100, -80, -18, 30)
    for y in range(36, 81, 6):                                       # aération du Raspberry Pi
        s -= boite(80, 100, y, y + 2.6, 18, 46)
        s -= boite(-100, -80, y, y + 2.6, 18, 46)
    return s


def fond():
    f = prisme(BASE - 0.4, R_BASE - 0.2, Z_FOND, Z_FOND + 3)
    for x in (-75, 75):
        for y in (-75, 75):
            f -= cyl_z(1.7, 0, 20, x, y) + cyl_z(3.1, 0, Z_FOND + 1.6, x, y)
    for cy in (-57.5, 57.5):                                          # cadres du lest : 2 fers plats 40 × 5 × 150
        cadre = boite(-67, 67, cy - 22.2, cy + 22.2, Z_FOND + 3, 19) - boite(-66, 66, cy - 20.3, cy + 20.3, 0, 30)
        cadre -= boite(-50, 50, cy - 30, cy + 30, Z_FOND + 3, 30)
        f += cadre
    f += boite(47.4, 77.6, -22.6, 32.6, Z_FOND + 2, 13) - boite(49, 76, -21, 31, Z_FOND + 3, 20)   # bac du convertisseur 5 V
    f -= boite(40, 90, -4, 14, Z_FOND + 3, 20)
    return f


def platine_pi():
    """Se pose sur le lest ; porte le Raspberry Pi 5 (trous 58 × 49)."""
    p = boite(-64, 40, 31, 84, 19.2, 21.2)
    for x in (-57 + 3.5, -57 + 61.5):
        for y in (29.6 + 3.5, 29.6 + 52.5):
            p += cyl_z(3, 19.2, Z_CARTES, x, y)
            p -= cyl_z(1.05, 19.2, 30, x, y)
    return p - boite(-44, -6, 42, 74, 0, 30)


def platine_audio():
    """Carte reSpeaker, adaptateur des servos et convertisseur 5 V."""
    p = boite(-82, 27, -84, -34, 19.2, 21.2) & prisme(BASE - 8, R_BASE - 4, 0, 60)
    for x in (-42.5 - 31.25, -42.5 + 31.25):
        for y in (-58 - 22.1, -58 + 22.1):
            p += cyl_z(3, 19.2, Z_CARTES, x, y)
            p -= cyl_z(1.25, 19.2, 30, x, y)
    for x, y in ((-2.5, -80), (23.5, -80), (-2.5, -45), (23.5, -45)):  # adaptateur : tenu par 4 griffes
        p += cyl_z(2.6, 19.2, Z_CARTES, x, y)
    return p - boite(-62, -22, -74, -44, 0, 30) - boite(-100, -69.5, -100, -69.5, 0, 40)


def berceau_lacet():
    """Suspendu sous le pont, serre le servo de lacet par le dessous."""
    z = Z_BUTEE - FACE_G
    b = boite(-S_AV - 3.2, S_AR + 3.2, -S_L / 2 - 3.2, S_L / 2 + 3.2, z - 18.6, Z_BUTEE - 3.1)
    b += boite(-47, 48, -16.6, 16.6, Z_BUTEE - 7, Z_BUTEE - 3.1)
    b -= boite(-S_AV - JEU, S_AR + JEU, -S_L / 2 - JEU, S_L / 2 + JEU, z - 16.5, 60)
    b -= cyl_z(11, 0, 60) + boite(4, S_AR - 4, -9.6, 9.6, 0, 60)
    b -= boite(S_AR - 12, S_AR + 10, -8, 8, 0, Z_BUTEE - 9)           # passage du câble servo
    # Le câble tourne avec le plateau autour du flanc arrière : rien au-dessus de z = 29,5 de ce côté.
    b -= boite(-60, 14, S_L / 2 + JEU, 30, 29.5, 60) + boite(-60, 14, -30, -S_L / 2 - JEU, 29.5, 60) + boite(-60, -S_AV - JEU, -30, 30, 29.5, 60)
    for s in (-1, 1):
        b += boite(-47, -12, min(s * 10, s * 16.6), max(s * 10, s * 16.6), 23.5, 29.5) + boite(-47, -37, min(s * 7.4, s * 16.6), max(s * 7.4, s * 16.6), 23.5, Z_BUTEE - 3.1)
        b -= cyl_z(3.2, 0, Z_BUTEE - 8, -42, s * 12)
    for x in (-42, 43):
        for y in (-12, 12):
            b -= cyl_z(1.7, 0, 60, x, y)
    return b


# --- Pivot et colonne d'épaule ------------------------------------------------------------
def plateau():
    p = cyl_z(R_CUVETTE - 0.6, Z_BUTEE + H_BUTEE, Z_PONT) + cyl_z(10.4, Z_BUTEE + 0.02, Z_PONT)
    p += cyl_z(22.35, Z_BUTEE + 0.6, Z_PONT) - cyl_z(19.6, Z_BUTEE, Z_BUTEE + H_BUTEE)
    for x, y in percages():
        p -= cyl_z(1.7, 40, 70, x, y) + cyl_z(3.1, Z_PONT - 3.4, 70, x, y)
    for x in (-26, 26):
        for y in (-13, 13):
            p -= cyl_z(2.1, 50, 70, x, y)
    return p - boite(-21, -11.5, -7, 7, 40, 70)


def colonne():
    """D'un bloc. Le servo d'épaule entre par le dessous, avant de visser le plateau."""
    ze = EPAULE[1]
    c = boite(-R_CORPS, R_CORPS, -Y_CORPS, Y_CORPS, Z_PONT + 0.05, ze) + cyl_y(R_CORPS, -Y_CORPS, Y_CORPS, 0, ze)
    c = adoucit(c, [e for e in c.edges() if abs(abs(e.center().Y) - Y_CORPS) < 0.01 and e.center().Z > Z_PONT + 1])
    c += Pos(0, 0, Z_PONT + 0.05) * extrude(RectangleRounded(61, 34, 5), 4) & cyl_z(33.8, 0, 70)
    c -= Pos(0, 0, ze) * (Rot(0, 90, 0) * (logement_servo("arriere") + vis_servo()) + alesages_roulements())
    for x in (-26, 26):
        for y in (-13, 13):
            c -= cyl_z(1.7, 50, 70, x, y) + cyl_z(3.0, Z_PONT + 3, 75, x, y)
    return c - boite(-R_CORPS - 12, -8, -7, 7, 50, 69)               # sortie des câbles vers le bras


Z_TUNNEL = 11.4
Z_GAINE = 15.7                   # dans le bras haut, juste au-dessus des servos
GAINE_HAUT = [(15, 27), (28, Z_GAINE), (55, Z_GAINE), (61, 27)]
# Parcours de la gaine : (repère, x, z). « coude*0.5 » : repère centré sur le coude et tourné de la moitié
# de son angle ; la gaine s'enroule ainsi autour de l'articulation au lieu de couper à travers.
CABLE_BRAS = [("lacet", -17, 60), ("lacet", -31, 70), ("epaule", 14, 38), ("epaule", 24, 20), ("epaule", 32, Z_TUNNEL), ("epaule", 56, Z_TUNNEL),
              ("epaule", 80, Z_TUNNEL), ("epaule", 93, 20), ("epaule", 110, 32), ("coude*0", 0, 36), ("coude*0.2", 0, 37), ("coude*0.4", 0, 38),
              ("coude*0.6", 0, 38), ("coude*0.8", 0, 37), ("coude", 0, 35)] + [("coude", x, z) for x, z in GAINE_HAUT] + [
              ("roulis", -68, Z_TETE - 28), ("roulis", -64, Z_TETE - 11), ("roulis", -41, Z_TETE - 11)]


def repere_gaine(nom, pose, rep):
    if "*" not in nom:
        return rep[nom]
    part = float(nom.split("*")[1])
    return rep["epaule"] * Pos(L_BAS, 0, 0) * Rot(0, part * (A_BAS - A_HAUT + pose.get("coude", 0)), 0)


def cable(lacet=0.0):
    """Axe de la gaine (Ø 6,6) du socle à la colonne ; elle se tord de moitié entre le fixe et le tournant."""
    r = lambda rayon, a, z: (-rayon * math.cos(math.radians(a)), -rayon * math.sin(math.radians(a)), z)  # noqa: E731
    return [(-20, 0, 24), r(20.0, 0.25 * lacet, 33), r(19.6, 0.7 * lacet, 40), r(17.6, 0.95 * lacet, 46), r(16.6, lacet, 51), r(16.6, lacet, 59)]


# --- Bras bas : un seul bloc (repère : épaule, +X vers le coude) -----------------------------
E_COLLERETTE, R_COLLERETTE, C_CARRE = 1.5, 13.5, 21.0
CORPS_BRAS = (25.0, 87.0)


def bras_bas():
    """Deux flancs et un corps creux où passent les câbles. S'imprime sur la tranche, flancs verticaux.

    Les moyeux sont rapportés : d'un seul tenant, le bras ne pourrait pas s'enfiler sur les roulements.
    """
    y1 = Y_PLAT + E_PLAT
    contour = boite(0, L_BAS, -y1, y1, -R_CORPS, R_CORPS) + cyl_y(R_CORPS, -y1, y1) + cyl_y(R_CORPS, -y1, y1, L_BAS)
    contour = adoucit(contour, [e for f in (contour.faces().sort_by(Axis.Y)[0], contour.faces().sort_by(Axis.Y)[-1]) for e in f.edges()], (2.4, 1.6))
    b = contour - boite(-50, 200, -Y_PLAT, Y_PLAT, -60, 60)
    # Pavé arrondi, assez court pour que le bras haut se referme sans qu'on ait à l'entailler.
    x0, x1 = CORPS_BRAS
    b += Pos((x0 + x1) / 2, 0, 0) * Rot(90, 0, 0) * Pos(0, 0, -Y_PLAT - 0.5) * extrude(RectangleRounded(x1 - x0, 35, 14), 2 * Y_PLAT + 1)
    m = (x0 + x1) / 2
    b -= boite(m - 12, m + 12, -40, 40, -5, 5) + cyl_y(5, -40, 40, m - 12) + cyl_y(5, -40, 40, m + 12)   # ovale, vide de part en part
    b -= cyl_x(4.2, x0 - 5, x1 + 5, 0, Z_TUNNEL)                      # la gaine passe derrière l'ovale, invisible
    for a, c in (((32, Z_TUNNEL), (24, 20)), ((80, Z_TUNNEL), (93, 20))):   # bouches taillées dans l'axe de la gaine
        b -= Plane((a[0], 0, a[1]), z_dir=(c[0] - a[0], 0, c[1] - a[1])).location * Cylinder(4.2, 25, align=BAS) + Pos(a[0], 0, a[1]) * Sphere(4.2)
    for x in (0, L_BAS):
        for s in (-1, 1):
            b -= cyl_y(R_COLLERETTE + 0.12, s * (y1 - E_COLLERETTE), s * (y1 + 1), x)
            b -= cyl_y(RI + 0.15, s * (Y_PLAT - 1), s * (y1 + 1), x)
            p = extrude(RectangleRounded(C_CARRE + 0.2, C_CARRE + 0.2, 4), 1.7)
            b -= Pos(x, s * (y1 - E_COLLERETTE), 0) * Rot(90 * s, 0, 0) * p
    return b


def moyeu(cote=1):
    """Entre par l'extérieur : collerette à fleur, carré qui transmet le couple, axe dans le roulement jusqu'au palonnier."""
    y1 = Y_PLAT + E_PLAT
    m = cyl_y(R_COLLERETTE, y1 - E_COLLERETTE, y1)
    m += Pos(0, y1 - E_COLLERETTE + 0.01, 0) * Rot(90, 0, 0) * extrude(RectangleRounded(C_CARRE, C_CARRE, 4), 1.6)
    m += cyl_y(RI - 0.06, (FACE_G if cote > 0 else FACE) + 0.05, y1 - 2)
    for x, z in percages(phase=45):
        m -= cyl_y(1.7, 0, 60, x, z) + cyl_y(3.1, y1 - 3.4, 60, x, z)
    m -= cyl_y(3.2, 0, FACE + 1.2)
    return m if cote > 0 else m.mirror(Plane.XZ)


# --- Bras haut (repère : coude, +X vers le poignet) ----------------------------------------
X_FIN = L_HAUT - 15.5


def bras_haut():
    """D'un bloc. Le servo de coude entre par l'arrière (fermé par le talon), celui de poignet par l'avant."""
    b = boite(0, X_FIN, -Y_CORPS, Y_CORPS, -R_CORPS, R_CORPS) + cyl_y(R_CORPS, -Y_CORPS, Y_CORPS)
    b = adoucit(b, [e for e in b.edges() if abs(abs(e.center().Y) - Y_CORPS) < 0.01 and e.center().X < X_FIN - 1])
    b -= logement_servo("avant") + vis_servo() + alesages_roulements()
    b -= Pos(L_HAUT, 0, 0) * Rot(0, 180, 0) * (logement_servo("avant") + vis_servo(tout=True))
    b -= boite(34, 66, -9, 9, -9, 9)                                  # les câbles passent entre les servos
    # La gaine court sous la peau du dessus, posée sur les servos : à enfiler avant eux.
    (xa, za), (xb, zb), (xc, zc), (xd, zd) = GAINE_HAUT
    b -= boite(xb, xc, -3.6, 3.6, 12, Z_GAINE + 3.4)
    for x0, z0, x1, z1 in ((xb, zb, xa, za), (xc, zc, xd, zd)):       # entrée et sortie en biais
        d = math.dist((x0, z0), (x1, z1))
        b -= Plane((x0, 0, z0), z_dir=(x1 - x0, 0, z1 - z0)).location * Cylinder(3.6, d + 6, align=BAS)
        b -= Pos(x0, 0, z0) * Sphere(3.6)
    return b


def talon():
    """Bouche l'entrée du servo de coude. Tient par 2 bossages, ne porte rien."""
    t = cyl_y(R_CORPS, -19.2, 19.2) & (boite(-40, -S_AV - 0.6, -16.6, 16.6, -12.45, 12.45) + boite(-40, -S_AV - 0.6, -19.2, 19.2, -9.6, 9.6))
    return t - alesages_roulements() - cyl_y(RE + 0.3, 17.5, 30) - cyl_y(RE + 0.3, -30, -17.5) - boite(-16, 0, -13, 13, -9, 9)


# --- Cou et tête (repère : poignet, +Z dans l'axe du cou, +X vers l'avant) ------------------
def cou():
    c = boite(-12, 12, -FACE - 5, FACE + 5, 0, 28) + cyl_y(12, -FACE - 5, FACE + 5)
    c -= boite(-20, 20, -FACE - 0.05, FACE_G + 0.05, -20, 22)
    c += cyl_z(12, 22, Z_PALONNIER_TETE)
    for x, z in percages(phase=45):
        c -= cyl_y(1.7, -40, 40, x, z)
        c -= cyl_y(3.0, FACE + 3, 40, x, z) + cyl_y(3.0, -40, -FACE - 3, x, z)
        c -= cyl_z(1.7, 20, 60, x, z) + cyl_z(3.0, 20, Z_PALONNIER_TETE - 4.5, x, z)
    c -= cyl_y(3.2, -FACE - 1.4, FACE + 1.4) + cyl_z(3.2, Z_PALONNIER_TETE - 1.2, 60)
    return c


# Nuque et abat-jour suivent une seule courbe (x, rayon) : le joint, à X_JOINT, n'est qu'un trait.
# Sous 34 mm de rayon jusqu'à x = 26, sinon la tête frotte sur le cou en tournant.
PROFIL = [(-47, 27.0), (0, 30.2), (25, 33.6), (60, 62.6), (85, 81.0)]
PENTES = [(1, 0.05), (1, 0.55)]     # à l'arrière et au bord
X_JOINT, E_TETE = 14.0, 2.4
A_VIS_PLATINE = (90, 210, 330)
R_VIS_PLATINE = 43.0             # entre l'anneau de LED et le disque central, loin de la peau


def plein_tete(e=0.0):
    """Volume de la tête, rentré de e mm sous la surface ; ouvert devant."""
    ext = Spline(*PROFIL, tangents=PENTES)
    bord = ext
    if e:
        n = 60
        pts = [(ext @ (i / n), ext % (i / n)) for i in range(n + 1)]
        bord = Spline(*[(q.X + t.Y * e, q.Y - t.X * e) for q, t in pts])
    (xa, ra), (xb, rb) = [((bord @ i).X, (bord @ i).Y) for i in (0, 1)]
    v = revolve(make_face(Polyline((xb, rb), (xb, 0), (xa, 0), (xa, ra)) + bord), Axis.X)
    x0 = PROFIL[0][0] + e
    if e:
        v &= boite(x0, 100, -100, 100, -100, 100)
    v = fillet(v.edges().filter_by(lambda c: abs(c.center().X - x0) < 0.01).sort_by(lambda c: c.length)[-1:], 9 - e)
    return Pos(0, 0, Z_TETE) * v


def nuque():
    z = Z_TETE
    arriere = boite(-60, X_JOINT, -90, 90, z - 90, z + 90)
    n = (plein_tete() - plein_tete(E_TETE)) & arriere
    dedans = plein_tete(E_TETE / 2) & arriere
    berceau = boite(-39, 10, -15.2, 15.2, z - 30, z + 30) - boite(-S_AR - JEU, 20, -12.6, 12.6, z - 16.9, z + 16.9)
    berceau -= boite(-60, 20, -10.4, 10.4, z - 40, z + 40)            # les palonniers et la prise glissent ici
    berceau -= boite(-28, 2, -30, 30, z - 9, z + 9)
    berceau += boite(-39, -S_AR - JEU, -15.2, 15.2, z - 6, z + 6)
    n += berceau & dedans
    for y in (-22.5, 22.5):
        n += (cyl_x(4.2, -10, 14, y, z) + boite(-10, 14, min(y, y * 1.25), max(y, y * 1.25), z - 4.2, z + 4.2)) & dedans
        n -= cyl_x(2.1, 5, 20, y, z)
    n -= cyl_z(12.8, 20, z - 15) + cyl_x(3.8, -60, -40, 0, z - 11)     # cou, puis entrée de la gaine
    n -= boite(0, 20, -12.8, 12.8, 20, z - 17)                        # le palonnier entre par l'avant
    return n


# Les 32 LED sont espacées de 10 mm : il faut presque autant de recul pour que le diffuseur n'en montre aucune.
X_DIFF, R_DIFF = 74.4, (41.0, 59.6)
H_DIFF, E_DIFF = 7.5, 1.6         # hauteur du bombé, épaisseur de l'anneau
X_CAMERA = 59.1                  # face avant du circuit de la caméra


def abat_jour():
    avant = boite(X_JOINT, 90, -90, 90, Z_TETE - 90, Z_TETE + 90)
    a = (plein_tete() - plein_tete(E_TETE)) & avant
    dedans = plein_tete(E_TETE / 2)                                   # rien d'intérieur ne doit marquer la peau
    axe = lambda r, x0, x1: cyl_x(r, x0, x1, 0, Z_TETE)               # noqa: E731
    a += (axe(40, X_JOINT, 16.4) & dedans) - axe(17, 0, 30)           # cloison : ferme la nuque et bloque le servo
    a += axe(27.2, 11.6, 14.1) - axe(25.6, 0, 30)
    for y in (-11.4, 11.4):
        a += boite(S_AV + 0.3, 14.2, y - 1.2, y + 1.2, Z_TETE - 14, Z_TETE + 14)
    a -= cyl_z(12.6, 20, 48)                                          # le cou tourne juste derrière
    for y in (-14, 14):                                               # passage des fils LED et caméra
        a -= cyl_x(4, 13, 30, y, Z_TETE + 14)
    for y in (-22.5, 22.5):
        a -= cyl_x(1.7, 0, 30, y, Z_TETE)
        a -= cyl_x(4.6, 0, 14, y, Z_TETE) + boite(0, 14, min(y, y * 1.4), max(y, y * 1.4), Z_TETE - 4.6, Z_TETE + 4.6)
    a += (axe(70, 57, 60) & dedans) - axe(53, 0, 80)                  # appui de la platine lumineuse
    for t in A_VIS_PLATINE:
        y, z = R_VIS_PLATINE * math.cos(math.radians(t)), Z_TETE + R_VIS_PLATINE * math.sin(math.radians(t))
        voile = Pos(0, 0, Z_TETE) * Rot(t, 0, 0) * boite(38, 60, R_VIS_PLATINE, 64, -1.2, 1.2)
        a += (cyl_x(3.4, 38, 60, y, z) + voile) & dedans
        a -= cyl_x(1.05, 49, 70, y, z)
    return a


def platine_tete():
    """En blanc : porte l'anneau de 32 LED devant, la caméra 38 × 38 derrière, et renvoie la lumière."""
    p = cyl_x(58.6, 60.05, 62.4, 0, Z_TETE) - boite(0, 90, -7.6, 7.6, Z_TETE - 7.6, Z_TETE + 7.6)
    p += cyl_x(46.9, 62.3, 64.4, 0, Z_TETE) - cyl_x(45.3, 0, 90, 0, Z_TETE)
    p += cyl_x(R_DIFF[0] - 2.1, 62.3, 67, 0, Z_TETE) - cyl_x(R_DIFF[0] - 3.8, 0, 90, 0, Z_TETE)
    for y in (-14, 14):                                               # trous 28 × 28 de la caméra
        for z in (-14, 14):
            p += cyl_x(3, X_CAMERA, 60.1, y, Z_TETE + z)
            p -= cyl_x(1.05, 50, 61.4, y, Z_TETE + z)
    for t in map(math.radians, A_VIS_PLATINE):
        p -= cyl_x(1.3, 50, 70, R_VIS_PLATINE * math.cos(t), Z_TETE + R_VIS_PLATINE * math.sin(t))
    return p - boite(50, 70, -6, 6, Z_TETE - 56.5, Z_TETE - 49)


def tourne(points):
    """Solide de révolution autour de l'axe optique, profil en (x, rayon)."""
    return Pos(0, 0, Z_TETE) * revolve(make_face(Polyline(*points, close=True)), Axis.X)


def vasque():
    """Fond de l'abat-jour : cerne l'anneau et s'emboîte sur la platine, sans vis visible."""
    x, r = X_DIFF, R_DIFF[1]
    v = tourne([(60.15, 58.75), (62.5, 58.75), (62.5, r + 0.3), (x - 1.5, r + 0.3), (x - 1.5, r - 1.2), (x - 0.1, r - 1.2), (x - 0.1, r + 0.2),
                (x + 1.5, r + 0.2), (82, 79), (79.8, 79), (x - 1, r + 2.2), (64.5, r + 1.9), (62.6, 60.2), (60.15, 59.9)])
    return v & plein_tete(E_TETE + JEU)


def diffuseur():
    """Anneau bombé façon néon, creux, en matière translucide. S'imprime le bombé vers le haut."""
    ri, re = R_DIFF[0] + 0.15, R_DIFF[1]
    m, demi, x = (ri + re) / 2, (re - ri) / 2, X_DIFF + 1.4

    def bombe(e):
        n = 24
        arc = [(x + (H_DIFF - e) * math.sin(math.pi * k / n), m + (demi - e) * math.cos(math.pi * k / n)) for k in range(n + 1)]
        # Spline et non polyligne : une facette se verrait en reflet sur l'anneau brillant.
        profil = Spline(*arc) + Polyline(arc[-1], (X_DIFF, arc[-1][1]), (X_DIFF, arc[0][1]), arc[0])
        return Pos(0, 0, Z_TETE) * revolve(make_face(profil), Axis.X)
    return bombe(0) - bombe(E_DIFF)


def cache_camera():
    """Disque central, couleur de la coque ; l'objectif y affleure."""
    x, r = X_DIFF + 1.4, R_DIFF[0]
    return tourne([(62.6, r - 2.0), (62.6, r - 0.2), (x - 1.6, r - 0.2), (x - 1.6, r), (x, r), (x, 7.7), (x - 1.6, 7.7), (x - 1.6, r - 2.0)])


# --- Composants achetés ---------------------------------------------------------------------
def charge(nom):
    return import_brep(ICI / "composants" / f"{nom}.brep")


def servo():
    return Pos(25.5, 9.125, 0) * charge("servo_st3215")


def camera():
    x = X_CAMERA
    c = boite(x - 1.6, x, -19, 19, Z_TETE - 19, Z_TETE + 19)
    return c + boite(x, x + 4.5, -7, 7, Z_TETE - 7, Z_TETE + 7) + cyl_x(7.2, x + 4.5, X_DIFF + 1.2, 0, Z_TETE)


def haut_parleur():
    x, y = HP
    z = Z_PONT - E_BASE - 1.5
    h = cyl_z(26.25, z - 3, z, x, y) + Pos(x, y, z - 18) * Cone(13, 24.5, 15.2, align=BAS) + cyl_z(16, z - 31.5, z - 17.5, x, y)
    return h


def pieces():
    """nom -> (repère, matière, forme). Matières : voir blender/scene.py."""
    dc = charge("prise_dc")
    adapt = charge("adaptateur_servo")
    q = adapt.bounding_box().center()
    adapt = Pos(10.5, -62.5, Z_CARTES + 1.6) * Rot(180, 0, 90) * Pos(-q.X, -q.Y, -48.68) * adapt
    adapt = Pos(0, 0, Z_CARTES - adapt.bounding_box().min.Z) * adapt
    carte = charge("respeaker_flex_carte")
    carte = Pos(-42.5 - 80.25, -58 + 69.6, Z_CARTES + 1.6) * carte
    micros = Pos(*MICROS, Z_PONT - E_BASE - 1.65) * Rot(0, 0, 45) * Rot(0, 0, 0) * Pos(0, 0, -1.6) * Rot(0, 0, 180) * charge("respeaker_flex_micros")
    lest = [boite(-65, 65, cy - 20, cy + 20, Z_FOND + 3 + 5 * i, Z_FOND + 8 + 5 * i) for cy in (-57.5, 57.5) for i in (0, 1)]
    pieds = [cyl_z(8, 0, Z_FOND, x, y) for x in (-62, 62) for y in (-62, 62)]
    an = charge("anneau_led_32")
    c = an.bounding_box().center()
    anneau = Pos(64.2, 0, Z_TETE) * Rot(0, 3.04, 0) * Rot(0, 0, -0.78) * Pos(-c.X, -c.Y, -c.Z) * an
    r1 = Pos(16, 21.3, -96) * Pos(-16, 0, 0) * charge("roulement_6804")
    q = r1.bounding_box().center()
    roul = lambda x, y, z: Pos(x - q.X, y - q.Y, z - q.Z) * r1        # noqa: E731
    yb = Y_ROUL + RL / 2
    sv = servo()
    return {
        "socle": ("base", "coque", socle()),
        "fond": ("base", "sombre", fond()),
        "platine_pi": ("base", "sombre", platine_pi()),
        "platine_audio": ("base", "sombre", platine_audio()),
        "berceau_lacet": ("base", "sombre", berceau_lacet()),
        "plateau": ("lacet", "sombre", plateau()),
        "colonne": ("lacet", "coque", colonne()),
        "bras_bas": ("epaule", "accent", bras_bas()),
        "moyeu_epaule_d": ("epaule", "accent", moyeu(-1)),
        "moyeu_epaule_g": ("epaule", "accent", moyeu(1)),
        "moyeu_coude_d": ("epaule", "accent", Pos(L_BAS, 0, 0) * moyeu(-1)),
        "moyeu_coude_g": ("epaule", "accent", Pos(L_BAS, 0, 0) * moyeu(1)),
        "bras_haut": ("coude", "coque", bras_haut()),
        "talon": ("coude", "coque", talon()),
        "cou": ("poignet", "coque", cou()),
        "nuque": ("roulis", "coque", nuque()),
        "abat_jour": ("roulis", "coque", abat_jour()),
        "platine_tete": ("roulis", "blanc", platine_tete()),
        "vasque": ("roulis", "coque", vasque()),
        "diffuseur": ("roulis", "diffuseur", diffuseur()),
        "cache_camera": ("roulis", "coque", cache_camera()),
        # achetés
        "x_servo_lacet": ("base", "servo", Pos(0, 0, Z_BUTEE - FACE_G) * Rot(90, 0, 0) * sv),
        "x_servo_epaule": ("lacet", "servo", Pos(0, 0, EPAULE[1]) * Rot(0, 90, 0) * sv),
        "x_servo_coude": ("coude", "servo", sv),
        "x_servo_poignet": ("coude", "servo", Pos(L_HAUT, 0, 0) * Rot(0, 180, 0) * sv),
        "x_servo_roulis": ("roulis", "servo", Pos(0, 0, Z_TETE) * Rot(-90, 0, 0) * Rot(0, 0, 180) * Rot(0, 0, 0) * sv),
        "x_butee": ("base", "acier", Pos(0, 0, Z_BUTEE - 49.67) * charge("butee_axk4565")),
        "x_roul_epaule_g": ("lacet", "acier", roul(0, yb, EPAULE[1])),
        "x_roul_epaule_d": ("lacet", "acier", roul(0, -yb, EPAULE[1])),
        "x_roul_coude_g": ("coude", "acier", roul(0, yb, 0)),
        "x_roul_coude_d": ("coude", "acier", roul(0, -yb, 0)),
        "x_raspberry_pi_5": ("base", "pcb", Pos(-57, 29.6, Z_CARTES) * charge("raspberry_pi_5")),
        "x_respeaker_carte": ("base", "pcb", carte),
        "x_respeaker_micros": ("base", "pcb", micros),
        "x_adaptateur_servo": ("base", "pcb_bleu", adapt),
        "x_convertisseur_5v": ("base", "pcb", boite(49.3, 75.6, -20.5, 30.5, 10, 24)),
        "x_haut_parleur": ("base", "haut_parleur", haut_parleur()),
        "x_prise_dc": ("base", "sombre", Pos(-BASE / 2 + 93.05, 0, 30 - 24.23) * dc),
        "x_interrupteur": ("base", "sombre", boite(-95, -77, 14.2, 33, 23.7, 36.3)),
        "x_coupure_micro": ("base", "sombre", cyl_x(3, -98, -76, -18, 30)),
        "x_lest": ("base", "acier", Compound(children=lest)),
        "x_pieds": ("base", "caoutchouc", Compound(children=pieds)),
        "x_anneau_led": ("roulis", "led", anneau),
        "x_camera": ("roulis", "camera", camera()),
    }


# --- Pose -------------------------------------------------------------------------------------
def reperes(lacet=0.0, epaule=0.0, coude=0.0, poignet=0.0, roulis=0.0):
    """Repère de chaque articulation. Angles en degrés, 0 = pose de repos ; positif = penche vers l'avant."""
    base = Location()
    l = Rot(0, 0, lacet)                                              # noqa: E741
    e = l * Pos(0, 0, EPAULE[1]) * Rot(0, -A_BAS + epaule, 0)
    c = e * Pos(L_BAS, 0, 0) * Rot(0, A_BAS - A_HAUT + coude, 0)
    p = c * Pos(L_HAUT, 0, 0) * Rot(0, A_HAUT + poignet, 0)
    return {"base": base, "lacet": l, "epaule": e, "coude": c, "poignet": p, "roulis": p * Rot(0, 0, roulis)}




def borne(pose):
    """Ramène une pose dans les courses permises, y compris quand les trois axes plongent ensemble."""
    p = {a: max(lo, min(hi, pose.get(a, 0.0))) for a, (lo, hi) in LIMITES.items()}
    p["coude"] = max(MIN_EPAULE_COUDE - p["epaule"], min(p["coude"], MAX_EPAULE_COUDE - p["epaule"]))
    p["poignet"] = min(p["poignet"], MAX_COUDE_POIGNET - p["coude"], MAX_PLONGEE - p["epaule"] - p["coude"])
    return p


if __name__ == "__main__":
    print(f"bras bas {L_BAS:.2f} mm à {A_BAS:.1f}°, bras haut {L_HAUT:.2f} mm à {A_HAUT:.1f}°")
    seul = sys.argv[1:]
    for nom, (rep, mat, forme) in pieces().items():
        if seul and nom not in seul:
            continue
        b = forme.bounding_box().size
        print(f"{nom:22} {rep:8} {len(forme.solids()):4} solide(s) {b.X:6.1f} × {b.Y:6.1f} × {b.Z:6.1f}  {forme.volume / 1000:7.1f} cm³", flush=True)
