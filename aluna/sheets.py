"""Aluna, a study: Luxo's servos, joints and electronics in a body of laser-cut aluminium. Units: mm.

Every part is drawn in the frame of its joint, as in cad/lamp.py. Here: the parts shared by all the patterns and heads.
"""

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cad"))
from build123d import (Align, Axis, Circle, Compound, Cone, Cylinder, Kind, Plane, Polyline, Rectangle, RectangleRounded, Sketch, Spline,
                       Vector, extrude, fillet, import_brep, make_face, make_hull, offset, sweep)

import lamp as l
from lamp import Pos, Rot, block, cyl_x, cyl_y, cyl_z

CACHE = HERE / ".cache"
LUXO = l.HERE / ".cache"                  # parts of Luxo, built by cad/export.py
T = 2.0
LU, LL, ZS, ZH = l.L_UPPER, l.L_LOWER, l.SHOULDER[1], l.Z_HEAD
IN_L, IN_R = 16.65, -18.75                # plates against the servo: inner face on the left, outer face on the right
OUT_Y = 19.95                             # outer plates, screwed on the horns with a shim
M3, M2 = 1.6, 1.1
R_SINK = 5.05                             # 2 mm of metal around a countersunk M3 head (Ø 6): rule of the laser cutter


# --- Drawing helpers ---------------------------------------------------------------------------------
def disc(r, x=0.0, y=0.0):
    return Pos(x, y) * Circle(r)


def hull(*circles):
    return make_hull(Sketch(children=[disc(*c) for c in circles]).edges())


def tri(pts, bar, r=3.0):
    """Triangular opening: set back by bar / 2 on each side, rounded corners."""
    f = make_face(Polyline(*pts, close=True))
    f = offset(f, -(bar / 2 + r), kind=Kind.INTERSECTION)
    return offset(f, r, kind=Kind.ARC)


def warren(x0, x1, h, n, bar, r=3.0):
    """Warren truss: n alternating triangles between two chords at ± h."""
    s, out = (x1 - x0) / (n + 1), []
    for k in range(n):
        a, h_ = x0 + k * s, h if k % 2 == 0 else -h
        out.append(tri([(a, -h_), (a + 2 * s, -h_), (a + s, h_)], bar, r))
    return out


def cut(face, holes):
    for h in holes:
        face -= h
    return face


def xz(face, y0, t=T):
    """Upright plate: (x, y) of the drawing becomes (x, z), from y0 to y0 + t."""
    return Pos(0, y0 + t, 0) * Rot(90, 0, 0) * extrude(face, t)


def yz(face, x0, t):
    """(x, y) of the drawing becomes (y, z), around the optical axis."""
    return Plane((x0, 0, ZH), x_dir=(0, 1, 0), z_dir=(1, 0, 0)).location * extrude(face, t)


def horn(x=0.0, y=0.0, c=3.2, phase=0):
    return [disc(M3, x + a, y + b) for a, b in l.bolt_circle(phase=phase)] + [disc(c, x, y)]


def servo_side(side, x=0.0, sign=1, big=10.1):
    """Holes of a plate lying on a servo: horn, 4 M2 screws, window."""
    xs, (w0, w1, h) = ((8.3, 29.0), (14.2, 25.8, 8.6)) if side > 0 else ((8.3, 32.8), (15.0, 30.0, 9.3))
    at = lambda u: x + sign * u  # noqa: E731
    return [disc(big, x)] + [disc(M2, at(u), v) for u in xs for v in (-10.2, 10.2)] + [Pos(at((w0 + w1) / 2), 0) * RectangleRounded(w1 - w0, 2 * h, 1.2)]


def rod(x, z, y0, y1, r=2.5):
    return cyl_y(r, y0, y1, x, z)


def tube(points, r):
    p = Spline(*[Vector(*q) for q in points])
    return sweep(Plane(p @ 0, z_dir=p % 0) * Circle(r), path=p)


def group(parts):
    return Compound(children=list(parts))


