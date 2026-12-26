#!/usr/bin/env python3
"""The big pictures of level 1: the wide waterfall, trees, bushes and the arch.

    python3 tools/build_layout.py

The level itself is painted and arranged in levels/level1/level1.tscn. No tool rewrites it.
Needs numpy and Pillow.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
import build_level as lv

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source" / "layout"
LEVEL = ROOT / "levels" / "level1"
OUT = LEVEL / "layout"


def cut(name, height=0, width=0):
    """The object without its flat pink screen."""
    a = np.array(Image.open(SRC / f"{name}.png").convert("RGB")).astype(int)
    solid = ~((a[..., 0] > 150) & (a[..., 2] > 150) & (a[..., 1] < 100))
    solid = np.array(Image.fromarray(solid.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3))) > 0
    im = Image.fromarray(np.dstack([a, solid * 255]).astype(np.uint8), "RGBA")
    im = im.crop(im.getbbox())
    size = (width, round(im.height * width / im.width)) if width else (round(im.width * height / im.height), height)
    return lv.pixels(im, size, 96)


def falls(frames=8):
    """The wide waterfall: the rocks stay, the water slides down, the foam boils."""
    base = np.array(cut("falls", width=1056))
    r, g, b, alpha = [base[..., i].astype(int) for i in range(4)]
    water = (alpha > 0) & (b > 110) & (g > 110) & (r < g - 25)
    foam = (alpha > 0) & (r > 150) & (g > 200) & (b > 200)
    h, w = water.shape
    wet = water | foam
    wet[:, : int(w * .14)] = False
    wet[:, int(w * .86):] = False
    rng = np.random.default_rng(4)
    drops = [(int(rng.integers(int(w * .16), int(w * .84))), rng.uniform(0, 1), int(rng.integers(14, 44))) for _ in range(260)]
    top, end = int(h * .2), int(h * .84)
    sheet = Image.new("RGBA", (w * frames // 2, h * 2), (0, 0, 0, 0))
    for f in range(frames):
        a = base.copy()
        for x in range(w):
            ys = top + np.nonzero(wet[top:end, x])[0]
            if len(ys) > 16:
                a[ys, x] = base[np.roll(ys, f * 5 % len(ys)), x]
        for x, start, length in drops:
            y0 = int(top + (start + f / frames) % 1.0 * (end - top))
            column = a[y0: min(y0 + length, end), x]
            column[wet[y0: min(y0 + length, end), x]] = (206, 250, 250, 255)
        flicker = np.random.default_rng(f).random((h, w))
        low = np.zeros_like(wet)
        low[end:] = True
        a[foam & low & (flicker < .2)] = (130, 222, 230, 255)
        a[water & low & (flicker < .08)] = (255, 255, 255, 255)
        sheet.paste(Image.fromarray(a), (f % (frames // 2) * w, f // (frames // 2) * h))
    return sheet


def grass_tuft(seed=1, w=112, h=72, tall=False):
    """A clump of grass for the ground line: bent blades, pale seed heads, a few flowers."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    greens = [(42, 112, 62, 255), (74, 168, 72, 255), (122, 205, 72, 255), (166, 220, 72, 255), (24, 74, 48, 255)]
    for i in range(15):
        x = 8 + i * (w - 16) // 14
        bend = int(rng.integers(-14, 15))
        top = int(rng.integers(h * (0.45 if tall else 0.35), h * 0.95))
        col = greens[(i + seed) % len(greens)]
        d.polygon([(x - 4, h - 4), (x + bend, h - top), (x + 4, h - 4)], fill=col, outline=(20, 12, 28, 255))
        d.line((x + bend // 2, h - top + 8, x, h - 10), fill=(230, 247, 160, 255), width=1)
        if i % 4 == seed % 4:
            d.ellipse((x + bend - 3, h - top - 3, x + bend + 3, h - top + 3), fill=(250, 232, 160, 255))
    if seed % 2:
        for x, y, col in ((w * .3, h * .48, (255, 183, 217, 255)), (w * .62, h * .36, (255, 210, 62, 255)), (w * .8, h * .55, (255, 246, 214, 255))):
            d.line((x, h - 6, x, y + 6), fill=greens[1], width=3)
            for dx, dy in ((0, -6), (-6, 0), (6, 0), (0, 5)):
                d.ellipse((x + dx - 3, y + dy - 3, x + dx + 3, y + dy + 3), fill=col)
            d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 250, 220, 255))
    return im


def flowers_patch(w=144, h=72):
    """A low flowering patch to scatter along the path next to the grass."""
    rng = np.random.default_rng(41)
    im = grass_tuft(7, w, h)
    d = ImageDraw.Draw(im)
    cols = [(255, 183, 217, 255), (255, 210, 62, 255), (255, 246, 214, 255), (189, 238, 246, 255), (196, 181, 253, 255)]
    for i in range(9):
        x = int(w * (0.12 + 0.09 * i) + rng.integers(-4, 5))
        y = int(rng.integers(h * .28, h * .62))
        col = cols[i % len(cols)]
        d.line((x, h - 6, x, y + 5), fill=(74, 168, 72, 255), width=3)
        for dx, dy in ((0, -6), (-6, 0), (6, 0), (0, 5)):
            d.ellipse((x + dx - 3, y + dy - 3, x + dx + 3, y + dy + 3), fill=col)
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 250, 220, 255))
    return im


def butterflies(frames=4, fw=80, fh=56):
    """Two butterflies on a 4-frame sheet, wings up and down; the level animates HFrames."""
    sheet = Image.new("RGBA", (fw * frames, fh), (0, 0, 0, 0))
    for f in range(frames):
        im = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        lift = (0, -7, -11, -5)[f]
        for cx, cy, col, dark in ((26, 28, (255, 150, 64, 255), (214, 84, 36, 255)), (54, 24, (96, 205, 220, 255), (42, 140, 180, 255))):
            for side in (-1, 1):
                d.polygon([(cx, cy), (cx + side * 17, cy - 13 + lift), (cx + side * 20, cy + 2 + lift), (cx + side * 8, cy + 8)], fill=col, outline=(20, 12, 28, 255))
                d.polygon([(cx, cy + 2), (cx + side * 13, cy + 10), (cx + side * 9, cy + 18), (cx + side * 2, cy + 8)], fill=dark, outline=(20, 12, 28, 255))
                d.ellipse((cx + side * 11 - 3, cy - 7 + lift, cx + side * 11 + 3, cy - 1 + lift), fill=(255, 250, 214, 255))
            d.ellipse((cx - 3, cy - 8, cx + 3, cy + 10), fill=(36, 24, 52, 255))
            d.line((cx, cy - 8, cx - 5, cy - 14), fill=(36, 24, 52, 255), width=2)
            d.line((cx, cy - 8, cx + 5, cy - 14), fill=(36, 24, 52, 255), width=2)
        sheet.paste(im, (f * fw, 0))
    return sheet


def pictures():
    OUT.mkdir(parents=True, exist_ok=True)
    # everything is sized against Lumi, who is about 90 px tall
    art = {"falls": falls(), "tree": cut("tree", height=350), "bush": cut("bush", width=200),
           "ruin": cut("ruin", height=290), "grass_tuft": grass_tuft(1), "grass_tuft_tall": grass_tuft(3, 128, 104, tall=True),
           "grass_tuft_b": grass_tuft(5), "flowers_patch": flowers_patch(), "butterflies": butterflies()}
    for name, im in art.items():
        im.save(OUT / f"{name}.png")


if __name__ == "__main__":
    pictures()
