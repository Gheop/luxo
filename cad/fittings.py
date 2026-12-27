"""Plugs, wires and screws: everything that is bought by the metre or by the bag, but still needs room.

Plug sizes: Molex 5264 datasheet for the servos. USB and terminal blocks are envelopes, to be confirmed on delivery.
"""

import math

from build123d import Axis, Circle, Compound, Cone, Location, Plane, Pos, Rot, Spline, Vector, sweep

import lamp as l

SERVO = {  # joint -> (frame of the part that holds the servo, location of the servo in it)
    "yaw": ("base", Pos(0, 0, l.Z_THRUST - l.FACE_LEFT) * Rot(90, 0, 0)),
    "shoulder": ("yaw", Pos(0, 0, l.SHOULDER[1]) * Rot(0, 90, 0)),
    "elbow": ("elbow", Location()),
    "wrist": ("elbow", Pos(l.L_UPPER, 0, 0) * Rot(0, 180, 0)),
    "roll": ("roll", Pos(0, 0, l.Z_HEAD) * Rot(-90, 0, 0) * Rot(0, 0, 180))}
# Pi USB-A sockets (y, z), all facing +X at x = 31.1
USB_RESPEAKER, USB_ADAPTER, USB_CAMERA = (59.0, 30.5), (59.0, 38.6), (77.0, 30.5)


def tube(points, r):
    path = Spline(*[Vector(*p) for p in points])
    return sweep(Plane(path @ 0, z_dir=path % 0) * Circle(r), path=path)


def bundle(points, r, n, gap=None):
    """n wires side by side, spread along the horizontal normal of the first segment."""
    d = Vector(*points[1]) - Vector(*points[0])
    side = Vector(-d.Y, d.X, 0) if abs(d.X) + abs(d.Y) > 0.01 else Vector(1, 0, 0)
    side = side.normalized() * (gap or 2 * r + 0.1)
    return [tube([tuple(Vector(*p) + side * (k - (n - 1) / 2)) for p in points], r) for k in range(n)]


def servo_wires(joint, sides, end):
    """Wires of one servo, in its own frame: out of the plug, over the rear cover, then to `end` (a list of points)."""
    out = []
    for s in sides:
        for k in range(3):
            z0, z1 = s * 4.75 + 2.5 * (k - 1), s * 3 + 2 * (k - 1)
            out.append(tube([(14, -15.3, z0), (15.6, -16.4, (z0 + z1) / 2), (16.9, -17.15, z1), (18.6, -18.6, z1), (21, -19.35, z1), (34, -19.3, z1),
                             *[(x, y, z + z1 * f) for x, y, z, f in end]], 0.7))
    return out


def plugs():
    p = {}
    for joint, (frame, loc) in SERVO.items():
        sides = (1,) if joint in ("yaw", "roll") else (-1, 1)          # the last servo of a chain has only one plug
        p[f"x_plug_{joint}"] = (frame, "plug", Compound(children=[loc * l.block(12.05, 15.95, -15.2, -13.5, s * 4.75 - 4.45, s * 4.75 + 4.45) for s in sides]))
    usb = [l.block(31.3, 60, y - 6.2, y + 6.2, z - 3.8, z + 3.8) for y, z in (USB_RESPEAKER, USB_ADAPTER, USB_CAMERA)]
    usb += [l.block(-47.2, -35.4, -40.7 + 9.8, -21.4, 24.6, 33), l.block(27.5, 37.5, -56.6, -46.2, 24.7, 33.7)]   # right-angle USB-C
    p["x_plug_usb"] = ("base", "usb", Compound(children=usb))
    p["x_plug_adapter"] = ("base", "plug", Compound(children=[l.block(-5.6, -1.7, y - 4.45, y + 4.45, 34, 38.6) for y in (-61, -73)]))
    p["x_plug_gpio"] = ("base", "rubber", l.block(-51, -40.6, 79.4, 84.6, 35.2, 49))
    p["x_wire_connectors"] = ("base", "connector", l.block(-68, -49.3, -9.4, 9.4, 9.2, 17.6) + l.block(-68, -49.3, -29, -10.2, 9.2, 17.6))
    p["x_level_shifter"] = ("base", "pcb", l.block(-74, -62, 44, 58, 21.4, 25.5))
    return p


