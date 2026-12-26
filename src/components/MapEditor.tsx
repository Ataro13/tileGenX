import { useEffect, useRef, useState, type PointerEvent } from 'react';
import { canvasBlob, drawMap, saveBlob, type Art } from '../lib/pixel/canvas';
import { PROPS } from '../lib/pixel/props';
import { TERRAINS } from '../lib/pixel/terrains';
import { FRAMES, FRAME_MS, collisionGrid, createMap, randomMap, scatterProps, type Biome, type GameMap } from '../lib/pixel/tileset';
import { Button, Panel, type Notify } from './ui';

export const MAP_W = 36;
export const MAP_H = 24;
const HISTORY = 40;
const BIOMES: Array<{ id: Biome; name: string }> = [
  { id: 'valley', name: 'Долина' },
  { id: 'autumn', name: 'Осень' },
  { id: 'winter', name: 'Зима' },
  { id: 'desert', name: 'Пустыня' },
];

type Tool = 'terrain' | 'prop' | 'erase';

export default function MapEditor({ art, map, onChange, notify }: { art: Art; map: GameMap; onChange: (map: GameMap) => void; notify: Notify }) {
  const [tool, setTool] = useState<Tool>('terrain');
  const [brush, setBrush] = useState(() => TERRAINS.findIndex((t) => t.id === 'grass'));
  const [prop, setProp] = useState(0);
  const [radius, setRadius] = useState(2);
  const [grid, setGrid] = useState(false);
  const [collision, setCollision] = useState(false);
  const [frame, setFrame] = useState(0);
  const [history, setHistory] = useState<GameMap[]>([]);
  const ref = useRef<HTMLCanvasElement>(null);
  const painting = useRef(false);
  const { size } = art.set;
  const { width, height } = map;

  useEffect(() => {
    const timer = setInterval(() => setFrame((f) => (f + 1) % FRAMES), FRAME_MS);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const ctx = ref.current!.getContext('2d')!;
    drawMap(ctx, art, map, frame);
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
  }, [art, map, size, frame, grid, collision, width, height]);

  const remember = () => setHistory((h) => [...h.slice(1 - HISTORY), map]);
  const replace = (next: GameMap) => {
    remember();
    onChange(next);
  };

  const paint = (e: PointerEvent<HTMLCanvasElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    const cx = ((e.clientX - box.left) / box.width) * width;
    const cy = ((e.clientY - box.top) / box.height) * height;
    if (tool === 'terrain') {
      let changed = false;
      const vertices = map.vertices.map((row, y) =>
        row.map((value, x) => {
          if (Math.hypot(x - cx, y - cy) > radius - 0.25 || value === brush) return value;
          changed = true;
          return brush;
        }),
      );
      if (changed) onChange({ ...map, vertices });
      return;
    }
    const x = Math.floor(cx);
    const y = Math.floor(cy);
    const value = tool === 'prop' ? prop : -1;
    if (map.props[y]?.[x] === undefined || map.props[y][x] === value) return;
    const props = map.props.map((row) => [...row]);
    props[y][x] = value;
    onChange({ ...map, props });
  };

  const exportPng = async () => {
    const canvas = document.createElement('canvas');
    canvas.width = width * size;
    canvas.height = height * size;
    drawMap(canvas.getContext('2d')!, art, map, 0);
    saveBlob(await canvasBlob(canvas), `map_${width}x${height}_${size}px.png`);
    notify('Картинка карты сохранена');
  };

  return (
    <div className="grid gap-4 lg:grid-cols-[250px_minmax(0,1fr)]">
      <Panel title="Инструменты" className="self-start">
        <div className="mb-3 grid grid-cols-3 gap-1.5">
          <Button active={tool === 'terrain'} onClick={() => setTool('terrain')} className="px-1">Земля</Button>
          <Button active={tool === 'prop'} onClick={() => setTool('prop')} className="px-1">Объект</Button>
          <Button active={tool === 'erase'} onClick={() => setTool('erase')} className="px-1">Ластик</Button>
        </div>
        {tool === 'terrain' && (
          <>
            <select aria-label="Местность" value={brush} onChange={(e) => setBrush(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2 py-2 text-sm">
              {TERRAINS.map((t, i) => <option key={t.id} value={i}>{t.name}</option>)}
            </select>
            <label className="mt-3 block text-sm text-slate-300">
              Размер кисти: {radius}
              <input type="range" min={1} max={5} value={radius} onChange={(e) => setRadius(Number(e.target.value))} className="w-full" />
            </label>
          </>
        )}
        {tool === 'prop' && (
          <div className="grid max-h-72 grid-cols-4 gap-1.5 overflow-y-auto">
            {PROPS.map((p, i) => (
              <button key={p.id} title={p.name} aria-label={p.name} aria-pressed={i === prop} onClick={() => setProp(i)}
                className={`flex h-14 items-end justify-center rounded-md border-2 bg-slate-800 ${i === prop ? 'border-emerald-400' : 'border-transparent'}`}>
                <img src={art.props[i].toDataURL()} alt="" className="max-h-full max-w-full [image-rendering:pixelated]" />
              </button>
            ))}
          </div>
        )}
        <label className="mt-3 flex items-center gap-2 text-sm text-slate-300">
          <input type="checkbox" checked={grid} onChange={(e) => setGrid(e.target.checked)} /> Сетка
        </label>
        <label className="mt-2 flex items-center gap-2 text-sm text-slate-300">
          <input type="checkbox" checked={collision} onChange={(e) => setCollision(e.target.checked)} /> Коллизии
        </label>
        <p className="mb-1.5 mt-4 text-xs text-slate-500">Новый ландшафт</p>
        <div className="grid grid-cols-2 gap-1.5">
          {BIOMES.map((b) => (
            <Button key={b.id} onClick={() => replace(randomMap(width, height, Math.floor(Math.random() * 1e6), b.id))}>{b.name}</Button>
          ))}
        </div>
        <Button className="mt-1.5 w-full" onClick={() => replace(scatterProps(map, Math.floor(Math.random() * 1e6)))}>Расставить объекты</Button>
        <Button className="mt-1.5 w-full" onClick={() => replace(createMap(width, height, brush))}>Очистить и залить</Button>
      </Panel>

      <Panel className="self-start">
        <div className="mb-3 flex flex-wrap gap-2">
          <Button disabled={history.length === 0} onClick={() => {
            onChange(history[history.length - 1]);
            setHistory((h) => h.slice(0, -1));
          }}>
            Отменить
          </Button>
          <span className="grow" />
          <Button onClick={exportPng}>PNG карты</Button>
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
          {width} × {height} клеток по {size} px. Эта карта попадает в пакет для движка (там же файл для Tiled).
        </p>
      </Panel>
    </div>
  );
}
