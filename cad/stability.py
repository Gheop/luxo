"""Does the lamp stay on its feet while it moves? Replays every gesture through the motion filter of the simulator.

    uv run --with numpy python stability.py

Prints how close the ground reaction comes to the edge between the feet: 0 mm means that the lamp starts to tip.
"""

import json

import numpy as np

import lamp as l
from physics import M

G, DT = 9810.0, 0.0025                            # mm/s², s
W = np.array([13.0, 13.0, 13.0, 18.0, 20.0])      # stiffness of the filter, axis by axis: the head is light, it may be quicker
V_MAX = np.array([120.0, 120.0, 120.0, 180.0, 220.0])      # °/s
V_POSE, A_POSE = 90.0, 300.0                      # °/s and °/s², when going from one pose to another
EDGE = np.array([max(x for x, _ in l.FEET), max(y for _, y in l.FEET)], float)


def turn(axis, a):
    a = np.radians(a)
    c, s, o, i = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a)
    rows = [[c, -s, o], [s, c, o], [o, o, i]] if axis == "z" else [[c, o, s], [o, i, o], [-s, o, c]]
    return np.moveaxis(np.array(rows), -1, 0)


def positions(q, ballast):
    """Position of every part over time; q = angles (time, 5)."""
    r = {"base": turn("z", q[:, 0] * 0), "yaw": turn("z", q[:, 0])}
    o = {"base": np.zeros((len(q), 3)), "yaw": np.zeros((len(q), 3))}
    o["shoulder"] = o["yaw"] + r["yaw"] @ np.array([0, 0, l.SHOULDER[1]])
    r["shoulder"] = r["yaw"] @ turn("y", q[:, 1] - l.A_LOWER)
    o["elbow"] = o["shoulder"] + r["shoulder"] @ np.array([l.L_LOWER, 0, 0])
    r["elbow"] = r["shoulder"] @ turn("y", q[:, 2] + l.A_LOWER - l.A_UPPER)
    o["wrist"] = o["elbow"] + r["elbow"] @ np.array([l.L_UPPER, 0, 0])
    r["wrist"] = r["elbow"] @ turn("y", q[:, 3] + l.A_UPPER)
    o["roll"], r["roll"] = o["wrist"], r["wrist"] @ turn("z", q[:, 4])
    p = np.stack([o[f] + r[f] @ np.array([c.X, c.Y, c.Z]) for _, f, _, c in M], 1)
    m = np.array([ballast if n == "x_ballast" else g for n, _, g, _ in M])
    return p, m


def margin(q, ballast):
    p, m = positions(q, ballast)
    a = np.gradient(np.gradient(p, DT, axis=0), DT, axis=0)[4:-4]
    p = p[4:-4]
    lift = (m * (G + a[..., 2])).sum(1)
    zmp = np.stack([((m * (G + a[..., 2]) * p[..., k]).sum(1) - (m * a[..., k] * p[..., 2]).sum(1)) / lift for k in (0, 1)], 1)
    return (EDGE - np.abs(zmp)).min()


def topples(q, ballast):
    """Share of the energy needed to topple the lamp, if every servo stopped dead at the worst moment. 1 = it falls."""
    p, m = positions(q, ballast)
    v = np.gradient(p, DT, axis=0)
    cog, worst = (m[:, None] * p).sum(1) / m.sum(), 0
    for k in (0, 1):
        for side in (-1, 1):
            d = p[..., k] - side * EDGE[k]                             # from the edge, outwards positive when × side
            spin = (m * (p[..., 2] * v[..., k] - d * v[..., 2])).sum(1) * side
            inertia = (m * (d**2 + p[..., 2] ** 2)).sum(1)
            arm = cog[:, k] - side * EDGE[k]
            lift = np.hypot(arm, cog[:, 2]) - cog[:, 2]
            worst = max(worst, (np.maximum(spin, 0) ** 2 / (2 * inertia) / (m.sum() * G * lift)).max())
    return worst


def eased(goal):
    """Same gradual start and stop between two poses as the simulator. Gestures do not go through it."""
    pos, vel, out = goal[0].copy(), np.zeros(5), []
    for g in goal:
        e = g - pos
        vel = vel + np.clip(np.sign(e) * np.minimum(V_POSE, np.sqrt(2 * A_POSE * np.abs(e))) - vel, -A_POSE * DT, A_POSE * DT)
        pos = pos + vel * DT
        out.append(pos)
    return np.array(out)


def filtered(goal):
    """Same second-order filter and speed limit as the simulator."""
    pos, vel, out = goal[0].copy(), np.zeros(5), []
    for g in goal:
        vel = np.clip(vel + (W * W * (g - pos) - 2 * W * vel) * DT, -V_MAX, V_MAX)
        pos = pos + vel * DT
        out.append(pos)
    return np.array(out)


def clamped(q):
    return np.array([list(l.clamp(dict(zip(l.LIMITS, v))).values()) for v in q])


if __name__ == "__main__":
    ges = json.loads((l.HERE.parent / "animations" / "gestures.json").read_text())["gestures"]
    steel = next(g for n, _, g, _ in M if n == "x_ballast")
    print(f"steel bars {steel:.0f} g, lamp {sum(g for _, _, g, _ in M):.0f} g, ground contact ±{EDGE[0]:.0f} × ±{EDGE[1]:.0f} mm")
    goals = {}
    for amp, speed in ((1, 1), (1.5, 2)):
        for name, d in ges.items():
            f = np.array(d["frames"], float)
            t = np.arange(0, (len(f) - 1) * d["step_ms"] / 1000 / speed, DT) * speed * 1000 / d["step_ms"]
            goals[f"gestures × {amp}, speed × {speed}", name] = clamped(amp * np.stack([np.interp(t, range(len(f)), f[:, k]) for k in range(5)], 1)[::8]).repeat(8, 0)
    ends = [(s, e, w) for s in l.LIMITS["shoulder"] for e in l.LIMITS["elbow"] for w in l.LIMITS["wrist"]]
    ends = sorted({tuple(l.clamp(dict(zip(("shoulder", "elbow", "wrist"), v))).values())[1:4] for v in ends})
    for a in ends:
        for b in ends:
            if a != b:
                goals["jump to any other pose", f"{a} to {b}"] = np.array([[0, *a, 0]] * 40 + [[0, *b, 0]] * 1100, float)
    moves = {k: filtered(eased(v) if k[0].startswith("jump") else v) for k, v in goals.items()}
    for ballast in (0, steel, 2 * steel):
        print(f"{ballast:.0f} g of steel:")
        for g in dict.fromkeys(k[0] for k in moves):
            r = {f"{n}, base {y:+d}°": (margin(q + [y, 0, 0, 0, 0], ballast), topples(q + [y, 0, 0, 0, 0], ballast)) for (h, n), q in moves.items() if h == g for y in (0, 90)}
            n = min(r, key=lambda n: r[n][0])
            print(f"  {g:28} {r[n][0]:+4.0f} mm left ({n}); a dead stop gives {max(x[1] for x in r.values()):.0%} of the energy of a fall")
    late = max(np.abs(q[-1] - goals[k][-1]).max() for k, q in moves.items() if k[0].startswith("jump"))
    print(f"poses reached within {late:.1f}°, largest angle on the way {max(np.abs(q).max() for k, q in moves.items() if k[0].startswith('jump')):.0f}°")
