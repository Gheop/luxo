"""Voices of the lamp: turns the "say" track of each gesture into short sounds.

    uv run --with numpy python sounds.py [VOICE ...]      # needs ffmpeg

Everything is synthesized here, no recording and no sample. A line of "say" is one syllable:
    (second, length, first note, last note, shape, vowels), notes in semitones around the pitch of the voice
    shapes: / slide   ^ short hop   ~ slide with vibrato   t trill   * random chatter   h hum
The three voices sing the same score with a different throat:
    whistler  whistles and electronic chatter, as an old service droid
    bubbly    round and elastic, sung through a moving filter
    tinkerer  a small, rusty and tender voice, with vowels
"""

import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np

from compose import GESTURES

HERE = Path(__file__).resolve().parent
RATE, TAKES = 32000, 2                            # two takes of each sound: a creature never says it twice the same way
PITCH = {"whistler": 1050.0, "bubbly": 430.0, "tinkerer": 290.0}
VOWELS = {"a": (760, 1250, 2600), "e": (480, 1900, 2600), "i": (300, 2250, 3000), "o": (470, 880, 2500), "u": (330, 760, 2300), "m": (260, 900, 2200)}


def smooth(k):
    return k * k * (3 - 2 * k)


def melody(n, first, last, shape, rng):
    """Pitch in semitones, sample by sample."""
    k, t = np.linspace(0, 1, n), np.arange(n) / RATE
    s = first + (last - first) * smooth(k)
    if shape == "^":
        s = s + 2.5 * np.sin(np.pi * k) - 1.2 * (1 - k) ** 6
    elif shape == "~":
        s = s + 0.55 * np.sin(2 * np.pi * 6.2 * t + rng.uniform(0, 6)) * smooth(np.clip(k * 2.5, 0, 1))
    elif shape == "t":
        s = s + 2.0 * np.tanh(4 * np.sin(2 * np.pi * 15 * t))
    elif shape == "*":
        steps = max(3, round(n / RATE / 0.048))
        s = s + np.interp(np.arange(n), np.arange(steps) * n / steps + 1, rng.uniform(-9, 9, steps)) * 0.25
        s = s + rng.uniform(-9, 9, steps)[np.minimum((k * steps).astype(int), steps - 1)] * 0.75
    return s


def envelope(n, attack, release):
    t = np.arange(n) / RATE
    return smooth(np.clip(t / attack, 0, 1)) * smooth(np.clip((t[-1] - t) / release, 0, 1))


def formants(n, vowels, open_=1.0):
    k = np.linspace(0, len(vowels) - 1, n) if len(vowels) > 1 else np.zeros(n)
    k = np.floor(k) + smooth(k % 1)
    return [np.interp(k, range(len(vowels)), [VOWELS[v][i] * open_ for v in vowels]) for i in range(3)]


def harmonics(f, gain, top=9000):
    """Sum of sines, so nothing folds back above half the sampling rate; gain(k, frequency) gives each level."""
    phase, out = 2 * np.pi * np.cumsum(f) / RATE, np.zeros(len(f))
    for k in range(1, int(top / f.min()) + 1):
        out += gain(k, k * f) * np.clip((top - k * f) / 800, 0, 1) * np.sin(k * phase)
    return out


def peak(f, centre, width):
    return 1 / (1 + ((f - centre) / width) ** 2)


def whistler(n, notes, shape, vowels, rng):
    f = PITCH["whistler"] * 2 ** (notes / 12)
    phase, t = 2 * np.pi * np.cumsum(f) / RATE, np.arange(n) / RATE
    if shape == "h":
        return 0.7 * np.sin(phase / 2 + 0.8 * np.sin(phase / 4)) * (0.7 + 0.3 * np.sin(2 * np.pi * 27 * t)) * envelope(n, .03, .08)
    bite = {"^": 0.5, "*": 1.3, "t": 0.8}.get(shape, 0.35)
    y = np.sin(phase + bite * np.exp(-t / .09) * np.sin(2 * phase)) + 0.22 * np.sin(2 * phase) + 0.10 * np.sin(phase * 3)
    if shape in "*t" or rng.random() < .25:                              # a rasp, as from a tired circuit
        y = y * (0.62 + 0.38 * np.sin(2 * np.pi * rng.uniform(55, 90) * t))
    return y * envelope(n, .006, min(.05, n / RATE / 3))