def wires():
    zh = l.Z_HEAD
    w = {}

    def put(name, frame, colour, tubes):
        w[f"x_wire_{name}"] = (frame, colour, Compound(children=tubes))
    # Along the arms: from each servo to the sleeve
    ends = {"yaw": None, "shoulder": [(36.4, -18.6, 0, 1), (36.6, -14, 0, 1), (36.6, -5, 0, .9), (36.4, 0, -9, .25), (34.6, 0, -14.2, .1)],
            "elbow": [(38, -18, 0, .9), (42, -10, 1, .5), (46, -2, 6, .3), (50, 0, 14.5, .2)],
            "wrist": [(38, -18, 0, .9), (42, -10, -1, .5), (45, -2, -6, .3), (48, 0, -14.5, .2)],
            "roll": [(38, -18.6, 0, .9), (41.8, -13, 0, .6), (42, 0, 0, .4), (41, 9.5, 0, .3)]}
    for joint in ("shoulder", "elbow", "wrist", "roll"):
        frame, loc = SERVO[joint]
        put(joint, frame, "wire_servo", [loc * t for t in servo_wires(joint, (1,) if joint == "roll" else (-1, 1), ends[joint])])
    put("yaw", "base", "wire_servo", bundle([(14, -4.75, 15.7), (13.5, -7.5, 11.4), (12, -16, 10.6), (6, -24, 14), (-4, -27, 28), (-5, -36, 41), (-4, -55, 45), (-3.65, -61, 38.7)], 0.7, 3, 1.6))
    put("led", "roll", "wire_led", [tube([(-41, y, zh - 10), (-41.6, 9 + y, zh - 2), (-37, 18.5, zh + 9 + y), (-25, 20.5, zh + 13 + y), (0, 19, zh + 14 + y), (9, 17.4, zh + 14 + y), (14, 16.4, zh + 14 + y), (26, 15, zh + 13 + y), (42, 16, zh - 5 + y),
                                          (54, 9, zh - 38), (57, 1 + y, zh - 50), (62, y, zh - 52.7)], 0.6) for y in (-1.3, 0, 1.3)])
    put("camera", "roll", "wire_usb", [tube([(-41, 0, zh - 12), (-41.6, -9, zh - 2), (-37, -19, zh + 9), (-25, -20.5, zh + 13), (0, -19.5, zh + 14), (9, -17.6, zh + 14), (14, -16.2, zh + 14), (30, -13, zh + 12), (48, -8, zh + 9), (56.8, -5, zh + 9)], 1.5)])
    # In the base
    hub = (-20, 0, 24)
    put("12v", "base", "wire_power", [
        *bundle([(-71.5, 0, 30), (-68, 5, 30), (-66.5, 13, 29), (-70.5, 20, 28.9)], 0.9, 1),
        tube([(-70.5, 28, 28.9), (-66, 27, 27), (-63, 18, 20), (-60, 10, 13.5)], 0.9), tube([(-71.5, -2, 28), (-67, -8, 24), (-70, -20, 18), (-68.5, -20, 13.5)], 0.9),
        *bundle([(-49, -13, 13), (-40, -24, 13), (0, -25, 13), (26, -26, 15), (32, -30.5, 21), (33.5, -37, 23.2), (33.5, -57, 23.2), (31.5, -62, 28), (27.6, -62.6, 31)], 0.9, 2),
        *bundle([(-49, -17, 12), (-38, -28, 11.4), (0, -28.5, 11.4), (44, -28, 13), (58, -26, 17), (62, -21, 19)], 0.9, 2)])
    put("5v", "base", "wire_5v", bundle([(62, 31, 19), (61, 34, 23.5), (48, 30, 26), (30, 24, 27), (-20, 23.5, 32), (-50, 24, 30), (-62, 32, 32), (-63, 60, 44), (-58, 78, 53), (-49, 82, 52), (-48, 82, 49.2)], 0.9, 2))
    put("harness", "base", "wire_servo", bundle([hub, (-28, -2, 18), (-33, -10, 15), (-31, -21, 17), (-22, -27, 26), (-14, -34, 41), (-9, -62, 46), (-3.65, -73, 38.7)], 0.7, 3, 1.6))
    put("led_supply", "base", "wire_led", [
        *bundle([hub, (-29, 1, 17), (-34, 10, 13), (-30, 21, 12), (0, 24.5, 12), (36, 25, 13), (43, 29, 20), (56, 33.5, 23), (62, 31, 21)], 0.75, 2),
        tube([hub, (-30, 3, 18), (-40, 18, 17), (-56, 27, 22), (-66, 37, 26), (-68, 43.8, 24)], 0.55),
        tube([(-68, 58.2, 24), (-67, 68, 32), (-60, 79, 48), (-52, 82, 54), (-43, 82, 49.2)], 0.55)])
    put("usb", "base", "wire_usb", [
        tube([hub, (-27, 3, 19), (-30, 14, 15), (-20, 22, 16.5), (20, 23.5, 18), (42, 27, 26), (62, 36, 30), (77, 52, 31), (79, 68, 31), (70, 76.5, 30.5), (60, 77, 30.5)], 1.5),
        tube([(-35.4, -25.5, 28.8), (-25, -24, 29), (10, -23.5, 29), (40, -24.5, 30), (64, -23, 32), (82, -8, 32), (84, 20, 31), (82, 45, 31), (72, 58, 30.5), (60, 59, 30.5)], 1.6),
        tube([(32.5, -46.2, 29.5), (32.5, -38, 30), (38, -28, 34), (62, -20, 37), (80, -4, 38), (83.5, 22, 38.5), (81, 46, 38.6), (72, 58, 38.6), (60, 59, 38.6)], 1.6)])
    put("audio", "base", "wire_data", [
        *bundle([(-73, -71.5, 33.4), (-72, -68, 41), (-50, -62, 44), (0, -68, 46.5), (24, -66, 47), (33.5, -60, 45.5)], 0.6, 2),
        *bundle([(-22, -38, 33.6), (-22, -36, 40), (-24, -34, 48), (-26, -36, 52)], 0.5, 4, 1.1),
        *bundle([(-75.8, -18, 30), (-70, -21, 31), (-60, -26, 31), (-47.4, -26, 29)], 0.6, 2)])
    return w


