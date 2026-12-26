/** Pixel buffers, seeded randomness, periodic noise and upscaling. No DOM. */
export interface Pixels {
  width: number;
  height: number;
  data: Uint8ClampedArray<ArrayBuffer>;
}

export const TILE_SIZES = [16, 32, 64] as const;
export type TileSize = (typeof TILE_SIZES)[number];

export function createPixels(width: number, height: number): Pixels {
  return { width, height, data: new Uint8ClampedArray(width * height * 4) };
}

export const mod = (n: number, m: number) => ((n % m) + m) % m;

const cache = new Map<string, [number, number, number]>();
export function rgb(hex: string): [number, number, number] {
  let c = cache.get(hex);
  if (!c) {
    c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as [number, number, number];
    cache.set(hex, c);
  }
  return c;
}

export function mix(a: string, b: string, k: number) {
  const to = rgb(b);
  return '#' + rgb(a).map((v, i) => Math.round(v + (to[i] - v) * k).toString(16).padStart(2, '0')).join('');
}

/** Sets one pixel; coordinates wrap, alpha < 255 blends over what is there. */
export function put(img: Pixels, x: number, y: number, hex: string, alpha = 255) {
  const i = (mod(y, img.height) * img.width + mod(x, img.width)) * 4;
  const c = rgb(hex);
  const d = img.data;
  if (alpha >= 255 || d[i + 3] === 0) {
    d[i] = c[0];
    d[i + 1] = c[1];
    d[i + 2] = c[2];
    d[i + 3] = alpha;
    return;
  }
  const k = alpha / 255;
  for (let n = 0; n < 3; n++) d[i + n] = d[i + n] * (1 - k) + c[n] * k;
  d[i + 3] = Math.max(d[i + 3], alpha);
}

export function hash(x: number, y: number, seed: number) {
  let h = Math.imul(x | 0, 374761393) ^ Math.imul(y | 0, 668265263) ^ Math.imul(seed | 0, 1442695041);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}

export const smooth = (t: number) => t * t * (3 - 2 * t);

/** Value noise that repeats every `cells` lattice steps; u and v are 0..1 across one period. */
export function noise(u: number, v: number, cells: number, seed: number) {
  const x = u * cells;
  const y = v * cells;
  const x0 = Math.floor(x);
  const y0 = Math.floor(y);
  const fx = smooth(x - x0);
  const fy = smooth(y - y0);
  const at = (i: number, j: number) => hash(mod(i, cells), mod(j, cells), seed);
  const top = at(x0, y0) + (at(x0 + 1, y0) - at(x0, y0)) * fx;
  const bottom = at(x0, y0 + 1) + (at(x0 + 1, y0 + 1) - at(x0, y0 + 1)) * fx;
  return top + (bottom - top) * fy;
}

/** Scale2x (EPX): doubles pixel art while rounding stair-steps. */
export function scale2x(src: Pixels, wrap: boolean): Pixels {
  const { width: w, height: h } = src;
  const out = createPixels(w * 2, h * 2);
  const s = new Uint32Array(src.data.buffer);
  const d = new Uint32Array(out.data.buffer);
  const at = (x: number, y: number) =>
    wrap
      ? s[mod(y, h) * w + mod(x, w)]
      : s[Math.min(h - 1, Math.max(0, y)) * w + Math.min(w - 1, Math.max(0, x))];
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const p = at(x, y);
      const a = at(x, y - 1), b = at(x + 1, y), c = at(x - 1, y), e = at(x, y + 1);
      const o = y * 2 * w * 2 + x * 2;
      d[o] = c === a && c !== e && a !== b ? a : p;
      d[o + 1] = a === b && a !== c && b !== e ? b : p;
      d[o + w * 2] = e === c && e !== b && c !== a ? c : p;
      d[o + w * 2 + 1] = b === e && b !== a && e !== c ? e : p;
    }
  }
  return out;
}

export function crop(src: Pixels, x: number, y: number, w: number, h: number): Pixels {
  const out = createPixels(w, h);
  for (let j = 0; j < h; j++) {
    const from = ((y + j) * src.width + x) * 4;
    out.data.set(src.data.subarray(from, from + w * 4), j * w * 4);
  }
  return out;
}

export function blit(dst: Pixels, src: Pixels, x: number, y: number) {
  for (let j = 0; j < src.height; j++) {
    dst.data.set(src.data.subarray(j * src.width * 4, (j + 1) * src.width * 4), ((y + j) * dst.width + x) * 4);
  }
}
