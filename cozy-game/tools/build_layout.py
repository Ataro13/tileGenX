#!/usr/bin/env python3
"""The shape of level 1: ground, tunnels, slides, platforms and everything on them.

    python3 tools/build_layout.py                   # redraw the pictures
    python3 tools/build_layout.py --scene --force   # ALSO rewrite layout.tscn

layout.tscn is painted and edited by hand in Godot. --scene throws those edits away.

Needs numpy and Pillow.
"""
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
import build_level as lv
import build_tiles as tl
import build_world as wd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source" / "layout"
LEVEL = ROOT / "levels" / "level1"
OUT = LEVEL / "layout"
LENGTH = 10016
T = 32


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
    earth = Image.open(SRC / "earth.png").convert("RGB").resize((384, 384), Image.Resampling.LANCZOS)
    earth = earth.point(lambda v: min(255, int(v * 1.18)))
    art = {"earth": lv.pixels(earth, (384, 384), 48),
           # the grass of the old painted ground: its surface is 14 rows down
           "grass": Image.open(LEVEL / "objects" / "ground.png").convert("RGBA").crop((0, 0, 2058, 34)),
           # everything is sized against Lumi, who is about 90 px tall
           "falls": falls(), "tree": cut("tree", height=350), "bush": cut("bush", width=200),
           "ruin": cut("ruin", height=290)}
    for name, im in art.items():
        im.save(OUT / f"{name}.png")
    return art


# --- the level ---------------------------------------------------------------
# In cells of 32 px. Row r starts at y = r * 32 + 2, so row 14 is the ground (y 450)
# and one step up is one row. BOTTOM rows go to 25.
DEEP = 26


