#!/usr/bin/env python3
"""Turn the AI-generated tileset sheets (../source/ai_tilesets/) into seamless
32 px textures that tools/build_tiles.py paints the 47-tile blobs from.

The generator paints every tile out of a padded neighbourhood, so a texture
that wraps at 32 px meets its neighbours perfectly — that is what the raw AI
sheets cannot do (their edges and corners are incomplete). Running this again
is safe: it only reads the sheets and rewrites textures/.

    python3 tools/build_ai_textures.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

SRC = Path(__file__).resolve().parent.parent / "source" / "ai_tilesets"
OUT = SRC / "textures"
T = 32


def segments(proj, min_gap=4):
    """Runs of True separated by False gaps of at least min_gap px."""
    out, start = [], None
    gap = 0
    for i, v in enumerate(proj):
        if v:
            if start is None:
                start = i
            gap = 0
            last = i
        elif start is not None:
            gap += 1
            if gap >= min_gap:
                out.append((start, last + 1))
                start = None
    if start is not None:
        out.append((start, last + 1))
    return out


def grid(sheet, thr=38, min_gap=4):
    """Tile cells (row-major) of a sheet, found from the dark gaps between tiles."""
    a = np.asarray(Image.open(SRC / sheet).convert("RGB")).astype(int)
    fg = a.max(axis=2) > thr
    cols = [s for s in segments(fg.any(axis=0), min_gap) if s[1] - s[0] >= 12]
    rows = [s for s in segments(fg.any(axis=1), min_gap) if s[1] - s[0] >= 12]
    cells = [(x0, y0, x1, y1) for (y0, y1) in rows for (x0, x1) in cols]
    print(sheet, "cols", len(cols), "rows", len(rows),
          "cell w", sorted({x1 - x0 for x0, x1 in cols}), "cell h", sorted({y1 - y0 for y0, y1 in rows}))
    return Image.open(SRC / sheet).convert("RGB"), cells, len(cols)


def cell(cells, cols, r, c):
    x0, y0, x1, y1 = cells[r * cols + c]
    return x0, y0, x1, y1


def crop(im, box, inner=0.0):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    mx, my = int(w * inner / 2), int(h * inner / 2)
    return im.crop((x0 + mx, y0 + my, x1 - mx, y1 - my))


def make_tileable(a, bx=6, by=6):
    """Blend the left/top edges toward the wrapped opposite edge, fading over a
    few pixels, so the picture continues smoothly when tiled (a is HxWxC float)."""
    h, w = a.shape[:2]
    out = a.copy()
    src = a.copy()
    for i in range(min(bx, w)):
        t = 0.5 * (bx - i) / bx
        out[:, i] = (1 - t) * src[:, i] + t * src[:, w - 1 - i]
    src = out.copy()
    for i in range(min(by, h)):
        t = 0.5 * (by - i) / by
        out[i, :] = (1 - t) * src[i, :] + t * src[h - 1 - i, :]
    return out


# Palette ramps sampled from the level background (objects/sky.png: twilight indigo
# sky, periwinkle clouds with mint edges; mountains.png; lumi_house.png cream and
# greens). Textures are graded toward these so the tiles sit in the same world:
# cartoon saturation up, colour mapped part-way onto the ramp by luminance.
def _ramp(*hexes):
    return np.array([tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in hexes], float)


EARTH_RAMP = _ramp("3a2a48", "5c4262", "7d5a74", "a37f8c", "c8a894", "ecd2b8")
GRASS_RAMP = _ramp("0a4423", "12702f", "24963f", "4cb84f", "8ad45f", "dcf2a8")
CAVE_RAMP = _ramp("161e36", "27365e", "3e5296", "6173b8", "93a2d6", "d3dbf4")
TEMPLE_RAMP = _ramp("463322", "755737", "a17c54", "c8a97a", "e8d0a4", "f9ecc8")
WATER_RAMP = _ramp("12225c", "1f3a8c", "3253b4", "4f83d8", "8fd8dc", "eaf6ff")


def grade_arr(a, ramp, amount, sat=1.22):
    """Cartoon grade: saturation/contrast boost, then blend toward the ramp by luminance."""
    a = a.astype(float)
    lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) / 255.0
    stops = np.linspace(0, 1, len(ramp))
    mapped = np.stack([np.interp(lum, stops, ramp[:, c]) for c in range(3)], axis=-1)
    gray = lum[..., None] * 255.0
    boosted = (gray + (a - gray) * sat - 128.0) * 1.10 + 128.0
    return (1 - amount) * boosted + amount * mapped


def finish(pil, size, bx=6, by=6, colours=40, ramp=None, amount=0.55, sat=1.22):
    """Resize, palette-quantize (crisp pixel art), then make it wrap."""
    im = pil.resize(size, Image.LANCZOS).convert("RGB")
    if ramp is not None:
        im = Image.fromarray(np.clip(grade_arr(np.asarray(im).astype(float), ramp, amount, sat), 0, 255).astype(np.uint8))
    im = im.quantize(colors=colours, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
    a = make_tileable(np.asarray(im).astype(float), bx, 0 if size[1] == size[0] and by == 0 else by)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def square(im, centre=False):
    """Crop an image to its largest square (top-aligned, or centred)."""
    w, h = im.size
    s = min(w, h)
    x0 = (w - s) // 2 if centre else 0
    y0 = (h - s) // 2 if centre else 0
    return im.crop((x0, y0, x0 + s, y0 + s))


def save(im, name):
    OUT.mkdir(parents=True, exist_ok=True)
    im.save(OUT / name)
    print(" ", name, im.size)


def main():
    # --- grassy earth -------------------------------------------------------
    im, cells, cols = grid("grass_earth_sheet.png", thr=58)
    box = cell(cells, cols, 2, 1)   # soil under a grass-top half-tile: pebbly, no strata stripe
    hw = int((box[2] - box[0]) * 0.47)
    soil = im.crop((box[0], box[1] + int((box[3] - box[1]) * 0.5), box[0] + hw, box[3]))
    save(finish(square(soil), (T, T), colours=32, ramp=EARTH_RAMP, amount=0.5), "grass_fill.png")
    box = cell(cells, cols, 2, 0)
    half = (box[0], box[1], box[0] + int((box[2] - box[0]) * 0.47), box[1] + int((box[3] - box[1]) * 0.42))
    save(finish(crop(im, half), (T, 11), by=0, ramp=GRASS_RAMP, amount=0.4, sat=1.3), "grass_top.png")

    # --- temple sandstone ---------------------------------------------------
    im, cells, cols = grid("temple_sheet.png", thr=60)
    save(finish(square(crop(im, cell(cells, cols, 6, 4), 0.18)), (T, T), colours=32, ramp=TEMPLE_RAMP, amount=0.4), "temple_fill.png")
    top = crop(im, cell(cells, cols, 0, 1))
    save(finish(top.crop((0, 0, top.width, int(top.height * 0.27))), (T, 9), by=0, ramp=TEMPLE_RAMP, amount=0.4), "temple_top.png")

    # --- dungeon / cave -----------------------------------------------------
    im, cells, cols = grid("dungeon_sheet.png", thr=62)
    save(finish(square(crop(im, cell(cells, cols, 5, 3), 0.18)), (T, T), colours=32, ramp=CAVE_RAMP, amount=0.45), "cave_fill.png")
    top = crop(im, cell(cells, cols, 1, 0))
    save(finish(top.crop((0, 0, top.width, int(top.height * 0.3))), (T, 7), by=0, ramp=GRASS_RAMP, amount=0.4), "cave_top.png")

    # --- water ---------------------------------------------------------------
    im, cells, cols = grid("water_sheet.png", thr=60, min_gap=2)
    cellim = crop(im, cell(cells, cols, 0, 3))
    s = np.asarray(cellim).astype(int)
    foam = (s.sum(axis=2) > 600) & (s[:, :, 2] > 170)
    crest = np.full(s.shape[1], s.shape[0] // 3)
    for x in range(s.shape[1]):
        hit = np.flatnonzero(foam[:, x])
        if hit.size:
            crest[x] = hit[0]
    crest = np.array([np.min(crest[max(0, x - 7):x + 8]) for x in range(len(crest))])  # smooth ridge
    side = min(cellim.size)
    y0 = int(np.clip(np.median(crest) - side // 4, 0, cellim.height - side))
    surf = cellim.crop((0, y0, side, y0 + side))
    s = np.asarray(surf).astype(int)
    yy = np.arange(s.shape[0])[:, None]
    alpha = np.clip((yy - (crest[None, :side] - y0 - 2)) / 4.0, 0, 1) * 255
    s[alpha < 128] = (56, 150, 190)          # transparent pixels carry water colour: no dark ghosts
    rgba = np.dstack([s, alpha]).astype(np.uint8)
    sim = Image.fromarray(rgba).resize((T, T), Image.LANCZOS)
    rgb_arr = grade_arr(np.asarray(sim.convert("RGB")).astype(float), WATER_RAMP, 0.45, 1.15)
    rgb = Image.fromarray(np.clip(rgb_arr, 0, 255).astype(np.uint8)).quantize(
        colors=40, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
    a = make_tileable(np.dstack([np.asarray(rgb).astype(float),
                                  np.asarray(sim.split()[3]).astype(float)]), 6, 0)
    a[:, :, 3] = np.where(a[:, :, 3] < 170, 0, a[:, :, 3])   # hard pixel-art crest edge
    a[a[:, :, 3] == 0, :3] = (56, 150, 190)
    save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), "water_surf.png")
    fa1 = square(crop(im, cell(cells, cols, 2, 3)), centre=True).resize((96, 96), Image.LANCZOS)
    fa2 = square(crop(im, cell(cells, cols, 2, 6)), centre=True).transpose(Image.FLIP_LEFT_RIGHT).resize((96, 96), Image.LANCZOS)
    fill = Image.blend(fa1, fa2, 0.5)          # two ray patterns averaged: softer, seams fade
    fim = finish(fill, (T, T), bx=8, ramp=WATER_RAMP, amount=0.45)
    fa = np.asarray(fim).astype(float)
    grad = np.linspace(1.0, 0.72, T)[:, None, None]           # a little deeper toward the bottom
    fa = np.dstack([fa * grad, np.full((T, T, 1), 245.0)])
    save(Image.fromarray(np.clip(fa, 0, 255).astype(np.uint8)), "water_fill.png")

    # --- background walls (decor tiles for the Фон layer) -------------------
    spots = [(0, 0), (300, 140), (140, 420), (480, 300)]
    for theme, factor, ramp in (("earth", 0.9, EARTH_RAMP), ("cave", 0.8, CAVE_RAMP), ("temple", 0.85, TEMPLE_RAMP)):
        bg = Image.open(SRC / f"bg_{theme}.png").convert("RGB")
        for v, (x, y) in enumerate(spots[:3]):
            part = bg.crop((x, y, x + 128, y + 128)).resize((T, T), Image.LANCZOS)
            part = part.quantize(colors=32, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
            a = make_tileable(grade_arr(np.asarray(part).astype(float), ramp, 0.65, 1.12) * factor)
            save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), f"bg_{theme}_{v}.png")
    print("done:", len(list(OUT.glob("*.png"))), "textures")


if __name__ == "__main__":
    main()
