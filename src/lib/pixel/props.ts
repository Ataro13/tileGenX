/**
 * Procedural pixel-art props (3/4 view). Shapes are described in 32 px tile units;
 * 16 px renders them at half scale, 64 px upscales the 32 px art.
 */
import { sprite } from '../sprites';
import { grade, type Mood } from './grade';
import { createPixels, hash, mix, noise, put, rgb, scale2x, type Pixels, type TileSize } from './core';

type Ramp = [string, string, string, string];

class Painter {
  img: Pixels;
  k: number;
  seed: number;
  w: number;
  h: number;
  constructor(w: number, h: number, k: number, seed: number) {
    this.w = w;
    this.h = h;
    this.k = k;
    this.seed = seed;
    this.img = createPixels(Math.ceil(w * k), Math.ceil(h * k));
  }
  private each(test: (x: number, y: number) => string | null, alpha = 255) {
    for (let j = 0; j < this.img.height; j++) {
      for (let i = 0; i < this.img.width; i++) {
        const color = test((i + 0.5) / this.k, (j + 0.5) / this.k);
        if (color) put(this.img, i, j, color, alpha);
      }
    }
  }
  /** Lit from the top left, four tones, optional leafy/rough texture. */
  ball(cx: number, cy: number, rx: number, ry: number, ramp: Ramp, rough = 0) {
    this.each((x, y) => {
      const dx = (x - cx) / rx;
      const dy = (y - cy) / ry;
      const bump = rough ? (noise(x / 64, y / 64, 22, this.seed) - 0.5) * rough : 0;
      if (dx * dx + dy * dy > 1 + bump) return null;
      const light = -dx * 0.55 - dy * 0.85 + bump * 1.6 - Math.max(0, dx * dx + dy * dy - 0.55) * 0.3;
      return ramp[light > 0.55 ? 3 : light > 0.05 ? 2 : light > -0.5 ? 1 : 0];
    });
  }
  /** Trapezoid: cylinder-like shading from left to right. */
  trunk(cx: number, top: number, bottom: number, topW: number, bottomW: number, ramp: Ramp) {
    this.each((x, y) => {
      if (y < top || y > bottom) return null;
      const half = (topW + ((bottomW - topW) * (y - top)) / (bottom - top)) / 2;
      const d = (x - cx) / half;
      if (Math.abs(d) > 1) return null;
      return ramp[d < -0.45 ? 2 : d < 0.15 ? 3 : d < 0.55 ? 1 : 0];
    });
  }
  rect(x0: number, y0: number, w: number, h: number, color: string) {
    this.each((x, y) => (x >= x0 && x < x0 + w && y >= y0 && y < y0 + h ? color : null));
  }
  line(x0: number, y0: number, x1: number, y1: number, width: number, color: string) {
    const lx = x1 - x0;
    const ly = y1 - y0;
    this.each((x, y) => {
      const t = Math.min(1, Math.max(0, ((x - x0) * lx + (y - y0) * ly) / (lx * lx + ly * ly)));
      return Math.hypot(x - x0 - lx * t, y - y0 - ly * t) <= Math.max(width / 2, 0.5 / this.k) ? color : null;
    });
  }
  dots(count: number, cx: number, cy: number, rx: number, ry: number, color: string, size = 2) {
    for (let i = 0; i < count; i++) {
      const a = (i / count) * Math.PI * 2 + hash(i, 1, this.seed);
      const r = 0.25 + hash(i, 2, this.seed) * 0.6;
      this.rect(Math.round(cx + Math.cos(a) * rx * r), Math.round(cy + Math.sin(a) * ry * r), size, size, color);
    }
  }
  /** Dark coloured outline around the silhouette, then a soft ground shadow underneath. */
  finish(shadow?: [number, number, number]) {
    const { img } = this;
    const src = img.data.slice();
    const solid = (x: number, y: number) => x >= 0 && y >= 0 && x < img.width && y < img.height && src[(y * img.width + x) * 4 + 3] === 255;
    for (let y = 0; y < img.height; y++) {
      for (let x = 0; x < img.width; x++) {
        if (solid(x, y)) continue;
        const n = [[0, 1], [0, -1], [1, 0], [-1, 0]].find(([i, j]) => solid(x + i, y + j));
        if (!n) continue;
        const at = ((y + n[1]) * img.width + x + n[0]) * 4;
        const hex = '#' + [0, 1, 2].map((c) => src[at + c].toString(16).padStart(2, '0')).join('');
        put(img, x, y, mix(hex, '#1d1530', 0.62));
      }
    }
    if (shadow) {
      const [cx, cy, rx] = shadow.map((v) => v * this.k);
      for (let y = 0; y < img.height; y++) {
        for (let x = 0; x < img.width; x++) {
          const d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / (rx * 0.38)) ** 2;
          if (d <= 1 && img.data[(y * img.width + x) * 4 + 3] === 0) {
            const [r, g, b] = rgb('#1c2233');
            img.data.set([r, g, b, 70], (y * img.width + x) * 4);
          }
        }
      }
    }
    return img;
  }
}

