#!/usr/bin/env python3
"""Synthesises every sound and tune of the game into audio/. No samples, no voices.

    python3 tools/build_audio.py        # needs numpy and soundfile

A file in audio/ can be replaced by your own with the same name; running this
script again overwrites it.
"""
from pathlib import Path

import numpy as np
import soundfile as sf

OUT = Path(__file__).resolve().parent.parent / "audio"
RATE = 32000
rng = np.random.default_rng(5)


def t(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def sweep(f0, f1, seconds, shape="sine"):
    """A tone that slides from one pitch to another."""
    freq = f0 * (f1 / f0) ** (t(seconds) / seconds)
    phase = np.cumsum(freq) / RATE
    if shape == "square":
        return np.where(phase % 1 < 0.5, 0.5, -0.5)
    if shape == "triangle":
        return 2 * np.abs(2 * (phase % 1) - 1) - 1
    return np.sin(2 * np.pi * phase)


def noise(seconds, low=0.0, high=16000.0):
    """White noise with only the band low..high left in."""
    n = int(seconds * RATE)
    spectrum = np.fft.rfft(rng.standard_normal(n))
    freq = np.fft.rfftfreq(n, 1 / RATE)
    spectrum[(freq < low) | (freq > high)] = 0
    out = np.fft.irfft(spectrum, n)
    return out / (np.abs(out).max() + 1e-9)


def env(x, attack=0.005, release=None, power=2.0):
    """Quick start, smooth fade to silence: no clicks."""
    n = len(x)
    a = min(n, max(1, int(attack * RATE)))
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a)
    r = n - a if release is None else min(n - a, int(release * RATE))
    if r > 0:
        e[n - r:] *= np.linspace(1, 0, r) ** power
    return x * e


def mix(total, parts):
    """parts: (start seconds, signal, volume)."""
    out = np.zeros(int(total * RATE))
    for start, x, volume in parts:
        i = int(start * RATE)
        x = x[: len(out) - i]
        out[i:i + len(x)] += x * volume
    return out


def peak(x, level):
    return x / (np.abs(x).max() + 1e-9) * level


def bell(f, seconds=0.5):
    x = t(seconds)
    y = np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * f * 2.76 * x) * np.exp(-x * 14)
    return env(y * np.exp(-x * 6), 0.003)


def note(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def effects():
    s = {}
    s["jump"] = peak(env(sweep(280, 640, 0.16, "triangle")), 0.45)
    s["land"] = peak(mix(0.14, [(0, env(sweep(150, 70, 0.12)), 1.0), (0, env(noise(0.09, 200, 1800)), 0.5)]), 0.45)
    s["step"] = peak(env(noise(0.06, 500, 3200), 0.004, power=3), 0.22)          # feet on grass
    s["attack"] = peak(env(noise(0.24, 600, 5000) * sweep(5, 3, 0.24) ** 2 + 0.3 * sweep(700, 220, 0.24), 0.07), 0.55)
    s["roll"] = peak(env(noise(0.38, 150, 1400) * (0.6 + 0.4 * sweep(14, 14, 0.38)), 0.08), 0.45)
    s["light"] = peak(mix(1.1, [(i * 0.07, bell(note(m), 0.8), 1.0) for i, m in enumerate([76, 80, 83, 88, 92])]), 0.5)
    s["hurt"] = peak(mix(0.35, [(0, env(sweep(520, 150, 0.28, "square")), 0.6), (0, env(noise(0.1, 300, 3000)), 0.7)]), 0.55)
    s["defeat"] = peak(mix(1.9, [(i * 0.28, bell(note(m), 0.9), 1.0 - i * 0.1) for i, m in enumerate([76, 72, 69, 64])]), 0.55)
    s["revive"] = peak(mix(0.9, [(i * 0.09, bell(note(m), 0.6), 1.0) for i, m in enumerate([72, 76, 79, 84])]), 0.45)
    s["blot_hit"] = peak(mix(0.2, [(0, env(sweep(320, 90, 0.16)), 1.0), (0, env(noise(0.08, 800, 4000)), 0.35)]), 0.55)
    s["blot_pop"] = peak(mix(0.7, [(0, env(sweep(140, 700, 0.14)), 0.8), (0.08, env(noise(0.2, 2000, 9000)), 0.25),
                                   (0.12, bell(note(88)), 0.5), (0.2, bell(note(95)), 0.4)]), 0.55)
    s["pop"] = peak(mix(0.2, [(0, bell(note(81), 0.2), 1.0), (0.05, bell(note(88), 0.15), 0.6)]), 0.3)   # a new line of text
    # the earthquake: a low rumble that swells, with knocks of things falling
    rumble = noise(5.0, 25, 160) * (0.7 + 0.3 * sweep(9, 6, 5.0)) + 0.5 * sweep(48, 34, 5.0)
    knocks = [(rng.uniform(0.1, 3.6), env(noise(0.12, 200, 1500)), rng.uniform(0.15, 0.5)) for _ in range(16)]
    s["quake"] = peak(mix(5.0, [(0, env(rumble, 0.25, 2.5, 1.5), 1.0), *knocks]), 0.8)
    return s


# --- music ------------------------------------------------------------------
# chords as MIDI notes; each tune is a loop, note tails wrap round to its start
CHORDS = {"C": [48, 55, 64], "Am": [45, 52, 60], "F": [41, 48, 57], "G": [43, 50, 59],
          "Em": [40, 47, 55], "Dm": [38, 45, 53]}


def soft(f, seconds):
    """A round, flute-like voice."""
    x = t(seconds)
    vibrato = 0.004 * np.sin(2 * np.pi * 5 * x) * np.minimum(1, x * 2)
    phase = 2 * np.pi * np.cumsum(f * (1 + vibrato)) / RATE
    return env(np.sin(phase) + 0.18 * np.sin(2 * phase) + 0.06 * np.sin(3 * phase), 0.05, seconds * 0.45, 1.5)


def pluck(f, seconds):
    """A music box / marimba voice."""
    x = t(seconds)
    y = np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x) * np.exp(-x * 9)
    return env(y * np.exp(-x * 4.5), 0.004, 0.05)


