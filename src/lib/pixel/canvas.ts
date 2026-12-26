/** Browser helpers: pixels → canvas → PNG, map drawing. */
import type { Pixels } from './core';
import { cellTiles, propOrigin, tileRect, type GameMap, type Tileset } from './tileset';

export function toCanvas(img: Pixels): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.width = img.width;
  canvas.height = img.height;
  canvas.getContext('2d')!.putImageData(new ImageData(img.data, img.width, img.height), 0, 0);
  return canvas;
}

export function canvasBlob(canvas: HTMLCanvasElement): Promise<Blob> {
  return new Promise((resolve, reject) =>
    canvas.toBlob((b) => (b ? resolve(b) : reject(new Error('PNG encoding failed'))), 'image/png'),
  );
}

export async function pngBytes(img: Pixels | HTMLCanvasElement) {
  const canvas = img instanceof HTMLCanvasElement ? img : toCanvas(img);
  return new Uint8Array(await (await canvasBlob(canvas)).arrayBuffer());
}

export function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

export interface Art {
  set: Tileset;
  atlas: HTMLCanvasElement;
  props: HTMLCanvasElement[];
}

export const createArt = (set: Tileset): Art => ({ set, atlas: toCanvas(set.atlas), props: set.props.map(toCanvas) });

export function drawMap(ctx: CanvasRenderingContext2D, art: Art, map: GameMap, frame: number) {
  const { size } = art.set;
  for (let y = 0; y < map.height; y++) {
    for (let x = 0; x < map.width; x++) {
      for (const id of cellTiles(map, x, y, frame)) {
        const from = tileRect(id, size);
        ctx.drawImage(art.atlas, from.x, from.y, size, size, x * size, y * size, size, size);
      }
    }
  }
  // row by row, so lower props overlap the ones behind them
  map.props.forEach((row, y) =>
    row.forEach((prop, x) => {
      if (prop < 0) return;
      const at = propOrigin(prop, x, y, size);
      ctx.drawImage(art.props[prop], at.x, at.y);
    }),
  );
}
