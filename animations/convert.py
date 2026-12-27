"""Convert the Autonomous gestures (os/crates/body/src/clips/data.rs, Apache-2.0) into gestures.json.

Source: https://github.com/autonomous-ai/physical-ai. Their frames are offsets in servo steps (4096 per turn)
around the standing pose; we want degrees, in the order and signs of cad/lamp.py.

    python3 convert.py path/to/data.rs
"""

import json
import re
import sys
from pathlib import Path

STEP = 360 / 4096
gestures = {}
for const, body in re.findall(r"pub const (\w+): Clip = Clip \{(.*?)\n\};", Path(sys.argv[1]).read_text(), re.S):
    if const.endswith("_WHOLE"):
        continue
    name = re.search(r'name: "(\w+)"', body)[1]
    frames = [[int(v) for v in line.split(",")] for line in re.findall(r"^\s*\[(-?\d+(?:, -?\d+){4})\],", body, re.M)]
    gestures[name] = {"step_ms": int(re.search(r"step_ms: (\d+)", body)[1]),
                      "frames": [[round(x * STEP, 2) for x in (-yaw, shoulder, -elbow, wrist, roll)]
                                 for wrist, roll, yaw, shoulder, elbow in frames]}
out = Path(__file__).with_name("gestures.json")
out.write_text(json.dumps({"axes": ["yaw", "shoulder", "elbow", "wrist", "roll"], "gestures": gestures}, separators=(",", ":")))
for n, g in gestures.items():
    print(f"{n:13}{len(g['frames']) * g['step_ms'] / 1000:5.1f} s ", [f"{min(c):.0f}/{max(c):.0f}" for c in zip(*g["frames"])])
