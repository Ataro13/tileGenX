import { useEffect, useMemo, useRef, useState } from 'react';
import { canvasBlob, saveBlob, toCanvas, type Art } from '../lib/pixel/canvas';
import { TILE_SIZES, type TileSize } from '../lib/pixel/core';
import { PROPS, renderProp } from '../lib/pixel/props';
import { TERRAINS, isLiquid } from '../lib/pixel/terrains';
import {
  BLOCK, FRAMES, FRAME_MS, buildAutotileSheet, buildTileset, extrudeAtlas, fillId, getTile, landId, shoreId, tileRect,
} from '../lib/pixel/tileset';
import { Button, Panel, type Notify } from './ui';

const GROUPS = ['Трава', 'Земля', 'Вода и лёд', 'Камень и полы'] as const;

export default function TilesetPanel({ art, extrude, notify }: { art: Art; extrude: number; notify: Notify }) {
  const [terrain, setTerrain] = useState(() => TERRAINS.findIndex((t) => t.id === 'grass'));
  const [grid, setGrid] = useState(false);
  const preview = useRef<HTMLCanvasElement>(null);
  const { set } = art;
  const { size, seed, mood } = set;
  const liquid = isLiquid(terrain);
  const t = TERRAINS[terrain];
  const thumbs = useMemo(() => set.blocks.map((b) => toCanvas(b).toDataURL()), [set]);
  const propUrls = useMemo(() => art.props.map((c) => c.toDataURL()), [art]);
  const side = size * BLOCK * 2;

  useEffect(() => {
    const ctx = preview.current!.getContext('2d')!;
    let frame = 0;
    const draw = () => {
      for (let y = 0; y < BLOCK * 2; y++) {
        for (let x = 0; x < BLOCK * 2; x++) {
          const position = (y % BLOCK) * BLOCK + (x % BLOCK);
          const from = tileRect(fillId(terrain, position) + (liquid ? frame * 16 : 0), size);
          ctx.drawImage(art.atlas, from.x, from.y, size, size, x * size, y * size, size, size);
          if (grid) {
            ctx.strokeStyle = 'rgba(255,255,255,0.4)';
            ctx.strokeRect(x * size + 0.5, y * size + 0.5, size, size);
          }
        }
      }
    };
    draw();
    if (!liquid) return;
    const timer = setInterval(() => {
      frame = (frame + 1) % FRAMES;
      draw();
    }, FRAME_MS);
    return () => clearInterval(timer);
  }, [art, terrain, liquid, size, grid]);

  const download = async (canvas: HTMLCanvasElement, name: string) => {
    try {
      saveBlob(await canvasBlob(canvas), name);
      notify(`Сохранено: ${name}`);
    } catch {
      notify('Не удалось создать PNG');
    }
  };

  const downloadTexture = (s: TileSize) => {
    const source = s === size ? set : buildTileset(s, seed, [terrain], mood);
    download(toCanvas(source.blocks[terrain]), `${t.id}_${s}px.png`);
  };
  const downloadTile = (s: TileSize) => {
    const source = s === size ? set : buildTileset(s, seed, [terrain], mood);
    download(toCanvas(getTile(source, fillId(terrain, 0))), `${t.id}_tile_${s}x${s}.png`);
  };

  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-[250px_minmax(0,1fr)_300px]">
        <Panel title={`Местности · ${TERRAINS.length}`} className="max-h-[760px] self-start overflow-y-auto">
          {GROUPS.map((group) => (
            <div key={group} className="mb-3">
              <p className="mb-1 text-xs text-slate-500">{group}</p>
              <div className="grid grid-cols-4 gap-1.5">
                {TERRAINS.map((item, i) =>
                  item.group !== group ? null : (
                    <button key={item.id} title={item.name} aria-label={item.name} aria-pressed={i === terrain} onClick={() => setTerrain(i)}
                      className={`rounded-md border-2 p-0.5 ${i === terrain ? 'border-emerald-400' : 'border-transparent hover:border-slate-500'}`}>
                      <img src={thumbs[i]} alt="" className="aspect-square w-full rounded [image-rendering:pixelated]" />
                    </button>
                  ),
                )}
              </div>
            </div>
          ))}
        </Panel>

        <Panel title={`${t.name} · повтор 8 × 8 тайлов`} className="self-start">
          <canvas ref={preview} width={side} height={side} className="mx-auto w-full max-w-[640px] rounded-lg [image-rendering:pixelated]" />
          <label className="mt-3 flex items-center gap-2 text-sm text-slate-300">
            <input type="checkbox" checked={grid} onChange={(e) => setGrid(e.target.checked)} /> Показать границы тайлов
          </label>
        </Panel>

        <div className="min-w-0 space-y-4">
          <Panel title="Скачать текстуру 4 × 4 тайла">
            <div className="grid grid-cols-3 gap-2">
              {TILE_SIZES.map((s) => (
                <Button key={s} primary onClick={() => downloadTexture(s)}>{s} px</Button>
              ))}
            </div>
            <p className="mb-2 mt-3 text-xs text-slate-500">Или один тайл:</p>
            <div className="grid grid-cols-3 gap-2">
              {TILE_SIZES.map((s) => (
                <Button key={s} onClick={() => downloadTile(s)}>{s} × {s}</Button>
              ))}
            </div>
          </Panel>
          <Panel title="Всё сразу">
            <Button className="w-full" onClick={() => download(toCanvas(extrudeAtlas(set, extrude)), `tileset_${size}px.png`)}>
              Полный атлас {size} px
            </Button>
            <Button className="mt-2 w-full" onClick={() => download(toCanvas(buildAutotileSheet(size, seed, mood)), `autotile_${size}px.png`)}>
              Набор переходов {size} px
            </Button>
          </Panel>
          <Panel title={liquid ? 'Берег (пена)' : 'Переходы'}>
            <div className="grid grid-cols-4 gap-1">
              {Array.from({ length: 14 }, (_, i) => i + 1).map((m) => (
                <TileThumb key={m} art={art} id={liquid ? shoreId(terrain, m, 0) : landId(terrain, 0, m)} under={liquid ? fillId(terrain, 0) : undefined} />
              ))}
            </div>
          </Panel>
        </div>
      </div>

      <Panel title={`Объекты · ${PROPS.length} · нажмите, чтобы скачать PNG ${size} px`}>
        <div className="grid grid-cols-[repeat(auto-fill,minmax(96px,1fr))] gap-2">
          {PROPS.map((p, i) => (
            <button key={p.id} onClick={() => download(toCanvas(renderProp(p, size, seed, mood)), `${p.id}_${size}px.png`)}
              className="flex flex-col items-center justify-end gap-1 rounded-lg border border-slate-800 bg-slate-800/50 p-2 hover:border-emerald-400">
              <img src={propUrls[i]} alt="" className="h-24 w-full object-contain object-bottom [image-rendering:pixelated]" />
              <span className="text-center text-xs text-slate-300">{p.name}</span>
            </button>
          ))}
        </div>
      </Panel>
    </div>
  );
}

function TileThumb({ art, id, under }: { art: Art; id: number; under?: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const { size } = art.set;
  useEffect(() => {
    const ctx = ref.current!.getContext('2d')!;
    ctx.clearRect(0, 0, size, size);
    for (const tile of under === undefined ? [id] : [under, id]) {
      const from = tileRect(tile, size);
      ctx.drawImage(art.atlas, from.x, from.y, size, size, 0, 0, size, size);
    }
  }, [art, id, under, size]);
  return (
    <canvas ref={ref} width={size} height={size}
      className="aspect-square w-full rounded bg-[repeating-conic-gradient(#1e293b_0_25%,#334155_0_50%)] bg-[length:16px_16px] [image-rendering:pixelated]" />
  );
}
