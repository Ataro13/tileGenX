// ---------------------------------------------------------------------------
// Seamless cartoon ground texture engine.
// Every shape is drawn 9 times (x ± size, y ± size) so the tile wraps
// perfectly on all four edges — seamlessness is guaranteed by construction.
// ---------------------------------------------------------------------------

export type PaletteId = 'grass' | 'dirt' | 'sand' | 'stone' | 'meadow' | 'snow';

export interface GroundPalette {
  id: PaletteId;
  name: string;
  blurb: string;
  base: string;
  blobs: string[];
  speckles: string[];
  accents: string[];
  outline: string;
}

export const PALETTES: GroundPalette[] = [
  {
    id: 'grass',
    name: 'Sunny Grass',
    blurb: 'Bright lawn, tufts & clover speckles',
    base: '#5DBB4A',
    blobs: ['#79D957', '#4AA83D', '#8FE06A', '#3F9E38'],
    speckles: ['#3E8F2F', '#A8E97A', '#2F7A25'],
    accents: ['#2F7A25', '#8FE06A', '#E9F7A8'],
    outline: '#2C6B22',
  },
  {
    id: 'dirt',
    name: 'Warm Dirt',
    blurb: 'Sandy soil with pebbles & root swirls',
    base: '#D29A55',
    blobs: ['#E3B877', '#B57E3F', '#EFC98C', '#C98A45'],
    speckles: ['#8F5E2C', '#F2D199', '#7A4E22'],
    accents: ['#7A4E22', '#F2D199', '#9C6B33'],
    outline: '#7A4E22',
  },
  {
    id: 'sand',
    name: 'Beach Sand',
    blurb: 'Pale dunes with soft ripple waves',
    base: '#F2D774',
    blobs: ['#F7E3A1', '#EBCB52', '#FFF3C4', '#E8C84E'],
    speckles: ['#D9B23F', '#C9A227', '#FFF0B3'],
    accents: ['#D9B23F', '#FFF3C4'],
    outline: '#B8912A',
  },
  {
    id: 'stone',
    name: 'Cobble Path',
    blurb: 'Rounded grey-blue stones, bold outlines',
    base: '#C9B08A',
    blobs: ['#9AA7B8', '#AEBAC9', '#8C9BB0', '#B6C2D2'],
    speckles: ['#6FA85C', '#7FA3C4', '#5E7188'],
    accents: ['#6FA85C', '#E8EEF5'],
    outline: '#55677E',
  },
  {
    id: 'meadow',
    name: 'Flower Meadow',
    blurb: 'Grass dotted with tiny cartoon blooms',
    base: '#69C44E',
    blobs: ['#82D95E', '#4FA83C', '#93E571', '#3F9E38'],
    speckles: ['#3E8F2F', '#A8E97A'],
    accents: ['#2F7A25', '#FFD93D', '#FF8FB1', '#FFFFFF', '#C792EA'],
    outline: '#2C6B22',
  },
  {
    id: 'snow',
    name: 'Frosty Snow',
    blurb: 'Soft powder snow with sparkle flecks',
    base: '#EFF7FE',
    blobs: ['#E2F1FB', '#FFFFFF', '#D6ECF9', '#EAF6FF'],
    speckles: ['#B9D9EE', '#A8CCE6', '#FFFFFF'],
    accents: ['#FFFFFF', '#A8CCE6', '#DCEFFB'],
    outline: '#9CC4DE',
  },
];

// Seeded PRNG — same seed = same tile, every time.
export function mulberry32(seed: number) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

type RNG = () => number;

const pick = <T,>(rng: RNG, arr: T[]): T => arr[Math.floor(rng() * arr.length)];
const between = (rng: RNG, min: number, max: number) => min + rng() * (max - min);

/** Draw a shape 9 times so it wraps seamlessly across every edge. */
function drawWrapped(
  size: number,
  x: number,
  y: number,
  draw: (dx: number, dy: number) => void,
) {
  for (const ox of [-size, 0, size]) {
    for (const oy of [-size, 0, size]) {
      draw(x + ox, y + oy);
    }
  }
}

function drawBlob(
  ctx: CanvasRenderingContext2D,
  size: number,
  rng: RNG,
  x: number,
  y: number,
  r: number,
  color: string,
  alpha: number,
) {
  // Pre-compute the cluster shape once so all 9 wrapped copies are identical.
  const cluster: Array<[number, number, number]> = [[0, 0, 1]];
  const parts = 2 + Math.floor(rng() * 3);
  for (let i = 0; i < parts; i++) {
    cluster.push([
      between(rng, -0.6, 0.6) * r,
      between(rng, -0.6, 0.6) * r,
      between(rng, 0.45, 0.7),
    ]);
  }
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.fillStyle = color;
  drawWrapped(size, x, y, (dx, dy) => {
    ctx.beginPath();
    for (const [ox, oy, s] of cluster) ctx.arc(dx + ox, dy + oy, r * s, 0, Math.PI * 2);
    ctx.fill();
  });
  ctx.restore();
}

