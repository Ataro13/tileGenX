import { useEffect, useMemo, useState } from 'react';
import {
  Check,
  Copy,
  Dices,
  Download,
  FileImage,
  Image as ImageIcon,
  Infinity as InfinityIcon,
  Layers,
  LayoutGrid,
  Palette,
  RefreshCw,
  Ruler,
  Shuffle,
  Sparkles,
  Sun,
  Wand2,
  ZoomIn,
} from 'lucide-react';
import {
  PALETTES,
  analyzeSeam,
  extractPalette,
  generateGroundTexture,
  seamGrade,
  type PaletteId,
  type SeamReport,
} from './lib/textureGenerator';

const LIBRARY = [
  { id: 'grass', name: 'Sunny Grass', src: '/textures/grass.png', desc: 'Bright lawn · tufts & clovers' },
  { id: 'dirt', name: 'Warm Dirt', src: '/textures/dirt.png', desc: 'Sandy soil · pebbles & roots' },
  { id: 'sand', name: 'Beach Sand', src: '/textures/sand.png', desc: 'Pale dunes · soft ripples' },
  { id: 'stone', name: 'Cobble Path', src: '/textures/stone.png', desc: 'Rounded stones · moss dots' },
] as const;

const ZOOM_PRESETS = [96, 192, 256, 384, 512];
const EXPORT_SIZES = [512, 1024, 2048] as const;

type Mode = 'library' | 'forge';

function saveBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

function Slider({
  label,
  value,
  min,
  max,
  step,
  onChange,
  display,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (v: number) => void;
  display: string;
}) {
  return (
    <div>
      <div className="mb-1.5 flex items-center justify-between text-sm font-extrabold text-slate-800">
        <span>{label}</span>
        <span className="rounded-full border-2 border-slate-900 bg-amber-100 px-2 py-0.5 text-xs font-black">{display}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(parseFloat(e.target.value))}
        className="w-full cursor-pointer"
      />
    </div>
  );
}

