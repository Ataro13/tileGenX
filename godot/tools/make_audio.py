"""Renders the synthesised effects and music to WAV (same recipes as the web version). python make_audio.py"""
import os, wave
import numpy as np

SR = 22050
OUT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'audio')
rng = np.random.default_rng(3)

def env(n, vol, attack=0.005):
    t = np.arange(n) / SR; dur = n / SR
    a = np.minimum(1, t / attack)
    return vol * a * np.exp(np.log(0.001 / max(vol, 0.002)) * np.clip((t - attack) / max(dur - attack, 1e-3), 0, 1))

def tone(f, to, dur, kind, vol, attack=0.005):
    n = int(dur * SR); t = np.arange(n) / SR
    phase = np.cumsum(f * (to / f) ** (t / dur)) / SR
    frac = phase % 1
    wavef = {'sine': lambda: np.sin(2 * np.pi * phase), 'sawtooth': lambda: 2 * frac - 1,
             'triangle': lambda: 1 - 4 * np.abs(frac - .5), 'square': lambda: np.sign(.5 - frac)}[kind]()
    return wavef * env(n, vol, attack)

def hiss(f, to, dur, vol, kind='bandpass'):
    n = int(dur * SR); noise = rng.uniform(-1, 1, n); out = np.zeros(n); lo = band = 0.0
    for i in range(n):                                   # state-variable filter with a sweeping cutoff
        fc = min(f * (to / f) ** (i / n), SR * .2)
        k = 2 * np.sin(np.pi * fc / SR)
        lo += k * band; hi = noise[i] - lo - band / 1.2; band += k * hi
        out[i] = {'bandpass': band, 'lowpass': lo, 'highpass': hi}[kind]
    return out * env(n, vol)

def mix(*parts):
    n = max(int(at * SR) + len(a) for at, a in parts)
    out = np.zeros(n)
    for at, a in parts:
        s = int(at * SR); out[s:s + len(a)] += a
    return out

def bell(f, vol, dur):
    return mix(*[(0, tone(f * m, f * m * .995, dur / m ** .5, 'sine', vol * v)) for m, v in [(1, 1), (2.01, .5), (2.76, .35), (5.4, .15)]])

def save(name, data):
    pcm = (np.clip(data * .9, -1, 1) * 32767).astype('<i2')
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

fx = {
    'swing': hiss(2200, 500, .18, .3),
    'hit': mix((0, hiss(900, 90, .22, .6, 'lowpass')), (0, tone(130, 40, .2, 'sine', .4))),
    'parry': mix((0, bell(1180, .2, 1.1)), (0, hiss(6000, 3000, .09, .3, 'highpass'))),
    'block': mix((0, bell(420, .15, .3)), (0, hiss(3000, 800, .08, .25))),
    'hurt': mix((0, tone(190, 55, .35, 'sawtooth', .2)), (0, hiss(500, 100, .3, .35, 'lowpass'))),
    'jump': hiss(400, 900, .1, .12), 'land': hiss(300, 80, .12, .3, 'lowpass'), 'step': hiss(700, 250, .05, .1),
    'dodge': hiss(900, 200, .3, .25),
    'roar': mix((0, tone(95, 45, 1.3, 'sawtooth', .22, .15)), (0, hiss(300, 120, 1.3, .4))),
    'root': mix((0, hiss(500, 60, .4, .55, 'lowpass')), (0, tone(80, 35, .35, 'triangle', .35))),
    'toll': bell(147, .35, 4),
    'heal': mix(*[(i * .12, tone(f, f, 1.1, 'sine', .1, .2)) for i, f in enumerate([392, 494, 587])]),
    'fire': mix((0, hiss(300, 2400, .6, .5)), (0, tone(110, 440, .5, 'sawtooth', .12))),
    'death': mix((0, bell(98, .35, 4)), (0, tone(220, 40, 2, 'sawtooth', .11, .1))),
}
for k, v in fx.items():
    save(k, v)

CHANT = [146.8, 174.6, 164.8, 146.8, 130.8, 146.8, 110, 116.5]
def song(boss):
    beat = .21 if boss else .42
    steps = 64; length = int(steps * beat * SR); out = np.zeros(length)
    def add(at, a):
        idx = (int(at * SR) + np.arange(len(a))) % length        # tails wrap, so the loop is seamless
        np.add.at(out, idx, a)
    for step in range(steps):
        t = step * beat; f = CHANT[(step // 8) % len(CHANT)]
        if step % 8 == 0:
            for v, kind in [(f, 'triangle'), (f * 1.003, 'triangle'), (f * 1.5, 'sine')]:
                add(t, tone(v, v, 3.6, kind, .06, 1.2))
            add(t, tone(73.4, 73.4, 3.8, 'sine', .15, .8))
        if boss:
            if step % 8 in (0, 3, 4, 6):
                add(t, tone(90, 38, .3, 'sine', .45)); add(t, hiss(200, 60, .15, .3, 'lowpass'))
            if step % 2 == 0:
                add(t, tone(f * 2, f * 2, .22, 'sawtooth', .03))
        elif step % 32 == 20:
            add(t, bell(f * 2, .07, 2.5))
    return out
save('music_bor', song(False))
save('music_boss', song(True))
print('audio done')
