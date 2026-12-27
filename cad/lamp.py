"""Dimensioned model of the lamp. Units: mm. The table is z = 0, the lamp looks towards +X.

Each part is drawn in the frame of its joint (see frames()), so a pose never changes the parts.
Joint spacing and shoulder height match the Autonomous lamp (Apache-2.0), so its animations still work.
"""

import math
import sys
from pathlib import Path

from build123d import (Align, Axis, Box, Compound, Cone, Cylinder, Location, Plane, Polyline, Pos, Rot, Sphere, Spline,
                       extrude, fillet, import_brep, make_face, revolve,
                       RectangleRounded)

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
# 6804 bearing: 20 × 32 × 7
RI, RE, RL = 10.0, 16.0, 7.0
Y_BEARING = 17.8                    # where the bearing starts; it ends at 24.8
Y_BODY = 24.8                   # half width of the column and upper arm
Y_CHEEK, T_CHEEK = 25.3, 5.4       # side plates of the lower arm
R_BODY = 20.5                   # half height of the bodies around the bearings

BASE, R_BASE, T_BASE = 186.0, 30.0, 3.0
Z_BOTTOM, Z_DECK = 6.0, 58.7
Z_THRUST, H_THRUST = 49.7, 5.04     # AXK4565 thrust bearing: 45 × 65, 3 mm + two 1 mm washers
R_CUP = 34.6
MICS = (-52.5, -52.5)
SPEAKER = (56.0, -56.0)
Z_BOARDS = 24.4                  # underside of the circuit boards

Z_HEAD_HORN = 44.0          # above the wrist axis
Z_HEAD = Z_HEAD_HORN + FACE # optical axis

# Allowed travel, in degrees around the rest pose. check.py verifies it is collision-free.
LIMITS = {"yaw": (-90, 90), "shoulder": (-22, 50), "elbow": (-92, 45), "wrist": (-40, 65), "roll": (-80, 80)}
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


def servo_pocket(opening):
    """Tunnel the servo slides into, output shaft along Y, body towards +X. opening = "front" (shaft side) or "rear".

    The horns are then fitted from the sides, through the bearing bore.
    """
    x0, x1 = (-60, S_REAR + GAP) if opening == "front" else (-S_FRONT - GAP, 120)
    g0, g1 = (-60, S_REAR + GAP) if opening == "front" else (-9.6, 120)
    return (block(x0, x1, -16.8, 16.8, -S_WIDTH / 2 - GAP, S_WIDTH / 2 + GAP) + block(g0, g1, -19.4, 19.4, -9.8, 9.8)
            + cyl_y(10.6, -Y_BODY - 1, Y_BODY + 1))