def tune(bpm, chords, melody, lead, arp, drums):
    """melody: one list per bar of (beat, midi, beats)."""
    beat = 60.0 / bpm
    n = int(len(chords) * 4 * beat * RATE)
    out = np.zeros(n)

    def put(start, x, volume):
        i = (int(start * RATE) + np.arange(len(x))) % n      # wrap, so the loop is seamless
        np.add.at(out, i, x * volume)

    for bar, name in enumerate(chords):
        at = bar * 4 * beat
        root, fifth, third = CHORDS[name]
        put(at, soft(note(root), 4 * beat), 0.22)
        for i, m in enumerate(arp):
            put(at + i * beat / 2, pluck(note([root, fifth, third][m] + 12), 1.0), 0.16)
        for start, midi, beats in melody[bar]:
            put(at + start * beat, lead(note(midi), max(0.5, beats * beat)), 0.3)
        if drums:
            for i in range(8):
                put(at + i * beat / 2, env(noise(0.05, 5000, 11000), 0.004, power=3), 0.05 if i % 2 else 0.025)
            for i in (0, 2):
                put(at + i * beat, env(sweep(110, 55, 0.16)), 0.25)
    # a gentle echo gives the island some air
    for delay, volume in ((0.75, 0.22), (1.5, 0.1)):
        out += np.roll(out, int(delay * beat * RATE)) * volume
    return peak(out, 0.6)


def music():
    # home: a slow lullaby on the music box
    home = tune(72, ["C", "Am", "F", "G", "C", "Em", "F", "G"], [
        [(0, 76, 2), (2, 79, 2)], [(0, 81, 1.5), (1.5, 79, .5), (2, 76, 2)],
        [(0, 77, 2), (2, 81, 2)], [(0, 79, 3)],
        [(0, 84, 2), (2, 79, 2)], [(0, 83, 1.5), (1.5, 81, .5), (2, 79, 2)],
        [(0, 81, 1), (1, 79, 1), (2, 77, 2)], [(0, 74, 3)]], pluck, [0, 1, 2, 1], False)
    # the island: light and curious, sixteen bars
    a = [[(0, 76, 1), (1, 79, 1), (2, 84, 1.5), (3.5, 83, .5)], [(0, 81, 2), (2.5, 76, .5), (3, 79, 1)],
         [(0, 77, 1), (1, 81, 1), (2, 84, 1), (3, 81, 1)], [(0, 79, 2.5), (3, 74, 1)],
         [(0, 76, 1), (1, 79, 1), (2, 84, 1.5), (3.5, 86, .5)], [(0, 88, 2), (2.5, 84, .5), (3, 81, 1)],
         [(0, 86, 1), (1, 84, 1), (2, 81, 1), (3, 79, 1)], [(0, 79, 3)]]
    b = [[(0, 81, 1.5), (1.5, 84, .5), (2, 81, 2)], [(0, 79, 1.5), (1.5, 83, .5), (2, 86, 2)],
         [(0, 83, 1), (1, 79, 1), (2, 76, 2)], [(0, 81, 3)],
         [(0, 77, 1), (1, 81, 1), (2, 86, 2)], [(0, 83, 1), (1, 79, 1), (2, 74, 2)],
         [(0, 76, 1), (1, 77, 1), (2, 79, 1), (3, 83, 1)], [(0, 84, 3)]]
    island = tune(100, ["C", "Am", "F", "G", "C", "Am", "F", "G", "F", "G", "Em", "Am", "Dm", "G", "G", "C"],
                  a + b, soft, [0, 1, 2, 1, 0, 1, 2, 1], True)
    return {"music_home": home, "music_island": island}


def main():
    OUT.mkdir(exist_ok=True)
    for name, x in effects().items():
        sf.write(OUT / f"{name}.wav", x, RATE, subtype="PCM_16")
    for name, x in music().items():
        with sf.SoundFile(OUT / f"{name}.ogg", "w", RATE, 1, format="OGG", subtype="VORBIS") as f:
            for i in range(0, len(x), 4096):          # libsndfile crashes on one huge Vorbis block
                f.write(x[i:i + 4096])
    for p in sorted(OUT.iterdir()):
        if p.suffix in (".wav", ".ogg"):
            x, rate = sf.read(p)
            print(f"{p.name:18} {len(x) / rate:5.1f} s  peak {np.abs(x).max():.2f}  {p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
