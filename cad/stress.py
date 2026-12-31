"""Strength of the printed parts, by finite elements.

    uv run --with gmsh --with scikit-fem --with pyamg --with trimesh python stress.py [PART...]

Each part is held where its screws or its servo hold it, and loaded with the worst effort it can meet:
a servo at stall, or the lamp lifted by the head. Walls are solid, the infill is a softer and weaker core.
The result is a safety factor: under 2.5, the part needs more material. Screws hold with their heads only, and
a part can lean on what it is screwed to, but cannot pull on it. Material values are assumptions for
printed PETG, not measurements. Long-term creep, heat and repeated shocks are not covered.
"""

import math
import sys
import time

import gmsh
import numpy as np
import pyamg
import trimesh
from build123d import export_brep
from scipy.spatial import cKDTree
from skfem import Basis, BilinearForm, ElementTetP0, ElementTetP2, ElementVector, FacetBasis, LinearForm, MeshTet
from skfem.helpers import ddot, dot, eye, sym_grad, trace

import lamp as l

E, NU = 1800.0, 0.38                          # MPa
IN_LAYER, ACROSS, SHEAR = 40.0, 20.0, 15.0    # MPa: tension along the layers, tension that peels them apart, shear between them
STALL = 2940.0                                # N·mm: 30 kg·cm, an ST3215 that pushes against a wall. The software caps it at 60 %.
LIFT = 45.0                                   # N: the whole lamp picked up by the head, with a jerk of 1 g
KNOCK = 20.0                                  # N: a hand that bumps into the part
ENOUGH = 2.5                                  # efforts come back thousands of times
SNAP = 1.0                                    # mm: how far a hook bends
TMP = l.HERE / ".cache" / "stress"
X, Y, Z = np.eye(3)


def near(points, r, lo=-1e9, hi=1e9, axis=2):
    """Surfaces of the screw holes: within r of an axis through one of the points, between lo and hi."""
    o = [k for k in range(3) if k != axis]
    return lambda p: np.any([np.hypot(p[o[0]] - a, p[o[1]] - b) < r for a, b in points], 0) & (p[axis] > lo) & (p[axis] < hi)


def walls(axis, at, tol=0.08, **limits):
    """Flat walls at ± `at` along an axis; limits such as x=(0, 30)."""
    def f(p):
        k = np.abs(np.abs(p[axis]) - at) < tol
        for n, (a, b) in limits.items():
            k &= (p["xyz".index(n)] > a) & (p["xyz".index(n)] < b)
        return k
    return f


def shifted(f, dx=0.0, dz=0.0):
    return lambda p: f(np.array([p[0] - dx, p[1], p[2] - dz]))


def seats(points, *levels, axis=2):
    """Rings under the screw heads."""
    f = near(points, 3.25, axis=axis)
    return lambda p: f(p) & np.any([np.abs(p[axis] - z) < 0.05 for z in levels], 0)


def force(where, vector):
    return ("force", where, np.array(vector, float))


def couple(where, axis, centre, value):
    """A torque that a servo or a hub applies by pushing on walls: it never pulls.

    centre is the middle of the pocket, not the shaft: the body pushes one way at one end and the other way at the
    other end. Around the shaft, it would only push at the far end, and the part would look far too strong.
    """
    return ("couple", where, np.array(axis, float), np.array(centre, float), value)


def twist(where, axis, centre, value):
    """A torque carried by screws."""
    return ("twist", where, np.array(axis, float), np.array(centre, float), value)


ZE, ZH, LU, LL = l.SHOULDER[1], l.Z_HEAD, l.L_UPPER, l.L_LOWER
P, PC = l.S_WIDTH / 2 + l.PAD, l.S_WIDTH / 2 + l.GAP     # pads of the servo pockets, walls of the cradle
SQ = l.SQUARE / 2 + 0.1
CRADLE = [(x, y) for x in (-42, 43) for y in (-12, 12)]
BOLTS, BOLTS45 = l.bolt_circle(), l.bolt_circle(phase=45)


def square(at):
    a, b = walls(0, SQ, z=(-7, 7)), walls(2, SQ, x=(-7, 7))
    return shifted(lambda p: (a(p) | b(p)) & (np.abs(p[1]) > l.Y_CHEEK + 0.5), at)