function drawTuft(
  ctx: CanvasRenderingContext2D,
  size: number,
  rng: RNG,
  x: number,
  y: number,
  scale: number,
  color: string,
  lineWidth: number,
) {
  const blades: Array<[number, number, number, number]> = [];
  const count = 3 + Math.floor(rng() * 3);
  for (let i = 0; i < count; i++) {
    const tipX = between(rng, -7, 7) * scale;
    const tipY = between(rng, -13, -7) * scale;
    const bend = between(rng, -5, 5) * scale;
    blades.push([tipX, tipY, bend, between(rng, -6, -3) * scale]);
  }
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidth;
  ctx.lineCap = 'round';
  drawWrapped(size, x, y, (dx, dy) => {
    for (const [tx, ty, cx, cy] of blades) {
      ctx.beginPath();
      ctx.moveTo(dx, dy);
      ctx.quadraticCurveTo(dx + cx, dy + cy, dx + tx, dy + ty);
      ctx.stroke();
    }
  });
  ctx.restore();
}

function drawSpeckle(
  ctx: CanvasRenderingContext2D,
  size: number,
  rng: RNG,
  x: number,
  y: number,
  scale: number,
  color: string,
) {
  const r = between(rng, 1.2, 3.6) * scale;
  const dash = rng() < 0.35;
  const len = between(rng, 4, 9) * scale;
  const ang = between(rng, 0, Math.PI * 2);
  ctx.save();
  ctx.globalAlpha = between(rng, 0.5, 0.9);
  ctx.fillStyle = color;
  ctx.strokeStyle = color;
  ctx.lineWidth = 2 * scale;
  ctx.lineCap = 'round';
  drawWrapped(size, x, y, (dx, dy) => {
    if (dash) {
      ctx.beginPath();
      ctx.moveTo(dx, dy);
      ctx.lineTo(dx + Math.cos(ang) * len, dy + Math.sin(ang) * len);
      ctx.stroke();
    } else {
      ctx.beginPath();
      ctx.arc(dx, dy, r, 0, Math.PI * 2);
      ctx.fill();
    }
  });
  ctx.restore();
}

function drawFlower(
  ctx: CanvasRenderingContext2D,
  size: number,
  rng: RNG,
  x: number,
  y: number,
  scale: number,
  petal: string,
  center: string,
  outline: string,
) {
  const r = between(rng, 6, 9) * scale;
  ctx.save();
  drawWrapped(size, x, y, (dx, dy) => {
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * Math.PI * 2;
      ctx.beginPath();
      ctx.arc(dx + Math.cos(a) * r * 0.75, dy + Math.sin(a) * r * 0.75, r * 0.55, 0, Math.PI * 2);
      ctx.fillStyle = petal;
      ctx.fill();
      ctx.lineWidth = 1.6 * scale;
      ctx.strokeStyle = outline;
      ctx.stroke();
    }
    ctx.beginPath();
    ctx.arc(dx, dy, r * 0.45, 0, Math.PI * 2);
    ctx.fillStyle = center;
    ctx.fill();
    ctx.stroke();
  });
  ctx.restore();
}

function drawSparkle(
  ctx: CanvasRenderingContext2D,
  size: number,
  rng: RNG,
  x: number,
  y: number,
  scale: number,
  color: string,
) {
  const r = between(rng, 4, 7) * scale;
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = 2 * scale;
  ctx.lineCap = 'round';
  ctx.globalAlpha = between(rng, 0.6, 1);
  drawWrapped(size, x, y, (dx, dy) => {
    ctx.beginPath();
    ctx.moveTo(dx - r, dy);
    ctx.lineTo(dx + r, dy);
    ctx.moveTo(dx, dy - r);
    ctx.lineTo(dx, dy + r);
    ctx.stroke();
  });
  ctx.restore();
}

function drawRipple(
  ctx: CanvasRenderingContext2D,
  size: number,
  rng: RNG,
  x: number,
  y: number,
  scale: number,
  color: string,
) {
  const w = between(rng, 22, 42) * scale;
  const h = between(rng, 6, 11) * scale;
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = 2.4 * scale;
  ctx.lineCap = 'round';
  ctx.globalAlpha = between(rng, 0.35, 0.6);
  drawWrapped(size, x, y, (dx, dy) => {
    ctx.beginPath();
    ctx.moveTo(dx - w, dy);
    ctx.quadraticCurveTo(dx - w / 2, dy - h, dx, dy);
    ctx.quadraticCurveTo(dx + w / 2, dy + h, dx + w, dy);
    ctx.stroke();
  });
  ctx.restore();
}

