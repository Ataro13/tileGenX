/** Engine metadata: own JSON and Tiled (.tsx / .tmj). */
import type { TileSize } from './core';
import { PROPS } from './props';
import { TERRAINS, isLiquid } from './terrains';
import {
  BLOCK, COLUMNS, FRAMES, FRAME_MS, PER_TERRAIN, POSITIONS,
  cellTiles, collisionGrid, liquidId, propOrigin, rows, shoreId, type GameMap,
} from './tileset';

const range = (n: number) => Array.from({ length: n }, (_, i) => i);

export function tilesetMeta(size: TileSize, extrude: number) {
  return {
    image: 'tileset.png',
    tileSize: size,
    block: BLOCK,
    columns: COLUMNS,
    rows: rows(),
    margin: extrude,
    spacing: extrude * 2,
    frames: FRAMES,
    frameMs: FRAME_MS,
    maskBits: { topLeft: 1, topRight: 2, bottomLeft: 4, bottomRight: 8 },
    terrains: TERRAINS.map((t, i) => ({
      id: t.id,
      priority: i,
      walkable: t.walkable,
      speed: t.speed,
      firstId: i * PER_TERRAIN,
      liquid: isLiquid(i),
    })),
  };
}

function animations() {
  return TERRAINS.flatMap((_, t) => {
    if (!isLiquid(t)) return [];
    const make = (id: (f: number) => number) => ({ id: id(0), animation: range(FRAMES).map((f) => ({ tileid: id(f), duration: FRAME_MS })) });
    return [
      ...range(POSITIONS).map((p) => make((f) => liquidId(t, p, f))),
      ...range(14).map((m) => make((f) => shoreId(t, m + 1, f))),
    ];
  });
}

export function tiledTileset(size: TileSize, extrude: number) {
  const cell = size + extrude * 2;
  return {
    name: `cozy_${size}`,
    image: 'tileset.png',
    imagewidth: COLUMNS * cell,
    imageheight: rows() * cell,
    tilewidth: size,
    tileheight: size,
    margin: extrude,
    spacing: extrude * 2,
    columns: COLUMNS,
    tilecount: COLUMNS * rows(),
    tiles: animations(),
  };
}

const xmlHead = '<?xml version="1.0" encoding="UTF-8"?>\n';

export function tiledTsx(size: TileSize, extrude: number): string {
  const s = tiledTileset(size, extrude);
  const tiles = s.tiles
    .map((t) => ` <tile id="${t.id}">\n  <animation>\n${t.animation.map((f) => `   <frame tileid="${f.tileid}" duration="${f.duration}"/>\n`).join('')}  </animation>\n </tile>\n`)
    .join('');
  return (
    xmlHead +
    `<tileset version="1.10" name="${s.name}" tilewidth="${size}" tileheight="${size}" spacing="${s.spacing}" margin="${s.margin}" tilecount="${s.tilecount}" columns="${s.columns}">\n` +
    ` <image source="tileset.png" width="${s.imagewidth}" height="${s.imageheight}"/>\n${tiles}</tileset>\n`
  );
}

/** Terrain brushes for the compact sheet (autotile.png). */
export function autotileTsx(size: TileSize): string {
  const sets = TERRAINS.map((t, row) => {
    const tiles = range(16)
      .map((m) => {
        const c = (bit: number) => (m & bit ? 2 : 1);
        // Tiled order: top, top-right, right, bottom-right, bottom, bottom-left, left, top-left
        return `   <wangtile tileid="${row * 16 + m}" wangid="0,${c(2)},0,${c(8)},0,${c(4)},0,${c(1)}"/>\n`;
      })
      .join('');
    return (
      `  <wangset name="${t.id}" type="corner" tile="-1">\n` +
      `   <wangcolor name="empty" color="#000000" tile="-1" probability="1"/>\n` +
      `   <wangcolor name="${t.id}" color="${t.c[2]}" tile="-1" probability="1"/>\n${tiles}  </wangset>\n`
    );
  }).join('');
  return (
    xmlHead +
    `<tileset version="1.10" name="autotile_${size}" tilewidth="${size}" tileheight="${size}" tilecount="${TERRAINS.length * 16}" columns="16">\n` +
    ` <image source="autotile.png" width="${16 * size}" height="${TERRAINS.length * size}"/>\n <wangsets>\n${sets} </wangsets>\n</tileset>\n`
  );
}

export function tiledMap(map: GameMap, size: TileSize, extrude: number) {
  const { width, height } = map;
  const cells = range(width * height).map((i) => cellTiles(map, i % width, Math.floor(i / width)));
  const depth = Math.max(...cells.map((c) => c.length));
  const base = { type: 'tilelayer', width, height, x: 0, y: 0, opacity: 1, visible: true };
  const layers: object[] = range(depth).map((d) => ({
    ...base, id: d + 1, name: `ground_${d}`, data: cells.map((c) => (d < c.length ? c[d] + 1 : 0)),
  }));
  const propsFirst = COLUMNS * rows() + 1;
  const k = size / 32;
  let objectId = 1;
  const objects = map.props.flatMap((row, y) =>
    row.flatMap((prop, x) => {
      if (prop < 0) return [];
      const at = propOrigin(prop, x, y, size);
      const w = PROPS[prop].w * k;
      const h = PROPS[prop].h * k;
      // Tiled tile objects are anchored at their bottom-left corner
      return [{ id: objectId++, gid: propsFirst + prop, name: PROPS[prop].id, type: 'prop', x: at.x, y: at.y + h, width: w, height: h, rotation: 0, visible: true }];
    }),
  );
  layers.push({ id: depth + 1, name: 'props', type: 'objectgroup', draworder: 'topdown', objects, x: 0, y: 0, opacity: 1, visible: true });
  layers.push({
    ...base, id: depth + 2, name: 'collision', visible: false,
    data: collisionGrid(map).flat().map((b) => (b ? 1 : 0)),
  });
  return {
    type: 'map', version: '1.10', orientation: 'orthogonal', renderorder: 'right-down', infinite: false,
    width, height, tilewidth: size, tileheight: size, nextlayerid: depth + 3, nextobjectid: objectId,
    tilesets: [
      { firstgid: 1, ...tiledTileset(size, extrude) },
      {
        firstgid: propsFirst, name: 'props', tilewidth: Math.max(...PROPS.map((p) => p.w)) * k, tileheight: Math.max(...PROPS.map((p) => p.h)) * k, tilecount: PROPS.length, columns: 0,
        margin: 0, spacing: 0,
        tiles: PROPS.map((p, id) => ({ id, image: `props/${p.id}.png`, imagewidth: p.w * k, imageheight: p.h * k })),
      },
    ],
    layers,
  };
}
