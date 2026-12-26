/** Loads the bundled hand-finished sprites (see scripts/prepare_art.py) into pixel buffers. */
import { createPixels, type Pixels, type TileSize } from './pixel/core';

const urls = import.meta.glob('../assets/sprites/*.png', { eager: true, query: '?url', import: 'default' }) as Record<string, string>;
const store = new Map<string, Pixels>();

async function read(url: string): Promise<Pixels> {
  const image = new Image();
  image.src = url;
  await image.decode();
  const canvas = document.createElement('canvas');
  canvas.width = image.width;
  canvas.height = image.height;
  const ctx = canvas.getContext('2d', { willReadFrequently: true })!;
  ctx.drawImage(image, 0, 0);
  const img = createPixels(image.width, image.height);
  img.data.set(ctx.getImageData(0, 0, image.width, image.height).data);
  return img;
}

export async function loadSprites() {
  await Promise.all(
    Object.entries(urls).map(async ([path, url]) => store.set(path.split('/').pop()!.replace('.png', ''), await read(url))),
  );
}

/** A private copy, safe to recolour. */
export function sprite(name: string, size?: TileSize): Pixels {
  const src = store.get(size ? `${name}_${size}` : name);
  if (!src) throw new Error(`sprite not loaded: ${name}`);
  return { width: src.width, height: src.height, data: src.data.slice() };
}
