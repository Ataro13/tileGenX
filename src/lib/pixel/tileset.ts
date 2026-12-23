/** Atlas layout, autotiling and engine metadata. No DOM dependencies. */
import {
  VARIANT_COUNT,
  createPixels,
  hash,
  renderOverlay,
  renderTile,
  type Pixels,
  type TileSize,
} from './generator';
import { TERRAINS } from './terrains';

export const COLUMNS = 16;
export const ROWS = TERRAINS.length * 2;
export const FRAME_MS = 220;

/** Row 2t: 16 overlay masks. Row 2t+1: variants (water: animation frames). */
export const overlayId = (terrain: number, mask: number) => terrain * 2 * COLUMNS + mask;
export const variantId = (terrain: number, variant: number) => (terrain * 2 + 1) * COLUMNS + variant;

export interface Tileset {
  size: TileSize;
  seed: number;
  /** indexed by atlas tile id; empty slots are undefined */
  tiles: Array<Pixels | undefined>;
}

export function buildTileset(size: TileSize, seed: number): Tileset {
  const tiles: Array<Pixels | undefined> = new Array(COLUMNS * ROWS);
  TERRAINS.forEach((t, ti) => {
    for (let v = 0; v < VARIANT_COUNT; v++) tiles[variantId(ti, v)] = renderTile(t, size, seed, v);
    const full = tiles[variantId(ti, 0)]!;
    for (let m = 0; m < 16; m++) tiles[overlayId(ti, m)] = renderOverlay(t, size, seed, m, full);
  });
  return { size, seed, tiles };
}

/** Packs the atlas. `extrude` repeats border pixels to stop texture bleeding. */
export function buildAtlas(set: Tileset, extrude: number): Pixels {
  const { size } = set;
  const cell = size + extrude * 2;
  const atlas = createPixels(COLUMNS * cell, ROWS * cell);
  set.tiles.forEach((tile, id) => {
    if (!tile) return;
    const ox = (id % COLUMNS) * cell;
    const oy = Math.floor(id / COLUMNS) * cell;
    for (let y = 0; y < cell; y++) {
      for (let x = 0; x < cell; x++) {
        const sx = Math.min(size - 1, Math.max(0, x - extrude));
        const sy = Math.min(size - 1, Math.max(0, y - extrude));
        const s = (sy * size + sx) * 4;
        atlas.data.set(tile.data.subarray(s, s + 4), ((oy + y) * atlas.width + ox + x) * 4);
      }
    }
  });
  return atlas;
}

// ---------------------------------------------------------------------------
// Map: terrain is stored on cell corners, shape (height + 1) x (width + 1)
// ---------------------------------------------------------------------------

export type Vertices = number[][];

export function createMap(width: number, height: number, fill: number): Vertices {
  return Array.from({ length: height + 1 }, () => new Array<number>(width + 1).fill(fill));
}

export function randomMap(width: number, height: number, seed: number): Vertices {
  const value = (x: number, y: number, s: number, scale: number) => {
    const gx = x / scale, gy = y / scale;
    const x0 = Math.floor(gx), y0 = Math.floor(gy);
    const fx = gx - x0, fy = gy - y0;
    const a = hash(x0, y0, s) + (hash(x0 + 1, y0, s) - hash(x0, y0, s)) * fx;
    const b = hash(x0, y0 + 1, s) + (hash(x0 + 1, y0 + 1, s) - hash(x0, y0 + 1, s)) * fx;
    return a + (b - a) * fy;
  };
  return createMap(width, height, 0).map((row, y) =>
    row.map((_, x) => {
      const h = value(x, y, seed, 6) * 0.75 + value(x, y, seed + 1, 3) * 0.25;
      if (h < 0.34) return 0; // water
      if (h < 0.42) return 1; // sand
      if (value(x, y, seed + 2, 4) > 0.7) return 2; // dirt
      if (h > 0.72) return value(x, y, seed + 3, 5) > 0.5 ? 5 : 4; // snow / stone
      return 3; // grass
    }),
  );
}

/** Tiles to draw for one cell, one slot per terrain layer (-1 = nothing). Slot 0 is the ground. */
export function cellTiles(map: Vertices, x: number, y: number, seed: number): number[] {
  const corners = [map[y][x], map[y][x + 1], map[y + 1][x], map[y + 1][x + 1]];
  const low = Math.min(...corners);
  const layers = new Array<number>(TERRAINS.length).fill(-1);
  const uniform = corners.every((c) => c === low);
  const r = hash(x, y, seed + 77);
  const variant = uniform && low !== 0 && r > 0.72 ? 1 + Math.floor(((r - 0.72) / 0.28) * (VARIANT_COUNT - 1)) : 0;
  layers[0] = variantId(low, variant);
  for (let t = low + 1; t < TERRAINS.length; t++) {
    if (!corners.includes(t)) continue;
    const mask = corners.reduce((m, c, i) => (c >= t ? m | (1 << i) : m), 0);
    layers[t] = overlayId(t, mask);
  }
  return layers;
}

/** A cell is blocked if two or more of its corners are not walkable. */
export function collisionGrid(map: Vertices): number[][] {
  return map.slice(1).map((_, y) =>
    map[0].slice(1).map((_, x) => {
      const corners = [map[y][x], map[y][x + 1], map[y + 1][x], map[y + 1][x + 1]];
      return corners.filter((c) => !TERRAINS[c].walkable).length >= 2 ? 1 : 0;
    }),
  );
}

