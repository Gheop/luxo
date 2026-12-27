# Luxo

A 5-axis desk lamp that listens, answers and moves, inspired by Luxo Jr. You build it with a 3D printer and off-the-shelf parts. The AI runs on your own machines, so nothing goes to the cloud.

**[Try the 3D simulator in your browser](https://gheop.github.io/luxo/)**

![The lamp facing forwards, light ring on](images/hero.webp)

| Standing tall | See-through |
|---|---|
| ![The lamp with its upper arm vertical](images/standing.webp) | ![The lamp in see-through view, with servos, bearings and boards](images/see-through.webp) |

## Status

| Part | State |
|------|-------|
| Body (CAD) | Designed and checked by computation. Nothing has been printed yet |
| 3D simulator | Works |
| Voice | Working prototype, in French only. Gestures are printed on screen |
| Servo control, camera, light | To do |

## Run the simulator locally

The simulator shows the lamp, its gestures, its light and its mechanics. It needs an internet connection, because Three.js comes from a CDN.

```sh
git clone https://github.com/Gheop/luxo.git
cd luxo
python3 -m http.server -d simulator 8137
```

Then open <http://localhost:8137>.

## Talk to the lamp

You need [uv](https://docs.astral.sh/uv/), PipeWire and a machine that runs [Ollama](https://ollama.com). The ears and the voice come from [causette](https://github.com/Gheop/causette). Clone it next to this repository.

```sh
git clone https://github.com/Gheop/causette.git ../causette
cd voice
uv run luxo
```

Say "Luxo" to call the lamp. It speaks French for now.

| Option | Effect |
|--------|--------|
| `--keyboard` | Type instead of talking |
| `--show-errors` | Keep error messages on screen |
| `--config FILE` | Read other settings |

The settings are in `voice/luxo.toml`. All of them are optional.

| Setting | Default | Purpose |
|---------|---------|---------|
| `host` | `skynet.local` | Machine that runs Ollama, reached over ssh with a key. `""` means local Ollama |
| `model` | `qwen3:14b` | Ollama model |
| `name` | `Luxo` | Name of the lamp |
| `wake_words` | `["luxo", "la lampe"]` | Words that wake it up, including common transcription mistakes |
| `attention_s` | `25` | How long it keeps answering without hearing its name, in seconds |
| `mic`, `speaker` | `""` | PipeWire devices. `""` means the default ones |
| `silence_ms` | `700` | Silence that ends a sentence |

## Hardware

The full list, with prices and pitfalls, is in [BOM.md](BOM.md). Expect about €431 plus shipping, without the Raspberry Pi 5 and the printer.

| Function | Part |
|----------|------|
| 5 axes (base, shoulder, elbow, wrist, head) | ST3215 servos, 12 V, 30 kg·cm peak, 10 kg·cm continuous |
| Servo control | Waveshare Bus Servo Adapter (A) |
| On-board computer | Raspberry Pi 5 |
| Microphones | reSpeaker Flex XVF3800 Circular-4 |
| Camera | Arducam B0200, USB |
| Light | 32 WS2812B LEDs behind a printed domed ring |
| Speaker | Visaton FRS 5, 8 Ω |

### Why these servos, and what is still unproven

During gestures, the lamp needs 6.9 kg·cm at the shoulder and 6.6 kg·cm at the elbow. The worst pose at the limits needs 11.4 kg·cm (computed by `physics.py`). The project uses ST3215 servos because they are the cheapest that cover this. Four points still have to be judged on real parts:

| Risk | What is known | Mitigation |
|------|---------------|------------|
| Noise | 60 ± 5 dB at 30 cm, from the [7.4 V version's datasheet](https://core-electronics.com.au/attachments/uploads/sts3215-smart-servo-datasheet-translated.pdf). No figure found for the 12 V version | Slow moves, soft starts and stops |
| Stutter at low speed | [One test](https://industrialmonitordirect.com/blogs/knowledgebase/tuning-sts3215-p-coefficient-to-fix-so-101-servo-judder) went from 43 events per sweep to almost 0 with a P gain of 16 instead of 32 | Same setting, which makes the joint slightly softer |
| Backlash | [Measured at 0.87°](https://robonine.com/testing-of-feetech-sts3215-servomotor-backlash-repeatability-and-torque/), advertised at 0.5° | The weight of the head takes up part of it at the elbow, but not at the base |
| Heat | 48 °C while holding 15 kg·cm, 71 °C after almost 2 h of back-and-forth (same test) | PETG for the final lamp, because PLA softens around 55 to 60 °C |

So buy 2 servos and the microphone board first. Buy the other 3 servos if noise and smoothness are good enough.

These servos are kept as references, to test if the ST3215 disappoints. The most promising comes first.

| Servo | Unit price | Good to know |
|-------|-----------:|--------------|
| [Waveshare ST3235](https://www.waveshare.com/st3235-servo.htm) | $41.99 | Aluminium case, but same encoder, speed and torque as the [ST3215](https://www.waveshare.com/st3215-servo.htm). Mounting holes to be checked |
| [Feetech HL-3915](https://www.seeedstudio.com/Feetech-HLS3915M-C001-Servo-p-6661.html) | $40 | 4.5 kg·cm continuous: too weak for the shoulder and elbow |
| [Dynamixel XL430](https://www.generationrobots.com/en/402823-dynamixel-xl430-w250-t-servomotor.html) | €36 | Too weak for the elbow, and the mounts would need a redesign |
| Dynamixel XC430, XM430 | €132 to €327 | Over budget for 5 axes |

## Print and assemble

The parts are in `cad/stl/` and fit a 250 × 210 mm bed. PLA is fine for tests. Nothing has been printed yet, so start with one joint to adjust the clearances.

No glue is needed. Two joints need the right order:

1. **Column.** Bolt the column to the base servo through its open top. Drop the shoulder servo in. Close it with `column_cap`.
2. **Head.** Fit the servo in `head_rear` and screw the shade on from the front. Screw the light plate in with 3 screws. Press `shade_liner`, the diffuser and the centre disc into place.

## Change the mechanics

All dimensions are in `cad/lamp.py` ([build123d](https://github.com/gumyr/build123d), in mm). You can open `cad/lamp.step` in FreeCAD. Run these commands from `cad/`:

```sh
uv run python fetch_models.py       # once: the manufacturers' 3D models
uv run python export.py             # stl/ for printing, lamp.step for FreeCAD
```

Then check that nothing collides. Run these one at a time, because they use several GB of memory:

```sh
uv run python check.py all          # overlaps: gestures and limits
uv run python check.py grid         # overlaps: intermediate poses
uv run python clearance.py          # head to base distance, fails under 5 mm
uv run --with python-fcl --with trimesh python sweep.py   # collisions on random poses
uv run python physics.py            # torque and stability
```

To update the simulator, you need Blender and Node.js:

```sh
uv run python mechanics.py
blender -b -P blender/scene.py -- renders
npx @gltf-transform/cli meshopt ../simulator/raw.glb ../simulator/lamp.glb
cp mechanics.json ../simulator/
```

`blender/scene.py` also writes `blender/lamp.blend`, where you can pose each joint by hand.

## Licence

[MIT](LICENSE). The joint spacing, the gestures and several component models come from [physical-ai](https://github.com/autonomous-ai/physical-ai) by Autonomous (Apache-2.0). See [licenses/](licenses/README.md) for details.

This is a personal project, not affiliated with Pixar, Luxo or Autonomous.

## README changelog

| Version | Date       | Changes             |
|---------|------------|---------------------|
| 3.0.0   | 2026-12-27 | Rewrite in English, add the online simulator and assembly order |
| 2.0.0   | 2026-12-27 | Restructure for GitHub, document hardware choices, servo risks and voice settings |
| 1.0.2   | 2026-12-27 | Add balayage.py |
| 1.0.1   | 2026-12-27 | Remove springs from the physics command, add garde.py |
| 1.0.0   | 2026-12-27 | Initialize document |
