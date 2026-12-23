import { useEffect, useMemo, useRef, useState, type PointerEvent } from 'react';
import { canvasBlob, saveBlob } from '../lib/pixel/canvas';
import { TILE_SIZES, type TileSize } from '../lib/pixel/core';
import type { Mood } from '../lib/pixel/grade';
import { PROPS } from '../lib/pixel/props';
import { buildPlatformPack, createPlatformArt, drawLevel, play } from '../lib/platformer/art';
import { CELL, PLATFORM_PROPS, propIndex, randomLevel, createLevel, type Level } from '../lib/platformer/level';
import { GROUNDS } from '../lib/platformer/tiles';
import { Button, Panel, type Notify } from './ui';

export const LEVEL_W = 56;
export const LEVEL_H = 16;

const BRUSHES = [
  ...GROUNDS.map((g, i) => ({ id: i + 1, name: g.name, color: g.top[2] })),
  { id: CELL.platform, name: 'Платформа', color: '#c98c48' },
  { id: CELL.bridge, name: 'Мост', color: '#8a7038' },
  { id: CELL.ladder, name: 'Лестница', color: '#9c6238' },
  { id: CELL.spikes, name: 'Шипы', color: '#c5cbdc' },
  { id: CELL.water, name: 'Вода', color: '#3b86c9' },
  { id: CELL.air, name: 'Ластик', color: 'transparent' },
];