function drawCobble(
  ctx: CanvasRenderingContext2D,
  size: number,
  rng: RNG,
  x: number,
  y: number,
  scale: number,
  fill: string,
  outline: string,
) {
  const rx = between(rng, 26, 36) * scale;
  const ry = between(rng, 22, 30) * scale;
  const rot = between(rng, 0, Math.PI);
  const points: Array<[number, number]> = [];
  const n = 12;
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    const jitter = between(rng, 0.88, 1.1);
    points.push([Math.cos(a) * rx * jitter, Math.sin(a) * ry * jitter]);
  }
  ctx.save();
  drawWrapped(size, x, y, (dx, dy) => {
    ctx.beginPath();
    points.forEach(([px, py], i) => {
      const gx = dx + px * Math.cos(rot) - py * Math.sin(rot);
      const gy = dy + px * Math.sin(rot) + py * Math.cos(rot);
      if (i === 0) ctx.moveTo(gx, gy);
      else ctx.lineTo(gx, gy);
    });
    ctx.closePath();
    ctx.fillStyle = fill;
    ctx.fill();
    ctx.lineWidth = 3 * scale;
    ctx.strokeStyle = outline;
    ctx.stroke();
    // soft highlight for a cel-shaded, flat-lit look
    ctx.beginPath();
    ctx.ellipse(dx - rx * 0.3, dy - ry * 0.3, rx * 0.38, ry * 0.3, rot, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(255,255,255,0.28)';
    ctx.fill();
  });
  ctx.restore();
}

/**
 * Generate a seamless cartoon ground texture.
 * density  — amount of color-blocking, tufts and cobbles (0.3 – 1.6)
 * detail   — amount of speckles, ripples and sparkles (0.3 – 2.0)
 */
export function generateGroundTexture(
  size: number,
  palette: GroundPalette,
  seed: number,
  density: number,
  detail: number,
): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d')!;
  // All shapes are laid out on a 512 px logical grid and scaled to the output,
  // so every export size matches the preview exactly.
  ctx.scale(size / 512, size / 512);
  size = 512;
  const rng = mulberry32(seed);
  const u = size / 512;
  const area = u * u;

  // Flat, shadowless base — exactly like a top-down game layer.
  ctx.fillStyle = palette.base;
  ctx.fillRect(0, 0, size, size);

  // 1. Very large, whisper-soft patches (hand-painted variation, low alpha)
  for (let i = 0; i < Math.round(6 * density); i++) {
    drawBlob(ctx, size, rng, rng() * size, rng() * size, between(rng, 70, 120) * u, pick(rng, palette.blobs), between(rng, 0.12, 0.22));
  }

  // 2. Soft color-blocking blobs
  const blobCount = Math.round(20 * density);
  for (let i = 0; i < blobCount; i++) {
    drawBlob(ctx, size, rng, rng() * size, rng() * size, between(rng, 14, 44) * u, pick(rng, palette.blobs), between(rng, 0.45, 0.85));
  }

  // 3. Kind-specific structures
  if (palette.id === 'grass' || palette.id === 'meadow') {
    const tufts = Math.round(85 * density * area);
    for (let i = 0; i < tufts; i++) {
      drawTuft(ctx, size, rng, rng() * size, rng() * size, 1, pick(rng, palette.accents), 2.2 * u);
    }
  }
  if (palette.id === 'meadow') {
    const flowers = Math.round(32 * density * area);
    const petalColors = ['#FFFFFF', '#FF8FB1', '#C792EA', '#FFD93D'];
    for (let i = 0; i < flowers; i++) {
      drawFlower(ctx, size, rng, rng() * size, rng() * size, 1, pick(rng, petalColors), '#FFB703', palette.outline);
    }
  }
  if (palette.id === 'stone') {
    const rowH = 52 * u;
    const step = 64 * u;
    let row = -1;
    for (let y = -rowH; y < size + rowH; y += rowH, row++) {
      const offset = row % 2 === 0 ? 0 : step / 2;
      for (let x = -step + offset; x < size + step; x += step) {
        drawCobble(ctx, size, rng, x + between(rng, -6, 6) * u, y + between(rng, -6, 6) * u, 1, pick(rng, palette.blobs), palette.outline);
      }
    }
  }
  if (palette.id === 'sand') {
    const ripples = Math.round(26 * density * area);
    for (let i = 0; i < ripples; i++) {
      drawRipple(ctx, size, rng, rng() * size, rng() * size, 1, pick(rng, palette.accents));
    }
  }
  if (palette.id === 'snow') {
    const sparkles = Math.round(55 * detail * area);
    for (let i = 0; i < sparkles; i++) {
      drawSparkle(ctx, size, rng, rng() * size, rng() * size, 1, pick(rng, palette.accents));
    }
  }

  // 4. Fine speckles — the "hand-drawn" grain
  const speckCount = Math.min(9000, Math.round(190 * density * detail * area));
  for (let i = 0; i < speckCount; i++) {
    drawSpeckle(ctx, size, rng, rng() * size, rng() * size, 1, pick(rng, palette.speckles));
  }

  return canvas;
}

