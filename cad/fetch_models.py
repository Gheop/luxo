"""Download the manufacturers' 3D models into components/. Run once, before export.py.

They are not in the repository: Waveshare and Seeed do not state a redistribution licence.
"""

import io
import tempfile
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

SEEED = "https://files.seeedstudio.com/wiki/reSpeaker_flex/"
# component name: address, STEP file to pick when it is an archive
MODELS = {
    "servo_st3215": ("https://files.waveshare.com/upload/5/59/ST3215-3D.zip", "ST3215.step"),
    "raspberry_pi_5": ("https://datasheets.raspberrypi.com/rpi5/RaspberryPi5-step.zip", "rpi-5b_no_graphics.step"),
    "respeaker_flex_mics": (SEEED + "reSpeaker_xvf3800_flex_circular_260210.step", None),
    "respeaker_flex_board": (SEEED + "reSpeaker_xvf3800_flex_Separate.step", None),
}
FOLDER = Path(__file__).resolve().parent / "components"


def prepare(name):
    from build123d import Compound, export_brep, import_step
    url, in_zip = MODELS[name]
    # Some of these servers reject urllib's default agent.
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        content = response.read()
    if in_zip:
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            content = z.read(next(n for n in z.namelist() if n.rsplit("/", 1)[-1] == in_zip))
    with tempfile.TemporaryDirectory() as tmp:
        step = Path(tmp) / "model.step"
        step.write_bytes(content)
        export_brep(Compound(import_step(step).wrapped), FOLDER / f"{name}.brep")
    return name


if __name__ == "__main__":
    missing = [n for n in MODELS if not (FOLDER / f"{n}.brep").exists()]
    with ProcessPoolExecutor(2, mp_context=get_context("spawn")) as p:
        for n in p.map(prepare, missing):
            print(n)
    print("all components ready")
