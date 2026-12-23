import { useEffect, useMemo, useRef, useState } from 'react';
import { canvasBlob, saveBlob, tileCanvases, toCanvas } from '../lib/pixel/canvas';
import { TILE_SIZES, VARIANT_COUNT, renderTile, type TileSize } from '../lib/pixel/generator';
import { TERRAINS, type TerrainId } from '../lib/pixel/terrains';
import { buildAtlas, overlayId, variantId, type Tileset } from '../lib/pixel/tileset';
import { Button, Panel, type Notify } from './ui';

const PREVIEW = 384;

export default function TilesetPanel({
  set,
  extrude,
  notify,
}: {
  set: Tileset;
  extrude: number;
  notify: Notify;
}) {
  const [terrain, setTerrain] = useState<TerrainId>('grass');
  const [grid, setGrid] = useState(false);
  const preview = useRef<HTMLCanvasElement>(null);
  const ti = TERRAINS.findIndex((t) => t.id === terrain);
  const tiles = useMemo(() => tileCanvases(set), [set]);
  const urls = useMemo(() => tiles.map((c) => c?.toDataURL() ?? ''), [tiles]);
  const { size } = set;

  useEffect(() => {
    const ctx = preview.current!.getContext('2d')!;
    ctx.imageSmoothingEnabled = false;
    const scale = Math.max(1, Math.floor(PREVIEW / (size * 6)));
    const step = size * scale;
    let frame = 0;
    const draw = () => {
      for (let y = 0; y * step < PREVIEW; y++) {
        for (let x = 0; x * step < PREVIEW; x++) {
          const v = terrain === 'water' ? frame % VARIANT_COUNT : (x * 7 + y * 13) % 11 < VARIANT_COUNT ? (x * 7 + y * 13) % 11 : 0;
          ctx.drawImage(tiles[variantId(ti, v)]!, x * step, y * step, step, step);
          if (grid) {
            ctx.strokeStyle = 'rgba(255,255,255,0.45)';
            ctx.strokeRect(x * step + 0.5, y * step + 0.5, step, step);
          }
        }
      }
    };
    draw();
    if (terrain !== 'water') return;
    const timer = setInterval(() => {
      frame++;
      draw();
    }, 220);
    return () => clearInterval(timer);
  }, [tiles, terrain, ti, size, grid]);

  const download = async (canvas: HTMLCanvasElement, name: string) => {
    try {
      saveBlob(await canvasBlob(canvas), name);
      notify(`Сохранено: ${name}`);
    } catch {
      notify('Не удалось создать PNG');
    }
  };
  const downloadTile = (s: TileSize) =>
    download(toCanvas(renderTile(TERRAINS[ti], s, set.seed)), `${terrain}_${s}x${s}.png`);

  return (
    <div className="grid gap-4 lg:grid-cols-[220px_minmax(0,1fr)_minmax(0,1fr)]">
      <Panel title="Местность" className="self-start">
        <div className="grid grid-cols-2 gap-2 lg:grid-cols-1">
          {TERRAINS.map((t, i) => (
            <Button key={t.id} active={t.id === terrain} onClick={() => setTerrain(t.id)} className="flex items-center gap-3 text-left">
              <img src={urls[variantId(i, 0)]} alt="" className="h-8 w-8 rounded [image-rendering:pixelated]" />
              {t.name}
            </Button>
          ))}
        </div>
      </Panel>

      <Panel title="Проверка бесшовности" className="self-start">
        <canvas ref={preview} width={PREVIEW} height={PREVIEW} className="mx-auto w-full max-w-96 rounded-lg [image-rendering:pixelated]" />
        <label className="mt-3 flex items-center gap-2 text-sm text-slate-300">
          <input type="checkbox" checked={grid} onChange={(e) => setGrid(e.target.checked)} /> Показать границы тайлов
        </label>
      </Panel>

      <div className="min-w-0 space-y-4">
        <Panel title="Скачать тайл PNG">
          <div className="grid grid-cols-3 gap-2">
            {TILE_SIZES.map((s) => (
              <Button key={s} primary onClick={() => downloadTile(s)}>
                {s} × {s}
              </Button>
            ))}
          </div>
          <Button className="mt-2 w-full" onClick={() => download(toCanvas(buildAtlas(set, extrude)), `tileset_${size}px.png`)}>
            Весь атлас {size} px (все местности)
          </Button>
        </Panel>

        <Panel title={terrain === 'water' ? 'Кадры анимации' : 'Варианты'}>
          <div className="flex gap-2">
            {Array.from({ length: VARIANT_COUNT }, (_, v) => (
              <button key={v} title="Скачать" onClick={() => download(tiles[variantId(ti, v)]!, `${terrain}_${size}_${v}.png`)}>
                <img src={urls[variantId(ti, v)]} alt={`Вариант ${v + 1}`} className="h-16 w-16 rounded-md [image-rendering:pixelated]" />
              </button>
            ))}
          </div>
        </Panel>

        <Panel title="Переходы (автотайлинг, 16 масок)">
          <div className="grid w-fit grid-cols-4 gap-1">
            {Array.from({ length: 16 }, (_, m) => (
              <button
                key={m}
                title={`Маска ${m}: скачать`}
                onClick={() => download(tiles[overlayId(ti, m)]!, `${terrain}_${size}_mask${m}.png`)}
                className="rounded bg-[repeating-conic-gradient(#1e293b_0_25%,#334155_0_50%)] bg-[length:16px_16px]"
              >
                <img src={urls[overlayId(ti, m)]} alt={`Маска ${m}`} className="h-12 w-12 [image-rendering:pixelated]" />
              </button>
            ))}
          </div>
        </Panel>
      </div>
    </div>
  );
}
