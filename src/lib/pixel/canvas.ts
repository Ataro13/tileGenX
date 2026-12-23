/** Browser helpers: pixels → canvas → PNG download. */
import type { Pixels } from './generator';
import { COLUMNS, cellTiles, type Tileset, type Vertices } from './tileset';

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

export async function canvasBytes(canvas: HTMLCanvasElement) {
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

export const tileCanvases = (set: Tileset) => set.tiles.map((t) => (t ? toCanvas(t) : undefined));

export function drawMap(
  ctx: CanvasRenderingContext2D,
  tiles: Array<HTMLCanvasElement | undefined>,
  map: Vertices,
  size: number,
  seed: number,
  frame: number,
) {
  for (let y = 0; y < map.length - 1; y++) {
    for (let x = 0; x < map[0].length - 1; x++) {
      cellTiles(map, x, y, seed).forEach((id, layer) => {
        if (id < 0) return;
        // water ground tile is animated: frames sit next to it in the atlas
        const animated = layer === 0 && id === COLUMNS;
        ctx.drawImage(tiles[animated ? id + frame : id]!, x * size, y * size);
      });
    }
  }
}
