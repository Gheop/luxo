"""Dimensioned model of the lamp. Units: mm. The table is z = 0, the lamp looks towards +X.

Each part is drawn in the frame of its joint (see frames()), so a pose never changes the parts.
Joint spacing and shoulder height match the Autonomous lamp (Apache-2.0), so its animations still work.
"""

import math
import sys
from pathlib import Path

from build123d import (Align, Axis, Box, Compound, Cone, Cylinder, FontStyle, Location, Plane, Polyline, Pos, Rot, Sphere, Spline,
                       chamfer, extrude, fillet, import_brep, make_face, revolve,
                       Edge, Part, RectangleRounded, Solid, Text, Circle, sweep, Vector)

from nanocct.BRepFilletAPI import BRepFilletAPI_MakeFillet

HERE = Path(__file__).resolve().parent
BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)

# --- Reference dimensions -----------------------------------------------------------------
SHOULDER = (0.0, 96.76)            # x, z
ELBOW = (-95.12, 195.38)
WRIST = (-22.40, 261.23)
L_LOWER = math.dist(SHOULDER, ELBOW)       # 137.0
L_UPPER = math.dist(ELBOW, WRIST)     # 98.1
A_LOWER = math.degrees(math.atan2(ELBOW[1] - SHOULDER[1], ELBOW[0] - SHOULDER[0]))
A_UPPER = math.degrees(math.atan2(WRIST[1] - ELBOW[1], WRIST[0] - ELBOW[0]))

# ST3215 servo, Waveshare drawing: shaft 10.11 from the edge, 45.22 × 24.72 body, horns at ±18.53
S_FRONT, S_REAR, S_WIDTH, FACE = 10.11, 35.11, 24.72, 18.525
FACE_LEFT = 18.72                   # the driven horn sticks out 0.2 mm more than the idler
GAP = 0.25                       # print clearance around components
BOLT_R = 14 / 2                     # bolt circle radius of the horns (4 × M3)
M2_SEAT = 20.6                     # under the heads of the servo screws: 1.2 mm of plastic at the thinnest
WIRE_FLOOR = -20.7                 # bottom of the channel behind each servo: two flat rows of 3 wires
# 6804 bearing: 20 × 32 × 7
RI, RE, RL = 10.0, 16.0, 7.0
Y_BEARING = 17.8                    # where the bearing starts; it ends at 24.8
Y_BODY = 24.8                   # half width of the column and upper arm
Y_CHEEK, T_CHEEK = 25.3, 5.4       # side plates of the lower arm
R_BODY = 20.5                   # half height of the bodies around the bearings

BASE, R_BASE, T_BASE = 186.0, 30.0, 3.0
R_FOOT, A_FOOT = 20.2, math.radians(30)     # from the middle of the round corner of the base to the foot; direction, off the diagonal to clear a post
FEET = [(a * (63 + R_FOOT * math.cos(A_FOOT)), b * (63 + R_FOOT * math.sin(A_FOOT))) for a in (-1, 1) for b in (-1, 1)]
X_MICS = 87.0
Z_BOTTOM, Z_DECK = 6.0, 58.7
Z_THRUST, H_THRUST = 49.7, 5.04     # AXK4565 thrust bearing: 45 × 65, 3 mm + two 1 mm washers
R_CUP = 34.6
R_INSERT = 2.0                      # ruthex M3 × 5.7: Ø 4.6 in a Ø 4.0 hole, 6.7 mm deep at least
Z_MICS = 45.5                      # microphone bar, behind the front face
SPEAKER, R_SPEAKER = (-57.0, -49.0), 26.25     # at the rear, facing the table
Y_BUTTON, Z_BUTTON, X_BUTTON = -16.0, 30.0, -84.0  # push button in the rear face; x of the front of its perfboard
BOARD, ADAPTER = (41.6, -56.5), (-11.2, -57.5)  # centres of the reSpeaker board and of the servo adapter
Z_BOARDS = 24.4                  # underside of the circuit boards

Z_HEAD_HORN = 44.0          # above the wrist axis
Z_HEAD = Z_HEAD_HORN + FACE # optical axis

# Allowed travel, in degrees around the rest pose. check.py verifies it is collision-free.
LIMITS = {"yaw": (-120, 120), "shoulder": (-22, 50), "elbow": (-92, 45), "wrist": (-40, 65), "roll": (-80, 80)}
MIN_SHOULDER_ELBOW = -57           # upper arm 9° past vertical: any further and the lamp would lean backwards
MAX_SHOULDER_ELBOW = 70            # otherwise, with the base turned 45°, the shade hits a corner of the base (see clearance.py)
MAX_ELBOW_WRIST, MAX_DIVE = 60, 95  # beyond this, the shade touches the arms or the base


def cyl_y(r, y0, y1, x=0.0, z=0.0):
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))


def cyl_x(r, x0, x1, y=0.0, z=0.0):
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, abs(x1 - x0))


