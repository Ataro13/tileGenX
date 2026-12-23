/**
 * Terrain textures painted on a torus of `blocks` x `blocks` tiles, so the whole
 * block repeats seamlessly and details may cross tile borders.
 */
import { createPixels, hash, mix, mod, noise, put, type Pixels } from './core';
import type { Terrain } from './terrains';

export const FRAMES = 8;

/** `px` is the native tile size the art is drawn for (16 or 32). */
interface Ctx {
  img: Pixels;
  t: Terrain;
  px: number;
  n: number;
  blocks: number;
  seed: number;
}

/** Jittered grid: evenly spread positions with no visible rows. */
function scatter(c: Ctx, spacing: number, salt: number, draw: (x: number, y: number, r: number, r2: number) => void) {
  const cells = Math.max(1, Math.round(c.n / spacing));
  const step = c.n / cells;
  for (let j = 0; j < cells; j++) {
    for (let i = 0; i < cells; i++) {
      draw(
        Math.floor((i + hash(i, j, c.seed + salt)) * step),
        Math.floor((j + hash(i, j, c.seed + salt + 1)) * step),
        hash(i, j, c.seed + salt + 2),
        hash(i, j, c.seed + salt + 3),
      );
    }
  }
}

/** Stamps ASCII art; letters map to colours, '.' is transparent. */
function stamp(c: Ctx, x: number, y: number, art: string[], colors: Record<string, string>) {
  art.forEach((row, j) => {
    for (let i = 0; i < row.length; i++) if (row[i] !== '.') put(c.img, x + i, y + j, colors[row[i]]);
  });
}

/** Flat base with a few large, soft tonal patches. */
function ground(c: Ctx, strength = 0.55) {
  const [, c1, c2, c3] = c.t.c;
  const lo = mix(c2, c1, strength);
  const hi = mix(c2, c3, strength);
  const cells = Math.max(1, c.blocks) * 2;
  for (let y = 0; y < c.n; y++) {
    for (let x = 0; x < c.n; x++) {
      const v = noise(x / c.n, y / c.n, cells, c.seed) * 0.7 + noise(x / c.n, y / c.n, cells * 3, c.seed + 1) * 0.3;
      put(c.img, x, y, v < 0.38 ? lo : v > 0.63 ? hi : c2);
    }
  }
}

function turf(c: Ctx) {
  const { t, px } = c;
  const [c0, c1, , c3, c4] = t.c;
  const col = { d: c0, m: c1, l: c3, h: c4 };
  const small = px === 16;
  ground(c);
  scatter(c, small ? 5 : 8, 10, (x, y, r) => {
    if (r < 0.3) stamp(c, x, y, ['l.l', '.m.'], col);
    else if (r < 0.55) stamp(c, x, y, ['m', 'm'], col);
    else if (r < 0.7) put(c.img, x, y, c3);
  });
  scatter(c, small ? 9 : 14, 20, (x, y, r) => {
    if (r < 0.2) return;
    const art = small
      ? ['h.h', 'mlm', '.d.']
      : r > 0.65
        ? ['...h...', '.h.l.h.', '.l.l.l.', 'm.lml.m', '.mmdmm.', '..ddd..']
        : ['h...h', 'l.h.l', '.lll.', '.dmd.'];
    stamp(c, x, y, art, col);
  });
  if (!t.extra) return;
  const extra = t.extra;
  const pick = (r: number) => extra[Math.floor(r * extra.length)];
  if (t.id === 'meadow') {
    scatter(c, small ? 9 : 13, 30, (x, y, r, r2) => {
      if (r < 0.45) return;
      const art = small ? ['.p.', 'pyp', '.d.'] : r > 0.8 ? ['.pp.', 'pyyp', 'pyyp', '.pp.', '.d..'] : ['.p.', 'pyp', '.p.', '.d.'];
      const petal = pick(r2);
      stamp(c, x, y, art, { p: petal, y: petal === '#ffd84d' ? '#d9822f' : '#ffc53d', d: c0 });
    });
  } else {
    scatter(c, small ? 7 : 10, 30, (x, y, r, r2) => {
      if (r < 0.4) return;
      const leaf = pick(r2);
      const art = small ? ['pp'] : r > 0.75 ? ['.pp', 'ppq', 'q..'] : ['pp', '.q'];
      stamp(c, x, y, art, { p: leaf, q: mix(leaf, c0, 0.45) });
    });
  }
}

