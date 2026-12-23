/** Side-view tileset: 47-tile blob autotiling for ground, plus platforms, ladders, spikes and water. */
import { blit, createPixels, hash, mix, mod, noise, put, scale2x, type Pixels, type TileSize } from '../pixel/core';
import { grade, type Mood } from '../pixel/grade';

export interface GroundTheme {
  id: string;
  name: string;
  /** deep fill, fill detail */
  fill: [string, string];
  /** stone clumps: shadow, mid, light, highlight */
  rock: [string, string, string, string];
  /** top cover: outline, shade, mid, light */
  top: [string, string, string, string];
}

export const GROUNDS: GroundTheme[] = [
  { id: 'meadow', name: 'Луг', fill: ['#4b2b3d', '#5a3445'], rock: ['#6b3540', '#8d4844', '#b4634a', '#d98e5c'], top: ['#2f5b33', '#4f8a30', '#84b92f', '#d3e24f'] },
  { id: 'autumn', name: 'Осень', fill: ['#43262f', '#54303a'], rock: ['#5f2f36', '#84403a', '#a95a3c', '#d2874a'], top: ['#7a3426', '#b35a28', '#de8a2e', '#f7c04a'] },
  { id: 'snow', name: 'Зима', fill: ['#2e3558', '#3a436b'], rock: ['#47517c', '#5f6e9c', '#7f93bd', '#aec3e0'], top: ['#6c88b8', '#b5cdea', '#e3effc', '#ffffff'] },
  { id: 'cave', name: 'Пещера', fill: ['#272238', '#312b46'], rock: ['#3b3555', '#524b70', '#6c668c', '#948fb0'], top: ['#232845', '#35607a', '#4a9a93', '#8fe0c0'] },
];

// neighbour bits
export const N = 1, NE = 2, E = 4, SE = 8, S = 16, SW = 32, W = 64, NW = 128;

/** Diagonals only matter when both adjacent sides are filled. */
export function reduceMask(mask: number) {
  let m = mask;
  if (!(m & N && m & E)) m &= ~NE;
  if (!(m & S && m & E)) m &= ~SE;
  if (!(m & S && m & W)) m &= ~SW;
  if (!(m & N && m & W)) m &= ~NW;
  return m;
}

export const BLOB = [...new Set(Array.from({ length: 256 }, (_, m) => reduceMask(m)))].sort((a, b) => a - b);
export const FILL_VARIANTS = 4;
export const WATER_FRAMES = 8;
export const COLUMNS = 16;
const PER_GROUND = 64;

export const groundId = (theme: number, mask: number, variant = 0) =>
  theme * PER_GROUND + (mask === 255 && variant > 0 ? BLOB.length + variant - 1 : BLOB.indexOf(mask));

const EXTRA = GROUNDS.length * PER_GROUND;
/** platform/bridge: +1 if joined on the left, +2 if joined on the right */
export const IDS = {
  platform: EXTRA,
  bridge: EXTRA + 4,
  ladder: EXTRA + 8,
  spikes: EXTRA + 9,
  waterTop: EXTRA + 16,
  water: EXTRA + 24,
};
export const ROWS = Math.ceil((EXTRA + 32) / COLUMNS);

