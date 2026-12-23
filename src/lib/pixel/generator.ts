/**
 * Native-resolution pixel-art tile generator. No DOM dependencies.
 * Everything is sampled on a torus (coordinates wrap), so tiles are seamless.
 */
import { TERRAINS, type Terrain } from './terrains';

export const TILE_SIZES = [16, 32, 64] as const;
export type TileSize = (typeof TILE_SIZES)[number];

export const VARIANT_COUNT = 4;

export interface Pixels {
  width: number;
  height: number;
  data: Uint8ClampedArray<ArrayBuffer>;
}

export function createPixels(width: number, height: number): Pixels {
  return { width, height, data: new Uint8ClampedArray(width * height * 4) };
}

const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const mod = (n: number, m: number) => ((n % m) + m) % m;
const mix = (a: string, b: string, k: number) => {
  const to = rgb(b);
  return '#' + rgb(a).map((v, i) => Math.round(v + (to[i] - v) * k).toString(16).padStart(2, '0')).join('');
};

function put(img: Pixels, x: number, y: number, hex: string, alpha = 255) {
  const i = (mod(y, img.height) * img.width + mod(x, img.width)) * 4;
  const [r, g, b] = rgb(hex);
  img.data[i] = r;
  img.data[i + 1] = g;
  img.data[i + 2] = b;
  img.data[i + 3] = alpha;
}

export function hash(x: number, y: number, seed: number) {
  let h = Math.imul(x | 0, 374761393) ^ Math.imul(y | 0, 668265263) ^ Math.imul(seed | 0, 1442695041);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

/** Periodic value noise: u, v in tile units, `freq` lattice cells per tile. */
function noise(u: number, v: number, freq: number, seed: number) {
  const x = u * freq;
  const y = v * freq;
  const x0 = Math.floor(x);
  const y0 = Math.floor(y);
  const fx = smooth(x - x0);
  const fy = smooth(y - y0);
  const at = (i: number, j: number) => hash(mod(i, freq), mod(j, freq), seed);
  const top = at(x0, y0) + (at(x0 + 1, y0) - at(x0, y0)) * fx;
  const bottom = at(x0, y0 + 1) + (at(x0 + 1, y0 + 1) - at(x0, y0 + 1)) * fx;
  return top + (bottom - top) * fy;
}

const smooth = (t: number) => t * t * (3 - 2 * t);
const FREQ: Record<TileSize, number> = { 16: 3, 32: 4, 64: 5 };

function paintNoise(img: Pixels, t: Terrain, size: TileSize, seed: number, amount: number) {
  const f = FREQ[size] + 1;
  // background patches stay close to the base colour, so repetition is hard to spot
  const patches = [mix(t.shades[1], t.shades[0], 0.45), t.shades[1], mix(t.shades[1], t.shades[2], 0.6)];
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const n = noise(x / size, y / size, f, seed) * 0.5 + noise(x / size, y / size, f * 2 + 1, seed + 1) * 0.5;
      const shade = n < 0.5 - amount ? 0 : n > 0.5 + amount ? 2 : 1;
      put(img, x, y, patches[shade]);
    }
  }
}

/** Jittered grid of detail positions; the count grows with the tile area. */
function scatter(size: number, spacing: number, seed: number, draw: (x: number, y: number, r: number) => void) {
  const cells = Math.max(1, Math.round(size / spacing));
  const step = size / cells;
  for (let j = 0; j < cells; j++) {
    for (let i = 0; i < cells; i++) {
      draw(
        Math.floor((i + hash(i, j, seed)) * step),
        Math.floor((j + hash(i, j, seed + 7)) * step),
        hash(i, j, seed + 13),
      );
    }
  }
}

function tuft(img: Pixels, t: Terrain, x: number, y: number, big: boolean) {
  const [dark, , , light] = t.shades;
  put(img, x, y, dark);
  put(img, x - 1, y - 1, dark);
  put(img, x + 1, y - 1, dark);
  put(img, x + 1, y - 2, light);
  put(img, x - 1, y - 2, light);
  if (big) {
    put(img, x, y - 1, dark);
    put(img, x, y - 2, dark);
    put(img, x, y - 3, light);
    put(img, x - 2, y - 2, dark);
    put(img, x + 2, y - 2, dark);
  }
}

