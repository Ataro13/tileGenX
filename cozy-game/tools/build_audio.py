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


def resonant(x, f0, f1, damping):
    """A band-pass filter whose pitch moves from f0 to f1 while the sound plays."""
    low = band = 0.0
    out = np.empty(len(x))
    for i, value in enumerate(x):
        f = 2 * np.sin(np.pi * min(f0 * (f1 / f0) ** (i / len(x)), RATE / 6) / RATE)
        low += f * band
        band += f * (value - low - damping * band)
        out[i] = band
    return out


def effects():
    s = {}
    s["jump"] = peak(env(sweep(280, 640, 0.16, "triangle")), 0.45)
    s["land"] = peak(mix(0.14, [(0, env(sweep(150, 70, 0.12)), 1.0), (0, env(noise(0.09, 200, 1800)), 0.5)]), 0.45)
    # a quick airy swish that opens upwards, then a small bright "shing"
    swish = env(resonant(noise(0.2), 500, 5200, 0.35), 0.09, power=1.6)
    shing = sum(env(sweep(f, f * 1.02, 0.22), 0.002, power=3) for f in (2093, 3136, 4186))
    s["attack"] = peak(mix(0.3, [(0, peak(swish, 1.0), 1.0), (0.09, shing / 3, 0.35),
                                 (0.085, env(sweep(230, 90, 0.08), 0.002), 0.5)]), 0.55)
    s["star"] = peak(mix(0.5, [(0, bell(note(88), 0.3), 1.0), (0.07, bell(note(95), 0.4), 0.8)]), 0.4)
    s["learn"] = peak(mix(1.2, [(i * 0.06, bell(note(m), 0.9), 1.0) for i, m in enumerate([72, 76, 79, 83, 86, 91])]), 0.5)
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
# Modern loops: seventh chords, electric piano, sub bass and a drum machine.
CHORDS = {"Fmaj7": (41, [57, 60, 64, 69]), "Em7": (40, [55, 59, 62, 67]), "Dm7": (38, [53, 57, 60, 65]),
          "Cmaj7": (36, [52, 55, 59, 64]), "Am7": (45, [55, 60, 64, 67]), "G": (43, [55, 59, 62, 67]),
          "C": (36, [55, 60, 64, 67]), "F": (41, [57, 60, 65, 69])}


def keys(f, seconds):
    """A warm electric piano."""
    x = t(seconds)
    y = np.sin(2 * np.pi * f * x + 1.6 * np.exp(-x * 5) * np.sin(2 * np.pi * f * x))
    y += 0.5 * np.sin(2 * np.pi * f * 1.004 * x)                     # slight chorus
    return env(y * np.exp(-x * 1.6), 0.008, 0.2)


def pad(f, seconds):
    """A wide soft synth: three detuned saws with the edge taken off."""
    x = t(seconds)
    y = sum(sum(np.sin(2 * np.pi * f * d * k * x) / k ** 1.6 for k in (1, 2, 3, 4)) for d in (0.995, 1.0, 1.006))
    return env(y / 4, 0.25, 0.5, 1.0)


def lead(f, seconds):
    x = t(seconds)
    phase = 2 * np.pi * f * x + 0.25 * np.sin(2 * np.pi * 5.5 * x) * np.minimum(1, x * 3)
    return env(np.sin(phase) + 0.25 * np.sin(2 * phase) + 0.12 * np.sin(3 * phase), 0.012, seconds * 0.4, 1.3)


def pluck(f, seconds):
    x = t(seconds)
    y = sum(np.sin(2 * np.pi * f * k * x) * np.exp(-x * (7 + 5 * k)) / k for k in (1, 2, 3, 5))
    return env(y, 0.003, 0.03)


def kick():
    return env(sweep(130, 42, 0.22), 0.002, power=2.5)


def snare():
    return env(noise(0.16, 1200, 7000), 0.002, power=3) * 0.8 + env(sweep(220, 160, 0.16), 0.002, power=4) * 0.5


def hat(long=False):
    return env(noise(0.14 if long else 0.04, 7000, 15000), 0.002, power=3)


class Loop:
    """Sounds placed on beats; tails wrap round to the start so the loop is seamless."""

    def __init__(self, bpm, bars):
        self.beat = 60.0 / bpm
        self.n = int(bars * 4 * self.beat * RATE)
        self.tracks = {}

    def put(self, track, beat, x, volume):
        out = self.tracks.setdefault(track, np.zeros(self.n))
        np.add.at(out, (int(beat * self.beat * RATE) + np.arange(len(x))) % self.n, x * volume)

    def echo(self, track, beats, volume):
        x = self.tracks[track]
        self.tracks[track] = x + sum(np.roll(x, int((i + 1) * beats * self.beat * RATE)) * volume ** (i + 1) for i in range(3))

    def pump(self, *names):
        """Side-chain: these tracks duck under every kick."""
        phase = (np.arange(self.n) / RATE / self.beat) % 1.0
        for name in names:
            self.tracks[name] *= 0.45 + 0.55 * np.minimum(1.0, phase * 2.2)

    def done(self):
        return peak(np.tanh(sum(self.tracks.values()) * 1.3), 0.65)          # gentle tape glue


