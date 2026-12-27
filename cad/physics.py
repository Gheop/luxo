"""Servo torque and stability, computed on the real geometry."""

import json

from build123d import CenterOf, Vector, import_brep

import lamp

G = 9.81
CACHE = lamp.HERE / ".cache"
INDEX = json.loads((CACHE / "index.json").read_text())
# Component masses in grams; the last 8 are estimates, to be weighed on delivery.
PURCHASED = {"x_servo_yaw": 55, "x_servo_shoulder": 55, "x_servo_elbow": 55, "x_servo_wrist": 55, "x_servo_roll": 55,
             "x_raspberry_pi_5": 46, "x_respeaker_board": 25, "x_respeaker_mics": 8, "x_servo_adapter": 15,
             "x_buck_5v": 8, "x_speaker": 125, "x_led_ring": 20, "x_camera": 20}
DENSITY = 1.27 * 0.75    # PETG, solid walls and 25 % infill: estimate
HARDWARE = 1.08          # screws, inserts and wires, spread evenly
ORDER = ["base", "yaw", "shoulder", "elbow", "wrist", "roll"]


def masses():
    m = []
    for n, d in INDEX.items():
        f = import_brep(CACHE / f"{n}.brep")
        c = f.center(CenterOf.MASS) if len(f.solids()) < 5 else f.bounding_box().center()
        g = PURCHASED.get(n) or d["volume_cm3"] * (7.85 if d["material"] == "steel" else DENSITY)
        m.append((n, d["frame"], g * HARDWARE, Vector(c)))
    return m


M = masses()


def state(pose):
    frames = lamp.frames(**pose)
    pts = [(r, g, (frames[r] * lamp.Pos(*c)).position) for _, r, g, c in M]
    total = sum(g for _, g, _ in pts)
    cog = sum((p * g for _, g, p in pts), Vector()) / total
    torque = {}
    for axis in ("shoulder", "elbow", "wrist"):
        o = frames[axis].position
        torque[axis] = sum(g * G * (p.X - o.X) for q, g, p in pts if ORDER.index(q) >= ORDER.index(axis)) / 1e6  # N·m
    return torque, cog, total


if __name__ == "__main__":
    g = json.loads((lamp.HERE.parent / "animations" / "gestures.json").read_text())
    poses = {"rest": {}}
    for n, d in g["gestures"].items():
        for i, im in enumerate(d["frames"][::3]):
            poses[f"{n} {i * 3}"] = lamp.clamp({a: 1.5 * x for a, x in zip(g["axes"], im)})
    limits = {f"limits {s}/{e}/{w}": lamp.clamp({"shoulder": s, "elbow": e, "wrist": w})
              for s in lamp.LIMITS["shoulder"] for e in lamp.LIMITS["elbow"] for w in lamp.LIMITS["wrist"]}
    calc = {n: state(p) for n, p in (poses | limits).items()}
    for r in ORDER:
        print(f"  {r:9}{sum(m[2] for m in M if m[1] == r):7.0f} g")
    rest = calc["rest"]
    print(f"  total    {rest[2]:7.0f} g; centre of gravity at rest x = {rest[1].X:.0f}, z = {rest[1].Z:.0f} mm")
    for name, chosen in (("gestures", poses), ("limits", limits)):
        for a in ("shoulder", "elbow", "wrist"):
            n = max(chosen, key=lambda n: abs(calc[n][0][a]))
            print(f"  {name} {a:9} worst {calc[n][0][a] / .0981:+5.1f} kg·cm ({n}), at rest {rest[0][a] / .0981:+5.1f}")
        x = [calc[n][1].X for n in chosen]
        print(f"  {name}: centre of gravity from {min(x):+.0f} to {max(x):+.0f} mm, the feet are at ±62")