const LEAF: Ramp = ['#2d6b41', '#468c3f', '#66ab44', '#98cc4e'];
const DARK_LEAF: Ramp = ['#1f4a45', '#2c6350', '#3c7d55', '#5a9c5a'];
const AUTUMN: Ramp = ['#9b3b32', '#c65a34', '#e58436', '#f7b748'];
const GOLD: Ramp = ['#a9702b', '#cf9a32', '#eac144', '#fbe26a'];
const PINK: Ramp = ['#b35583', '#da7a9f', '#f4a3bd', '#ffd0da'];
const FROST: Ramp = ['#8fb0d6', '#bdd3ec', '#e2eefa', '#ffffff'];
const WOOD: Ramp = ['#5a352b', '#7a4b33', '#99633c', '#b9824c'];
const STONE: Ramp = ['#5d5a72', '#7c7b8e', '#9c9ca8', '#c5c6c6'];
const HAY: Ramp = ['#a06f2c', '#c79535', '#e5bb45', '#f8de73'];
const PUMPKIN: Ramp = ['#a4432b', '#cf6229', '#ee8b2f', '#ffb545'];
const RED: Ramp = ['#8c2b3c', '#bb3a3e', '#de5641', '#f5875a'];
const BLUE: Ramp = ['#3b5ea8', '#4f8ed0', '#73c2e8', '#c9f2ff'];
const VIOLET: Ramp = ['#6a3f93', '#9a5cc0', '#c88ae0', '#f3ccff'];

/** Round-crowned tree made of overlapping leaf balls. */
function broadleaf(p: Painter, ramp: Ramp, fruit?: string) {
  p.trunk(24, 40, 61, 7, 11, WOOD);
  p.line(24, 47, 16, 37, 3, WOOD[1]);
  p.line(24, 45, 32, 36, 3, WOOD[1]);
  for (const [x, y, r] of [[13, 32, 11], [35, 32, 11], [24, 36, 12], [12, 22, 10], [36, 22, 10], [24, 24, 14], [24, 13, 12]]) {
    p.ball(x, y, r, r * 0.9, ramp, 0.55);
  }
  p.dots(16, 24, 22, 20, 18, ramp[3], 1);
  if (fruit) p.dots(9, 24, 25, 17, 15, fruit, 3);
}

function conifer(p: Painter, ramp: Ramp, snow: boolean) {
  p.trunk(20, 52, 61, 5, 7, WOOD);
  for (let i = 0; i < 4; i++) {
    const bottom = 55 - i * 11;
    const half = 19 - i * 3;
    const top = bottom - 19;
    for (let row = top; row < bottom; row++) {
      const k = (row - top) / (bottom - top);
      const w = half * k + 1 + ((row - top) % 4 > 1 ? 1.5 : 0);
      p.rect(20 - w, row, w, 1, ramp[k > 0.82 ? 1 : 2]);
      p.rect(20, row, w, 1, ramp[k > 0.82 ? 0 : 1]);
      p.rect(20 - w, row, w * 0.45, 1, ramp[k > 0.82 ? 2 : 3]);
    }
    if (snow) {
      p.ball(20, top + 6, half * 0.42, 4, FROST, 0.4);
      p.dots(6, 20, bottom - 4, half, 3, FROST[2], 2);
    }
  }
}

