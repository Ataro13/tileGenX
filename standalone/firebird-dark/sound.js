'use strict';
/* Synthesised sound: steel, flesh, bells and a low drone. */
const Sound = (() => {
  let a, out, noise, muted = false, next = 0, step = 0;
  function start() {
    if (!a) {
      a = new AudioContext(); out = a.createGain(); out.gain.value = 0.8; out.connect(a.destination);
      noise = a.createBuffer(1, a.sampleRate, a.sampleRate);
      const d = noise.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    }
    if (a.state === 'suspended') a.resume();
  }
  function env(vol, t, dur, attack = 0.005) {
    const g = a.createGain();
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + attack); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    g.connect(out); return g;
  }
  function tone(f, to, dur, type, vol, at, attack) {
    if (!a || muted) return;
    const t = at || a.currentTime, o = a.createOscillator();
    o.type = type; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(to, t + dur);
    o.connect(env(vol, t, dur, attack)); o.start(t); o.stop(t + dur + 0.02);
  }
  function hiss(freq, to, dur, vol, type = 'bandpass', at) {
    if (!a || muted) return;
    const t = at || a.currentTime, s = a.createBufferSource(), f = a.createBiquadFilter();
    s.buffer = noise; f.type = type; f.Q.value = 1.2; f.frequency.setValueAtTime(freq, t); f.frequency.exponentialRampToValueAtTime(to, t + dur);
    s.connect(f).connect(env(vol, t, dur)); s.start(t, Math.random() * 0.4); s.stop(t + dur + 0.02);
  }
  const bell = (f, vol, dur, at) => [[1, 1], [2.01, 0.5], [2.76, 0.35], [5.4, 0.15]].forEach(([m, v]) => tone(f * m, f * m * 0.995, dur / Math.sqrt(m), 'sine', vol * v, at));
  const fx = {
    swing: () => hiss(2200, 500, 0.18, 0.22),
    hit: () => { hiss(900, 90, 0.22, 0.5, 'lowpass'); tone(130, 40, 0.2, 'sine', 0.35); },
    parry: () => { bell(1180, 0.16, 1.1); hiss(6000, 3000, 0.09, 0.3, 'highpass'); },
    block: () => { bell(420, 0.12, 0.3); hiss(3000, 800, 0.08, 0.2); },
    hurt: () => { tone(190, 55, 0.35, 'sawtooth', 0.16); hiss(500, 100, 0.3, 0.3, 'lowpass'); },
    jump: () => hiss(400, 900, 0.1, 0.08),
    land: () => hiss(300, 80, 0.12, 0.22, 'lowpass'),
    step: () => hiss(700, 250, 0.05, 0.07),
    dodge: () => hiss(900, 200, 0.3, 0.2),
    roar: () => { tone(95, 45, 1.3, 'sawtooth', 0.2, 0, 0.15); hiss(300, 120, 1.3, 0.35); },
    root: () => { hiss(500, 60, 0.4, 0.45, 'lowpass'); tone(80, 35, 0.35, 'triangle', 0.3); },
    toll: () => bell(147, 0.3, 4),
    heal: () => [392, 494, 587].forEach((f, i) => tone(f, f, 1.1, 'sine', 0.07, a && a.currentTime + i * 0.12, 0.2)),
    fire: () => { hiss(300, 2400, 0.6, 0.4); tone(110, 440, 0.5, 'sawtooth', 0.09); },
    death: () => { bell(98, 0.3, 4); tone(220, 40, 2, 'sawtooth', 0.09, 0, 0.1); }
  };
  // slow minor chant over a drone; war drums in the boss fight
  const CHANT = [146.8, 174.6, 164.8, 146.8, 130.8, 146.8, 110, 116.5];
  function music(boss) {
    if (!a || muted) return;
    if (next < a.currentTime) next = a.currentTime + 0.05;
    while (next < a.currentTime + 0.25) {
      const bar = Math.floor(step / 8), f = CHANT[bar % CHANT.length];
      if (step % 8 === 0) {
        [f, f * 1.003, f * 1.5].forEach((v, i) => tone(v, v, 3.6, i < 2 ? 'triangle' : 'sine', 0.045, next, 1.2));
        tone(73.4, 73.4, 3.8, 'sine', 0.12, next, 0.8);
      }
      if (boss) {
        if ([0, 3, 4, 6].includes(step % 8)) { tone(90, 38, 0.3, 'sine', 0.4, next); hiss(200, 60, 0.15, 0.25, 'lowpass', next); }
        if (step % 2 === 0) tone(f * 2, f * 2, 0.22, 'sawtooth', 0.018, next);
      } else if (step % 32 === 20) bell(f * 2, 0.05, 2.5, next);
      step++; next += boss ? 0.21 : 0.42;
    }
  }
  return { start, music, ...fx, toggle: () => { muted = !muted; } };
})();
