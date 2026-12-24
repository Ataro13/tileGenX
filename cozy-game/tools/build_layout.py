#!/usr/bin/env python3
"""The shape of level 1: ground, tunnels, slides, platforms and everything on them.

    python3 tools/build_layout.py           # redraw the pictures
    python3 tools/build_layout.py --scene   # ALSO rewrite layout.tscn (loses hand-placed objects!)

Needs numpy and Pillow.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
import build_level as lv
import build_world as wd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source" / "layout"
LEVEL = ROOT / "levels" / "level1"
OUT = LEVEL / "layout"
LENGTH = 10000
BOTTOM = 800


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
    base = np.array(cut("falls", width=840))
    r, g, b, alpha = [base[..., i].astype(int) for i in range(4)]
    water = (alpha > 0) & (b > 110) & (g > 110) & (r < g - 25)
    foam = (alpha > 0) & (r > 150) & (g > 200) & (b > 200)
    h, w = water.shape
    wet = water | foam
    wet[:, : int(w * .14)] = False
    wet[:, int(w * .86):] = False
    rng = np.random.default_rng(4)
    drops = [(int(rng.integers(int(w * .16), int(w * .84))), rng.uniform(0, 1), int(rng.integers(10, 30))) for _ in range(170)]
    top, end = int(h * .2), int(h * .84)
    sheet = Image.new("RGBA", (w * frames, h), (0, 0, 0, 0))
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
        sheet.paste(Image.fromarray(a), (f * w, 0))
    return sheet


def pictures():
    OUT.mkdir(parents=True, exist_ok=True)
    earth = Image.open(SRC / "earth.png").convert("RGB").resize((384, 384), Image.Resampling.LANCZOS)
    earth = earth.point(lambda v: min(255, int(v * 1.18)))
    art = {"earth": lv.pixels(earth, (384, 384), 48),
           # the grass of the old painted ground: its surface is 14 rows down
           "grass": Image.open(LEVEL / "objects" / "ground.png").convert("RGBA").crop((0, 0, 2058, 34)),
           "falls": falls(), "tree": cut("tree", height=170), "bush": cut("bush", width=130),
           "ruin": cut("ruin", height=190)}
    # the back wall of the tunnel: the cave interior, dimmed
    wall = Image.open(ROOT / "source" / "world" / "cave.png").convert("RGB").crop((0, 60, 1376, 700))
    wall = wall.resize((round(1376 * 340 / 640), 340), Image.Resampling.LANCZOS)
    back = Image.new("RGB", (1290, 340))
    for i in range(2):
        back.paste(wall if i == 0 else wall.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (i * wall.width, 0))
    art["tunnel"] = lv.pixels(back.point(lambda v: int(v * .62)), (1290, 340), 64)
    # what lies below the world, and the water at the bottom of the pits
    deep = Image.new("RGBA", (16, 300), (26, 16, 34, 255))
    art["deep"] = deep
    pit = Image.new("RGBA", (160 * 4, 90), (0, 0, 0, 0))
    for f in range(4):
        d = ImageDraw.Draw(pit)
        d.rectangle((f * 160, 8, f * 160 + 159, 89), fill=(30, 92, 128, 255))
        for i in range(12):
            x = (i * 41 + f * 10) % 140
            y = 8 + (i * 23) % 60
            d.rectangle((f * 160 + x, y, f * 160 + x + 14, y + 2), fill=(130, 222, 230, 255) if y < 30 else (64, 150, 176, 255))
    art["pit"] = pit
    for name, im in art.items():
        im.save(OUT / f"{name}.png")
    return art


# --- the level ---------------------------------------------------------------
# name, slippery, points. Steps are 70 px: one jump.
GROUND = [
    ("Дом", False, [(-40, 450), (900, 450), (1000, 400), (1220, 400), (1320, 450), (2450, 450), (2450, BOTTOM), (-40, BOTTOM)]),
    ("Холмы_и_тоннель", True, [(2580, 450), (3950, 450), (3950, 380), (4100, 380), (4100, 310), (4500, 310), (5150, 640),
                               (6250, 640), (6250, 570), (6400, 570), (6400, 505), (6550, 505), (6550, 450), (7500, 450),
                               (7500, BOTTOM), (2580, BOTTOM)]),
    ("Низкий_лаз", False, [(3400, 250), (3450, 190), (3520, 150), (3640, 160), (3710, 200), (3750, 260), (3750, 386), (3400, 386)]),
    ("Свод_тоннеля", False, [(4860, 260), (4930, 190), (5050, 140), (5250, 110), (5420, 140), (5700, 140), (5850, 180),
                              (6000, 170), (6100, 220), (6150, 300), (6150, 500), (5080, 500), (4860, 380)]),
    ("Дым", False, [(7700, 450), (8550, 450), (8550, BOTTOM), (7700, BOTTOM)]),
    ("Финал", True, [(8690, 450), (8900, 450), (8900, 380), (9050, 380), (9050, 310), (9350, 310), (9750, 450),
                     (10040, 450), (10040, BOTTOM), (8690, BOTTOM)]),
]
PITS = [(2450, 2580), (7500, 7700), (8550, 8690)]
# islets: kind, x, y of the top, half width, can be grabbed by its edge
ISLETS = [
    ("boulder", 760, 0, 44, False), ("platform", 1450, 385, 62, False), ("platform", 1590, 318, 62, False),
    ("stump", 2080, 0, 34, False), ("platform", 2230, 372, 62, False),
    ("boulder", 2800, 0, 44, False), ("platform", 4200, 240, 62, False), ("platform", 4380, 214, 62, False),
    # the waterfall: too high to jump onto, so she has to catch the edge
    ("wood", 6850, 300, 75, True), ("wood", 7080, 262, 75, True), ("wood", 7310, 300, 75, True),
    ("wood", 7600, 414, 46, False),
    ("platform", 7900, 385, 62, False), ("platform", 8050, 320, 62, False), ("platform", 8620, 404, 40, False),
]
STARS = [(540, 410), (760, 350), (1060, 360), (1160, 360), (1450, 345), (1590, 275), (2230, 330), (2515, 350),
         (2800, 350), (3300, 410), (3575, 420), (4025, 335), (4200, 195), (4380, 170), (4700, 370), (4950, 500),
         (5400, 600), (5550, 600), (5900, 600), (6320, 525), (6850, 255), (7080, 218), (7310, 255), (7600, 360),
         (8050, 275), (8420, 410), (8620, 350), (9200, 265), (9550, 340)]
BLOTS = [(1900, 450), (2340, 450), (3865, 450), (5700, 640), (7300, 450), (7950, 450), (8450, 450), (9180, 310)]
CHECKPOINTS = [(2640, 450), (3860, 450), (5250, 640), (6620, 450), (7760, 450), (8720, 450)]
WALLS = [("Колючки", "колючки", "brambles", 3150, 66), ("Дым", "дым", "smoke", 8260, 34)]
# picture, x, ground y, scale, mirrored
DECOR = [
    ("tree", 640, 450, 1.0, False), ("bush", 900, 450, .7, False), ("mushrooms", 1330, 450, .6, False),
    ("bush", 1700, 450, 1.0, True), ("ruin", 2130, 450, 1.0, False), ("tree", 2400, 450, .8, True),
    ("bush", 2660, 450, .8, False), ("tree", 2980, 450, 1.0, False), ("mushrooms", 3830, 450, .6, True),
    ("tree", 4300, 310, .9, False), ("bush", 4130, 310, .6, False),
    ("mushrooms", 5250, 640, .7, False), ("mushrooms", 5820, 640, .55, True), ("bush", 6150, 640, .6, False),
    ("tree", 6650, 450, 1.0, False), ("bush", 7420, 450, .7, True), ("ruin", 7780, 450, .9, True),
    ("mushrooms", 8120, 450, .6, False), ("tree", 8450, 450, .8, True), ("bush", 8800, 450, .8, False),
    ("tree", 9320, 310, .9, True), ("tree", 5250, 112, .8, False), ("bush", 5560, 140, .7, False), ("bush", 3580, 156, .6, True),
    ("ruin", 9880, 450, 1.15, False), ("bush", 9780, 450, .7, False),
]
SIGNS = [(380, 450), (9690, 450)]
FALLS_X = 7080


def write_scene(art):
    base = "res://levels/level1/"
    scripts = {"layout": "layout/layout", "ground": "layout/ground", "platform": "training/platform",
               "star": "training/star", "obstacle": "training/obstacle", "checkpoint": "world/checkpoint"}
    textures = {**{n: f"layout/{n}" for n in ("falls", "tree", "bush", "ruin", "tunnel", "deep", "pit")},
                **{n: f"training/{n}" for n in ("platform", "sign", "star", "brambles", "smoke")},
                **{n: f"world/{n}" for n in ("wood", "boulder", "stump", "mushrooms")}}
    pics = {n: Image.open(LEVEL / f"{p}.png") for n, p in textures.items()}
    lines = [f"[gd_scene load_steps={len(scripts) + len(textures) + 2} format=3]", ""]
    for key, path in scripts.items():
        lines.append(f'[ext_resource type="Script" path="{base}{path}.gd" id="s_{key}"]')
    lines.append('[ext_resource type="Script" path="res://enemies/blot.gd" id="s_blot"]')
    for name, path in textures.items():
        lines.append(f'[ext_resource type="Texture2D" path="{base}{path}.png" id="{name}"]')
    lines += ["", '[node name="Уровень" type="Node2D"]', 'script = ExtResource("s_layout")', f"length = {LENGTH}.0"]

    def node(name, parent, kind, *extra):
        lines.extend(["", f'[node name="{name}" type="{kind}" parent="{parent}"]', *extra])

    def group(name):
        node(name, ".", "Node2D")

    def at(x, y):
        return f"position = Vector2({x}, {y})"

    def picture(texture, ox, oy, *extra):
        return [f'texture = ExtResource("{texture}")', "centered = false", f"offset = Vector2({ox}, {oy})", *extra]

    def standing(texture, *extra, frames=1, sink=6):
        im = pics[texture]
        return picture(texture, -(im.width // frames // 2), -im.height + sink, *extra)

    group("Задник")
    node("Глубина", "Задник", "Sprite2D", at(-40, 520), *picture("deep", 0, 0), f"scale = Vector2({(LENGTH + 80) / 16}, 1)")
    node("Тоннель", "Задник", "Sprite2D", at(4860, 360), *picture("tunnel", 0, 0))
    node("Водопад", "Задник", "Sprite2D", at(FALLS_X, 486), *standing("falls", "hframes = 8", frames=8, sink=0))
    for i, (a, b) in enumerate(PITS):
        node(f"Яма{i + 1}", "Задник", "Sprite2D", at(a, 500), *picture("pit", 0, 0, "hframes = 4"),
             f"scale = Vector2({(b - a) / 160}, 1)")
    group("Декор")                              # behind the earth, so roots sit in the grass
    for i, (name, x, y, size, mirrored) in enumerate(DECOR):
        node(f"{name}_{i + 1}", "Декор", "Sprite2D", at(x, y), *standing(name, f"scale = Vector2({size}, {size})",
             *(["flip_h = true"] if mirrored else []), sink=8))
    for i, (x, y) in enumerate(SIGNS):
        node(f"Табличка{i + 1}", "Декор", "Sprite2D", at(x, y), *standing("sign"))
    group("Земля")
    for name, slide, points in GROUND:
        flat = ", ".join(f"{x}, {y}" for x, y in points)
        node(name, "Земля", "Polygon2D", 'script = ExtResource("s_ground")', f"polygon = PackedVector2Array({flat})",
             *(["slide = true"] if slide else []))
    group("Уступы")
    for i, (kind, x, y, half, grab) in enumerate(ISLETS):
        im = pics[kind]
        top = wd.top_row(im.convert("RGBA"), 6 if kind == "wood" else (4 if kind != "platform" else 2))
        if kind in ("boulder", "stump"):
            y = 450 - im.height + 6 + top
        node(f"{kind}_{i + 1}", "Уступы", "Sprite2D", at(x, y), *picture(kind, -(im.width // 2), -top),
             'script = ExtResource("s_platform")', f"half_width = {half}.0", *([] if grab else ["grab = false"]))
    group("Преграды")
    for name, kind, texture, x, half in WALLS:
        extra = ['script = ExtResource("s_obstacle")', f'kind = "{kind}"', f"half_width = {half}.0"]
        if kind == "дым":
            node(name, "Преграды", "Sprite2D", at(x, 450), *picture(texture, -48, -pics[texture].height + 4), "hframes = 12", *extra)
        else:
            node(name, "Преграды", "Sprite2D", at(x, 450),
                 *picture(texture, -(pics[texture].width // 2), -pics[texture].height - 62), *extra)
    group("Осколки")
    for i, (x, y) in enumerate(STARS):
        node(f"Осколок{i + 1}", "Осколки", "Sprite2D", at(x, y), *picture("star", -12, -12), 'script = ExtResource("s_star")')
    group("Чекпоинты")                          # invisible: she wakes at the last one passed
    for i, (x, y) in enumerate(CHECKPOINTS):
        node(f"Точка{i + 1}", "Чекпоинты", "Sprite2D", at(x, y), 'script = ExtResource("s_checkpoint")')
    group("Враги")
    for i, (x, y) in enumerate(BLOTS):
        node(f"Клякса{i + 1}", "Враги", "Node2D", at(x, y), "scale = Vector2(1.5, 1.5)", 'script = ExtResource("s_blot")')
    (OUT / "layout.tscn").write_text("\n".join(lines) + "\n", encoding="utf-8")


def preview(art):
    """A flat drawing of the whole level for checking the layout, in two rows."""
    world = Image.new("RGBA", (LENGTH, 720), (58, 52, 124, 255))
    text = (OUT / "layout.tscn").read_text(encoding="utf-8")
    import re
    paths = {m[2]: m[1] for m in re.finditer(r'type="Texture2D" path="res://([^"]+)" id="(\w+)"', text)}
    for block in text.split("\n\n"):
        poly = re.search(r"polygon = PackedVector2Array\(([^)]*)\)", block)
        if poly:
            n = [int(v) for v in poly[1].split(",")]
            points = list(zip(n[::2], n[1::2]))
            mask = Image.new("L", world.size, 0)
            ImageDraw.Draw(mask).polygon(points, fill=255)
            fill = Image.new("RGBA", world.size)
            for x in range(0, LENGTH, 384):
                for y in range(0, 720, 384):
                    fill.paste(art["earth"], (x, y))
            world.paste(fill, (0, 0), mask)
            for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
                ImageDraw.Draw(world).line((ax, ay, bx, by), fill=(20, 12, 28), width=3)
                if bx > ax and abs(by - ay) <= (bx - ax) * 1.6:
                    for x in range(ax, bx):
                        y = ay + (by - ay) * (x - ax) // (bx - ax)
                        strip = art["grass"].crop((x % 2058, 0, x % 2058 + 1, 34))
                        world.alpha_composite(strip, (x, max(0, y - 14))) if 0 <= x < LENGTH else None
            continue
        position = re.search(r"position = Vector2\((-?\d+), (-?\d+)\)", block)
        texture = re.search(r'texture = ExtResource\("(\w+)"\)', block)
        if not (position and texture):
            continue
        im = Image.open(ROOT / paths[texture[1]]).convert("RGBA")
        frames = re.search(r"hframes = (\d+)", block)
        if frames:
            im = im.crop((0, 0, im.width // int(frames[1]), im.height))
        ox, oy = [int(v) for v in re.search(r"offset = Vector2\((-?\d+), (-?\d+)\)", block).groups()]
        scale = re.search(r"scale = Vector2\(([\d.]+), ([\d.]+)\)", block)
        if "flip_h" in block:
            im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        if scale:
            sx, sy = float(scale[1]), float(scale[2])
            im = im.resize((round(im.width * sx), round(im.height * sy)), Image.Resampling.NEAREST)
            ox, oy = ox * sx, oy * sy
        x, y = int(position[1]) + round(ox), int(position[2]) + round(oy)
        world.alpha_composite(im, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))
    half = LENGTH // 2
    out = Image.new("RGBA", (half, 1440))
    out.paste(world.crop((0, 0, half, 720)), (0, 0))
    out.paste(world.crop((half, 0, LENGTH, 720)), (0, 720))
    out.convert("RGB").resize((2000, 576), Image.Resampling.LANCZOS).save(ROOT / "preview" / "layout.png")


if __name__ == "__main__":
    made = pictures()
    if "--scene" in sys.argv:
        write_scene(made)
    preview(made)
