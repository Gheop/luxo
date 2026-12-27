"""Plugs, wires and screws: everything that is bought by the metre or by the bag, but still needs room.

Plug sizes: Molex 5264 datasheet for the servos. USB and terminal blocks are envelopes, to be confirmed on delivery.
"""

import math

from build123d import Axis, Circle, Compound, Location, Plane, Pos, Rot, Spline, Vector, sweep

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
    usb += [l.block(36.8, 48.8, -29.2, -20, 24.6, 33), l.block(-38.2, -28.3, -73.8, -63.4, 24.7, 33.7)]   # right-angle USB-C
    p["x_plug_usb"] = ("base", "usb", Compound(children=usb))
    p["x_plug_adapter"] = ("base", "plug", Compound(children=[l.block(1.0, 4.9, y - 4.45, y + 4.45, 34, 38.6) for y in (-59, -47)]))
    p["x_plug_gpio"] = ("base", "rubber", l.block(-51, -40.6, 79.4, 84.6, 35.2, 49))
    p["x_wire_connectors"] = ("base", "connector", Compound(children=[l.block(-68, -49.3, -9.4, 9.4, 9.2, 17.6), l.block(-68, -49.3, -9.4, 9.4, 17.8, 26.2)]))
    p["x_level_shifter"] = ("base", "pcb", l.block(-83.5, -69.5, 36, 60, 9.1, 19))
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
    put("yaw", "base", "wire_servo", bundle([(14, -4.75, 15.7), (13.5, -7.5, 11.4), (11, -16, 10.8), (4.5, -23, 14), (2.2, -28, 28), (2.6, -38, 42), (3.2, -51.5, 46), (2.95, -59, 38.8)], 0.7, 3, 1.6))
    put("led", "roll", "wire_led", [tube([(-41, y, zh - 10), (-41.6, 9 + y, zh - 2), (-37, 18.5, zh + 9 + y), (-25, 20.5, zh + 13 + y), (0, 19, zh + 14 + y), (9, 17.4, zh + 14 + y), (14, 16.4, zh + 14 + y), (26, 15, zh + 13 + y), (42, 16, zh - 5 + y),
                                          (52, 9, zh - 34), (56.5, 3 + y, zh - 44.5), (62.2, y, zh - 49.8)], 0.6) for y in (-1.3, 0, 1.3)])
    put("camera", "roll", "wire_usb", [tube([(-41, 0, zh - 12), (-41.6, -9, zh - 2), (-37, -19, zh + 9), (-25, -20.5, zh + 13), (0, -19.5, zh + 14), (9, -17.6, zh + 14), (14, -16.2, zh + 14), (30, -13, zh + 12), (48, -8, zh + 9), (56.8, -5, zh + 9)], 1.5)])
    # In the base
    hub = (-20, 0, 24)
    put("12v", "base", "wire_power", [
        tube([(-73, 0, 33.3), (-70, 7, 31), (-66, 13.5, 24), (-61, 13, 16), (-60, 10.5, 14)], 0.9),
        tube([(-73, 0, 29.1), (-69.5, -7, 29), (-65.5, -13.5, 26), (-60, -14, 23), (-59, -10.4, 22)], 0.9),
        *bundle([(-56, -11.2, 14), (-50, -17, 15), (-38, -21, 17), (-29.5, -30, 22), (-31.2, -45, 28), (-31.4, -53.5, 31), (-29.4, -57.3, 31)], 0.9, 2),
        *bundle([(-53, -11.2, 14), (-44, -20, 12.5), (-28, -24.5, 11.5), (0, -25, 11.5), (42, -27, 12), (56, -26.5, 16), (62, -22.2, 19)], 0.9, 2)])
    put("5v", "base", "wire_5v", bundle([(62, 32.2, 19), (61, 34.5, 23.5), (48, 30, 26), (30, 24, 27), (-20, 23.5, 32), (-50, 24, 30), (-62, 32, 32), (-63, 60, 44), (-58, 78, 53), (-49, 82, 52), (-48, 82, 49.9)], 0.9, 2))
    put("harness", "base", "wire_servo", bundle([hub, (-28, -2, 18), (-33, -10, 15), (-30, -20, 17), (-18, -26, 28), (-4, -36, 41), (1.8, -41.5, 46), (2.95, -47, 38.8)], 0.7, 3, 1.6))
    put("led_supply", "base", "wire_led", [
        *bundle([hub, (-29, 1, 17), (-34, 10, 14), (-30, 21, 14), (0, 24.5, 14), (36, 25, 15), (43, 30, 21), (56, 34, 24), (62, 32.3, 21)], 0.75, 2),
        tube([hub, (-30, 3, 18), (-40, 18, 17), (-56, 27, 22), (-68, 38, 27), (-74, 43, 24), (-76, 46, 19.7)], 0.55),
        tube([(-76, 53, 19.7), (-73, 62, 28), (-67, 71, 38), (-60, 79, 48), (-52, 82, 54), (-43, 82, 49.7)], 0.55)])
    put("usb", "base", "wire_usb", [
        tube([hub, (-27, 3, 19), (-30, 14, 15), (-20, 22, 16.5), (20, 23.5, 18), (42, 27, 26), (62, 36, 30), (77, 52, 31), (79, 68, 31), (70, 76.5, 30.5), (60, 77, 30.5)], 1.5),
        tube([(48.8, -24.6, 28.8), (60, -25, 31), (74, -14, 33), (82, 6, 33), (82, 36, 32), (72, 57, 30.7), (60, 59, 30.5)], 1.6),
        tube([(-33.2, -63.3, 29.5), (-31.4, -56, 36), (-30.5, -45, 37.5), (-26, -32, 36), (-10, -25, 32), (38, -25, 36), (66, -22, 37), (81, 2, 37), (82, 32, 36.5), (72, 57, 38.4), (60, 59, 38.6)], 1.6)])
    put("audio", "base", "wire_data", [
        *bundle([(62.4, -79.5, 34.4), (60, -83, 38), (30, -85, 39), (-10, -85, 37), (-34, -82, 38), (-52, -80, 36), (-66, -75, 30), (-73, -65.5, 23)], 0.6, 2),
        *bundle([(81.8, 2, 45), (80, -10, 43), (78, -26, 36), (76.5, -40, 30.5), (74.2, -50, 28.4)], 0.35, 8, 0.8),
        *bundle([(-81.2, -16, 30), (-76, -13.5, 34), (-72, -2, 42), (-73, 28, 44), (-70, 60, 47), (-61, 76, 52), (-52, 82, 54), (-44.5, 82, 49.7)], 0.6, 2, 1.3)])
    return w