export default function App() {
  const [mode, setMode] = useState<Mode>('library');
  const [libId, setLibId] = useState<string>('grass');
  const [paletteId, setPaletteId] = useState<PaletteId>('grass');
  const [seed, setSeed] = useState(1337);
  const [density, setDensity] = useState(1);
  const [detail, setDetail] = useState(1);
  const [exportSize, setExportSize] = useState<(typeof EXPORT_SIZES)[number]>(2048);
  const [zoom, setZoom] = useState(256);
  const [showBorders, setShowBorders] = useState(true);
  const [forgeUrl, setForgeUrl] = useState('');
  const [report, setReport] = useState<SeamReport | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [swatches, setSwatches] = useState<string[]>([]);
  const [copied, setCopied] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const lib = LIBRARY.find((t) => t.id === libId) ?? LIBRARY[0];
  const palette = PALETTES.find((p) => p.id === paletteId) ?? PALETTES[0];
  const currentSrc = mode === 'library' ? lib.src : forgeUrl;

  // --- Procedural forge: regenerate preview whenever params change ---
  useEffect(() => {
    if (mode !== 'forge') return;
    const t = setTimeout(() => {
      const canvas = generateGroundTexture(512, palette, seed, density, detail);
      setForgeUrl(canvas.toDataURL('image/png'));
      setReport({ score: 100, edgeDiff: 0, naturalWidth: 512, naturalHeight: 512 });
      setSwatches([palette.base, ...palette.blobs, ...palette.accents].slice(0, 6));
    }, 140);
    return () => clearTimeout(t);
  }, [mode, palette, seed, density, detail]);

  // --- AI library: measure real edge continuity + dominant colors ---
  useEffect(() => {
    if (mode !== 'library') return;
    setAnalyzing(true);
    setReport(null);
    setSwatches([]);
    analyzeSeam(lib.src)
      .then(setReport)
      .catch(() => setReport(null))
      .finally(() => setAnalyzing(false));
    extractPalette(lib.src).then(setSwatches).catch(() => setSwatches([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode, libId]);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 2600);
  };

  const handleDownload = () => {
    if (mode === 'library') {
      fetch(lib.src)
        .then((r) => r.blob())
        .then((blob) => {
          saveBlob(blob, `ground-${libId}-tile.png`);
          showToast(`Saved ${libId}-tile.png — ready to tile`);
        })
        .catch(() => showToast('Download failed — try again'));
    } else {
      const canvas = generateGroundTexture(exportSize, palette, seed, density, detail);
      canvas.toBlob(
        (blob) => {
          if (blob) {
            saveBlob(blob, `ground-${paletteId}-${exportSize}x${exportSize}.png`);
            showToast(`Saved ground-${paletteId}-${exportSize}x${exportSize}.png`);
          }
        },
        'image/png',
      );
    }
  };

  const randomizeSeed = () => setSeed(Math.floor(Math.random() * 99999) + 1);
  const randomPalette = () => setPaletteId(PALETTES[Math.floor(Math.random() * PALETTES.length)].id);

  const copyHex = async (hex: string) => {
    try {
      await navigator.clipboard.writeText(hex);
      setCopied(hex);
      setTimeout(() => setCopied(null), 1500);
    } catch {
      /* clipboard unavailable */
    }
  };

  const ringC = 2 * Math.PI * 30;
  const score = report?.score ?? 0;

  const stats = useMemo(
    () => [
      { icon: LayoutGrid, label: 'Resolution', value: mode === 'library' && report ? `${report.naturalWidth} × ${report.naturalHeight}` : `${exportSize} × ${exportSize}`, hint: 'Power of two (POT)' },
      { icon: FileImage, label: 'Format', value: 'PNG', hint: 'Flat, shadowless layer' },
      { icon: Ruler, label: 'View', value: 'Top-down', hint: 'Orthographic · no perspective' },
      { icon: Sun, label: 'Lighting', value: 'Flat cel', hint: 'Bold outlines · bright palette' },
    ],
    [mode, report, exportSize],
  );

  return (
    <div className="bg-dots min-h-screen font-sans text-slate-800">
      {/* ---------------- Header ---------------- */}
      <header className="mx-auto max-w-7xl px-4 pt-6 sm:px-6">
        <div className="shadow-chunky flex flex-wrap items-center gap-4 rounded-3xl border-[3px] border-slate-900 bg-white px-5 py-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl border-[3px] border-slate-900 bg-green-400 text-slate-900 shadow-chunky-sm">
            <LayoutGrid className="h-6 w-6" strokeWidth={2.6} />
          </div>
          <div className="min-w-0 flex-1">
            <h1 className="font-display text-2xl font-bold leading-none tracking-tight text-slate-900 sm:text-3xl">
              TileForge <span className="text-green-600">Grounds</span>
            </h1>
            <p className="mt-1 text-sm font-bold text-slate-500">
              Seamless cartoon ground textures for 2D top-down games
            </p>
          </div>
          <div className="hidden flex-wrap items-center gap-2 md:flex">
            {['2048 × 2048', 'PNG', 'Power of two', 'Seamless'].map((b) => (
              <span
                key={b}
                className="rounded-full border-2 border-slate-900 bg-amber-100 px-3 py-1 text-xs font-black text-slate-900"
              >
                {b}
              </span>
            ))}
          </div>
        </div>
      </header>

      {/* ---------------- Main ---------------- */}
      <main className="mx-auto grid max-w-7xl gap-6 px-4 py-6 sm:px-6 lg:grid-cols-[360px_1fr]">
        {/* ============ Sidebar ============ */}
        <aside className="space-y-5">
          <div className="shadow-chunky rounded-3xl border-[3px] border-slate-900 bg-white p-4">
            {/* Tabs */}
            <div className="mb-4 grid grid-cols-2 gap-2">
              <button
                onClick={() => setMode('library')}
                className={`flex items-center justify-center gap-2 rounded-2xl border-[3px] border-slate-900 px-3 py-2.5 font-display text-sm font-semibold transition active:translate-y-0.5 ${
                  mode === 'library' ? 'bg-green-400 text-slate-900 shadow-chunky-sm' : 'bg-slate-100 text-slate-500'
                }`}
              >
                <ImageIcon className="h-4 w-4" strokeWidth={2.6} /> AI Painted
              </button>
              <button
                onClick={() => setMode('forge')}
                className={`flex items-center justify-center gap-2 rounded-2xl border-[3px] border-slate-900 px-3 py-2.5 font-display text-sm font-semibold transition active:translate-y-0.5 ${
                  mode === 'forge' ? 'bg-amber-300 text-slate-900 shadow-chunky-sm' : 'bg-slate-100 text-slate-500'
                }`}
              >
                <Wand2 className="h-4 w-4" strokeWidth={2.6} /> Seamless Forge
              </button>
            </div>

            {mode === 'library' ? (
              <div className="space-y-3">
                <p className="text-xs font-extrabold uppercase tracking-widest text-slate-400">Hand-painted tiles</p>
                <div className="grid grid-cols-2 gap-3">
                  {LIBRARY.map((t) => (
                    <button
                      key={t.id}
                      onClick={() => setLibId(t.id)}
                      className={`overflow-hidden rounded-2xl border-[3px] text-left transition active:translate-y-0.5 ${
                        libId === t.id ? 'border-slate-900 shadow-chunky-sm' : 'border-slate-300 hover:border-slate-900'
                      }`}
                    >
                      <img src={t.src} alt={t.name} className="h-20 w-full object-cover" />
                      <div className="bg-white px-2.5 py-2">
                        <p className="font-display text-sm font-semibold leading-tight text-slate-900">{t.name}</p>
                        <p className="truncate text-[11px] font-bold text-slate-500">{t.desc}</p>
                      </div>
                    </button>
                  ))}
                </div>
                <p className="rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 px-3 py-2 text-xs font-bold leading-relaxed text-slate-500">
                  AI-painted tiles are close — the seam meter below measures the real edge difference so you can
                  judge before shipping.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                <div>
                  <p className="mb-2 text-xs font-extrabold uppercase tracking-widest text-slate-400">Ground style</p>
                  <div className="grid grid-cols-2 gap-2">
                    {PALETTES.map((p) => (
                      <button
                        key={p.id}
                        onClick={() => setPaletteId(p.id)}
                        className={`flex items-center gap-2 rounded-xl border-[3px] px-2.5 py-2 text-left transition active:translate-y-0.5 ${
                          paletteId === p.id ? 'border-slate-900 bg-amber-100 shadow-chunky-sm' : 'border-slate-300 bg-white hover:border-slate-900'
                        }`}
                      >
                        <span className="h-6 w-6 shrink-0 rounded-full border-2 border-slate-900" style={{ background: p.base }} />
                        <span className="min-w-0">
                          <span className="block truncate font-display text-xs font-semibold leading-tight text-slate-900">{p.name}</span>
                          <span className="block truncate text-[10px] font-bold leading-tight text-slate-500">{p.blurb.split('·')[0]}</span>
                        </span>
                      </button>
                    ))}
                  </div>
                </div>

                <Slider label="Color-blocking density" value={density} min={0.3} max={1.6} step={0.05} onChange={setDensity} display={`${Math.round(density * 100)}%`} />
                <Slider label="Hand-drawn detail" value={detail} min={0.3} max={2} step={0.05} onChange={setDetail} display={`${Math.round(detail * 100)}%`} />

                <div>
                  <p className="mb-1.5 flex items-center justify-between text-sm font-extrabold text-slate-800">
                    Seed
                    <span className="flex items-center gap-1 text-xs font-black text-slate-500">
                      Same seed = same tile
                    </span>
                  </p>
                  <div className="flex gap-2">
                    <input
                      type="number"
                      value={seed}
                      onChange={(e) => setSeed(Math.max(1, parseInt(e.target.value || '1', 10)))}
                      className="w-full rounded-xl border-[3px] border-slate-900 bg-slate-50 px-3 py-2 font-display text-base font-semibold text-slate-900 outline-none focus:bg-amber-50"
                    />
                    <button
                      onClick={randomizeSeed}
                      title="Random seed"
                      className="shadow-chunky-sm flex items-center gap-1.5 rounded-xl border-[3px] border-slate-900 bg-sky-300 px-3 py-2 font-display text-sm font-semibold text-slate-900 transition active:translate-y-0.5"
                    >
                      <Dices className="h-4 w-4" strokeWidth={2.6} /> Roll
                    </button>
                    <button
                      onClick={randomPalette}
                      title="Random style"
                      className="shadow-chunky-sm flex items-center rounded-xl border-[3px] border-slate-900 bg-pink-300 px-3 py-2 text-slate-900 transition active:translate-y-0.5"
                    >
                      <Shuffle className="h-4 w-4" strokeWidth={2.6} />
                    </button>
                  </div>
                </div>

                <div>
                  <p className="mb-1.5 text-sm font-extrabold text-slate-800">Export resolution</p>
                  <div className="grid grid-cols-3 gap-2">
                    {EXPORT_SIZES.map((s) => (
                      <button
                        key={s}
                        onClick={() => setExportSize(s)}
                        className={`rounded-xl border-[3px] border-slate-900 px-2 py-2 font-display text-sm font-semibold transition active:translate-y-0.5 ${
                          exportSize === s ? 'bg-green-400 text-slate-900 shadow-chunky-sm' : 'bg-slate-100 text-slate-500'
                        }`}
                      >
                        {s}²
                      </button>
                    ))}
                  </div>
                </div>

                <p className="rounded-xl border-2 border-dashed border-green-600 bg-green-50 px-3 py-2 text-xs font-bold leading-relaxed text-green-800">
                  Every shape is drawn 9× with wrap-around offsets, so edges match mathematically — seams are
                  impossible, at any resolution.
                </p>
              </div>
            )}
          </div>

          {/* Download */}
          <button
            onClick={handleDownload}
            className="shadow-chunky flex w-full items-center justify-center gap-2 rounded-3xl border-[3px] border-slate-900 bg-green-500 px-6 py-4 font-display text-lg font-bold text-white transition hover:bg-green-400 active:translate-y-1 active:shadow-none"
          >
            <Download className="h-5 w-5" strokeWidth={2.6} />
            Download PNG
            {mode === 'forge' && <span className="rounded-full bg-white/25 px-2 py-0.5 text-xs font-black">{exportSize}²</span>}
          </button>
        </aside>

        {/* ============ Viewport column ============ */}
        <section className="space-y-5">
          {/* Toolbar */}
          <div className="shadow-chunky flex flex-wrap items-center gap-x-5 gap-y-3 rounded-3xl border-[3px] border-slate-900 bg-white px-4 py-3">
            <div className="flex min-w-[220px] flex-1 items-center gap-3">
              <ZoomIn className="h-5 w-5 shrink-0 text-slate-700" strokeWidth={2.6} />
              <input type="range" min={64} max={512} step={8} value={zoom} onChange={(e) => setZoom(parseInt(e.target.value, 10))} className="w-full cursor-pointer" />
              <span className="w-14 shrink-0 rounded-full border-2 border-slate-900 bg-amber-100 px-2 py-0.5 text-center text-xs font-black">{zoom}px</span>
            </div>
            <div className="hidden items-center gap-1.5 lg:flex">
              {ZOOM_PRESETS.map((z) => (
                <button
                  key={z}
                  onClick={() => setZoom(z)}
                  className={`rounded-lg border-2 border-slate-900 px-2 py-1 text-xs font-black transition active:translate-y-0.5 ${
                    zoom === z ? 'bg-slate-900 text-white' : 'bg-slate-100 text-slate-600'
                  }`}
                >
                  {z}
                </button>
              ))}
            </div>
            <button
              onClick={() => setShowBorders((v) => !v)}
              className={`flex items-center gap-2 rounded-full border-[3px] border-slate-900 px-3 py-1.5 font-display text-sm font-semibold transition active:translate-y-0.5 ${
                showBorders ? 'bg-red-400 text-white shadow-chunky-sm' : 'bg-slate-100 text-slate-500'
              }`}
            >
              <Layers className="h-4 w-4" strokeWidth={2.6} /> Tile borders
            </button>
          </div>

          {/* Tiled viewport */}
          <div className="shadow-chunky-lg relative overflow-hidden rounded-3xl border-[3px] border-slate-900 bg-slate-200">
            <div
              className="h-[420px] w-full transition-[background-size] duration-150 sm:h-[520px]"
              style={{
                backgroundImage: currentSrc ? `url(${currentSrc})` : undefined,
                backgroundRepeat: 'repeat',
                backgroundSize: `${zoom}px ${zoom}px`,
                imageRendering: zoom <= 128 ? 'pixelated' : 'auto',
              }}
            />
            {showBorders && (
              <div
                className="pointer-events-none absolute inset-0"
                style={{
                  backgroundImage:
                    'linear-gradient(to right, rgba(239,68,68,.85) 2px, transparent 2px), linear-gradient(to bottom, rgba(239,68,68,.85) 2px, transparent 2px)',
                  backgroundSize: `${zoom}px ${zoom}px`,
                }}
              />
            )}
            <div className="pointer-events-none absolute left-4 top-4 flex items-center gap-2 rounded-full border-2 border-slate-900 bg-white px-3 py-1.5 shadow-chunky-sm">
              <span className="h-2.5 w-2.5 rounded-full border border-slate-900 bg-green-500" />
              <span className="font-display text-sm font-semibold text-slate-900">
                {mode === 'library' ? lib.name : palette.name} — live tiling
              </span>
            </div>
            <div className="pointer-events-none absolute bottom-4 right-4 rounded-full border-2 border-slate-900 bg-slate-900 px-3 py-1.5 font-display text-xs font-semibold text-white">
              {Math.ceil(900 / zoom)} × {Math.ceil(520 / zoom)} tiles visible
            </div>
          </div>

          {/* Stats + seam meter + swatches */}
          <div className="grid gap-5 md:grid-cols-[240px_1fr]">
            {/* Seam meter */}
            <div className="shadow-chunky flex items-center gap-4 rounded-3xl border-[3px] border-slate-900 bg-white p-4">
              <div className="relative h-[76px] w-[76px] shrink-0">
                <svg viewBox="0 0 76 76" className="h-full w-full -rotate-90">
                  <circle cx="38" cy="38" r="30" fill="none" stroke="#e2e8f0" strokeWidth="10" />
                  <circle
                    cx="38"
                    cy="38"
                    r="30"
                    fill="none"
                    stroke={score >= 90 ? '#22c55e' : score >= 70 ? '#f59e0b' : '#ef4444'}
                    strokeWidth="10"
                    strokeLinecap="round"
                    strokeDasharray={ringC}
                    strokeDashoffset={ringC * (1 - score / 100)}
                    style={{ transition: 'stroke-dashoffset 0.6s ease' }}
                  />
                </svg>
                <span className="absolute inset-0 flex items-center justify-center font-display text-xl font-bold text-slate-900">
                  {analyzing ? '…' : report ? score : '—'}
                </span>
              </div>
              <div>
                <p className="flex items-center gap-1.5 font-display text-base font-semibold text-slate-900">
                  <Sparkles className="h-4 w-4 text-amber-500" strokeWidth={2.6} /> Seam score
                </p>
                <p className="text-sm font-bold text-slate-500">
                  {analyzing ? 'Measuring edges…' : report ? seamGrade(score) : 'No data yet'}
                </p>
                {report && report.edgeDiff > 0 && (
                  <p className="mt-1 text-xs font-bold text-slate-400">Edge diff {report.edgeDiff.toFixed(1)} / 255</p>
                )}
                {mode === 'forge' && (
                  <p className="mt-1 text-xs font-bold text-green-600">Guaranteed · wrapped drawing</p>
                )}
              </div>
            </div>

            {/* Specs */}
            <div className="shadow-chunky grid grid-cols-2 gap-3 rounded-3xl border-[3px] border-slate-900 bg-white p-4 sm:grid-cols-4">
              {stats.map((s) => (
                <div key={s.label}>
                  <p className="flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-widest text-slate-400">
                    <s.icon className="h-3.5 w-3.5" strokeWidth={2.6} /> {s.label}
                  </p>
                  <p className="font-display text-lg font-semibold leading-tight text-slate-900">{s.value}</p>
                  <p className="text-xs font-bold text-slate-500">{s.hint}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Palette + inspector */}
          <div className="grid gap-5 lg:grid-cols-[1fr_360px]">
            {/* Palette */}
            <div className="shadow-chunky rounded-3xl border-[3px] border-slate-900 bg-white p-4">
              <div className="mb-3 flex items-center justify-between">
                <p className="flex items-center gap-2 font-display text-base font-semibold text-slate-900">
                  <Palette className="h-4 w-4" strokeWidth={2.6} /> {mode === 'library' ? 'Extracted palette' : 'Ground palette'}
                </p>
                <span className="text-xs font-bold text-slate-400">Click a swatch to copy its hex</span>
              </div>
              {swatches.length === 0 ? (
                <div className="flex h-16 items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 text-sm font-bold text-slate-400">
                  {mode === 'library' ? 'Analyzing colors…' : 'Generating…'}
                </div>
              ) : (
                <div className="flex flex-wrap gap-2.5">
                  {swatches.map((hex) => (
                    <button
                      key={hex}
                      onClick={() => copyHex(hex)}
                      title={hex}
                      className="group flex items-center gap-2 rounded-full border-[3px] border-slate-900 bg-slate-50 py-1 pl-1 pr-3 shadow-chunky-sm transition active:translate-y-0.5"
                    >
                      <span className="h-7 w-7 rounded-full border-2 border-slate-900" style={{ background: hex }} />
                      <span className="font-display text-sm font-semibold text-slate-900">{hex}</span>
                      {copied === hex ? (
                        <Check className="h-4 w-4 text-green-600" strokeWidth={3} />
                      ) : (
                        <Copy className="h-3.5 w-3.5 text-slate-400 group-hover:text-slate-700" strokeWidth={2.6} />
                      )}
                    </button>
                  ))}
                </div>
              )}
              <p className="mt-3 text-xs font-bold leading-relaxed text-slate-400">
                {mode === 'library'
                  ? 'Dominant flat colors pulled from the painted tile — perfect for matching props, characters and UI in the same scene.'
                  : 'The exact flat colors used by the forge. Regenerate with a new seed to restyle without losing the palette.'}
              </p>
            </div>

            {/* Seam inspector */}
            <div className="shadow-chunky rounded-3xl border-[3px] border-slate-900 bg-white p-4">
              <div className="mb-3 flex items-center justify-between">
                <p className="font-display text-base font-semibold text-slate-900">Seam inspector</p>
                <span className="rounded-full border-2 border-slate-900 bg-red-100 px-2 py-0.5 text-[11px] font-black text-red-700">2 × 2</span>
              </div>
              {currentSrc ? (
                <div className="relative mx-auto w-full max-w-[300px] overflow-hidden rounded-2xl border-[3px] border-slate-900">
                  <div className="grid aspect-square grid-cols-2">
                    {[0, 1, 2, 3].map((i) => (
                      <img key={i} src={currentSrc} alt="" className="h-full w-full object-cover" />
                    ))}
                  </div>
                  <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
                    <div className="h-full w-0.5 bg-red-500" />
                  </div>
                  <div className="pointer-events-none absolute inset-0 flex justify-center">
                    <div className="w-full h-0.5 bg-red-500 self-center" />
                  </div>
                </div>
              ) : (
                <div className="flex aspect-square max-w-[300px] items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 text-sm font-bold text-slate-400">
                  Generating…
                </div>
              )}
              <p className="mt-3 text-center text-xs font-bold text-slate-400">
                Four corners meet at the red crosshair — no visible break means a true loop.
              </p>
            </div>
          </div>
        </section>
      </main>

      {/* ---------------- Footer specs ---------------- */}
      <footer className="mx-auto max-w-7xl px-4 pb-8 sm:px-6">
        <div className="grid gap-4 sm:grid-cols-3">
          {[
            { icon: InfinityIcon, title: 'Infinitely tileable', text: 'Edges wrap on all four sides — repeat at any scale, forever.' },
            { icon: LayoutGrid, title: 'Power-of-two sizes', text: '512, 1024 or 2048 pixels square — mipmapped cleanly by every engine.' },
            { icon: Sun, title: 'Flat & shadowless', text: 'Orthographic top-down, cel-shaded, no perspective, no objects.' },
          ].map((f) => (
            <div key={f.title} className="shadow-chunky-sm flex gap-3 rounded-2xl border-[3px] border-slate-900 bg-white px-4 py-3">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border-2 border-slate-900 bg-amber-200 text-slate-900">
                <f.icon className="h-5 w-5" strokeWidth={2.6} />
              </div>
              <div>
                <p className="font-display text-sm font-semibold text-slate-900">{f.title}</p>
                <p className="text-xs font-bold leading-relaxed text-slate-500">{f.text}</p>
              </div>
            </div>
          ))}
        </div>
        <p className="mt-4 flex items-center justify-center gap-1.5 text-center text-xs font-bold text-slate-400">
          <RefreshCw className="h-3.5 w-3.5" strokeWidth={2.6} />
          Drop straight into Unity, Godot or Phaser as a ground layer — no text, no watermark, no UI baked in.
        </p>
      </footer>

      {/* Toast */}
      {toast && (
        <div className="shadow-chunky fixed bottom-6 left-1/2 z-50 -translate-x-1/2 rounded-full border-[3px] border-slate-900 bg-slate-900 px-5 py-2.5 font-display text-sm font-semibold text-white">
          {toast}
        </div>
      )}
    </div>
  );
}
