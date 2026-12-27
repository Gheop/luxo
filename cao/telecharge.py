"""Télécharge les modèles 3D des fabricants dans composants/. À lancer une fois, avant exporte.py.

Ils ne sont pas dans le dépôt : Waveshare et Seeed ne précisent pas de licence de redistribution.
"""

import io
import tempfile
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

SEEED = "https://files.seeedstudio.com/wiki/reSpeaker_flex/"
# nom du composant : adresse, fichier STEP à prendre si c'est une archive
MODELES = {
    "servo_st3215": ("https://files.waveshare.com/upload/5/59/ST3215-3D.zip", "ST3215.step"),
    "raspberry_pi_5": ("https://datasheets.raspberrypi.com/rpi5/RaspberryPi5-step.zip", "rpi-5b_no_graphics.step"),
    "respeaker_flex_micros": (SEEED + "reSpeaker_xvf3800_flex_circular_260210.step", None),
    "respeaker_flex_carte": (SEEED + "reSpeaker_xvf3800_flex_Separate.step", None),
}
DOSSIER = Path(__file__).resolve().parent / "composants"


def prepare(nom):
    from build123d import Compound, export_brep, import_step
    adresse, dans_zip = MODELES[nom]
    # Certains de ces serveurs refusent l'agent par défaut d'urllib.
    demande = urllib.request.Request(adresse, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(demande, timeout=60) as reponse:
        contenu = reponse.read()
    if dans_zip:
        with zipfile.ZipFile(io.BytesIO(contenu)) as z:
            contenu = z.read(next(n for n in z.namelist() if n.rsplit("/", 1)[-1] == dans_zip))
    with tempfile.TemporaryDirectory() as tmp:
        step = Path(tmp) / "modele.step"
        step.write_bytes(contenu)
        export_brep(Compound(import_step(step).wrapped), DOSSIER / f"{nom}.brep")
    return nom


if __name__ == "__main__":
    manquants = [n for n in MODELES if not (DOSSIER / f"{n}.brep").exists()]
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as p:
        for n in p.map(prepare, manquants):
            print(n)
    print("composants complets")