# --- Arms: the plates themselves are in patterns.py --------------------------------------------------
R_LOW, R_UP = 15.2 + R_SINK, 15.0 + R_SINK
LOW_RODS = [(34, 15.2), (34, -15.2), (LL - 48, 15.2), (LL - 52, -15.2)]      # underneath: 2 mm away from the upper arm, elbow fully bent
UP_RODS = [(21, 15.0), (21, -15.0), (LU - 21, 15.0), (LU - 21, -15.0)]


# --- Bent parts --------------------------------------------------------------------------------------
def bracket(width, half, height):
    """U bracket: sole at z = 0..T, two wings upwards; bent on an inner radius of 2 mm."""
    a = half + T
    c = block(-width / 2, width / 2, -a, a, 0, height)
    c = fillet([e for e in c.edges().filter_by(Axis.X) if e.center().Z < .1], 2 + T)
    i = block(-width, width, -half, half, T, height + 9)
    return c - fillet([e for e in i.edges().filter_by(Axis.X) if e.center().Z < T + .1], 2)


X_SLEEVE, R_SLEEVE = -17.4, 4.2            # the sleeve (Ø 6.6) climbs behind the shoulder servo
TURNTABLE_HOLES = [(a, b) for a in (-13, 13) for b in (-11.5, 11.5)]


def column():
    z0 = 56.74
    u = Pos(0, 0, z0) * bracket(37, 16.7, ZS + 16 - z0)
    leg = make_face(Polyline((-18.5, z0 - 1), (18.5, z0 - 1), (18.5, z0 + 7), (15.5, ZS), (-15.5, ZS), (-18.5, z0 + 7), close=True)) + disc(15.5, 0, ZS)
    u &= xz(leg, -30, 60)
    for s in (1, -1):
        for h in servo_side(s):
            u -= Pos(0, 0, ZS) * Rot(0, 90, 0) * xz(h, 5 if s > 0 else -40, 35)
    u -= group(cyl_z(M3, 50, 62, a, b) for a, b in l.bolt_circle(phase=45) + TURNTABLE_HOLES) + cyl_z(3.2, 50, 62)
    u -= cyl_z(4.6, 50, 64, -15.2, 0)
    return u - cyl_z(R_SLEEVE, 50, 64, X_SLEEVE, 0) - block(-25, X_SLEEVE, -R_SLEEVE, R_SLEEVE, 50, 64)      # slot open to the rear, for the sleeve


FORK_TOP = ZH - 18.72 - 1.2


def fork():
    """The sole takes the head servo; its wings get the openings of the pattern (patterns.py)."""
    u = Pos(0, 0, FORK_TOP) * Rot(180, 0, 0) * bracket(24, OUT_Y, FORK_TOP + 12)
    u &= xz(hull((12, 0, 0), (9.5, 0, FORK_TOP)) + Pos(0, FORK_TOP) * Rectangle(24, 24), -30, 60)
    for h in horn():
        u -= xz(h, -30, 60)
    return u - group(cyl_z(M3, 20, 60, a, b) for a, b in l.bolt_circle(phase=45)) - cyl_z(3.2, 20, 60)


# --- Head --------------------------------------------------------------------------------------------
X_BULK, R_BULK = 27.0, 33.0
HEAD_RODS = [(-22, 15.2), (-22, -15.2)]
Z_LOW, Z_HIGH = ZH - IN_L, ZH + 16.75
X_TAB, R_TAB, R_GROMMET = -44.5, 8.5, 4.6  # pierced tab under the rear of the head: the sleeve goes through it in a grommet
Y_WIRES = 19.6                             # wires of the head, on either side of the servo
FLANGE = 8.5                               # height of the screws of the flanges


