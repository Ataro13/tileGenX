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


def pictures():
    OUT.mkdir(parents=True, exist_ok=True)
    # everything is sized against Lumi, who is about 90 px tall
    art = {"falls": falls(), "tree": cut("tree", height=350), "bush": cut("bush", width=200),
           "ruin": cut("ruin", height=290)}
    for name, im in art.items():
        im.save(OUT / f"{name}.png")


if __name__ == "__main__":
    pictures()
