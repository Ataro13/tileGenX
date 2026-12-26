"""Turns the generated sources in art/ into pixel-grid sprites (src/assets/sprites).

Usage: pip install pillow numpy && python scripts/prepare_art.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "assets" / "sprites"

# height in pixels for a 32 px tile
SPRITES = {"oak": 96, "blossom": 104, "pine": 100, "dead_tree": 88, "cottage": 140,
           "hill_house": 128, "spooky_house": 168, "stall": 104, "hero": 44}


def cut_out(name):
    a = np.asarray(Image.open(ROOT / "art" / f"{name}.png").convert("RGB"), dtype=np.float32)
    key = np.median(np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3)]), 0)
    alpha = np.linalg.norm(a - key, axis=2) > 110
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    # remove fringe pixels tinted by the key colour
    if key[1] > key[0]:
        alpha &= ~((g - np.maximum(r, b) > 90) & (g > 150))
    else:
        alpha &= ~((np.minimum(r, b) - g > 120) & (np.minimum(r, b) > 170))
    ys, xs = np.nonzero(alpha)
    box = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    return a[box], alpha[box]


def pixelate(a, alpha, height, colors):
    """Each target pixel takes the median-most colour of its source block (keeps edges crisp)."""
    h, w = alpha.shape
    width = max(1, round(w * height / h))
    out = np.zeros((height, width, 4), np.uint8)
    for y in range(height):
        y0, y1 = y * h // height, max(y * h // height + 1, (y + 1) * h // height)
        for x in range(width):
            x0, x1 = x * w // width, max(x * w // width + 1, (x + 1) * w // width)
            solid = alpha[y0:y1, x0:x1]
            if solid.mean() < 0.5:
                continue
            block = a[y0:y1, x0:x1][solid]
            light = block @ np.array([0.3, 0.6, 0.1])
            # dark pixels are usually outlines: keep them when they are a big share
            dark = light < np.median(light) - 35
            pool = block[dark] if dark.mean() > 0.3 else block
            median = np.median(pool, 0)
            out[y, x, :3] = pool[np.argmin(((pool - median) ** 2).sum(1))]
            out[y, x, 3] = 255
    rgb = Image.fromarray(out[..., :3]).quantize(colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    out[..., :3] = np.asarray(rgb.convert("RGB"))
    out[out[..., 3] == 0] = 0
    return Image.fromarray(out)


for name, height in SPRITES.items():
    a, alpha = cut_out(name)
    for tile, k in ((16, 0.5), (32, 1), (64, 2)):
        pixelate(a, alpha, round(height * k), 48).save(OUT / f"{name}_{tile}.png", optimize=True)

background = Image.open(ROOT / "art" / "background.png").convert("RGB").resize((384, 384), Image.Resampling.BOX)
background.quantize(64, dither=Image.Dither.NONE).save(OUT / "background.png", optimize=True)
