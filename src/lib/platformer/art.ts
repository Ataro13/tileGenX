/** Browser side of the platformer: canvases, level drawing, ZIP pack. */
import { pngBytes, toCanvas } from '../pixel/canvas';
import type { TileSize } from '../pixel/core';
import { grade, gradeBackdrop, type Mood } from '../pixel/grade';
import { PROPS, renderProp } from '../pixel/props';
import { createZip } from '../pixel/zip';
import { sprite } from '../sprites';
import { CELL, PLATFORM_PROPS, propIndex, tileAt, type Level } from './level';
import demoHtml from './pack/demo.html?raw';
import readme from './pack/README.md?raw';
import { createGame, drawBackground, type Game } from './runtime';
import runtimeSource from './runtime.js?raw';
import { BLOB, COLUMNS, GROUNDS, IDS, WATER_FRAMES, buildPlatformSet, groundId, type PlatformSet } from './tiles';

export interface PlatformArt {
  set: PlatformSet;
  atlas: HTMLCanvasElement;
  props: Array<HTMLCanvasElement | undefined>;
  hero: HTMLCanvasElement;
  background: HTMLCanvasElement;
}

export function createPlatformArt(size: TileSize, seed: number, mood: Mood): PlatformArt {
  const set = buildPlatformSet(size, seed, mood);
  const props: PlatformArt['props'] = [];
  for (const id of PLATFORM_PROPS) props[propIndex(id)] = toCanvas(renderProp(PROPS[propIndex(id)], size, seed, mood));
  return {
    set,
    atlas: toCanvas(set.atlas),
    props,
    hero: toCanvas(grade(sprite('hero', size), mood)),
    background: toCanvas(gradeBackdrop(sprite('background'), mood)),
  };
}

const propList = (art: PlatformArt, level: Level) => {
  const T = art.set.size;
  return level.props.flatMap((row, y) =>
    row.flatMap((prop, x) => {
      const image = art.props[prop];
      if (prop < 0 || !image) return [];
      // feet sink a little into the grass
      return [{ prop, image, x: Math.round((x + 0.5) * T - image.width / 2), y: Math.round((y + 1) * T - image.height + T / 8) }];
    }),
  );
};

export function toGame(art: PlatformArt, level: Level): Game {
  return {
    tile: art.set.size,
    width: level.width,
    height: level.height,
    cells: level.cells,
    ids: level.cells.map((row, y) => row.map((_, x) => tileAt(level, x, y))),
    columns: COLUMNS,
    atlas: art.atlas,
    waterTop: IDS.waterTop,
    water: IDS.water,
    waterFrames: WATER_FRAMES,
    props: propList(art, level),
    background: art.background,
    hero: art.hero,
  };
}

export const play = (canvas: HTMLCanvasElement, art: PlatformArt, level: Level) => createGame(canvas, toGame(art, level));

export function drawLevel(ctx: CanvasRenderingContext2D, art: PlatformArt, level: Level, frame: number) {
  const T = art.set.size;
  drawBackground(ctx, art.background, level.width * T, level.height * T, 0);
  for (const p of propList(art, level)) ctx.drawImage(p.image, p.x, p.y);
  level.cells.forEach((row, y) =>
    row.forEach((cell, x) => {
      let id = tileAt(level, x, y);
      if (id < 0) return;
      if (cell === CELL.water) id += frame % WATER_FRAMES;
      ctx.drawImage(art.atlas, (id % COLUMNS) * T, Math.floor(id / COLUMNS) * T, T, T, x * T, y * T, T, T);
    }),
  );
}