def head_plate(side):
    """Lower (side > 0, motor side) or upper beam, with a flange screwed on the bulkhead. No opening near the bend: the metal would tear there."""
    f = hull((15, -22.5), (17.6, 5), *[(5.6, x, y) for x, y in HEAD_RODS], (4, -32.8, 10.2), (4, -32.8, -10.2), *([(R_TAB, X_TAB)] if side > 0 else []))
    f += make_face(Polyline((0, -17.6), (X_BULK, -17.6), (X_BULK, 17.6), (0, 17.6), close=True))
    f = cut(f, servo_side(side, 0, -1) + [disc(M3, x, y) for x, y in HEAD_RODS])
    if side > 0:
        f -= disc(R_GROMMET, X_TAB)
    flange = block(X_BULK - T, X_BULK, -17.6, 17.6, 0, 14)
    flange = fillet([e for e in flange.edges().filter_by(Axis.X) if e.center().Z > 13], 4)
    flange -= group(cyl_x(M3, 0, 40, y, FLANGE) for y in (-11, 11))
    p = extrude(f, T) + flange
    for x, z, r in ((X_BULK - T, T, 2), (X_BULK, 0, 2 + T)):               # the bend
        p = fillet([e for e in p.edges().filter_by(Axis.Y) if abs(e.center().X - x) < .02 and abs(e.center().Z - z) < .02], r)
    return Pos(0, 0, Z_LOW - T) * p if side > 0 else Pos(0, 0, Z_HIGH + T) * Rot(180, 0, 0) * p


LIGHT_RODS = [(0, 27), (0, -27), (28, 0), (-28, 0)]                        # y, z; 28: the wires pass at 19.6
ring_of = lambda r, angles: [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in angles]  # noqa: E731
COVER_RODS, SHADE_TABS = ring_of(33.2, (30, 150, 270)), ring_of(27.5, (45, 135, 225, 315))
CAMERA_HOLES = [(a, b) for a in (-14, 14) for b in (-14, 14)]
FLANGE_SCREWS = [(y, z) for y in (-11, 11) for z in (Z_LOW - T + FLANGE, Z_HIGH + T - FLANGE)]
X_PLATE = 60.4                                                             # back of the LED plate


def bulkhead():
    f = disc(R_BULK) - disc(9)
    return cut(f, [disc(M3, *q) for q in LIGHT_RODS] + [disc(M3, y, z - ZH) for y, z in FLANGE_SCREWS] + [disc(M2, *q) for q in SHADE_TABS] + [disc(3.2, s * Y_WIRES) for s in (-1, 1)])


def light_plate():
    f = disc(58.8) - Rectangle(16.8, 16.8)
    f = cut(f, [disc(M3, *q) for q in LIGHT_RODS] + [disc(M2, *q) for q in COVER_RODS + CAMERA_HOLES])
    return f - Pos(0, -50) * RectangleRounded(12, 6, 2)


def cover():
    return cut(disc(41), [disc(7.7)] + [disc(M2, *q) for q in COVER_RODS])


# --- Base: Luxo's printed base, black, with an aluminium lid ------------------------------------------
Z_LID = l.Z_THRUST + l.H_THRUST                                            # under the turntable = top of the thrust bearing
GAP_TURN = 0.5


def turntable():
    return cut(disc(34) - disc(R_SLEEVE, X_SLEEVE), horn(phase=45) + [disc(M3, *q) for q in TURNTABLE_HOLES])


def lid():
    """Stands 1 mm proud of the base: the shadow line hides the joint."""
    return RectangleRounded(188, 188, 31) - disc(34 + GAP_TURN)


def base_shell():
    s = import_brep(LUXO / "base_shell.brep") & block(-100, 100, -100, 100, 0, Z_LID)
    deck = l.prism(l.BASE - 1, l.R_BASE, Z_LID - 2, Z_LID)
    return s + (deck - cyl_z(l.R_CUP, 0, 99) - block(-70, -38, 70, 88, 40, 60))      # room for the wires above the Raspberry Pi