function pebble(img: Pixels, t: Terrain, x: number, y: number, w: number) {
  const h = Math.max(1, Math.round(w * 0.6));
  for (let dy = 0; dy < h; dy++) {
    for (let dx = 0; dx < w; dx++) {
      if (w > 2 && (dx === 0 || dx === w - 1) && (dy === 0 || dy === h - 1)) continue;
      put(img, x + dx, y + dy, dy === 0 ? t.accent : t.shades[3]);
    }
  }
  for (let dx = 0; dx < w; dx++) put(img, x + dx, y + h, t.shades[0]);
}

function paintCobbles(img: Pixels, t: Terrain, size: TileSize, seed: number) {
  const cells = size === 16 ? 2 : size === 32 ? 3 : 4;
  const cell = size / cells;
  const gap = size === 16 ? 1.2 : size === 32 ? 1.6 : 2.4;
  const points: Array<[number, number, number]> = [];
  for (let j = 0; j < cells; j++) {
    for (let i = 0; i < cells; i++) {
      points.push([
        (i + 0.2 + hash(i, j, seed) * 0.6 + (j % 2) * 0.5) * cell,
        (j + 0.2 + hash(i, j, seed + 3) * 0.6) * cell,
        hash(i, j, seed + 5),
      ]);
    }
  }
  const wrap = (d: number) => d - Math.round(d / size) * size;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      let d1 = Infinity, d2 = Infinity, dx = 0, dy = 0, tone = 0;
      for (const [px, py, r] of points) {
        const ex = wrap(x + 0.5 - px);
        const ey = wrap(y + 0.5 - py);
        const d = Math.hypot(ex, ey);
        if (d < d1) {
          d2 = d1;
          d1 = d;
          dx = ex;
          dy = ey;
          tone = r;
        } else if (d < d2) d2 = d;
      }
      const edge = d2 - d1;
      const light = (dx + dy) / cell;
      let color = tone > 0.55 ? t.shades[2] : t.shades[1];
      if (edge < gap) color = t.rim;
      else if (light > 0.35 || (light > 0 && edge < gap * 2)) color = t.shades[0];
      else if (light < -0.25 && edge < gap * 2.2) color = t.shades[3];
      put(img, x, y, color);
    }
  }
}

function paintWater(img: Pixels, t: Terrain, size: TileSize, seed: number, frame: number) {
  const f = FREQ[size];
  const shift = frame / VARIANT_COUNT;
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const u = x / size;
      const v = y / size;
      // two layers drift by exactly one period over the loop
      const n = (noise(u + shift, v * 2, f, seed) + noise(u - shift, v * 2, f, seed + 9)) / 2;
      const glint = Math.abs(n - 0.6) < 0.018 && noise(u, v, f, seed + 17) > 0.52;
      put(img, x, y, glint ? t.shades[3] : n > 0.6 ? t.shades[2] : n < 0.34 ? t.shades[0] : t.shades[1]);
    }
  }
}

/** Extra decoration for variants 1..3. Kept away from borders so variants mix freely. */
function decorate(img: Pixels, t: Terrain, size: TileSize, seed: number, variant: number) {
  const margin = Math.ceil(size / 5);
  const count = size === 16 ? 1 : size === 32 ? 3 : 7;
  for (let i = 0; i < count; i++) {
    const x = margin + Math.floor(hash(i, variant, seed + 21) * (size - margin * 2));
    const y = margin + Math.floor(hash(i, variant, seed + 22) * (size - margin * 2));
    if (t.id === 'grass') {
      if (variant === 1) {
        for (const [dx, dy] of [[0, -1], [-1, 0], [1, 0], [0, 1]]) put(img, x + dx, y + dy, i % 2 ? '#ffffff' : t.accent);
        put(img, x, y, '#e8903a');
      } else if (variant === 2) tuft(img, t, x, y + 1, true);
      else pebble({ ...img }, TERRAINS[4], x, y, size === 16 ? 2 : 3);
    } else if (t.id === 'stone') {
      if (variant === 2) {
        for (let k = 0; k < Math.max(3, size / 8); k++) put(img, x + (k >> 1), y + k, t.rim);
      } else {
        put(img, x, y, t.accent);
        put(img, x + 1, y, t.accent);
        put(img, x, y + 1, '#557a36');
      }
    } else if (t.id === 'snow') {
      put(img, x, y, t.accent);
      if (variant > 1) for (const [dx, dy] of [[0, -1], [-1, 0], [1, 0], [0, 1]]) put(img, x + dx, y + dy, t.shades[3]);
    } else {
      pebble(img, t, x, y, variant === 1 ? 2 : variant === 2 ? 3 : size === 16 ? 2 : 4);
    }
  }
}

