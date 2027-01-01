"""The 6 patterns of Aluna: openings of the arms, the fork and the rolled shade."""

import math

import numpy as np
from build123d import Axis, Circle, RectangleRounded, Sketch, Vector, extrude, make_face, revolve
from shapely import contains, distance, points
from shapely.affinity import scale
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import unary_union, voronoi_diagram

import sheets as s
from sheets import FORK_TOP, IN_L, IN_R, LL, LU, M2, M3, OUT_Y, R_LOW, R_SINK, R_UP, T, X_BULK, ZH, Plane, Polyline, Pos, Rot, block, cut, cyl_x, disc, horn, hull, tri, xz

NAMES = ["smooth", "bubbles", "gradient", "cells", "wave", "triangles"]
TOLERANCE = .07


def capsule(x0, x1, r):
    return LineString([(x0, 0), (x1, 0)]).buffer(r, 64)


def round_(x, y, r):
    return Point(x, y).buffer(r, 24)


def pack(z, rmax, rmin=1.5, gap=2.4, step=.5):
    """The largest circle that fits, then the next one, and so on; symmetrical about the x axis. rmax may depend on x."""
    z = z & scale(z, 1, -1, origin=(0, 0))                            # the circles are mirrored: the zone must be free on both sides
    x0, _, x1, y1 = z.bounds
    X, Y = [g.ravel() for g in np.meshgrid(np.arange(x0, x1, step), np.arange(0, y1, step))]
    P = points(X, Y)
    d, cap, out = np.where(contains(z, P), distance(z.boundary, P), 0), np.array([rmax(x) if callable(rmax) else rmax for x in X]), []
    while True:
        r = np.minimum(d, cap)
        r = np.where((Y > 0) & (Y < r + gap / 2), np.maximum(Y - gap / 2, 0), r)
        k = int(np.argmax(r))
        if r[k] < rmin:
            return out
        for side in ((1, -1) if Y[k] > 0 else (1,)):
            out.append((float(X[k]), float(side * Y[k]), float(r[k])))
            d = np.minimum(d, np.hypot(X - X[k], Y - side * Y[k]) - r[k] - gap)
        d = np.maximum(d, 0)


def soften(g, r, smallest=14):
    """Polygons with rounded corners, without the crumbs."""
    g = g.buffer(-r, 24).buffer(r, 24).simplify(TOLERANCE)
    return [w for w in getattr(g, "geoms", [g]) if w.area > smallest]