# --- Screws -----------------------------------------------------------------------------------
# size: radius, core radius, head radius, head height
SIZES = {"M2": (1.0, 0.76, 1.9, 1.5), "M2.5": (1.25, 0.95, 2.3, 1.7), "M3": (1.5, 1.2, 2.85, 1.65), "M3 insert": (1.5, 1.2, 2.85, 1.65),
         "M3 countersunk": (1.5, 1.2, 3.0, 1.7)}


def joints():
    """name -> (frame, size, length, clamped part, threaded part, bite needed (mm), [(point under the head, direction)])."""
    zh, z0 = l.Z_HEAD, l.Z_THRUST - l.FACE_LEFT
    x, y, z = Vector(1, 0, 0), Vector(0, 1, 0), Vector(0, 0, 1)
    circle45, yc = l.bolt_circle(phase=45), l.Y_CHEEK + l.T_CHEEK
    j = {
        "bottom": ("base", "M3 insert", 8, "bottom_plate", "base_shell", 5, [(Vector(a, b, l.Z_BOTTOM + 1.6), z) for a in (-75, 75) for b in (-75, 75)]),
        "cradle": ("base", "M3 insert", 10, "yaw_cradle", "base_shell", 5, [(Vector(a, b, l.Z_THRUST - (8 if a < 0 else 7)), z) for a in (-42, 43) for b in (-12, 12)]),
        "lids": ("base", "M3 countersunk", 10, ("pi_tray", "audio_tray"), "bottom_plate", 6, [(Vector(a, b, 21.2), -z) for a, b in l.LID_SCREWS]),
        "pi": ("base", "M2.5", 6, "x_raspberry_pi_5", "pi_tray", 4, [(Vector(a, b, l.Z_BOARDS + 1.6), -z) for a in (-53.5, 4.5) for b in (33.1, 82.1)]),
        "respeaker": ("base", "M3", 8, "x_respeaker_board", "audio_tray", 4, [(Vector(a, b, l.Z_BOARDS + 3.1), -z) for a in (-73.8, -11.3) for b in (-80.1, -35.9)]),
        "adapter": ("base", "M2", 8, "x_servo_adapter", "audio_tray", 4, [(Vector(a, b, l.Z_BOARDS + 3.6), -z) for a in (-3.9, 24.1) for b in (-81, -44)]),
        "mics": ("base", "M3", 5, "x_respeaker_mics", "base_shell", 3, [(Vector(*q, l.Z_DECK - l.T_BASE - 3.2), z) for q in ((-82.7, -44.4), (-44.4, -82.7), (-30.4, -30.4))]),
        "column": ("yaw", "M3", 8, "column", "horn yaw", 2, [(Vector(a, b, l.Z_DECK - 3.4), -z) for a, b in l.bolt_circle()]),
        "hubs": ("shoulder", "M3", 10, ("hub_shoulder_left", "hub_shoulder_right", "hub_elbow_left", "hub_elbow_right"), "horn", 2,
                 [(Vector(c + a, s * ((l.FACE_LEFT if s > 0 else l.FACE) + l.HUB_GRIP), b), -s * y) for c in (0, l.L_LOWER) for s in (-1, 1) for a, b in circle45]),
        "neck": ("wrist", "M3", 6, "neck", "horn", 2, [(Vector(a, s * ((l.FACE_LEFT if s > 0 else l.FACE) + l.NECK_GRIP), b), -s * y) for s in (-1, 1) for a, b in circle45]),
        "head": ("wrist", "M3", 8, "neck", "horn", 2, [(Vector(a, b, l.Z_HEAD_HORN - 5.5), z) for a, b in circle45]),
        "shade": ("roll", "M3 insert", 10, "lampshade", "head_rear", 5, [(Vector(16.4, s * 22.5, zh), -x) for s in (-1, 1)]),
        "light_plate": ("roll", "M2.5", 8, "light_plate", "lampshade", 5, [(Vector(62.4, l.PLATE_SCREW_RADIUS * math.cos(math.radians(t)), zh + l.PLATE_SCREW_RADIUS * math.sin(math.radians(t))), -x) for t in l.PLATE_SCREW_ANGLES]),
        "camera": ("roll", "M2", 4, "x_camera", "light_plate", 2, [(Vector(l.X_CAMERA - 1.6, a, zh + b), x) for a in (-14, 14) for b in (-14, 14)]),
        "wrist_servo": ("elbow", "M2", 8, "upper_arm", "x_servo_wrist", 2.5, [(Vector(l.L_UPPER - a, s * l.M2_SEAT, b), -s * y) for s, a in ((1, 29.0), (-1, 32.75)) for b in (-10.2, 10.2)]),
        "speaker": ("base", "M3", 5, "x_speaker", "base_shell", 3, [(Vector(l.SPEAKER[0] + 30 * math.cos(t), l.SPEAKER[1] + 30 * math.sin(t), l.Z_DECK - l.T_BASE - 3.0), z) for t in (math.pi / 4, 5 * math.pi / 4)]),
    }
    assert z0
    return j