function ground(theme: GroundTheme, px: number, mask: number, variant: number, seed: number): Pixels {
  const img = createPixels(px, px);
  const u = px / 32;
  const has = (bit: number) => (mask & bit) !== 0;
  const wave = (k: number, salt: number) => noise(mod(k, px) / px, 0.5, px === 16 ? 4 : 6, seed + salt);
  const R = Math.round(9 * u); // corner radius

  /** distance in pixels to open air, negative = outside the silhouette */
  const depth = (x: number, y: number) => {
    const top = has(N) ? 99 : y - Math.round(wave(x, 1) * 1.4 * u);
    const bottom = has(S) ? 99 : px - 1 - y - Math.round(wave(x, 2) * 5 * u);
    const left = has(W) ? 99 : x - Math.round(wave(y, 3) * 4 * u);
    const right = has(E) ? 99 : px - 1 - x - Math.round(wave(y, 4) * 4 * u);
    let d = Math.min(top, bottom, left, right);
    const round = (a: number, b: number) => (a < R && b < R ? R - Math.hypot(R - a, R - b) : 99);
    d = Math.min(d, round(top, left), round(top, right), round(bottom, left), round(bottom, right));
    // inner corners
    if (has(N) && has(E) && !has(NE)) d = Math.min(d, Math.hypot(px - 1 - x, y));
    if (has(S) && has(E) && !has(SE)) d = Math.min(d, Math.hypot(px - 1 - x, px - 1 - y));
    if (has(S) && has(W) && !has(SW)) d = Math.min(d, Math.hypot(x, px - 1 - y));
    if (has(N) && has(W) && !has(NW)) d = Math.min(d, Math.hypot(x, y));
    return d;
  };

  // deep earth with a few embedded stones
  for (let y = 0; y < px; y++) {
    for (let x = 0; x < px; x++) {
      if (depth(x, y) < 0) continue;
      // quiet fill with sparse specks, so large masses do not show a repeat
      const speck = hash(x >> 1, y >> 1, seed + 20 + variant * 7);
      put(img, x, y, speck > 0.965 ? theme.fill[1] : speck < 0.012 ? theme.rock[0] : theme.fill[0]);
    }
  }
  const stone = (cx: number, cy: number, r: number, ramp: string[], clipOutside: boolean) => {
    for (let y = Math.floor(cy - r - 1); y <= cy + r + 1; y++) {
      for (let x = Math.floor(cx - r - 1); x <= cx + r + 1; x++) {
        if (x < 0 || y < 0 || x >= px || y >= px) continue;
        const dx = x + 0.5 - cx;
        const dy = y + 0.5 - cy;
        const d = Math.hypot(dx, dy * 1.15);
        if (d > r || (clipOutside && depth(x, y) < 0)) continue;
        const light = -(dx + dy * 1.6) / r;
        put(img, x, y, d > r - 1 && light < 0.3 ? ramp[0] : light > 0.95 ? ramp[3] : light > 0.1 ? ramp[2] : ramp[1]);
      }
    }
  };
  // sparse buried pebbles (kept inside the tile so any neighbour fits)
  if (variant > 0 || mask !== 255) {
    for (let i = 0; i < (variant === 3 ? 3 : 1); i++) {
      const cx = (7 + hash(i, variant, seed + 31) * 18) * u;
      const cy = (7 + hash(i, variant, seed + 32) * 18) * u;
      if (depth(Math.floor(cx), Math.floor(cy)) > 9 * u) stone(cx, cy, (2 + hash(i, variant, seed + 33) * 2) * u, [theme.fill[0], theme.fill[1], theme.rock[0], theme.rock[1]], true);
    }
  }
  // clumps of rounded stones along every exposed side; lattice is shared by all tiles so edges match
  const step = px / 4;
  for (let j = 3; j >= 0; j--) {
    for (let i = 0; i < 4; i++) {
      const cx = (i + 0.5) * step + (hash(i, j, seed + 40) - 0.5) * 3 * u + (j % 2) * step * 0.25;
      const cy = (j + 0.5) * step + (hash(i, j, seed + 41) - 0.5) * 3 * u;
      const d = depth(Math.min(px - 1, Math.floor(cx)), Math.min(px - 1, Math.floor(cy)));
      if (d >= 0 && d < 9 * u) stone(cx, cy, (4 + hash(i, j, seed + 42) * 1.6) * u, theme.rock, true);
    }
  }
  // ragged rim where air is below or beside
  const solid = img.data.slice();
  for (let y = 0; y < px; y++) {
    for (let x = 0; x < px; x++) {
      if (!solid[(y * px + x) * 4 + 3]) continue;
      if (depth(x, y) < 1) put(img, x, y, mix(theme.fill[0], '#140d22', 0.5));
    }
  }
  // grass (or snow) cap on walkable tops
  if (!has(N)) {
    const [line, shade, mid, light] = theme.top;
    for (let x = 0; x < px; x++) {
      if ((!has(W) && x < 1) || (!has(E) && x > px - 2)) continue;
      let y0 = 0;
      while (y0 < px && !img.data[(y0 * px + x) * 4 + 3]) y0++;
      const blade = Math.max(0, Math.sin((x / px) * Math.PI * 12 + wave(x, 9) * 4));
      const thick = Math.round((6 + blade * 4 + wave(x, 8) * 2) * u);
      for (let y = y0; y < Math.min(px, y0 + thick); y++) {
        const k = y - y0;
        const color = k === 0 ? line : k <= Math.round(2 * u) ? light : k <= Math.round(5 * u) ? mid : shade;
        put(img, x, y, k === thick - 1 ? line : color);
      }
      put(img, x, Math.min(px - 1, y0 + thick), '#140d22', 110);
      if (hash(x, 0, seed + 50) > 0.8 && y0 + Math.round(4 * u) < px) put(img, x, y0 + Math.round(3 * u), light);
    }
  }
  return img;
}

const WOOD = ['#3d2230', '#6e4030', '#9c6238', '#c98c48', '#e8b866'];

