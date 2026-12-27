"""Check every screw: does its shank pass, does its head sit, does its thread bite, can a screwdriver reach it?

    uv run python fasteners.py [NAME ...]
"""

import sys

from build123d import import_brep

import fittings as f
import lamp as l

CACHE = l.HERE / ".cache"
_parts = {}


def part(name):
    if name not in _parts:
        _parts[name] = import_brep(CACHE / f"{name}.brep")
    return _parts[name]


def volume(shape):
    return sum(s.volume for s in shape.solids()) if shape else 0


def share(tool, shapes):
    """Fraction of `tool` filled by the shapes."""
    return sum(volume(tool & s) for s in shapes) / tool.volume


def ring(p, d, r0, r1, a, b):
    return f.rod(p, d, r1, a, b) - f.rod(p, d, r0, a - 0.01, b + 0.01)


def check(name):
    frame, size, length, clamped, threaded, bite, at = f.joints()[name]
    r, core, rh, h = f.SIZES[size]
    clamped = [part(n) for n in ((clamped,) if isinstance(clamped, str) else clamped)]
    bad, bites = set(), []
    for p, d in at:
        sunk = size == "M3 countersunk"
        if not sunk and share(ring(p, d, r + 0.3, rh, 0.05, 0.45), clamped) < 0.6:
            bad.add("head has no seat")
        head = f.screw(size, length, p, d) - f.rod(p, d, r, 0, length) if sunk else f.rod(p, d, rh, -h, -0.05)
        if share(head, clamped) > 0.02:
            bad.add("head does not fit")
        if threaded.startswith("horn") or threaded == "x_servo_wrist":
            continue                                                  # threads in the servo: length checked in lamp.py
        target = [part(threaded)]
        outer = 2.1 if "insert" in size else r                        # an insert is Ø 4.2 and holds by its outside
        # Slice along the screw: a slice bites when plastic surrounds the thread (or the insert).
        n, step = 0, 0.5
        for i in range(int(length / step)):
            a = i * step
            if share(ring(p, d, outer, outer + 0.8, a, a + step), target) > 0.75 and share(f.rod(p, d, core, a, a + step), target) < 0.1:
                n += 1
        bites.append(n * step)
        if n * step < bite:
            bad.add(f"bites {n * step:.1f} mm, needs {bite}")
        shank = f.rod(p, d, r, 0.05, length)
        if "insert" in size and share(shank, target) > 0.02:
            bad.add("screw hits the bottom of its hole")
        elif share(f.rod(p, d, core, 0.05, length), target) > 0.02:
            bad.add("screw hits the bottom of its hole")
    print(f"{name:13}{len(at):3} × {size} × {length:<3} {'bite ' + str(min(bites)) + ' mm' if bites else 'in the servo':15} {'; '.join(sorted(bad)) or 'ok'}", flush=True)
    return bool(bad)


if __name__ == "__main__":
    assert l.HUB_GRIP + 2 <= 10 and l.NECK_GRIP + 2 <= 6, "hub or neck screws too short for the horns"
    sys.exit(int(any([check(n) for n in (sys.argv[1:] or f.joints())])))
