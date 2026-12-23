/** Builds the downloadable engine starter pack (ZIP). */
import { canvasBytes, drawMap, tileCanvases, toCanvas } from './canvas';
import { VARIANT_COUNT, type TileSize } from './generator';
import { TERRAINS } from './terrains';
import {
  buildAtlas,
  buildTileset,
  cellTiles,
  collisionGrid,
  overlayId,
  tiledMap,
  tiledTsx,
  tilesetMeta,
  variantId,
  type Vertices,
} from './tileset';
import { createZip } from './zip';
import demoHtml from './pack-files/demo.html?raw';
import readme from './pack-files/README.md?raw';

export async function buildPack(sizes: readonly TileSize[], seed: number, extrude: number, map: Vertices) {
  const files: Array<{ name: string; data: Uint8Array | string }> = [];
  const width = map[0].length - 1;
  const height = map.length - 1;

  for (const size of sizes) {
    const set = buildTileset(size, seed);
    const dir = `${size}px`;
    files.push(
      { name: `${dir}/tileset.png`, data: await canvasBytes(toCanvas(buildAtlas(set, extrude))) },
      { name: `${dir}/tileset.json`, data: JSON.stringify(tilesetMeta(size, extrude), null, 2) },
      { name: `${dir}/tileset.tsx`, data: tiledTsx(size, extrude) },
      { name: `${dir}/map.tmj`, data: JSON.stringify(tiledMap(map, size, extrude, seed)) },
    );
    for (const [ti, t] of TERRAINS.entries()) {
      for (let v = 0; v < VARIANT_COUNT; v++) {
        const label = t.id === 'water' ? 'frame' : 'variant';
        files.push({ name: `${dir}/tiles/${t.id}/${label}_${v}.png`, data: await canvasBytes(toCanvas(set.tiles[variantId(ti, v)]!)) });
      }
      for (let m = 1; m < 15; m++) {
        const name = `${dir}/tiles/${t.id}/edge_${String(m).padStart(2, '0')}.png`;
        files.push({ name, data: await canvasBytes(toCanvas(set.tiles[overlayId(ti, m)]!)) });
      }
    }
    const preview = document.createElement('canvas');
    preview.width = width * size;
    preview.height = height * size;
    drawMap(preview.getContext('2d')!, tileCanvases(set), map, size, seed, 0);
    files.push({ name: `${dir}/map_preview.png`, data: await canvasBytes(preview) });
  }

  // runtime data for the demo: a script tag works from file:// (no fetch needed)
  const demoSize = sizes.includes(32) ? 32 : sizes[0];
  const data = {
    tileset: { ...tilesetMeta(demoSize, extrude), image: `${demoSize}px/tileset.png` },
    map: {
      width,
      height,
      cells: Array.from({ length: height }, (_, y) =>
        Array.from({ length: width }, (_, x) => cellTiles(map, x, y, seed).filter((id) => id >= 0)),
      ),
      collision: collisionGrid(map),
      vertices: map,
    },
  };
  files.push(
    { name: 'map.json', data: JSON.stringify({ terrains: TERRAINS.map((t) => t.id), ...data.map }) },
    { name: 'data.js', data: `window.GAME_DATA = ${JSON.stringify(data)};\n` },
    { name: 'demo.html', data: demoHtml },
    { name: 'README.md', data: readme },
  );
  return new Blob([createZip(files)], { type: 'application/zip' });
}


