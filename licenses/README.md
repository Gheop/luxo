# Third-party content

The repository's MIT licence does not cover the following items.

| Item | Origin | Licence |
|------|--------|---------|
| `cad/components/*.brep`, and the same components in `simulator/lamp.glb` | [autonomous-ai/physical-ai](https://github.com/autonomous-ai/physical-ai), `lamp.stp`. Modified: 5 components extracted from the assembly | [Apache-2.0](Apache-2.0-physical-ai.txt) |
| Raspberry Pi 5 in `simulator/lamp.glb` | [Raspberry Pi Ltd](https://datasheets.raspberrypi.com/rpi5/RaspberryPi5-step.zip). Modified: simplified mesh | [MIT](MIT-raspberry-pi.txt) |
| ST3215 servo and reSpeaker Flex boards in `simulator/lamp.glb` | Public models from Waveshare and Seeed. Modified: simplified meshes | Not stated by the manufacturers |

The joint spacing of the arms and the shoulder height also match the Autonomous lamp.

## README changelog

| Version | Date       | Changes             |
|---------|------------|---------------------|
| 2.1.0   | 2026-12-28 | Remove the gestures: the project now has its own |
| 2.0.0   | 2026-12-27 | Rewrite in English |
| 1.0.0   | 2026-12-27 | Initialize document |
