"""Choreography of the lamp: writes gestures.json, here and next to the simulator.

    uv run --with numpy python compose.py

A gesture is a set of tracks, each a list of (second, value). They say what the head does, not what the servos do:
    turn   the whole lamp turns, degrees, + to its left
    x, z   the head moves forwards and up, mm
    nod    the head looks down, degrees
    look   the head alone turns, degrees, + to its left
    glow   brightness of the ring; a short dip is a blink
    say    (second, length, first note, last note, shape, vowels): see sounds.py
Three habits make it readable: the eyes leave before the body, a move starts with a small one the other way, and
it ends with a hold. Values are offsets from the pose that the lamp is in.
"""

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MECH = json.loads((HERE.parent / "simulator" / "mechanics.json").read_text())
AXES = ["yaw", "shoulder", "elbow", "wrist", "roll"]
STEP = 0.04
L1, L2 = MECH["joints"]["elbow"][1][0], MECH["joints"]["wrist"][1][0]
A1, A2 = -MECH["joints"]["shoulder"][3], MECH["joints"]["wrist"][3]
X0 = L1 * math.cos(math.radians(A1)) + L2 * math.cos(math.radians(A2))
Z0 = L1 * math.sin(math.radians(A1)) + L2 * math.sin(math.radians(A2))


def blink(*times):
    return [k for t in times for k in ((t, 1), (t + 0.06, 0.05), (t + 0.12, 0.05), (t + 0.22, 1))]


def beats(period, values, start=0.0, rest=True):
    """One value per beat, then back to rest."""
    k = [(0, 0)] + [(start + (i + 1) * period, v) for i, v in enumerate(values)]
    return k + [(k[-1][0] + period, 0)] if rest else k


