/** Side-view level model and autotile resolution. */
import { hash, noise } from '../pixel/core';
import { PROPS } from '../pixel/props';
import { E, IDS, N, NE, NW, S, SE, SW, W, groundId, reduceMask, FILL_VARIANTS } from './tiles';

/** 0 air, 1..4 ground themes */
export const CELL = { air: 0, platform: 5, bridge: 6, ladder: 7, spikes: 8, water: 9 } as const;
export const isGround = (c: number) => c >= 1 && c <= 4;

export interface Level {
  width: number;
  height: number;
  cells: number[][];
  /** prop index or -1; the prop stands on the bottom of its cell */
  props: number[][];
}

export const createLevel = (width: number, height: number): Level => ({
  width,
  height,
  cells: Array.from({ length: height }, () => new Array<number>(width).fill(0)),
  props: Array.from({ length: height }, () => new Array<number>(width).fill(-1)),
});

/** Atlas tile for a cell, or -1 for air. */
export function tileAt(level: Level, x: number, y: number): number {
  const at = (i: number, j: number) => level.cells[Math.min(level.height - 1, Math.max(0, j))][Math.min(level.width - 1, Math.max(0, i))];
  const c = level.cells[y][x];
  if (c === CELL.air) return -1;
  if (isGround(c)) {
    // any ground type connects, the level border counts as solid
    let mask = 0;
    const around: Array<[number, number, number]> = [[0, -1, N], [1, -1, NE], [1, 0, E], [1, 1, SE], [0, 1, S], [-1, 1, SW], [-1, 0, W], [-1, -1, NW]];
    for (const [i, j, bit] of around) if (isGround(at(x + i, y + j))) mask |= bit;
    mask = reduceMask(mask);
    const r = hash(x, y, 9);
    return groundId(c - 1, mask, r > 0.7 ? 1 + Math.floor(((r - 0.7) / 0.3) * (FILL_VARIANTS - 1)) : 0);
  }
  if (c === CELL.platform || c === CELL.bridge) {
    const joined = (v: number) => v === c || isGround(v);
    return (c === CELL.platform ? IDS.platform : IDS.bridge) + (joined(at(x - 1, y)) ? 1 : 0) + (joined(at(x + 1, y)) ? 2 : 0);
  }
  if (c === CELL.ladder) return IDS.ladder;
  if (c === CELL.spikes) return IDS.spikes;
  return y > 0 && level.cells[y - 1][x] === CELL.water ? IDS.water : IDS.waterTop;
}

export const PLATFORM_PROPS = [
  'oak', 'blossom', 'pine', 'dead_tree', 'hill_house', 'bush', 'berry_bush', 'tall_grass', 'flower_red', 'flower_yellow',
  'flower_blue', 'flower_white', 'mushroom_red', 'mushroom_brown', 'rock', 'crystal_blue', 'crystal_violet', 'stump', 'pumpkin',
  'hay', 'crate', 'barrel', 'chest', 'sign', 'fence', 'lantern', 'well', 'campfire', 'snowman',
];
export const propIndex = (id: string) => PROPS.findIndex((p) => p.id === id);

export function randomLevel(width: number, height: number, seed: number, theme = 1): Level {
  const level = createLevel(width, height);
  const set = (x: number, y: number, c: number) => {
    if (x >= 0 && y >= 0 && x < width && y < height) level.cells[y][x] = c;
  };
  const base = height - 5;
  const pit = Math.floor(width * 0.42 + hash(1, 1, seed) * 6);
  const tops: number[] = [];
  let top = base;
  for (let x = 0; x < width; x++) {
    if (x % 5 === 0 && x > 4) top = Math.min(height - 4, Math.max(height - 8, base + Math.round((noise(x / 512, 0, 90, seed) - 0.5) * 7)));
    const inPit = x >= pit && x < pit + 6;
    tops[x] = inPit ? -1 : top;
    for (let y = inPit ? height - 2 : top; y < height; y++) set(x, y, inPit ? CELL.water : theme);
    if (inPit) set(x, height - 1, theme);
  }
  // bridge across the water
  const bridge = Math.min(tops[pit - 1], height - 4);
  for (let x = pit; x < pit + 6; x++) set(x, bridge, CELL.bridge);
  // floating islands and wooden platforms
  for (let x = 6; x < width - 6; x += 9) {
    if (Math.abs(x - pit - 3) < 6) continue;
    const y = Math.max(3, tops[x] - 4 - Math.floor(hash(x, 2, seed) * 3));
    const wood = hash(x, 3, seed) > 0.5;
    const len = 3 + Math.floor(hash(x, 4, seed) * 3);
    for (let i = 0; i < len; i++) {
      set(x + i, y, wood ? CELL.platform : theme);
      if (!wood && i > 0 && i < len - 1) set(x + i, y + 1, theme);
    }
    if (hash(x, 5, seed) > 0.4) for (let j = y; j < tops[x]; j++) set(x, j, CELL.ladder);
  }
  // a spike trap
  const trap = Math.floor(width * 0.72);
  if (tops[trap] === tops[trap + 1] && tops[trap] > 0) for (const x of [trap, trap + 1]) set(x, tops[x] - 1, CELL.spikes);
  // scenery on flat ground
  const small = ['tall_grass', 'bush', 'flower_red', 'flower_yellow', 'mushroom_red', 'rock', 'crate', 'sign', 'berry_bush'];
  let busy = 0;
  for (let x = 1; x < width - 1; x++) {
    const y = tops[x] - 1;
    if (y < 1 || level.cells[y][x] !== CELL.air || x < busy) continue;
    const flat = (r: number) => Array.from({ length: r * 2 + 1 }, (_, i) => tops[x - r + i]).every((v) => v === tops[x]);
    if (x === 8 || (x > width - 12 && flat(3) && !level.props.flat().includes(propIndex('hill_house')) && x > trap + 6)) {
      level.props[y][x] = propIndex('hill_house');
      busy = x + 6;
    } else if (hash(x, 6, seed) > 0.86 && flat(1)) {
      level.props[y][x] = propIndex(theme === 2 ? 'dead_tree' : theme === 3 ? 'pine' : hash(x, 9, seed) > 0.5 ? 'oak' : 'pine');
      busy = x + 3;
    } else if (hash(x, 7, seed) > 0.68) {
      level.props[y][x] = propIndex(small[Math.floor(hash(x, 8, seed) * small.length)]);
    }
  }
  return level;
}