def plain_shell():
    holes, l.vents = l.vents, lambda: [(l.cyl_z(0.1, 200, 201), 0.1)]     # 217 small holes, far from the loads, would only slow the mesh
    try:
        return l.base_shell()
    finally:
        l.vents = holes


def clip_tip(at, half):
    """End of a clip of the bottom plate, in the frame of that clip."""
    (o, _, _), a = at.position, math.radians(at.orientation.Z)
    oy = at.position.Y

    def f(p):
        x, y = p[0] - o, p[1] - oy
        return (np.abs(-x * math.sin(a) + y * math.cos(a)) < half) & (p[2] > l.Z_CLIP + 1) & (x * math.cos(a) + y * math.sin(a) > 24)
    return f, -np.array([math.cos(a), math.sin(a), 0.0])


def speaker_tip(p):
    a = np.degrees(np.arctan2(p[1] - l.SPEAKER[1], p[0] - l.SPEAKER[0]))
    return (np.abs(a - l.FINGERS[0] - l.FINGER + 6) < 6) & (p[2] > l.Z_RIM + 1.1) & (np.hypot(p[0] - l.SPEAKER[0], p[1] - l.SPEAKER[1]) < 30)


def prong(p):
    return (p[1] > 1.5) & (p[2] > l.Z_COLLAR)


def hook_tip(p):
    (x, y), (_, oy), top, w = l.HOOKS[0]
    return (abs(p[0] - x) < w / 2) & (np.abs(p[1] - y) < 2.5) & (p[2] > top + 0.05)




def around(teeth, half, r0, r1, x0, x1):
    """Contact faces of the teeth of a bayonet, or of what they lean on: angles, distance from the optical axis, x."""
    def f(p):
        a, r = np.degrees(np.arctan2(p[2] - ZH, p[1])), np.hypot(p[1], p[2] - ZH)
        return np.any([np.abs((a - t + 180) % 360 - 180) < half for t in teeth], 0) & (r > r0) & (r < r1) & (p[0] > x0) & (p[0] < x1)
    return f


def lean45(where, level):
    """Only the 45° faces, where x + r is constant."""
    return lambda p: where(p) & (np.abs(p[0] + np.hypot(p[1], p[2] - ZH) - level) < 0.06)


SHADE = lean45(around(l.SHADE_TEETH, 13, 27.3, 28.7, 10.8, 12.6), 39.8)          # under the lip of the rear shell
SHADE_TEETH = lean45(around(l.SHADE_TEETH, 14, 27.1, 28.7, 10.8, 12.6), 39.65)
PLATE_TEETH = lean45(around(l.PLATE_TEETH, 7, 52.5, 54.8, 56.2, 58.5), 111.0)
SHADE_ARM, PLATE_ARM = around((54,), 5, 24.7, 27.4, 12, 13), around((58.5,), 4, 54.9, 57.5, 58, 59)
thrust = lambda p: (np.abs(p[2] - l.Z_THRUST) < 0.05) & (np.hypot(p[0], p[1]) < l.R_CUP + 0.1)      # noqa: E731
seam = lambda p: np.abs(p[0] - l.X_SEAM) < 0.05                                                      # noqa: E731
arm_root = walls(2, P, x=(-10, 35))
arm_wrist = shifted(walls(2, l.S_WIDTH / 2 + 0.15, x=(-35, 10)), LU)


WRIST_POCKET = (LU - (l.WRIST_END + l.S_REAR) / 2, 0, 0)


def wrist_screws(p):
    """Holes of the 4 M2 screws. They are not opposite each other: the servo is not symmetrical."""
    a, b = [near([(LU - x, z) for z in (-10.2, 10.2)], 1.35, axis=1, **side) for x, side in ((29.0, {"lo": 15}), (32.75, {"hi": -15}))]
    return a(p) | b(p)


