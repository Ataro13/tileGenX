#!/usr/bin/env python3
"""Pictures of wooden platforms, rocks, mushrooms and the vine (vines are for level 2).

    python3 tools/build_world.py

Needs numpy and Pillow.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
import build_level as lv
import build_training as tr

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source" / "world"
OUT = ROOT / "levels" / "level1" / "world"
INK = (24, 12, 32, 255)


def cut(name, height=0, width=0, box=None):
    """The object without its flat pink screen. box = part of the source, as fractions."""
    im = Image.open(SRC / f"{name}.png").convert("RGB")
    if box:
        im = im.crop(tuple(round(v * (im.width if i % 2 == 0 else im.height)) for i, v in enumerate(box)))
    a = np.array(im).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    solid = ~((r > 150) & (b > 150) & (g < 100))
    solid = np.array(Image.fromarray(solid.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3))) > 0
    out = Image.fromarray(np.dstack([a, solid * 255]).astype(np.uint8), "RGBA")
    out = out.crop(out.getbbox())
    size = (width, round(out.height * width / out.width)) if width else (round(out.width * height / out.height), height)
    return lv.pixels(out, size, 96)


def waterfall(frames=8):
    """The rock stays still; the water pixels slide down and the foam flickers."""
    base = np.array(cut("waterfall", height=380))
    r, g, b, alpha = [base[..., i].astype(int) for i in range(4)]
    water = (alpha > 0) & (g > 120) & (b > 120) & (r < g - 40)
    foam = (alpha > 0) & (r > 190) & (g > 220) & (b > 220)
    wet = water | foam
    h, w = wet.shape
    fall = np.zeros_like(wet)                     # the falling column: above the pool, in the middle
    fall[int(h * .12): int(h * .82), int(w * .28): int(w * .72)] = True
    rng = np.random.default_rng(3)
    columns = np.nonzero((wet & fall).sum(0) > h * .4)[0]
    drops = [(rng.choice(columns), rng.uniform(0, 1), rng.integers(6, 16)) for _ in range(26)]
    sheet = Image.new("RGBA", (w * frames, h), (0, 0, 0, 0))
    for f in range(frames):
        a = base.copy()
        for x in range(w):
            ys = np.nonzero(wet[:, x] & fall[:, x])[0]
            if len(ys) > 8:
                a[ys, x] = base[np.roll(ys, f * 3 % len(ys)), x]
        span = int(h * .7)
        for x, start, length in drops:
            top = int(h * .12 + (start + f / frames) % 1.0 * span)
            for y in range(top, min(top + length, int(h * .82))):
                if wet[y, x]:
                    a[y, x] = (214, 252, 255, 255)
        flicker = np.random.default_rng(f).random((h, w))
        a[foam & ~fall & (flicker < .25)] = (120, 224, 232, 255)
        a[water & ~fall & (flicker < .05)] = (255, 255, 255, 255)
        sheet.paste(Image.fromarray(a), (f * w, 0))
    return sheet


def cave(width=1400, height=470):
    """A rocky mound with a tunnel to run through: the drawn interior inside a ragged outline."""
    art = Image.open(SRC / "cave.png").convert("RGB").crop((0, 0, 1376, 700))
    art = art.resize((round(1376 * height / 700), height), Image.Resampling.LANCZOS)
    wall = Image.new("RGB", (width, height))
    for i in range(width // art.width + 1):      # mirrored copies meet without a seam
        wall.paste(art if i % 2 == 0 else art.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (i * art.width, 0))
    wall = lv.pixels(wall.point(lambda v: int(v * .92)), (width, height), 96)
    rng = np.random.default_rng(8)
    top = []
    for x in range(0, width + 1, 24):
        edge = min(x, width - x)
        rise = min(1.0, edge / 170.0) ** .55          # the mound climbs out of the ground at both ends
        top.append((x, height - (height - 24) * rise + rng.integers(-14, 14) * (rise < 1) + rng.integers(0, 12)))
    outline = [(0, height), *top, (width, height)]
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).polygon(outline, fill=255)
    out = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    out.paste(wall, (0, 0), mask)
    d = ImageDraw.Draw(out)
    for colour, thick in [(INK, 30), ((96, 66, 62, 255), 24), ((134, 96, 76, 255), 14)]:
        d.line(top, fill=colour, width=thick, joint="curve")
    for x, y in top:                               # stones and grass along the rim
        r = int(rng.integers(8, 15))
        d.ellipse((x - r, y - r + 3, x + r, y + r + 3), fill=(118, 84, 72, 255), outline=INK, width=2)
    d.line([(x, y - 9) for x, y in top], fill=(92, 168, 52, 255), width=9, joint="curve")
    d.line([(x, y - 12) for x, y in top], fill=(168, 220, 72, 255), width=3, joint="curve")
    return lv.pixels(out, (width // 2, height // 2), 96).resize((width, height), Image.Resampling.NEAREST)


def pictures():
    OUT.mkdir(parents=True, exist_ok=True)
    vine = cut("vine", width=40)
    art = {"waterfall": waterfall(), "cave": cave(), "wood": cut("wood", width=170),
           "vine": vine, "boulder": cut("boulder", width=116), "stump": cut("stump", width=112),
           "mushrooms": cut("mushrooms", height=124, box=(.27, 0, .69, .83))}
    for name, im in art.items():
        im.save(OUT / f"{name}.png")
    return art


def top_row(im, extra):
    a = np.array(im)[..., 3] > 0
    middle = a[:, im.width // 4: -im.width // 4]
    return int(np.argmax(middle.mean(axis=1) > .8)) + extra


if __name__ == "__main__":
    pictures()
