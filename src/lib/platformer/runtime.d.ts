export interface Game {
  tile: number;
  width: number;
  height: number;
  cells: number[][];
  ids: number[][];
  columns: number;
  atlas: HTMLCanvasElement | HTMLImageElement;
  waterTop: number;
  water: number;
  waterFrames: number;
  props: Array<{ image: HTMLCanvasElement | HTMLImageElement; x: number; y: number }>;
  background: HTMLCanvasElement | HTMLImageElement;
  hero: HTMLCanvasElement | HTMLImageElement;
}
export function createGame(canvas: HTMLCanvasElement, game: Game): () => void;
export function drawBackground(ctx: CanvasRenderingContext2D, image: CanvasImageSource & { width: number; height: number }, width: number, height: number, scroll: number): void;
