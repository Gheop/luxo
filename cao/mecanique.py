"""Écrit mecanique.json : ce que Blender et le simulateur doivent savoir de la lampe, sans recopier de cote."""

import json

import lampe as l

A = l.ICI / "mecanique.json"
A.write_text(json.dumps({
    "unite": "mm",
    # chaque articulation : parent, position dans le parent, axe, angle au repos (degrés)
    "articulations": {
        "lacet": ["base", [0, 0, 0], "z", 0],
        "epaule": ["lacet", [0, 0, l.EPAULE[1]], "y", -l.A_BAS],
        "coude": ["epaule", [l.L_BAS, 0, 0], "y", l.A_BAS - l.A_HAUT],
        "poignet": ["coude", [l.L_HAUT, 0, 0], "y", l.A_HAUT],
        "roulis": ["poignet", [0, 0, 0], "z", 0]},
    "limites": l.LIMITES, "max_coude_poignet": l.MAX_COUDE_POIGNET, "max_plongee": l.MAX_PLONGEE, "max_epaule_coude": l.MAX_EPAULE_COUDE, "min_epaule_coude": l.MIN_EPAULE_COUDE,
    "z_tete": l.Z_TETE, "x_anneau": l.X_DIFF + 1.5, "r_anneau": l.R_DIFF, "h_anneau": l.H_DIFF,
    "cable": [["base", [-20, 0, 24]], ["lacet*0.6", [-20, 0, 37]], ["lacet", [-16.6, 0, 51]]] + [[r, [x, 0, z]] for r, x, z in l.CABLE_BRAS],
}, indent=1))
print("mecanique.json écrit")