// ---------------------------------------------------------------------------
// Engine metadata: own JSON + Tiled (.tsx / .tmj)
// ---------------------------------------------------------------------------

const range = (n: number) => Array.from({ length: n }, (_, i) => i);

export function tilesetMeta(size: TileSize, extrude: number) {
  return {
    image: 'tileset.png',
    tileSize: size,
    columns: COLUMNS,
    rows: ROWS,
    margin: extrude,
    spacing: extrude * 2,
    frameMs: FRAME_MS,
    maskBits: { topLeft: 1, topRight: 2, bottomLeft: 4, bottomRight: 8 },
    terrains: TERRAINS.map((t, i) => ({
      id: t.id,
      priority: i,
      walkable: t.walkable,
      speed: t.speed,
      overlay: range(16).map((m) => overlayId(i, m)),
      variants: t.id === 'water' ? [variantId(i, 0)] : range(VARIANT_COUNT).map((v) => variantId(i, v)),
      animation: t.id === 'water' ? range(VARIANT_COUNT).map((v) => variantId(i, v)) : null,
    })),
  };
}

export function tiledTileset(size: TileSize, extrude: number) {
  const water = variantId(0, 0);
  const cell = size + extrude * 2;
  return {
    name: `ground_${size}`,
    image: 'tileset.png',
    imagewidth: COLUMNS * cell,
    imageheight: ROWS * cell,
    tilewidth: size,
    tileheight: size,
    margin: extrude,
    spacing: extrude * 2,
    columns: COLUMNS,
    tilecount: COLUMNS * ROWS,
    tiles: [
      { id: water, animation: range(VARIANT_COUNT).map((v) => ({ tileid: water + v, duration: FRAME_MS })) },
    ],
    wangsets: TERRAINS.map((t, i) => {
      const wang = (tileid: number, m: number) => {
        const c = (bit: number) => (m & bit ? 2 : 1);
        // Tiled order: top, top-right, right, bottom-right, bottom, bottom-left, left, top-left
        return { tileid, wangid: [0, c(2), 0, c(8), 0, c(4), 0, c(1)] };
      };
      return {
        name: t.id,
        type: 'corner',
        tile: -1,
        colors: [
          { name: 'empty', color: '#000000', probability: 1, tile: -1 },
          { name: t.id, color: t.shades[1], probability: 1, tile: -1 },
        ],
        wangtiles: [
          ...range(16).map((m) => wang(overlayId(i, m), m)),
          ...range(t.id === 'water' ? 1 : VARIANT_COUNT).map((v) => wang(variantId(i, v), 15)),
        ],
      };
    }),
  };
}

export function tiledTsx(size: TileSize, extrude: number): string {
  const s = tiledTileset(size, extrude);
  const wangsets = s.wangsets
    .map(
      (w) =>
        `  <wangset name="${w.name}" type="corner" tile="-1">\n` +
        w.colors.map((c) => `   <wangcolor name="${c.name}" color="${c.color}" tile="-1" probability="1"/>\n`).join('') +
        w.wangtiles.map((t) => `   <wangtile tileid="${t.tileid}" wangid="${t.wangid.join(',')}"/>\n`).join('') +
        '  </wangset>\n',
    )
    .join('');
  const tiles = s.tiles
    .map(
      (t) =>
        ` <tile id="${t.id}">\n  <animation>\n` +
        t.animation.map((f) => `   <frame tileid="${f.tileid}" duration="${f.duration}"/>\n`).join('') +
        '  </animation>\n </tile>\n',
    )
    .join('');
  return (
    '<?xml version="1.0" encoding="UTF-8"?>\n' +
    `<tileset version="1.10" name="${s.name}" tilewidth="${size}" tileheight="${size}" spacing="${s.spacing}" margin="${s.margin}" tilecount="${s.tilecount}" columns="${s.columns}">\n` +
    ` <image source="tileset.png" width="${s.imagewidth}" height="${s.imageheight}"/>\n` +
    tiles +
    ` <wangsets>\n${wangsets} </wangsets>\n</tileset>\n`
  );
}

export function tiledMap(map: Vertices, size: TileSize, extrude: number, seed: number) {
  const height = map.length - 1;
  const width = map[0].length - 1;
  const cells = range(width * height).map((i) => cellTiles(map, i % width, Math.floor(i / width), seed));
  const layer = (id: number, name: string, data: number[]) => ({
    id, name, data, width, height, type: 'tilelayer', x: 0, y: 0, opacity: 1, visible: true,
  });
  return {
    type: 'map',
    version: '1.10',
    orientation: 'orthogonal',
    renderorder: 'right-down',
    infinite: false,
    width,
    height,
    tilewidth: size,
    tileheight: size,
    nextlayerid: TERRAINS.length + 2,
    nextobjectid: 1,
    tilesets: [{ firstgid: 1, ...tiledTileset(size, extrude) }],
    layers: [
      ...TERRAINS.map((t, i) => layer(i + 1, i === 0 ? 'ground' : t.id, cells.map((c) => c[i] + 1))),
      // hidden collision layer: any non-zero cell is blocked
      { ...layer(TERRAINS.length + 1, 'collision', collisionGrid(map).flat().map((b) => (b ? variantId(0, 0) + 1 : 0))), visible: false },
    ],
  };
}