def cyl_z(r, z0, z1, x=0.0, y=0.0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(r, abs(z1 - z0))


def block(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def prism(side, radius, z0, z1):
    return Pos(0, 0, z0) * extrude(RectangleRounded(side, side, radius), z1 - z0)


def bolt_circle(n=4, r=BOLT_R, phase=0):
    return [(r * math.cos(math.radians(phase + 360 * i / n)), r * math.sin(math.radians(phase + 360 * i / n)))
            for i in range(n)]


def pocket_body(x0, x1):
    """Room for the body of a servo. The corners are round: a sharp one is where the layers would split under torque."""
    side = lambda y, r: Pos((x0 + x1) / 2, 0, 0) * Rot(0, 90, 0) * extrude(RectangleRounded(S_WIDTH + 2 * GAP, 2 * y, r), (x1 - x0) / 2, both=True)  # noqa: E731
    return (side(16.8, 0.8) & block(x0, x1, -20, 0, -20, 20)) + (side(16.8, 1.9) & block(x0, x1, 0, 20, -20, 20))


def servo_pocket():
    """Tunnel the servo slides into, output shaft along Y, body towards +X. The horns are then fitted from the sides, through the bearing bore."""
    return (pocket_body(-60, S_REAR + GAP) + block(-60, S_REAR + GAP, -19.4, 19.4, -9.8, 9.8)
            + cyl_y(10.6, -Y_BODY - 1, Y_BODY + 1)
            + block(16.2, S_REAR + 1.5, WIRE_FLOOR, 0, -7, 7))        # the servo's wires leave over its rear cover


def wrist_pocket():
    """Like servo_pocket, but closed on the shaft side: the horns are fitted after the rounded end of the arm, from the sides."""
    return (pocket_body(-60, S_REAR + GAP) + block(-60, 30, -19.4, 0, -9.5, 9.5)
            + block(16.2, S_REAR + 1.5, WIRE_FLOOR, 0, -7, 7) + block(11, 16.3, WIRE_FLOOR, 0, -9.6, 9.6))


def servo_screws():
    """M2 screws through the sides into the servo's holes. The body is not symmetrical: 29.0 on the left, 32.75 on the right."""
    v = None
    for y, x in ((1, 29.0), (-1, 32.75)):
        for z in (-10.2, 10.2):
            t = cyl_y(1.05, y * 15, y * 40, x, z) + cyl_y(2.2, y * M2_SEAT, y * 40, x, z)
            v = t if v is None else v + t
    return v


PAD = 0.08                            # play left between the pads and a servo; sand them if it does not slide in


def pads(*spans, play=PAD):
    """Raised areas that hold a servo without play. Wide, because 1 mm ribs would press all the torque into one line of plastic."""
    v = None
    for x0, x1 in spans:
        for z in (-1, 1):
            for y in (-1, 1):
                t = block(x0, x1, *sorted((y * 7.4, y * 15.9)), *sorted((z * (S_WIDTH / 2 + play), z * (S_WIDTH / 2 + 1))))
                v = t if v is None else v + t
    return v


def cap_seat(y, side, r=None, t=None):
    """Recess and stud hole for a round cap that hides the 4 screws of a horn; y is the outer face."""
    r, t = r or R_CAP, t or T_CAP
    return cyl_y(r + 0.1, side * (y - t), side * (y + 1)) + cyl_y(2.55, side * (y - T_CAP - 2.8), side * (y + 1))


def cap(y, side, r=None, t=None):
    """Pressed in by its split stud; the notch at the edge takes a fingernail or a small screwdriver."""
    r, t = r or R_CAP, t or T_CAP
    c = cyl_y(r, side * (y - t + 0.05), side * y) + cyl_y(2.6, side * (y - T_CAP - 2.5), side * (y - 0.5))
    c -= block(-0.5, 0.5, *sorted((side * (y - 6), side * (y - t))), -4, 4)
    return c - block(-2, 2, *sorted((side * (y - t - 0.1), side * (y - 0.4))), -r - 1, -r + 1)


R_CAP, T_CAP = 10.8, 1.4
T_WIDE = 0.8                          # wide caps, over the whole flange of a hub: one circle to see instead of two


def rims(part, axis, at, reach=4.5):
    """Edges of the holes of the sleeve in a flat face, to round them: the sleeve seems to grow out of the lamp."""
    face = part.faces().filter_by(axis).filter_by(lambda f: abs(f.center().dot(axis.direction) - at) < 0.02)
    return [e for f in face for w in f.inner_wires() for e in w.edges() if abs(e.center().Y) < reach and w.bounding_box().size.Y < 2 * reach]


def bearing_bores():
    return cyl_y(RE + 0.05, Y_BEARING - 0.1, Y_BODY + 1) + cyl_y(RE + 0.05, -Y_BODY - 1, -Y_BEARING + 0.1)


def soften(part, edges, radii=(3.0, 2.0, 1.2)):
    """Round whatever the kernel accepts, trying the largest radius first."""
    for r in radii:
        try:
            p = fillet(edges, r)
            if p.is_valid and len(p.solids()) == 1:
                return p
        except Exception:  # noqa: BLE001, S110
            pass
    print("fillet rejected", len(edges))
    return part


# --- Base ---------------------------------------------------------------------------------
def vents():
    """Tiny holes around the rear corner, next to the Raspberry Pi: large in the middle, fading out on both sides. (hole, radius)"""
    c, arc, reach, rows = BASE / 2 - R_BASE, R_BASE * math.pi / 2, 54.0, 9
    holes = []
    for row in range(rows):
        for k in range(-14, 15):
            u, z = (k + (row % 2) / 2) * 4.2, 21 + row * 3.6              # distance along the wall from the middle of the corner
            fade = 1 - (u / reach) ** 2 - 0.35 * ((row - (rows - 1) / 2) / ((rows - 1) / 2)) ** 2
            if fade <= 0:
                continue
            t = max(-arc / 2, min(arc / 2, u))
            a, rest = math.radians(135) - t / R_BASE, u - t               # rest: beyond the arc, on the flat walls
            n = (math.cos(a), math.sin(a))
            p = (-c + (R_BASE + 1) * n[0] + rest * n[1], c + (R_BASE + 1) * n[1] - rest * n[0], z)
            r = 0.9 + 0.55 * min(1, 1.25 * fade)                      # under 1.8 mm across, a 0.4 mm nozzle clogs them
            holes.append((Plane(p, z_dir=(-n[0], -n[1], 0)).location * Cylinder(r, T_BASE + 2, align=BOTTOM), r))
    return holes


# --- Clips of the base ---------------------------------------------------------------------
# The bottom plate holds by 8 springy clips, one in each corner and one in the middle of each side. A foot, pushed from below
# right behind a corner clip, keeps it from bending back: with the feet in place, the plate cannot come off.
# Profiles: distance from the middle of the corner (the wall is at 27), height.
Z_CLIP, CLIP_BITE = 22.4, 0.85                                       # the shoulder sits between two rows of vents
CLIP = [(25.5, 20), (24.6, Z_BOTTOM + 4), (24.6, Z_BOTTOM + 2.9),          # thinner towards the tip: the whole arm bends
        (26.85, Z_BOTTOM + 2.9), (26.85, Z_CLIP), (26.85 + CLIP_BITE, Z_CLIP + CLIP_BITE), (26.85 + CLIP_BITE, Z_CLIP + 1.7), (26.6, 27.2), (25.5, 27.2)]
NOTCH_AT = [(26, Z_CLIP - 0.85), (28, Z_CLIP + 1.15), (28, Z_CLIP + 2.1), (26, 28.6)]


def corners():
    """Frames of the 4 corners: origin in the middle of the rounding, x towards the foot."""
    return [Plane((63 * a, 63 * b, 0), x_dir=(a * math.cos(A_FOOT), b * math.sin(A_FOOT), 0), z_dir=(0, 0, 1)).location for a in (-1, 1) for b in (-1, 1)]


def sides():
    """Frames of the clips on the flat walls, clear of the steel bars, the jack and the boards."""
    return [Plane((63 * a + u * b, 63 * b + u * a, 0), x_dir=(a, b, 0), z_dir=(0, 0, 1)).location for a, b, u in SIDE_CLIPS]


SIDE_CLIPS = [(1, 0, 0), (-1, 0, -20), (0, 1, 45), (0, -1, -35)]    # outward direction, place along the wall


def outline(points):
    return Plane.XZ * make_face(Polyline(*points, close=True))


def clips():
    c = extrude(outline(CLIP), 6, both=True)
    pad = extrude(outline([(25.7, 17.4), (24.4, 18.7), (24.4, 22.4), (25.7, 23.7)]), 4, both=True)      # what the foot leans on
    round_ = (revolve(outline([(20, 0), *CLIP[3:-1], (20, 27.2)]), Axis.Z) & extrude(outline([*CLIP[:3], (40, Z_BOTTOM + 2.9), (40, 27.2), CLIP[-1]]), 6, both=True)) + pad
    return [q * round_ for q in corners()] + [q * c for q in sides()]


def mic_rails():
    """The bar (110 × 11 × 1.5 mm) slides up between the front face and two rails, until two clips close under its edge.

    Everything hangs from the ceiling of the base, which is printed upside down: no supports.
    """
    back, low, top = X_MICS - 1.5, Z_MICS - 5.5, Z_DECK - T_BASE + 0.1        # rear face and lower edge of the bar, ceiling
    r = None
    for s in (-1, 1):
        y = lambda a, b: sorted((s * a, s * b))                      # noqa: B023, E731
        rail = block(back - 1.8, X_MICS + 0.1, *y(52, 57), low - 0.5, top) - block(back - 0.1, X_MICS + 1, *y(50, 55.2), 0, low + 11.05)
        clip = outline([(back - 1.7, top), (back - 0.05, top), (back - 0.05, low), (back - 0.05 + MIC_BITE, low - MIC_BITE), (back - 0.05 + MIC_BITE, low - MIC_BITE - 0.4),
                        (back - 0.9, low - 3.6), (back - 1.7, low - 3.6)])
        r = [*(r or []), rail, Pos(0, s * 33, 0) * extrude(clip, 3, both=True)]
    return Compound(children=r)


MIC_BITE = 0.9


def foot_hole():
    return block(R_FOOT - 4.15, R_FOOT + 4.15, -4.15, 4.15, 0, 40)


def foot_collar():
    """Long enough for the prongs of the foot to bend without breaking; open towards the clip."""
    return block(R_FOOT - 6, R_FOOT + 3.7, -6, 6, Z_BOTTOM + 2.9, Z_COLLAR) - foot_hole()


Z_COLLAR = 17.0


def base_shell():
    # Printed upside down: the flat end of a fillet would hang in the air and sag, all around the most visible edge.
    # So the round stops at 45° and a tangent slope finishes it.
    r, raw = 4, prism(BASE, R_BASE, Z_BOTTOM + 3, Z_DECK)
    top = raw.faces().sort_by(Axis.Z)[-1].edges()
    slope = chamfer(top, r * (2 - math.sqrt(2))) & block(-BASE, BASE, -BASE, BASE, Z_DECK - r * (1 - math.sqrt(0.5)), Z_DECK + 1)
    s = fillet(top, r) + slope
    s -= prism(BASE - 2 * T_BASE, R_BASE - T_BASE, 0, Z_DECK - T_BASE)
    s += cyl_z(R_CUP + 2.4, Z_THRUST - 3, Z_DECK - 1)
    s -= cyl_z(R_CUP, Z_THRUST, Z_DECK + 1)
    s -= cyl_z(22.7, 0, Z_THRUST + 1) + block(15, 36, -10, 10, 40, Z_THRUST - 1.4)  # yaw servo connector
    for x in (-42, 43):                                              # yaw cradle mounts
        for y in (-12, 12):
            s += cyl_z(4.2, Z_THRUST - 3, Z_DECK - 1, x, y)
            s -= cyl_z(R_INSERT, Z_THRUST - 4, Z_THRUST + 4, x, y)
    for c in corners():
        s -= c * (revolve(outline(NOTCH_AT), Axis.Z) & block(0, 40, -6.6, 6.6, 0, 60))
    for c in sides():
        s -= c * extrude(outline(NOTCH_AT), 6.6, both=True)
    # Microphone bar: a flat pad inside the front face, 4 small holes
    s += block(X_MICS, 90.5, -57, 57, Z_MICS - 6, Z_DECK - 1)
    for y in (-49.5, -16.5, 16.5, 49.5):
        s -= cyl_x(0.9, 80, 100, y, Z_MICS - 0.65)
    s += mic_rails()
    # Rear face: 12 V jack, then a 6 × 6 × 10 mm tactile switch whose Ø 3.5 stem shows. Its perfboard (14 × 16) drops into
    # a pocket and a post of the bottom plate holds it from behind.
    s -= cyl_x(4.1, -100, -80, 0, 30)
    y, z = Y_BUTTON, Z_BUTTON
    pad = make_face(Polyline((-90.1, z - 9.5), (X_BUTTON + 1.8, z - 9.5), (X_BUTTON + 1.8, z + 9.8), (-90.1, z + 17.7), close=True))
    s += extrude(Plane((0, y, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)).location * pad, 8.6, both=True)
    s -= block(X_BUTTON, -70, y - 7.2, y + 7.2, 10, z + 8.2) + block(X_BUTTON - 4, X_BUTTON + 1, y - 4.2, y + 4.2, z - 4.2, z + 4.2)
    s -= cyl_x(2.0, -100, -80, y, z)
    s -= Compound(children=[cylinder for cylinder, _ in vents()])
    return s


BALLAST = [(-65.0, 65.0, 57.5), (-20.0, 65.0, -57.5)]     # steel bars: x from, x to, y centre; 40 mm wide, 8 mm thick (a common size in DIY shops)


def bottom_plate(bare=False):
    """Carries everything that is not on the shell. The steel bars slide into two tunnels and a tongue clicks behind them.

    bare: without the letters and the holes of the speaker, which carry no load and make the mesh of stress.py too fine.
    """
    z = Z_BOTTOM + 3
    f = prism(BASE - 0.4, R_BASE - 0.2, Z_BOTTOM, z)
    for x0, x1, cy in BALLAST:
        f += block(x0 - 2.4, x1 + 5, cy - 22.4, cy + 22.4, z - 0.1, 19.7)
    for x0, x1, cy in BALLAST:
        f -= block(x0 - 0.3, 80, cy - 20.5, cy + 20.5, z, 17.7)
        f -= block(x1 - 20, x1 + 6, cy - 6, cy - 5, 16.5, 22) + block(x1 - 20, x1 + 6, cy + 5, cy + 6, 16.5, 22)      # tongue
        f += block(x1 + 0.4, x1 + 5, cy - 5, cy + 5, 15.9, 19.7) - Pos(x1 + 5, cy, 14.9) * Rot(0, 45, 0) * Box(3.2, 12, 3.2)
    for x0, x1, cy in BALLAST:                                        # window in the roof: supports come out from above, no tool reaches the end of the tunnel
        f -= block(x0 + 6, x1 - 26, cy - 14, cy + 14, 17, 22)
    for x, d in ((ADAPTER[0], -1), (ADAPTER[0], 1)):                  # the adapter hooks stand in notches of the tunnel walls
        f -= block(x - 6, x + 6, *sorted((-57.5 + d * 20.2, -57.5 + d * 23)), z, 22)
    for holes, seat, top, r in BOARDS:                                # posts, with a pin through each mounting hole
        for x, y in holes:
            f += cyl_z(r + 1.6, z - 0.1, seat, x, y) + Pos(x, y, seat - 0.1) * Cone(r, r - 0.3, top - seat + 0.7, align=BOTTOM)
    for x0, x1, cy in BALLAST:
        f -= block(x0 - 0.3, 80, cy - 20.5, cy + 20.5, z, 17.7) - block(x1 + 0.3, x1 + 5.1, cy - 5, cy + 5, 13, 20)   # keep the posts out of the tunnels, but not the catch of the tongue
    sx, sy = SPEAKER                                                  # speaker: grille underneath, 4 clips around it
    holes = [(3.8 * (a + b / 2), 3.8 * b * math.sqrt(0.75)) for a in range(-12, 13) for b in range(-7, 8)]      # honeycomb, half open: the sound must not choke here
    if not bare:
        f -= Compound(children=[cyl_z(1.45, 0, z + 1, sx + x, sy + y) for x, y in holes if math.hypot(x, y) < 21.5])
    f += cyl_z(3.4, z - 0.1, z + 1.4, *SPEAKER_LUGS[0]) + Pos(*SPEAKER_LUGS[0], z + 1.3) * Cone(1.8, 1.5, 2.2, align=BOTTOM)     # in the hole of a lug: it cannot turn
    for a in FINGERS:
        cut, add = speaker_clips(a)
        f = f - cut + add
    f += block(47.4, 77.6, -23.1, 33.1, Z_BOTTOM + 2, 13) - block(49, 76, -21.5, 31.5, z, 20)   # tray for the 5 V converter
    f += block(-85.3, -67.7, 34.2, 61.8, Z_BOTTOM + 2, 13) - block(-83.7, -69.3, 35.8, 60.2, z, 20)   # tray for the LED driver
    x, y = X_BUTTON, Y_BUTTON                                         # holds the board of the button against the shell
    f += block(x + 0.1, x + 5.5, y - 6.2, y + 6.2, Z_BOTTOM + 2, Z_BUTTON - 8.3)
    for side in (-1, 1):
        f += block(x + 1.8, x + 5.5, *sorted((y + side * 4.0, y + side * 6.1)), 12, Z_BUTTON + 5)
    f -= block(40, 90, -4, 14, z, 20)
    f += block(-70, -47.6, -11, 11, Z_BOTTOM + 2, 12) - block(-68.4, -49, -9.6, 9.6, z, 20)   # tray for the wire connectors
    for h in HOOKS:                                                    # last: the cuts above would saw them off
        f += hook(*h)
    for c in corners():
        f = f + c * foot_collar() - c * foot_hole()
    for c in clips():
        f += c
    f -= block(-94, -90.4, -6, 6, z - 1, z + 1)                        # for the screwdriver that opens the base
    for name in () if bare else LABELS:
        f += label(*name)
    return f



# name of what goes there, centre, surface, height of the letters, angle
Z_ROOF = 19.7
LABELS = [
    ("RASPBERRY PI 5", (-14, 39.6), Z_ROOF, 4.4, 0), ("RESPEAKER", (41.6, -40.2), Z_ROOF, 4.4, 0), ("SERVOS", (-10.8, -40.6), Z_ROOF, 3.8, 0),
    ("5 V", (42.5, 5), Z_BOTTOM + 3, 5, 90), ("LED", (-76, 28.5), Z_BOTTOM + 3, 5, 0), ("SPEAKER", (-55, -15.3), Z_BOTTOM + 3, 4.4, 0),
    ("12 V", (-59, 15.5), Z_BOTTOM + 3, 5, 0),
]


def label(name, at, z, height, angle):
    """Raised letters, two layers of 0.3 mm. Bold: a stroke must be wider than the 0.4 mm nozzle."""
    text = Text(name, height / 0.716, font="Arial", font_style=FontStyle.BOLD)          # 0.716: height of a capital for a font size of 1
    c = text.bounding_box().center()
    return extrude(Pos(*at, z - 0.1) * Rot(0, 0, angle) * Pos(-c.X, -c.Y, 0) * text, 0.7)


PI = (-24.5, 57.6)
# mounting holes, underside and top of the circuit board, pin radius
BOARDS = [
    ([(PI[0] + a, PI[1] + b) for a in (-29, 29) for b in (-24.5, 24.5)], Z_BOARDS, Z_BOARDS + 1.4, 1.2),
    ([(BOARD[0] + a, BOARD[1] + b) for a in (-31.25, 31.25) for b in (-22.1, 22.1)], Z_BOARDS + 1.6, Z_BOARDS + 3.2, 1.45),
    ([(ADAPTER[0] + a, ADAPTER[1] + b) for a in (-13.6, 14.4) for b in (-18.5, 18.5)], Z_BOARDS + 2, Z_BOARDS + 3.6, 0.95),   # room for its solder joints
]
# edge of the board (middle of the hook), outward direction, height to hold, width
HOOKS = [
    ((-28, 29.6), (0, -1), Z_BOARDS + 1.4, 8), ((14, 29.6), (0, -1), Z_BOARDS + 1.4, 8),
    ((-53.5, 85.6), (0, 1), Z_BOARDS + 1.4, 6), ((20, 85.6), (0, 1), Z_BOARDS + 1.4, 8),
    ((20, BOARD[1] - 26.1), (0, -1), Z_BOARDS + 3.2, 8), ((50, BOARD[1] - 26.1), (0, -1), Z_BOARDS + 3.2, 8),
    ((10.8, BOARD[1] + 26.1), (0, 1), Z_BOARDS + 3.2, 8), ((72.2, BOARD[1] + 26.1), (0, 1), Z_BOARDS + 3.2, 7),
    ((ADAPTER[0], ADAPTER[1] - 21), (0, -1), Z_BOARDS + 3.6, 8), ((ADAPTER[0], ADAPTER[1] + 21), (0, 1), Z_BOARDS + 3.6, 8),
    ((49.2, 5), (-1, 0), 24.0, 8), ((75.8, 5), (1, 0), 24.0, 8),      # 5 V converter
]


def hook(edge, out, top, width):
    """Springy hook at the edge of a board: 1.6 mm thick, bends 1 mm (under 1 % strain in PLA for 17 mm of height)."""
    t = top + 0.15
    p = make_face(Polyline((0.15, Z_BOTTOM + 2.9), (0.15, t), (-0.85, t), (-0.85, t + 0.5), (0.5, t + 2.0), (1.75, t + 2.0), (1.75, Z_BOTTOM + 2.9), close=True))
    plane = Plane((*edge, 0), x_dir=(*out, 0), z_dir=(out[1], -out[0], 0))
    return plane.location * extrude(p, width / 2, both=True)


SPEAKER_LUGS = [(SPEAKER[0] + s * 30 * math.sqrt(0.5), SPEAKER[1] - s * 30 * math.sqrt(0.5)) for s in (-1, 1)]


def sector(r0, r1, z0, z1, a0, a1):
    """Part of a ring around the speaker, from angle a0 to a1 in degrees."""
    wedge = make_face(Polyline((0, 0), *[(60 * math.cos(math.radians(a0 + (a1 - a0) * k / 4)), 60 * math.sin(math.radians(a0 + (a1 - a0) * k / 4))) for k in range(5)], close=True))
    return Pos(*SPEAKER, 0) * ((cyl_z(r1, z0, z1) - cyl_z(r0, z0 - 1, z1 + 1)) & Pos(0, 0, z0 - 1) * extrude(wedge, z1 - z0 + 2))


# Four fingers cut out of the plate, around the rim of the speaker. They bend sideways, along the layers. Their hooks lean at
# 45° on the edge of the rim, 0.15 mm too low on purpose: they press the speaker down, or it would buzz.
FINGERS, FINGER, SPEAKER_BITE = (-22, 68, 158, 248), 44, 0.85        # first angle of each, angle covered (°), mm
R_FINGER, T_FINGER, Z_RIM = R_SPEAKER + 0.2, 2.2, Z_BOTTOM + 7.2


def speaker_clips(a):
    """What to cut and what to add for one finger; it is rooted at angle a."""
    r, t, b = R_FINGER, T_FINGER, a + FINGER
    cut = sector(r - 1, r + t + 1, Z_BOTTOM - 1, Z_BOTTOM + 4, a, b + 2.2)
    h = Z_RIM - 0.35
    hook_ = outline([(r + 0.5, h - 0.5), (r - SPEAKER_BITE, h + SPEAKER_BITE), (r - SPEAKER_BITE, h + 1.5), (r + 0.5, h + 4)])
    add = sector(r, r + t, Z_BOTTOM, Z_RIM + 1, a - 2, b) + sector(r, r + t, Z_BOTTOM, h + 4, b - 12, b)
    return cut, add + (Pos(*SPEAKER, 0) * revolve(hook_, Axis.Z) & sector(20, 40, 0, 40, b - 12, b))


def foot(soft=False):
    """Pushed in from below. Two prongs spread above the collar of the bottom plate and lean on the clip of the corner.

    Printed on its flat side, so that the layers run along the prongs. The hard one (PETG) takes a disc of rubber under it.
    The soft one (TPU 95A) needs none, and its slot closes when you push: then the plastic itself must squeeze through.
    """
    z, slot = Z_BOTTOM, 0.5 if soft else 1.7
    f = cyl_z(8, 0.6, z) + Cone(7.4, 8, 0.6, align=BOTTOM)
    if not soft:
        f -= cyl_z(5.5, -1, 1, 1) + block(-9, 9, -9, 9, -1, 0.3)
    side = [(0, z - 0.1), (4, z - 0.1), (4, Z_COLLAR + 0.05), (4.9, Z_COLLAR + 0.95), (4.9, Z_COLLAR + 1.4), (3.1, 22), (0, 22)]
    pin = make_face(Polyline(*side, *[(-y, h) for y, h in side[::-1]][1:-1], close=True))
    f += extrude(Plane.YZ * pin, 4, both=True)
    f -= block(-9, 9, -slot, slot, 2.4, 30)
    f -= block(-9, -4, -9, 9, -1, 30)                                  # the side to print on
    for y in (-8, 8):
        f -= block(-2.5, 2.5, y - 2, y + 2, z - 1.2, z + 0.1)          # for the screwdriver that pulls it out
    return Pos(R_FOOT, 0, 0) * f


def feet(soft=False):
    return Compound(children=[c * foot(soft) for c in corners()])


def clip_test():
    """One corner of the shell, the same corner of the plate and one foot of each kind, laid as printed: to try the clips first."""
    x = 63 + R_FOOT * math.cos(A_FOOT) - 20
    side = Pos(0, 0, 4) * Rot(0, -90, 0)                             # a foot lies on its flat side
    return {
        "clip_shell": Rot(180, 0, 0) * (base_shell() & block(x, 94, 45, 94, 0, 32)),
        "clip_plate": bottom_plate(bare=True) & block(71, 94, 45, 94, 0, 40),
        "foot_hard": side * Pos(-R_FOOT, 0, 0) * foot(),
        "foot_soft": side * Pos(-R_FOOT, 0, 0) * foot(soft=True),
    }


def bayonet_test():
    """The two halves of the lock between the shade and the rear shell, laid as printed: to try it before the long prints."""
    core = lambda x0, x1, hole: cyl_x(32.5, x0, x1, 0, Z_HEAD) - cyl_x(hole, 0, 90, 0, Z_HEAD)                      # noqa: E731
    down = lambda q, turn, x: Rot(0, turn, 0) * Pos(-x, 0, -Z_HEAD) * q                      # noqa: E731
    return {
        "bayonet_shell": down(head_rear() & core(4.5, X_SEAM, 23.3), 90, X_SEAM),
        "bayonet_shade": down(lampshade() & core(10, X_BULKHEAD, 18.5), 90, X_BULKHEAD),
    }


def insert_test():
    """Four posts like those of the base, to practise the heat-set inserts on."""
    b = block(-25, 25, -7, 7, 0, 3)
    for x in (-18, -6, 6, 18):
        b += cyl_z(4.2, 2, 11, x)
        b -= cyl_z(R_INSERT, 4, 12, x)
    return b


def yaw_cradle():
    """Hangs under the deck and clamps the yaw servo from below."""
    z = Z_THRUST - FACE_LEFT
    b = block(-S_FRONT - 3.2, S_REAR + 4.6, -S_WIDTH / 2 - 3.2, S_WIDTH / 2 + 3.2, z - 18.6, Z_THRUST - 3.1)
    b += block(-47, 48, -16.6, 16.6, Z_THRUST - 7, Z_THRUST - 3.1)
    b += block(35, 48, -18.5, 18.5, Z_THRUST - 14, Z_THRUST - 3.1) - block(S_REAR + 4.6, 50, -15.6, 15.6, 0, Z_THRUST - 7)   # gussets: the ears bent
    b -= block(-S_FRONT - GAP, S_REAR + GAP, -S_WIDTH / 2 - GAP, S_WIDTH / 2 + GAP, z - 16.5, 60)
    b -= cyl_z(11, 0, 60) + block(4, S_REAR - 4, -9.6, 9.6, 0, 60)
    z = Z_THRUST - 17                                                 # servo cable passage, with a round top: sharp corners split there
    b -= block(S_REAR - 12, S_REAR + 10, -8, 8, 0, z - 5) + block(S_REAR - 12, S_REAR + 10, -3, 3, 0, z)
    for y in (-3, 3):
        b -= cyl_x(5, S_REAR - 12, S_REAR + 10, y, z - 5)
    # The cable turns with the turntable around the rear side: nothing above z = 29.5 there.
    b -= block(-60, 14, S_WIDTH / 2 + GAP, 30, 29.5, 60) + block(-60, 14, -30, -S_WIDTH / 2 - GAP, 29.5, 60) + block(-60, -S_FRONT - GAP, -30, 30, 29.5, 60)
    for s in (-1, 1):
        b += block(-47, -12, min(s * 10.8, s * 18.6), max(s * 10.8, s * 18.6), 20.5, 29.5) + block(-48.5, -37, min(s * 7.4, s * 18.6), max(s * 7.4, s * 18.6), 20.5, Z_THRUST - 3.1)
        b -= cyl_z(3.2, 0, Z_THRUST - 8, -42, s * 12)
    for x in (-42, 43):
        for y in (-12, 12):
            b -= cyl_z(1.7, 0, 60, x, y)
    return b


# --- Pivot and shoulder column ------------------------------------------------------------
CABLE_EXIT, R_PASSAGE = ((-15.2, 64.0), (-31, 75)), 4.8


def column():
    """Turntable and shoulder in one piece. Bolt it to the yaw horn through the servo pocket, then drop the shoulder
    servo in from the top and close with the cap: no screw shows, and the lower arm's side plates hide the sides.
    """
    ze = SHOULDER[1]
    c = block(-R_BODY, R_BODY, -Y_BODY, Y_BODY, Z_DECK - 1, ze) + cyl_y(R_BODY, -Y_BODY, Y_BODY, 0, ze)
    c = soften(c, [e for e in c.edges() if abs(abs(e.center().Y) - Y_BODY) < 0.01 and e.center().Z > Z_DECK])
    c += cyl_z(R_CUP - 0.6, Z_THRUST + H_THRUST, Z_DECK)
    c = soften(c, [e for e in c.edges() if abs(e.center().Z - Z_DECK) < 0.01 and e.length < 60 and max(abs(e.center().X), abs(e.center().Y)) < 27], (2.0, 1.5, 1.0))
    c += cyl_z(10.4, Z_THRUST + 0.02, Z_DECK)
    c += cyl_z(22.35, Z_THRUST + 0.6, Z_DECK)                         # full disc: the horn screws pull on 5 mm of plastic, not on its rim
    c -= Pos(0, 0, ze) * (Rot(0, 90, 0) * servo_pocket() + bearing_bores())
    c -= Pos(0, 0, ze + 0.45) * bearing_bores()                       # the top of each seat may sag a little: printed without supports, hidden by the arm
    c += Pos(0, 0, ze) * Rot(0, 90, 0) * pads((-10, 3), (23, S_REAR))
    c -= Pos(0, 0, ze) * Rot(0, 90, 0) * lid_seat()
    c -= block(-7, 7, WIRE_FLOOR, 7, Z_DECK, ze - S_REAR) + block(-15, 0, -5, 5, Z_DECK, ze - S_REAR)   # its wires pass under the servo
    for x, y in bolt_circle():
        c -= cyl_z(1.7, 40, 70, x, y) + cyl_z(3.1, Z_DECK - 3.4, 70, x, y)
    # Round cable passage: up through the turntable, then out of the rear face along the sleeve.
    c -= block(-15, -8, -5, 5, Z_DECK, 69)                            # the shoulder servo's own wires join in here
    (x0, z0), (x1, z1) = CABLE_EXIT
    c -= cyl_z(4.3, 40, z0, x0) + Pos(x0, 0, z0) * Sphere(4.3) + Pos(x0, 0, Z_THRUST + 0.5) * Cone(5.4, 4.3, 1.1, align=BOTTOM)
    c -= Plane((x0, 0, z0), z_dir=(x1 - x0, 0, z1 - z0)).location * Cylinder(R_PASSAGE, 40, align=BOTTOM)
    mouth = [e for e in c.edges() if e.geom_type.name == "ELLIPSE" and abs(e.center().X + R_BODY) < 0.01 and abs(e.center().Y) < 1 and e.center().Z < 80]
    return soften(c, mouth, (2.0, 1.5, 1.0))


Z_TUNNEL = 11.4
Z_SLEEVE = 15.7                   # inside the upper arm, just above the servos
UPPER_SLEEVE = [(15, 27), (28, Z_SLEEVE), (55, Z_SLEEVE), (61, 27)]
# Sleeve path: (frame, x, z). "elbow*0.5" is a frame centred on the elbow and turned by half its angle,
# so the sleeve wraps around the joint instead of cutting through it.
ARM_CABLE = [*(("yaw", *p) for p in CABLE_EXIT), ("shoulder", 14, 38), ("shoulder", 24, 20), ("shoulder", 32, Z_TUNNEL), ("shoulder", 56, Z_TUNNEL),
              ("shoulder", 80, Z_TUNNEL), ("shoulder", 93, 20), ("shoulder", 110, 32), ("elbow*0", 0, 36), ("elbow*0.2", 0, 37), ("elbow*0.4", 0, 38),
              ("elbow*0.6", 0, 38), ("elbow*0.8", 0, 37), ("elbow", 0, 35)] + [("elbow", x, z) for x, z in UPPER_SLEEVE] + [
              ("roll", -68, Z_HEAD - 28), ("roll", -64, Z_HEAD - 11), ("roll", -41, Z_HEAD - 11)]


def sleeve_frame(name, pose, frames):
    if "*" not in name:
        return frames[name]
    part = float(name.split("*")[1])
    return frames["shoulder"] * Pos(L_LOWER, 0, 0) * Rot(0, part * (A_LOWER - A_UPPER + pose.get("elbow", 0)), 0)


def cable(yaw=0.0):
    """Centre line of the sleeve (Ø 6.6) from base to column; it twists between the fixed and turning sides."""
    r = lambda radius, a, z: (-radius * math.cos(math.radians(a)), -radius * math.sin(math.radians(a)), z)  # noqa: E731
    return [(-20, 0, 24), r(20.0, 0.25 * yaw, 33), r(19.6, 0.7 * yaw, 40), r(17.6, 0.95 * yaw, 46), r(15.2, yaw, 51), r(15.2, yaw, 59)]


# --- Lower arm: one piece (frame: shoulder, +X towards the elbow) ----------------------------
HUB_GRIP, NECK_GRIP = 7.9, 3.4        # plastic under the screw heads: leaves 2.1 mm of M3 × 10 and 2.6 mm of M3 × 6 in the horns
T_FLANGE, R_FLANGE, SQUARE = 1.5, 13.5, 21.0
H_SQUARE = 2.9                        # the squares carry all the torque: at 1.6 mm they were the weak point of the arm
ARM_BODY = (25.0, 87.0)


def lower_arm():
    """Two side plates and a hollow body for the cables. Printed lying on one plate: the supports only touch the inner faces.

    The hubs are separate parts: a one-piece arm could not slide over the bearings.
    """
    y1 = Y_CHEEK + T_CHEEK
    outline = block(0, L_LOWER, -y1, y1, -R_BODY, R_BODY) + cyl_y(R_BODY, -y1, y1) + cyl_y(R_BODY, -y1, y1, L_LOWER)
    outline = soften(outline, [e for f in (outline.faces().sort_by(Axis.Y)[0], outline.faces().sort_by(Axis.Y)[-1]) for e in f.edges()], (2.4, 1.6))
    b = outline - block(-50, 200, -Y_CHEEK, Y_CHEEK, -60, 60)
    # Rounded block, short enough for the upper arm to fold without a notch.
    x0, x1 = ARM_BODY
    b += Pos((x0 + x1) / 2, 0, 0) * Rot(90, 0, 0) * Pos(0, 0, -Y_CHEEK - 0.5) * extrude(RectangleRounded(x1 - x0, 35, 14), 2 * Y_CHEEK + 1)
    m = (x0 + x1) / 2
    b -= block(m - 12, m + 12, -40, 40, -5, 5) + cyl_y(5, -40, 40, m - 12) + cyl_y(5, -40, 40, m + 12)   # oval, open right through
    b -= cyl_x(4.2, 38, 74, 0, Z_TUNNEL)                              # the sleeve runs behind the oval, out of sight
    for (xa, xc), way in (((32, 24), -1), ((80, 93), 1)):             # and comes out in one bend: no corner inside, a clean edge outside
        d = Vector(xc - xa, 0, 20 - Z_TUNNEL).normalized()
        corner = Vector(xa, 0, Z_TUNNEL)
        bend = Spline(Vector(xa - 6 * way, 0, Z_TUNNEL), corner + d * 6, corner + d * 25, tangents=[(way, 0, 0), d])
        b -= sweep(Plane(bend @ 0, z_dir=bend % 0) * Circle(4.2), path=bend)
    for x in (0, L_LOWER):
        for s in (-1, 1):
            b -= cyl_y(R_FLANGE + 0.12, s * (y1 - T_FLANGE), s * (y1 + 1), x)
            b -= cyl_y(RI + 0.15, s * (Y_CHEEK - 1), s * (y1 + 1), x)
            p = extrude(RectangleRounded(SQUARE + 0.2, SQUARE + 0.2, 4), H_SQUARE + 0.1)
            b -= Pos(x, s * (y1 - T_FLANGE), 0) * Rot(90 * s, 0, 0) * p
    mouths = [e for e in b.edges() if abs(e.center().Y) < 0.1 and 26 < e.length < 29 and e.center().Z > 9 and min(abs(e.center().X - x) for x in (33.9, 85.3)) < 0.5]
    return soften(b, mouths, (0.7, 0.5))


def hub(side=1):
    """Fits from outside: flush flange, square section that carries the torque, shaft through the bearing to the horn."""
    y1 = Y_CHEEK + T_CHEEK
    m = cyl_y(R_FLANGE, y1 - T_FLANGE, y1 - T_WIDE)
    m += Pos(0, y1 - T_FLANGE + 0.01, 0) * Rot(90, 0, 0) * extrude(RectangleRounded(SQUARE, SQUARE, 4), H_SQUARE)
    # Ribs to crush, two on each side of the square: 0.1 mm of play here would be 2 mm at the end of the arm
    for k in (-6, 6):
        for sign in (-1, 1):
            r = SQUARE / 2 - 0.4
            m += cyl_y(0.5, y1 - T_FLANGE - H_SQUARE + 0.6, y1 - T_FLANGE, k, sign * r) + cyl_y(0.5, y1 - T_FLANGE - H_SQUARE + 0.6, y1 - T_FLANGE, sign * r, k)
    m += cyl_y(RI - 0.06, (FACE_LEFT if side > 0 else FACE) + 0.05, y1 - 2)
    for x, z in bolt_circle(phase=45):
        m -= cyl_y(1.7, 0, 60, x, z) + cyl_y(3.1, (FACE_LEFT if side > 0 else FACE) + HUB_GRIP, 60, x, z)
    m -= cyl_y(3.2, 0, FACE + 1.2) + cap_seat(y1, 1, R_FLANGE + 1, T_WIDE)
    m = m if side > 0 else m.mirror(Plane.XZ)
    # The two sides differ by 0.2 mm only: name them on the end that rests on the horn, hidden once fitted.
    end = side * ((FACE_LEFT if side > 0 else FACE) + 0.05)
    name = Text("L" if side > 0 else "R", 4 / 0.716, font="Arial", font_style=FontStyle.BOLD, align=(Align.CENTER, Align.CENTER))
    return m - Plane((6.6, end, 0), x_dir=(side, 0, 0), z_dir=(0, -side, 0)).location * extrude(name, 0.5, both=True)


# --- Upper arm (frame: elbow, +X towards the wrist) ----------------------------------------
WRIST_END = 13.3                     # the arm stops this far from the wrist axis, just behind the legs of the fork (radius 12.5)
X_END = L_UPPER - WRIST_END
R_NOSE, Y_NOSE = 20.5, 18.1           # the fork leaves 22 mm above the axis and 18.5 mm on each side
NOSE_PEGS = [(y, z) for y in (-11, 11) for z in (-16.6, 16.6)]


X_DISC, R_DISC = L_UPPER - 30.9, 13.5     # round caps over the screws of the wrist servo, as wide as the hubs


def lean_back(x):
    """What to cut above the axis so that the end of the arm leans back, by 1.2 mm at the top."""
    return extrude(Plane.XZ * make_face(Polyline((x, 0), (x - 1.23, R_BODY), (x - 1.23, 40), (x + 30, 40), (x + 30, 0), close=True)), 40, both=True)


def fade(part, edges, radius):
    """Round edges with a radius that depends on the place: next to nothing where two parts meet, so that no notch shows."""
    f = BRepFilletAPI_MakeFillet(part.wrapped)
    for e in edges:
        if not f.Contour(e.wrapped):
            f.Add(e.wrapped)
    for i in range(1, f.NbContours() + 1):
        for k in range(1, f.NbEdges(i) + 1):
            f.SetRadius(1.0, i, k)
        for k in range(1, f.NbEdges(i) + 1):
            for v in Edge(f.Edge(i, k)).vertices():
                f.SetRadius(radius(v.center()), i, v.wrapped)
    f.Build()
    return Part(f.Shape())


def upper_arm():
    """One piece, printed lying on one side. The elbow servo goes in from the rear (closed by the heel), the wrist servo from the front."""
    b = block(0, X_END, -Y_BODY, Y_BODY, -R_BODY, R_BODY) + cyl_y(R_BODY, -Y_BODY, Y_BODY)
    # Below the wrist, the sides go on as a crescent around the round legs of the fork. Above, the legs need the room to swing.
    b = (b + block(X_END - 1, L_UPPER, -Y_BODY, Y_BODY, -R_BODY, 0)).clean()
    ends = (X_END, L_UPPER)
    b = soften(b, [e for e in b.edges().filter_by(Axis.Z) if abs(e.center().X - L_UPPER) < 0.05 and abs(e.center().Y) > 20], (5, 4, 3))      # no blunt end under the wrist
    b = soften(b, [e for e in b.edges() if abs(abs(e.center().Y) - Y_BODY) < 0.01 and min(abs(e.center().X - x) for x in ends) > 0.05 and abs(e.center().Z) > 0.05])
    b -= block(X_END, L_UPPER + 1, -19.5, 19.5, -40, 1) + cyl_y(WRIST_END, -40, -19, L_UPPER) + cyl_y(WRIST_END, 19, 40, L_UPPER)
    # The legs keep 5 degrees of margin past the limit: the end of each side leans back a little, without a step
    b -= lean_back(X_END)
    around = [e for e in b.edges() if e.center().X > X_END - 1.3 and abs(abs(e.center().Y) - Y_BODY) < 0.6 and e.center().Z > -13.4 and e.center().Z < 19 and abs(e.center().X - L_UPPER) > 0.1]
    b = fade(b, around, lambda p: 1.5 if p.Z < R_BODY - 0.5 else 0.1)    # nothing along the top, where the wrist cap touches
    b -= servo_pocket() + bearing_bores()
    b += pads((-10, 3), (23, S_REAR))
    b -= lid_seat()
    b -= Pos(L_UPPER, 0, 0) * Rot(0, 180, 0) * (wrist_pocket() + servo_screws())
    b += Pos(L_UPPER, 0, 0) * Rot(0, 180, 0) * pads((WRIST_END + 1.0, 22), (26.5, S_REAR), play=0.15)   # looser: the 4 screws must take the torque first
    for s in (-1, 1):
        b -= cyl_y(R_DISC + 0.1, s * (Y_BODY - T_CAP), s * (Y_BODY + 1), X_DISC)
    for y, z in NOSE_PEGS:
        b -= cyl_x(2.05, X_END - 9, X_END + 1, y, z)
    b -= block(34, 66, -9, 9, -9, 9) + block(34, L_UPPER - 34, WIRE_FLOOR, 9, -7, 7)   # wires join between the servos
    b -= block(38, 60, -3.6, 3.6, 8, 13)                              # and enter the sleeve above
    # The sleeve runs under the top skin, resting on the servos: thread it before fitting them.
    (xa, za), (xb, zb), (xc, zc), (xd, zd) = UPPER_SLEEVE
    b -= block(xb + 1.5, xc - 1.5, -3.6, 3.6, 12, Z_SLEEVE + 3.4)
    for x0, z0, x1, z1 in ((xb, zb, xa, za), (xc, zc, xd, zd)):       # slanted entry and exit
        d = math.dist((x0, z0), (x1, z1))
        b -= Plane((x0, 0, z0), z_dir=(x1 - x0, 0, z1 - z0)).location * Cylinder(3.6, d + 6, align=BOTTOM)
        b -= Pos(x0, 0, z0) * Sphere(3.6)
    return soften(b, rims(b, Axis.Z, R_BODY), (1.2, 0.9))      # the slot inside starts 1.4 mm below


def wrist_cap():
    """Rounded end of the arm: hides the wrist servo. Centred on the wrist axis, so the neck turns around it without touching.

    Slides over the servo from the front and holds with 4 pegs pressed into the arm. Carries no load.
    """
    x0 = -WRIST_END + 0.1
    c = cyl_y(R_NOSE, -Y_NOSE, Y_NOSE) + block(x0 - 3, 0, -Y_NOSE, Y_NOSE, -R_NOSE, R_NOSE)
    # Under the axis, it fills the arm from side to side, just outside the turning legs of the fork, then narrows in a curve
    w, x1 = 19.4, -8.5
    side = Spline((x1, w), (0, Y_NOSE), tangents=[(1, 0), (1, 0)])
    half = make_face(Polyline((0, Y_NOSE), (0, 0), (x0 - 3, 0), (x0 - 3, w), (x1, w)) + side)
    fill = extrude(half, R_NOSE, dir=(0, 0, -1)) + extrude(half.mirror(Plane.XZ), R_NOSE, dir=(0, 0, -1))
    c += fill - (cyl_y(WRIST_END, -40, -Y_NOSE) + cyl_y(WRIST_END, Y_NOSE, 40))
    back = make_face(Polyline((x0 - 30, -40), (x0, -40), (x0, 0), (x0 - 1.23, R_BODY), (x0 - 1.23, 40), (x0 - 30, 40), close=True))       # leans like the end of the arm
    c = (c - extrude(Plane.XZ * back, 40, both=True)).clean()
    c = fade(c, [e for e in c.edges() if abs(abs(e.center().Y) - Y_NOSE) < 0.01 and e.center().X > 5],
             lambda p: 0.12 + 1.08 * min(1, max(0, 1 - p.X / (x0 if p.Z > 0 else x1))))
    c -= block(-60, S_FRONT + GAP, -16.8, 16.8, -S_WIDTH / 2 - GAP, S_WIDTH / 2 + GAP)
    c -= cyl_y(10.3, -40, 40)                                         # the horns, fitted from the sides
    c -= block(-60, 0, -40, 17.4, -3.4, 3.4)                          # the ends of the shaft pass here
    # Tongue across the channel of the wires, which stays open in the arm because the back of the servo slides through it
    x, y0, y1 = -WRIST_END - 1.4, -20.5, -17.05
    tongue = make_face(Polyline((-WRIST_END + 0.6, y1), (-WRIST_END - 0.1, y1), (x, y1 - 1.3), (x, y0), (-WRIST_END - 0.1, y0), (-WRIST_END - 0.1, -Y_NOSE), (-WRIST_END + 0.6, -Y_NOSE), close=True))
    flush = Pos(-L_UPPER, 0, 0) * lean_back(X_END) & block(-30, 30, -40, -Y_NOSE, 0, 40)                       # level with the end of the arm
    c += extrude(tongue, 9.45, both=True) - flush - block(-30, 0, -30, -19.35, -10, 0.4) - block(-30, 0, -19.3, 0, -3.3, 3.3)   # for the sides of the arm and the end of the shaft
    for y, z in NOSE_PEGS:
        c += cyl_x(1.97, -WRIST_END - 8, -WRIST_END + 2, y, z)
    return Pos(L_UPPER, 0, 0) * c


T_LID = 1.6


def lid(play=0.12):
    """Outline of the heel seen from outside: one rounded rectangle, wide enough to cover the stepped opening of the servo."""
    return Rot(0, -90, 0) * extrude(RectangleRounded(26.6 + 2 * play, 40.2 + 2 * play, 4 + play), 40)


def lid_seat():
    return (cyl_y(R_BODY + 1, -30, 30) - cyl_y(R_BODY - T_LID, -30, 30)) & lid()


def heel():
    """Closes the opening of the elbow or shoulder servo. Held by 4 ribs to crush, carries no load. The notch lets a small screwdriver take it out."""
    t = (cyl_y(R_BODY, -30, 30) - cyl_y(R_BODY - T_LID + 0.1, -30, 30)) & lid(0.0)
    t += cyl_y(R_BODY - 1, -19.2, 19.2) & (block(-40, -S_FRONT - 0.6, -15.4, 15.4, -12.45, 12.45) + block(-40, -S_FRONT - 0.6, -19.2, 19.2, -9.6, 9.6))
    t -= bearing_bores() + cyl_y(RE + 0.3, 17.5, 30) + cyl_y(RE + 0.3, -30, -17.5) + block(-16, 0, -13, 13, -9, 9)
    for y in (-10, 10):
        for z in (-1, 1):
            t += Pos(0, y, z * 12.28) * (cyl_x(0.5, -15.8, -12) + Pos(-12, 0, 0) * Rot(0, 90, 0) * Cone(0.5, 0.15, 1.2, align=BOTTOM))
    return t - cyl_x(2.2, -R_BODY - 1, -R_BODY + 9, 0, -14.2)          # half-moon in its edge, for a small screwdriver


# --- Neck and head (frame: wrist, +Z along the neck, +X forwards) ---------------------------
def neck():
    w = Y_NECK
    # Legs and top follow one arch, so that a single round runs along its edge. The turning shade passes just above.
    c = block(-12.5, 12.5, -w, w, 0, 28)
    c = fillet([e for e in c.edges().filter_by(Axis.X) if e.center().Z > 1], 10)
    c = (c + cyl_y(12.5, -w, w)).clean()
    c = soften(c, [e for e in c.edges() if not (e.length > 50 and abs(e.center().Z) < 0.01)], (1.6, 1.2, 0.8))
    inside = block(-20, 20, -FACE - 0.05, FACE_LEFT + 0.05, -20, 22)
    c -= fillet([e for e in inside.edges().filter_by(Axis.X) if e.center().Z > 0], 3)
    c = soften(c, [e for e in c.edges() if abs(abs(e.center().X) - 12.5) < 0.01 and e.center().Z > 1 and abs(e.center().Y) < FACE_LEFT + 0.1], (1.0, 0.7, 0.5))
    c += cyl_z(12, 22, Z_HEAD_HORN)
    for x, z in bolt_circle(phase=45):
        c -= cyl_y(1.7, -40, 40, x, z)
        c -= cyl_y(3.1, FACE_LEFT + NECK_GRIP, 40, x, z) + cyl_y(3.1, -40, -FACE - NECK_GRIP, x, z)
        c -= cyl_z(1.7, 20, 60, x, z) + cyl_z(3.1, 20, Z_HEAD_HORN - 5.5, x, z)
    c -= cap_seat(w, 1) + cap_seat(w, -1)
    c -= cyl_y(3.2, -FACE - 1.4, FACE + 1.4) + cyl_z(3.2, Z_HEAD_HORN - 1.2, 60)
    c -= block(-3.2, 3.2, -FACE - 1.4, FACE + 1.4, -20, 0)            # lets the screw heads of the horns slide in
    return c


Y_NECK = 25.2


# Rear shell and shade follow a single curve (x, radius): the seam at X_SEAM is only a thin line.
# Keep the radius at 34 mm or less up to x = 26, or the turning head rubs on the neck.
PROFILE = [(-47, 27.0), (0, 30.2), (25, 33.6), (60, 62.6), (85, 81.0)]
SLOPES = [(1, 0.05), (1, 0.55)]     # at the rear and at the rim
X_SEAM, T_HEAD = 14.0, 2.4
X_BULKHEAD = X_SEAM + 4.4         # the shade hangs from here: 2.4 mm was too weak to lift the lamp by the rim

# Two bayonets. The shade turns by 28° behind the lip of the rear shell, the light plate by 16° behind the seat of the shade.
# Both lock in the direction that tightens the camera cover. The teeth lean at 45°, which prints without supports.
# In each, a springy arm drops a tooth into a hole: lift it with a small screwdriver to open.
# Angles around the optical axis, from +y towards +z. Below 330° and above 210° the shade teeth would meet the neck.
SHADE_TEETH, SHADE_TURN, SHADE_HALF = (100, 200, 340), 28, 13
PLATE_TEETH, PLATE_TURN, PLATE_HALF = (90, 210, 330), 16, 6


def head_solid(e=0.0):
    """Volume of the head, inset by e mm below the surface; open at the front."""
    ext = Spline(*PROFILE, tangents=SLOPES)
    edge = ext
    if e:
        n = 60
        pts = [(ext @ (i / n), ext % (i / n)) for i in range(n + 1)]
        edge = Spline(*[(q.X + t.Y * e, q.Y - t.X * e) for q, t in pts])
    (xa, ra), (xb, rb) = [((edge @ i).X, (edge @ i).Y) for i in (0, 1)]
    v = revolve(make_face(Polyline((xb, rb), (xb, 0), (xa, 0), (xa, ra)) + edge), Axis.X)
    x0 = PROFILE[0][0] + e
    if e:
        v &= block(x0, 100, -100, 100, -100, 100)
    v = fillet(v.edges().filter_by(lambda c: abs(c.center().X - x0) < 0.01).sort_by(lambda c: c.length)[-1:], 9 - e)
    return Pos(0, 0, Z_HEAD) * v


def whole_skin(part, x0, x1, openings=None):
    """Stop if something cuts through the outer skin of the head, where everybody would see it."""
    skin = (head_solid(0.2) - head_solid(0.9)) & block(x0, x1, -100, 100, Z_HEAD - 100, Z_HEAD + 100)
    if openings:
        skin -= openings
    lost = skin - part
    lost = sum(q.volume for q in lost.solids()) if lost else 0
    assert lost < 1, f"{lost:.0f} mm³ missing in the skin of the head"
    return part


def slice_(a0, a1):
    """Wedge around the optical axis, from angle a0 to a1."""
    n = max(2, math.ceil((a1 - a0) / 15))
    points = [(0, 0)] + [(150 * math.cos(math.radians(a0 + (a1 - a0) * k / n)), 150 * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    return Pos(0, 0, Z_HEAD) * extrude(Plane.YZ * make_face(Polyline(*points, close=True)), 90, both=True)


def head_rear():
    z = Z_HEAD
    rear = block(-60, X_SEAM, -90, 90, z - 90, z + 90)
    n = (head_solid() - head_solid(T_HEAD)) & rear
    inner = head_solid(T_HEAD / 2) & rear
    cradle = block(-39, 10, -15.2, 15.2, z - 30, z + 30) - block(-S_REAR - GAP, 20, -12.6, 12.6, z - 16.9, z + 16.9)
    cradle -= block(-60, 20, -10.4, 10.4, z - 40, z + 40)            # the horns and connector slide through here
    cradle -= block(-28, 2, -30, 30, z - 9, z + 9)
    cradle += block(-39, -S_REAR - GAP, -15.2, 15.2, z - 6, z + 6)
    n += cradle & inner
    lip = revolved([(X_SEAM, 27.4), (12.4, 27.4), (9.0, 30.8), (9.0, 33), (X_SEAM, 33)])
    for a in SHADE_TEETH:                                              # way in, then a stop
        lip -= slice_(a + SHADE_TURN - SHADE_HALF - 0.8, a + SHADE_TURN + SHADE_HALF + 0.8) & revolved([(0, 20), (0, 29.4), (20, 29.4), (20, 20)])
        lip += slice_(a - SHADE_HALF - 5, a - SHADE_HALF - 0.4) & revolved([(X_SEAM, 27.4), (12.4, 27.4), (10.2, 28.4), (8, 30.8), (8, 33), (X_SEAM, 33)])
    n -= Compound(children=[slice_(t - SHADE_HALF - 0.4, t + SHADE_TURN + SHADE_HALF + 0.8) & revolved([(9.9, 26), (9.9, 28.8), (11.0, 28.8), (13.8, 26)]) for t in SHADE_TEETH])     # path of the teeth
    n -= Compound(children=[slice_(t + SHADE_TURN - SHADE_HALF - 0.8, t + SHADE_TURN + SHADE_HALF + 0.8) & revolved([(9.9, 27), (15, 27), (15, 28.8), (9.9, 28.8)]) for t in SHADE_TEETH])
    lip += slice_(42, 66) & revolved([(X_SEAM, 23.4), (12.2, 23.4), (4.5, 31.1), (4.5, 33), (X_SEAM, 33)])       # for the tooth of the arm
    n += lip & inner
    n -= slice_(50, 58.2) & revolved([(12, 24.4), (15, 24.4), (15, 27.7), (12, 27.7)])
    n -= cyl_z(12.6, 20, z - 15) + cyl_x(3.8, -60, -40, 0, z - 11)     # neck, then sleeve entry
    n = soften(n, [e for e in n.edges() if abs(e.center().X - PROFILE[0][0]) < 0.02 and 20 < e.length < 30], (1.8, 1.4, 1.0))
    n -= block(0, 20, -12.8, 12.8, z - 26, z - 17)                    # the horn goes in from the front, above a round hole
    return whole_skin(n, -35, X_SEAM - 0.1, cyl_z(12.8, 0, z))     # the neck comes in from below


# The 32 LEDs are 10 mm apart: the diffuser needs almost as much distance to hide them.
X_DIFF, R_DIFF = 74.4, (41.0, 59.6)
R_RING = (44.5, 52.0)               # LED ring
H_DIFF, T_DIFF = 7.5, 1.6         # dome height, ring thickness
X_LENS = X_DIFF + 1.2             # tip of the lens, almost flush with the centre disc
X_CAMERA = X_LENS - 22            # front face of the camera board: the lens of the B0200 stands 22 mm above it, measured


def lampshade(bare=False):
    """`bare`: without the 3 small ribs against rattle, which carry no load and slow the strength test."""
    front = block(X_SEAM, 90, -90, 90, Z_HEAD - 90, Z_HEAD + 90)
    a = (head_solid() - head_solid(T_HEAD)) & front
    inner = head_solid(T_HEAD / 2)                                   # nothing inside may show through the outer skin
    disc = lambda r, x0, x1: cyl_x(r, x0, x1, 0, Z_HEAD)               # noqa: E731
    a += (disc(40, X_SEAM, X_BULKHEAD) & inner) - disc(17, 0, 30)           # bulkhead: closes the rear shell and holds the servo
    for t in SHADE_TEETH:
        a += slice_(t - SHADE_HALF - 8, t + SHADE_HALF + 8) & revolved([(10.6, 25.4), (12.6, 23.4), (14.1, 23.4), (14.1, 25.4)])      # a knock on the rim pulls here
        a += slice_(t - SHADE_HALF, t + SHADE_HALF) & revolved([(10.2, 25.2), (14.1, 25.2), (14.1, 27.2), (12.45, 27.2), (11.05, 28.6), (10.2, 28.6)])
        if not bare:
            a += slice_(t - 1.5, t + 1.5) & revolved([(10.5, 27), (12.9, 27), (11.3, 28.6), (10.5, 28.6)])         # crushed a little: no rattle
    for y in (-11.4, 11.4):
        a += block(S_FRONT + 0.3, 14.2, y - 1.2, y + 1.2, Z_HEAD - 13, Z_HEAD + 13)
    a -= cyl_z(12.6, 20, 48)                                          # the neck turns right behind
    for y in (-14, 14):                                               # LED and camera wires
        a -= cyl_x(4, 13, 30, y, Z_HEAD + 14)
    a -= slice_(4, 65) & revolved([(16, 23.9), (30, 23.9), (30, 28.8), (16, 28.8)])                          # the arm: 2 mm thick, free on 3 sides
    a -= slice_(4, 65) & revolved([(13, 23.9), (30, 23.9), (30, 24.6), (13, 24.6)])
    a -= slice_(4, 65) & revolved([(13, 28.1), (30, 28.1), (30, 28.8), (13, 28.8)])
    a -= slice_(60, 65) & revolved([(13, 23.9), (30, 23.9), (30, 28.8), (13, 28.8)])
    a += slice_(50.4, 57.8) & revolved([(12.5, 24.8), (14.1, 24.8), (14.1, 27.3), (12.5, 27.3)]) - Pos(12.5, 0, Z_HEAD) * Rot(50.4, 0, 0) * Pos(0, 26, 0) * Rot(0, 0, 50) * Box(1.6, 1.6, 9)
    a += (disc(70, 57, 60) & inner) - disc(53, 0, 80)                  # seat for the light plate
    a -= revolved([(56.9, 50), (58.6, 52.9), (56.9, 54.6)])
    for t in PLATE_TEETH:
        a -= slice_(t + PLATE_TURN - PLATE_HALF - 0.8, t + PLATE_TURN + PLATE_HALF + 0.8) & revolved([(56.5, 50), (61, 50), (61, 55.1), (56.5, 55.1)])     # no further back: the outer skin is there
        a += slice_(t - PLATE_HALF - 4, t - PLATE_HALF - 0.4) & revolved([(56, 53), (57.2, 53), (58.9, 53), (58.9, 56), (56, 56)])      # stop
    a -= slice_(56, 61.2) & revolved([(58.4, 54.6), (61, 54.6), (61, 57.7), (58.4, 57.7)])                   # for the tooth of the arm
    return whole_skin(a, X_SEAM + 0.1, 80)


R_THREAD = (37.4, 38.3)            # root and crest


def thread(x0, x1, play=0.0):
    """Coarse thread with 3 starts, 9 mm per turn, 45° flanks: prints without support, tightens in half a turn and does not slip back.

    `play` widens it on every side, to cut the matching nut.
    """
    points, turn = [], lambda x: 360 * x / 9
    half, slope = 12.5 + turn(play), 35.0                             # degrees: half of a crest, then the flank down to the root
    for k in range(3):
        for a, r in ((-half - slope, 0), (-half, 1), (half, 1), (half + slope, 0)):
            points.append((120 * k + a, R_THREAD[r] + play))
    outline = []
    for (a, ra), (b, rb) in zip(points, points[1:] + [(points[0][0] + 360, points[0][1])]):
        n = max(1, round((b - a) / 4))
        outline += [(ra + (rb - ra) * i / n, math.radians(a + (b - a) * i / n)) for i in range(n)]
    face = make_face(Polyline(*[(q * math.cos(t), q * math.sin(t)) for q, t in outline], close=True))
    core = Solid.extrude_linear_with_rotation(face.face(), (0, 0, 0), (0, 0, x1 - x0), turn(x1 - x0))
    return Pos(x0, 0, Z_HEAD) * Rot(0, 90, 0) * Rot(0, 0, turn(x0)) * core


def light_plate(bare=False):
    """Same colour as the shade: carries the 32-LED ring in front and the 38 × 38 camera behind, and reflects the light.

    `bare`: a plain tube instead of the thread, whose sharp crests make the strength test fail.
    """
    p = cyl_x(58.6, 60.05, 62.4, 0, Z_HEAD) - block(0, 90, -8.4, 8.4, Z_HEAD - 8.4, Z_HEAD + 8.4)            # the lens and its lock ring pass
    p += cyl_x(R_RING[1] + 1.8, 62.3, 64.4, 0, Z_HEAD) - cyl_x(R_RING[1] + 0.3, 0, 90, 0, Z_HEAD)       # centres the ring by its rim
    p += (cyl_x(R_THREAD[0], 62.3, 70.5, 0, Z_HEAD) if bare else thread(62.3, 70.5)) - cyl_x(R_THREAD[0] - 1.8, 0, 90, 0, Z_HEAD)        # the camera cover screws on here
    for y in (-14, 14):                                               # 28 × 28 camera holes
        for z in (-14, 14):
            p += cyl_x(2.6, X_CAMERA, 60.1, y, Z_HEAD + z) + cyl_x(0.9, X_CAMERA - 1.4, X_CAMERA + 0.1, y, Z_HEAD + z)
    x = X_CAMERA
    for q in range(4):                                                # 4 fingers around the camera; they bend sideways, along the layers
        turn = Pos(0, 0, Z_HEAD) * Rot(90 * q, 0, 0)
        f = extrude(make_face(Polyline((62.4, 19.25), (x - 1.25, 19.25), (x - 2.1, 18.4), (x - 2.5, 18.4), (x - 4.7, 19.9), (x - 4.7, 21.05), (62.4, 21.05), close=True)), 5)
        p -= turn * block(50, 63, 18.25, 22.05, -11, 9)
        p += turn * (block(x - 1.5, 62.4, 19.25, 21.05, -12, 8) + Pos(0, 0, 3) * f)
    for t in PLATE_TEETH:
        p += slice_(t - PLATE_HALF, t + PLATE_HALF) & revolved([(60.1, 50.2), (55.6, 50.2), (55.6, 54.7), (56.3, 54.7), (58.4, 52.6), (60.1, 52.6)])
    p -= slice_(30, 66) & revolved([(59, 54.1), (70, 54.1), (70, 54.9), (59, 54.9)])                            # an arm along the edge
    p -= slice_(62, 66) & revolved([(59, 54.1), (70, 54.1), (70, 60), (59, 60)])
    p += slice_(56.4, 60.8) & revolved([(58.7, 55.0), (60.1, 55.0), (60.1, 57.4), (58.7, 57.4)]) - Pos(58.7, 0, Z_HEAD) * Rot(56.4, 0, 0) * Pos(0, 56.2, 0) * Rot(0, 0, 50) * Box(1.6, 1.6, 9)
    return p - block(50, 70, -6, 6, Z_HEAD - 55, Z_HEAD - 45.5)


def revolved(points):
    """Solid of revolution around the optical axis, profile as (x, radius)."""
    return Pos(0, 0, Z_HEAD) * revolve(make_face(Polyline(*points, close=True)), Axis.X)


def shade_liner():
    """Inside of the shade: frames the ring. The diffuser presses it against the shade, no visible screw."""
    x, r = X_DIFF, R_DIFF[1]
    v = revolved([(60.15, 58.75), (62.5, 58.75), (62.5, r + 0.3), (x - 2.5, r + 0.3), (x - 2.5, r - 1.2), (x - 1.1, r - 1.2), (x - 1.1, r + 0.2),
                (x + 1.5, r + 0.2), (82, 79), (79.8, 79), (x - 1, r + 2.2), (64.5, r + 1.9), (62.6, 61.3), (60.15, 59.9)])
    return v & head_solid(T_HEAD + GAP)


def diffuser():
    """Domed, hollow, neon-style ring in translucent plastic. Print it dome up. The camera cover holds it by its inner lip."""
    ri, re = R_DIFF[0] + 0.15, R_DIFF[1]
    m, half, x = (ri + re) / 2, (re - ri) / 2, X_DIFF + 1.4

    def domed(e):
        n = 24
        arc = [(x + (H_DIFF - e) * math.sin(math.pi * k / n), m + (half - e) * math.cos(math.pi * k / n)) for k in range(n + 1)]
        # A spline, because facets would show in the reflections of the glossy ring.
        profile = Spline(*arc) + Polyline(arc[-1], (X_DIFF - 1, arc[-1][1]), (X_DIFF - 1, arc[0][1]), arc[0])
        return Pos(0, 0, Z_HEAD) * revolve(make_face(profile), Axis.X)
    return domed(0) - domed(T_DIFF) + (cyl_x(ri + T_DIFF, X_DIFF - 1, X_DIFF, 0, Z_HEAD) - cyl_x(ri - 1.3, 0, 90, 0, Z_HEAD))


def camera_cover():
    """Centre disc in the shell colour; the lens sits flush with it. Screws onto the light plate and clamps the diffuser, which clamps the liner."""
    x, r = X_DIFF + 1.4, R_DIFF[0]
    c = cyl_x(r - 1.4, 64.6, x - 0.5, 0, Z_HEAD) + cyl_x(r, X_DIFF + 0.1, x, 0, Z_HEAD)
    c -= thread(64, 71.5, play=0.2) + cyl_x(R_THREAD[1] + 0.2, 71.4, X_DIFF + 0.1, 0, Z_HEAD)
    return c - cyl_x(7.7, 0, 90, 0, Z_HEAD)


# --- Purchased components -------------------------------------------------------------------
def load(name):
    return import_brep(HERE / "components" / f"{name}.brep")


def servo():
    return Pos(25.5, 9.125, 0) * load("servo_st3215")


def led_ring():
    """32 × WS2812B, 104 mm outside and 89 to 90 mm inside: the size that most European shops stock."""
    ring = cyl_x(R_RING[1], 62.45, 64.05, 0, Z_HEAD) - cyl_x(R_RING[0], 0, 90, 0, Z_HEAD)
    r = sum(R_RING) / 2
    return Compound(children=[ring, *[Pos(64.9, 0, Z_HEAD) * Rot(k * 11.25, 0, 0) * Pos(0, 0, r) * Box(1.6, 5, 5) for k in range(32)]])


def camera():
    x = X_CAMERA
    c = block(x - 1.6, x, -19, 19, Z_HEAD - 19, Z_HEAD + 19)
    c -= Compound(children=[cyl_x(1.1, x - 2, x + 1, y, Z_HEAD + z) for y in (-14, 14) for z in (-14, 14)])
    c += block(x, x + 4, -11, 11, Z_HEAD - 7.55, Z_HEAD + 7.55) + block(x, x + 13, -6.9, 6.9, Z_HEAD - 6.9, Z_HEAD + 6.9)    # lens holder and its ears
    c += block(x - 8.6, x - 1.6, -6, 10.5, Z_HEAD - 15, Z_HEAD + 0.5)                                                       # heatsink, 7 mm high
    c += block(x - 9.6, x - 1.6, 2.5, 11.5, Z_HEAD + 12, Z_HEAD + 20.5)                                                     # plug on the top edge, 8 mm with its bent wires
    return c + cyl_x(7.75, x + 13, x + 15.5, 0, Z_HEAD) + cyl_x(7, x + 13, X_LENS, 0, Z_HEAD)                                # lock ring, lens


def speaker():
    x, y = SPEAKER
    z = Z_BOTTOM + 3
    lugs = Pos(x, y, z + 1.9) * Rot(0, 0, -45) * Box(68, 8, 0.8)
    for a, b in SPEAKER_LUGS:
        lugs -= cyl_z(2.1, 0, 40, a, b)
    return (cyl_z(25, z, z + 1.6, x, y) + cyl_z(R_SPEAKER, z + 1.5, z + 4.2, x, y) + lugs                 # FRS 5 XTS data sheet
            + Pos(x, y, z + 4.1) * Cone(24.5, 17, 16, align=BOTTOM) + cyl_z(22.5, z + 19, z + 35, x, y))


def dc_jack():
    """5.5 × 2.1 panel jack: threaded front, collar behind the wall. Sizes estimated from photos."""
    j = cyl_x(4, -96.5, -89.9, 0, 30) - cyl_x(2.9, -97, -88, 0, 30) + cyl_x(1.05, -95, -89.9, 0, 30)
    j += cyl_x(5.5, -90, -88.5, 0, 30) + cyl_x(4.7, -88.6, -79.5, 0, 30)
    return j + block(-79.6, -74, -1.5, 1.5, 33, 33.5) + block(-79.6, -74, -1.5, 1.5, 28.9, 29.4)


def button():
    """6 × 6 × 10 mm tactile switch on a 14 × 16 mm piece of perfboard; the stem sticks out by 1 mm."""
    x, y, z = X_BUTTON, Y_BUTTON, Z_BUTTON
    b = block(x, x + 1.6, y - 7, y + 7, z - 8, z + 8) + block(x - 3.5, x + 0.1, y - 3, y + 3, z - 3, z + 3)
    return b + cyl_x(1.75, x - 10, x - 3.4, y, z)


SIDES = (("left", 1), ("right", -1))


def parts():
    """name -> (frame, material, shape). Materials: see blender/scene.py."""
    import fittings
    wrist = Pos(L_UPPER, 0, 0) * Rot(0, 180, 0) * servo()
    horns = sorted((x for x in wrist.solids() if abs(x.center().Y) > 14 and x.volume < 800), key=lambda x: -x.center().Y)
    assert len(horns) == 2
    adapter = load("servo_adapter")
    q = adapter.bounding_box().center()
    adapter = Pos(10.5, -62.5, Z_BOARDS + 1.6) * Rot(180, 0, 90) * Pos(-q.X, -q.Y, -48.68) * adapter
    adapter = Pos(0, 0, Z_BOARDS - adapter.bounding_box().min.Z) * adapter
    adapter = Pos(*ADAPTER, 0) * Rot(0, 0, 180) * Pos(-10.5, 62.5, 0) * adapter       # USB-C and 12 V towards the rear
    board = load("respeaker_flex_board")
    board = Pos(*BOARD, 0) * Rot(0, 0, 180) * Pos(42.55, 57, 0) * Pos(-42.5 - 80.25, -58 + 69.6, Z_BOARDS + 1.6) * board   # USB-C towards the middle
    mics = Plane((X_MICS, 0, Z_MICS), x_dir=(0, -1, 0), z_dir=(-1, 0, 0)).location * Pos(-112.02, 147.65, 0) * load("respeaker_flex_mics")
    ballast = [block(x0, x1, cy - 20, cy + 20, Z_BOTTOM + 3, Z_BOTTOM + 11) for x0, x1, cy in BALLAST]
    r1 = Pos(16, 21.3, -96) * Pos(-16, 0, 0) * load("bearing_6804")
    q = r1.bounding_box().center()
    bearing = lambda x, y, z: Pos(x - q.X, y - q.Y, z - q.Z) * r1        # noqa: E731
    yb = Y_BEARING + RL / 2
    sv = servo()
    return {
        "base_shell": ("base", "shell", base_shell()),
        "bottom_plate": ("base", "dark", bottom_plate()),
        "feet": ("base", "dark", feet()),
        "yaw_cradle": ("base", "dark", yaw_cradle()),
        "column": ("yaw", "shell", column()),
        "column_cap": ("yaw", "shell", Pos(0, 0, SHOULDER[1]) * Rot(0, 90, 0) * heel()),
        "lower_arm": ("shoulder", "accent", lower_arm()),
        "hub_shoulder_right": ("shoulder", "accent", hub(-1)),
        "hub_shoulder_left": ("shoulder", "accent", hub(1)),
        "hub_elbow_right": ("shoulder", "accent", Pos(L_LOWER, 0, 0) * hub(-1)),
        "hub_elbow_left": ("shoulder", "accent", Pos(L_LOWER, 0, 0) * hub(1)),
        "upper_arm": ("elbow", "shell", upper_arm()),
        "heel": ("elbow", "shell", heel()),
        "wrist_cap": ("elbow", "shell", wrist_cap()),
        "neck": ("wrist", "shell", neck()),
        "head_rear": ("roll", "shell", head_rear()),
        "lampshade": ("roll", "shell", lampshade()),
        "light_plate": ("roll", "shell", light_plate()),
        "shade_liner": ("roll", "shell", shade_liner()),
        "diffuser": ("roll", "diffuser", diffuser()),
        "camera_cover": ("roll", "shell", camera_cover()),
        **{f"caps_shoulder_{n}": ("shoulder", "accent", Compound(children=[Pos(x, 0, 0) * cap(Y_CHEEK + T_CHEEK, v, R_FLANGE, T_WIDE) for x in (0, L_LOWER)])) for n, v in SIDES},
        **{f"caps_neck_{n}": ("wrist", "shell", cap(Y_NECK, v)) for n, v in SIDES},
        **{f"caps_upper_arm_{n}": ("elbow", "shell", fittings.disc_cap(f"_{n}")) for n, _ in SIDES},
        # purchased
        "x_servo_yaw": ("base", "servo", Pos(0, 0, Z_THRUST - FACE_LEFT) * Rot(90, 0, 0) * sv),
        "x_servo_shoulder": ("yaw", "servo", Pos(0, 0, SHOULDER[1]) * Rot(0, 90, 0) * sv),
        "x_servo_elbow": ("elbow", "servo", sv),
        "x_servo_wrist": ("elbow", "servo", Compound(children=[x for x in wrist.solids() if x not in horns])),
        "x_servo_wrist_horn_left": ("elbow", "servo", horns[0]),
        "x_servo_wrist_horn_right": ("elbow", "servo", horns[1]),
        "x_servo_roll": ("roll", "servo", Pos(0, 0, Z_HEAD) * Rot(-90, 0, 0) * Rot(0, 0, 180) * Rot(0, 0, 0) * sv),
        "x_thrust_bearing": ("base", "steel", Pos(0, 0, Z_THRUST - 49.67) * load("thrust_bearing_axk4565")),
        "x_bearing_shoulder_left": ("yaw", "steel", bearing(0, yb, SHOULDER[1])),
        "x_bearing_shoulder_right": ("yaw", "steel", bearing(0, -yb, SHOULDER[1])),
        "x_bearing_elbow_left": ("elbow", "steel", bearing(0, yb, 0)),
        "x_bearing_elbow_right": ("elbow", "steel", bearing(0, -yb, 0)),
        "x_raspberry_pi_5": ("base", "pcb", Pos(-57, 29.6, Z_BOARDS) * load("raspberry_pi_5")),
        "x_respeaker_board": ("base", "pcb", board),
        "x_respeaker_mics": ("base", "pcb", mics),
        "x_servo_adapter": ("base", "pcb_blue", adapter),
        "x_buck_5v": ("base", "pcb", block(49.25, 75.75, -21, 31, 10, 24)),
        "x_speaker": ("base", "speaker", speaker()),
        "x_dc_jack": ("base", "dark", dc_jack()),
        "x_dc_jack_nut": ("base", "steel", cyl_x(5.5, -95, -93.02, 0, 30) - cyl_x(4.02, -96, -90, 0, 30)),
        "x_button": ("base", "dark", button()),
        "x_ballast": ("base", "steel", Compound(children=ballast)),
        "x_led_ring": ("roll", "led", led_ring()),
        "x_camera": ("roll", "camera", camera()),
        **fittings.plugs(), **fittings.wires(), **fittings.screws(),
    }


# --- Pose -------------------------------------------------------------------------------------
def frames(yaw=0.0, shoulder=0.0, elbow=0.0, wrist=0.0, roll=0.0):
    """Frame of each joint. Angles in degrees, 0 = rest pose; positive leans forwards."""
    base = Location()
    l = Rot(0, 0, yaw)                                              # noqa: E741
    e = l * Pos(0, 0, SHOULDER[1]) * Rot(0, -A_LOWER + shoulder, 0)
    c = e * Pos(L_LOWER, 0, 0) * Rot(0, A_LOWER - A_UPPER + elbow, 0)
    p = c * Pos(L_UPPER, 0, 0) * Rot(0, A_UPPER + wrist, 0)
    return {"base": base, "yaw": l, "shoulder": e, "elbow": c, "wrist": p, "roll": p * Rot(0, 0, roll)}


def clamp(pose):
    """Bring a pose back within the allowed travel, including when all three axes dive together."""
    p = {a: max(lo, min(hi, pose.get(a, 0.0))) for a, (lo, hi) in LIMITS.items()}
    p["elbow"] = max(MIN_SHOULDER_ELBOW - p["shoulder"], min(p["elbow"], MAX_SHOULDER_ELBOW - p["shoulder"]))
    p["wrist"] = min(p["wrist"], MAX_ELBOW_WRIST - p["elbow"], MAX_DIVE - p["shoulder"] - p["elbow"])
    return p


if __name__ == "__main__":
    print(f"lower arm {L_LOWER:.2f} mm at {A_LOWER:.1f}°, upper arm {L_UPPER:.2f} mm at {A_UPPER:.1f}°")
    only = sys.argv[1:]
    for name, (frame, mat, shape) in parts().items():
        if only and name not in only:
            continue
        b = shape.bounding_box().size
        print(f"{name:22} {frame:8} {len(shape.solids()):4} solid(s) {b.X:6.1f} × {b.Y:6.1f} × {b.Z:6.1f}  {shape.volume / 1000:7.1f} cm³", flush=True)