# part: (shape, layers stacked along, walls in mm, stiffness of the infill against solid, mesh size, held at, {case: loads})
SOLID, LIGHT = (2.1, 0.30), (1.7, 0.12)       # 5 walls and 50 % infill, 4 walls and 25 %
PARTS = {
    "base_shell": (plain_shell, Z, LIGHT, 5.0, lambda p: p[2] < l.Z_BOTTOM + 3.01, {
        "microphone clip bent": [("bend", lambda p: (np.abs(p[1] - 33) < 3.1) & (p[2] < l.Z_MICS - 5.6) & (p[2] > 35) & (p[0] < 86.5), -X, l.MIC_BITE)],
        "100 N on the turntable": [force(thrust, -100 * Z)],
        "lifted by the arm": [force(near(CRADLE, 2.2, lo=46), LIFT * Z)],
        "base servo at stall": [twist(near(CRADLE, 2.2, lo=46), Z, (0, 0, 0), STALL)]}),
    "yaw_cradle": (l.yaw_cradle, Z, LIGHT, 3.0, seats(CRADLE, l.Z_THRUST - 8, l.Z_THRUST - 7), {
        "base servo at stall": [couple(walls(1, PC, x=(-10, 35)), Z, (12.5, 0, 0), STALL)],
        "lifted by the arm": [force(lambda p: (np.abs(p[2] - (l.Z_THRUST - l.FACE_LEFT - 16.5)) < 0.05), -LIFT * Z)]}),
    "column": (l.column, Z, LIGHT, 4.0, seats(BOLTS, l.Z_DECK - 3.4), {
        "shoulder servo at stall": [couple(walls(0, P, z=(ZE - 35, ZE + 10)), Y, (0, 0, ZE - 12.5), STALL)],
        "lifted by the arm": [force(lambda p: (np.abs(np.hypot(p[0], p[2] - ZE) - l.RE - 0.05) < 0.1), LIFT * Z)],
        "pushed sideways at the head": [force(lambda p: (np.abs(np.hypot(p[0], p[2] - ZE) - l.RE - 0.05) < 0.1), KNOCK * Y),
                                        twist(lambda p: (np.abs(np.hypot(p[0], p[2] - ZE) - l.RE - 0.05) < 0.1), X, (0, 0, ZE), -KNOCK * 230)]}),
    "lower_arm": (l.lower_arm, Y, SOLID, 4.0, square(LL), {
        "shoulder servo at stall": [couple(square(0), Y, (0, 0, 0), STALL)],
        "pushed sideways at the head": [force(square(0), KNOCK * Y), twist(square(0), X, (0, 0, 0), KNOCK * 200)]}),
    "hub": (l.hub, Y, SOLID, 1.6, seats(BOLTS45, l.FACE_LEFT + l.HUB_GRIP, axis=1), {
        "servo at stall": [couple(lambda p: (walls(0, l.SQUARE / 2, z=(-7, 7))(p) | walls(2, l.SQUARE / 2, x=(-7, 7))(p)) & (p[1] > 25), Y, (0, 0, 0), STALL / 2)]}),
    "upper_arm": (l.upper_arm, Y, LIGHT, 4.0, arm_root, {
        "wrist servo at stall": [couple(arm_wrist, Y, WRIST_POCKET, STALL)],
        "same, half of it on the M2 screws": [couple(arm_wrist, Y, WRIST_POCKET, STALL / 2), twist(wrist_screws, Y, (LU - 30.9, 0, 0), STALL / 2)],
        "elbow servo at stall": [force(arm_wrist, STALL / LU * Z)],
        "pushed sideways at the head": [force(arm_wrist, KNOCK * Y), twist(arm_wrist, X, (LU, 0, 0), KNOCK * 62)]}),
    "elbow_pocket": (l.upper_arm, Y, LIGHT, 4.0, arm_wrist, {
        "elbow servo at stall": [couple(arm_root, Y, (12.5, 0, 0), STALL)]}),
    "neck": (l.neck, X, SOLID, 2.0, seats(BOLTS45, l.FACE_LEFT + l.NECK_GRIP, -l.FACE - l.NECK_GRIP, axis=1), {
        "wrist servo at stall": [force(lambda p: p[2] > l.Z_HEAD_HORN - 0.01, STALL / l.Z_HEAD_HORN * X)],
        "head servo at stall": [twist(near(BOLTS45, 1.8, lo=l.Z_HEAD_HORN - 5.5), Z, (0, 0, 0), STALL)],
        "lifted by the head": [force(near(BOLTS45, 3.2, lo=l.Z_HEAD_HORN - 5.6, hi=l.Z_HEAD_HORN - 5.4), LIFT * Z)],
        "pushed sideways": [force(lambda p: p[2] > l.Z_HEAD_HORN - 0.01, KNOCK * Y)]}),
    "head_rear": (l.head_rear, X, LIGHT, 3.0, walls(1, 12.6, x=(-35.2, 10)), {
        "head servo at stall": [twist(SHADE, Z, (0, 0, ZH), STALL)],
        "shade bumped at the rim": [force(SHADE, KNOCK * Z + KNOCK * 2 * X), force(lambda p: seam(p) & (p[2] < ZH - 20), -KNOCK * 2 * X)]}),
    "lampshade": (lambda: l.lampshade(bare=True), X, LIGHT, 5.0, SHADE_TEETH, {
        "arm lifted": [("bend", SHADE_ARM, X, 1.6)],
        "pulled by a wire": [force(lambda p: p[0] > 84.5, 20 * X)],
        "bumped at the rim": [force(lambda p: (p[0] > 82) & (p[2] < ZH - 70), KNOCK * Z)],
        "lifted by the rim": [force(lambda p: (p[0] > 82) & (p[2] > ZH + 70), LIFT * Z)]}),
    "light_plate": (lambda: l.light_plate(bare=True), X, LIGHT, 2.5, PLATE_TEETH, {
        "arm lifted": [("bend", PLATE_ARM, X, 1.35)],
        "camera finger bent": [("bend", lambda p: (p[0] < l.X_CAMERA - 3.1) & (p[2] - ZH > 2) & (p[2] - ZH < 8.1) & (p[1] > 18), Y, 0.85)],
        "10 N on the camera": [force(lambda p: (np.abs(p[0] - l.X_CAMERA) < 0.02), 10 * X)]}),
    "bottom_plate": (lambda: l.bottom_plate(bare=True), Z, LIGHT, 5.0, lambda p: near(l.FEET, 8)(p) & (p[2] < l.Z_BOTTOM + 0.01), {
        "corner clip bent": [("bend", *clip_tip(l.corners()[3], 6), l.CLIP_BITE)],
        "speaker clip bent": [("bend", speaker_tip, X, l.SPEAKER_BITE)],
        "side clip bent": [("bend", *clip_tip(l.sides()[0], 6), l.CLIP_BITE)],
        "dropped 5 g on the ballast": [force(lambda p: (np.abs(p[2] - l.Z_BOTTOM - 3) < 0.02) & (np.abs(np.abs(p[1]) - 57.5) < 20), -27 * Z)],
        "hook bent to clip a board": [("bend", hook_tip, np.array([0.0, l.HOOKS[0][1][1], 0.0]), SNAP)]}),
    "foot": (l.foot, X, SOLID, 1.0, lambda p: p[2] < 0.31, {
        "prong bent": [("bend", prong, -Y, 0.75)]}),
    "wrist_cap": (l.wrist_cap, Y, LIGHT, 2.5, lambda p: (p[0] < LU - l.WRIST_END - 0.5) & (np.abs(p[2]) > 12), {
        "bumped": [force(lambda p: p[0] > LU + 15, -KNOCK * Z)]}),
}

