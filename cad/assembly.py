"""Assembly sequence: which part goes in when, and along which path. Checks every path, then writes assembly.json.

    uv run --with python-fcl --with trimesh python assembly.py

Each move is tested every 2 mm against all the parts already in place, up to 0.5 mm before the end:
parts are meant to touch there, and check.py measures the overlap of the finished lamp. The simulator replays the same moves.
"""

import json
import math
import sys

import numpy as np

import lamp as l

STEP, SEAT, SHRINK = 2.0, 0.5, 0.3                       # mm; parts are shrunk a little so that snug fits do not count
FRAMES = l.frames()
PLATE, ARM, HEAD = "bottom plate", "upper arm", "head"


def world(frame, v):
    return np.array(tuple((FRAMES[frame] * l.Pos(*v)).position)) - np.array(tuple(FRAMES[frame].position))


# Sub-assemblies are built next to the lamp, then brought in as one piece.
BENCH = {None: np.zeros(3), PLATE: np.array([0, 0, -130.0]), ARM: world("shoulder", (130, 0, 0))}
BENCH[HEAD] = BENCH[ARM] + np.array([0, 0, 110.0])


class Sequence:
    def __init__(self):
        self.steps, self.place = [], {}

    def step(self, title, note=""):
        self.steps.append({"title": title, "note": note, "moves": []})

    def add(self, parts, frame, *path, bench=None, screw=None, twist=None):
        """Bring new parts in; path = offsets from their place, in the axes of `frame`. No path: they just appear.

        screw = (point, mm per turn, mm of thread): the part turns around the last stretch of its path, through `point`.
        twist = (point, degrees): a bayonet. The part goes straight in, turned by this angle, then turns back in place.
        """
        parts = parts.split() if isinstance(parts, str) else parts
        base = BENCH[bench]
        points = [base + world(frame, v) for v in path] + [base]
        self.steps[-1]["moves"].append({"parts": parts, "path": [p.round(2).tolist() for p in points], "new": True})
        if screw:
            point, lead, length = screw
            self.steps[-1]["moves"][-1]["screw"] = {"point": (world(frame, point) + np.array(tuple(FRAMES[frame].position))).round(2).tolist(), "lead": lead, "length": length}
        if twist:
            self.steps[-1]["moves"][-1]["screw"] = {"point": (world(frame, twist[0]) + np.array(tuple(FRAMES[frame].position))).round(2).tolist(), "twist": twist[1]}
        for p in parts:
            assert p not in self.place, p
            self.place[p] = bench

    def dock(self, bench, to, frame, *path):
        parts = [p for p, b in self.place.items() if b == bench]
        points = [BENCH[bench]] + [BENCH[to] + world(frame, v) for v in path] + [BENCH[to]]
        self.steps[-1]["moves"].append({"parts": parts, "path": [p.round(2).tolist() for p in points], "new": False})
        for p in parts:
            self.place[p] = to