def servo_screws(every=False):
    """M2 screws through the sides into the servo's holes. The body is not symmetrical: 29.0 on the left, 32.75 on the right."""
    v = None
    for y, xs in ((1, (29.0, 8.3)), (-1, (32.75, 8.3))):
        for x in xs if every else xs[:1]:             # the 8.3 mm ones sit under the bearings
            for z in (-10.2, 10.2):
                t = cyl_y(1.1, y * 15, y * 40, x, z) + cyl_y(2.2, y * 19.6, y * 40, x, z)
                v = t if v is None else v + t
    return v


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
def base_shell():
    s = prism(BASE, R_BASE, Z_BOTTOM + 3, Z_DECK)
    s = fillet(s.faces().sort_by(Axis.Z)[-1].edges(), 4)
    s -= prism(BASE - 2 * T_BASE, R_BASE - T_BASE, 0, Z_DECK - T_BASE)
    s += cyl_z(R_CUP + 2.4, Z_THRUST - 3, Z_DECK - 1)
    s -= cyl_z(R_CUP, Z_THRUST, Z_DECK + 1)
    s -= cyl_z(22.7, 0, Z_THRUST + 1) + block(15, 36, -10, 10, 40, Z_THRUST - 1.4)  # yaw servo connector
    for x in (-42, 43):                                              # yaw cradle mounts
        for y in (-12, 12):
            s += cyl_z(4.2, Z_THRUST - 3, Z_DECK - 1, x, y)
            s -= cyl_z(2.1, Z_THRUST - 4, Z_THRUST + 3, x, y)
    for x in (-75, 75):                                              # bottom plate screws
        for y in (-75, 75):
            foot = cyl_z(4.5, Z_BOTTOM + 3, 19, x, y) + Pos(x, y, 19) * Cone(4.5, 0.2, 5, align=BOTTOM)
            corner = block(min(x, x * 1.3), max(x, x * 1.3), min(y, y * 1.3), max(y, y * 1.3), Z_BOTTOM + 3, 19)
            s += foot + (corner & prism(BASE - 1, R_BASE - .5, 0, 60))
            s -= cyl_z(2.1, 0, Z_BOTTOM + 10, x, y)
    # Microphones: 4 vents above the capsules, 3 posts for the board
    mx, my = MICS
    for dx, dy in bolt_circle(r=22 * math.sqrt(2)):
        s -= cyl_z(1.25, 40, 70, mx + dx, my + dy)
    for a in (45, 165, 285):
        px, py = mx + 31.25 * math.cos(math.radians(a)), my + 31.25 * math.sin(math.radians(a))
        s += cyl_z(3.0, Z_DECK - T_BASE - 1.6, Z_DECK - 1, px, py)
        s -= cyl_z(1.25, Z_DECK - T_BASE - 2, Z_DECK - 1.2, px, py)
    # Speaker grille, drilled in rings
    hx, hy = SPEAKER
    s -= cyl_z(1.4, 40, 70, hx, hy)
    for r, n in ((5, 6), (10, 12), (15, 18), (20, 24)):
        for x, y in bolt_circle(n, r):
            s -= cyl_z(1.4, 40, 70, hx + x, hy + y)
    for a in (45, 225):                                              # speaker screws
        px, py = hx + 30.0 * math.cos(math.radians(a)), hy + 30.0 * math.sin(math.radians(a))
        s += cyl_z(3.2, Z_DECK - T_BASE - 1.5, Z_DECK - 1, px, py)
        s -= cyl_z(1.25, Z_DECK - T_BASE - 2, Z_DECK - 1.2, px, py)
    # Rear face: 12 V jack, power switch, microphone and camera cut-off
    s -= cyl_x(4.1, -100, -80, 0, 30)
    s -= block(-100, -80, 14, 33.2, 23.5, 36.5)
    s -= cyl_x(3.1, -100, -80, -18, 30)
    for y in range(36, 81, 6):                                       # Raspberry Pi vents
        s -= block(80, 100, y, y + 2.6, 18, 46)
        s -= block(-100, -80, y, y + 2.6, 18, 46)
    return s


def bottom_plate():
    f = prism(BASE - 0.4, R_BASE - 0.2, Z_BOTTOM, Z_BOTTOM + 3)
    for x in (-75, 75):
        for y in (-75, 75):
            f -= cyl_z(1.7, 0, 20, x, y) + cyl_z(3.1, 0, Z_BOTTOM + 1.6, x, y)
    for cy in (-57.5, 57.5):                                          # ballast trays: two layers of 40 × 5 flat steel bar
        rim = block(-67, 67, cy - 22.2, cy + 22.2, Z_BOTTOM + 3, 19) - block(-66, 66, cy - 20.3, cy + 20.3, 0, 30)
        rim -= block(-50, 50, cy - 30, cy + 30, Z_BOTTOM + 3, 30)
        f += rim
    f += block(47.4, 77.6, -22.6, 32.6, Z_BOTTOM + 2, 13) - block(49, 76, -21, 31, Z_BOTTOM + 3, 20)   # tray for the 5 V converter
    f -= block(40, 90, -4, 14, Z_BOTTOM + 3, 20)
    return f


def pi_tray():
    """Rests on the ballast; carries the Raspberry Pi 5 (58 × 49 holes)."""
    p = block(-64, 40, 31, 84, 19.2, 21.2)
    for x in (-57 + 3.5, -57 + 61.5):
        for y in (29.6 + 3.5, 29.6 + 52.5):
            p += cyl_z(3, 19.2, Z_BOARDS, x, y)
            p -= cyl_z(1.05, 19.2, 30, x, y)
    return p - block(-44, -6, 42, 74, 0, 30)


