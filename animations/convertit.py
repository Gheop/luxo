"""Convertit les gestes d'Autonomous (os/crates/body/src/clips/data.rs, Apache-2.0) en gestes.json.

Source : https://github.com/autonomous-ai/physical-ai. Leurs images sont des décalages en pas de servo
(4096 par tour) autour de la pose debout ; on les veut en degrés dans l'ordre et les signes de cao/lampe.py.
"""

import json
import re
import sys
from pathlib import Path

PAS = 360 / 4096
gestes = {}
for const, corps in re.findall(r"pub const (\w+): Clip = Clip \{(.*?)\n\};", Path(sys.argv[1]).read_text(), re.S):
    if const.endswith("_WHOLE"):
        continue
    nom = re.search(r'name: "(\w+)"', corps)[1]
    images = [[int(v) for v in l.split(",")] for l in re.findall(r"^\s*\[(-?\d+(?:, -?\d+){4})\],", corps, re.M)]
    gestes[nom] = {"pas_ms": int(re.search(r"step_ms: (\d+)", corps)[1]),
                   "images": [[round(x * PAS, 2) for x in (-lacet, epaule, -coude, poignet, roulis)]
                              for poignet, roulis, lacet, epaule, coude in images]}
sortie = Path(__file__).with_name("gestes.json")
sortie.write_text(json.dumps({"axes": ["lacet", "epaule", "coude", "poignet", "roulis"], "gestes": gestes}, separators=(",", ":")))
for n, g in gestes.items():
    print(f"{n:13}{len(g['images']) * g['pas_ms'] / 1000:5.1f} s ", [f"{min(c):.0f}/{max(c):.0f}" for c in zip(*g["images"])])
