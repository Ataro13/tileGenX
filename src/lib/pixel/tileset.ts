/** Atlas layout, map model and autotiling. No DOM. */
import { blit, createPixels, crop, hash, noise, scale2x, type Pixels, type TileSize } from './core';
import { makeMask, paintOverlay, paintShore, upscaleTile, type Mask } from './autotile';
import { grade, type Mood } from './grade';
import { PROPS, renderProp } from './props';
import { TERRAINS, isLiquid, terrainIndex } from './terrains';
import { FRAMES, paintBlock } from './textures';

export { FRAMES };
export const BLOCK = 4; // a terrain texture spans BLOCK x BLOCK tiles
export const POSITIONS = BLOCK * BLOCK;
export const PER_TERRAIN = 256;
export const COLUMNS = 64;
export const FRAME_MS = 170;

/**
 * Every terrain owns 256 consecutive ids.
 * Land:   position (0..15) * 16 + corner mask.  Mask 15 is the full tile.
 * Liquid: frame * 16 + position (0..127), then 128 + frame * 16 + land mask (shore).
 */
export const landId = (t: number, position: number, mask: number) => t * PER_TERRAIN + position * 16 + mask;
export const liquidId = (t: number, position: number, frame: number) => t * PER_TERRAIN + frame * 16 + position;
export const shoreId = (t: number, mask: number, frame: number) => t * PER_TERRAIN + 128 + frame * 16 + mask;
export const fillId = (t: number, position: number) => (isLiquid(t) ? liquidId(t, position, 0) : landId(t, position, 15));

export const rows = () => Math.ceil((TERRAINS.length * PER_TERRAIN) / COLUMNS);

export interface Tileset {
  size: TileSize;
  seed: number;
  mood: Mood;
  /** all tiles without extrusion, COLUMNS wide */
  atlas: Pixels;
  /** one seamless BLOCK x BLOCK texture per terrain */
  blocks: Pixels[];
  props: Pixels[];
}

export const tileRect = (id: number, size: number, extrude = 0) => ({
  x: (id % COLUMNS) * (size + extrude * 2) + extrude,
  y: Math.floor(id / COLUMNS) * (size + extrude * 2) + extrude,
});

export const getTile = (set: Tileset, id: number) => {
  const { x, y } = tileRect(id, set.size);
  return crop(set.atlas, x, y, set.size, set.size);
};

const nativeSize = (size: TileSize) => (size === 16 ? 16 : 32);
const terrainSeed = (seed: number, t: number) => seed + t * 1009;

function makeMasks(px: number, seed: number): Mask[] {
  return Array.from({ length: 16 }, (_, m) => makeMask(m, px, seed + 5));
}

/** `only` limits the work to some terrains (their tiles stay at the usual ids). */
export function buildTileset(size: TileSize, seed: number, only?: number[], mood: Mood = 'day'): Tileset {
  const px = nativeSize(size);
  const atlas = createPixels(COLUMNS * size, rows() * size);
  const masks = makeMasks(px, seed);
  const blocks: Pixels[] = [];
  const place = (id: number, tile: Pixels) => {
    const { x, y } = tileRect(id, size);
    blit(atlas, tile, x, y);
  };

  // shore lines do not depend on the liquid texture, so compute them once per kind
  const shores = new Map<string, Pixels[]>();

  TERRAINS.forEach((t, ti) => {
    if (only && !only.includes(ti)) return;
    const s = terrainSeed(seed, ti);
    const frames = isLiquid(ti) ? FRAMES : 1;
    for (let f = 0; f < frames; f++) {
      const native = paintBlock(t, px, BLOCK, s, f);
      const block = size === 64 ? scale2x(native, true) : native;
      if (f === 0) blocks[ti] = block;
      for (let p = 0; p < POSITIONS; p++) {
        const bx = p % BLOCK;
        const by = Math.floor(p / BLOCK);
        if (isLiquid(ti)) place(liquidId(ti, p, f), crop(block, bx * size, by * size, size, size));
        else {
          place(landId(ti, p, 15), crop(block, bx * size, by * size, size, size));
          for (let m = 1; m < 15; m++) {
            place(landId(ti, p, m), upscaleTile(paintOverlay(t, native, bx * px, by * px, masks[m], s), size));
          }
        }
      }
    }
    if (isLiquid(ti)) {
      let shore = shores.get(t.kind);
      if (!shore) {
        shore = [];
        for (let f = 0; f < FRAMES; f++) for (let m = 1; m < 15; m++) shore[f * 16 + m] = upscaleTile(paintShore(t, masks[m], f), size);
        shores.set(t.kind, shore);
      }
      shore.forEach((tile, i) => place(shoreId(ti, i % 16, Math.floor(i / 16)), tile));
    }
  });

  grade(atlas, mood);
  blocks.forEach((b) => grade(b, mood));
  return { size, seed, mood, atlas, blocks, props: PROPS.map((p) => renderProp(p, size, seed, mood)) };
}

