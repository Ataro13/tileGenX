/** Builds the downloadable engine starter pack (ZIP). */
import { createArt, drawMap, pngBytes } from './canvas';
import type { TileSize } from './core';
import demoHtml from './pack-files/demo.html?raw';
import readme from './pack-files/README.md?raw';
import { grade, type Mood } from './grade';
import { sprite } from '../sprites';
import { PROPS } from './props';
import { TERRAINS, isLiquid } from './terrains';
import { autotileTsx, tiledMap, tiledTsx, tilesetMeta } from './tiled';
import { FRAMES, buildAutotileSheet, buildTileset, cellTiles, collisionGrid, extrudeAtlas, getTile, liquidId, type GameMap } from './tileset';
import { createZip } from './zip';

export async function buildPack(sizes: readonly TileSize[], seed: number, extrude: number, map: GameMap, mood: Mood = 'day') {
  const files: Array<{ name: string; data: Uint8Array | string }> = [];
  const demoSize = sizes.includes(32) ? 32 : sizes[0];

  for (const size of sizes) {
    const set = buildTileset(size, seed, undefined, mood);
    const dir = `${size}px`;
    files.push(
      { name: `${dir}/tileset.png`, data: await pngBytes(extrudeAtlas(set, extrude)) },
      { name: `${dir}/tileset.json`, data: JSON.stringify(tilesetMeta(size, extrude), null, 2) },
      { name: `${dir}/tileset.tsx`, data: tiledTsx(size, extrude) },
      { name: `${dir}/autotile.png`, data: await pngBytes(buildAutotileSheet(size, seed, mood)) },
      { name: `${dir}/autotile.tsx`, data: autotileTsx(size) },
      { name: `${dir}/map.tmj`, data: JSON.stringify(tiledMap(map, size, extrude)) },
    );
    for (const [i, t] of TERRAINS.entries()) {
      files.push({ name: `${dir}/terrains/${t.id}.png`, data: await pngBytes(set.blocks[i]) });
      if (isLiquid(i)) {
        for (let f = 0; f < FRAMES; f++) {
          files.push({ name: `${dir}/animation/${t.id}_${f}.png`, data: await pngBytes(getTile(set, liquidId(i, 0, f))) });
        }
      }
    }
    for (const [i, p] of PROPS.entries()) files.push({ name: `${dir}/props/${p.id}.png`, data: await pngBytes(set.props[i]) });
    const preview = document.createElement('canvas');
    preview.width = map.width * size;
    preview.height = map.height * size;
    drawMap(preview.getContext('2d')!, createArt(set), map, 0);
    files.push({ name: `${dir}/map_preview.png`, data: await pngBytes(preview) });
  }

  files.push({ name: `${demoSize}px/hero.png`, data: await pngBytes(grade(sprite('hero', demoSize), mood)) });
  const data = {
    hero: `${demoSize}px/hero.png`,
    tileset: { ...tilesetMeta(demoSize, extrude), image: `${demoSize}px/tileset.png` },
    props: PROPS.map((p) => ({ id: p.id, w: p.w, h: p.h, solid: p.solid, foot: p.foot?.[0] ?? 1, image: `${demoSize}px/props/${p.id}.png` })),
    map: {
      width: map.width,
      height: map.height,
      frames: Array.from({ length: FRAMES }, (_, f) =>
        Array.from({ length: map.height }, (_, y) => Array.from({ length: map.width }, (_, x) => cellTiles(map, x, y, f))),
      ),
      collision: collisionGrid(map),
      objects: map.props,
      vertices: map.vertices,
    },
  };
  files.push(
    { name: 'map.json', data: JSON.stringify({ terrains: TERRAINS.map((t) => t.id), props: PROPS.map((p) => p.id), width: map.width, height: map.height, vertices: map.vertices, objects: map.props, collision: data.map.collision }) },
    { name: 'data.js', data: `window.GAME_DATA = ${JSON.stringify(data)};\n` },
    { name: 'demo.html', data: demoHtml },
    { name: 'README.md', data: readme },
  );
  return new Blob([createZip(files)], { type: 'application/zip' });
}
