# Aluna

Aluna is a second body for Luxo, in aluminium sheet: aluminium + *luna*, the moon. It keeps the servos, the joints, the electronics and the printed base of Luxo, and replaces the arms, the head and the top of the base.

**This is a design study. It has never been built, and the files are not ready to send to a laser cutter.** See [what is missing](#what-is-missing).

See it in the [simulator](https://gheop.github.io/luxo/#smooth/cone): pick a pattern in the **Body** menu and a head in the **Head** menu.

- 6 patterns: smooth, bubbles, gradient, cells, wave, triangles.
- 4 heads: rolled cone, bent petals, moon (two flat discs) and printed cone.

## Build the parts

You need [uv](https://docs.astral.sh/uv/). Aluna reuses parts of Luxo: build those first.

```sh
cd cad
uv run python fetch_models.py
uv run python export.py
uv run --with numpy --with shapely python ../aluna/build.py
```

The parts go to `aluna/.cache`, as BREP and STL files. Add a number after `build.py` to change the number of processes (4 by default).

Check that no part hits another one, for one pattern and one head:

```sh
uv run --with numpy --with manifold3d --with trimesh --with networkx --with shapely python ../aluna/clashes.py bubbles moon
```

The pairs it lists are wires drawn against each other and parts that touch.

Update the simulator, with Blender and Node.js:

```sh
blender -b -P blender/scene.py -- aluna
npx @gltf-transform/cli meshopt ../aluna/.cache/raw.glb ../simulator/aluna.glb
```

## Files

| File | Contents |
|------|----------|
| `sheets.py` | Parts shared by every version: column, head plates, base, screws |
| `patterns.py` | The 6 patterns, on the arms, the fork and the rolled cone |
| `heads.py` | Petals, moon and printed cone |
| `build.py` | Builds all the parts and `simulator/aluna.json` |
| `clashes.py` | Looks for parts that hit each other, on 67 poses |

## What is missing

- Flat patterns of the bent parts, with the bend allowance of the workshop.
- The tabs that hold the rolled cone, on its flat pattern.
- The agreement of the workshop on the two U-shaped parts, and on the M2 countersinks: many are less than 2 mm from another hole.
- Assembly steps.

## README changelog

| Version | Date       | Changes |
|---------|------------|---------|
| 1.0.0   | 2027-01-01 | Describe the study, its files and what is missing |