def audio_tray():
    """reSpeaker board and servo adapter."""
    p = block(-82, 27, -84, -34, 19.2, 21.2) & prism(BASE - 8, R_BASE - 4, 0, 60)
    for x in (-42.5 - 31.25, -42.5 + 31.25):
        for y in (-58 - 22.1, -58 + 22.1):
            p += cyl_z(3, 19.2, Z_BOARDS, x, y)
            p -= cyl_z(1.25, 19.2, 30, x, y)
    for x, y in ((-2.5, -80), (23.5, -80), (-2.5, -45), (23.5, -45)):  # adapter: rests on 4 posts
        p += cyl_z(2.6, 19.2, Z_BOARDS, x, y)
    return p - block(-62, -22, -74, -44, 0, 30) - block(-100, -69.5, -100, -69.5, 0, 40)


def yaw_cradle():
    """Hangs under the deck and clamps the yaw servo from below."""
    z = Z_THRUST - FACE_LEFT
    b = block(-S_FRONT - 3.2, S_REAR + 3.2, -S_WIDTH / 2 - 3.2, S_WIDTH / 2 + 3.2, z - 18.6, Z_THRUST - 3.1)
    b += block(-47, 48, -16.6, 16.6, Z_THRUST - 7, Z_THRUST - 3.1)
    b -= block(-S_FRONT - GAP, S_REAR + GAP, -S_WIDTH / 2 - GAP, S_WIDTH / 2 + GAP, z - 16.5, 60)
    b -= cyl_z(11, 0, 60) + block(4, S_REAR - 4, -9.6, 9.6, 0, 60)
    b -= block(S_REAR - 12, S_REAR + 10, -8, 8, 0, Z_THRUST - 9)           # servo cable passage
    # The cable turns with the turntable around the rear side: nothing above z = 29.5 there.
    b -= block(-60, 14, S_WIDTH / 2 + GAP, 30, 29.5, 60) + block(-60, 14, -30, -S_WIDTH / 2 - GAP, 29.5, 60) + block(-60, -S_FRONT - GAP, -30, 30, 29.5, 60)
    for s in (-1, 1):
        b += block(-47, -12, min(s * 10, s * 16.6), max(s * 10, s * 16.6), 23.5, 29.5) + block(-47, -37, min(s * 7.4, s * 16.6), max(s * 7.4, s * 16.6), 23.5, Z_THRUST - 3.1)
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
    c += cyl_z(22.35, Z_THRUST + 0.6, Z_DECK) - cyl_z(19.6, Z_THRUST, Z_THRUST + H_THRUST)
    c -= Pos(0, 0, ze) * (Rot(0, 90, 0) * servo_pocket("front") + bearing_bores())
    for x in (-1, 1):                                                 # crush ribs: they take up the play, so no side screw
        for y in (-13, 13):
            c += block(*sorted((x * (S_WIDTH / 2 - 0.05), x * (S_WIDTH / 2 + 1))), y - 0.5, y + 0.5, ze - S_REAR - 1, ze - 22)
    for x, y in bolt_circle():
        c -= cyl_z(1.7, 40, 70, x, y) + cyl_z(3.1, Z_DECK - 3.4, 70, x, y)
    # Round cable passage: up through the turntable, then out of the rear face along the sleeve.
    c -= block(-15, -8, -5, 5, Z_DECK, 69)                            # the shoulder servo's own wires join in here
    (x0, z0), (x1, z1) = CABLE_EXIT
    c -= cyl_z(4.3, 40, z0, x0) + Pos(x0, 0, z0) * Sphere(4.3)
    c -= Plane((x0, 0, z0), z_dir=(x1 - x0, 0, z1 - z0)).location * Cylinder(R_PASSAGE, 40, align=BOTTOM)
    mouth = [e for e in c.edges() if abs(e.center().X + R_BODY) < 0.01 and abs(e.center().Y) < 1 and e.center().Z < 80
             and abs(e.bounding_box().min.X + R_BODY) < 0.01]
    return soften(c, mouth, (1.2, 0.8, 0.5))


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
T_FLANGE, R_FLANGE, SQUARE = 1.5, 13.5, 21.0
ARM_BODY = (25.0, 87.0)


