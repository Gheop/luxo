"""Write mechanics.json: what Blender and the simulator need to know about the lamp, without copying dimensions."""

import json

import lamp as l

OUT = l.HERE / "mechanics.json"
OUT.write_text(json.dumps({
    "unit": "mm",
    # each joint: parent, position in the parent, axis, rest angle (degrees)
    "joints": {
        "yaw": ["base", [0, 0, 0], "z", 0],
        "shoulder": ["yaw", [0, 0, l.SHOULDER[1]], "y", -l.A_LOWER],
        "elbow": ["shoulder", [l.L_LOWER, 0, 0], "y", l.A_LOWER - l.A_UPPER],
        "wrist": ["elbow", [l.L_UPPER, 0, 0], "y", l.A_UPPER],
        "roll": ["wrist", [0, 0, 0], "z", 0]},
    "limits": l.LIMITS, "max_elbow_wrist": l.MAX_ELBOW_WRIST, "max_dive": l.MAX_DIVE,
    "max_shoulder_elbow": l.MAX_SHOULDER_ELBOW, "min_shoulder_elbow": l.MIN_SHOULDER_ELBOW,
    "z_head": l.Z_HEAD, "x_ring": l.X_DIFF + 1.5, "r_ring": l.R_DIFF, "h_ring": l.H_DIFF,
    "cable": [["base", [-20, 0, 24]], ["yaw*0.6", [-20, 0, 37]], ["yaw", [-16.6, 0, 51]]] + [[r, [x, 0, z]] for r, x, z in l.ARM_CABLE],
}, indent=1))
print("mechanics.json written")