/** Little rounded stone with a lit top and a shadow. */
function pebble(c: Ctx, x: number, y: number, size: number, light: string, mid: string, dark: string) {
  const art = size > 1 ? ['.hh..', 'hhmm.', 'mmmmd', '.ddd.'] : size > 0 ? ['hh.', 'mmd', '.d.'] : ['h', 'd'];
  stamp(c, x, y, art, { h: light, m: mid, d: dark });
}

function soil(c: Ctx) {
  const [c0, c1, , c3, c4] = c.t.c;
  const small = c.px === 16;
  ground(c);
  scatter(c, small ? 5 : 7, 10, (x, y, r) => {
    if (r < 0.3) stamp(c, x, y, ['dd'], { d: c1 });
    else if (r < 0.45) put(c.img, x, y, c3);
  });
  scatter(c, small ? 11 : 15, 20, (x, y, r) => {
    if (r > 0.62) pebble(c, x, y, !small && r > 0.9 ? 1 : 0, c4, c3, c0);
    else if (r < 0.2 && !small) stamp(c, x, y, ['d....', '.dd..', '...dd'], { d: c1 });
  });
}

function gravel(c: Ctx) {
  const [c0, c1, , c3, c4] = c.t.c;
  const small = c.px === 16;
  const dense = c.t.id === 'gravel';
  ground(c);
  scatter(c, dense ? (small ? 4 : 5) : small ? 6 : 8, 10, (x, y, r, r2) => {
    if (r < (dense ? 0.1 : 0.4)) return;
    pebble(c, x, y, !small && r2 > 0.6 ? 1 : 0, r2 > 0.3 ? c4 : c3, c3, dense ? c0 : c1);
  });
}

function sand(c: Ctx) {
  const [c0, c1, , c3, c4] = c.t.c;
  const small = c.px === 16;
  ground(c, 0.45);
  scatter(c, small ? 9 : 13, 10, (x, y, r) => {
    if (r < 0.3) return;
    const art = small || r < 0.65 ? ['.hh.', 'd..d'] : ['..hhh....', '.d...hh..', 'd......hh'];
    stamp(c, x, y, art, { h: c4, d: c1 });
  });
  scatter(c, small ? 6 : 8, 20, (x, y, r) => r > 0.75 && put(c.img, x, y, r > 0.88 ? c0 : c3));
  scatter(c, small ? 30 : 46, 30, (x, y, r, r2) => {
    if (r < 0.5 || !c.t.extra) return;
    const shell = c.t.extra[r2 > 0.5 ? 1 : 0];
    stamp(c, x, y, ['.hh.', 'hshs', '.ss.'], { h: shell, s: c0 });
  });
}

function furrows(c: Ctx) {
  const [c0, c1, c2, c3, c4] = c.t.c;
  const row = c.px / 2;
  const small = c.px === 16;
  for (let y = 0; y < c.n; y++) {
    for (let x = 0; x < c.n; x++) {
      const k = y % row;
      const wobble = noise(x / c.n, y / c.n, c.blocks * 8, c.seed) > 0.55 ? 1 : 0;
      const p = mod(k + wobble, row) / row;
      put(c.img, x, y, p < 0.14 ? c3 : p < 0.45 ? c2 : p < 0.7 ? c1 : c0);
    }
  }
  scatter(c, small ? 5 : 7, 10, (x, y, r) => {
    if (r < 0.55) stamp(c, x, y, ['ll'], { l: r < 0.25 ? c3 : c1 });
  });
  if (c.t.id === 'farm_wet') scatter(c, small ? 9 : 13, 20, (x, y, r) => r > 0.55 && stamp(c, x, y, small ? ['h'] : ['hh'], { h: c4 }));
}

