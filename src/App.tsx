import { useMemo, useRef, useState } from 'react';
import { Download, LayoutGrid } from 'lucide-react';
import HdStudio from './components/HdStudio';
import MapEditor, { MAP_H, MAP_W } from './components/MapEditor';
import TilesetPanel from './components/TilesetPanel';
import { Button } from './components/ui';
import { saveBlob } from './lib/pixel/canvas';
import { TILE_SIZES, type TileSize } from './lib/pixel/generator';
import { buildPack } from './lib/pixel/pack';
import { buildTileset, randomMap } from './lib/pixel/tileset';

const TABS = [
  { id: 'tiles', name: 'Тайлсет' },
  { id: 'map', name: 'Редактор карты' },
  { id: 'hd', name: 'HD-текстуры' },
] as const;

export default function App() {
  const [tab, setTab] = useState<(typeof TABS)[number]['id']>('tiles');
  const [size, setSize] = useState<TileSize>(32);
  const [seed, setSeed] = useState(1337);
  const [extrude, setExtrude] = useState(1);
  const [packSizes, setPackSizes] = useState<TileSize[]>([...TILE_SIZES]);
  const [map, setMap] = useState(() => randomMap(MAP_W, MAP_H, 5));
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState('');
  const toastTimer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const set = useMemo(() => buildTileset(size, seed), [size, seed]);

  const notify = (message: string) => {
    clearTimeout(toastTimer.current);
    setToast(message);
    toastTimer.current = setTimeout(() => setToast(''), 3500);
  };

  const downloadPack = async () => {
    setBusy(true);
    try {
      saveBlob(await buildPack(packSizes, seed, extrude, map), 'tileforge_pack.zip');
      notify('Пакет для движка сохранён');
    } catch (error) {
      console.error(error);
      notify('Не удалось собрать пакет');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl p-4">
      <header className="mb-4 flex flex-wrap items-center gap-3">
        <LayoutGrid className="h-7 w-7 text-emerald-400" />
        <div className="mr-auto">
          <h1 className="text-xl font-bold">TileForge</h1>
          <p className="text-sm text-slate-400">Тайлы, карты и стартовый пакет для 2D-движка</p>
        </div>
        <nav className="flex flex-wrap gap-2">
          {TABS.map((t) => (
            <Button key={t.id} active={tab === t.id} onClick={() => setTab(t.id)}>{t.name}</Button>
          ))}
        </nav>
      </header>

      {tab !== 'hd' && (
        <div className="mb-4 flex flex-wrap items-center gap-x-6 gap-y-3 rounded-xl border border-slate-800 bg-slate-900 p-3 text-sm">
          <div className="flex items-center gap-2">
            <span className="text-slate-400">Размер тайла</span>
            {TILE_SIZES.map((s) => (
              <Button key={s} active={size === s} onClick={() => setSize(s)}>{s}</Button>
            ))}
          </div>
          <div className="flex items-center gap-2">
            <label className="flex items-center gap-2 text-slate-400">
              Зерно
              <input
                type="number"
                value={seed}
                onChange={(e) => setSeed(Number(e.target.value) || 1)}
                className="w-24 rounded-lg border border-slate-700 bg-slate-950 px-2 py-1.5 text-slate-100"
              />
            </label>
            <Button onClick={() => setSeed(Math.floor(Math.random() * 99999) + 1)}>Новый стиль</Button>
          </div>
          <label className="flex items-center gap-2 text-slate-400" title="Повторяет крайние пиксели, чтобы в игре не появлялись щели">
            Отступ (extrude)
            <select
              value={extrude}
              onChange={(e) => setExtrude(Number(e.target.value))}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1.5 text-slate-100"
            >
              {[0, 1, 2].map((n) => (
                <option key={n} value={n}>{n} px</option>
              ))}
            </select>
          </label>
          <div className="flex flex-wrap items-center gap-2 lg:ml-auto">
            <span className="text-slate-400">В пакете:</span>
            {TILE_SIZES.map((s) => (
              <label key={s} className="flex items-center gap-1">
                <input
                  type="checkbox"
                  checked={packSizes.includes(s)}
                  onChange={(e) => setPackSizes(TILE_SIZES.filter((x) => (x === s ? e.target.checked : packSizes.includes(x))))}
                />
                {s}
              </label>
            ))}
            <Button primary disabled={busy || packSizes.length === 0} onClick={downloadPack} className="flex items-center gap-2">
              <Download className="h-4 w-4" /> {busy ? 'Собираю…' : 'Скачать пакет ZIP'}
            </Button>
          </div>
        </div>
      )}

      {tab === 'tiles' && <TilesetPanel set={set} extrude={extrude} notify={notify} />}
      {tab === 'map' && <MapEditor set={set} extrude={extrude} map={map} onChange={setMap} notify={notify} />}
      {tab === 'hd' && <HdStudio notify={notify} />}

      {toast && (
        <div role="status" className="fixed bottom-4 left-1/2 z-10 -translate-x-1/2 rounded-lg bg-slate-100 px-4 py-2 text-sm font-medium text-slate-900 shadow-xl">
          {toast}
        </div>
      )}
    </div>
  );
}