# --- Sleeve, clips and wires --------------------------------------------------------------------------
Z_CLIP_LOW, Z_CLIP_UP = 9.2, 21.4                                         # axis of the sleeve in the lower arm and on the upper arm
CABLE = [("base", -20, 24), ("yaw*0.6", -20, 37), ("yaw", X_SLEEVE, 50), ("yaw", X_SLEEVE, 60), ("yaw", X_SLEEVE - 1, 76), ("yaw", X_SLEEVE - 5, 98),
         *[("shoulder", x, z) for x, z in ((34, Z_CLIP_LOW + 2), (46, Z_CLIP_LOW), (62, Z_CLIP_LOW), (80, Z_CLIP_LOW), (94, Z_CLIP_LOW), (108, 17), (119, 27))],
         ("elbow*0.1", 0, 31), ("elbow*0.35", 0, 32), ("elbow*0.6", 0, 32), ("elbow*0.85", 0, 30),
         *[("elbow", x, z) for x, z in ((8, Z_CLIP_UP + 3), (21, Z_CLIP_UP), (40, Z_CLIP_UP), (60, Z_CLIP_UP), (77, Z_CLIP_UP), (86, Z_CLIP_UP + 5))],
         ("roll", -52, ZH - 42), ("roll", -47, ZH - 28), ("roll", -44.5, ZH - 18), ("roll", -44.5, ZH - 6)]


def clip(x, z_rod, z, low, high, below):
    """Snaps on a rod at z_rod and holds the sleeve at z."""
    c = block(x - 3.5, x + 3.5, -5, 5, low, high) + cyl_y(4.1, -5, 5, x, z_rod)
    return c - cyl_x(3.35, x - 20, x + 20, 0, z) - cyl_y(2.55, -9, 9, x, z_rod) - (block(x - 9, x + 9, -9, 9, 0, below) if below else Compound())


def head_grommet():
    """Rubber grommet in the tab of the lower plate; the wires split after it."""
    z, x = Z_LOW - T, X_TAB
    return cyl_z(R_GROMMET - .05, z - 1.2, z + T + 1.2, x) + cyl_z(6.2, z - 1.2, z - .02, x) + cyl_z(6.2, z + T + .02, z + T + 1.2, x) - cyl_z(3.35, 0, 99, x)


def head_wires():
    a = [(-44.5, 0, ZH - 7), (-43.5, 4, ZH - 1), (-40, 14, ZH), (-34, Y_WIRES, ZH), (-10, Y_WIRES, ZH), (30, Y_WIRES, ZH)]
    b = [(x, -y, z) for x, y, z in a]
    return {"wire_camera": ("roll", "rubber", group([tube(a + [(40, 17, ZH + 9), (46, 9, ZH + 22), (l.X_CAMERA - 4, 6, ZH + 21)], 1.4)])),
            "wire_led": ("roll", "rubber", group([tube(b + [(40, -21, ZH - 14), (52, -12, ZH - 38), (62.2, 0, ZH - 50)], 1.4)]))}


# --- Screws ------------------------------------------------------------------------------------------
M3_FLUSH, M2_FLUSH = dict(r=2.75, flush=True), dict(r=1.9, flush=True)


def screw(p, towards, r=2.75, h=1.65, flush=False):
    """Screw head at p, facing `towards`, and its hexagon; flush: countersunk in the sheet."""
    low, pl = (Align.CENTER, Align.CENTER, Align.MIN), Plane(origin=p, z_dir=towards)
    key = pl * (Pos(0, 0, -.9 if flush else h - .9) * Cylinder(.45 * r, 3, align=low))
    if flush:
        return pl * (Pos(0, 0, -r * .42) * Cone(r * .58, r, r * .42, align=low)), key
    b = Cylinder(r, h, align=low)
    return pl * fillet(b.edges().filter_by(lambda e: e.center().Z > h - .01), .45 * h), key


def button_screws(points, y=OUT_Y + T, r=2.75, h=1.6):
    """Round heads on both outer plates."""
    out = []
    for s in (1, -1):
        for x, z in points:
            b = cyl_y(r, s * y, s * (y + h), x, z)
            b = fillet(b.edges().filter_by(lambda e: abs(e.center().Y - s * (y + h)) < .01), 0.8)
            out.append(b - cyl_y(1.1, s * (y + .6), s * (y + 3), x, z))
    return group(out)


