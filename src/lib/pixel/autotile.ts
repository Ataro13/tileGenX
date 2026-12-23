/** Corner (Wang) masks, terrain edges and animated shore lines. */
import { createPixels, mix, mod, noise, put, scale2x, smooth, hash, type Pixels, type TileSize } from './core';
import type { Terrain } from './terrains';
import { FRAMES } from './textures';

/** 1 where the upper terrain covers the pixel. mask bits: 1 TL, 2 TR, 4 BL, 8 BR. */
export interface Mask {
  px: number;
  mask: number;
  /** has a margin of `pad` pixels around the tile so edges know their neighbours */
  at: (x: number, y: number) => boolean;
}

export function makeMask(mask: number, px: number, seed: number): Mask {
  const pad = 10;
  const w = px + pad * 2;
  const bits = new Uint8Array(w * w);
  const corner = (bit: number) => (mask & bit ? 1 : 0);
  const clamp = (n: number) => Math.min(1, Math.max(0, n));
  for (let y = -pad; y < px + pad; y++) {
    for (let x = -pad; x < px + pad; x++) {
      const u = smooth(clamp((x + 0.5) / px));
      const v = smooth(clamp((y + 0.5) / px));
      const top = corner(1) + (corner(2) - corner(1)) * u;
      const bottom = corner(4) + (corner(8) - corner(4)) * u;
      const jitter = noise(mod(x, px) / px, mod(y, px) / px, px === 16 ? 3 : 4, seed) - 0.5;
      bits[(y + pad) * w + x + pad] = top + (bottom - top) * v + jitter * 0.34 > 0.5 ? 1 : 0;
    }
  }
  return { px, mask, at: (x, y) => bits[(y + pad) * w + x + pad] === 1 };
}

/** Upper terrain cut out by the mask, with outline, shadow and 3/4-view lip. */
export function paintOverlay(t: Terrain, fill: Pixels, ox: number, oy: number, m: Mask, seed: number): Pixels {
  const { px } = m;
  const out = createPixels(px, px);
  if (m.mask === 0) return out;
  const copy = (x: number, y: number) => {
    const from = ((oy + y) * fill.width + ox + x) * 4;
    out.data.set(fill.data.subarray(from, from + 4), (y * px + x) * 4);
  };
  if (m.mask === 15) {
    for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) copy(x, y);
    return out;
  }
  const lip = px === 16 ? 1 : 2;
  const lit = t.c[t.edge === 'snow' ? 4 : 3];
  const side = mix(t.rim, t.c[0], 0.5);
  for (let y = 0; y < px; y++) {
    for (let x = 0; x < px; x++) {
      if (m.at(x, y)) {
        copy(x, y);
        const openBelow = !m.at(x, y + 1);
        const open = openBelow || !m.at(x - 1, y) || !m.at(x + 1, y) || !m.at(x, y - 1);
        if (open) put(out, x, y, t.edge === 'snow' && !openBelow ? t.c[1] : t.rim);
        else if (t.edge === 'hard' && !m.at(x, y + 1 + lip)) put(out, x, y, side);
        else if (t.edge === 'fringe' && !m.at(x, y + 2)) put(out, x, y, t.c[1]);
        else if (!m.at(x, y - 2) || !m.at(x - 2, y)) put(out, x, y, lit, t.edge === 'soft' ? 110 : 190);
        continue;
      }
      // drop shadow under the lower edge
      let depth = 0;
      for (let d = 1; d <= lip + (t.edge === 'soft' ? 0 : 1) && !depth; d++) if (m.at(x, y - d)) depth = d;
      if (depth) put(out, x, y, '#1c2233', depth === 1 ? 80 : 45);
      // grass blades hanging over the border
      if (t.edge === 'fringe' && hash(x, y, seed) > 0.62) {
        if (m.at(x, y + 1)) put(out, x, y, hash(y, x, seed) > 0.5 ? t.c[3] : t.rim);
        else if (m.at(x, y - 1)) put(out, x, y, t.rim);
      }
    }
  }
  return out;
}

/** Shallow water and pulsing foam (or lava glow) around land. Transparent elsewhere. */
export function paintShore(liquid: Terrain, m: Mask, frame: number): Pixels {
  const { px } = m;
  const out = createPixels(px, px);
  const unit = px / 16;
  const reach = Math.round(5 * unit);
  const lavaShore = liquid.kind === 'lava';
  const wave = Math.sin((frame / FRAMES) * Math.PI * 2);
  for (let y = 0; y < px; y++) {
    for (let x = 0; x < px; x++) {
      if (m.at(x, y)) continue;
      let best = 99;
      for (let j = -reach; j <= reach; j++) {
        for (let i = -reach; i <= reach; i++) {
          if (m.at(x + i, y + j)) best = Math.min(best, Math.hypot(i, j));
        }
      }
      const d = best / unit;
      const ripple = Math.sin(((x + y) / px) * Math.PI * 4 + (frame / FRAMES) * Math.PI * 2) * 0.35;
      if (lavaShore) {
        if (d <= 1.4) put(out, x, y, liquid.c[4]);
        else if (d <= 2.6 + wave * 0.4) put(out, x, y, liquid.c[3], 210);
        else if (d <= 4) put(out, x, y, liquid.c[2], 120);
        continue;
      }
      if (d <= 1.3 + wave * 0.35 + ripple * 0.5) put(out, x, y, liquid.c[4]);
      else if (d <= 2.6) put(out, x, y, liquid.c[3], 225);
      else if (Math.abs(d - (3.5 + wave * 0.7 + ripple)) < 0.45) put(out, x, y, liquid.c[4], 150);
      else if (d <= 4.8) put(out, x, y, liquid.c[3], 100);
    }
  }
  return out;
}

export function upscaleTile(tile: Pixels, size: TileSize): Pixels {
  return size === 64 ? scale2x(tile, false) : tile;
}
