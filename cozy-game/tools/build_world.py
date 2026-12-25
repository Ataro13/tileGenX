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


def wood_spikes(w=224, h=72):
    """A bed of sharpened wooden stakes on a log: a floor hazard to jump, bridge or vine over."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((10, h - 12, w - 10, h - 2), fill=(20, 12, 28, 70))
    light, mid, dark = (196, 132, 74, 255), (150, 94, 48, 255), (96, 58, 34, 255)
    for i in range(7):
        cx = 28 + i * 28
        lean = (-4, 3, -2, 4, -3, 2, -4)[i]
        tip = 8 + (i * 5) % 11
        base_l, base_r = cx - 10, cx + 10
        d.polygon([(base_l, 54), (cx + lean, tip), (base_r, 54)], fill=mid, outline=INK)
        d.polygon([(cx - 6, 52), (cx + lean, tip + 3), (cx + lean + 3, 52)], fill=light)
        d.line((cx + 5, 52, cx + lean + 3, tip + 8), fill=dark, width=4)
        d.line((cx - 8, 44, cx - 5, 30), fill=(222, 166, 96, 255), width=3)
    d.rounded_rectangle((8, 48, w - 8, 66), 8, fill=mid, outline=INK, width=3)
    d.rectangle((14, 53, w - 14, 56), fill=dark)
    d.rectangle((14, 60, w - 14, 62), fill=light)
    for x in (34, 86, 138, 190):
        d.rounded_rectangle((x, 45, x + 12, 68), 3, fill=(214, 176, 96, 255), outline=INK, width=2)
        d.line((x + 3, 50, x + 3, 64), fill=(160, 116, 58, 255), width=2)
    for x in (12, w - 16):
        d.ellipse((x, 50, x + 10, 64), fill=(222, 178, 112, 255), outline=INK, width=2)
        d.ellipse((x + 3, 55, x + 7, 59), fill=dark)
    return im


def mushroom_trampoline(w=144, h=120):
    """A springy toadstool: land on the cap and she bounces. The node sits on the cap top."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((18, h - 12, w - 18, h - 2), fill=(20, 12, 28, 70))
    cream, shade = (250, 232, 190, 255), (214, 178, 132, 255)
    d.polygon([(48, 48), (96, 48), (104, 112), (40, 112)], fill=cream, outline=INK)
    d.polygon([(88, 50), (98, 80), (102, 112), (84, 112)], fill=shade)
    for y in (68, 86, 102):
        d.arc((52, y - 18, 96, y + 10), 15, 165, fill=(196, 152, 96, 255), width=3)
    red, lite = (232, 72, 84, 255), (255, 150, 104, 255)
    d.ellipse((6, 14, w - 6, 80), fill=(250, 214, 150, 255))
    d.pieslice((6, 14, w - 6, 80), 180, 360, fill=red)
    d.arc((6, 14, w - 6, 80), 180, 360, fill=INK, width=3)
    d.arc((6, 14, w - 6, 80), 0, 180, fill=INK, width=3)
    for x0 in range(18, w - 18, 10):
        d.line((x0, 56, x0 + 3, 70), fill=(214, 170, 108, 255), width=2)
    d.arc((22, 14, 78, 44), 190, 300, fill=lite, width=6)
    for x, y, r in ((42, 28, 9), (78, 20, 7), (108, 32, 10), (62, 42, 6), (122, 46, 6)):
        d.ellipse((x - r, y - r // 2, x + r, y + r // 2), fill=(255, 244, 214, 255))
    d.line((8, 44, 4, 58, 14, 64), fill=INK, width=3)
    d.line((136, 44, 140, 58, 130, 64), fill=INK, width=3)
    for x, y in ((24, 112), (116, 112), (36, 108), (104, 108)):
        d.line((x, y, x - 5, y - 12), fill=(92, 168, 52, 255), width=3)
        d.line((x + 4, y, x + 6, y - 10), fill=(166, 220, 72, 255), width=3)
    return im


def horizontal_vine(w=512, h=64):
    """A living rope stretched between banks: flat enough to walk along, leafy enough to read as a vine."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(x, 18 + round(7 * (1 - (2 * x / w - 1) ** 2) + 2 * ((x // 37) % 2))) for x in range(0, w + 1, 16)]
    for colour, width, dy in ((INK, 15, 2), ((24, 74, 48, 255), 11, 0), ((74, 168, 72, 255), 6, -2)):
        d.line([(x, y + dy) for x, y in pts], fill=colour, width=width, joint="curve")
    for x in range(28, w, 44):
        y = 18 + round(7 * (1 - (2 * x / w - 1) ** 2))
        leaf = (52, 166, 62, 255) if (x // 44) % 2 else (122, 205, 72, 255)
        d.polygon([(x, y + 4), (x - 16, y + 20), (x - 5, y + 30), (x + 12, y + 18)], fill=leaf, outline=INK)
        d.line((x, y + 5, x - 6, y + 27), fill=(24, 74, 48, 255), width=2)
        if x % 88 == 28:
            d.arc((x + 8, y + 14, x + 34, y + 40), 90, 330, fill=(74, 168, 72, 255), width=4)
    for x in (10, w - 14):
        d.ellipse((x - 8, 6, x + 14, 28), fill=(54, 124, 58, 255), outline=INK, width=3)
        d.arc((x - 3, 10, x + 9, 22), 180, 330, fill=(168, 230, 92, 255), width=3)
    return im


def wood_bridge(w=640, h=144):
    """A plank bridge with rope rails. The walking line is the plank top, about 30 px down the picture."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    woods = [(150, 94, 48, 255), (172, 112, 58, 255), (128, 78, 40, 255), (186, 126, 68, 255)]
    for x in (16, w - 38):
        d.rounded_rectangle((x, 12, x + 22, h - 8), 7, fill=woods[2], outline=INK, width=3)
        d.line((x + 7, 18, x + 7, h - 14), fill=woods[3], width=4)
        d.ellipse((x + 3, 8, x + 19, 22), fill=(222, 178, 112, 255), outline=INK, width=2)
    for i, x in enumerate(range(24, w - 30, 52)):
        d.rounded_rectangle((x, 30, x + 50, 52), 3, fill=woods[i % 4], outline=INK, width=2)
        d.line((x + 8, 36, x + 40, 36), fill=(222, 178, 112, 255), width=3)
        d.line((x + 6, 46, x + 42, 46), fill=(96, 58, 34, 255), width=3)
    d.rectangle((24, 52, w - 24, 63), fill=(96, 58, 34, 255), outline=INK, width=2)
    rail = []
    for x in range(24, w - 20, 32):
        sag = 1 - (2 * (x - 24) / (w - 48) - 1) ** 2
        rail.append((x, 14 + 12 * sag))
    for colour, width in ((INK, 9), ((178, 138, 78, 255), 6), ((214, 176, 96, 255), 3)):
        d.line(rail, fill=colour, width=width, joint="curve")
    for x in range(64, w - 40, 72):
        top_y = 14 + 12 * (1 - (2 * (x - 24) / (w - 48) - 1) ** 2)
        d.line((x, top_y, x, 34), fill=(150, 110, 58, 255), width=5)
    d.line((26, 110, w - 26, 110), fill=(96, 58, 34, 255), width=9)
    for x0 in range(48, w - 160, 96):
        d.line((x0, 66, x0 + 72, 108), fill=(96, 58, 34, 255), width=7)
        d.line((x0 + 72, 66, x0, 108), fill=(128, 82, 42, 255), width=7)
    return im


def torch(frames=8, fw=72, fh=144):
    """A wall torch as an 8-frame sheet: stick and cup stay, the flame licks sideways."""
    sheet = Image.new("RGBA", (fw * frames, fh), (0, 0, 0, 0))
    for f in range(frames):
        im = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        sway = round(4 * ((f * 5) % 7 - 3) / 3)
        tall = 34 + (f % 3) * 5
        for colour, scale, dy in (((232, 72, 30, 255), 1.0, 0), ((255, 140, 36, 255), 0.72, 8), ((255, 214, 84, 255), 0.45, 17), ((255, 250, 214, 255), 0.22, 25)):
            cx, base = fw // 2 + sway * scale, 68 + dy
            hpx, wpx = tall * scale, 17 * scale
            pts = [(cx - wpx, base), (cx - wpx * .92, base - hpx * .38), (cx - wpx * .48, base - hpx * .72), (cx + sway + wpx * .1, base - hpx), (cx + wpx * .52, base - hpx * .68), (cx + wpx * .9, base - hpx * .34), (cx + wpx, base)]
            d.polygon(pts, fill=colour, outline=INK if scale == 1.0 else None)
        d.polygon([(22, 62), (50, 62), (44, 80), (28, 80)], fill=(72, 52, 66, 255), outline=INK)
        d.rectangle((28, 66, 44, 70), fill=(214, 176, 96, 255))
        d.polygon([(32, 78), (40, 78), (46, 132), (26, 132)], fill=(122, 74, 40, 255), outline=INK)
        d.line((36, 86, 38 + sway // 2, 124), fill=(196, 132, 74, 255), width=4)
        for x, y in ((18, 24), (54, 30), (28, 12)):
            d.ellipse((x + sway, y + f % 3, x + 3 + sway, y + 3 + f % 3), fill=(255, 220, 120, 255))
        sheet.paste(im, (f * fw, 0))
    return sheet


def pictures():
    OUT.mkdir(parents=True, exist_ok=True)
    vine = cut("vine", width=40)
    art = {"waterfall": waterfall(), "cave": cave(), "wood": cut("wood", width=170),
           "vine": vine, "boulder": cut("boulder", width=116), "stump": cut("stump", width=112),
           "mushrooms": cut("mushrooms", height=124, box=(.27, 0, .69, .83)),
           "wood_spikes": wood_spikes(), "mushroom_trampoline": mushroom_trampoline(),
           "horizontal_vine": horizontal_vine(), "wood_bridge": wood_bridge(), "torch": torch()}
    for name, im in art.items():
        im.save(OUT / f"{name}.png")
    return art


def top_row(im, extra):
    a = np.array(im)[..., 3] > 0
    middle = a[:, im.width // 4: -im.width // 4]
    return int(np.argmax(middle.mean(axis=1) > .8)) + extra


if __name__ == "__main__":
    pictures()