function flower(p: Painter, petal: string, center: string) {
  for (const [x, y] of [[9, 15], [19, 11], [23, 22], [12, 25]]) {
    p.line(x, y, x + 1, y + 6, 1.4, LEAF[1]);
    p.ball(x - 2, y + 5, 2.5, 1.5, LEAF);
    for (const [dx, dy] of [[-2.2, 0], [2.2, 0], [0, -2.2], [0, 2.2]]) p.ball(x + dx, y + dy, 2.1, 2.1, [mix(petal, '#1d1530', 0.3), petal, petal, mix(petal, '#ffffff', 0.45)]);
    p.rect(x - 1, y - 1, 2, 2, center);
  }
}

function crystal(p: Painter, ramp: Ramp) {
  p.ball(16, 27, 12, 4, STONE, 0.4);
  for (const [x, top, w, lean] of [[9, 14, 6, -3], [23, 12, 6, 3], [16, 3, 9, 0]]) {
    for (let y = top; y < 28; y++) {
      const k = Math.min(1, (y - top) / 7);
      const cx = x + lean * (1 - (y - top) / (28 - top));
      p.rect(cx - (w * k) / 2, y, (w * k) / 2 + 0.5, 1, ramp[2]);
      p.rect(cx, y, (w * k) / 2 + 0.5, 1, ramp[1]);
    }
    p.line(x + lean, top + 3, x, 24, 1, ramp[3]);
  }
}

function mushroom(p: Painter, cap: Ramp, spots: boolean) {
  for (const [x, y, s] of [[12, 19, 1], [23, 24, 0.65]]) {
    p.trunk(x, y - 2, y + 9 * s, 5 * s, 7 * s, ['#b89f8c', '#d9c4ad', '#efe0c8', '#fff5e0']);
    p.ball(x, y - 3 * s, 10 * s, 7 * s, cap);
    if (spots) p.dots(5, x, y - 4 * s, 9 * s, 5 * s, '#fff3dd', s > 0.8 ? 2 : 1);
  }
}

export interface Prop {
  id: string;
  name: string;
  group: 'Дома' | 'Деревья' | 'Растения' | 'Камни' | 'Ферма' | 'Декор';
  /** size in 32 px tile units */
  w: number;
  h: number;
  solid: boolean;
  /** terrain ids where random scattering may place it */
  on: string[];
  weight: number;
  draw?: (p: Painter) => void;
  /** name of a bundled sprite, used instead of `draw` */
  sprite?: string;
  /** blocked area in cells, bottom-centred on the prop's cell */
  foot?: [number, number];
  shadow?: [number, number, number];
}

const GREEN = ['grass', 'meadow'];
const tree = (id: string, name: string, on: string[], weight: number, draw: (p: Painter) => void, w = 48): Prop => ({
  id, name, group: 'Деревья', w, h: 64, solid: true, on, weight, draw, shadow: [w / 2, 59, w * 0.34],
});
const item = (
  id: string, name: string, group: Prop['group'], solid: boolean, on: string[], weight: number,
  draw: (p: Painter) => void, shadow: [number, number, number] | undefined = [16, 28, 11], w = 32, h = 32,
): Prop => ({ id, name, group, w, h, solid, on, weight, draw, shadow });

const art = (
  id: string, name: string, group: Prop['group'], w: number, h: number, on: string[], weight: number,
  foot: [number, number] = [1, 1],
): Prop => ({ id, name, group, w, h, solid: true, on, weight, sprite: id, foot });