def rod(p, d, r, a, b):
    """Cylinder of radius r along d, from a to b mm after p."""
    return Plane(p + d * a, z_dir=d).location * Pos(0, 0, (b - a) / 2) * l.Cylinder(r, b - a)


def screw(size, length, p, d):
    r, _, rh, h = SIZES[size]
    if size == "M3 countersunk":
        return rod(p, d, r, 0.5, length) + Plane(p, z_dir=d).location * Pos(0, 0, h / 2) * Cone(rh, r, h)
    return rod(p, d, r, 0, length) + rod(p, d, rh, -h, 0)


def screws():
    return {f"x_screws_{n}": (frame, "steel", Compound(children=[screw(size, length, p, d) for p, d in at]))
            for n, (frame, size, length, _, _, _, at) in joints().items()}


def pin_caps():
    """Pins that close the 4 screw holes of the upper arm; the centre hole takes an M2 screw to pull them out."""
    pins = []
    for p, d in joints()["wrist_servo"][6]:
        c = rod(p, -d, 2.2, l.Y_BODY - l.M2_SEAT - 2.4, l.Y_BODY - l.M2_SEAT)
        c = c.chamfer(0.4, None, c.edges().group_by(Axis.Y)[0 if d.Y < 0 else -1])
        pins.append(c - rod(p, -d, 0.8, l.Y_BODY - l.M2_SEAT - 2.5, l.Y_BODY - l.M2_SEAT - 0.6))
    return Compound(children=pins)
