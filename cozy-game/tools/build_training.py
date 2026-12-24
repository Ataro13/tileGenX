#!/usr/bin/env python3
"""Pictures for the training part of level 1 and the talent tree.

    python3 tools/build_training.py           # redraw the pictures
    python3 tools/build_training.py --scene   # ALSO rewrite training.tscn (loses hand-placed objects!)

Needs numpy and Pillow.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
import build_level as lv

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source" / "training"
OUT = ROOT / "levels" / "level1" / "training"
UI = ROOT / "ui"
INK, GOLD, CREAM, WHITE = (24, 12, 32, 255), (255, 208, 84, 255), (255, 244, 190, 255), (255, 255, 255, 255)
ORANGE, TEAL, RED, SKY = (240, 110, 45, 255), (50, 170, 165, 255), (232, 70, 90, 255), (127, 224, 255, 255)


def cut(name, height=0, width=0, near=55):
    """The object without its flat pink screen, at the size it has in the game."""
    a = np.array(Image.open(SRC / f"{name}.png").convert("RGB")).astype(int)
    screen = np.median(np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3)]), axis=0)
    solid = np.linalg.norm(a - screen, axis=2) > near
    im = Image.fromarray(np.dstack([a, solid * 255]).astype(np.uint8), "RGBA")
    im = im.crop(im.getbbox())
    size = (width, round(im.height * width / im.width)) if width else (round(im.width * height / im.height), height)
    return lv.pixels(im, size, 64)


def outlined(size, draw):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im))
    a = np.array(im)
    solid = a[..., 3] > 0
    grown = solid.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        grown |= np.roll(solid, (dy, dx), (0, 1))
    a[grown & ~solid] = INK
    return Image.fromarray(a, "RGBA")


def sparkle(d, x, y, r, outer=GOLD, inner=CREAM):
    d.polygon([(x, y - r), (x + r * .3, y - r * .3), (x + r, y), (x + r * .3, y + r * .3),
               (x, y + r), (x - r * .3, y + r * .3), (x - r, y), (x - r * .3, y - r * .3)], fill=outer)
    d.rectangle((x - r // 5, y - r // 5, x + r // 5, y + r // 5), fill=inner)


def heart(d, x, y, r, colour):
    d.ellipse((x - r, y - r, x, y), fill=colour)
    d.ellipse((x, y - r, x + r, y), fill=colour)
    d.polygon([(x - r, y - r // 2), (x + r, y - r // 2), (x, y + r)], fill=colour)


def tail(d, big=False):
    w = 2 if big else 0
    d.polygon([(6, 34), (8 - w, 18 - w), (18, 8 - w), (31 + w, 8), (33 + w, 18), (24, 20), (18, 26), (16, 36)], fill=ORANGE)
    d.polygon([(24, 8 - w), (31 + w, 8), (33 + w, 18), (27, 19), (29, 14)], fill=WHITE)


def icons():
    def roll(d):
        d.arc((7, 7, 33, 33), 300, 200, fill=ORANGE, width=7)
        d.polygon([(4, 17), (18, 17), (10, 28)], fill=WHITE)
        d.ellipse((16, 16, 24, 24), fill=TEAL)

    def light(d):
        sparkle(d, 20, 20, 17, SKY, WHITE)
        sparkle(d, 32, 8, 5, GOLD)

    def power(d):
        tail(d, True)
        d.line((24, 30, 36, 24), fill=GOLD, width=3)
        d.line((26, 36, 36, 33), fill=GOLD, width=3)

    def glow(d):
        d.ellipse((3, 3, 36, 36), outline=SKY, width=3)
        sparkle(d, 20, 20, 12, GOLD, WHITE)

    def life(d):
        heart(d, 18, 21, 13, RED)
        d.rectangle((28, 4, 30, 14), fill=CREAM)
        d.rectangle((24, 8, 34, 10), fill=CREAM)

    for name, draw in [("tail", tail), ("roll", roll), ("light", light), ("power", power), ("heart", life), ("glow", glow)]:
        outlined(40, draw).resize((48, 48), Image.Resampling.NEAREST).save(UI / f"talent_{name}.png")


def top_of(im):
    """The row of the grassy surface, ignoring flowers that stick out above it."""
    a = np.array(im)[..., 3] > 0
    middle = a[:, im.width // 5: -im.width // 5]
    return int(np.argmax(middle.mean(axis=1) > 0.85)) + 2


def pictures():
    OUT.mkdir(parents=True, exist_ok=True)
    art = {"platform": cut("platform", width=136), "thorns": cut("thorns", height=168),
           "veil": cut("veil", height=200), "sign": cut("sign", height=78, near=40)}
    art["star"] = outlined(24, lambda d: sparkle(d, 12, 12, 10))
    for name, im in art.items():
        im.save(OUT / f"{name}.png")
    lv.pixels(Image.open(SRC / "talents.png").convert("RGB"), (960, 540), 96).save(UI / "talents.png")
    icons()
    return art


STARS = [(420, 412), (540, 340), (660, 270), (900, 412), (970, 412),
         (1240, 412), (1380, 340), (1500, 270), (1760, 412), (1830, 360), (1890, 412), (1960, 412),
         (2240, 412), (2600, 340), (2700, 412)]
ISLETS = [(540, 385), (660, 318), (1380, 385), (1500, 318), (2600, 385)]
WALLS = [("Колючки", "колючки", "thorns", 1120, 36), ("Тьма", "тьма", "veil", 2120, 30)]
SIGNS = [360, 1040, 2030, 2790]


def write_scene(art):
    lines = ['[gd_scene load_steps=9 format=3]', ""]
    for script in ("star", "platform", "obstacle"):
        lines.append(f'[ext_resource type="Script" path="res://levels/level1/training/{script}.gd" id="s_{script}"]')
    for name in art:
        lines.append(f'[ext_resource type="Texture2D" path="res://levels/level1/training/{name}.png" id="{name}"]')
    lines += ["", '[node name="Обучение" type="Node2D"]']

    def node(name, parent, x, y, texture, offset, extra=()):
        lines.extend(["", f'[node name="{name}" type="Sprite2D" parent="{parent}"]', f"position = Vector2({x}, {y})",
                      f'texture = ExtResource("{texture}")', "centered = false",
                      f"offset = Vector2({offset[0]}, {offset[1]})", *extra])

    def group(name):
        lines.extend(["", f'[node name="{name}" type="Node2D" parent="."]'])

    def standing(name):
        return (-(art[name].width // 2), -art[name].height + 4)

    group("Таблички")
    for i, x in enumerate(SIGNS):
        node(f"Табличка{i + 1}", "Таблички", x, 450, "sign", standing("sign"))
    group("Островки")
    top = top_of(art["platform"])
    for i, (x, y) in enumerate(ISLETS):
        node(f"Островок{i + 1}", "Островки", x, y, "platform", (-(art["platform"].width // 2), -top),
             ['script = ExtResource("s_platform")', "half_width = 62.0"])
    group("Осколки")
    for i, (x, y) in enumerate(STARS):
        node(f"Осколок{i + 1}", "Осколки", x, y, "star", (-12, -12), ['script = ExtResource("s_star")'])
    group("Преграды")
    for name, kind, texture, x, half in WALLS:
        node(name, "Преграды", x, 450, texture, standing(texture),
             ['script = ExtResource("s_obstacle")', f'kind = "{kind}"', f"half_width = {half}.0"])
    (OUT / "training.tscn").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    pictures_made = pictures()
    if "--scene" in sys.argv:
        write_scene(pictures_made)