GESTURES = {
    # Two clear nods. The first is the larger one, as when somebody means it.
    "nod": dict(
        nod=[(0, 0), (.2, -12), (.55, 34), (.90, -8), (1.22, 24), (1.65, 0)], z=[(0, 0), (.2, 10), (.55, -22), (.90, 6), (1.22, -14), (1.65, 0)],
        x=[(0, 0), (.55, 12), (.90, 0), (1.22, 8), (1.65, 0)], glow=blink(.48),
        say=[(.28, .18, 2, 7, "/", "ua"), (.92, .24, 7, 12, "/", "ai")]),
    # The head turns, the body hardly follows. Eyes down at the end: sorry.
    "headshake": dict(
        look=[(0, 0), (.32, 34), (.72, -34), (1.1, 26), (1.45, -14), (1.8, 0)], turn=[(0, 0), (.4, 6), (.8, -6), (1.2, 4), (1.8, 0)],
        nod=[(0, 0), (.3, 5), (1.45, 9), (1.8, 6), (2.2, 0)], z=[(0, 0), (.4, -8), (1.5, -12), (2.2, 0)], glow=blink(.65),
        say=[(.12, .26, 5, 1, "/", "ao"), (.58, .26, 3, -2, "/", "ao"), (1.05, .34, 0, -6, "~", "uo")]),
    # Pops up, then waves with the head.
    "greeting": dict(
        z=[(0, 0), (.22, -20), (.7, 38), (2.0, 34), (2.6, 0)], nod=[(0, 0), (.22, 10), (.7, -14), (1.9, -10), (2.2, 14), (2.7, 0)],
        look=[(0, 0), (.75, 0), (1.0, 26), (1.3, -26), (1.6, 26), (1.95, 0)], turn=[(0, 0), (1.0, 5), (1.3, -5), (1.6, 5), (2.0, 0)],
        x=[(0, 0), (.7, 12), (2.0, 10), (2.7, 0)], glow=[(0, 1), (.2, .6), (.6, 1.5), (1.2, 1), *blink(2.1)],
        say=[(.25, .30, -2, 10, "/", "ui"), (.72, .12, 7, 9, "^", "a"), (.95, .14, 12, 12, "^", "i"), (1.25, .14, 7, 7, "^", "o"), (1.52, .34, 12, 16, "~", "ai")]),
    # Notices, goes and looks closer from one side, then from the other.
    "curious": dict(
        look=[(0, 0), (.3, 30), (1.25, 24), (1.65, -28), (2.5, -22), (3.0, 0)], turn=[(0, 0), (.25, 0), (.8, 10), (1.3, 10), (1.95, -12), (2.5, -12), (3.1, 0)],
        x=[(0, 0), (.3, -8), (.9, 34), (1.3, 34), (1.9, 46), (2.5, 46), (3.1, 0)], z=[(0, 0), (.9, -14), (1.3, -14), (1.9, 10), (2.5, 10), (3.1, 0)],
        nod=[(0, 0), (.3, -10), (.9, 12), (1.3, 12), (1.9, -2), (2.5, -2), (3.1, 0)], glow=[*blink(.95), (1.7, 1), (2.0, 1.35), (2.6, 1.35), (3.0, 1)],
        say=[(.12, .20, 0, 7, "/", "uo"), (.85, .10, 5, 6, "^", "u"), (1.02, .10, 5, 6, "^", "u"), (1.65, .42, 2, 14, "/", "uai")]),
    # Bounces from side to side, chin up.
    "happy": dict(
        z=[(0, 0), (.18, -18), (.48, 30), (.78, -8), (1.08, 34), (1.38, -8), (1.68, 38), (2.1, 20), (2.6, 0)],
        turn=[(0, 0), (.48, 14), (1.08, -14), (1.68, 10), (2.3, 0)], look=[(0, 0), (.40, 20), (1.0, -20), (1.6, 14), (2.2, 0)],
        nod=[(0, 0), (.18, 10), (.48, -14), (.78, 4), (1.08, -14), (1.38, 4), (1.68, -18), (2.1, -12), (2.6, 0)], glow=[(0, 1), (.5, 1.5), (.8, 1), (1.1, 1.5), (1.4, 1), (1.7, 1.6), (2.6, 1)],
        say=[(.22, .14, 0, 4, "^", "a"), (.42, .14, 4, 9, "/", "ai"), (.80, .14, 4, 7, "^", "a"), (1.0, .16, 9, 14, "/", "ai"), (1.42, .10, 9, 9, "^", "o"), (1.56, .52, 12, 19, "t", "ai")]),
    # Head thrown back, shaking.
    "laugh": dict(
        nod=[(0, 0), (.15, 8), (.52, -24), (.70, -15), (.88, -26), (1.06, -16), (1.24, -26), (1.42, -16), (1.60, -24), (2.0, 10), (2.6, 0)],
        z=[(0, 0), (.15, -12), (.5, 18), (.68, 6), (.86, 20), (1.04, 7), (1.22, 20), (1.40, 7), (1.58, 18), (2.02, -14), (2.6, 0)],
        x=[(0, 0), (.6, -14), (1.6, -14), (2.05, 6), (2.6, 0)], look=[(0, 0), (1.6, 0), (1.95, 12), (2.4, 0)], glow=[(0, 1), (.5, 1.4), (.68, .9), (.86, 1.4), (1.04, .9), (1.22, 1.4), (1.4, .9), (1.58, 1.4), (2.4, 1)],
        say=[(.30, .13, 5, 9, "^", "a"), (.48, .10, 9, 5, "/", "a"), (.66, .10, 11, 7, "/", "a"), (.84, .10, 12, 7, "/", "a"), (1.02, .10, 11, 6, "/", "a"), (1.20, .10, 9, 4, "/", "a"), (1.38, .10, 7, 3, "/", "a"), (1.80, .30, 0, 6, "~", "ou")]),
    # Turns away and down, then one glance back. And away again.
    "shy": dict(
        look=[(0, 0), (.4, -42), (1.4, -44), (1.7, -6), (2.15, -6), (2.4, -40), (2.9, -40), (3.5, 0)], turn=[(0, 0), (.15, 0), (.8, -16), (2.9, -18), (3.6, 0)],
        nod=[(0, 0), (.6, 30), (1.4, 30), (1.7, 16), (2.15, 16), (2.4, 32), (2.9, 32), (3.5, 0)], z=[(0, 0), (.7, -34), (2.9, -40), (3.6, 0)], x=[(0, 0), (.7, -14), (2.9, -14), (3.6, 0)],
        glow=[(0, 1), (.6, .45), (1.5, .45), (1.75, .8), *[(t + .001, v * .8) for t, v in blink(1.85)], (2.4, .4), (2.9, .4), (3.5, 1)],
        say=[(.25, .24, 6, 2, "~", "uo"), (1.72, .12, 7, 9, "^", "i"), (2.30, .34, 5, -1, "~", "iu")]),
    # A cat after a nap: down and forward, then all the way up, a shiver, and relax.
    "stretching": dict(
        z=[(0, 0), (1.0, -44), (1.3, -44), (2.5, 54), (3.3, 58), (4.3, 0)], x=[(0, 0), (1.0, 38), (1.3, 38), (2.5, -4), (3.3, -4), (4.3, 0)],
        nod=[(0, 0), (1.0, 6), (1.3, 4), (2.4, -26), (3.3, -28), (3.7, 14), (4.3, 0)], look=[(0, 0), (2.55, 0), (2.65, 7), (2.75, -7), (2.85, 7), (2.95, -7), (3.05, 0), (3.6, 16), (4.2, 0)],
        glow=[(0, .6), (1.2, .3), (2.5, 1.5), (3.3, 1.5), (3.6, .9), (4.3, 1)],
        say=[(.35, .80, -5, -2, "~", "uo"), (1.45, 1.35, -5, 12, "~", "oai"), (3.30, .55, 7, -5, "/", "ao")]),
    # Yes sir: one short, dry nod.
    "acknowledge": dict(
        nod=[(0, 0), (.16, -10), (.45, 28), (.85, 0)], z=[(0, 0), (.16, 12), (.45, -14), (.85, 0)], glow=[(0, 1), (.35, 1), (.42, 1.6), (.8, 1)],
        say=[(.18, .08, 7, 7, "^", "i"), (.30, .14, 12, 12, "^", "i")]),
    # Leans over you, sways slowly.
    "caring": dict(
        x=[(0, 0), (.9, 30), (3.0, 30), (3.8, 0)], z=[(0, 0), (.9, -30), (3.0, -30), (3.8, 0)], nod=[(0, 0), (.9, 16), (2.0, 12), (3.0, 18), (3.8, 0)],
        look=[(0, 0), (.6, 14), (1.5, -12), (2.3, 12), (3.0, -4), (3.7, 0)], turn=[(0, 0), (1.0, 5), (1.8, -5), (2.6, 4), (3.6, 0)], glow=[(0, 1), (.9, .7), *[(t + .001, v * .7) for t, v in blink(1.8)], (3.0, .75), (3.8, 1)],
        say=[(.45, .55, 0, 5, "~", "uo"), (1.45, .50, 7, 4, "~", "ou"), (2.35, .75, 4, 0, "~", "uo")]),
    # Down and back in one go, frozen, wide open. Then a careful look.
    "surprised": dict(
        z=[(0, 0), (.10, -5), (.45, 46), (1.5, 44), (2.2, 6), (2.7, 0)], x=[(0, 0), (.45, -30), (1.5, -28), (2.1, 16), (2.7, 0)], nod=[(0, 0), (.10, 6), (.42, -20), (1.5, -18), (2.1, 8), (2.7, 0)],
        glow=[(0, 1), (.15, .2), (.35, 1.8), (1.0, 1.6), *[(t + .001, v * 1.4) for t, v in blink(1.25)], (2.0, 1.2), (2.6, 1)],
        say=[(.12, .34, 0, 19, "/", "ui"), (1.35, .10, 7, 8, "^", "o"), (1.75, .30, 4, 11, "/", "uo")]),
    # Looks left, looks right, does not get it, tilts back.
    "confused": dict(
        look=[(0, 0), (.4, 36), (.8, 34), (1.25, -36), (1.7, -34), (2.1, 12), (2.7, 0)], nod=[(0, 0), (.4, 10), (.8, 12), (1.25, -8), (1.7, -10), (2.1, 14), (2.35, 14), (2.8, 0)],
        turn=[(0, 0), (.5, 5), (1.35, -6), (2.7, 0)], x=[(0, 0), (.4, 8), (1.3, -16), (2.1, -18), (2.8, 0)], z=[(0, 0), (.4, -10), (1.3, 12), (2.1, -4), (2.8, 0)], glow=[(0, 1), *blink(.85), *blink(1.75), *blink(2.02)],
        say=[(.15, .22, 2, 6, "/", "uo"), (.95, .22, 7, 1, "/", "ae"), (1.50, .10, 3, 3, "^", "u"), (1.68, .10, -1, -1, "^", "u"), (2.02, .36, 0, 9, "/", "uai")]),
    # Sinks, wakes with a start, sinks for good.
    "sleepy": dict(
        z=[(0, 0), (1.7, -36), (1.95, -36), (2.25, 0), (2.7, -4), (4.6, -56), (5.6, -56), (6.8, 0)], x=[(0, 0), (1.7, -4), (4.6, -10), (5.6, -10), (6.8, 0)],
        nod=[(0, 0), (1.7, 32), (1.95, 32), (2.25, -6), (2.7, 0), (4.6, 40), (5.6, 40), (6.8, 0)], look=[(0, 0), (2.25, 0), (2.5, 14), (2.9, 0), (4.6, 10), (5.6, 10), (6.8, 0)],
        glow=[(0, 1), (1.7, .15), (2.0, .15), (2.2, 1.1), (2.7, .8), (4.4, .05), (5.7, .05), (6.8, 1)],
        say=[(.50, 1.05, 2, -7, "~", "ao"), (2.02, .14, 0, 9, "/", "ui"), (3.10, 1.25, 0, -12, "~", "ou"), (4.75, .70, -10, -9, "h", "m")]),
    # Cannot keep still.
    "excited": dict(
        turn=[(0, 0), (.35, 12), (.75, -12), (1.15, 12), (1.55, -12), (2.3, 0)], look=[(0, 0), (.28, 26), (.64, -26), (1.0, 26), (1.36, -26), (1.8, 0)],
        z=[(0, 0), (.16, -14), (.38, 28), (.58, 6), (.80, 32), (1.0, 8), (1.22, 36), (1.44, 10), (1.72, 48), (2.1, 40), (2.7, 0)], nod=[(0, 0), (.38, -10), (.58, 4), (.80, -10), (1.0, 4), (1.22, -10), (1.44, 4), (1.72, -18), (2.1, -14), (2.7, 0)],
        glow=beats(.18, [1.6, .8] * 5, rest=False)[1:] + [(2.4, 1)],
        say=[(.15, .42, 4, 9, "*", "ia"), (.66, .12, 7, 12, "/", "ai"), (.86, .12, 9, 14, "/", "ai"), (1.06, .12, 11, 16, "/", "ai"), (1.30, .40, 12, 14, "*", "ia"), (1.76, .40, 12, 21, "t", "i")]),
    # Sweeps the room in steps, like a radar.
    "scanning": dict(
        look=[(0, 0), (.6, 50), (1.0, 50), (1.35, 25), (1.7, 25), (2.05, 0), (2.4, 0), (2.75, -25), (3.1, -25), (3.45, -50), (3.9, -50), (4.6, 0)], turn=[(0, 0), (.8, 18), (1.0, 18), (3.6, -18), (3.9, -18), (4.7, 0)],
        z=[(0, 0), (.7, 26), (3.9, 26), (4.7, 0)], x=[(0, 0), (.7, 14), (3.9, 14), (4.7, 0)], nod=[(0, 0), (.7, 2), (1.7, 10), (2.4, 0), (3.1, 10), (3.9, 2), (4.7, 0)], glow=[(0, 1), (.7, 1.4), (3.9, 1.4), (4.6, 1)],
        say=[(.95, .10, 9, 9, "^", "i"), (1.65, .10, 9, 9, "^", "i"), (2.35, .10, 9, 9, "^", "i"), (3.05, .10, 9, 9, "^", "i"), (3.80, .12, 12, 12, "^", "i"), (3.98, .30, 7, 14, "/", "ui")]),
    # Leans in, holds, small nods to say "go on".
    "listening": dict(
        x=[(0, 0), (.5, 26), (3.2, 26), (3.9, 0)], z=[(0, 0), (.5, -6), (3.2, -6), (3.9, 0)], look=[(0, 0), (.35, 20), (1.9, 20), (2.3, 12), (3.2, 14), (3.8, 0)], turn=[(0, 0), (.6, -8), (3.2, -8), (3.9, 0)],
        nod=[(0, 0), (.5, 4), (1.3, 4), (1.5, 12), (1.75, 4), (2.6, 4), (2.8, 12), (3.05, 4), (3.8, 0)], glow=[(0, 1), (.5, 1.25), *[(t + .001, v * 1.25) for t, v in blink(1.0)], (3.2, 1.25), (3.8, 1)],
        say=[(.20, .20, 2, 9, "/", "uo"), (1.45, .12, 0, 2, "h", "m"), (2.75, .12, 0, 2, "h", "m")]),
    # Shrinks back, trembles, peeks out.
    "scared": dict(
        x=[(0, 0), (.4, -26), (2.2, -28), (3.0, 0)], z=[(0, 0), (.4, -40), (2.2, -40), (3.0, 0)], nod=[(0, 0), (.4, 16), (1.5, 18), (1.8, 0), (2.2, 0), (2.5, 6), (3.0, 0)],
        look=[(0, 0), (.35, -22)] + [(.5 + i * .09, -22 + (5 if i % 2 else -5)) for i in range(11)] + [(1.75, 14), (2.05, 14), (2.3, -14), (2.9, 0)], turn=[(0, 0), (.5, -10), (2.3, -10), (3.0, 0)],
        glow=[(0, 1), (.1, 1.6), (.4, .3)] + [(.5 + i * .09, .5 if i % 2 else .25) for i in range(11)] + [(1.8, .7), (2.3, .7), (3.0, 1)],
        say=[(.05, .24, 14, 5, "/", "ia"), (.50, .85, 7, 6, "t", "iu"), (1.72, .16, 2, 6, "^", "u"), (2.25, .16, 0, 4, "^", "u")]),
    # Looks up and away, ponders, comes back: got it!
    "thinking": dict(
        look=[(0, 0), (.6, 34), (1.7, 30), (2.3, -20), (3.1, -20), (3.4, 0)], nod=[(0, 0), (.6, -22), (1.7, -24), (2.3, -16), (3.0, -18), (3.42, 10), (4.0, 0)],
        z=[(0, 0), (.7, 10), (2.95, 6), (3.4, 28), (4.1, 0)], x=[(0, 0), (.7, -12), (3.0, -12), (3.5, 6), (4.1, 0)], turn=[(0, 0), (.8, 6), (1.8, 6), (2.5, -5), (3.5, 0)],
        glow=[(0, 1), (.6, .5), (1.2, .9), (1.8, .5), (2.4, .9), (3.0, .45), (3.3, 1.8), (4.0, 1)],
        say=[(.40, .50, -3, -1, "h", "m"), (1.35, .10, 2, 2, "^", "o"), (1.60, .10, 4, 4, "^", "o"), (1.85, .10, 1, 1, "^", "o"), (2.35, .45, -1, 1, "h", "m"), (3.14, .10, 7, 7, "^", "a"), (3.26, .30, 12, 19, "/", "ai")]),
    # Deflates with a sigh, a slow look around at floor level.
    "sad": dict(
        z=[(0, 0), (.3, 8), (1.5, -48), (3.4, -52), (4.4, 0)], x=[(0, 0), (1.5, -6), (3.4, -6), (4.4, 0)], nod=[(0, 0), (.3, -5), (1.5, 38), (3.4, 40), (4.4, 0)],
        look=[(0, 0), (1.6, 0), (2.2, -18), (3.0, 14), (3.5, 0)], glow=[(0, 1), (1.5, .3), *[(t + .001, v * .3) for t, v in blink(2.4)], (3.4, .3), (4.4, 1)],
        say=[(.30, .95, 4, -7, "~", "ao"), (1.70, .28, -3, -5, "~", "uo"), (2.25, .75, -2, -10, "~", "ou")]),
    # Grows, chin up, poses for the crowd.
    "proud": dict(
        z=[(0, 0), (.2, -14), (.9, 46), (2.6, 48), (3.3, 0)], x=[(0, 0), (.9, -18), (2.6, -18), (3.3, 0)], nod=[(0, 0), (.2, 8), (.9, -22), (2.6, -20), (3.3, 0)],
        look=[(0, 0), (1.0, 0), (1.45, 32), (1.8, 32), (2.25, -32), (2.6, -32), (3.2, 0)], glow=[(0, 1), (.9, 1.6), (2.6, 1.6), (3.3, 1)],
        say=[(.22, .14, 0, 0, "^", "a"), (.40, .14, 5, 5, "^", "a"), (.58, .50, 9, 12, "~", "ai"), (1.45, .12, 7, 7, "^", "o"), (1.62, .60, 12, 12, "t", "ai")]),
    # --- Dances: the body keeps the beat, the head plays with it
    "dance_chill": dict(
        turn=beats(.75, [14, -14, 14, -14, 14, -14, 14, -14]), look=beats(.75, [-18, 18, -18, 18, -18, 18, -18, 18], -.12), z=beats(.375, [-12, 8] * 8), nod=beats(.375, [9, -5] * 8, -.05),
        glow=[(0, 1)] + [(.375 + i * .75 + d, v) for i in range(8) for d, v in ((0, 1.35), (.35, .85))] + [(6.75, 1)],
        say=[(.35 + i * .75, .20, n, n + (2 if i % 2 else 0), "^", v) for i, (n, v) in enumerate(zip([0, 3, 5, 3, 0, 3, 7, 5], "ouaouoai"))]),
    "dance_groove": dict(
        z=beats(.30, [-20, 10, -6, 14] * 5), nod=beats(.30, [18, -8, 6, -10] * 5, -.04), turn=beats(1.2, [16, -16, 16, -16, 0]), look=beats(.6, [22, -8, -22, 8] * 2 + [22, 0], .05), x=beats(.6, [12, -8] * 5),
        glow=[(0, 1)] + [(.3 + i * .6 + d, v) for i in range(10) for d, v in ((0, 1.5), (.28, .7))] + [(6.3, 1)],
        say=[(.28 + i * .3, .11 if i % 4 else .20, n, n, "^", "ao"[i % 2]) for i, n in enumerate([0, None, 3, 5, 0, None, 7, 5, 0, None, 3, 5, 10, 7, 5, 3, 0, 3, 5, 12]) if n is not None]),
    "dance_hype": dict(
        z=beats(.28, [-22, 24] * 10), nod=beats(.28, [14, -14] * 10), look=beats(.56, [32, -32] * 5), turn=beats(1.12, [18, -18, 18, -18, 18]),
        glow=[(0, 1)] + [(.28 + i * .28, 1.7 if i % 2 else .4) for i in range(20)] + [(6.2, 1)],
        say=[(.26 + i * 1.12 + d, .14, n + i % 2 * 2, n + i % 2 * 2 + 5, "/", "ai") for i in range(5) for d, n in ((0, 4), (.28, 7), (.56, 11))] + [(5.5, .6, 12, 21, "t", "ai")]),
    "dance_waltz": dict(
        turn=beats(1.35, [20, -20, 20, -20]), look=beats(1.35, [24, -24, 24, -24], -.18), z=beats(.45, [-20, 14, 22] * 4), x=beats(.45, [18, 0, -10] * 4), nod=beats(.45, [12, -4, -10] * 4),
        glow=[(0, 1)] + [(.45 + i * 1.35 + d, v) for i in range(4) for d, v in ((0, 1.4), (.7, .8))] + [(6, 1)],
        say=[(.42 + i * .45, .34 if i % 3 == 0 else .14, n, n, "~" if i % 3 == 0 else "^", "aou"[i % 3]) for i, n in enumerate([0, 7, 7, -1, 7, 7, 2, 9, 9, 7, 11, 12])]),
    "dance_jazz": dict(
        look=beats(.5, [-30, 0, 30, 30, -30, 0, 34, 34, 0, 0, -20, 20]), nod=beats(.25, [10, -4, 0, -4] * 6), z=beats(.5, [-16, 14, -16, 20, -16, 14, -24, 30, -10, 30, -16, 10]), turn=beats(1.0, [-12, 12, -14, 14, 0, -8]), x=beats(1.0, [12, -12, 14, -14, 16, 0]),
        glow=[(0, 1)] + [(.5 + i * .5 + d, v) for i in range(12) for d, v in ((0, 1.4), (.33, .7))] + [(6.5, 1)],
        say=[(.45 + t, d, a, b, s, v) for t, d, a, b, s, v in ((0, .22, 3, 5, "/", "ua"), (.34, .12, 7, 7, "^", "a"), (1.0, .30, 10, 9, "~", "ao"), (2.0, .16, 5, 7, "/", "ua"), (2.34, .12, 3, 3, "^", "o"), (2.67, .12, 0, 0, "^", "o"), (3.0, .45, -2, 3, "~", "uo"), (4.0, .40, 7, 12, "*", "ai"), (4.67, .12, 10, 10, "^", "a"), (5.0, .55, 12, 15, "~", "ai"))]),
    # Loops. Breathes, looks around now and then, blinks. The simulator plays it at 60 %.
    "idle": dict(
        z=[(i * 2.0, 0 if i % 2 == 0 else 9) for i in range(13)], nod=[(i * 2.0 + .3 * (0 < i < 12), 0 if i % 2 == 0 else -4) for i in range(13)],
        look=[(0, 0), (5, 0), (5.5, 24), (7.6, 22), (8.2, 0), (14, 0), (14.5, -30), (15.6, -30), (16.0, -10), (17.4, -10), (18, 0), (24, 0)],
        turn=[(0, 0), (5.3, 0), (6.2, 6), (7.8, 6), (8.8, 0), (14.3, 0), (15.2, -8), (17.2, -8), (18.4, 0), (24, 0)], x=[(0, 0), (14.4, 0), (15.2, 10), (17.0, 10), (18.2, 0), (24, 0)],
        glow=[*blink(2.6, 5.2, 9.7, 9.98, 14.2, 19.5), (24, 1)], say=[]),
}