def cells():
    """The painted layers: {(column, row): tile name}."""
    ground, back, water = {}, {}, {}

    def block(a, b, top, bottom=DEEP):
        for c in range(a, b):
            for r in range(top, bottom):
                ground[c, r] = "ground"

    def slope(c, r, name, slide):
        ground[c, r] = ("slope", name, slide)
        for below in range(r + 1, DEEP):
            ground[c, below] = "ground"

    # home, with a little hill
    block(-2, 77, 14)
    block(31, 38, 13)
    for c, name in ((29, "up1"), (30, "up2"), (38, "down1"), (39, "down2")):
        slope(c, 13, name, False)
    # steps up and the long slide down into the tunnel
    block(81, 123, 14)
    block(123, 128, 12)
    block(128, 141, 10)
    for i in range(20):
        slope(141 + i, 10 + i // 2, "down1" if i % 2 == 0 else "down2", True)
    block(161, 195, 20)
    block(195, 200, 18)
    block(200, 205, 16)
    block(205, 234, 14)
    # smoke and the last hill
    block(241, 267, 14)
    block(272, 278, 14)
    block(278, 283, 12)
    block(283, 292, 10)
    for i in range(8):
        slope(292 + i, 10 + i // 2, "down1" if i % 2 == 0 else "down2", True)
    block(300, 313, 14)
    # the low burrow: only a roll fits under it
    for c in range(106, 117):
        inset = max(0, 3 - (c - 105), 3 - (117 - c))
        for r in range(5 + inset, 12):
            ground[c, r] = "ground"
    # the roof of the tunnel, a hill of its own
    for a, b, top, bottom in ((152, 156, 7, 12), (156, 160, 5, 12), (160, 168, 3, 13), (168, 176, 3, 15),
                              (176, 184, 5, 15), (184, 192, 7, 15)):
        block(a, b, top, bottom)
    # cave wall: under the roof, and in the trench below ground level (also behind slopes)
    for c in range(141, 205):
        for r in range(11, 21):
            under_roof = 152 <= c < 192
            solid = ground.get((c, r)) == "ground"
            if not solid and (under_roof or r >= 14):
                back[c, r] = ("wall",)
    for a, b in ((77, 81), (234, 241), (267, 272)):
        for c in range(a, b):
            for r in range(15, DEEP):
                water[c, r] = 0 if r == 15 else 1
    return ground, back, water


def tile_data(ground, back, water, tiles):
    """Godot's compact form of a painted layer, with the autotile chosen for every cell."""
    where = {t["name"]: t["at"] for t in tiles}
    variants = {}
    for t in tiles:
        if t["name"][0] == "ground":
            variants.setdefault(t["name"][1], []).append(t["at"])

    def pack(cells_of_layer):
        out = [0, 0]
        for (c, r), (source, x, y) in sorted(cells_of_layer.items()):
            out += list(struct.pack("<hhHHHH", c, r, source, x, y, 0))
        return ", ".join(str(v) for v in out)

    picked = {}
    steps = ((tl.N, 0, -1), (tl.E, 1, 0), (tl.S, 0, 1), (tl.W, -1, 0),
             (tl.NE, 1, -1), (tl.SE, 1, 1), (tl.SW, -1, 1), (tl.NW, -1, -1))
    for (c, r), name in ground.items():
        if name == "ground":
            mask = 0
            for bit, dx, dy in steps:
                if (c + dx, r + dy) in ground or r + dy >= DEEP or not -2 <= c + dx < 313:
                    mask |= bit
            choice = variants[tl.tidy(mask)]
            picked[c, r] = (0, *choice[(c * 7 + r * 3) % len(choice)])
        else:
            picked[c, r] = (0, *where[name])
    return (pack({k: (0, *where[v]) for k, v in back.items()}), pack(picked),
            pack({k: (1, v, 0) for k, v in water.items()}))


# islets: kind, x, y of the top, half width, can be grabbed by its edge
ISLETS = [
    ("boulder", 760, 0, 44, False), ("platform", 1450, 385, 62, False), ("platform", 1590, 318, 62, False),
    ("stump", 2080, 0, 34, False), ("platform", 2230, 372, 62, False),
    ("boulder", 2800, 0, 44, False), ("platform", 4200, 250, 62, False), ("platform", 4380, 222, 62, False),
    # the waterfall: too high to jump onto, so she has to catch the edge
    ("wood", 6850, 300, 75, True), ("wood", 7080, 262, 75, True), ("wood", 7310, 300, 75, True),
    ("wood", 7600, 414, 46, False),
    ("platform", 7900, 385, 62, False), ("platform", 8050, 320, 62, False), ("platform", 8620, 404, 40, False),
]
STARS = [(540, 410), (760, 350), (1060, 370), (1160, 370), (1450, 345), (1590, 275), (2230, 330), (2528, 350),
         (2800, 350), (3300, 410), (3575, 420), (4025, 335), (4200, 205), (4380, 178), (4700, 370), (4950, 495),
         (5400, 600), (5550, 600), (5900, 600), (6320, 530), (6850, 255), (7080, 218), (7310, 255), (7600, 360),
         (8050, 275), (8420, 410), (8620, 350), (9200, 275), (9550, 350)]
BLOTS = [(1900, 450), (2340, 450), (3865, 450), (5700, 642), (7300, 450), (7950, 450), (8450, 450), (9180, 322)]
CHECKPOINTS = [(2640, 450), (3860, 450), (5250, 642), (6620, 450), (7760, 450), (8736, 450)]
WALLS = [("Колючки", "колючки", "brambles", 3150, 66), ("Дым", "дым", "smoke", 8260, 34)]
# picture, x, ground y, scale, mirrored
DECOR = [
    ("tree", 660, 450, 1.0, False), ("bush", 900, 450, .8, False), ("mushrooms", 1330, 450, .8, False),
    ("bush", 1720, 450, 1.0, True), ("ruin", 2140, 450, 1.0, False), ("tree", 2400, 450, .85, True),
    ("bush", 2690, 450, .85, False), ("tree", 3010, 450, 1.0, False), ("mushrooms", 3830, 450, .8, True),
    ("tree", 4320, 322, .8, False), ("bush", 4150, 322, .6, False),
    ("mushrooms", 5300, 642, .9, False), ("mushrooms", 5820, 642, .7, True), ("bush", 6150, 642, .6, False),
    ("tree", 6520, 514, .9, False), ("bush", 7420, 450, .8, True), ("ruin", 7820, 450, .95, True),
    ("mushrooms", 8130, 450, .8, False), ("tree", 8460, 450, .9, True), ("bush", 8800, 450, .8, False),
    ("tree", 9260, 322, .9, True), ("ruin", 9880, 450, 1.1, False), ("bush", 9740, 450, .8, False),
    ("tree", 5250, 98, .6, False), ("bush", 5560, 98, .7, False), ("bush", 3580, 162, .6, True),
]
SIGNS = [(380, 450), (9690, 450)]
FALLS_X = 7080


def write_scene(art, tiles):
    base = "res://levels/level1/"
    scripts = {"layout": "layout/layout", "platform": "training/platform",
               "star": "training/star", "obstacle": "training/obstacle", "checkpoint": "world/checkpoint"}
    textures = {**{n: f"layout/{n}" for n in ("falls", "tree", "bush", "ruin")},
                **{n: f"training/{n}" for n in ("platform", "sign", "star", "brambles", "smoke")},
                **{n: f"world/{n}" for n in ("wood", "boulder", "stump", "mushrooms")}}
    pics = {n: Image.open(LEVEL / f"{p}.png") for n, p in textures.items()}
    back, ground, water = tile_data(*cells(), tiles)
    lines = [f"[gd_scene load_steps={len(scripts) + len(textures) + 4} format=3]", ""]
    for key, path in scripts.items():
        lines.append(f'[ext_resource type="Script" path="{base}{path}.gd" id="s_{key}"]')
    lines.append('[ext_resource type="Script" path="res://enemies/blot.gd" id="s_blot"]')
    lines.append(f'[ext_resource type="TileSet" path="{base}tiles/tiles.tres" id="tileset"]')
    lines.append(f'[ext_resource type="Material" path="{base}tiles/material.tres" id="paint"]')
    for name, path in textures.items():
        lines.append(f'[ext_resource type="Texture2D" path="{base}{path}.png" id="{name}"]')
    lines += ["", '[node name="Уровень" type="Node2D"]', 'script = ExtResource("s_layout")']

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

    def layer(name, data, *extra):
        node(name, ".", "TileMapLayer", "position = Vector2(0, 2)", 'material = ExtResource("paint")',
             f"tile_map_data = PackedByteArray({data})", 'tile_set = ExtResource("tileset")', *extra)

    layer("Фон", back)
    group("Задник")
    node("Водопад", "Задник", "Sprite2D", at(FALLS_X, 466), *picture("falls", -pics["falls"].width // 8,
         -pics["falls"].height // 2, "hframes = 4", "vframes = 2"))
    group("Декор")                              # behind the earth, so roots sit in the grass
    for i, (name, x, y, size, mirrored) in enumerate(DECOR):
        node(f"{name}_{i + 1}", "Декор", "Sprite2D", at(x, y), *standing(name, f"scale = Vector2({size}, {size})",
             "modulate = Color(0.86, 0.88, 0.96, 1)", *(["flip_h = true"] if mirrored else []), sink=8))
    for i, (x, y) in enumerate(SIGNS):
        node(f"Табличка{i + 1}", "Декор", "Sprite2D", at(x, y), *standing("sign"))
    layer("Земля", ground)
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
        node(f"Клякса{i + 1}", "Враги", "Node2D", at(x, y), 'script = ExtResource("s_blot")')
    layer("Вода", water, "z_index = 2")         # in front of Lumi, so she sinks into it
    (OUT / "layout.tscn").write_text("\n".join(lines) + "\n", encoding="utf-8")


def preview(art, sheet, tiles):
    """A flat drawing of the freshly built level, in two rows, for checking the layout."""
    import re
    height = 802
    world = Image.new("RGBA", (LENGTH, height), (58, 52, 124, 255))
    text = (OUT / "layout.tscn").read_text(encoding="utf-8")
    paths = {m[2]: m[1] for m in re.finditer(r'type="Texture2D" path="res://([^"]+)" id="(\w+)"', text)}
    water = tl.water_sheet()
    fills = {250: art["earth"], 249: Image.open(tl.OUT / "wall.png").convert("RGBA"),
             248: Image.new("RGBA", (32, 32), (60, 160, 184, 255)), 247: Image.new("RGBA", (32, 32), (30, 86, 130, 255))}
    fill_arrays = {}
    for key, im in fills.items():
        a = np.array(im.convert("RGBA"))
        fill_arrays[key] = np.tile(a, (height // a.shape[0] + 1, LENGTH // a.shape[1] + 1, 1))[:height, :LENGTH]

    def paint(block):
        data = bytes(int(v) for v in re.search(r"PackedByteArray\(([^)]*)\)", block)[1].split(","))
        canvas = Image.new("RGBA", world.size)
        cellsof = sorted((struct.unpack("<hhHHHH", data[i:i + 12]) for i in range(2, len(data), 12)), key=lambda c: c[1])
        for c, r, source, ax, ay, _ in cellsof:
            x, y = c * T, r * T + 2
            if source == 0:
                im, y = sheet.crop((ax * T, ay * tl.H, ax * T + T, ay * tl.H + tl.H)), y - tl.TOP
            else:
                im = water.crop((ax * T, 0, ax * T + T, T))
            if 0 <= x < LENGTH:
                canvas.alpha_composite(im, (x, max(0, y)), (0, max(0, -y)))
        a = np.array(canvas)
        for key, fill in fill_arrays.items():
            mask = a[..., 3] == key
            a[mask] = fill[mask]
        world.alpha_composite(Image.fromarray(a))

    for block in text.split("\n\n"):
        if "tile_map_data" in block:
            paint(block)
            continue
        position = re.search(r"position = Vector2\((-?\d+), (-?\d+)\)", block)
        texture = re.search(r'texture = ExtResource\("(\w+)"\)', block)
        if not (position and texture):
            continue
        im = Image.open(ROOT / paths[texture[1]]).convert("RGBA")
        frames = re.search(r"hframes = (\d+)", block)
        rows = re.search(r"vframes = (\d+)", block)
        if frames:
            im = im.crop((0, 0, im.width // int(frames[1]), im.height // (int(rows[1]) if rows else 1)))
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
    out = Image.new("RGBA", (half, height * 2))
    out.paste(world.crop((0, 0, half, height)), (0, 0))
    out.paste(world.crop((half, 0, LENGTH, height)), (0, height))
    out.convert("RGB").resize((2000, round(height * 2 * 2000 / half)), Image.Resampling.LANCZOS).save(ROOT / "preview" / "layout.png")
    return world


if __name__ == "__main__":
    made = pictures()
    sheet, tiles = tl.build()
    if "--scene" in sys.argv:
        if (OUT / "layout.tscn").exists() and "--force" not in sys.argv:
            sys.exit("layout.tscn exists and may hold hand edits; add --force to overwrite it")
        write_scene(made, tiles)
        preview(made, sheet, tiles)
