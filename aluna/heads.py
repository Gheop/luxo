"""The other heads of Aluna: petals bent by hand, a flat moon and a printed cone. The rolled cone is in patterns.py and sheets.py."""

import math

import numpy as np
from build123d import Axis, Rectangle, extrude, fillet, import_brep, make_face, revolve
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

import patterns as p
import sheets as s
from patterns import OUTWARDS, R0, R1, SLANT, TILT, X0, X1, faces, pack, round_
from sheets import CAMERA_HOLES, LIGHT_RODS, LUXO, M2, M3, R_SINK, T, X_BULK, X_PLATE, Y_WIRES, ZH, Plane, Polyline, Pos, Rot, cut, cyl_x, disc, group, ring_of, tri, tube, yz

NAMES = ["cone", "petals", "moon", "printed"]


def petals(name, n=8, gap=1.0):
    """One sheet of 1 mm: a disc and 8 petals, bent by hand along a dotted line."""
    t, x = math.tan(math.pi / n), X_BULK + T
    r = R0 / math.cos(math.pi / n)
    centre = make_face(Polyline(*[(r * math.cos((2 * k + 1) * math.pi / n), r * math.sin((2 * k + 1) * math.pi / n)) for k in range(n)], close=True)) - disc(9)
    centre = cut(centre, [disc(M3, *q) for q in LIGHT_RODS] + [disc(3.2, k * Y_WIRES) for k in (-1, 1)])
    b0, b1 = R0 * t - gap / 2, R1 * t - gap / 2
    b = b0 + (b1 - b0) * 43 / SLANT
    petal = make_face(Polyline((0, -b0), (SLANT, -b1), (SLANT, b1), (0, b0), close=True))
    petal = fillet([v for v in petal.vertices() if v.X > SLANT - 1], 9)
    if name == "triangles":
        holes = [tri([(3, -b0 - 1), (3, b0 + 1), (43, 0)], 6.0, 2.0)]
    else:
        z = Polygon([(3, -b0), (43, -b), (43, b), (3, b0)]).buffer(-.1) & Polygon([(0, -b0 + 3), (SLANT, -b1 + 3), (SLANT, b1 - 3), (0, b0 - 3)])
        holes = faces(p.openings(name, z, 11, lambda x: max(1.5, 9 - .18 * x), wave=(22, 40, 13), seed=4, area=130))
    petal = Plane(origin=(x, 0, R0), x_dir=(math.cos(TILT), 0, math.sin(TILT)), z_dir=OUTWARDS) * extrude(cut(petal, holes), 1.0)
    return group(list(yz(centre, x, 1.0).solids()) + [q for k in range(n) for q in (Pos(0, 0, ZH) * Rot(360 * k / n, 0, 0) * petal).solids()])


# --- Moon: two discs, nothing to bend; the LEDs and the camera move back by 14 mm ------------------------
DX = -14.0
X_MOON = X_PLATE + DX
MOON_RODS = ring_of(56.5, (45, 135, 225, 315))
CROWN = round_(0, 0, 42.5) - round_(0, 0, 21.5)                         # visible between the bulkhead and the LED ring


def moon_back(name):
    z = CROWN - unary_union([round_(*q, R_SINK + .15) for q in LIGHT_RODS])
    if name == "smooth":
        o = [(-27, -33, 3.2)]                                           # the wire of the LEDs passes here
    elif name == "bubbles":
        o = pack(z, 9)
    elif name == "gradient":
        q = math.pi / 4
        quarter = Polygon([(0, 0), (90 * math.cos(q), -90 * math.sin(q)), (90 * math.cos(q), 90 * math.sin(q))]).buffer(-1.3)
        screws = unary_union([round_(k * math.cos(q), i * k * math.sin(q), R_SINK + .15) for i in (-1, 1) for k in (27, 28)])
        o = []
        for k in range(4):
            c, d = math.cos(q + k * math.pi / 2), math.sin(q + k * math.pi / 2)
            o += [(c * x - d * y, d * x + c * y, r) for x, y, r in pack((CROWN - screws) & quarter, lambda x: max(1.3, 7.5 - .33 * (x - 24)), rmin=1.2, gap=2.0)]
    elif name == "cells":
        o = p.honeycomb(z, 95, 2.6, 4, 1.6)
    else:
        if name == "wave":
            line, bar = [((32 - 8.5 * math.cos(8 * t)) * math.cos(t), (32 - 8.5 * math.cos(8 * t)) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 1200)], 1.7
        else:
            line, bar = [((42.5 if k % 2 else 22.5) * math.cos(k * math.pi / 8), (42.5 if k % 2 else 22.5) * math.sin(k * math.pi / 8)) for k in range(17)], 1.5
        o = p.soften(z - LineString(line).buffer(bar), 1.8)
    return cut(disc(61) - Rectangle(16.8, 16.8), faces(o) + [disc(M3, *q) for q in LIGHT_RODS] + [disc(M2, *q) for q in CAMERA_HOLES])