export default function PlatformerEditor({ size, seed, mood, packSizes, level, onChange, notify }: {
  size: TileSize;
  seed: number;
  mood: Mood;
  packSizes: TileSize[];
  level: Level;
  onChange: (level: Level) => void;
  notify: Notify;
}) {
  const [brush, setBrush] = useState(1);
  const [prop, setProp] = useState<number | null>(null);
  const [playing, setPlaying] = useState(false);
  const [busy, setBusy] = useState(false);
  const [history, setHistory] = useState<Level[]>([]);
  const ref = useRef<HTMLCanvasElement>(null);
  const painting = useRef(false);
  const art = useMemo(() => createPlatformArt(size, seed, mood), [size, seed, mood]);
  const thumbs = useMemo(() => art.props.map((c) => c?.toDataURL()), [art]);
  const width = level.width * size;
  const height = level.height * size;

  useEffect(() => {
    const canvas = ref.current!;
    if (playing) {
      // a 16:9 window that follows the hero
      canvas.width = size * 24;
      canvas.height = Math.round(size * 13.5);
      return play(canvas, art, level);
    }
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d')!;
    ctx.imageSmoothingEnabled = false;
    let frame = 0;
    const draw = () => drawLevel(ctx, art, level, frame++);
    draw();
    const timer = setInterval(draw, 130);
    return () => clearInterval(timer);
  }, [art, level, playing, size, width, height]);

  const replace = (next: Level) => {
    setHistory((h) => [...h.slice(-39), level]);
    onChange(next);
  };

  const paint = (e: PointerEvent<HTMLCanvasElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    const x = Math.floor(((e.clientX - box.left) / box.width) * level.width);
    const y = Math.floor(((e.clientY - box.top) / box.height) * level.height);
    if (level.cells[y]?.[x] === undefined) return;
    const erase = prop === null && brush === CELL.air;
    const cells = level.cells.map((r) => [...r]);
    const props = level.props.map((r) => [...r]);
    if (prop !== null) props[y][x] = prop;
    else cells[y][x] = brush;
    if (erase) props[y][x] = -1;
    if (cells[y][x] === level.cells[y][x] && props[y][x] === level.props[y][x]) return;
    onChange({ ...level, cells, props });
  };

  const download = async (canvas: HTMLCanvasElement, name: string) => {
    saveBlob(await canvasBlob(canvas), name);
    notify(`Сохранено: ${name}`);
  };

  const pack = async () => {
    setBusy(true);
    try {
      saveBlob(await buildPlatformPack(packSizes, seed, mood, level), 'tileforge_platformer.zip');
      notify('Пакет платформера сохранён');
    } catch (error) {
      console.error(error);
      notify('Не удалось собрать пакет');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid gap-4 lg:grid-cols-[250px_minmax(0,1fr)]">
      <Panel title="Кисти" className="self-start">
        <div className="grid grid-cols-2 gap-1.5">
          {BRUSHES.map((b) => (
            <Button key={b.id} active={prop === null && brush === b.id} disabled={playing} className="flex items-center gap-1 px-1.5 text-left text-xs"
              onClick={() => { setBrush(b.id); setProp(null); }}>
              <span className="h-3 w-3 shrink-0 rounded-sm border border-slate-500" style={{ background: b.color }} />
              {b.name}
            </Button>
          ))}
        </div>
        <p className="mb-1.5 mt-3 text-xs text-slate-500">Объекты и дома</p>
        <div className="grid max-h-64 grid-cols-4 gap-1.5 overflow-y-auto">
          {PLATFORM_PROPS.map((id) => {
            const i = propIndex(id);
            return (
              <button key={id} title={PROPS[i].name} aria-label={PROPS[i].name} aria-pressed={prop === i} disabled={playing} onClick={() => setProp(i)}
                className={`flex h-14 items-end justify-center rounded-md border-2 bg-slate-800 p-0.5 ${prop === i ? 'border-emerald-400' : 'border-transparent'}`}>
                <img src={thumbs[i]} alt="" className="max-h-full max-w-full [image-rendering:pixelated]" />
              </button>
            );
          })}
        </div>
        <p className="mb-1.5 mt-3 text-xs text-slate-500">Новый уровень</p>
        <div className="grid grid-cols-2 gap-1.5">
          {GROUNDS.map((g, i) => (
            <Button key={g.id} disabled={playing} onClick={() => replace(randomLevel(level.width, level.height, Math.floor(Math.random() * 1e6), i + 1))}>{g.name}</Button>
          ))}
        </div>
        <Button className="mt-1.5 w-full" disabled={playing} onClick={() => replace(createLevel(level.width, level.height))}>Пустой уровень</Button>
      </Panel>

      <Panel className="self-start">
        <div className="mb-3 flex flex-wrap gap-2">
          <Button primary onClick={(e) => { e.currentTarget.blur(); setPlaying(!playing); }}>{playing ? '■ Стоп' : '▶ Играть'}</Button>
          <Button disabled={playing || history.length === 0} onClick={() => { onChange(history[history.length - 1]); setHistory((h) => h.slice(0, -1)); }}>Отменить</Button>
          <span className="grow" />
          <Button onClick={() => download(art.atlas, `platformer_tiles_${size}px.png`)}>Тайлсет PNG</Button>
          <Button disabled={playing} onClick={() => download(ref.current!, `level_${size}px.png`)}>Уровень PNG</Button>
          <Button primary disabled={busy || packSizes.length === 0} onClick={pack}>{busy ? 'Собираю…' : `ZIP платформера (${TILE_SIZES.filter((s) => packSizes.includes(s)).join(', ')})`}</Button>
        </div>
        <div className="overflow-x-auto rounded-lg">
          <canvas
            ref={ref}
            className={`rounded-lg [image-rendering:pixelated] ${playing ? 'w-full' : 'cursor-crosshair touch-none'}`}
            style={playing ? undefined : { width: level.width * 32, maxWidth: 'none' }}
            onPointerDown={(e) => {
              if (playing) return;
              painting.current = true;
              e.currentTarget.setPointerCapture(e.pointerId);
              setHistory((h) => [...h.slice(-39), level]);
              paint(e);
            }}
            onPointerMove={(e) => painting.current && !playing && paint(e)}
            onPointerUp={() => (painting.current = false)}
            onPointerCancel={() => (painting.current = false)}
          />
        </div>
        <p className="mt-2 text-xs text-slate-500">
          {playing ? '← → или A D — бег · пробел — прыжок · ↑ ↓ — лестница' : `Уровень ${level.width} × ${level.height}. Прокрутите вправо, чтобы увидеть весь.`}
        </p>
      </Panel>
    </div>
  );
}
