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
| Body (CAD) | Designed and checked by computation. Printing has started, nothing is assembled yet |
| 3D simulator | Works |
| [Aluna](aluna/README.md), the same lamp in cut aluminium | Design study, never built |
| Voice | Working prototype, in French only. Gestures are printed on screen |
| Servo control, camera, light | To do |

## Run the simulator locally

The simulator shows the lamp, its gestures, its light and its mechanics. **Build the lamp** plays the assembly step by step. It needs an internet connection, because Three.js comes from a CDN. The **Body** menu also shows [Aluna](aluna/README.md), a study of the same lamp in aluminium sheet.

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

The full list is in [BOM.md](BOM.md): each screw, wire length and connector, sorted into bags like a construction set, with prices and pitfalls. Expect about €270 plus $165 and shipping, without the Raspberry Pi 5 and the printer.

| Function | Part |
|----------|------|
| 5 axes (base, shoulder, elbow, wrist, head) | ST3215 servos, 12 V, 30 kg·cm peak, 10 kg·cm continuous |
| Servo control | Waveshare Bus Servo Adapter (A) |
| On-board computer | Raspberry Pi 5 |
| Microphones | reSpeaker Flex XVF3800 Linear-4, a bar of 4 microphones behind the front face |
| Camera | Arducam B0200, USB |
| Light | 32 WS2812B LEDs, 104 mm ring, behind a printed domed ring |
| Speaker | Visaton FRS 5 XTS, 8 Ω, at the rear, facing the table |
| Ballast | 40 × 8 mm steel bar, 130 mm + 85 mm, 0.55 kg |

### Why these servos, and what is still unproven

During gestures, the lamp needs 4.8 kg·cm at the shoulder and 6.5 kg·cm at the elbow. The worst pose at the limits needs 11.7 kg·cm (computed by `physics.py`). The project uses ST3215 servos because they are the cheapest that cover this. Four points still have to be judged on real parts:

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

The parts are in `cad/stl/` and fit a 250 × 210 mm bed. PLA is fine for tests. Only the test pieces (vents, inserts, clips, lock of the shade) have been checked so far, so start with one joint to adjust the clearances.