def moon_wires():
    a = [(-44.5, 0, ZH - 7), (-43.5, 4, ZH - 1), (-40, 14, ZH), (-34, Y_WIRES, ZH), (-10, Y_WIRES, ZH), (26, 21, ZH), (32, 21.3, ZH)]
    b = [(x, -y, z) for x, y, z in a]
    return group([tube(a + [(33, 22.5, ZH + 10), (34, 19, ZH + 20), (35.5, 8, ZH + 23)], 1.4), tube(b + [(36, -23, ZH - 12), (41, -26, ZH - 24), (44.5, -27, ZH - 33)], 1.4)])


def printed_cone(e=1.2):
    """Smooth black cone, 1.2 mm thick, for the printer."""
    sa, ca = math.sin(TILT), math.cos(TILT)
    c = Pos(0, 0, ZH) * revolve(make_face(Polyline((X0, R0 + .6), (X1, R1 + .6), (X1 + e * sa, R1 + .6 - e * ca), (X0 + e * sa, R0 + .6 - e * ca), close=True)), Axis.X)
    holes = [cyl_x(M3, 0, 60, y, ZH + z) for y, z in LIGHT_RODS] + [cyl_x(3.2, 0, 60, y, ZH) for y in (-Y_WIRES, Y_WIRES)]
    return c + cyl_x(R0 + .2, X0, X0 + 1.6, 0, ZH) - cyl_x(9, 0, 60, 0, ZH) - group(holes)


def light_rods(x0, x1):
    return [cyl_x(2.5, x0, x1, y, ZH + z) for y, z in LIGHT_RODS]


def parts():
    """Parts of the 3 other heads, whatever the pattern: name -> (frame, material, shape, heads)."""
    moved = lambda n: Pos(DX, 0, 0) * import_brep(LUXO / f"{n}.brep")  # noqa: E731
    camera_rods = group(cyl_x(2, s.l.X_CAMERA + DX, X_MOON, y, ZH + z) for y, z in CAMERA_HOLES)
    return {"petals_rods": ("roll", "steel", group(light_rods(X_BULK + T + 1.0, X_PLATE)), ("petals",)),
            "printed_cone": ("roll", "dark", printed_cone(), ("printed",)), "printed_rods": ("roll", "steel", group(light_rods(X_BULK + T + 1.6, X_PLATE)), ("printed",)),
            "moon_rods": ("roll", "steel", group(light_rods(X_BULK + T, X_MOON) + [cyl_x(2, X_MOON + T, X_MOON + T + 12, y, ZH + z) for y, z in MOON_RODS]), ("moon",)),
            "moon_opal": ("roll", "opal", yz(cut(disc(61) - disc(7.7), [disc(M2, *q) for q in MOON_RODS]), X_MOON + T + 12, 2.0), ("moon",)),
            "moon_camera_rods": ("roll", "steel", camera_rods, ("moon",)), "moon_wires": ("roll", "rubber", moon_wires(), ("moon",)),
            "x_moon_screws": ("roll", "steel", s.heads_of(s.front_screws(X_MOON, X_MOON + T + 14, MOON_RODS)), ("moon",)),
            "x_moon_led_ring": ("roll", "led", moved("x_led_ring"), ("moon",)), "x_moon_camera": ("roll", "camera", moved("x_camera"), ("moon",))}


def pattern_parts(name):
    back = yz(moon_back(name), X_MOON, T) - s.sinks(s.plate_screws(X_MOON))
    clash = back & moon_wires()
    assert not clash or clash.volume < 1, f"the wires of the head go through the back of the moon ({name})"
    return {"petals": ("roll", "alu", petals(name), ("petals",)), "moon_back": ("roll", "alu", back, ("moon",))}