/** Rounded stones separated by gaps (periodic Voronoi with bevel lighting). */
function cobble(c: Ctx) {
  const [c0, c1, c2, c3, c4] = c.t.c;
  const big = c.t.id === 'rock';
  const per = big ? 2 : 3; // stones per tile edge
  const cells = per * c.blocks;
  const cell = c.n / cells;
  const gap = c.px === 16 ? 0.9 : 1.5;
  const points: Array<[number, number, number]> = [];
  for (let j = 0; j < cells; j++) {
    for (let i = 0; i < cells; i++) {
      points[j * cells + i] = [
        (i + 0.15 + hash(i, j, c.seed) * 0.7 + (j % 2) * 0.5) * cell,
        (j + 0.15 + hash(i, j, c.seed + 3) * 0.7) * cell,
        hash(i, j, c.seed + 5),
      ];
    }
  }
  const wrap = (d: number) => d - Math.round(d / c.n) * c.n;
  for (let y = 0; y < c.n; y++) {
    for (let x = 0; x < c.n; x++) {
      let d1 = 1e9, d2 = 1e9, dx = 0, dy = 0, tone = 0;
      const gy = Math.floor(y / cell);
      const gx = Math.floor(x / cell);
      for (let j = gy - 2; j <= gy + 2; j++) {
        for (let i = gx - 2; i <= gx + 2; i++) {
          const [px, py, r] = points[mod(j, cells) * cells + mod(i, cells)];
          const ex = wrap(x + 0.5 - px);
          const ey = wrap(y + 0.5 - py);
          const d = ex * ex + ey * ey;
          if (d < d1) {
            d2 = d1;
            d1 = d;
            dx = ex;
            dy = ey;
            tone = r;
          } else if (d < d2) d2 = d;
        }
      }
      const edge = Math.sqrt(d2) - Math.sqrt(d1);
      const side = (dx + dy) / cell;
      let color = tone > 0.66 ? c3 : tone > 0.25 ? c2 : mix(c2, c1, 0.6);
      if (edge < gap) color = c0;
      else if (edge < gap * 2.4) color = side > 0.1 ? c1 : side < -0.1 ? c4 : color;
      else if (side < -0.3 && hash(x >> 1, y >> 1, c.seed + 8) > 0.7) color = c3;
      put(c.img, x, y, color);
    }
  }
  if (c.t.extra) {
    const moss = c.t.extra[0];
    scatter(c, c.px === 16 ? 18 : 26, 10, (x, y, r) => r > 0.6 && stamp(c, x, y, ['.hh..', 'hmmh.', '.mm.h'], { h: moss, m: mix(moss, c0, 0.4) }));
  }
}