def sequence():
    s = Sequence()
    s.step("Base shell", "Work upside down. Press the 4 brass inserts in first. The microphone bar slides up between its rails until it clicks.")
    s.add("base_shell", "base")
    s.add("x_respeaker_mics", "base", (0, 0, -80))
    s.add("x_button", "base", (30, 0, -80), (30, 0, 0))
    s.add("x_dc_jack", "base", (30, 0, -80), (30, 0, 0))
    s.add("x_dc_jack_nut", "base", (-40, 0, 0))
    s.step("Base servo", "Plug its cable in before closing: the plug faces down.")
    s.add("yaw_cradle", "base", (0, 0, -140), bench=PLATE)
    s.add("x_servo_yaw", "base", (0, 0, 60), bench=PLATE)
    s.add("x_plug_yaw", "base", (0, 0, -20), bench=PLATE)
    s.dock(PLATE, None, "base")
    s.add("x_screws_cradle", "base", (0, 0, -90))
    s.step("Column", "The 4 screws go down through the empty servo pocket.")
    s.add("x_thrust_bearing", "base", (0, 0, 70))
    s.add("column", "yaw", (0, 0, 90))
    s.add("x_screws_column", "yaw", (0, 0, 120))
    s.step("Cables", "Pull the sleeve up through the column. Bare wires only: solder the plugs afterwards, they do not fit through.")
    s.add("sleeve", "base")
    s.step("Shoulder servo", "Plugs in first, wires flat over the back, then lower it from the top.")
    s.add("x_servo_shoulder x_plug_shoulder x_wire_shoulder", "yaw", (0, 0, 90))
    s.add("column_cap", "yaw", (0, 0, 50))
    s.add("x_bearing_shoulder_left", "yaw", (0, 50, 0))
    s.add("x_bearing_shoulder_right", "yaw", (0, -50, 0))
    s.step("Lower arm", "Thread the sleeve through the arm, slide the arm over the bearings, then fit the hubs from outside.")
    s.add("lower_arm", "shoulder", (110, 0, 0))
    s.add("hub_shoulder_left", "shoulder", (0, 50, 0))
    s.add("hub_shoulder_right", "shoulder", (0, -50, 0))
    s.step("Upper arm", "On the table: sleeve first, then the two servos, one from each end.")
    s.add("upper_arm", "elbow", bench=ARM)
    s.add("x_servo_elbow x_plug_elbow x_wire_elbow", "elbow", (-100, 0, 0), bench=ARM)
    s.add("heel", "elbow", (-60, 0, 0), bench=ARM)
    s.add("x_servo_wrist x_plug_wrist x_wire_wrist", "elbow", (100, 0, 0), bench=ARM)
    s.add("x_screws_wrist_servo_left", "elbow", (0, 40, 0), bench=ARM)
    s.add("x_screws_wrist_servo_right", "elbow", (0, -40, 0), bench=ARM)
    s.add("wrist_cap", "elbow", (60, 0, 0), bench=ARM)
    s.add("x_servo_wrist_horn_left", "elbow", (0, 40, 0), bench=ARM)
    s.add("x_servo_wrist_horn_right", "elbow", (0, -40, 0), bench=ARM)
    s.add("x_bearing_elbow_left", "elbow", (0, 50, 0), bench=ARM)
    s.add("x_bearing_elbow_right", "elbow", (0, -50, 0), bench=ARM)
    s.step("Neck and head servo", "Slide the servo into the rear shell from the front, with its driven horn down: that one turns the head. Then push the neck in from below and screw it to the servo.")
    s.add("head_rear", "roll", bench=HEAD)
    s.add("x_servo_roll x_plug_roll x_wire_roll", "roll", (100, 0, 0), bench=HEAD)
    s.add("neck", "wrist", (0, 0, -60), bench=HEAD)
    s.add("x_screws_head", "wrist", (0, 0, -100), bench=HEAD)
    s.add("x_wire_led x_wire_camera", "roll", bench=HEAD)
    s.step("Shade", "Push it in, turned by 28°, then turn it clockwise until it clicks.")
    s.add("lampshade", "roll", (110, 0, 0), bench=HEAD, twist=((0, 0, l.Z_HEAD), l.SHADE_TURN))
    s.step("Light and camera", "Tape the ring to the plate, click the camera in behind it and connect both. The plate goes in turned by 16° and clicks clockwise, like the shade. The centre disc screws on by hand and holds the diffuser.")
    s.add("light_plate x_led_ring x_camera", "roll", (110, 0, 0), bench=HEAD, twist=((0, 0, l.Z_HEAD), l.PLATE_TURN))
    s.add("shade_liner", "roll", (80, 0, 0), bench=HEAD)
    s.add("diffuser", "roll", (70, 0, 0), bench=HEAD)
    s.add("camera_cover", "roll", (60, 0, 0), bench=HEAD, screw=((0, 0, l.Z_HEAD), 9, 6.5))
    s.step("Head on the upper arm", "The neck drops over the wrist servo; 4 screws on each side.")
    s.dock(HEAD, ARM, "wrist")
    s.add("x_screws_neck_left", "wrist", (0, 40, 0), bench=ARM)
    s.add("x_screws_neck_right", "wrist", (0, -40, 0), bench=ARM)
    s.step("Upper arm on the lower arm", "Same as the shoulder: slide in, then hubs and screws from outside.")
    s.dock(ARM, None, "shoulder")
    s.add("hub_elbow_left", "shoulder", (0, 50, 0))
    s.add("hub_elbow_right", "shoulder", (0, -50, 0))
    s.add("x_screws_hubs_left", "shoulder", (0, 50, 0))
    s.add("x_screws_hubs_right", "shoulder", (0, -50, 0))
    s.step("Caps", "Press them in by hand. A small screwdriver in the notch takes them out again.")
    for n, v in l.SIDES:
        s.add(f"caps_shoulder_{n}", "shoulder", (0, v * 40, 0))
        s.add(f"caps_neck_{n}", "wrist", (0, v * 40, 0))
        s.add(f"caps_upper_arm_{n}", "elbow", (0, v * 40, 0))
    s.step("Ballast", "Slide the steel bars into the bottom plate until the tongue clicks.")
    s.add("bottom_plate", "base", bench=PLATE)
    s.add("x_ballast", "base", (150, 0, 0), bench=PLATE)
    s.step("Speaker", "Facing down, with the hole of a lug over the pin. Push it in until the 4 clips click.")
    s.add("x_speaker", "base", (0, 0, 70), bench=PLATE)
    s.step("Boards", "No screws: push each board down over its pins until the hooks click.")
    s.add("x_raspberry_pi_5", "base", (0, 0, 60), bench=PLATE)
    s.add("x_servo_adapter", "base", (0, 0, 60), bench=PLATE)
    s.add("x_respeaker_board", "base", (0, 0, 60), bench=PLATE)
    s.add("x_buck_5v x_wire_connectors x_level_shifter", "base", (0, 0, 60), bench=PLATE)
    s.step("Wiring", "Set the converter to 5.1 V before you connect it. Leave 10 cm of slack so that the plate can lie next to the shell.")
    s.add("x_plug_usb", "base", (30, 0, 20), bench=PLATE)
    s.add("x_plug_adapter x_plug_gpio", "base", (0, 0, 40), bench=PLATE)
    for w in ("12v", "5v", "harness", "led_supply", "usb", "audio", "yaw"):
        s.add(f"x_wire_{w}", "base", bench=PLATE)
    s.step("Close the base", "No screws: press the bottom plate until its 8 clips click, then push the feet in. They lock the clips.")
    s.dock(PLATE, None, "base")
    s.add("feet", "base", (0, 0, -40))
    return s