def joint_screws(frame):
    """Flush screws: M3 at the end of the rods, M2 in the servos."""
    o = []
    for s, xs, y in ((1, (8.3, 29.0), IN_L + T), (-1, (8.3, 32.8), IN_R)):
        if frame == "elbow":
            o += [screw((u, y, v), (0, s, 0), **M2_FLUSH) for q in xs for u in (q, LU - q) for v in (-10.2, 10.2)] + [screw((x, y, z), (0, s, 0), **M3_FLUSH) for x, z in UP_RODS]
        if frame == "yaw":
            o += [screw((v, s * 18.7, ZS - u), (0, s, 0), **M2_FLUSH) for u in xs for v in (-10.2, 10.2)]
        if frame == "roll":
            z = Z_LOW - T if s > 0 else Z_HIGH + T
            o += [screw((-u, v, z), (0, 0, -s), **M2_FLUSH) for u in xs for v in (-10.2, 10.2)] + [screw((x, v, z), (0, 0, -s), **M3_FLUSH) for x, v in HEAD_RODS]
    return o


def rod_screws(rods=LOW_RODS):
    return [screw((q[0], s * (OUT_Y + T), q[1]), (0, s, 0), **M3_FLUSH) for q in rods for s in (1, -1)]


def bulkhead_screws():
    """Rods of the LED plate; flanges of both head plates, each countersunk on its own side."""
    return ([screw((X_BULK, y, ZH + z), (-1, 0, 0), **M3_FLUSH) for y, z in LIGHT_RODS], [screw((X_BULK - T, y, z), (-1, 0, 0), **M3_FLUSH) for y, z in FLANGE_SCREWS])


def plate_screws(x):
    return [screw((x + T, y, ZH + z), (1, 0, 0), **M3_FLUSH) for y, z in LIGHT_RODS]


def front_screws(x, top, points, r=1.9):
    """LED plate at x: flush M3, and round M2 for the camera and the cover, too thin or too brittle for a countersink."""
    return plate_screws(x) + [screw((x, y, ZH + z), (-1, 0, 0), r, 1.3) for y, z in CAMERA_HOLES + points] + [screw((top, y, ZH + z), (1, 0, 0), r, 1.3) for y, z in points]


def sinks(screws):
    return group(a for a, _ in screws)


def heads_of(screws):
    return group(a - b for a, b in screws)


# --- All the shared parts ------------------------------------------------------------------------------
def shims(x):
    return [cyl_y(9.4, 18.74, OUT_Y, x) - cyl_y(3.3, 0, 30, x), cyl_y(9.4, -OUT_Y, -18.55, x) - cyl_y(3.3, -30, 0, x)]


FRONT = ("cone", "petals", "printed")      # heads that share the LED plate of the cone


