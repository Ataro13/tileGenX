#!/usr/bin/env python3
"""Turns the drawings in source/level1 into parallax layers, their layout and a scrolling preview.

    python3 tools/build_level.py

Needs numpy and Pillow. Layer speeds and places are written to levels/level1/layout.json,
which the Godot level reads.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source" / "level1"
OUT = ROOT / "levels" / "level1"
VIEW = (960, 540)
LENGTH = 2880               # how far Lumi can walk, in pixels
GROUND_Y = 450              # where her feet stand


def rgb(name):
    return Image.open(SRC / f"{name}.png").convert("RGB")


def keyed(name):
    """Removes the flat magenta screen, together with its blended edge."""
    a = np.array(rgb(name)).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mask = ~((r > 150) & (b > 150) & (g < 110) & (np.abs(r - b) < 80))
    mask = np.array(Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3))) > 0
    return Image.fromarray(np.dstack([a, mask * 255]).astype(np.uint8), "RGBA")


def without_cliffs(im):
    """The island drawing also caught two bits of the foreground cliffs: erase them."""
    a = np.array(im)
    draw = ImageDraw.Draw(holes := Image.new("L", im.size, 0))
    for outline in ([(0, 340), (110, 420), (215, 520), (340, 575), (500, 640), (500, 700), (0, 700)],
                    [(1180, 700), (1250, 590), (1350, 520), (1440, 440), (1600, 400), (1600, 700)]):
        draw.polygon([(round(x / 1.5) + 200, round(y / 1.5) + 250) for x, y in outline], fill=255)
    a[..., 3][np.array(holes) > 0] = 0
    return Image.fromarray(a, "RGBA")


def star_bridge(im):
    """The drawn bridge glows into the screen colour and keys badly, so it is redrawn here."""
    a = np.array(im)
    a[:, 628:808, 3] = 0
    im = Image.fromarray(a, "RGBA")
    draw = ImageDraw.Draw(im)
    start, pull, end = np.array((590, 512)), np.array((718, 402)), np.array((848, 512))
    path = [tuple((1 - t) ** 2 * start + 2 * (1 - t) * t * pull + t ** 2 * end) for t in np.linspace(0, 1, 40)]
    for width, colour in ((24, (32, 24, 72)), (18, (138, 122, 214)), (8, (200, 188, 250))):
        draw.line(path, fill=(*colour, 255), width=width, joint="curve")
    for i in range(2, 39, 4):
        x, y = path[i]
        r = 11 if i % 8 == 2 else 8
        y -= 3 if i % 8 == 2 else 15
        draw.polygon([(x, y - r), (x + r * 0.3, y - r * 0.3), (x + r, y), (x + r * 0.3, y + r * 0.3),
                      (x, y + r), (x - r * 0.3, y + r * 0.3), (x - r, y), (x - r * 0.3, y - r * 0.3)],
                     fill=(255, 232, 130, 255))
        draw.rectangle((x - 2, y - 2, x + 2, y + 2), fill=(255, 255, 236, 255))
    return im


def pixels(im, size, colours=128):
    """The same treatment as Lumi: a small palette and one solid colour per pixel, never a blend."""
    im = im.convert("RGBA")
    alpha = np.array(im.getchannel("A")) > 127
    solid = np.array(im.convert("RGB"))[alpha]
    palette = Image.fromarray(solid[None]).quantize(colours, method=Image.Quantize.MEDIANCUT)
    index = np.array(im.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE))
    best, score = np.zeros(size[::-1], int), np.zeros(size[::-1])
    cover = np.zeros(size[::-1])
    for i in np.unique(index[alpha]):
        share = np.array(Image.fromarray(((index == i) & alpha).astype(np.float32)).resize(size, Image.Resampling.BOX))
        cover += share
        best[share > score] = i
        score = np.maximum(score, share)
    table = np.array(palette.getpalette()).reshape(-1, 3)
    return Image.fromarray(np.dstack([table[best], (cover > 0.5) * 255]).astype(np.uint8), "RGBA")


def mirrored(im):
    """A strip next to its mirror image repeats without a seam."""
    out = Image.new("RGBA", (im.width * 2, im.height), (0, 0, 0, 0))
    out.paste(im, (0, 0))
    out.paste(im.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (im.width, 0))
    return out


def sized(im, width=None, height=None):
    im = im.crop(im.getbbox())
    k = width / im.width if width else height / im.height
    return pixels(im, (round(im.width * k), round(im.height * k)))


def sky():
    return pixels(rgb("sky"), VIEW)


def mountains():
    im = keyed("mountains")
    return mirrored(pixels(im.crop(im.getbbox()), (960, 290)))


def tree():
    return sized(keyed("tree"), height=396)


def islands():
    return sized(star_bridge(without_cliffs(keyed("islands"))).crop((270, 270, 1160, 640)), width=470)


def whale():
    """The whale glows, so its edge stays soft: opacity follows how much it differs from the backdrop."""
    a = np.array(rgb("whale")).astype(float)
    far = np.abs(a - a[3, 3]).sum(-1)
    alpha = np.clip((far - 24) / 300, 0, 1)
    im = Image.fromarray(np.dstack([a, alpha * 235]).astype(np.uint8), "RGBA")
    box = Image.fromarray((alpha > 0.25).astype(np.uint8) * 255).getbbox()
    im = im.crop((box[0] - 12, box[1] - 12, box[2] + 12, box[3] + 12))
    return im.resize((200, round(200 * im.height / im.width)), Image.Resampling.BOX)


def ground():
    im = keyed("ground")
    a = np.array(im)
    cover = (a[..., 3] > 0).mean(axis=1)
    top = int(np.argmax(cover > 0.95))                                     # first solid row of grass
    k = 0.75
    above = 14                                                             # grass tufts and mushrooms
    below = VIEW[1] - GROUND_Y
    cut = im.crop((0, top - round(above / k), im.width, top + round(below / k)))
    return mirrored(pixels(cut, (round(im.width * k), above + below), 192)), above


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    grass, above = ground()
    art = {"sky": sky(), "mountains": mountains(), "tree": tree(), "islands": islands(), "whale": whale(), "ground": grass}
    for name, im in art.items():
        im.save(OUT / f"{name}.png")
    layers = [  # back to front; scroll: share of the camera movement
        {"name": "sky", "scroll": 0.0, "x": 0, "y": 0, "repeat": 0},
        {"name": "mountains", "scroll": 0.14, "x": 0, "y": 262, "repeat": art["mountains"].width},
        {"name": "mountains", "scroll": 0.1, "x": 0, "y": 270, "repeat": art["mountains"].width},
        {"name": "tree", "scroll": 0.16, "x": 500, "y": 58, "repeat": 0},
        {"name": "whale", "scroll": 0.2, "x": 190, "y": 62, "repeat": 0},
        {"name": "islands", "scroll": 0.3, "x": 14, "y": 205, "repeat": 1500},
        {"name": "ground", "scroll": 1.0, "x": 0, "y": GROUND_Y - above, "repeat": art["ground"].width},
    ]
    layout = {"length": LENGTH, "ground_y": GROUND_Y, "layers": layers}
    (OUT / "layout.json").write_text(json.dumps(layout, indent=1), encoding="utf-8")
    return art, layout


def view(art, layout, camera):
    """What the screen shows when its left edge is at `camera`."""
    screen = Image.new("RGBA", VIEW, (0, 0, 0, 255))
    for layer in layout["layers"]:
        im = art[layer["name"]]
        x = layer["x"] - round(camera * layer["scroll"])
        places = [x]
        if layer["repeat"]:
            x %= layer["repeat"]
            places = [x - layer["repeat"], x, x + layer["repeat"]]
        for x in places:
            screen.alpha_composite(im, (x, layer["y"])) if x >= 0 else screen.alpha_composite(im, (0, layer["y"]), (-x, 0)) if -x < im.width else None
    return screen


def preview(art, layout):
    """Lumi runs through the level."""
    import build_heroes as h
    sheet = Image.open(h.OUT / "lumi_sheet.png").convert("RGBA")
    index = {name: i for i, (name, _) in enumerate(h.POSES)}
    frames = []
    for n in range(64):
        t = n * 0.07
        x = 140 + 250 * t
        camera = int(min(max(x - VIEW[0] / 2, 0), layout["length"] - VIEW[0]))
        screen = view(art, layout, camera)
        i = index[f"run{n % 8 + 1}"]
        cell = sheet.crop((i % h.COLS * h.CELL[0], i // h.COLS * h.CELL[1], (i % h.COLS + 1) * h.CELL[0], (i // h.COLS + 1) * h.CELL[1]))
        screen.alpha_composite(cell, (int(x - camera) - h.FOOT[0], GROUND_Y - h.FOOT[1]))
        frames.append(screen.convert("RGB"))
        if n == 0:
            frames[0].save(ROOT / "preview" / "level1.png")
    frames = [f.resize((640, 360), Image.Resampling.NEAREST) for f in frames]
    shared = frames[40].quantize(255)
    small = [f.quantize(palette=shared, dither=Image.Dither.NONE) for f in frames]
    small[0].save(ROOT / "preview" / "level1.gif", save_all=True, append_images=small[1:], duration=70, loop=0)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    preview(*build())
