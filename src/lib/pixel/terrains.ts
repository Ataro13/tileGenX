export type TerrainId = 'water' | 'sand' | 'dirt' | 'grass' | 'stone' | 'snow';

export interface Terrain {
  id: TerrainId;
  name: string;
  /** dark, base, mid, light */
  shades: [string, string, string, string];
  accent: string;
  /** edge colour used where this terrain overlaps a lower one */
  rim: string;
  walkable: boolean;
  /** movement speed multiplier for the game engine */
  speed: number;
}

/** Order is the draw priority: a later terrain overlaps an earlier one. */
export const TERRAINS: Terrain[] = [
  { id: 'water', name: 'Вода', shades: ['#2a68b0', '#357fc4', '#4394d1', '#8fd0ee'], accent: '#d8f3fb', rim: '#1f4f8c', walkable: false, speed: 0 },
  { id: 'sand', name: 'Песок', shades: ['#d9b36a', '#e8c880', '#efd493', '#f8e6b0'], accent: '#c29a55', rim: '#b58a48', walkable: true, speed: 0.8 },
  { id: 'dirt', name: 'Земля', shades: ['#825230', '#99633a', '#aa7345', '#c08d5a'], accent: '#d6b084', rim: '#5c3820', walkable: true, speed: 1 },
  { id: 'grass', name: 'Трава', shades: ['#3f8a3a', '#52a344', '#63b34a', '#86cc55'], accent: '#f4e663', rim: '#2b6231', walkable: true, speed: 1 },
  { id: 'stone', name: 'Брусчатка', shades: ['#5d6675', '#78828f', '#8d97a3', '#b4bcc5'], accent: '#6f9a45', rim: '#3b4250', walkable: true, speed: 1.15 },
  { id: 'snow', name: 'Снег', shades: ['#c5dbee', '#e2eef8', '#eef6fc', '#ffffff'], accent: '#a9c9e6', rim: '#90b3d4', walkable: true, speed: 0.7 },
];
