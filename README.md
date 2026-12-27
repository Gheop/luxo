# Luxo

Une lampe de bureau à 5 axes qui écoute, répond et bouge, inspirée de Luxo Jr. Tout se fabrique avec une imprimante 3D et des pièces du commerce. Les IA tournent chez toi : rien ne part dans le cloud.

![La lampe tournée vers l'avant, anneau allumé](images/heros.webp)

| Dressée | Mécanique visible |
|---|---|
| ![La lampe dressée, bras haut à la verticale](images/dressee.webp) | ![La lampe en transparence, avec servos, roulements et cartes](images/transparent.webp) |

## Où en est le projet

| Partie | État |
|--------|------|
| Corps (CAO) | Conçu et vérifié par le calcul. Rien n'est encore imprimé |
| Simulateur 3D | Utilisable |
| Voix | Prototype utilisable, les gestes s'affichent à l'écran |
| Pilotage des servos, caméra, lumière | À faire |

## Essayer le simulateur

Il montre la lampe, ses gestes, sa lumière et sa mécanique en transparence. Il faut une connexion internet : Three.js vient d'un CDN.

```sh
git clone https://github.com/Gheop/luxo.git
cd luxo
python3 -m http.server -d simulateur 8137
```

Ouvre ensuite <http://localhost:8137>.

## Parler à la lampe

Il te faut [uv](https://docs.astral.sh/uv/), PipeWire et une machine avec [Ollama](https://ollama.com). L'oreille et la voix viennent de [causette](https://github.com/Gheop/causette), à cloner à côté de ce dépôt.

```sh
git clone https://github.com/Gheop/causette.git ../causette
cd voix
uv run luxo
```

Dis « Luxo » pour l'appeler. Ajoute `--clavier` pour écrire au lieu de parler, `--erreurs` pour garder les messages d'erreur à l'écran, `--config FICHIER` pour lire d'autres réglages.

Les réglages sont dans `voix/luxo.toml`, tous facultatifs :

| Réglage | Défaut | Rôle |
|---------|--------|------|
| `hote` | `skynet.local` | Machine qui fait tourner Ollama, jointe par ssh avec une clé. `""` : Ollama local |
| `modele` | `qwen3:14b` | Modèle Ollama |
| `nom` | `Luxo` | Nom de la lampe |
| `surnoms` | `["luxo", "la lampe"]` | Mots qui la réveillent, erreurs de transcription comprises |
| `attention_s` | `25` | Secondes pendant lesquelles elle répond sans qu'on redise son nom |
| `mic`, `haut_parleur` | `""` | Périphériques PipeWire. `""` : ceux par défaut |
| `silence_ms` | `700` | Silence qui termine une phrase |

## Matériel

Liste complète, prix et pièges : [ACHATS.md](ACHATS.md). Compter environ 431 € plus le port, sans le Raspberry Pi 5 ni l'imprimante.

| Fonction | Pièce |
|----------|-------|
| 5 axes (base, épaule, coude, poignet, tête) | Servos ST3215 en 12 V, 30 kg·cm au maximum, 10 en continu |
| Commande des servos | Waveshare Bus Servo Adapter (A) |
| Calcul embarqué | Raspberry Pi 5 |
| Micro | reSpeaker Flex XVF3800 Circular-4 |
| Caméra | Arducam B0200, USB |
| Lumière | 32 LED WS2812B derrière un anneau bombé imprimé |
| Haut-parleur | Visaton FRS 5, 8 Ω |

### Pourquoi ces servos, et ce qui reste à prouver

La lampe demande 6,9 kg·cm à l'épaule et 6,6 au coude pendant les gestes, 11,3 en butée (calcul de `physique.py`). Le projet part donc sur des ST3215, les moins chers à couvrir ce besoin. Quatre points restent à juger sur pièces :

| Risque | Ce qu'on sait | Parade |
|--------|---------------|--------|
| Bruit | 60 ± 5 dB à 30 cm selon la [fiche de la version 7,4 V](https://core-electronics.com.au/attachments/uploads/sts3215-smart-servo-datasheet-translated.pdf). Rien trouvé pour la 12 V | Mouvements lents, départs et arrêts adoucis |
| Saccades à basse vitesse | [Un essai](https://industrialmonitordirect.com/blogs/knowledgebase/tuning-sts3215-p-coefficient-to-fix-so-101-servo-judder) passe de 43 à presque 0 par balayage avec un gain P de 16 au lieu de 32 | Même réglage, qui assouplit un peu l'articulation |
| Jeu | [Mesuré à 0,87°](https://robonine.com/testing-of-feetech-sts3215-servomotor-backlash-repeatability-and-torque/), annoncé à 0,5° | Le poids de la tête en rattrape une partie au coude, pas sur la base |
| Chauffe | 48 °C avec 15 kg·cm tenus, 71 °C après près de 2 h de va-et-vient (même essai) | PETG pour la lampe finale : le PLA ramollit vers 55 à 60 °C |

D'où l'ordre d'achat : 2 servos et le micro d'abord, les 3 autres si le bruit et la fluidité conviennent.

Servos gardés en référence, à tester si les ST3215 déçoivent, du plus au moins intéressant :

| Servo | Prix pièce | À savoir |
|-------|-----------:|---------|
| [Waveshare ST3235](https://www.waveshare.com/st3235-servo.htm) | 41,99 $ | Boîtier alu, mais même capteur, même vitesse et même force que le [ST3215](https://www.waveshare.com/st3215-servo.htm). Le premier à essayer, trous de fixation à vérifier |
| [Feetech HL-3915](https://www.seeedstudio.com/Feetech-HLS3915M-C001-Servo-p-6661.html) | 40 $ | 4,5 kg·cm en continu : trop faible pour l'épaule et le coude |
| [Dynamixel XL430](https://www.generationrobots.com/en/402823-dynamixel-xl430-w250-t-servomotor.html) | 36 € | Trop juste au coude, supports à redessiner |
| Dynamixel XC430, XM430 | 132 à 327 € | Hors budget pour 5 axes |

## Imprimer

Les pièces sont dans `cao/stl/`, prévues pour un plateau de 250 × 210 mm. Le PLA suffit pour les essais. Aucune n'a encore été imprimée : commence par une articulation pour régler le jeu.

## Modifier la mécanique

Toutes les cotes sont dans `cao/lampe.py` ([build123d](https://github.com/gumyr/build123d), en mm). `cao/lampe.step` s'ouvre dans FreeCAD. Depuis `cao/` :

```sh
uv run python telecharge.py         # une seule fois : modèles 3D des fabricants
uv run python exporte.py            # stl/ pour l'impression, lampe.step pour FreeCAD
```

Vérifie ensuite que rien ne se touche :

```sh
uv run python verifie.py tout       # chevauchements : gestes et butées
uv run python verifie.py grille     # chevauchements : poses intermédiaires
uv run python garde.py              # distance tête-socle, échoue sous 5 mm
uv run --with python-fcl --with trimesh python balayage.py   # collisions sur des poses au hasard
uv run python physique.py           # couples et stabilité
```

Pour mettre à jour le simulateur, avec Blender et Node.js :

```sh
uv run python mecanique.py
blender -b -P blender/scene.py -- rendus
npx @gltf-transform/cli meshopt ../simulateur/brut.glb ../simulateur/lampe.glb
cp mecanique.json ../simulateur/
```

`blender/scene.py` écrit aussi `blender/lampe.blend`, où chaque articulation se pose à la main.

## Licence

[MIT](LICENSE). Les entraxes, les gestes et plusieurs modèles de composants viennent de [physical-ai](https://github.com/autonomous-ai/physical-ai) d'Autonomous (Apache-2.0) : détail dans [licences/](licences/README.md).

Projet personnel, sans lien avec Pixar, Luxo ni Autonomous.

## README changelog

| Version | Date       | Changes             |
|---------|------------|---------------------|
| 2.0.0   | 2026-12-27 | Restructure for GitHub, document hardware choices, servo risks and voice settings |
| 1.0.2   | 2026-12-27 | Add balayage.py |
| 1.0.1   | 2026-12-27 | Remove springs from the physics command, add garde.py |
| 1.0.0   | 2026-12-27 | Initialize document |
