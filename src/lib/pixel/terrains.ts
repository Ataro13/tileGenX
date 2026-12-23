/** Cozy palette. Order of the list is the draw priority: later terrains overlap earlier ones. */
export type Kind =
  | 'water' | 'lava' | 'ice' | 'swamp' | 'sand' | 'soil' | 'furrows' | 'gravel'
  | 'turf' | 'cobble' | 'flagstone' | 'brick' | 'planks' | 'checker' | 'snow';

export type Edge = 'fringe' | 'soft' | 'hard' | 'snow';

export interface Terrain {
  id: string;
  name: string;
  group: 'Вода и лёд' | 'Земля' | 'Трава' | 'Камень и полы';
  kind: Kind;
  edge: Edge;
  /** darkest → lightest */
  c: [string, string, string, string, string];
  /** small decoration colours (flowers, leaves, moss…) */
  extra?: string[];
  rim: string;
  walkable: boolean;
  speed: number;
}

const t = (
  id: string, name: string, group: Terrain['group'], kind: Kind, edge: Edge,
  c: Terrain['c'], rim: string, extra?: string[], speed = 1, walkable = true,
): Terrain => ({ id, name, group, kind, edge, c, rim, extra, speed, walkable });

export const TERRAINS: Terrain[] = [
  t('water', 'Вода', 'Вода и лёд', 'water', 'soft', ['#2f6fb5', '#3b86c9', '#479dd6', '#7fc8e8', '#e4fbff'], '#24528c', undefined, 0, false),
  t('lava', 'Лава', 'Вода и лёд', 'lava', 'soft', ['#3a1f2b', '#57262c', '#c9442c', '#f5832f', '#ffd75e'], '#2a141f', undefined, 0, false),
  t('ice', 'Лёд', 'Вода и лёд', 'ice', 'soft', ['#86bfdc', '#a3d5ea', '#b9e3f2', '#d5f1f9', '#ffffff'], '#6a9fc4', undefined, 1.3),
  t('swamp', 'Болото', 'Вода и лёд', 'swamp', 'soft', ['#3d5a45', '#4a6d4c', '#587f50', '#7a9c55', '#b8cc6a'], '#2d4236', ['#7fae45', '#f2a7c3'], 0.5),
  t('sand', 'Песок', 'Земля', 'sand', 'soft', ['#cf9e63', '#e3bb78', '#eecb87', '#f6dc9c', '#fdeec0'], '#b98552', ['#f7b9a4', '#ffffff'], 0.85),
  t('mud', 'Грязь', 'Земля', 'soil', 'soft', ['#4d362e', '#5f4336', '#6c4d3c', '#7e5c46', '#a58565'], '#3a2823', undefined, 0.6),
  t('clay', 'Глина', 'Земля', 'soil', 'soft', ['#9c513d', '#b56348', '#c47251', '#d5875f', '#eaab7e'], '#7a3b31'),
  t('dirt', 'Земля', 'Земля', 'soil', 'soft', ['#8a5a3b', '#a26d45', '#b27b4d', '#c48f5b', '#e0b47c'], '#6c432f'),
  t('path', 'Тропинка', 'Земля', 'gravel', 'soft', ['#a97c55', '#c29565', '#d0a572', '#ddb682', '#efd2a0'], '#8b6144'),
  t('farm', 'Грядки', 'Земля', 'furrows', 'hard', ['#5a3727', '#6f4530', '#855538', '#9b6842', '#b98555'], '#44291f'),
  t('farm_wet', 'Политые грядки', 'Земля', 'furrows', 'hard', ['#362422', '#452e2a', '#553932', '#664439', '#8fa3ad'], '#2a1b1b'),
  t('gravel', 'Гравий', 'Земля', 'gravel', 'soft', ['#77716f', '#928b85', '#a39c93', '#b6afa3', '#d6d0c0'], '#5f5a5b'),
  t('grass', 'Трава', 'Трава', 'turf', 'fringe', ['#3c7a3e', '#55983f', '#68ac43', '#85c24a', '#b5da5c'], '#2f6238'),
  t('meadow', 'Цветочный луг', 'Трава', 'turf', 'fringe', ['#478c42', '#62a945', '#77bd49', '#96d053', '#c6e56a'], '#367039', ['#ffffff', '#ffd84d', '#f57fa6', '#a98bf0']),
  t('autumn', 'Осенняя трава', 'Трава', 'turf', 'fringe', ['#8a6a2f', '#ab8a36', '#c19f3e', '#d6b64b', '#eed36a'], '#6e5029', ['#e8743b', '#c94a35', '#f4b13d']),
  t('sakura', 'Лепестки сакуры', 'Трава', 'turf', 'fringe', ['#4a8a55', '#62a45c', '#76b764', '#93c972', '#bfe08c'], '#397048', ['#ffd1e0', '#f79ec0', '#ffffff']),
  t('forest', 'Лесной мох', 'Трава', 'turf', 'fringe', ['#245244', '#2f6649', '#3b784b', '#4f8c4d', '#78a855'], '#1c3f39', ['#8a5a35', '#b97a3c']),
  t('rock', 'Скала', 'Камень и полы', 'cobble', 'hard', ['#5b5668', '#706b7d', '#837e8e', '#9d98a5', '#c2bdc4'], '#3f3b4e', ['#6e9a48']),
  t('cobble', 'Брусчатка', 'Камень и полы', 'cobble', 'hard', ['#66707e', '#7f8a96', '#929da7', '#adb7bd', '#d3dadb'], '#454c5c', ['#6fa043'], 1.15),
  t('flagstone', 'Каменные плиты', 'Камень и полы', 'flagstone', 'hard', ['#8a7f78', '#a89c90', '#b8ac9d', '#cbc0ae', '#e6ddc8'], '#665d5c', ['#7ba34a'], 1.15),
  t('brick', 'Кирпич', 'Камень и полы', 'brick', 'hard', ['#7d3f3a', '#a5533f', '#b96346', '#ce7a54', '#e8a478'], '#5c2f31', ['#d9c4a5'], 1.15),
  t('planks', 'Доски', 'Камень и полы', 'planks', 'hard', ['#6e4330', '#94603c', '#ab7444', '#c18a50', '#e0b06c'], '#4d2e26', undefined, 1.15),
  t('checker', 'Плитка в клетку', 'Камень и полы', 'checker', 'hard', ['#7c6a76', '#b59a95', '#d9c3b0', '#ecdcc4', '#fbf2da'], '#5d4d5c', undefined, 1.15),
  t('snow', 'Снег', 'Трава', 'snow', 'snow', ['#a9c6e3', '#c9ddf0', '#e4eff8', '#f3f9fc', '#ffffff'], '#8fb0d6', undefined, 0.7),
];

export const terrainIndex = (id: string) => TERRAINS.findIndex((x) => x.id === id);
export const isLiquid = (i: number) => TERRAINS[i].kind === 'water' || TERRAINS[i].kind === 'lava';