# --- Screws -----------------------------------------------------------------------------------
# size: radius, core radius, head radius, head height
SIZES = {"M2": (1.0, 0.76, 1.9, 1.5), "M2.5": (1.25, 0.95, 2.3, 1.7), "M3": (1.5, 1.2, 2.85, 1.65), "M3 insert": (1.5, 1.2, 2.85, 1.65)}


def joints():
    """name -> (frame, size, length, clamped part, threaded part, bite needed (mm), [(point under the head, direction)])."""
    zh = l.Z_HEAD
    x, y, z = Vector(1, 0, 0), Vector(0, 1, 0), Vector(0, 0, 1)
    circle45 = l.bolt_circle(phase=45)
    j = {
        "bottom": ("base", "M3 insert", 8, "bottom_plate", "base_shell", 5, [(Vector(a, b, l.Z_FOOT_SCREW), z) for a, b in l.FEET]),
        "cradle": ("base", "M3 insert", 10, "yaw_cradle", "base_shell", 5, [(Vector(a, b, l.Z_THRUST - (8 if a < 0 else 7)), z) for a in (-42, 43) for b in (-12, 12)]),
        "mics": ("base", "M3", 5, "x_respeaker_mics", "base_shell", 3, [(Vector(l.X_MICS - 1.5, b, l.Z_MICS), x) for b in (-31.25, 31.25)]),
        "column": ("yaw", "M3", 8, "column", "horn yaw", 2, [(Vector(a, b, l.Z_DECK - 3.4), -z) for a, b in l.bolt_circle()]),
        "hubs": ("shoulder", "M3", 10, ("hub_shoulder_left", "hub_shoulder_right", "hub_elbow_left", "hub_elbow_right"), "horn", 2,
                 [(Vector(c + a, s * ((l.FACE_LEFT if s > 0 else l.FACE) + l.HUB_GRIP), b), -s * y) for c in (0, l.L_LOWER) for s in (-1, 1) for a, b in circle45]),
        "neck": ("wrist", "M3", 6, "neck", "horn", 2, [(Vector(a, s * ((l.FACE_LEFT if s > 0 else l.FACE) + l.NECK_GRIP), b), -s * y) for s in (-1, 1) for a, b in circle45]),
        "head": ("wrist", "M3", 8, "neck", "horn", 2, [(Vector(a, b, l.Z_HEAD_HORN - 5.5), z) for a, b in circle45]),
        "shade": ("roll", "M3 insert", 10, "lampshade", "head_rear", 5, [(Vector(l.X_BULKHEAD, s * 22.5, zh), -x) for s in (-1, 1)]),
        "light_plate": ("roll", "M2.5", 8, "light_plate", "lampshade", 5, [(Vector(62.4, l.PLATE_SCREW_RADIUS * math.cos(math.radians(t)), zh + l.PLATE_SCREW_RADIUS * math.sin(math.radians(t))), -x) for t in l.PLATE_SCREW_ANGLES]),
        "camera": ("roll", "M2", 4, "x_camera", "light_plate", 2, [(Vector(l.X_CAMERA - 1.6, a, zh + b), x) for a in (-14, 14) for b in (-14, 14)]),
        "wrist_servo": ("elbow", "M2", 8, "upper_arm", "x_servo_wrist", 2.5, [(Vector(l.L_UPPER - a, s * l.M2_SEAT, b), -s * y) for s, a in ((1, 29.0), (-1, 32.75)) for b in (-10.2, 10.2)]),
        "speaker": ("base", "M3", 6, "speaker_ring", "bottom_plate", 2.5, [(Vector(a, b, l.Z_BOTTOM + 7.9), -z) for a, b in l.SPEAKER_SCREWS]),
    }
    return j


