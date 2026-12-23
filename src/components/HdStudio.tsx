import { useEffect, useState } from 'react';
import { canvasBlob, saveBlob } from '../lib/pixel/canvas';
import { TILE_SIZES } from '../lib/pixel/generator';
import { resizeFromUrl, resizeSeamless } from '../lib/resize';
import { PALETTES, analyzeSeam, extractPalette, generateGroundTexture, seamGrade, type PaletteId, type SeamReport } from '../lib/textureGenerator';
import { Button, Panel, type Notify } from './ui';

const LIBRARY = [
  { id: 'grass', name: 'Солнечная трава' },
  { id: 'dirt', name: 'Тёплая земля' },
  { id: 'sand', name: 'Пляжный песок' },
  { id: 'stone', name: 'Булыжная дорожка' },
];
const HD_SIZES = [256, 512, 1024, 2048];

export default function HdStudio({ notify }: { notify: Notify }) {
  const [mode, setMode] = useState<'library' | 'forge'>('library');
  const [libId, setLibId] = useState('grass');
  const [paletteId, setPaletteId] = useState<PaletteId>('grass');
  const [seed, setSeed] = useState(1337);
  const [density, setDensity] = useState(1);
  const [detail, setDetail] = useState(1);
  const [forgeUrl, setForgeUrl] = useState('');
  const [report, setReport] = useState<SeamReport | null>(null);
  const [swatches, setSwatches] = useState<string[]>([]);
  const palette = PALETTES.find((p) => p.id === paletteId)!;
  const src = mode === 'library' ? `${import.meta.env.BASE_URL}textures/${libId}.png` : forgeUrl;

  useEffect(() => {
    if (mode !== 'forge') return;
    const t = setTimeout(() => setForgeUrl(generateGroundTexture(512, palette, seed, density, detail).toDataURL()), 140);
    return () => clearTimeout(t);
  }, [mode, palette, seed, density, detail]);

  useEffect(() => {
    let stale = false;
    setReport(null);
    setSwatches([]);
    if (!src) return;
    analyzeSeam(src).then((r) => !stale && setReport(r)).catch(() => {});
    extractPalette(src).then((s) => !stale && setSwatches(s)).catch(() => {});
    return () => {
      stale = true;
    };
  }, [src]);

  const download = async (size: number) => {
    try {
      const small = size <= 64;
      const canvas =
        mode === 'library'
          ? await resizeFromUrl(src, size)
          : small
            ? resizeSeamless(generateGroundTexture(512, palette, seed, density, detail), size)
            : generateGroundTexture(size, palette, seed, density, detail);
      const name = `${mode === 'library' ? libId : paletteId}_hd_${size}x${size}.png`;
      saveBlob(await canvasBlob(canvas), name);
      notify(`Сохранено: ${name}`);
    } catch {
      notify('Не удалось сохранить файл');
    }
  };

  const slider = (label: string, value: number, max: number, set: (v: number) => void) => (
    <label className="block text-sm text-slate-300">
      {label}: {Math.round(value * 100)}%
      <input type="range" min={0.3} max={max} step={0.05} value={value} onChange={(e) => set(Number(e.target.value))} className="w-full" />
    </label>
  );

  return (
    <div className="grid gap-4 lg:grid-cols-[280px_minmax(0,1fr)_280px]">
      <Panel className="space-y-3 self-start">
        <div className="grid grid-cols-2 gap-2">
          <Button active={mode === 'library'} onClick={() => setMode('library')}>Картинки</Button>
          <Button active={mode === 'forge'} onClick={() => setMode('forge')}>Генератор</Button>
        </div>
        {mode === 'library' ? (
          <div className="grid gap-2">
            {LIBRARY.map((t) => (
              <Button key={t.id} active={libId === t.id} onClick={() => setLibId(t.id)}>{t.name}</Button>
            ))}
          </div>
        ) : (
          <>
            <div className="grid grid-cols-2 gap-2">
              {PALETTES.map((p) => (
                <Button key={p.id} active={paletteId === p.id} onClick={() => setPaletteId(p.id)}>{p.name}</Button>
              ))}
            </div>
            {slider('Плотность', density, 1.6, setDensity)}
            {slider('Детализация', detail, 2, setDetail)}
            <div className="flex gap-2">
              <input
                type="number"
                aria-label="Зерно"
                value={seed}
                onChange={(e) => setSeed(Number(e.target.value) || 1)}
                className="w-full min-w-0 rounded-lg border border-slate-700 bg-slate-950 px-3 text-sm"
              />
              <Button onClick={() => setSeed(Math.floor(Math.random() * 99999) + 1)}>Случайно</Button>
            </div>
          </>
        )}
      </Panel>

      <Panel title="Повтор 2 × 2" className="self-start">
        {src && (
          <div
            className="mx-auto aspect-square w-full max-w-xl rounded-lg"
            style={{ backgroundImage: `url(${src})`, backgroundSize: '50% 50%' }}
          />
        )}
      </Panel>

      <div className="space-y-4">
        <Panel title="Скачать PNG">
          <div className="grid grid-cols-3 gap-2">
            {TILE_SIZES.map((s) => (
              <Button key={s} primary onClick={() => download(s)}>{s} px</Button>
            ))}
          </div>
          <div className="mt-2 grid grid-cols-2 gap-2">
            {HD_SIZES.map((s) => (
              <Button key={s} onClick={() => download(s)}>{s} px</Button>
            ))}
          </div>
          <p className="mt-2 text-xs text-slate-500">
            Здесь 16–64 px — уменьшенная копия большой картинки, мелкие детали сливаются. Чёткие игровые тайлы — на вкладке «Тайлсет».
          </p>
        </Panel>
        <Panel title="Качество шва">
          <p className="text-2xl font-bold">{report ? `${report.score}/100` : '…'}</p>
          <p className="text-xs text-slate-500">
            {report && `${seamGrade(report.score)} · оригинал ${report.naturalWidth}×${report.naturalHeight}`}
          </p>
        </Panel>
        <Panel title="Палитра">
          <div className="flex flex-wrap gap-2">
            {swatches.map((hex) => (
              <button
                key={hex}
                onClick={() => navigator.clipboard?.writeText(hex).then(() => notify(`Скопировано ${hex}`), () => {})}
                className="flex items-center gap-1.5 rounded border border-slate-700 px-2 py-1 font-mono text-xs"
              >
                <span className="h-3 w-3 rounded-sm" style={{ background: hex }} />
                {hex}
              </button>
            ))}
          </div>
        </Panel>
      </div>
    </div>
  );
}