def track(keys, t, rest=0.0):
    """Minimum-jerk moves from key to key: no jolt, whatever the durations."""
    keys = sorted(keys or [(0, rest)])
    keys = keys if keys[0][0] <= 0 else [(0, rest), *keys]
    out = np.full(len(t), float(keys[-1][1]))
    for (a, u), (b, v) in reversed(list(zip(keys, keys[1:]))):
        k = np.clip((t - a) / max(b - a, 1e-6), 0, 1)
        out = np.where(t < b, u + (v - u) * k**3 * (10 - 15 * k + 6 * k * k), out)
    return out


def joints(x, z, nod):
    """Servo angles that move the wrist by (x, z) and tilt the head by nod, from the standing pose."""
    x, z = X0 + x, Z0 + z
    r = np.minimum(np.hypot(x, z), L1 + L2 - 2)
    a = np.arctan2(z, x) + np.arccos((r * r + L1 * L1 - L2 * L2) / (2 * r * L1))
    b = np.arctan2(z - L1 * np.sin(a), x - L1 * np.cos(a))
    shoulder = A1 - np.degrees(a)
    elbow = A2 - np.degrees(b) - shoulder
    return shoulder, elbow, nod - shoulder - elbow


def sampled(g):
    end = max(k[-1][0] for n, k in g.items() if n not in ("say", "glow"))
    t = np.arange(0, end + STEP, STEP)
    s, e, w = joints(track(g.get("x"), t), track(g.get("z"), t), track(g.get("nod"), t))
    return np.stack([track(g.get("turn"), t), s, e, w, track(g.get("look"), t)], 1), track(g.get("glow"), t, 1.0)