LEANS = {                                     # surfaces that rest on a horn, a bearing, the deck or the rear shell
    "lampshade": lambda p: seam(p) & (np.hypot(p[1], p[2] - ZH) > 27.6),
    "column": lambda p: (np.abs(p[2] - l.Z_THRUST - 0.02) < 0.01) | ((np.abs(p[2] - l.Z_THRUST - l.H_THRUST) < 0.05) & (np.hypot(p[0], p[1]) < 32.5)),
    "yaw_cradle": lambda p: np.abs(p[2] - l.Z_THRUST + 3.1) < 0.02,
    "neck": lambda p: ((np.abs(p[1] - l.FACE_LEFT - 0.05) < 0.02) | (np.abs(p[1] + l.FACE + 0.05) < 0.02)) & (np.hypot(p[0], p[2]) < 9.6),
}


def tetrahedra(file, size):
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setNumber("General.NumThreads", 4)
    gmsh.model.occ.importShapes(str(file))
    gmsh.model.occ.synchronize()
    for k, v in {"MeshSizeMax": size, "MeshSizeMin": size / 4, "MeshSizeFromCurvature": 9, "Algorithm3D": 10}.items():
        gmsh.option.setNumber(f"Mesh.{k}", v)
    for finer in (1, 0.8, 0.65):                                      # a mesh sometimes fails on a thin edge: try again with smaller elements
        gmsh.option.setNumber("Mesh.MeshSizeMax", size * finer)
        try:
            gmsh.model.mesh.generate(3)
            break
        except Exception:  # noqa: BLE001
            gmsh.model.mesh.clear()
    else:
        sys.exit(f"no mesh for {file.name}")
    gmsh.model.mesh.optimize("Netgen")
    tag, xyz, _ = gmsh.model.mesh.getNodes()
    index = np.zeros(int(tag.max()) + 1, int)
    index[tag.astype(int)] = np.arange(len(tag))
    t = index[gmsh.model.mesh.getElementsByType(4)[1].astype(int)]
    gmsh.finalize()
    used, t = np.unique(t, return_inverse=True)
    return MeshTet(xyz.reshape(-1, 3)[used].T, t.reshape(-1, 4).T)