def lower_arm():
    """Two side plates and a hollow body for the cables. Printed on edge, plates vertical.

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
    b -= cyl_x(4.2, x0 - 5, x1 + 5, 0, Z_TUNNEL)                      # the sleeve runs behind the oval, out of sight
    for a, c in (((32, Z_TUNNEL), (24, 20)), ((80, Z_TUNNEL), (93, 20))):   # mouths cut along the sleeve
        b -= Plane((a[0], 0, a[1]), z_dir=(c[0] - a[0], 0, c[1] - a[1])).location * Cylinder(4.2, 25, align=BOTTOM) + Pos(a[0], 0, a[1]) * Sphere(4.2)
    for x in (0, L_LOWER):
        for s in (-1, 1):
            b -= cyl_y(R_FLANGE + 0.12, s * (y1 - T_FLANGE), s * (y1 + 1), x)
            b -= cyl_y(RI + 0.15, s * (Y_CHEEK - 1), s * (y1 + 1), x)
            p = extrude(RectangleRounded(SQUARE + 0.2, SQUARE + 0.2, 4), 1.7)
            b -= Pos(x, s * (y1 - T_FLANGE), 0) * Rot(90 * s, 0, 0) * p
    return b


def hub(side=1):
    """Fits from outside: flush flange, square section that carries the torque, shaft through the bearing to the horn."""
    y1 = Y_CHEEK + T_CHEEK
    m = cyl_y(R_FLANGE, y1 - T_FLANGE, y1)
    m += Pos(0, y1 - T_FLANGE + 0.01, 0) * Rot(90, 0, 0) * extrude(RectangleRounded(SQUARE, SQUARE, 4), 1.6)
    m += cyl_y(RI - 0.06, (FACE_LEFT if side > 0 else FACE) + 0.05, y1 - 2)
    for x, z in bolt_circle(phase=45):
        m -= cyl_y(1.7, 0, 60, x, z) + cyl_y(3.1, y1 - 3.4, 60, x, z)
    m -= cyl_y(3.2, 0, FACE + 1.2)
    return m if side > 0 else m.mirror(Plane.XZ)


# --- Upper arm (frame: elbow, +X towards the wrist) ----------------------------------------
X_END = L_UPPER - 15.5


def upper_arm():
    """One piece. The elbow servo goes in from the rear (closed by the heel), the wrist servo from the front."""
    b = block(0, X_END, -Y_BODY, Y_BODY, -R_BODY, R_BODY) + cyl_y(R_BODY, -Y_BODY, Y_BODY)
    b = soften(b, [e for e in b.edges() if abs(abs(e.center().Y) - Y_BODY) < 0.01 and e.center().X < X_END - 1])
    b -= servo_pocket("front") + servo_screws() + bearing_bores()
    b -= Pos(L_UPPER, 0, 0) * Rot(0, 180, 0) * (servo_pocket("front") + servo_screws(every=True))
    b -= block(34, 66, -9, 9, -9, 9)                                  # cables run between the servos
    # The sleeve runs under the top skin, resting on the servos: thread it before fitting them.
    (xa, za), (xb, zb), (xc, zc), (xd, zd) = UPPER_SLEEVE
    b -= block(xb, xc, -3.6, 3.6, 12, Z_SLEEVE + 3.4)
    for x0, z0, x1, z1 in ((xb, zb, xa, za), (xc, zc, xd, zd)):       # slanted entry and exit
        d = math.dist((x0, z0), (x1, z1))
        b -= Plane((x0, 0, z0), z_dir=(x1 - x0, 0, z1 - z0)).location * Cylinder(3.6, d + 6, align=BOTTOM)
        b -= Pos(x0, 0, z0) * Sphere(3.6)
    return b


def heel():
    """Closes the opening of the elbow or shoulder servo. Held by 2 bosses, carries no load."""
    t = cyl_y(R_BODY, -19.2, 19.2) & (block(-40, -S_FRONT - 0.6, -16.6, 16.6, -12.45, 12.45) + block(-40, -S_FRONT - 0.6, -19.2, 19.2, -9.6, 9.6))
    return t - bearing_bores() - cyl_y(RE + 0.3, 17.5, 30) - cyl_y(RE + 0.3, -30, -17.5) - block(-16, 0, -13, 13, -9, 9)


# --- Neck and head (frame: wrist, +Z along the neck, +X forwards) ---------------------------
def neck():
    c = block(-12, 12, -FACE - 5, FACE + 5, 0, 28) + cyl_y(12, -FACE - 5, FACE + 5)
    c -= block(-20, 20, -FACE - 0.05, FACE_LEFT + 0.05, -20, 22)
    c += cyl_z(12, 22, Z_HEAD_HORN)
    for x, z in bolt_circle(phase=45):
        c -= cyl_y(1.7, -40, 40, x, z)
        c -= cyl_y(3.0, FACE + 3, 40, x, z) + cyl_y(3.0, -40, -FACE - 3, x, z)
        c -= cyl_z(1.7, 20, 60, x, z) + cyl_z(3.0, 20, Z_HEAD_HORN - 4.5, x, z)
    c -= cyl_y(3.2, -FACE - 1.4, FACE + 1.4) + cyl_z(3.2, Z_HEAD_HORN - 1.2, 60)
    return c


# Rear shell and shade follow a single curve (x, radius): the seam at X_SEAM is only a thin line.
# Keep the radius at 34 mm or less up to x = 26, or the turning head rubs on the neck.
PROFILE = [(-47, 27.0), (0, 30.2), (25, 33.6), (60, 62.6), (85, 81.0)]
SLOPES = [(1, 0.05), (1, 0.55)]     # at the rear and at the rim
X_SEAM, T_HEAD = 14.0, 2.4
PLATE_SCREW_ANGLES = (90, 210, 330)
PLATE_SCREW_RADIUS = 43.0             # between the LED ring and the centre disc, away from the outer skin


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
    for y in (-22.5, 22.5):
        n += (cyl_x(4.2, -10, 14, y, z) + block(-10, 14, min(y, y * 1.25), max(y, y * 1.25), z - 4.2, z + 4.2)) & inner
        n -= cyl_x(2.1, 5, 20, y, z)
    n -= cyl_z(12.8, 20, z - 15) + cyl_x(3.8, -60, -40, 0, z - 11)     # neck, then sleeve entry
    n -= block(0, 20, -12.8, 12.8, 20, z - 17)                        # the horn goes in from the front
    return n


# The 32 LEDs are 10 mm apart: the diffuser needs almost as much distance to hide them.
X_DIFF, R_DIFF = 74.4, (41.0, 59.6)
H_DIFF, T_DIFF = 7.5, 1.6         # dome height, ring thickness
X_CAMERA = 59.1                  # front face of the camera board


def lampshade():
    front = block(X_SEAM, 90, -90, 90, Z_HEAD - 90, Z_HEAD + 90)
    a = (head_solid() - head_solid(T_HEAD)) & front
    inner = head_solid(T_HEAD / 2)                                   # nothing inside may show through the outer skin
    disc = lambda r, x0, x1: cyl_x(r, x0, x1, 0, Z_HEAD)               # noqa: E731
    a += (disc(40, X_SEAM, 16.4) & inner) - disc(17, 0, 30)           # bulkhead: closes the rear shell and holds the servo
    a += disc(27.2, 11.6, 14.1) - disc(25.6, 0, 30)
    for y in (-11.4, 11.4):
        a += block(S_FRONT + 0.3, 14.2, y - 1.2, y + 1.2, Z_HEAD - 14, Z_HEAD + 14)
    a -= cyl_z(12.6, 20, 48)                                          # the neck turns right behind
    for y in (-14, 14):                                               # LED and camera wires
        a -= cyl_x(4, 13, 30, y, Z_HEAD + 14)
    for y in (-22.5, 22.5):
        a -= cyl_x(1.7, 0, 30, y, Z_HEAD)
        a -= cyl_x(4.6, 0, 14, y, Z_HEAD) + block(0, 14, min(y, y * 1.4), max(y, y * 1.4), Z_HEAD - 4.6, Z_HEAD + 4.6)
    a += (disc(70, 57, 60) & inner) - disc(53, 0, 80)                  # seat for the light plate
    for t in PLATE_SCREW_ANGLES:
        y, z = PLATE_SCREW_RADIUS * math.cos(math.radians(t)), Z_HEAD + PLATE_SCREW_RADIUS * math.sin(math.radians(t))
        rib = Pos(0, 0, Z_HEAD) * Rot(t, 0, 0) * block(38, 60, PLATE_SCREW_RADIUS, 64, -1.2, 1.2)
        a += (cyl_x(3.4, 38, 60, y, z) + rib) & inner
        a -= cyl_x(1.05, 49, 70, y, z)
    return a


def light_plate():
    """Printed in white: carries the 32-LED ring in front and the 38 × 38 camera behind, and reflects the light."""
    p = cyl_x(58.6, 60.05, 62.4, 0, Z_HEAD) - block(0, 90, -7.6, 7.6, Z_HEAD - 7.6, Z_HEAD + 7.6)
    p += cyl_x(46.9, 62.3, 64.4, 0, Z_HEAD) - cyl_x(45.3, 0, 90, 0, Z_HEAD)
    p += cyl_x(R_DIFF[0] - 2.1, 62.3, 67, 0, Z_HEAD) - cyl_x(R_DIFF[0] - 3.8, 0, 90, 0, Z_HEAD)
    for y in (-14, 14):                                               # 28 × 28 camera holes
        for z in (-14, 14):
            p += cyl_x(3, X_CAMERA, 60.1, y, Z_HEAD + z)
            p -= cyl_x(1.05, 50, 61.4, y, Z_HEAD + z)
    for t in map(math.radians, PLATE_SCREW_ANGLES):
        p -= cyl_x(1.3, 50, 70, PLATE_SCREW_RADIUS * math.cos(t), Z_HEAD + PLATE_SCREW_RADIUS * math.sin(t))
    return p - block(50, 70, -6, 6, Z_HEAD - 56.5, Z_HEAD - 49)


def revolved(points):
    """Solid of revolution around the optical axis, profile as (x, radius)."""
    return Pos(0, 0, Z_HEAD) * revolve(make_face(Polyline(*points, close=True)), Axis.X)


def shade_liner():
    """Inside of the shade: frames the ring and presses onto the light plate, no visible screw."""
    x, r = X_DIFF, R_DIFF[1]
    v = revolved([(60.15, 58.75), (62.5, 58.75), (62.5, r + 0.3), (x - 1.5, r + 0.3), (x - 1.5, r - 1.2), (x - 0.1, r - 1.2), (x - 0.1, r + 0.2),
                (x + 1.5, r + 0.2), (82, 79), (79.8, 79), (x - 1, r + 2.2), (64.5, r + 1.9), (62.6, 60.2), (60.15, 59.9)])
    return v & head_solid(T_HEAD + GAP)


def diffuser():
    """Domed, hollow, neon-style ring in translucent plastic. Print it dome up."""
    ri, re = R_DIFF[0] + 0.15, R_DIFF[1]
    m, half, x = (ri + re) / 2, (re - ri) / 2, X_DIFF + 1.4

    def domed(e):
        n = 24
        arc = [(x + (H_DIFF - e) * math.sin(math.pi * k / n), m + (half - e) * math.cos(math.pi * k / n)) for k in range(n + 1)]
        # A spline, because facets would show in the reflections of the glossy ring.
        profile = Spline(*arc) + Polyline(arc[-1], (X_DIFF, arc[-1][1]), (X_DIFF, arc[0][1]), arc[0])
        return Pos(0, 0, Z_HEAD) * revolve(make_face(profile), Axis.X)
    return domed(0) - domed(T_DIFF)


def camera_cover():
    """Centre disc in the shell colour; the lens sits flush with it."""
    x, r = X_DIFF + 1.4, R_DIFF[0]
    return revolved([(62.6, r - 2.0), (62.6, r - 0.2), (x - 1.6, r - 0.2), (x - 1.6, r), (x, r), (x, 7.7), (x - 1.6, 7.7), (x - 1.6, r - 2.0)])


# --- Purchased components -------------------------------------------------------------------
def load(name):
    return import_brep(HERE / "components" / f"{name}.brep")


def servo():
    return Pos(25.5, 9.125, 0) * load("servo_st3215")


def camera():
    x = X_CAMERA
    c = block(x - 1.6, x, -19, 19, Z_HEAD - 19, Z_HEAD + 19)
    return c + block(x, x + 4.5, -7, 7, Z_HEAD - 7, Z_HEAD + 7) + cyl_x(7.2, x + 4.5, X_DIFF + 1.2, 0, Z_HEAD)


def speaker():
    x, y = SPEAKER
    z = Z_DECK - T_BASE - 1.5
    h = cyl_z(26.25, z - 3, z, x, y) + Pos(x, y, z - 18) * Cone(13, 24.5, 15.2, align=BOTTOM) + cyl_z(16, z - 31.5, z - 17.5, x, y)
    return h


def parts():
    """name -> (frame, material, shape). Materials: see blender/scene.py."""
    dc = load("dc_jack")
    adapter = load("servo_adapter")
    q = adapter.bounding_box().center()
    adapter = Pos(10.5, -62.5, Z_BOARDS + 1.6) * Rot(180, 0, 90) * Pos(-q.X, -q.Y, -48.68) * adapter
    adapter = Pos(0, 0, Z_BOARDS - adapter.bounding_box().min.Z) * adapter
    board = load("respeaker_flex_board")
    board = Pos(-42.5 - 80.25, -58 + 69.6, Z_BOARDS + 1.6) * board
    mics = Pos(*MICS, Z_DECK - T_BASE - 1.65) * Rot(0, 0, 45) * Rot(0, 0, 0) * Pos(0, 0, -1.6) * Rot(0, 0, 180) * load("respeaker_flex_mics")
    ballast = [block(-65, 65, cy - 20, cy + 20, Z_BOTTOM + 3 + 5 * i, Z_BOTTOM + 8 + 5 * i) for cy in (-57.5, 57.5) for i in (0, 1)]
    feet = [cyl_z(8, 0, Z_BOTTOM, x, y) for x in (-62, 62) for y in (-62, 62)]
    an = load("led_ring_32")
    c = an.bounding_box().center()
    ring = Pos(64.2, 0, Z_HEAD) * Rot(0, 3.04, 0) * Rot(0, 0, -0.78) * Pos(-c.X, -c.Y, -c.Z) * an
    r1 = Pos(16, 21.3, -96) * Pos(-16, 0, 0) * load("bearing_6804")
    q = r1.bounding_box().center()
    bearing = lambda x, y, z: Pos(x - q.X, y - q.Y, z - q.Z) * r1        # noqa: E731
    yb = Y_BEARING + RL / 2
    sv = servo()
    return {
        "base_shell": ("base", "shell", base_shell()),
        "bottom_plate": ("base", "dark", bottom_plate()),
        "pi_tray": ("base", "dark", pi_tray()),
        "audio_tray": ("base", "dark", audio_tray()),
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
        "neck": ("wrist", "shell", neck()),
        "head_rear": ("roll", "shell", head_rear()),
        "lampshade": ("roll", "shell", lampshade()),
        "light_plate": ("roll", "white", light_plate()),
        "shade_liner": ("roll", "shell", shade_liner()),
        "diffuser": ("roll", "diffuser", diffuser()),
        "camera_cover": ("roll", "shell", camera_cover()),
        # purchased
        "x_servo_yaw": ("base", "servo", Pos(0, 0, Z_THRUST - FACE_LEFT) * Rot(90, 0, 0) * sv),
        "x_servo_shoulder": ("yaw", "servo", Pos(0, 0, SHOULDER[1]) * Rot(0, 90, 0) * sv),
        "x_servo_elbow": ("elbow", "servo", sv),
        "x_servo_wrist": ("elbow", "servo", Pos(L_UPPER, 0, 0) * Rot(0, 180, 0) * sv),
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
        "x_buck_5v": ("base", "pcb", block(49.3, 75.6, -20.5, 30.5, 10, 24)),
        "x_speaker": ("base", "speaker", speaker()),
        "x_dc_jack": ("base", "dark", Pos(-BASE / 2 + 93.05, 0, 30 - 24.23) * dc),
        "x_power_switch": ("base", "dark", block(-95, -77, 14.2, 33, 23.7, 36.3)),
        "x_privacy_switch": ("base", "dark", cyl_x(3, -98, -76, -18, 30)),
        "x_ballast": ("base", "steel", Compound(children=ballast)),
        "x_feet": ("base", "rubber", Compound(children=feet)),
        "x_led_ring": ("roll", "led", ring),
        "x_camera": ("roll", "camera", camera()),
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
