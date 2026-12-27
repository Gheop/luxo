# Contenus tiers

La licence MIT du dépôt ne couvre pas les éléments suivants.

| Élément | Origine | Licence |
|---------|---------|---------|
| `animations/gestes.json`, `simulateur/gestes.json` | [autonomous-ai/physical-ai](https://github.com/autonomous-ai/physical-ai), `os/crates/body/src/clips/data.rs`. Modifié : pas de servo convertis en degrés, axes réordonnés | [Apache-2.0](Apache-2.0-physical-ai.txt) |
| `cao/composants/*.brep` | Même dépôt, `lamp.stp`. Modifié : 5 composants extraits de l'assemblage | [Apache-2.0](Apache-2.0-physical-ai.txt) |
| Raspberry Pi 5 dans `simulateur/lampe.glb` | [Raspberry Pi Ltd](https://datasheets.raspberrypi.com/rpi5/RaspberryPi5-step.zip). Modifié : maillage simplifié | [MIT](MIT-raspberry-pi.txt) |
| Servo ST3215 et carte reSpeaker Flex dans `simulateur/lampe.glb` | Modèles publics de Waveshare et Seeed. Modifié : maillages simplifiés | Non précisée par les fabricants |

Les entraxes des bras et la hauteur de l'épaule reprennent aussi ceux de la lampe d'Autonomous.

## README changelog

| Version | Date       | Changes             |
|---------|------------|---------------------|
| 1.0.0   | 2026-12-27 | Initialize document |