/** Rectangular slabs with bevels; used for flagstones, bricks, planks and checker floors. */
function slabs(c: Ctx) {
  const { t, px, n } = c;
  const [c0, c1, c2, c3, c4] = t.c;
  const small = px === 16;
  const kind = t.kind;
  const h = kind === 'brick' || kind === 'planks' ? px / 4 : px / 2;
  const w = kind === 'brick' ? px / 2 : kind === 'planks' ? px : px / 2;
  const mortar = kind === 'brick' ? t.extra![0] : c0;
  for (let y = 0; y < n; y++) {
    const row = Math.floor(y / h);
    const shift = kind === 'checker' ? 0 : kind === 'brick' ? (row % 2) * (w / 2) : Math.floor(hash(row, 1, c.seed) * w);
    for (let x = 0; x < n; x++) {
      const sx = mod(x + shift, n);
      const col = Math.floor(sx / w);
      const lx = sx % w;
      const ly = y % h;
      const tone = hash(col, row, c.seed + 2);
      let color = tone > 0.66 ? c3 : tone > 0.3 ? c2 : mix(c2, c1, 0.55);
      if (kind === 'checker') color = (col + row) % 2 ? c1 : c3;
      const lightEdge = ly === 0 || lx === 0;
      const darkEdge = ly === h - 2 || lx === w - 2;
      if (lx === w - 1 || ly === h - 1) color = mortar;
      else if (kind === 'checker') {
        if (lightEdge) color = mix(color, c4, 0.45);
        else if (darkEdge) color = mix(color, c0, 0.3);
      } else if (lightEdge) color = mix(color, c4, 0.5);
      else if (darkEdge && !small) color = mix(color, c1, 0.75);
      else if (kind === 'planks') {
        const grain = noise(x / n, y / n, c.blocks * (small ? 8 : 16), c.seed + 9);
        if (hash(Math.floor(x / 5), y, c.seed + 4) > 0.82) color = mix(color, c1, 0.7);
        else if (grain > 0.72) color = mix(color, c3, 0.6);
      } else if (hash(x >> 1, y >> 1, c.seed + 4) > 0.93) color = mix(color, c1, 0.6);
      if (kind === 'planks' && !small && (lx === 2 || lx === w - 4) && ly === Math.floor(h / 2) - 1) color = c0;
      put(c.img, x, y, color);
    }
  }
  if (kind === 'flagstone') {
    scatter(c, small ? 20 : 30, 10, (x, y, r) => r > 0.55 && stamp(c, x, y, ['d...', '.dd.', '...d'], { d: c1 }));
    scatter(c, small ? 22 : 34, 20, (x, y, r) => r > 0.65 && stamp(c, x, y, ['h.h', '.m.'], { h: t.extra![0], m: c0 }));
  }
}

function snow(c: Ctx) {
  const [c0, c1, , c3, c4] = c.t.c;
  const small = c.px === 16;
  ground(c, 0.4);
  scatter(c, small ? 12 : 18, 10, (x, y, r) => {
    if (r < 0.35) return;
    stamp(c, x, y, small || r < 0.7 ? ['.hhh.', 's...s'] : ['...hhhh...', '.hh....hh.', 's........s', '.sssssss..'], { h: c4, s: c1 });
  });
  scatter(c, small ? 9 : 13, 20, (x, y, r) => {
    if (r > 0.85 && !small) stamp(c, x, y, ['.h.', 'hsh', '.h.'], { h: c4, s: c0 });
    else if (r > 0.6) put(c.img, x, y, r > 0.72 ? c3 : c1);
  });
}

function ice(c: Ctx) {
  const [c0, c1, , c3, c4] = c.t.c;
  const small = c.px === 16;
  ground(c, 0.5);
  scatter(c, small ? 10 : 16, 10, (x, y, r) => {
    if (r < 0.3) return;
    const len = small ? 3 : 4 + Math.floor(r * 6);
    for (let k = 0; k < len; k++) put(c.img, x + k, y - k, r > 0.7 ? c4 : c3);
    if (r > 0.7) for (let k = 0; k < len - 2; k++) put(c.img, x + k + 3, y - k, c3);
  });
  scatter(c, small ? 20 : 28, 20, (x, y, r) => {
    if (r > 0.45) stamp(c, x, y, ['d......', '.dd....', '...d...', '...ddd.', '...d..d'], { d: r > 0.75 ? c0 : c1 });
  });
}

function swamp(c: Ctx) {
  const [c0, , , c3, c4] = c.t.c;
  const small = c.px === 16;
  ground(c, 0.7);
  scatter(c, small ? 9 : 14, 10, (x, y, r) => {
    if (r > 0.55) stamp(c, x, y, small ? ['.h.', 'h.h'] : ['.hh.', 'h..h', '.dd.'], { h: c3, d: c0 });
    else if (r > 0.35) stamp(c, x, y, ['ll'], { l: c4 });
  });
  const [pad, flower] = c.t.extra!;
  scatter(c, small ? 21 : 32, 30, (x, y, r, r2) => {
    if (r < 0.4) return;
    const art = small ? ['.pp.', 'pp.p', '.qq.'] : ['..pppp..', '.pppppp.', 'pppp.ppp', 'pppp..pp', '.qqqqqq.', '..qqqq..'];
    stamp(c, x, y, art, { p: pad, q: mix(pad, c0, 0.5) });
    if (r2 > 0.6) stamp(c, x + 1, y, ['.f.', 'fyf'], { f: flower, y: '#ffe27a' });
  });
}