@BilinearForm
def stiffness(u, v, w):
    lam, mu = E * NU / (1 + NU) / (1 - 2 * NU), E / 2 / (1 + NU)
    e = sym_grad(u)
    return w.core * ddot(2 * mu * e + lam * eye(trace(e), 3), sym_grad(v))


@BilinearForm
def lean(u, v, w):
    return w.on * dot(u, w.n) * dot(v, w.n)


@LinearForm
def push(v, w):
    return sum(w[f"t{k}"] * v[k] for k in range(3))


def traction(m, elem, load):
    """Load vector of one load; the total force or torque is exact whatever the mesh."""
    kind, where, *a = load
    facets = m.facets_satisfying(where, boundaries_only=True)
    assert len(facets), "no surface found for this load"
    fb = FacetBasis(m, elem, facets=facets, intorder=3)
    x, dx, n = np.asarray(fb.global_coordinates()), fb.dx, np.asarray(fb.normals)
    if kind in ("force", "bend"):
        t = np.multiply.outer(a[0], np.ones_like(dx)) / dx.sum()
    else:
        axis, centre, value = a
        r = x - centre[:, None, None]
        if kind == "couple":                                          # pressure, only where the turning servo pushes the wall
            lever = np.einsum("i,i...->...", axis, np.cross(r, n, axis=0))
            t = n * np.maximum(lever * np.sign(value), 0) ** 4        # a servo has some play: it pushes with its edges
        else:
            t = np.cross(axis[:, None, None] * np.ones_like(r), r, axis=0)
        t = t * abs(value) / abs(np.einsum("i,i...->...", axis, np.cross(r, t, axis=0)) * dx).sum() * (1 if kind == "couple" else np.sign(value))
    return push.assemble(fb, t0=t[0], t1=t[1], t2=t[2]), fb


