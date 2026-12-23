import { useEffect, useMemo, useRef, useState, type PointerEvent } from 'react';
import { canvasBlob, drawMap, saveBlob, tileCanvases } from '../lib/pixel/canvas';
import { VARIANT_COUNT } from '../lib/pixel/generator';
import { TERRAINS } from '../lib/pixel/terrains';
import { collisionGrid, createMap, randomMap, tiledMap, type Tileset, type Vertices } from '../lib/pixel/tileset';
import { Button, Panel, type Notify } from './ui';

export const MAP_W = 30;
export const MAP_H = 20;
const HISTORY = 40;

export default function MapEditor({
  set,
  extrude,
  map,
  onChange,
  notify,
}: {
  set: Tileset;
  extrude: number;
  map: Vertices;
  onChange: (map: Vertices) => void;
  notify: Notify;
}) {
  const [brush, setBrush] = useState(3);
  const [radius, setRadius] = useState(1);
  const [grid, setGrid] = useState(false);
  const [collision, setCollision] = useState(false);
  const [frame, setFrame] = useState(0);
  const [history, setHistory] = useState<Vertices[]>([]);
  const ref = useRef<HTMLCanvasElement>(null);
  const painting = useRef(false);
  const tiles = useMemo(() => tileCanvases(set), [set]);
  const { size, seed } = set;
  const width = map[0].length - 1;
  const height = map.length - 1;

  useEffect(() => {
    const timer = setInterval(() => setFrame((f) => (f + 1) % VARIANT_COUNT), 220);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const ctx = ref.current!.getContext('2d')!;
    drawMap(ctx, tiles, map, size, seed, frame);
    const blocked = collision ? collisionGrid(map) : null;
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        if (blocked?.[y][x]) {
          ctx.fillStyle = 'rgba(239,68,68,0.45)';
          ctx.fillRect(x * size, y * size, size, size);
        }
        if (grid) {
          ctx.strokeStyle = 'rgba(255,255,255,0.3)';
          ctx.strokeRect(x * size + 0.5, y * size + 0.5, size, size);
        }
      }
    }
  }, [tiles, map, size, seed, frame, grid, collision, width, height]);

  const remember = () => setHistory((h) => [...h.slice(1 - HISTORY), map]);

  const paint = (e: PointerEvent<HTMLCanvasElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    const cx = ((e.clientX - box.left) / box.width) * width;
    const cy = ((e.clientY - box.top) / box.height) * height;
    let changed = false;
    const next = map.map((row, y) =>
      row.map((value, x) => {
        if (Math.hypot(x - cx, y - cy) > radius - 0.25 || value === brush) return value;
        changed = true;
        return brush;
      }),
    );
    if (changed) onChange(next);
  };

  const replace = (next: Vertices) => {
    remember();
    onChange(next);
  };

  const exportPng = async () => {
    const canvas = document.createElement('canvas');
    canvas.width = width * size;
    canvas.height = height * size;
    drawMap(canvas.getContext('2d')!, tiles, map, size, seed, 0);
    saveBlob(await canvasBlob(canvas), `map_${width}x${height}_${size}px.png`);
    notify('Картинка карты сохранена');
  };

  const exportTiled = () => {
    const json = JSON.stringify(tiledMap(map, size, extrude, seed));
    saveBlob(new Blob([json], { type: 'application/json' }), 'map.tmj');
    notify('map.tmj сохранён. Ему нужен tileset.png из пакета того же размера и отступа');
  };

  return (
    <div className="grid gap-4 lg:grid-cols-[220px_minmax(0,1fr)]">
      <Panel title="Кисть" className="self-start">
        <div className="grid grid-cols-2 gap-2 lg:grid-cols-1">
          {TERRAINS.map((t, i) => (
            <Button key={t.id} active={brush === i} onClick={() => setBrush(i)} className="flex items-center gap-2 text-left">
              <span className="h-4 w-4 rounded" style={{ background: t.shades[1] }} />
              {t.name}
            </Button>
          ))}
        </div>
        <label className="mt-4 block text-sm text-slate-300">
          Размер кисти: {radius}
          <input type="range" min={1} max={4} value={radius} onChange={(e) => setRadius(Number(e.target.value))} className="w-full" />
        </label>
        <label className="mt-2 flex items-center gap-2 text-sm text-slate-300">
          <input type="checkbox" checked={grid} onChange={(e) => setGrid(e.target.checked)} /> Сетка
        </label>
        <label className="mt-2 flex items-center gap-2 text-sm text-slate-300">
          <input type="checkbox" checked={collision} onChange={(e) => setCollision(e.target.checked)} /> Коллизии
        </label>
      </Panel>

      <Panel className="self-start">
        <div className="mb-3 flex flex-wrap gap-2">
          <Button onClick={() => replace(randomMap(width, height, Math.floor(Math.random() * 1e6)))}>Случайный ландшафт</Button>
          <Button onClick={() => replace(createMap(width, height, brush))}>Залить кистью</Button>
          <Button
            disabled={history.length === 0}
            onClick={() => {
              onChange(history[history.length - 1]);
              setHistory((h) => h.slice(0, -1));
            }}
          >
            Отменить
          </Button>
          <span className="grow" />
          <Button onClick={exportPng}>PNG карты</Button>
          <Button onClick={exportTiled}>Tiled (.tmj)</Button>
        </div>
        <canvas
          ref={ref}
          width={width * size}
          height={height * size}
          className="w-full cursor-crosshair touch-none rounded-lg [image-rendering:pixelated]"
          onPointerDown={(e) => {
            painting.current = true;
            e.currentTarget.setPointerCapture(e.pointerId);
            remember();
            paint(e);
          }}
          onPointerMove={(e) => painting.current && paint(e)}
          onPointerUp={() => (painting.current = false)}
          onPointerCancel={() => (painting.current = false)}
        />
        <p className="mt-2 text-xs text-slate-500">
          {width} × {height} клеток по {size} px. Переходы подбираются автоматически. Эта карта попадает в пакет для движка.
        </p>
      </Panel>
    </div>
  );
}
