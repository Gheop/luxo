"""Distance between the head and the base over the whole allowed travel, base and head rotations included.

    uv run python clearance.py

Fails if the head comes closer than 5 mm. check.py tests the exact parts, but on a few dozen poses only.
"""
import sys
from math import radians

import lamp as l
import numpy as np


def rotation(axis, a):
    c, s, o, u = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a)
    m = [[c, o, s], [o, u, o], [-s, o, c]] if axis == "y" else [[c, -s, o], [s, c, o], [o, o, u]]
    return np.moveaxis(np.array(m), (0, 1), (-2, -1))


TURN = np.radians(np.arange(0, 360, 10))
HEAD = np.array([(x, r * np.cos(a), l.Z_HEAD + r * np.sin(a)) for x, r in [(-47, 19.6), *l.PROFILE] for a in TURN])
HALF, TOP = l.BASE / 2, l.Z_DECK + 0.3


def clearance(yaw, shoulder, elbow, wrist, roll):
    """Signed distance (mm) from the head to the base, a box with rounded corners; negative if they intersect."""
    yaw, shoulder, elbow, wrist, roll = (np.radians(np.asarray(v, float)) for v in (yaw, shoulder, elbow, wrist, roll))
    a = rotation("z", yaw) @ rotation("y", shoulder - radians(l.A_LOWER))
    b = a @ rotation("y", elbow + radians(l.A_LOWER - l.A_UPPER))
    c = b @ rotation("y", wrist + radians(l.A_UPPER)) @ rotation("z", roll)
    o = np.array([0, 0, l.SHOULDER[1]]) + a @ np.array([l.L_LOWER, 0, 0]) + b @ np.array([l.L_UPPER, 0, 0])
    q = np.einsum("...ij,kj->...ki", c, HEAD) + o[..., None, :]
    xy = np.abs(q[..., :2])
    d = np.maximum(xy - (HALF - l.R_BASE), 0)
    h = np.maximum(np.hypot(d[..., 0], d[..., 1]) - l.R_BASE, np.minimum(xy.max(-1) - HALF, 0))
    v = q[..., 2] - TOP
    return np.where((h < 0) & (v < 0), np.maximum(h, v), np.hypot(np.maximum(h, 0), np.maximum(v, 0))).min(-1)


if __name__ == "__main__":
    s, e, w = (x.ravel() for x in np.meshgrid(*(np.linspace(*l.LIMITS[k], 15) for k in ("shoulder", "elbow", "wrist")), indexing="ij"))
    e = np.clip(e, l.MIN_SHOULDER_ELBOW - s, l.MAX_SHOULDER_ELBOW - s)                     # same rules as lamp.clamp
    w = np.minimum(w, np.minimum(l.MAX_ELBOW_WRIST - e, l.MAX_DIVE - s - e))
    worst = min((clearance(np.full(s.shape, y), s, e, w, np.full(s.shape, r)).min(), y, r) for y in range(0, 91, 9) for r in range(-80, 81, 10))
    print(f"{s.size * 11 * 17} poses, the head stays {worst[0]:.1f} mm away from the base (worst: base {worst[1]}°, head {worst[2]}°)")
    sys.exit(int(worst[0] < 5))
