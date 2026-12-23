/** Seam-safe resizing of the large HD textures. */
import { loadImage } from './textureGenerator';

function canvas(width: number, height: number) {
  const c = document.createElement('canvas');
  c.width = width;
  c.height = height;
  const ctx = c.getContext('2d')!;
  ctx.imageSmoothingQuality = 'high';
  return [c, ctx] as const;
}

/**
 * Makes a square tile. Non-square art is cropped, and the strip just past the
 * crop is cross-faded into the opposite side so the result still wraps.
 */
function squareTile(src: HTMLImageElement | HTMLCanvasElement): HTMLCanvasElement {
  const { width: w, height: h } = src;
  const size = Math.min(w, h);
  const [out, ctx] = canvas(size, size);
  ctx.drawImage(src, 0, 0);
  if (w === h) return out;
  const horizontal = w > h;
  const fade = Math.min(Math.abs(w - h), Math.round(size / 8));
  const [strip, sctx] = canvas(horizontal ? fade : size, horizontal ? size : fade);
  sctx.drawImage(src, horizontal ? -size : 0, horizontal ? 0 : -size);
  const gradient = sctx.createLinearGradient(0, 0, horizontal ? fade : 0, horizontal ? 0 : fade);
  gradient.addColorStop(0, 'rgba(0,0,0,1)');
  gradient.addColorStop(1, 'rgba(0,0,0,0)');
  sctx.globalCompositeOperation = 'destination-in';
  sctx.fillStyle = gradient;
  sctx.fillRect(0, 0, strip.width, strip.height);
  ctx.drawImage(strip, 0, 0);
  return out;
}

/** Downscales a 3×3 repetition and keeps the centre, so edges filter against their wrapped neighbours. */
export function resizeSeamless(source: HTMLImageElement | HTMLCanvasElement, size: number): HTMLCanvasElement {
  const tile = squareTile(source);
  let [work, ctx] = canvas(tile.width * 3, tile.height * 3);
  for (let y = 0; y < 3; y++) for (let x = 0; x < 3; x++) ctx.drawImage(tile, x * tile.width, y * tile.height);
  // halve step by step to avoid aliasing on large reductions
  while (work.width / 2 >= size * 3) {
    const [next, nctx] = canvas(Math.round(work.width / 2), Math.round(work.height / 2));
    nctx.drawImage(work, 0, 0, next.width, next.height);
    work = next;
  }
  const [full, fctx] = canvas(size * 3, size * 3);
  fctx.drawImage(work, 0, 0, size * 3, size * 3);
  const [out, octx] = canvas(size, size);
  octx.drawImage(full, -size, -size);
  return out;
}

export async function resizeFromUrl(url: string, size: number) {
  return resizeSeamless(await loadImage(url), size);
}