export const PROPS: Prop[] = [
  art('oak', 'Дуб', 'Деревья', 80, 96, ['grass', 'meadow'], 4),
  art('blossom', 'Цветущая ива', 'Деревья', 98, 104, ['sakura'], 3),
  art('pine', 'Ель', 'Деревья', 66, 100, ['forest', 'grass'], 3),
  art('dead_tree', 'Сухое дерево', 'Деревья', 62, 88, ['mud', 'clay'], 1),
  art('cottage', 'Домик с крышей из листьев', 'Дома', 146, 140, [], 0, [4, 2]),
  art('hill_house', 'Дом в холме', 'Дома', 182, 128, [], 0, [5, 2]),
  art('spooky_house', 'Лавка ведьмы', 'Дома', 128, 168, [], 0, [4, 2]),
  art('stall', 'Торговая лавка', 'Дома', 90, 104, [], 0, [2, 2]),
  tree('apple', 'Яблоня', GREEN, 1, (p) => broadleaf(p, LEAF, '#e0473c')),
  tree('dark_oak', 'Лесной дуб', ['forest'], 6, (p) => broadleaf(p, DARK_LEAF)),
  tree('autumn_tree', 'Осеннее дерево', ['autumn'], 5, (p) => broadleaf(p, AUTUMN)),
  tree('gold_tree', 'Золотое дерево', ['autumn'], 2, (p) => broadleaf(p, GOLD)),
  tree('snow_pine', 'Заснеженная ель', ['snow'], 6, (p) => conifer(p, DARK_LEAF, true), 40),
  tree('palm', 'Пальма', ['sand'], 1.5, (p) => {
    for (let i = 0; i < 9; i++) p.trunk(27 - i * 0.9 - (i * i) / 14, 56 - i * 4.5, 61 - i * 4.5, 5, 7, WOOD);
    for (const [x, y] of [[3, 25], [6, 8], [24, 2], [42, 9], [45, 27]]) {
      for (let k = 0; k <= 8; k++) {
        const t = k / 8;
        const bx = 16 + (x - 16) * t;
        const by = 20 + (y - 20) * t - Math.sin(t * Math.PI) * 8;
        p.ball(bx, by, 5 - t * 3, 4 - t * 2.4, LEAF);
      }
    }
    p.ball(14, 23, 3, 3, WOOD);
    p.ball(20, 23, 3, 3, WOOD);
  }),

  item('bush', 'Куст', 'Растения', true, [...GREEN, 'forest'], 3, (p) => {
    p.ball(9, 21, 8, 7, LEAF, 0.6); p.ball(23, 21, 8, 7, LEAF, 0.6); p.ball(16, 16, 11, 10, LEAF, 0.6);
  }),
  item('berry_bush', 'Ягодный куст', 'Растения', true, ['grass', 'forest'], 1, (p) => {
    p.ball(9, 21, 8, 7, DARK_LEAF, 0.6); p.ball(23, 21, 8, 7, DARK_LEAF, 0.6); p.ball(16, 16, 11, 10, DARK_LEAF, 0.6);
    p.dots(9, 16, 18, 12, 8, '#e8456b', 3);
  }),
  item('tall_grass', 'Высокая трава', 'Растения', false, [...GREEN, 'forest', 'swamp'], 4, (p) => {
    for (let i = 0; i < 13; i++) {
      const x = 5 + i * 1.8;
      p.line(x, 27, x + (i - 6) * 0.9, 12 + hash(i, 0, p.seed) * 9, 1.8, LEAF[1 + (i % 3)]);
    }
  }),
  item('flower_red', 'Красные цветы', 'Растения', false, GREEN, 1.5, (p) => flower(p, '#e8506a', '#ffd84d'), undefined),
  item('flower_yellow', 'Жёлтые цветы', 'Растения', false, ['grass', 'meadow', 'autumn'], 1.5, (p) => flower(p, '#ffd447', '#d9702f'), undefined),
  item('flower_blue', 'Синие цветы', 'Растения', false, ['meadow', 'forest'], 1.5, (p) => flower(p, '#6f8ff0', '#fff1a8'), undefined),
  item('flower_white', 'Белые цветы', 'Растения', false, ['meadow', 'sakura'], 1.5, (p) => flower(p, '#f4f1ff', '#ffb92e'), undefined),
  item('cattail', 'Камыш', 'Растения', false, ['swamp'], 5, (p) => {
    for (const [x, y] of [[9, 9], [16, 4], [23, 11]]) {
      p.line(x, y, x, 28, 1.6, LEAF[1]);
      p.ball(x, y + 5, 2.4, 5, WOOD);
    }
    p.line(12, 28, 5, 16, 1.6, LEAF[2]); p.line(20, 28, 28, 17, 1.6, LEAF[2]);
  }),
  item('lilypad', 'Кувшинка', 'Растения', false, ['water'], 0.4, (p) => {
    p.ball(16, 19, 12, 8, LEAF);
    p.line(16, 19, 27, 15, 2.5, LEAF[0]);
    for (const [x, y] of [[11, 17], [17, 17], [14, 13], [14, 18]]) p.ball(x, y, 3.2, 2.8, PINK);
    p.rect(13, 16, 3, 2, '#ffd84d');
  }, undefined),
  item('cactus', 'Кактус', 'Растения', true, ['sand', 'clay'], 1, (p) => {
    p.ball(16, 17, 5, 13, LEAF);
    p.ball(7, 17, 3, 6, LEAF); p.ball(10, 21, 5, 2.5, LEAF);
    p.ball(25, 12, 3, 6, LEAF); p.ball(22, 16, 5, 2.5, LEAF);
    p.dots(9, 16, 17, 4, 12, '#f3f0c0', 1);
    p.ball(16, 4, 3, 2.4, PINK);
  }),
  item('mushroom_red', 'Мухомор', 'Растения', false, ['forest'], 2, (p) => mushroom(p, RED, true)),
  item('mushroom_brown', 'Боровик', 'Растения', false, ['forest', 'autumn'], 2, (p) => mushroom(p, WOOD, false)),

  item('pebbles', 'Камешки', 'Камни', false, ['dirt', 'path', 'gravel', 'grass', 'sand'], 1, (p) => {
    p.ball(10, 23, 5, 3.5, STONE); p.ball(21, 19, 4, 3, STONE); p.ball(22, 26, 3, 2, STONE);
  }, undefined),
  item('rock', 'Камень', 'Камни', true, ['grass', 'rock', 'gravel', 'dirt', 'snow'], 1, (p) => {
    p.ball(16, 21, 11, 8, STONE, 0.35); p.ball(24, 25, 5, 4, STONE, 0.3);
  }),
  item('boulder', 'Валун', 'Камни', true, ['rock', 'gravel'], 2, (p) => {
    p.ball(24, 27, 20, 16, STONE, 0.3); p.ball(12, 34, 10, 8, STONE, 0.3); p.ball(38, 35, 8, 7, STONE, 0.3);
    p.line(27, 17, 31, 27, 1.2, STONE[0]); p.ball(17, 14, 8, 3.5, LEAF, 0.8);
  }, [24, 42, 21], 48, 48),
  item('crystal_blue', 'Голубой кристалл', 'Камни', true, ['rock', 'ice'], 1, (p) => crystal(p, BLUE)),
  item('crystal_violet', 'Фиолетовый кристалл', 'Камни', true, ['rock'], 0.7, (p) => crystal(p, VIOLET)),

  item('stump', 'Пень', 'Ферма', true, ['grass', 'forest', 'autumn'], 0.7, (p) => {
    p.trunk(16, 16, 27, 18, 22, WOOD);
    p.ball(16, 16, 9, 5, ['#b9824c', '#d3a263', '#e6bd7c', '#f4d69a']);
    p.ball(16, 16, 5, 2.6, ['#a97643', '#c49055', '#c49055', '#d3a263']);
  }),
  item('log', 'Бревно', 'Ферма', true, ['forest', 'grass'], 0.5, (p) => {
    p.rect(8, 16, 30, 4, WOOD[3]); p.rect(8, 20, 30, 4, WOOD[2]); p.rect(8, 24, 30, 4, WOOD[1]);
    p.ball(38, 22, 4, 6, WOOD);
    p.ball(8, 22, 5, 6, ['#b9824c', '#d3a263', '#e6bd7c', '#f4d69a']);
    p.ball(8, 22, 2, 3, WOOD);
  }, [24, 29, 20], 48),
  item('pumpkin', 'Тыква', 'Ферма', true, ['farm', 'farm_wet'], 1, (p) => {
    p.ball(9, 20, 7, 8, PUMPKIN); p.ball(23, 20, 7, 8, PUMPKIN); p.ball(16, 20, 8, 9, PUMPKIN);
    p.trunk(16, 7, 12, 3, 4, WOOD); p.ball(21, 10, 4, 2, LEAF);
  }),
  item('cabbage', 'Капуста', 'Ферма', false, ['farm', 'farm_wet'], 2, (p) => {
    p.ball(8, 22, 7, 5, DARK_LEAF); p.ball(24, 22, 7, 5, DARK_LEAF); p.ball(16, 18, 9, 9, LEAF, 0.3);
    p.ball(16, 16, 5, 5, ['#66ab44', '#98cc4e', '#bfe26a', '#def59a']);
  }),
  item('sprout', 'Росток', 'Ферма', false, ['farm', 'farm_wet'], 3, (p) => {
    p.line(16, 27, 16, 17, 1.8, LEAF[1]); p.ball(11, 17, 5, 3, LEAF); p.ball(21, 14, 5, 3, LEAF);
  }, undefined),
  item('wheat', 'Пшеница', 'Ферма', false, ['farm'], 2, (p) => {
    for (let i = 0; i < 7; i++) {
      const x = 5 + i * 3.7;
      const top = 6 + hash(i, 3, p.seed) * 6;
      p.line(16 + (x - 16) * 0.4, 29, x, top, 1.4, HAY[1]);
      p.ball(x, top, 2.2, 4.5, HAY);
    }
  }),
  item('hay', 'Стог сена', 'Ферма', true, [], 0, (p) => {
    p.trunk(16, 13, 28, 24, 26, HAY); p.ball(16, 13, 12, 5, HAY, 0.4);
    p.rect(4, 19, 25, 2, WOOD[2]); p.dots(16, 16, 22, 11, 6, HAY[0], 1);
  }),
  item('crate', 'Ящик', 'Ферма', true, [], 0, (p) => {
    p.rect(5, 8, 22, 6, WOOD[3]); p.rect(5, 14, 22, 14, WOOD[2]); p.rect(8, 17, 16, 8, WOOD[1]);
    p.line(9, 24, 23, 18, 2.5, WOOD[3]); p.rect(5, 13, 22, 1, WOOD[0]);
  }),
  item('barrel', 'Бочка', 'Ферма', true, [], 0, (p) => {
    p.ball(16, 19, 10, 11, WOOD); p.trunk(16, 9, 27, 17, 17, WOOD);
    p.rect(7, 13, 18, 2, STONE[1]); p.rect(7, 22, 18, 2, STONE[1]); p.ball(16, 9, 8, 3.5, ['#b9824c', '#d3a263', '#e6bd7c', '#f4d69a']);
  }),

  item('chest', 'Сундук', 'Декор', true, [], 0, (p) => {
    p.ball(16, 16, 12, 8, WOOD); p.rect(4, 16, 24, 11, WOOD[2]); p.rect(4, 16, 24, 2, WOOD[0]);
    for (const x of [6, 24]) p.rect(x, 10, 2, 17, HAY[2]);
    p.rect(14, 15, 4, 6, HAY[3]); p.rect(15, 18, 2, 2, WOOD[0]);
  }),
  item('sign', 'Указатель', 'Декор', true, ['path'], 0.4, (p) => {
    p.trunk(16, 14, 29, 4, 4, WOOD); p.rect(5, 6, 22, 12, WOOD[3]); p.rect(5, 16, 22, 2, WOOD[1]);
    p.rect(8, 9, 14, 2, WOOD[0]); p.rect(10, 13, 12, 2, WOOD[0]);
  }, [16, 29, 7]),
  item('fence', 'Забор', 'Декор', true, [], 0, (p) => {
    p.rect(0, 14, 32, 3, WOOD[3]); p.rect(0, 22, 32, 3, WOOD[2]);
    for (const x of [4, 22]) { p.trunk(x + 3, 9, 29, 6, 6, WOOD); p.ball(x + 3, 9, 3, 2, WOOD); }
  }, undefined),
  item('lantern', 'Фонарь', 'Декор', true, ['cobble', 'flagstone'], 0.3, (p) => {
    p.trunk(16, 22, 60, 3, 5, STONE); p.ball(16, 60, 7, 3, STONE);
    p.rect(9, 10, 14, 13, STONE[0]); p.rect(11, 12, 10, 9, '#ffd75e'); p.rect(12, 13, 4, 4, '#fff6c2'); p.rect(15, 12, 2, 9, STONE[0]);
    p.ball(16, 9, 10, 3.5, STONE);
  }, [16, 60, 10], 32, 64),
  item('well', 'Колодец', 'Декор', true, [], 0, (p) => {
    p.ball(24, 48, 18, 9, STONE, 0.3); p.rect(6, 38, 36, 10, STONE[1]); p.ball(24, 38, 18, 8, STONE);
    p.ball(24, 38, 13, 5, ['#24528c', '#2f6fb5', '#3b86c9', '#7fc8e8']);
    p.rect(8, 14, 3, 25, WOOD[2]); p.rect(37, 14, 3, 25, WOOD[1]);
    for (let y = 3; y < 17; y++) p.rect(24 - (y - 1) * 1.6, y, (y - 1) * 3.2, 1, RED[y % 4 < 2 ? 2 : 1]);
    p.line(24, 17, 24, 30, 1, WOOD[0]); p.rect(21, 29, 6, 5, WOOD[3]);
  }, [24, 54, 20], 48, 60),
  item('campfire', 'Костёр', 'Декор', true, [], 0, (p) => {
    for (const [x, y] of [[6, 25], [11, 29], [19, 29], [26, 25], [23, 21], [9, 21]]) p.ball(x, y, 4, 3, STONE);
    p.line(8, 27, 24, 21, 3.5, WOOD[1]); p.line(8, 21, 24, 27, 3.5, WOOD[2]);
    p.ball(16, 18, 7, 8, PUMPKIN); p.ball(16, 11, 3.5, 7, PUMPKIN); p.ball(16, 20, 4, 5, HAY);
  }),
  item('snowman', 'Снеговик', 'Декор', true, ['snow'], 0.3, (p) => {
    p.ball(16, 37, 12, 10, FROST); p.ball(16, 22, 9, 8, FROST); p.ball(16, 11, 7, 6.5, FROST);
    p.rect(13, 9, 2, 2, '#2b2a3f'); p.rect(19, 9, 2, 2, '#2b2a3f'); p.line(17, 13, 23, 14, 2, '#ee8b2f');
    p.rect(9, 16, 14, 3, RED[2]); p.rect(19, 18, 3, 8, RED[1]);
    p.rect(11, 1, 10, 5, '#3f3b5e'); p.rect(8, 5, 16, 2, '#3f3b5e');
  }, [16, 45, 13], 32, 48),
];

export function renderProp(prop: Prop, size: TileSize, seed: number, mood: Mood = 'day'): Pixels {
  // the witch shop is already painted as a night scene
  if (prop.sprite) return grade(sprite(prop.sprite, size), prop.sprite === 'spooky_house' && mood === 'night' ? 'day' : mood, /house|cottage|stall/.test(prop.sprite));
  const k = size === 16 ? 0.5 : 1;
  const painter = new Painter(prop.w, prop.h, k, seed + prop.id.length * 131);
  prop.draw!(painter);
  const img = painter.finish(prop.shadow);
  return grade(size === 64 ? scale2x(img, false) : img, mood, true);
}
