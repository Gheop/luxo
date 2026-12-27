# Third-party content

The repository's MIT licence does not cover the following items.

| Item | Origin | Licence |
|------|--------|---------|
| `animations/gestures.json`, `simulator/gestures.json` | [autonomous-ai/physical-ai](https://github.com/autonomous-ai/physical-ai), `os/crates/body/src/clips/data.rs`. Modified: servo steps converted to degrees, axes reordered | [Apache-2.0](Apache-2.0-physical-ai.txt) |
| `cad/components/*.brep`, and the same components in `simulator/lamp.glb` | Same repository, `lamp.stp`. Modified: 5 components extracted from the assembly | [Apache-2.0](Apache-2.0-physical-ai.txt) |
| Raspberry Pi 5 in `simulator/lamp.glb` | [Raspberry Pi Ltd](https://datasheets.raspberrypi.com/rpi5/RaspberryPi5-step.zip). Modified: simplified mesh | [MIT](MIT-raspberry-pi.txt) |
| ST3215 servo and reSpeaker Flex boards in `simulator/lamp.glb` | Public models from Waveshare and Seeed. Modified: simplified meshes | Not stated by the manufacturers |

The joint spacing of the arms and the shoulder height also match the Autonomous lamp.

## README changelog

| Version | Date       | Changes             |
|---------|------------|---------------------|
| 2.0.0   | 2026-12-27 | Rewrite in English |
| 1.0.0   | 2026-12-27 | Initialize document |
