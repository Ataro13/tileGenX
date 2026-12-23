/** Colour moods applied to finished pixels. */
import { rgb, type Pixels } from './core';

export const MOODS = [
  { id: 'day', name: 'День' },
  { id: 'pastel', name: 'Пастель' },
  { id: 'night', name: 'Ночь' },
] as const;
export type Mood = (typeof MOODS)[number]['id'];

const NIGHT = ['#0b0828', '#171153', '#231f86', '#2b3fb0', '#3282cc', '#b8ecff'].map(rgb);

function night(r: number, g: number, b: number, glow: boolean): [number, number, number] {
  // warm lights (lanterns, fire, windows) keep glowing
  if (glow && r > 215 && g > 140 && b < 130) return [255, Math.round(g * 0.75), Math.round(b + 90)];
  const lum = Math.min(0.999, Math.max(0, (r * 0.3 + g * 0.55 + b * 0.15) / 245));
  const k = lum ** 1.4 * 0.86 * (NIGHT.length - 1);
  const i = Math.floor(k);
  const f = k - i;
  const mixed = NIGHT[i].map((v, n) => v + (NIGHT[i + 1][n] - v) * f);
  const tint = r > g * 1.25 ? 0.3 : 0.08; // reds and pinks survive as magenta
  return [mixed[0] * (1 - tint) + r * tint, mixed[1] * (1 - tint) + g * tint * 0.5, mixed[2] * (1 - tint) + (b + 50) * tint];
}

function pastel(r: number, g: number, b: number): [number, number, number] {
  let nr = r, ng = g, nb = b;
  if (g > r && g > b) {
    // greens drift towards teal
    nr = r * 0.82;
    nb = b + (g - b) * 0.42;
  }
  const dark = (r + g + b) / 3 < 80;
  const lift = dark ? 0 : 0.14;
  nr += (255 - nr) * lift;
  ng += (245 - ng) * lift;
  nb += (255 - nb) * lift;
  return dark ? [nr * 1.05, ng * 0.85, nb * 1.45] : [nr, ng, nb];
}

/** Grades in place and returns the same buffer. */
/** `glow` keeps warm yellows lit: for lanterns and windows, never for terrain such as sand. */
export function grade(img: Pixels, mood: Mood, glow = false): Pixels {
  if (mood === 'day') return img;
  const fn = mood === 'night' ? night : pastel;
  const d = img.data;
  const cache = new Map<number, [number, number, number]>();
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] === 0) continue;
    const key = (d[i] << 16) | (d[i + 1] << 8) | d[i + 2];
    let c = cache.get(key);
    if (!c) cache.set(key, (c = fn(d[i], d[i + 1], d[i + 2], glow)));
    d[i] = c[0];
    d[i + 1] = c[1];
    d[i + 2] = c[2];
  }
  return img;
}

/** Sky and scenery sit further back at night, so ground and houses read in front of them. */
export function gradeBackdrop(img: Pixels, mood: Mood): Pixels {
  grade(img, mood);
  if (mood === 'night') for (let i = 0; i < img.data.length; i++) if (i % 4 !== 3) img.data[i] *= 0.55;
  return img;
}