function plank(px: number, left: boolean, right: boolean, bridge: boolean): Pixels {
  const img = createPixels(px, px);
  const u = px / 32;
  const rect = (x: number, y: number, w: number, h: number, c: string) => {
    for (let j = Math.round(y * u); j < Math.round((y + h) * u); j++)
      for (let i = Math.round(x * u); i < Math.round((x + w) * u); i++) if (i >= 0 && i < px && j >= 0 && j < px) put(img, i, j, c);
  };
  if (bridge) {
    rect(0, 7, 32, 2, '#8a7038'); // hand rope
    for (let x = 2; x < 32; x += 10) rect(x, 8, 2, 14, '#2e2436');
    rect(0, 22, 32, 2, WOOD[0]);
    rect(0, 24, 32, 4, WOOD[2]);
    rect(0, 24, 32, 1, WOOD[4]);
    for (let x = 0; x < 32; x += 8) rect(x, 24, 1, 5, WOOD[0]);
    if (!left) rect(0, 3, 4, 27, WOOD[1]);
    if (!right) rect(28, 3, 4, 27, WOOD[1]);
    return img;
  }
  const x0 = left ? 0 : 1;
  const w = 32 - x0 - (right ? 0 : 1);
  rect(x0, 0, w, 12, WOOD[0]);
  rect(left ? 0 : 2, 1, 32 - (left ? 0 : 2) - (right ? 0 : 2), 4, WOOD[3]);
  rect(left ? 0 : 2, 1, 32 - (left ? 0 : 2) - (right ? 0 : 2), 1, WOOD[4]);
  rect(left ? 0 : 2, 6, 32 - (left ? 0 : 2) - (right ? 0 : 2), 4, WOOD[2]);
  for (const x of [15, 31]) if (x < 31 || right) rect(x, 1, 1, 9, WOOD[0]);
  rect(5, 3, 2, 2, WOOD[0]);
  if (!left) for (let i = 0; i < 9; i++) rect(3 + i, 20 - i, 3, 2, WOOD[1]);
  if (!right) for (let i = 0; i < 9; i++) rect(26 - i, 20 - i, 3, 2, WOOD[1]);
  return img;
}

function ladder(px: number): Pixels {
  const img = createPixels(px, px);
  const u = px / 16;
  const rect = (x: number, y: number, w: number, h: number, c: string) => {
    for (let j = y * u; j < (y + h) * u; j++) for (let i = x * u; i < (x + w) * u; i++) put(img, i, j, c);
  };
  for (const x of [3, 11]) {
    rect(x, 0, 2, 16, WOOD[2]);
    rect(x, 0, 1, 16, WOOD[3]);
  }
  for (let y = 2; y < 16; y += 4) {
    rect(5, y, 6, 2, WOOD[3]);
    rect(5, y + 1, 6, 1, WOOD[1]);
  }
  return img;
}

function spikes(px: number): Pixels {
  const img = createPixels(px, px);
  const h = Math.round(px * 0.45);
  const w = px / 4;
  for (let i = 0; i < 4; i++) {
    for (let y = 0; y < h; y++) {
      const half = (y / h) * (w / 2);
      for (let x = Math.floor(i * w + w / 2 - half); x <= i * w + w / 2 + half && x < px; x++) {
        put(img, x, px - h + y, x < i * w + w / 2 ? '#e8edf5' : '#8c93ad');
      }
    }
  }
  return img;
}

function water(px: number, frame: number, surface: boolean): Pixels {
  const img = createPixels(px, px);
  const u = px / 32;
  const phase = (frame / WATER_FRAMES) * Math.PI * 2;
  for (let x = 0; x < px; x++) {
    const top = surface ? Math.round((6 + Math.sin((x / px) * Math.PI * 4 + phase) * 1.8) * u) : 0;
    for (let y = top; y < px; y++) {
      const shimmer = noise(mod(x + (frame * px) / WATER_FRAMES, px) / px, y / px, 4, 5) > 0.66;
      const k = y - top;
      if (surface && k < 2 * u) put(img, x, y, '#e4fbff', 240);
      else if (surface && k < 6 * u) put(img, x, y, '#5fc4e8', 215);
      else put(img, x, y, shimmer ? '#3f8fd0' : '#3478bd', 210);
    }
  }
  return img;
}

export interface PlatformSet {
  size: TileSize;
  seed: number;
  mood: Mood;
  atlas: Pixels;
}

export function buildPlatformSet(size: TileSize, seed: number, mood: Mood = 'day'): PlatformSet {
  const px = size === 16 ? 16 : 32;
  const atlas = createPixels(COLUMNS * size, ROWS * size);
  const place = (id: number, tile: Pixels) =>
    blit(atlas, size === 64 ? scale2x(tile, false) : tile, (id % COLUMNS) * size, Math.floor(id / COLUMNS) * size);
  GROUNDS.forEach((theme, t) => {
    const s = seed + t * 313;
    for (const mask of BLOB) place(groundId(t, mask), ground(theme, px, mask, 0, s));
    for (let v = 1; v < FILL_VARIANTS; v++) place(groundId(t, 255, v), ground(theme, px, 255, v, s));
  });
  for (let k = 0; k < 4; k++) {
    place(IDS.platform + k, plank(px, !!(k & 1), !!(k & 2), false));
    place(IDS.bridge + k, plank(px, !!(k & 1), !!(k & 2), true));
  }
  place(IDS.ladder, ladder(px));
  place(IDS.spikes, spikes(px));
  for (let f = 0; f < WATER_FRAMES; f++) {
    place(IDS.waterTop + f, water(px, f, true));
    place(IDS.water + f, water(px, f, false));
  }
  return { size, seed, mood, atlas: grade(atlas, mood) };
}