// ---------------------------------------------------------------------------
// Analysis helpers for AI-painted textures
// ---------------------------------------------------------------------------

export interface SeamReport {
  score: number; // 0 – 100
  edgeDiff: number;
  naturalWidth: number;
  naturalHeight: number;
}

export function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => resolve(img);
    img.onerror = reject;
    img.src = src;
  });
}

export async function analyzeSeam(src: string): Promise<SeamReport> {
  const img = await loadImage(src);
  const N = 256;
  const canvas = document.createElement('canvas');
  canvas.width = N;
  canvas.height = N;
  const ctx = canvas.getContext('2d', { willReadFrequently: true })!;
  ctx.drawImage(img, 0, 0, N, N);
  const data = ctx.getImageData(0, 0, N, N).data;

  const diffAt = (i: number, j: number) =>
    Math.abs(data[i * 4] - data[j * 4]) +
    Math.abs(data[i * 4 + 1] - data[j * 4 + 1]) +
    Math.abs(data[i * 4 + 2] - data[j * 4 + 2]);

  let total = 0;
  let count = 0;
  // left edge vs right edge
  for (let y = 0; y < N; y += 2) {
    total += diffAt(y * N, y * N + N - 1);
    count++;
  }
  // top edge vs bottom edge
  for (let x = 0; x < N; x += 2) {
    total += diffAt(x, (N - 1) * N + x);
    count++;
  }
  const edgeDiff = total / count / 3; // average per-channel difference
  const score = Math.max(0, Math.min(100, Math.round(100 - edgeDiff * 2.4)));
  return { score, edgeDiff, naturalWidth: img.naturalWidth, naturalHeight: img.naturalHeight };
}

export function seamGrade(score: number): string {
  if (score >= 95) return 'Идеальный шов';
  if (score >= 85) return 'Отличный шов';
  if (score >= 70) return 'Хороший шов';
  if (score >= 50) return 'Заметный шов';
  return 'Явный шов';
}

/** Quantize the image into its dominant flat colors (cheerful cel palette). */
export async function extractPalette(src: string, count = 6): Promise<string[]> {
  const img = await loadImage(src);
  const N = 64;
  const canvas = document.createElement('canvas');
  canvas.width = N;
  canvas.height = N;
  const ctx = canvas.getContext('2d', { willReadFrequently: true })!;
  ctx.drawImage(img, 0, 0, N, N);
  const data = ctx.getImageData(0, 0, N, N).data;

  const buckets = new Map<string, { r: number; g: number; b: number; n: number }>();
  for (let i = 0; i < data.length; i += 4) {
    const r = data[i], g = data[i + 1], b = data[i + 2];
    const key = `${r >> 5},${g >> 5},${b >> 5}`;
    const hit = buckets.get(key);
    if (hit) {
      hit.r += r; hit.g += g; hit.b += b; hit.n++;
    } else {
      buckets.set(key, { r, g, b, n: 1 });
    }
  }
  const sorted = [...buckets.values()].sort((a, b) => b.n - a.n);
  const chosen: string[] = [];
  const dist = (a: [number, number, number], b: [number, number, number]) =>
    Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
  for (const bucket of sorted) {
    if (chosen.length >= count) break;
    const rgb: [number, number, number] = [
      Math.round(bucket.r / bucket.n),
      Math.round(bucket.g / bucket.n),
      Math.round(bucket.b / bucket.n),
    ];
    if (chosen.every((hex) => {
      const p = hex.match(/#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i)!;
      return dist(rgb, [parseInt(p[1], 16), parseInt(p[2], 16), parseInt(p[3], 16)]) > 42;
    })) {
      chosen.push(`#${rgb.map((v) => v.toString(16).padStart(2, '0')).join('').toUpperCase()}`);
    }
  }
  return chosen;
}
