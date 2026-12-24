#!/usr/bin/env python3
"""The tile set of level 1: ground with autotiling, slopes, ledges, cave wall, water.

    python3 tools/build_tiles.py        # safe to run: it does not touch any level

Needs numpy and Pillow. The big textures (earth, cave wall) are not stored in the
tiles: a tile only marks where they go, and tiles.gdshader paints them by the place
in the world, so large walls never show a repeating 32 px pattern.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
LEVEL = ROOT / "levels" / "level1"
OUT = LEVEL / "tiles"
T, H = 32, 64                    # a cell, and the picture of a ground tile (16 px above and below)
TOP = 16                         # where the cell starts inside its picture
COLS = 8
INK = (20, 12, 28, 255)
# marker colours: the alpha tells the shader what to paint there
EARTH, WALL = (92, 62, 44, 250), (52, 44, 66, 249)
WATER_TOP, WATER = (70, 170, 190, 248), (38, 100, 140, 247)

N, E, S, W, NE, SE, SW, NW = (1 << i for i in range(8))
BITS = [(N, "top_side"), (E, "right_side"), (S, "bottom_side"), (W, "left_side"),
        (NE, "top_right_corner"), (SE, "bottom_right_corner"), (SW, "bottom_left_corner"), (NW, "top_left_corner")]


def tidy(mask):
    """A corner only matters when both sides next to it are ground."""
    for corner, a, b in ((NE, N, E), (SE, S, E), (SW, S, W), (NW, N, W)):
        if not (mask & a and mask & b):
            mask &= ~corner
    return mask


BLOB = sorted({tidy(m) for m in range(256)})          # the 47 tiles of a full autotile
# name: (depth of the surface at the left and right edge of the cell)
SLOPES = [("down1", 0, 16), ("down2", 16, 32), ("up1", 32, 16), ("up2", 16, 0), ("down45", 0, 32), ("up45", 32, 0)]

grass = Image.open(LEVEL / "layout" / "grass.png").convert("RGBA")   # its surface is 14 rows down


def grass_slice(start, width=T):
    return grass.crop((start, 0, start + width, 34))


def roots(d, seed, y):
    rng = np.random.default_rng(seed)
    for x in (5, 18):
        x += int(rng.integers(0, 8))
        hang = int(rng.integers(4, 13))
        d.line((x, y - 3, x + 2, y + hang), fill=INK, width=4)
        d.line((x, y - 3, x + 2, y + hang), fill=(122, 82, 48, 255), width=2)


def side(d, x, step, seed):
    """A mossy, lumpy wall edge; step is +1 for the left side, -1 for the right."""
    rng = np.random.default_rng(seed)
    d.line((x, TOP, x, TOP + T - 1), fill=INK, width=1)
    d.line((x + step, TOP, x + step, TOP + T - 1), fill=INK, width=1)
    d.line((x + step * 2, TOP, x + step * 2, TOP + T - 1), fill=(128, 90, 56, 255), width=1)
    for y in range(TOP + 3, TOP + T - 4, 10):
        y += int(rng.integers(0, 4))
        colour = (86, 132, 52, 255) if rng.random() < .5 else (110, 96, 100, 255)
        d.ellipse(sorted([x + step, x + step * 6])[:1] + [y] + sorted([x + step, x + step * 6])[1:] + [y + 5],
                  fill=colour, outline=INK)


def ground_tile(mask, variant=0):
    im = Image.new("RGBA", (T, H))
    d = ImageDraw.Draw(im)
    d.rectangle((0, TOP, T - 1, TOP + T - 1), fill=EARTH)
    seed = mask * 3 + variant
    if not mask & S:
        d.rectangle((0, TOP + T - 3, T - 1, TOP + T - 1), fill=(52, 30, 30, 255))
        d.line((0, TOP + T - 1, T - 1, TOP + T - 1), fill=INK)
        roots(d, seed, TOP + T)
    if not mask & W:
        side(d, 0, 1, seed)
    if not mask & E:
        side(d, T - 1, -1, seed + 1)
    # inner corners: the earth turns round a hole
    for corner, a, b, x, y in ((NW, N, W, 0, TOP), (NE, N, E, T - 7, TOP), (SW, S, W, 0, TOP + T - 7), (SE, S, E, T - 7, TOP + T - 7)):
        if mask & a and mask & b and not mask & corner:
            d.rectangle((x, y, x + 6, y + 6), fill=INK)
            inner = (110, 190, 50, 255) if a == N else (128, 90, 56, 255)
            d.rectangle((x + (0 if x == 0 else 2), y + (0 if y == TOP else 2), x + (4 if x == 0 else 6), y + (4 if y == TOP else 6)), fill=inner)
    if not mask & N:
        im.alpha_composite(grass_slice(64 + variant * 517 + (mask % 5) * 96), (0, TOP - 14))
        a = np.array(im)
        for flag, xs in ((W, range(0, 6)), (E, range(T - 6, T))):
            if not mask & flag:                        # round the end of the lawn
                for x in xs:
                    k = x if flag == W else T - 1 - x
                    cut = 6 - int(round((36 - (6 - k) ** 2) ** .5))
                    a[: TOP + cut, x] = 0
                    a[TOP + cut: TOP + cut + 2, x] = INK
        im = Image.fromarray(a)
    return im


def slope_tile(left, right, slide):
    a = np.zeros((H, T, 4), np.uint8)
    strip = np.array(grass_slice(900))
    for x in range(T):
        top = TOP + round(left + (right - left) * (x + .5) / T)
        a[top: TOP + T, x] = EARTH
        column = strip[:, x].copy()
        solid = column[:, 3] > 0
        if slide:                                      # wet and blue: slippery
            column[solid, :3] = (column[solid, :3] * (.55, .95, 1.0) + (20, 40, 110)).clip(0, 255)
        for y in range(34):
            at = top - 14 + y
            if 0 <= at < H and column[y, 3] > 0 and at < TOP + T + 2:
                a[at, x] = column[y]
        if slide and (x + left) % 16 < 9:
            a[top + 2: top + 4, x] = (220, 250, 255, 255)
    return Image.fromarray(a)


def ledge_tile(kind, part):
    """A one-way platform: she jumps up through it and stands on top."""
    im = Image.new("RGBA", (T, H))
    d = ImageDraw.Draw(im)
    x0, x1 = (3 if part == 0 else 0), (T - 4 if part == 2 else T - 1)
    if kind == "wood":
        d.rectangle((x0, TOP, x1, TOP + 10), fill=(150, 96, 52, 255), outline=None)
        for y, colour in ((0, INK), (1, (214, 160, 92, 255)), (2, (190, 132, 74, 255)), (6, (104, 62, 40, 255)), (10, INK)):
            d.line((x0, TOP + y, x1, TOP + y), fill=colour)
        d.line((15, TOP + 2, 15, TOP + 9), fill=(104, 62, 40, 255))
        d.point([(5, TOP + 4), (26, TOP + 4)], fill=INK)
        if part != 1:
            x = 8 if part == 0 else T - 9
            d.line((x, TOP + 10, x + (9 if part == 0 else -9), TOP + 24), fill=INK, width=5)
            d.line((x, TOP + 10, x + (9 if part == 0 else -9), TOP + 24), fill=(128, 80, 46, 255), width=3)
        for x in (x0, x1):
            if part != 1 and (x == x0) == (part == 0):
                d.line((x, TOP, x, TOP + 10), fill=INK)
    else:
        d.rounded_rectangle((x0 - (8 if part else 0), TOP, x1 + (8 if part < 2 else 0), TOP + 16), 7, fill=EARTH, outline=INK, width=2)
        roots(d, part + 5, TOP + 15)
        im.alpha_composite(grass_slice(1400 + part * 40, x1 - x0 + 1), (x0, TOP - 14))
    return im


def atlas():
    """Returns the picture and the list of tiles with their data."""
    tiles = []
    for mask in BLOB:
        variants = 3 if not mask & N and mask & E and mask & W else 1
        for v in range(variants):
            tiles.append({"im": ground_tile(mask, v), "kind": 0, "mask": mask, "left": 0, "right": 0,
                          "slide": False, "weight": 1.0, "name": ("ground", mask, v)})
    for slide in (False, True):
        for name, left, right in SLOPES:
            # slopes count as ground for their neighbours, but autotiling never picks them
            mask = S | (W if left < right or left == 0 else 0) | (E if right < left or right == 0 else 0)
            tiles.append({"im": slope_tile(left, right, slide), "kind": 0, "mask": mask, "left": left, "right": right,
                          "slide": slide, "weight": 0.0, "name": ("slope", name, slide)})
    for kind in ("wood", "grass"):
        for part in range(3):
            tiles.append({"im": ledge_tile(kind, part), "kind": 1, "mask": None, "left": 0, "right": 0,
                          "slide": False, "weight": 1.0, "name": ("ledge", kind, part)})
    wall = Image.new("RGBA", (T, H))
    ImageDraw.Draw(wall).rectangle((0, TOP, T - 1, TOP + T - 1), fill=WALL)
    tiles.append({"im": wall, "kind": 3, "mask": None, "left": 0, "right": 0, "slide": False, "weight": 1.0, "name": ("wall",)})
    sheet = Image.new("RGBA", (COLS * T, (len(tiles) + COLS - 1) // COLS * H))
    for i, tile in enumerate(tiles):
        tile["at"] = (i % COLS, i // COLS)
        sheet.paste(tile["im"], (tile["at"][0] * T, tile["at"][1] * H))
    return sheet, tiles


def water_sheet():
    sheet = Image.new("RGBA", (T * 2, T))
    d = ImageDraw.Draw(sheet)
    d.rectangle((0, 0, T - 1, T - 1), fill=WATER_TOP)
    d.rectangle((T, 0, T * 2 - 1, T - 1), fill=WATER)
    return sheet


def tile_set(tiles):
    lines = ['[gd_resource type="TileSet" load_steps=5 format=3]', "",
             '[ext_resource type="Texture2D" path="res://levels/level1/tiles/ground.png" id="ground"]',
             '[ext_resource type="Texture2D" path="res://levels/level1/tiles/water.png" id="water"]', "",
             '[sub_resource type="TileSetAtlasSource" id="ground_source"]', 'resource_name = "Земля"',
             'texture = ExtResource("ground")', f"texture_region_size = Vector2i({T}, {H})"]
    for tile in tiles:
        k = f"{tile['at'][0]}:{tile['at'][1]}/0"
        lines.append(f"{k} = 0")
        if tile["mask"] is not None:
            lines += [f"{k}/terrain_set = 0", f"{k}/terrain = 0"]
            lines += [f"{k}/terrains_peering_bit/{name} = 0" for bit, name in BITS if tile["mask"] & bit]
        if tile["weight"] != 1.0:
            lines.append(f"{k}/probability = {tile['weight']}")
        lines += [f"{k}/custom_data_0 = {tile['kind']}", f"{k}/custom_data_1 = {float(tile['left'])}",
                  f"{k}/custom_data_2 = {float(tile['right'])}", f"{k}/custom_data_3 = {str(tile['slide']).lower()}"]
    lines += ["", '[sub_resource type="TileSetAtlasSource" id="water_source"]', 'resource_name = "Вода"',
              'texture = ExtResource("water")', f"texture_region_size = Vector2i({T}, {T})"]
    for x, bits in ((0, ("right_side", "bottom_side", "left_side")), (1, ("top_side", "right_side", "bottom_side", "left_side"))):
        k = f"{x}:0/0"
        lines += [f"{k} = 0", f"{k}/terrain_set = 1", f"{k}/terrain = 0"]
        lines += [f"{k}/terrains_peering_bit/{name} = 0" for name in bits]
        lines.append(f"{k}/custom_data_0 = 2")
    lines += ["", "[resource]", f"tile_size = Vector2i({T}, {T})",
              "terrain_set_0/mode = 0", 'terrain_set_0/terrain_0/name = "Земля"',
              "terrain_set_0/terrain_0/color = Color(0.45, 0.8, 0.25, 1)",
              "terrain_set_1/mode = 2", 'terrain_set_1/terrain_0/name = "Вода"',
              "terrain_set_1/terrain_0/color = Color(0.2, 0.7, 0.9, 1)"]
    for i, (name, kind) in enumerate((("kind", 2), ("left", 3), ("right", 3), ("slide", 1))):
        lines += [f'custom_data_layer_{i}/name = "{name}"', f"custom_data_layer_{i}/type = {kind}"]
    lines += ['sources/0 = SubResource("ground_source")', 'sources/1 = SubResource("water_source")']
    return "\n".join(lines) + "\n"


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    sheet, tiles = atlas()
    sheet.save(OUT / "ground.png")
    water_sheet().save(OUT / "water.png")
    (OUT / "tiles.tres").write_text(tile_set(tiles), encoding="utf-8")
    # the cave wall that the shader paints: the painted cave, dimmed, made to repeat
    cave = Image.open(ROOT / "source" / "world" / "cave.png").convert("RGB").crop((0, 60, 1376, 700))
    half = cave.resize((512, 320), Image.Resampling.LANCZOS)
    wall = Image.new("RGB", (1024, 320))
    wall.paste(half, (0, 0))
    wall.paste(half.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (512, 0))
    tall = Image.new("RGB", (1024, 640))
    tall.paste(wall, (0, 0))
    tall.paste(wall.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (0, 320))
    tall.point(lambda v: int(v * .6)).quantize(64, dither=Image.Dither.NONE).convert("RGB").save(OUT / "wall.png")
    return sheet, tiles


if __name__ == "__main__":
    build()