/** Soft moving patches plus crests that swell and fade; loops over FRAMES. */
function water(c: Ctx, frame: number) {
  const [, c1, c2, c3, c4] = c.t.c;
  const small = c.px === 16;
  const phase = frame / FRAMES;
  const cells = c.blocks * 3;
  for (let y = 0; y < c.n; y++) {
    for (let x = 0; x < c.n; x++) {
      const sway = Math.round(Math.sin((y / c.n) * Math.PI * 2 * c.blocks * 2 + phase * Math.PI * 2) * (small ? 0.6 : 1.2));
      const u = (x + sway) / c.n;
      const v = noise(u, y / c.n, cells, c.seed) * 0.65 + noise(u, (y / c.n) * 2, cells * 2, c.seed + 1) * 0.35;
      put(c.img, x, y, v < 0.39 ? c1 : v > 0.66 ? mix(c2, c3, 0.3) : c2);
    }
  }
  const arts = small
    ? [['hh'], ['.hh.', 'h..h'], ['h..h']]
    : [['.hhh.', 'h...h'], ['...hhhh...', '.hh....hh.', 'h........h'], ['.ll....ll.', 'l........l']];
  scatter(c, small ? 10 : 17, 40, (x, y, r, r2) => {
    const step = Math.floor(mod(phase + r2, 1) * 6);
    if (r < 0.25 || step > 2) return;
    stamp(c, x + step, y, arts[step], { h: step === 1 ? c4 : c3, l: c3 });
  });
  scatter(c, small ? 19 : 29, 50, (x, y, r, r2) => {
    const step = Math.floor(mod(phase + r2, 1) * FRAMES);
    if (r < 0.6 || step > 2) return;
    stamp(c, x, y, step === 1 && !small ? ['.h.', 'hhh', '.h.'] : ['h'], { h: c4 });
  });
}

function lava(c: Ctx, frame: number) {
  const [c0, c1, c2, c3, c4] = c.t.c;
  const phase = (frame / FRAMES) * Math.PI * 2;
  const cells = c.blocks * 3;
  for (let y = 0; y < c.n; y++) {
    for (let x = 0; x < c.n; x++) {
      const u = x / c.n;
      const v = y / c.n;
      const a = noise(u, v, cells, c.seed);
      const vein = Math.abs(a - 0.5) - Math.sin(phase + noise(u, v, c.blocks * 2, c.seed + 2) * 12) * 0.012;
      const crust = noise(u, v, cells * 3, c.seed + 3);
      put(c.img, x, y, vein < 0.025 ? c4 : vein < 0.065 ? c3 : vein < 0.1 ? c2 : crust > 0.62 ? c1 : c0);
    }
  }
  scatter(c, c.px === 16 ? 18 : 28, 40, (x, y, r, r2) => {
    const step = Math.floor(mod(frame / FRAMES + r2, 1) * FRAMES);
    if (r < 0.55 || step > 3) return;
    const art = [['y'], ['.y.', 'yoy'], ['.yy.', 'y..y', '.oo.'], ['y..y', '....', '.o..']][step];
    stamp(c, x, y, art, { y: c4, o: c3 });
  });
}

const PAINTERS: Record<Terrain['kind'], (c: Ctx, frame: number) => void> = {
  water, lava, ice, swamp, sand, soil, furrows, gravel, turf, cobble,
  flagstone: slabs, brick: slabs, planks: slabs, checker: slabs, snow,
};

export function paintBlock(t: Terrain, px: 16 | 32, blocks: number, seed: number, frame = 0): Pixels {
  const n = px * blocks;
  const img = createPixels(n, n);
  PAINTERS[t.kind]({ img, t, px, n, blocks, seed }, frame);
  return img;
}