if __name__ == "__main__":
    out, wrong = {}, []
    for name, g in GESTURES.items():
        q, glow = sampled(g)
        assert np.abs(q[-1]).max() < 0.01, f"{name} does not come back to rest"
        low, high = (np.array([MECH["limits"][a][k] for a in AXES]) for k in (0, 1))
        over = np.maximum(np.maximum(q - high, low - q), 0).max(0)
        if over.max() > 0:
            wrong.append(f"{name} goes past a limit: " + ", ".join(f"{a} by {o:.1f}°" for a, o in zip(AXES, over) if o > 0))
        out[name] = {"step_ms": round(STEP * 1000), "frames": [[round(float(v), 1) + 0.0 for v in f] for f in q], "glow": [round(float(v), 2) for v in glow]}
        v = np.abs(np.gradient(q, STEP, axis=0)).max(0)
        print(f"{name:13}{(len(q) - 1) * STEP:5.1f} s  " + "  ".join(f"{a} {lo:+.0f}/{hi:+.0f} {s:.0f}°/s" for a, lo, hi, s in zip(AXES, q.min(0), q.max(0), v)))
    if wrong:
        raise SystemExit("\n".join(wrong))
    text = json.dumps({"axes": AXES, "gestures": out}, separators=(",", ":"))
    for d in (HERE, HERE.parent / "simulator"):
        (d / "gestures.json").write_text(text)
    print(f"{len(text) // 1024} KB")