/** Tiled tileset with a "mixed" terrain brush (47 tiles) for every ground theme. */
function tsx(size: number) {
  const rows = Math.ceil((IDS.water + WATER_FRAMES) / COLUMNS);
  const sets = GROUNDS.map((g, t) => {
    const tiles = BLOB.map((m) => {
      // Tiled order matches the blob bits: top, top-right, right, … top-left
      const wang = Array.from({ length: 8 }, (_, i) => (m & (1 << i) ? 2 : 1)).join(',');
      return `   <wangtile tileid="${groundId(t, m)}" wangid="${wang}"/>\n`;
    }).join('');
    return `  <wangset name="${g.id}" type="mixed" tile="-1">\n   <wangcolor name="air" color="#000000" tile="-1" probability="1"/>\n   <wangcolor name="${g.id}" color="${g.top[2]}" tile="-1" probability="1"/>\n${tiles}  </wangset>\n`;
  }).join('');
  const animation = (first: number) =>
    ` <tile id="${first}">\n  <animation>\n${Array.from({ length: WATER_FRAMES }, (_, f) => `   <frame tileid="${first + f}" duration="130"/>\n`).join('')}  </animation>\n </tile>\n`;
  return (
    `<?xml version="1.0" encoding="UTF-8"?>\n<tileset version="1.10" name="platformer_${size}" tilewidth="${size}" tileheight="${size}" tilecount="${rows * COLUMNS}" columns="${COLUMNS}">\n` +
    ` <image source="tileset.png" width="${COLUMNS * size}" height="${rows * size}"/>\n${animation(IDS.waterTop)}${animation(IDS.water)} <wangsets>\n${sets} </wangsets>\n</tileset>\n`
  );
}

export async function buildPlatformPack(sizes: readonly TileSize[], seed: number, mood: Mood, level: Level) {
  const files: Array<{ name: string; data: Uint8Array | string }> = [];
  const demoSize = sizes.includes(32) ? 32 : sizes[0];
  for (const size of sizes) {
    const art = createPlatformArt(size, seed, mood);
    const dir = `${size}px`;
    const preview = document.createElement('canvas');
    preview.width = level.width * size;
    preview.height = level.height * size;
    drawLevel(preview.getContext('2d')!, art, level, 0);
    files.push(
      { name: `${dir}/tileset.png`, data: await pngBytes(art.atlas) },
      { name: `${dir}/tileset.tsx`, data: tsx(size) },
      { name: `${dir}/hero.png`, data: await pngBytes(art.hero) },
      { name: `${dir}/level_preview.png`, data: await pngBytes(preview) },
      { name: `${dir}/level.tmj`, data: JSON.stringify(tiledLevel(level, size)) },
    );
    for (const id of PLATFORM_PROPS) files.push({ name: `${dir}/props/${id}.png`, data: await pngBytes(art.props[propIndex(id)]!) });
    if (size !== demoSize) continue;
    files.push({ name: 'background.png', data: await pngBytes(art.background) });
    const game = toGame(art, level);
    const data = {
      ...game,
      atlas: `${dir}/tileset.png`,
      hero: `${dir}/hero.png`,
      background: 'background.png',
      props: propList(art, level).map((p) => ({ image: `${dir}/props/${PROPS[p.prop].id}.png`, x: p.x, y: p.y })),
    };
    files.push({ name: 'data.js', data: `window.GAME = ${JSON.stringify(data)};\n` });
  }
  files.push(
    { name: 'level.json', data: JSON.stringify({ ...level, legend: CELL, grounds: GROUNDS.map((g) => g.id), props: level.props, propIds: PROPS.map((p) => p.id) }) },
    { name: 'runtime.js', data: runtimeSource.replace(/^export /gm, '') },
    { name: 'demo.html', data: demoHtml },
    { name: 'README.md', data: readme },
  );
  return new Blob([createZip(files)], { type: 'application/zip' });
}

function tiledLevel(level: Level, size: number) {
  const { width, height } = level;
  return {
    type: 'map', version: '1.10', orientation: 'orthogonal', renderorder: 'right-down', infinite: false,
    width, height, tilewidth: size, tileheight: size, nextlayerid: 2, nextobjectid: 1,
    tilesets: [{ firstgid: 1, source: 'tileset.tsx' }],
    layers: [{
      id: 1, name: 'ground', type: 'tilelayer', width, height, x: 0, y: 0, opacity: 1, visible: true,
      data: level.cells.flatMap((row, y) => row.map((_, x) => tileAt(level, x, y) + 1)),
    }],
  };
}