def parts():
    """name -> (frame, material, shape, heads): `heads` is None for a part that every head uses."""
    luxo = lambda n: import_brep(LUXO / f"{n}.brep")  # noqa: E731
    sv, bolts = l.servo(), l.bolt_circle()
    p = {n: ("base", d["material"], luxo(n), None) for n, d in json.loads((LUXO / "index.json").read_text()).items() if d["frame"] == "base" and n != "base_shell"}
    return p | {
        "base_shell": ("base", "dark", base_shell(), None),
        "top_plate": ("base", "alu", Pos(0, 0, Z_LID) * extrude(lid(), T), None),
        "turntable": ("yaw", "disc", Pos(0, 0, Z_LID) * extrude(turntable(), T), None),
        "hub_yaw": ("yaw", "steel", cyl_z(9.4, 49.72, 54.74) - group(cyl_z(M3, 40, 60, a, b) for a, b in l.bolt_circle(phase=45)), None),
        "column": ("yaw", "alu", column() - sinks(joint_screws("yaw")), None),
        "grommet": ("yaw", "dark", cyl_z(R_SLEEVE - .1, Z_LID, Z_LID + T, X_SLEEVE) - cyl_z(3.5, 0, 99, X_SLEEVE), None),
        "lower_shims": ("shoulder", "steel", group(shims(0) + shims(LL)), None),
        "upper_rods": ("elbow", "steel", group(rod(x, z, IN_R + T, IN_L) for x, z in UP_RODS), None),
        "fork_shims": ("wrist", "steel", group(shims(0) + [cyl_z(9.4, FORK_TOP, ZH - 18.72) - cyl_z(3.3, 0, 60)]), None),
        "clips_low": ("shoulder", "dark", group(clip(x, 15.2, Z_CLIP_LOW, Z_CLIP_LOW - 4.6, 15.2, None) for x in (34.0, LL - 48)), None),
        "clips_up": ("elbow", "dark", group(clip(x, 15, Z_CLIP_UP, 15, Z_CLIP_UP + 4.6, 12.7) for x in (21.0, LU - 21)), None),
        "head_low": ("roll", "alu", head_plate(1) - sinks(joint_screws("roll")) - sinks(bulkhead_screws()[1]), None),
        "head_high": ("roll", "alu", head_plate(-1) - sinks(joint_screws("roll")) - sinks(bulkhead_screws()[1]), None),
        "head_rods": ("roll", "steel", group(cyl_z(2.5, Z_LOW, Z_HIGH, x, y) for x, y in HEAD_RODS), None),
        "head_clip": ("roll", "rubber", head_grommet(), None),
        "bulkhead": ("roll", "alu", yz(bulkhead(), X_BULK, T) - sinks(bulkhead_screws()[0]), None),
        "light_plate": ("roll", "alu", yz(light_plate(), X_PLATE, T) - sinks(plate_screws(X_PLATE)), FRONT),
        "light_rods": ("roll", "steel", group(cyl_x(2.5, X_BULK + T, X_PLATE, y, ZH + z) for y, z in LIGHT_RODS), ("cone",)),
        "cover_rods": ("roll", "steel", group(cyl_x(2, X_PLATE + T, 74.5, y, ZH + z) for y, z in COVER_RODS), FRONT),
        "camera_rods": ("roll", "steel", group(cyl_x(2, l.X_CAMERA, X_PLATE, y, ZH + z) for y, z in CAMERA_HOLES), FRONT),
        "camera_cover": ("roll", "dark", yz(cover(), 74.5, 1.2), FRONT),
        "diffuser": ("roll", "diffuser", luxo("diffuser"), FRONT),
        **{n: (*v, FRONT) for n, v in head_wires().items()},
        "x_servo_shoulder": ("yaw", "servo", Pos(0, 0, ZS) * Rot(0, 90, 0) * sv, None),
        "x_servo_elbow": ("elbow", "servo", sv, None),
        "x_servo_wrist": ("elbow", "servo", Pos(LU, 0, 0) * Rot(0, 180, 0) * sv, None),
        "x_servo_roll": ("roll", "servo", Pos(0, 0, ZH) * Rot(90, 0, 0) * Rot(0, 0, 180) * sv, None),
        "x_led_ring": ("roll", "led", luxo("x_led_ring"), FRONT), "x_camera": ("roll", "camera", luxo("x_camera"), FRONT),
        "x_screws_lower": ("shoulder", "steel", button_screws(bolts + [(LL + a, b) for a, b in bolts]), None),
        "x_screws_fork": ("wrist", "steel", button_screws(bolts), None),
        "x_screws_upper": ("elbow", "steel", heads_of(joint_screws("elbow")), None),
        "x_screws_column": ("yaw", "steel", heads_of(joint_screws("yaw")), None),
        "x_screws_head": ("roll", "steel", heads_of(joint_screws("roll")), None),
        "x_screws_bulkhead": ("roll", "steel", heads_of(sum(bulkhead_screws(), [])), None),
        "x_screws_cover": ("roll", "steel", heads_of(front_screws(X_PLATE, 75.7, COVER_RODS)), FRONT)}