def rod(p, d, r, a, b):
    """Cylinder of radius r along d, from a to b mm after p."""
    return Plane(p + d * a, z_dir=d).location * Pos(0, 0, (b - a) / 2) * l.Cylinder(r, b - a)


def screw(size, length, p, d):
    r, _, rh, h = SIZES[size]
    return rod(p, d, r, 0, length) + rod(p, d, rh, -h, 0)


def sides(at):
    """Screws driven from the left and from the right go in at different times: keep them apart."""
    left, right = [q for q in at if q[1].Y < -0.5], [q for q in at if q[1].Y > 0.5]
    return {"_left": left, "_right": right} if left else {"": at}


def screws():
    return {f"x_screws_{n}{side}": (frame, "steel", Compound(children=[screw(size, length, p, d) for p, d in group]))
            for n, (frame, size, length, _, _, _, at) in joints().items() for side, group in sides(at).items()}


def pin_caps(side):
    """Pins that close the 4 screw holes of the upper arm; the centre hole takes an M2 screw to pull them out."""
    pins = []
    for p, d in sides(joints()["wrist_servo"][6])[side]:
        c = rod(p, -d, 2.2, l.Y_BODY - l.M2_SEAT - 2.4, l.Y_BODY - l.M2_SEAT)
        c = c.chamfer(0.4, None, c.edges().group_by(Axis.Y)[0 if d.Y < 0 else -1])
        pins.append(c - rod(p, -d, 0.8, l.Y_BODY - l.M2_SEAT - 2.5, l.Y_BODY - l.M2_SEAT - 0.6))
    return Compound(children=pins)