/**
 * Compact sheet for hand painting in Tiled / Godot: one row per terrain,
 * 16 corner masks, built from a single seamless tile.
 */
export function buildAutotileSheet(size: TileSize, seed: number, mood: Mood = 'day'): Pixels {
  const px = nativeSize(size);
  const sheet = createPixels(16 * size, TERRAINS.length * size);
  const masks = makeMasks(px, seed);
  TERRAINS.forEach((t, ti) => {
    const s = terrainSeed(seed, ti);
    const native = paintBlock(t, px, 1, s);
    for (let m = 1; m < 16; m++) {
      blit(sheet, upscaleTile(paintOverlay(t, native, 0, 0, masks[m], s), size), m * size, ti * size);
    }
  });
  return grade(sheet, mood);
}

export function extrudeAtlas(set: Tileset, extrude: number): Pixels {
  if (extrude === 0) return set.atlas;
  const { size } = set;
  const cell = size + extrude * 2;
  const out = createPixels(COLUMNS * cell, rows() * cell);
  const src = new Uint32Array(set.atlas.data.buffer);
  const dst = new Uint32Array(out.data.buffer);
  for (let id = 0; id < TERRAINS.length * PER_TERRAIN; id++) {
    const from = tileRect(id, size);
    const to = tileRect(id, size, extrude);
    for (let y = -extrude; y < size + extrude; y++) {
      for (let x = -extrude; x < size + extrude; x++) {
        const sx = from.x + Math.min(size - 1, Math.max(0, x));
        const sy = from.y + Math.min(size - 1, Math.max(0, y));
        dst[(to.y + y) * out.width + to.x + x] = src[sy * set.atlas.width + sx];
      }
    }
  }
  return out;
}

// ---------------------------------------------------------------------------
// Map: terrain lives on cell corners, props on cells
// ---------------------------------------------------------------------------

export interface GameMap {
  width: number;
  height: number;
  vertices: number[][];
  /** prop index or -1 */
  props: number[][];
}

const grid = (w: number, h: number, v: number) => Array.from({ length: h }, () => new Array<number>(w).fill(v));

export function createMap(width: number, height: number, fill: number): GameMap {
  return { width, height, vertices: grid(width + 1, height + 1, fill), props: grid(width, height, -1) };
}

export function corners(map: GameMap, x: number, y: number) {
  return [map.vertices[y][x], map.vertices[y][x + 1], map.vertices[y + 1][x], map.vertices[y + 1][x + 1]];
}

export function scatterProps(map: GameMap, seed: number): GameMap {
  const next = { ...map, props: grid(map.width, map.height, -1) };
  for (let y = 0; y < map.height; y++) {
    for (let x = 0; x < map.width; x++) {
      const c = corners(map, x, y);
      if (c.some((v) => v !== c[0])) continue;
      const id = TERRAINS[c[0]].id;
      const options = PROPS.map((p, i) => ({ i, p })).filter(({ p }) => p.weight > 0 && p.on.includes(id));
      const density = id === 'forest' ? 0.4 : id === 'water' ? 0.06 : 0.17;
      if (!options.length || hash(x, y, seed + 40) > density) continue;
      let r = hash(x, y, seed + 41) * options.reduce((n, o) => n + o.p.weight, 0);
      next.props[y][x] = (options.find((o) => (r -= o.p.weight) <= 0) ?? options[0]).i;
    }
  }
  return next;
}

export type Biome = 'valley' | 'autumn' | 'winter' | 'desert';