To see the 18 steps, press **Build the lamp** in the [simulator](https://gheop.github.io/luxo/). `cad/assembly.py` checks that each part can reach its place without hitting another one.

No glue is needed, except 2 strips of double-sided tape under the LED ring and the level shifter. Keep these points in mind:

- **Thread the sleeve first.** Pull the bare wires through the column and the arms before you fit the servos. Solder the plugs afterwards, because they do not fit through. [WIRING.md](WIRING.md) has the diagram, the lengths and the order.
- **The bottom plate names each place** in raised letters: Raspberry Pi, reSpeaker, servos, speaker, 12 V, 5 V, LED driver.
- **The boards have no screws.** Push each board over its pins until the hooks click. To remove it, bend the hooks outwards.
- **Slide the steel bars** into the bottom plate until the tongue clicks. Press the tongue to take them out.
- **Keep the layers in the direction that the strength check assumes.** Stack them along Z for `base_shell` (upside down), `yaw_cradle`, `column` and `bottom_plate`, along Y for `lower_arm`, `upper_arm`, the hubs and `wrist_cap`, and along X for `neck`, `head_rear`, `lampshade` and `light_plate`. The axes are those of the STL files.
- **Block the supports in the cable tunnels** of `column`, `lower_arm` and `upper_arm`: you could not take them out. Add supports in the bar tunnels of `bottom_plate`, and take them out from above, through the windows in the roof. The rest of the base needs none.
- **Try the vents first.** `stl/test/vent_corner.stl` is a corner of the base with its small holes. Print it before the whole base.
- **Print the loaded parts solid enough.** Use 5 walls and 50 % infill for `neck`, `lower_arm` and the hubs. The square seats of the hubs carry the torque of the servos.
- **Match the letters of the hubs.** `L` and `R` are on the end that rests on the servo. `L` goes on the side that the motor turns, `R` on the side that turns freely. `L` is also the left of the lamp when you stand behind it.
- **Print `column` with 6 walls.** It carries the whole arm.
- **Keep the seams off the visible faces.** Set the seam position to *Aligned* and the external perimeters to 25 mm/s. With *Rear*, most seams of the arm land on one of its flat sides.
- **Try an insert first.** Print `stl/test/insert_test.stl` and press a brass insert into it before you work on the base.
- **The shade and the light plate turn to lock.** Push the shade in, turned by 28° counterclockwise, then turn it clockwise until it clicks. Do the same with the light plate, turned by 16°. To open one, lift its springy arm with a small screwdriver and turn it back. The arm of the shade is behind the light plate, and the arm of the light plate is behind the shade liner.
- **The camera clicks in behind the light plate.** Put its 4 holes over the pins, then push until the 4 fingers close.
- **Screw the camera cover on last.** It turns clockwise by hand, for about half a turn. It clamps the diffuser, which holds the shade liner. Unscrew it to reach the LEDs and the camera.
- **Press the heel and the column cap in by hand.** Small ribs hold them. To remove them, put a small screwdriver in the notch.
- **Caps hide the screws.** Press them in by hand. Lift them out with a small screwdriver.
- **Black tape can hide the last glimpse of the wrist wires.** Their channel stays open behind the wrist cap, hidden by the leg of the neck. This step is optional.
- **Use layers of 0.1 mm between 0.2 and 2.4 mm on plates 05 to 08.** The rounded edges that face the bed come out smoother.
- **The base closes without screws.** Press the bottom plate until its 8 clips click, then push the feet in. Each foot locks the clip behind it. To open the base, pull the feet out with a screwdriver, then lift the plate at the slot in the middle of the rear edge.
- **The speaker and the microphones click in too.** Put the hole of a speaker lug over the pin, then push. Slide the microphone bar up behind the front face.
- **Print the feet in PETG or in TPU 95A.** `feet.stl` takes discs of rubber, `stl/test/foot_soft.stl` needs none.
- **Try the clips first.** Print `clip_shell`, `clip_plate` and `foot_hard` from `stl/test/`: one corner of the base, without supports, in about an hour.
- **Try the lock of the shade too.** Print `bayonet_shell` and `bayonet_shade` from `stl/test/`, with supports, in about an hour.

### Print times

PrusaSlicer estimates for an Original Prusa MK3S with a 0.4 mm nozzle, at normal speed and with supports. One line is one plate, in the order of printing. Click a part to see it in 3D. The times of plates 02 to 11 use the seam and speed settings above.

| No. | Plate | Material | Layer | Time | Filament |
|---:|---|---|---|---:|---:|
| 01 | Test pieces: [vents](cad/stl/test/vent_corner.stl), [inserts](cad/stl/test/insert_test.stl) | PETG | 0.2 mm | 2 h 22 | 24 g |
| 02 | [Servo cradle](cad/stl/yaw_cradle.stl), [feet](cad/stl/feet.stl) | PETG | 0.2 mm | 3 h 52 | 38 g |
| 03 | [Bottom plate](cad/stl/bottom_plate.stl) | PETG | 0.3 mm | 7 h 51 | 146 g |
| 04 | [Base](cad/stl/base_shell.stl) | PETG | 0.2 mm | 13 h 16 | 226 g |
| 05 | [Column](cad/stl/column.stl), [its cap](cad/stl/column_cap.stl), [heel](cad/stl/heel.stl) | PETG | 0.2 mm | 6 h 31 | 81 g |
| 06 | [Lower arm](cad/stl/lower_arm.stl) | PETG | 0.2 mm | 9 h 22 | 171 g |
| 07 | [Upper arm](cad/stl/upper_arm.stl) | PETG | 0.2 mm | 6 h 03 | 88 g |
| 08 | Shoulder hubs ([left](cad/stl/hub_shoulder_left.stl), [right](cad/stl/hub_shoulder_right.stl)), elbow hubs ([left](cad/stl/hub_elbow_left.stl), [right](cad/stl/hub_elbow_right.stl)), [neck](cad/stl/neck.stl), [wrist cap](cad/stl/wrist_cap.stl), screw caps of the shoulder ([left](cad/stl/caps_shoulder_left.stl), [right](cad/stl/caps_shoulder_right.stl)), upper arm ([left](cad/stl/caps_upper_arm_left.stl), [right](cad/stl/caps_upper_arm_right.stl)) and neck ([left](cad/stl/caps_neck_left.stl), [right](cad/stl/caps_neck_right.stl)) | PETG | 0.2 mm | 6 h 25 | 67 g |
| 09 | [Rear of the head](cad/stl/head_rear.stl), [light plate](cad/stl/light_plate.stl) | PETG | 0.2 mm | 8 h 52 | 122 g |
| 10 | [Lampshade](cad/stl/lampshade.stl) | PETG | 0.2 mm | 7 h 48 | 127 g |
| 11 | [Shade liner](cad/stl/shade_liner.stl), [camera cover](cad/stl/camera_cover.stl) | PETG | 0.2 mm | 5 h 34 | 63 g |
| 12 | [Diffuser](cad/stl/diffuser.stl) | PLA, white | 0.15 mm | 2 h 29 | 23 g |
| | **Total** | | | **80 h 25** | **1176 g** |

The diffuser is in white PLA for now, to test the light.

### Movement limits

The base turns ±120°. Beyond that, the cable sleeve rubs on the base servo.

Start and stop gradually between two poses: 90°/s and 300°/s² at most. A sudden jump would tip the lamp over, whatever the ballast. `cad/stability.py` computes the margin.

## Change the gestures and the sounds

`animations/compose.py` holds the 25 gestures, plus the idle loop. Each one is a few lines that say what the head does: turn, look, nod, lean, rise, and blink with the light ring. The script converts them into servo angles and refuses a gesture that passes a limit.

`animations/sounds.py` gives the lamp its voice, in step with each gesture. Everything is synthesized, without any recording. There are 3 voices:

- **Whistler**: whistles and electronic chatter.
- **Bubbly**: round and elastic.
- **Tinkerer**: small and rusty, with vowels.

Run these commands from `animations/`. The second one needs ffmpeg:

```sh
uv run --with numpy python compose.py     # gestures.json
uv run --with numpy python sounds.py      # simulator/sounds/
```

Then run `stability.py`, `physics.py` and `check.py all` from `cad/`: a gesture that is too sudden can tip the lamp over.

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
uv run python physics.py            # torque and balance
uv run --with numpy python stability.py                   # does it stay on its feet while moving
uv run python fasteners.py          # each screw: seat, clearance, grip
uv run --with python-fcl --with trimesh python wiring.py    # room for wires and plugs
uv run --with python-fcl --with trimesh python assembly.py  # assembly order, writes assembly.json
uv run --with manifold3d --with trimesh --with networkx python hold.py   # no part can fall off, after export.py
```

### Check the strength

Run this after each change, on the parts that changed. Allow a few minutes and several GB of memory for each part:

```sh
uv run --with gmsh --with scikit-fem --with pyamg --with trimesh python stress.py PART...
```

To run one load only, add its name: `stress.py lampshade:bumped`.

`stress.py` loads each part with the worst effort that it can meet: a servo that pushes against a wall (30 kg·cm), a lamp picked up by the head, a knock of 20 N. It prints a safety factor: the strength of the plastic divided by the highest stress. Under 2.5, the part needs more material.

| Part | Lowest safety factor |
|------|---------------------:|
| `lampshade` | 2.7 |
| `bottom_plate` | 2.8 |
| `base_shell` | 4.2 |
| `foot` | 4.6 |
| `light_plate` | 6.2 |
| `yaw_cradle` | 7.1 |
| `hub_shoulder`, `hub_elbow` | 8.0 |
| `neck` | 8.2 |
| `lower_arm` | 8.8 |
| `head_rear` | 9.1 |
| `column` | 11.1 |
| `upper_arm` | 11.2 |
| `wrist_cap` | 37.1 |

Limits of the calculation:

- The values for printed PETG are assumptions: 40 MPa along the layers, 20 MPa between them. No part has been broken to measure them.
- Heat, long-term creep and repeated shocks are not covered.
- The walls count as solid, and the infill as a softer core. Follow the print settings above.

Six parts were also checked with 3D Builds, a separate and stricter tool. It pushes with the edges of the servo and counts the thin walls, so its factors are 2 to 9 times lower. Its goal is 2.5 at the peak too. Trust the lower figure. The arms were tested standing up, before they were printed lying on one side.

| Part | At 60 % torque | At full torque | Weak point |
|------|---------------:|---------------:|------------|
| `yaw_cradle` | 4.4 | 2.6 | round top of the cable opening |
| `column`, resting on the thrust bearing | 4.0 | 2.4 | edge of the side opening |
| `column`, not touching the bearing | 1.9 | 1.1 | seats of the horn screws |
| `upper_arm`, elbow end | 3.2 | 1.9 | corner of the side recess |
| `upper_arm`, wrist end, screws carry half | 4.6 | 2.8 | mouth of the pocket |
| `upper_arm`, wrist end, no screws | 1.5 | 0.9 | mouth of the pocket |

`neck` reaches 5.1 and `head_rear` 7.1 under a knock (before the shade turned to lock). The lower arm reached 2.9. After these tests, the play around the wrist servo went from 0.08 to 0.15 mm, so that the screws work first.

What this means for you:

- **Set the torque limit of the servos to 60 % before the first movement.** Without it, the column and the elbow are under the goal.
- **Fit and tighten the 4 M2 screws of the wrist servo.** They are not optional.
- **Check that the column rests on the thrust bearing.** If you can slide a sheet of paper in between, add a paper shim under the washer.
- **Check that the base servo cradle touches the ceiling of the base** all around.

To update the simulator, you need Blender and Node.js:

```sh
uv run python mechanics.py
blender -b -P blender/scene.py -- renders
npx @gltf-transform/cli meshopt ../simulator/raw.glb ../simulator/lamp.glb
cp mechanics.json assembly.json ../simulator/
```

`blender/scene.py` also writes `blender/lamp.blend`, where you can pose each joint by hand.

## Licence

[MIT](LICENSE). The joint spacing and several component models come from [physical-ai](https://github.com/autonomous-ai/physical-ai) by Autonomous (Apache-2.0). See [licenses/](licenses/README.md) for details.

This is a personal project, not affiliated with Pixar, Luxo or Autonomous.

## README changelog

| Version | Date       | Changes             |
|---------|------------|---------------------|
| 3.11.0  | 2027-01-01 | Add the fine layers under rounded edges, lay the arms on their side, update the print state, print times and safety factors |
| 3.10.0  | 2027-01-01 | Introduce Aluna, the study in aluminium sheet, and the Body menu of the simulator |
| 3.9.1   | 2026-12-30 | Update the print times of plates 02, 03, 04, 06, 09, 10 and 11 |
| 3.9.0   | 2026-12-30 | Add the seam and speed settings and the optional tape of the wrist, update print times and safety factors |
| 3.8.0   | 2026-12-30 | Explain the letters of the hubs, print the column with 6 walls, update print times and safety factors |
| 3.7.1   | 2026-12-30 | Update the print times and the safety factor of the upper arm for its new round caps |
| 3.7.0   | 2026-12-30 | Explain the clips of the base and the parts of the head that turn to lock, add their test pieces, update the safety factors |
| 3.6.1   | 2026-12-30 | Explain the windows, the names and the foot pockets of the bottom plate, update its print time |
| 3.6.0   | 2026-12-29 | Explain how the camera cover, the heel and the column cap hold, add the check of loose parts, update the print times |
| 3.5.2   | 2026-12-29 | Link the parts to their STL files in the table of print times |
| 3.5.1   | 2026-12-29 | Number the plates in the table of print times |
| 3.5.0   | 2026-12-29 | Add the print times of each plate |
| 3.4.2   | 2026-12-28 | Update the safety factor of the base |
| 3.4.0   | 2026-12-28 | Add the section about gestures and sounds |
| 3.3.1   | 2026-12-28 | Add the print direction of the parts and where to put or block supports |
| 3.3.0   | 2026-12-28 | Add the 3D Builds results and what to check when you build, link the wiring guide |
| 3.2.0   | 2026-12-27 | Add the strength check with its results and limits, update the hardware and the budget |
| 3.1.2   | 2026-12-27 | Point to the complete parts list and update the budget |
| 3.1.1   | 2026-12-27 | Add print settings for the loaded parts |
| 3.1.0   | 2026-12-27 | Add movement limits, assembly animation, clip-in boards and the new checks; switch to the linear microphones |
| 3.0.0   | 2026-12-27 | Rewrite in English, add the online simulator and assembly order |
| 2.0.0   | 2026-12-27 | Restructure for GitHub, document hardware choices, servo risks and voice settings |
| 1.0.2   | 2026-12-27 | Add balayage.py |
| 1.0.1   | 2026-12-27 | Remove springs from the physics command, add garde.py |
| 1.0.0   | 2026-12-27 | Initialize document |