def safety(name, only=""):
    build, layers, (wall, core), size, held, cases = PARTS[name]
    clock = time.time()
    TMP.mkdir(parents=True, exist_ok=True)
    export_brep(build(), TMP / f"{name}.brep")
    m = tetrahedra(TMP / f"{name}.brep", size)
    elem = ElementVector(ElementTetP2())
    b, b0 = Basis(m, elem, intorder=2), Basis(m, ElementTetP0(), intorder=2)
    c = m.p[:, m.t].mean(1).T
    skin = trimesh.Trimesh(m.p.T, m.facets[:, m.boundary_facets()].T, process=False)
    depth = cKDTree(trimesh.sample.sample_surface_even(skin, 150000, seed=1)[0]).query(c)[0]
    strength = np.where(depth < wall, 1.0, core)
    k = stiffness.assemble(b, core=b0.interpolate(strength))
    fixed = m.facets_satisfying(held, boundaries_only=True)
    assert len(fixed), "nothing holds this part"
    free = b.complement_dofs(b.get_dofs(fixed))
    x = b.doflocs[:, free]
    o, i = np.zeros(len(free)), np.ones(len(free))
    comp = np.arange(len(free)) % 3
    modes = np.stack([i * (comp == a) for a in range(3)]
                     + [np.choose(comp, [o, -x[2], x[1]]), np.choose(comp, [x[2], o, -x[0]]), np.choose(comp, [-x[1], x[0], o])], 1)
    prepare = lambda a: pyamg.smoothed_aggregation_solver(a[free][:, free].tobsr((3, 3)), B=modes, max_coarse=300)      # noqa: E731
    solver = prepare(k)
    rest = FacetBasis(m, elem, facets=m.facets_satisfying(LEANS[name], boundaries_only=True), intorder=3) if name in LEANS else None
    assert rest is None or rest.nelems, "nothing to lean on"
    volume = np.abs(b.dx.sum(1))
    # Average over 1 mm: a printed part does not feel the infinite stress of a perfectly sharp corner
    hold = cKDTree(m.p[:, m.facets[:, fixed]].mean(1).T).query(c)[0]
    tree = cKDTree(c)
    worst = np.inf
    print(f"{name}: {m.nelements} elements, {b.N} unknowns")
    for case, loads in cases.items():
        if only not in case:
            continue
        parts = [traction(m, elem, q) for q in loads]
        f = sum(p[0] for p in parts)
        u, on, s_case = b.zeros(), None, solver
        for _ in range(8):
            r = []
            u[free] = s_case.solve(f[free], x0=u[free], tol=1e-6, accel="cg", maxiter=3000, residuals=r)
            assert r[-1] < 1e-4 * np.linalg.norm(f[free]), "the solver did not converge"
            if rest is None:
                break
            push_in = (np.einsum("i...,i...->...", np.asarray(rest.interpolate(u)), np.asarray(rest.normals)) * rest.dx).sum(1) > 0
            if on is not None and (push_in != on).mean() < 0.02:
                break
            on = push_in
            s_case = prepare(k + E * lean.assemble(rest, on=np.repeat(on[:, None], rest.dx.shape[1], 1).astype(float)))
        if loads[0][0] == "bend":                                     # scale the force so that the tip moves by the asked distance
            tip = parts[0][1].get_dofs(m.facets_satisfying(loads[0][1], boundaries_only=True)).all()
            u *= loads[0][3] / np.abs(u[tip]).max()
        e = np.asarray(sym_grad(b.interpolate(u))).mean(-1)
        lam, mu = E * NU / (1 + NU) / (1 - 2 * NU), E / 2 / (1 + NU)
        s = 2 * mu * e + lam * np.einsum("ij,k->ijk", np.eye(3), np.trace(e))
        # stress in the solid material; the core carries less but breaks in the same proportion
        top = np.linalg.eigvalsh(np.moveaxis(s, -1, 0))[:, 2]
        on = np.einsum("ijk,j->ik", s, layers)
        peel = np.einsum("ik,i->k", on, layers)
        slide = np.sqrt(np.maximum((on**2).sum(0) - peel**2, 0))
        use = np.stack([top / IN_LAYER, peel / ACROSS, slide / SHEAR])
        q = np.where(hold > 0.5)[0]
        q = q[np.argsort(-use[:, q].max(0))[:400]]
        near_ = tree.query_ball_point(c[q], 1.0)
        mean = np.array([(use[:, j] * volume[j]).sum(1) / volume[j].sum() for j in near_])
        a, way = np.unravel_index(mean.argmax(), mean.shape)
        sf = 1 / mean[a, way]
        worst = min(worst, sf)
        why = ("tension", "layers peeled apart", "layers sheared")[way]
        print(f"   {case:30} safety {min(sf, 99):5.1f}   bends {np.abs(u).max():5.2f} mm   {why} at {c[q[a]].round(0).astype(int).tolist()}{'' if sf >= ENOUGH else '   TOO WEAK'}")
    print(f"   {time.time() - clock:.0f} s", flush=True)
    return worst


if __name__ == "__main__":
    asked = [a.partition(":")[::2] for a in sys.argv[1:]] or [(n, "") for n in PARTS]         # PART or PART:WORDS OF THE CASE
    unknown = [n for n, _ in asked if n not in PARTS] + [w for n, w in asked if n in PARTS and not any(w in c for c in PARTS[n][-1])]
    if unknown:
        sys.exit(f"no test for {', '.join(unknown)}; choose from {', '.join(PARTS)}")
    results = {n: safety(n, w) for n, w in asked}
    print("weakest first: " + ", ".join(f"{n} {s:.1f}" for n, s in sorted(results.items(), key=lambda r: r[1])))
    sys.exit(int(min(results.values()) < ENOUGH))