def bubbly(n, notes, shape, vowels, rng):
    t = np.arange(n) / RATE
    f = PITCH["bubbly"] * 2 ** ((notes - 1.6 * np.exp(-t / .035)) / 12)        # each syllable is scooped from below
    f1, f2, _ = formants(n, vowels, 1.1)
    y = harmonics(f, lambda k, h: k ** -0.7 * (0.12 + 1.2 * peak(h, f1, 170) + 1.0 * peak(h, f2, 230)), 7000)
    y = y / (np.abs(y).max() + 1e-9)
    y = np.tanh(1.8 * y) + 0.35 * np.sin(2 * np.pi * np.cumsum(2 * f) / RATE)
    if shape in "*t":
        y = y * (0.7 + 0.3 * np.sin(2 * np.pi * 38 * t))
    return y * envelope(n, .014, min(.07, n / RATE / 3)) * (0.7 if shape == "h" else 1)


def tinkerer(n, notes, shape, vowels, rng):
    t = np.arange(n) / RATE
    held = np.repeat(notes[:: int(.03 * RATE)], int(.03 * RATE))[:n]            # the pitch moves in small steps, as a motor would
    f = PITCH["tinkerer"] * 2 ** ((0.55 * notes + 0.45 * np.round(held)) * 0.8 / 12)
    f = np.convolve(np.pad(f, 160, mode="edge"), np.ones(321) / 321, "valid")
    f1, f2, f3 = formants(n, vowels, 1.18)                                      # short throat
    voiced = harmonics(f, lambda k, h: k ** -0.55 * (0.03 + 1.3 * peak(h, f1, 95) + 0.9 * peak(h, f2, 120) + 0.45 * peak(h, f3, 190)), 6500)
    voiced = voiced / (np.abs(voiced).max() + 1e-9)
    noise = rng.standard_normal(n)
    breath = np.convolve(noise, np.hanning(9) * np.cos(np.arange(9) * 1.1), "same") * 0.045 * (0.4 + smooth(np.linspace(0, 1, n)))
    y = np.tanh(1.5 * voiced) * (0.86 + 0.14 * np.sin(2 * np.pi * 43 * t)) + breath
    late = int(.0065 * RATE)
    y[late:] += 0.42 * y[:-late] if n > late else 0                             # a tin can around it
    return y * envelope(n, .022, min(.09, n / RATE / 3)) * (0.8 if shape == "h" else 1)


VOICES = {"whistler": whistler, "bubbly": bubbly, "tinkerer": tinkerer}


def room(y, rng):
    """A hint of space, so that the sounds do not stop dead."""
    n = int(.22 * RATE)
    tail = rng.standard_normal(n) * np.exp(-np.arange(n) / (.045 * RATE))
    tail = np.convolve(tail, np.ones(5) / 5, "same")
    size = len(y) + n
    wet = np.fft.irfft(np.fft.rfft(y, size) * np.fft.rfft(tail, size), size)
    return np.pad(y, (0, n)) + 0.10 * wet / (np.abs(wet).max() + 1e-9) * np.abs(y).max()


def sing(voice, score, seed):
    rng = np.random.default_rng(seed)
    end = max(t + d for t, d, *_ in score) + .1
    y, shift = np.zeros(int((end + .1) * RATE)), rng.uniform(-.6, .6)
    for t, d, a, b, shape, vowels in score:
        n = int(d * rng.uniform(.93, 1.08) * RATE)
        a, b = a + shift + rng.uniform(-.35, .35), b + shift + rng.uniform(-.35, .35)
        s = VOICES[voice](n, melody(n, a, b, shape, rng), shape, vowels, rng)
        s = s / np.sqrt(np.mean(s**2) + 1e-9) * (0.75 if shape == "h" else 1)
        i = int(t * RATE)
        y[i:i + n] += s[: len(y) - i]
    y = np.tanh(room(y, rng) * .32)
    return y / np.abs(y).max() * 0.8


if __name__ == "__main__":
    out = HERE.parent / "simulator" / "sounds"
    out.mkdir(exist_ok=True)
    for voice in sys.argv[1:] or VOICES:
        size = 0
        for name, g in GESTURES.items():
            for take in range(TAKES if g["say"] else 0):
                y = sing(voice, g["say"], zlib.crc32(f"{voice} {name} {take}".encode()))
                file = out / f"{voice}-{name}-{take + 1}.mp3"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-b:a", "40k", "-map_metadata", "-1", str(file)],
                               input=(y * 32767).astype("<i2").tobytes(), check=True)
                size += file.stat().st_size
        print(f"{voice}: {size // 1024} KB")