export function randomMap(width: number, height: number, seed: number, biome: Biome = 'valley'): GameMap {
  const map = createMap(width, height, 0);
  const value = (x: number, y: number, s: number, scale: number) => noise(x / scale / 64, y / scale / 64, 64, seed + s);
  const palette = {
    valley: { shore: 'sand', main: 'grass', alt: 'meadow', woods: 'forest', high: 'rock', extra: 'sakura', liquid: 'water' },
    autumn: { shore: 'dirt', main: 'autumn', alt: 'grass', woods: 'forest', high: 'gravel', extra: 'mud', liquid: 'water' },
    winter: { shore: 'ice', main: 'snow', alt: 'snow', woods: 'gravel', high: 'rock', extra: 'ice', liquid: 'water' },
    desert: { shore: 'sand', main: 'sand', alt: 'clay', woods: 'dirt', high: 'rock', extra: 'gravel', liquid: 'water' },
  }[biome];
  const t = (id: string) => terrainIndex(id);
  const road = Math.floor(height * (0.35 + hash(1, 2, seed) * 0.3));
  map.vertices = map.vertices.map((row, y) =>
    row.map((_, x) => {
      const h = value(x, y, 1, 9) * 0.72 + value(x, y, 2, 4) * 0.28;
      if (h < 0.36) return t(palette.liquid);
      if (h < 0.42) return t(palette.shore);
      const bend = Math.round((value(x, 0, 3, 6) - 0.5) * 6);
      if (Math.abs(y - road - bend) < 1) return t('path');
      if (h > 0.73) return t(palette.high);
      if (value(x, y, 4, 6) > 0.67) return t(palette.woods);
      if (value(x, y, 5, 5) > 0.66) return t(palette.alt);
      if (value(x, y, 6, 5) > 0.76) return t(palette.extra);
      return t(palette.main);
    }),
  );
  const out = scatterProps(map, seed);
  const house = PROPS.findIndex((p) => p.id === (biome === 'autumn' ? 'spooky_house' : biome === 'desert' ? 'stall' : 'cottage'));
  const main = t(palette.main);
  // clear a spot near the road and put a house there
  for (let tries = 0; tries < 200; tries++) {
    const x = 3 + Math.floor(hash(tries, 7, seed) * (width - 7));
    const y = 5 + Math.floor(hash(tries, 8, seed) * (height - 7));
    const area = out.vertices.slice(y - 2, y + 3).flatMap((row) => row.slice(x - 2, x + 4));
    if (area.some((v) => v === t(palette.liquid) || v === t(palette.high))) continue;
    for (let j = y - 3; j <= y + 1; j++) for (let i = x - 2; i <= x + 3; i++) if (out.props[j]?.[i] !== undefined) out.props[j][i] = -1;
    for (let j = y - 1; j <= y + 1; j++) for (let i = x - 2; i <= x + 3; i++) if (out.vertices[j][i] !== t('path')) out.vertices[j][i] = main;
    out.props[y][x] = house;
    break;
  }
  return out;
}

/** Tile ids of one cell from bottom to top. `frame` animates liquids. */
export function cellTiles(map: GameMap, x: number, y: number, frame = 0): number[] {
  const position = (y % BLOCK) * BLOCK + (x % BLOCK);
  let c = corners(map, x, y);
  // where water meets lava the lava corners cool down into rock
  const water = terrainIndex('water');
  const lava = terrainIndex('lava');
  if (c.includes(water) && c.includes(lava)) c = c.map((v) => (v === lava ? terrainIndex('rock') : v));
  const low = Math.min(...c);
  const maskAbove = (t: number) => c.reduce((m, v, i) => (v >= t ? m | (1 << i) : m), 0);
  const out: number[] = [];
  if (isLiquid(low)) {
    out.push(liquidId(low, position, frame));
    const land = maskAbove(low + 1);
    if (land > 0 && land < 15) out.push(shoreId(low, land, frame));
  } else out.push(landId(low, position, 15));
  for (let t = low + 1; t < TERRAINS.length; t++) if (c.includes(t)) out.push(landId(t, position, maskAbove(t)));
  return out;
}

/** Large props (houses) block several cells around the one they stand on. */
function blockedByProp(map: GameMap, x: number, y: number) {
  for (let j = y; j <= Math.min(map.height - 1, y + 2); j++) {
    for (let i = Math.max(0, x - 3); i <= Math.min(map.width - 1, x + 3); i++) {
      const p = map.props[j][i] >= 0 ? PROPS[map.props[j][i]] : null;
      if (!p?.solid) continue;
      const [fw, fh] = p.foot ?? [1, 1];
      if (j - y < fh && x >= i - Math.floor((fw - 1) / 2) && x <= i + Math.ceil((fw - 1) / 2)) return true;
    }
  }
  return false;
}

/** Blocked by a solid prop, or by two or more unwalkable corners. */
export function collisionGrid(map: GameMap): number[][] {
  return grid(map.width, map.height, 0).map((row, y) =>
    row.map((_, x) => {
      if (blockedByProp(map, x, y)) return 1;
      return corners(map, x, y).filter((c) => !TERRAINS[c].walkable).length >= 2 ? 1 : 0;
    }),
  );
}

/** Top-left pixel of a prop: centred on its cell, feet at the cell bottom. */
export function propOrigin(prop: number, x: number, y: number, size: number) {
  const p = PROPS[prop];
  const k = size / 32;
  const even = (p.foot?.[0] ?? 1) % 2 === 0 ? size / 2 : 0;
  return { x: Math.round((x + 0.5) * size + even - (p.w * k) / 2), y: Math.round((y + 1) * size - p.h * k + 2 * k) };
}