/** A full opaque tile. For water `variant` is the animation frame. */
export function renderTile(t: Terrain, size: TileSize, seed: number, variant = 0): Pixels {
  const img = createPixels(size, size);
  const s = seed + TERRAINS.indexOf(t) * 1009 + size;

  if (t.id === 'water') {
    paintWater(img, t, size, s, variant);
    return img;
  }

  if (t.id === 'stone') paintCobbles(img, t, size, s);
  else paintNoise(img, t, size, s, t.id === 'snow' ? 0.14 : 0.11);

  if (t.id === 'grass') {
    scatter(size, 7, s + 30, (x, y, r) => r > 0.3 && tuft(img, t, x, y, size > 16 && r > 0.82));
  } else if (t.id === 'dirt') {
    scatter(size, 9, s + 30, (x, y, r) => {
      if (r > 0.6) pebble(img, t, x, y, size > 16 && r > 0.88 ? 4 : 2);
      else put(img, x, y, t.shades[0]);
    });
  } else if (t.id === 'sand') {
    scatter(size, 8, s + 30, (x, y, r) => {
      if (r > 0.45) {
        const len = r > 0.8 && size > 16 ? 5 : 3;
        for (let k = 0; k < len; k++) {
          const end = k === 0 || k === len - 1;
          put(img, x + k, y + (end ? 1 : 0), t.shades[3]);
          if (!end) put(img, x + k, y + 1, t.shades[0]);
        }
      } else put(img, x, y, t.accent);
    });
  } else if (t.id === 'snow') {
    scatter(size, 8, s + 30, (x, y, r) => put(img, x, y, r > 0.5 ? t.shades[3] : r > 0.25 ? t.accent : t.shades[1]));
  }

  if (variant > 0) decorate(img, t, size, s, variant);
  return img;
}

/**
 * Corner-based (Wang / dual-grid) overlay tile with a transparent background.
 * mask bits: 1 = top-left, 2 = top-right, 4 = bottom-left, 8 = bottom-right.
 */
export function renderOverlay(t: Terrain, size: TileSize, seed: number, mask: number, full = renderTile(t, size, seed)): Pixels {
  const img = createPixels(size, size);
  if (mask === 0) return img;
  if (mask === 15) {
    img.data.set(full.data);
    return img;
  }
  const corner = (bit: number) => (mask & bit ? 1 : 0);
  const clamp = (n: number) => Math.min(1, Math.max(0, n));
  const noiseSeed = seed + TERRAINS.indexOf(t) * 331;
  const inside = (x: number, y: number) => {
    const u = smooth(clamp((x + 0.5) / size));
    const v = smooth(clamp((y + 0.5) / size));
    const top = corner(1) + (corner(2) - corner(1)) * u;
    const bottom = corner(4) + (corner(8) - corner(4)) * u;
    const jitter = noise(mod(x, size) / size, mod(y, size) / size, Math.max(2, FREQ[size] - 1), noiseSeed) - 0.5;
    return top + (bottom - top) * v + jitter * 0.34 > 0.5;
  };
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const i = (y * size + x) * 4;
      if (inside(x, y)) {
        const edge = !inside(x - 1, y) || !inside(x + 1, y) || !inside(x, y - 1) || !inside(x, y + 1);
        if (edge) put(img, x, y, t.rim);
        else img.data.set(full.data.subarray(i, i + 4), i);
      } else {
        // soft drop shadow below the edge
        const depth = size === 64 ? 2 : 1;
        for (let d = 1; d <= depth; d++) {
          if (inside(x, y - d)) {
            put(img, x, y, '#000000', 60);
            break;
          }
        }
      }
    }
  }
  return img;
}