# Contacts that are the point of the move
MEANT = [("x_ballast", "bottom_plate"),       # pushes the tongue up
         ("x_plug_usb", "x_raspberry_pi_5"), ("x_plug_usb", "x_servo_adapter"), ("x_plug_usb", "x_respeaker_board"), ("x_plug_", "x_servo_"), ("x_plug_gpio", "x_raspberry_pi_5")]


BAYONETS = [("lampshade", "head_rear"), ("light_plate", "lampshade")]      # their springy arm rubs while they turn: hold.py and check.py cover them
# mm before the end where a board pushes the hooks aside: its thickness plus the head of the hook
CLIPPED = {"x_raspberry_pi_5": 3.5, "x_servo_adapter": 3.5, "x_respeaker_board": 3.5, "x_buck_5v": 17, "feet": 18, "x_speaker": 8}


def soft(n):
    return n == "sleeve" or n.startswith("x_wire_") and n != "x_wire_connectors"


def meant(a, b):
    if any(a.startswith(p) and b.startswith(q) or b.startswith(p) and a.startswith(q) for p, q in MEANT):
        return True
    return a.startswith("x_screws") or b.startswith("x_screws")


def check(s):
    import fcl
    import trimesh

    from sweep import bvh, tf
    index = json.loads((l.HERE / ".cache" / "index.json").read_text())
    missing = set(index) - set(s.place)
    assert not missing, f"never assembled: {sorted(missing)}"
    full, thin = {}, {}
    for n in s.place:
        if soft(n):
            continue
        m = trimesh.load(l.HERE / "blender" / "meshes" / f"{n}.stl")
        m.merge_vertices()
        full[n] = bvh(m)
        t = m.copy()
        t.vertices = t.vertices - t.vertex_normals * SHRINK
        thin[n] = bvh(t)
    base = {n: tf(FRAMES[index[n]["frame"]]) for n in full}

    def put(mesh, n, offset, turn=None):
        rot, pos = base[n].getRotation(), base[n].getTranslation()
        if turn is not None:                                  # screwed on: turned around an axis through `point`
            matrix, point = turn
            rot, pos = matrix @ rot, matrix @ (pos - point) + point
        return fcl.CollisionObject(mesh, fcl.Transform(rot, pos + offset))

    def turned(mv, offset, end, along, angle_left=None):
        """Rotation of a part that is screwed on, at this point of its path."""
        if "screw" not in mv:
            return None
        k = mv["screw"]
        if "twist" in k:
            return trimesh.transformations.rotation_matrix(math.radians(k["twist"] if angle_left is None else angle_left), -along)[:3, :3], np.array(k["point"])
        angle = math.radians(360 * min(np.linalg.norm(offset - end), k["length"]) / k["lead"])
        return trimesh.transformations.rotation_matrix(-angle, along)[:3, :3], np.array(k["point"])
    at, bad, moves = {}, 0, 0
    for st in s.steps:
        for mv in st["moves"]:
            moving = [n for n in mv["parts"] if not soft(n)]
            fixed = {n: put(full[n], n, o) for n, o in at.items() if n not in moving}
            points, hits = [np.array(p) for p in mv["path"]], {}
            total = sum(np.linalg.norm(b - a) for a, b in zip(points, points[1:]))
            done = 0.0
            for a, b in zip(points, points[1:]):
                k = max(1, int(np.linalg.norm(b - a) / STEP))
                for i in range(k + 1):
                    offset = a + (b - a) * i / k
                    if np.linalg.norm(offset - points[-1]) < SEAT:
                        offset = points[-1] + (a - b) / np.linalg.norm(b - a) * SEAT
                    for n in moving:
                        o = put(thin[n], n, offset, turned(mv, offset, points[-1], (b - a) / np.linalg.norm(b - a)))
                        for f, fo in fixed.items():
                            if (n, f) == ("bottom_plate", "base_shell") and np.linalg.norm(offset - points[-1]) < 19:      # its clips bend
                                continue
                            if (n, f) == ("x_respeaker_mics", "base_shell") and np.linalg.norm(offset - points[-1]) < 16:
                                continue
                            if (n, f) in BAYONETS and np.linalg.norm(offset - points[-1]) < 2:      # the arm that locks it bends
                                continue
                            if f == "bottom_plate" and np.linalg.norm(offset - points[-1]) < CLIPPED.get(n, 0):
                                continue
                            if not meant(n, f) and fcl.collide(o, fo, fcl.CollisionRequest(), fcl.CollisionResult()):
                                hits.setdefault((n, f), []).append(round(total - done - np.linalg.norm(b - a) * i / k))
                done += np.linalg.norm(b - a)
            if "twist" in mv.get("screw", {}):                             # turns back in place
                for left in np.arange(mv["screw"]["twist"], -0.1, -2):
                    for n in moving:
                        o = put(thin[n], n, points[-1], turned(mv, points[-1], points[-1], (points[-1] - points[-2]) / np.linalg.norm(points[-1] - points[-2]), left))
                        for f, fo in fixed.items():
                            if (n, f) not in BAYONETS and not meant(n, f) and fcl.collide(o, fo, fcl.CollisionRequest(), fcl.CollisionResult()):
                                hits.setdefault((n, f), []).append(0)
            moves += 1
            for (n, f), d in hits.items():
                bad += 1
                print(f"{st['title']}: {n} hits {f}, {max(d)} to {min(d)} mm before the end")
            at |= {n: points[-1] for n in moving}
    print(f"{len(s.steps)} steps, {moves} moves, {bad} collisions")
    return bad


if __name__ == "__main__":
    s = sequence()
    bad = check(s)
    (l.HERE / "assembly.json").write_text(json.dumps({"unit": "mm", "steps": s.steps}, separators=(",", ":")))
    sys.exit(int(bool(bad)))