def home_music():
    """Lo-fi: lazy swung drums, electric piano, a little vinyl crackle."""
    chords = ["Fmaj7", "Em7", "Dm7", "Cmaj7"] * 2
    song = Loop(76, len(chords))
    hook = [[(0.5, 76, 1), (1.5, 81, 1.5)], [(0, 79, 2.5)], [(0.5, 77, 1), (1.5, 76, 1), (2.5, 72, 1)], [(0, 74, 1), (1, 76, 2)]]
    for bar, name in enumerate(chords):
        at = bar * 4
        root, notes = CHORDS[name]
        for start in (0, 2.5):
            for i, m in enumerate(notes):
                song.put("keys", at + start + i * 0.03, keys(note(m), 2.0), 0.12 if start == 0 else 0.07)
        for start, length in ((0, 1.6), (2.5, 1.2)):
            song.put("bass", at + start, env(sweep(note(root), note(root), length * song.beat), 0.01, 0.1), 0.32)
        for start in (0, 1.75, 2.5):
            song.put("drums", at + start, kick(), 0.45)
        for start in (1, 3):
            song.put("drums", at + start, snare(), 0.2)
        for i in range(8):
            song.put("drums", at + i // 2 + (i % 2) * 0.62, hat(), 0.05 if i % 2 else 0.09)
        if bar >= 4:
            for start, midi, beats in hook[bar % 4]:
                song.put("lead", at + start, pluck(note(midi), 1.2), 0.2)
    song.echo("keys", 0.75, 0.25)
    song.put("air", 0, noise(song.n / RATE, 300, 5000), 0.004)
    for _ in range(int(song.n / RATE * 6)):
        song.put("air", rng.uniform(0, len(chords) * 4), env(noise(0.004, 2000, 12000), 0.0005), rng.uniform(0.02, 0.07))
    return song.done()


def island_music():
    """Bright chill-pop: four on the floor, pumping pads, arpeggios and a singing lead."""
    chords = ["F", "G", "Em7", "Am7"] * 4
    song = Loop(108, len(chords))
    a = [[(0, 81, .75), (.75, 84, .75), (1.5, 81, .5), (2, 79, 1.5)], [(0, 79, .75), (.75, 83, .75), (1.5, 86, 1.5), (3.5, 83, .5)],
         [(0, 83, 1.5), (1.5, 79, .5), (2, 76, 1), (3, 79, 1)], [(0, 81, 3)]]
    b = [[(0, 84, 1), (1, 86, .5), (1.5, 88, 1.5), (3, 84, 1)], [(0, 86, 1.5), (1.5, 83, .5), (2, 79, 2)],
         [(0, 79, .5), (.5, 83, .5), (1, 86, 1), (2, 88, 1), (3, 86, 1)], [(0, 84, 1.5), (1.5, 81, 2)]]
    melody = [[]] * 4 + a + b + a
    for bar, name in enumerate(chords):
        at = bar * 4
        root, notes = CHORDS[name]
        for m in notes:
            song.put("pad", at, pad(note(m), 4.2 * song.beat), 0.07)
        for i in range(8):
            song.put("bass", at + i * 0.5 + 0.0, env(sweep(note(root), note(root), 0.4 * song.beat), 0.008, 0.05), 0.2 if i % 2 else 0.1)
        for i, m in enumerate([0, 1, 2, 3, 2, 1, 2, 3] * 2):
            song.put("arp", at + i * 0.25, pluck(note(notes[m] + 12), 0.35), 0.1 if i % 4 == 0 else 0.065)
        for i in range(4):
            song.put("drums", at + i, kick(), 0.42)
            song.put("drums", at + i + 0.5, hat(i == 3), 0.09)
        for i in (1, 3):
            song.put("drums", at + i, snare(), 0.19)
        for start, midi, beats in melody[bar]:
            song.put("lead", at + start, lead(note(midi - 12), beats * song.beat + 0.1), 0.2)
    song.echo("arp", 0.75, 0.3)
    song.echo("lead", 0.75, 0.22)
    song.pump("pad", "bass", "arp")
    return song.done()


def music():
    return {"music_home": home_music(), "music_island": island_music()}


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