def honeycomb(z, area, bar, seed, r=2.0):
    """Irregular cells of about `area` mm², separated by bars."""
    R = np.random.default_rng(seed)
    x0, y0, x1, y1 = z.bounds
    n, pts = max(2, round(z.area / area)), []
    while len(pts) < n:
        p = R.uniform((x0, y0), (x1, y1))
        if z.contains(Point(p)):
            pts.append(p)
    around = box(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
    for _ in range(4):
        cells = [c & z for c in voronoi_diagram(MultiPoint(pts), envelope=around).geoms]
        pts = [(c.centroid if c.centroid.within(z) else c.representative_point()).coords[0] for c in cells if c.area > 1]
    return [q for c in voronoi_diagram(MultiPoint(pts), envelope=around).geoms for q in soften(c.buffer(-bar / 2) & z, r)]


def openings(name, z, rmax=13, fading=None, bar=3.0, wave=(34, 55, 15.4), seed=5, area=190):
    """Openings in the zone z: (x, y, r) for a circle, or a shapely polygon."""
    if name == "smooth":
        return []
    if name == "bubbles":
        return pack(z, rmax)
    if name == "gradient":
        return pack(z, fading)
    if name == "cells":
        return honeycomb(z, area, bar, seed)
    x = np.linspace(z.bounds[0] - 20, z.bounds[2] + 20, 500)
    c, period, a = wave
    return soften(z - LineString(np.c_[x, a * np.cos(2 * math.pi * (x - c) / period)]).buffer((bar + 1) / 2), 2.0)


def faces(found):
    return [disc(q[2], q[0], q[1]) if isinstance(q, tuple) else make_face(Polyline(*list(q.exterior.coords)[:-1], close=True)) for q in found]


# --- Arm plates ----------------------------------------------------------------------------------------
SMOOTH_RODS = [(34, 15.2, 2.5), (LL - 48, 15.2, 2.5), (34, -14.8, 4), (LL - 54, -14.8, 4)]      # x, z, radius: thicker in front of the sleeve


def reinforce(f, outline, holes):
    """Metal under the countersunk heads, where an opening comes too close to the hole."""
    for _, R, x, y in holes:
        f += disc(R, x, y) & outline
    return cut(f, [disc(r, x, y) for r, _, x, y in holes])


def lower_plate(name):
    outline, screws = hull((R_LOW, 0), (R_LOW, LL)), horn() + horn(LL)
    if name == "triangles":
        f = cut(cut(outline, s.warren(9.5, LL - 9.5, 15.6, 4, 5.2)), screws + [disc(M3, *q) for q in s.LOW_RODS])
        return reinforce(f, outline, [(M3, R_SINK, *q) for q in s.LOW_RODS])
    z = capsule(0, LL, 19 - 3.6) - unary_union([round_(0, 0, 12.6), round_(LL, 0, 12.6)] + [round_(*q, R_SINK + .15) for q in s.LOW_RODS])
    o = openings(name, z, 13, lambda x: max(1.5, 13.5 - 11 * abs(x - 16) / 105))
    return cut(cut(outline, faces(o)), screws + [disc(M3, *q[:2]) for q in (SMOOTH_RODS if name == "smooth" else s.LOW_RODS)])


def upper_plate(name, side):
    xs = (8.3, 29.0) if side > 0 else (8.3, 32.8)
    screws, outline = [(x, y) for u in xs for x in (u, LU - u) for y in (-10.2, 10.2)], hull((R_UP, 2), (R_UP, LU - 2))
    windows = [] if side > 0 else [22.5, LU - 22.5]                     # the back of the servo sticks out by 1.6 mm: window of 15 × 18.6
    if name == "triangles":
        f = cut(outline, s.servo_side(side) + s.servo_side(side, LU, -1))
        f = cut(cut(f, s.warren(30.5, LU - 30.5, 15.0, 2, 4.2, 2.0)), [disc(M3, *q) for q in s.UP_RODS])
        f = cut(reinforce(f, outline, [(M3, R_SINK, *q) for q in s.UP_RODS] + [(M2, 3.95, *q) for q in screws]), [disc(10.1), disc(10.1, LU)])
        return f - Sketch(children=[Pos(x, 0) * RectangleRounded(15, 18.6, 1.2) for x in windows]) if windows else f
    z = capsule(2, LU - 2, 17.6 - 3.2) - unary_union([round_(0, 0, 13), round_(LU, 0, 13)] + [round_(*q, 4.1) for q in screws] + [round_(*q, R_SINK + .15) for q in s.UP_RODS])
    for x in windows:
        z = z - box(x - 7.5, -9.3, x + 7.5, 9.3).buffer(2.6)
    o = openings(name, z, 11.5, lambda x: max(1.5, 11.5 - 9 * abs(x - 14) / 75), wave=(LU / 2, 40, 13.5), seed=3, area=130)
    return cut(cut(outline, faces(o)), [disc(10.1), disc(10.1, LU)] + [disc(M2, *q) for q in screws] + [disc(M3, *q) for q in s.UP_RODS] + [Pos(x, 0) * RectangleRounded(15, 18.6, 1.2) for x in windows])


def fork(name):
    u = s.fork()
    if name == "triangles":
        return u - xz(tri([(-13, 10.5), (13, 10.5), (0, 43)], 6.5, 2.0), -30, 60)
    z = Polygon([(10.6, -12), (FORK_TOP - 4, -12), (FORK_TOP - 4, 12), (10.6, 12)]) & Polygon([(0, -12), (FORK_TOP, -11), (FORK_TOP, 11), (0, 12)]).buffer(-3.2) - round_(0, 0, 12.4)
    for f in faces(openings(name, z, 6.4, lambda x: max(1.4, 7 - .17 * (x - 10)), wave=(16, 20, 7), seed=2, area=70, bar=2.6)):
        u -= Pos(0, 50, 0) * Rot(90, 0, 0) * extrude(Rot(0, 0, 90) * f, 100)          # x of the pattern = z of the fork
    return u


# --- Rolled shade ----------------------------------------------------------------------------------------
CONE = ((X_BULK + T + .05, 33.6), (85.0, 80.6))                        # (x, radius) at both ends
RAYS = 9
(X0, R0), (X1, R1) = CONE
TILT, SLANT = math.atan2(R1 - R0, X1 - X0), math.hypot(X1 - X0, R1 - R0)
OUTWARDS = Vector(-math.sin(TILT), 0, math.cos(TILT))


def triangles_on_cone(c):
    s0, s1 = 3.0, 43.0                                                 # pierced band, behind the LED plate
    for k in range(2 * RAYS):
        w, ra, rb = math.pi / RAYS, R0 + s0 * math.sin(TILT), R0 + s1 * math.sin(TILT)
        t = tri([(s0, -w * ra), (s0, w * ra), (s1, 0)] if k % 2 == 0 else [(s1, -w * rb), (s1, w * rb), (s0, 0)], 6.0, 2.0)
        mid = Plane(origin=(X0, 0, R0), x_dir=(math.cos(TILT), 0, math.sin(TILT)), z_dir=OUTWARDS)
        c -= Pos(0, 0, ZH) * Rot(360 * k / (2 * RAYS), 0, 0) * (mid * extrude(t, 9, both=True) & block(0, 90, -60, 60, 5, 90))
    return c


def ring_sector(ra, rb, t, n=80):
    a = np.linspace(-t / 2, t / 2, n)
    return Polygon([(ra * math.cos(q), ra * math.sin(q)) for q in a] + [(rb * math.cos(q), rb * math.sin(q)) for q in a[::-1]])


def unrolled(name):
    """Openings drawn on the cone laid flat."""
    sa = math.sin(TILT)
    r0, total = R0 / sa, 2 * math.pi * sa
    w = total / RAYS
    if name == "wave":
        a = np.linspace(-total / 2, total / 2, 1200)
        r = r0 + 23 + 21 * np.cos(RAYS * 2 * math.pi * a / total)
        return soften(ring_sector(r0 + 3, r0 + 43, total * .995, 400) - LineString(np.c_[r * np.cos(a), r * np.sin(a)]).buffer(2.3), 2.2)
    edges = [LineString([(0, 0), (200 * math.cos(k * w / 2), 200 * math.sin(k * w / 2))]).buffer(1.3) for k in (-1, 1)]
    z = ring_sector(r0 + 3, r0 + 43, w).buffer(-.01) - unary_union(edges)
    sector, out = openings(name, z, 9, lambda x: max(1.5, 1.5 + .22 * (r0 + 43 - x)), seed=4, area=150), []
    for k in range(RAYS):
        t = (k - (RAYS - 1) / 2) * w
        turn = lambda x, y: (math.cos(t) * x - math.sin(t) * y, math.sin(t) * x + math.cos(t) * y)  # noqa: E731, B023
        out += [(*turn(*q[:2]), q[2]) if isinstance(q, tuple) else Polygon([turn(x, y) for x, y in q.exterior.coords]) for q in sector]
    return out


def shade(name):
    """Rolled cone: the pattern is drawn on the flat sheet, then carried over opening by opening."""
    sa, ca, n = math.sin(TILT), math.cos(TILT), OUTWARDS
    c = Pos(0, 0, ZH) * revolve(make_face(Polyline((X0, R0), (X1, R1), (X1 + sa, R1 - n.Z), (X0 + sa, R0 - n.Z), close=True)), Axis.X)
    if name == "triangles":
        c = triangles_on_cone(c)
    for q in [] if name == "triangles" else unrolled(name):
        cx, cy = q[:2] if isinstance(q, tuple) else q.centroid.coords[0]
        r = math.hypot(cx, cy)
        phi, rc = math.atan2(cy, cx) / sa, r * sa
        pl = Plane(origin=(X0 + (r - R0 / sa) * ca, 0, rc), x_dir=(ca, 0, sa), z_dir=n)
        if isinstance(q, tuple):
            f, h = Circle(q[2]), q[2]
        else:
            pts = []
            for x, y in list(q.exterior.coords)[:-1]:
                R, d = math.hypot(x, y), math.atan2(y, x) / sa - phi
                pts.append(((R - r) - R * sa * (1 - math.cos(d)) * sa, R * sa * math.sin(d)))
            f, h = make_face(Polyline(*pts, close=True)), max(abs(t) for _, t in pts)
        before = c.volume
        c -= Pos(0, 0, ZH) * Rot(-math.degrees(phi), 0, 0) * (pl * extrude(f, h * h / 2 / (rc - h / 2) + 1.6, both=True))
        assert 0 < before - c.volume < 900, (name, before, c.volume)
    for a in (45, 135, 225, 315):                                      # tabs folded in, screwed in front of the bulkhead
        c += Pos(0, 0, ZH) * Rot(a, 0, 0) * (block(X0, X0 + 1, -5, 5, 23.5, 33.9) - cyl_x(M2, 20, 40, 0, 27.5))
    return c


def parts(name):
    """Parts that change with the pattern: name -> (frame, material, shape, heads)."""
    rods = SMOOTH_RODS if name == "smooth" else [(*q, 2.5) for q in s.LOW_RODS]
    low, flat = s.rod_screws(rods), lower_plate(name)
    return {"lower_left": ("shoulder", "alu", xz(flat, OUT_Y) - s.sinks(low), None), "lower_right": ("shoulder", "alu", xz(flat, -OUT_Y - T) - s.sinks(low), None),
            "upper_left": ("elbow", "alu", xz(upper_plate(name, 1), IN_L) - s.sinks(s.joint_screws("elbow")), None),
            "upper_right": ("elbow", "alu", xz(upper_plate(name, -1), IN_R) - s.sinks(s.joint_screws("elbow")), None),
            "lower_rods": ("shoulder", "steel", s.group(s.rod(x, z, -OUT_Y, OUT_Y, r) for x, z, r in rods), None),
            "x_screws_lower_rods": ("shoulder", "steel", s.heads_of(low), None),
            "fork": ("wrist", "alu", fork(name), None), "lampshade": ("roll", "alu", shade(name), ("cone",))}
