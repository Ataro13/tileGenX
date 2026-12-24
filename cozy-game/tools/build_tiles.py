#!/usr/bin/env python3
"""The tile set of level 1: ground, cave wall and water with autotiling, slopes, ledges.

    python3 tools/build_tiles.py        # safe to run: it does not touch any level

Plain 32 x 32 pictures and a standard Godot TileSet: no shaders, no scripts, so the
editor shows exactly what the game shows. Needs numpy and Pillow.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "levels" / "level1" / "tiles"
T = 32
COLS = 8
INK = (20, 12, 28, 255)

N, E, S, W, NE, SE, SW, NW = (1 << i for i in range(8))
BITS = [(N, "top_side"), (E, "right_side"), (S, "bottom_side"), (W, "left_side"),
        (NE, "top_right_corner"), (SE, "bottom_right_corner"), (SW, "bottom_left_corner"), (NW, "top_left_corner")]
STEPS = ((N, 0, -1), (E, 1, 0), (S, 0, 1), (W, -1, 0), (NE, 1, -1), (SE, 1, 1), (SW, -1, 1), (NW, -1, -1))


def tidy(mask):
    """A corner only matters when both sides next to it are ground."""
    for corner, a, b in ((NE, N, E), (SE, S, E), (SW, S, W), (NW, N, W)):
        if not (mask & a and mask & b):
            mask &= ~corner
    return mask


BLOB = sorted({tidy(m) for m in range(256)})          # the 47 tiles of a full autotile
FULL = 255
SLOPES = [("down1", 0, 16), ("down2", 16, 32), ("up1", 32, 16), ("up2", 16, 0), ("down45", 0, 32), ("up45", 32, 0)]


def noise(colours, shares, seed, grain=2):
    """Grainy filling. The same seed gives the same edges, so variants join without seams."""
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(colours), (T // grain, T // grain), p=shares)
    a = np.array([c + (255,) for c in colours], np.uint8)[pick]
    return Image.fromarray(a.repeat(grain, 0).repeat(grain, 1))


def stone(d, rng, box_size, colour, light):
    w, h = box_size
    x, y = int(rng.integers(1, T - w - 1)), int(rng.integers(1, T - h - 1))
    d.ellipse((x, y, x + w, y + h), fill=colour, outline=INK)
    d.line((x + 2, y + 2, x + w // 2 + 1, y + 1), fill=light)


def earth(variant):
    im = noise([(66, 40, 32), (78, 49, 36), (56, 34, 30)], [.5, .3, .2], 1)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(100 + variant)
    if variant % 3 == 1:                  # a root crawling through
        y = int(rng.integers(6, 24))
        points = [(2, y), (11, y + int(rng.integers(-5, 6))), (20, y + int(rng.integers(-5, 6))), (29, y + int(rng.integers(-3, 4)))]
        d.line(points, fill=INK, width=4)
        d.line(points, fill=(134, 90, 52, 255), width=2)
    for _ in range(1 + variant % 3):
        kind = int(rng.integers(0, 3))
        colour, light = [((112, 100, 96, 255), (168, 154, 142, 255)), ((126, 86, 58, 255), (176, 128, 80, 255)),
                         ((78, 112, 52, 255), (138, 176, 74, 255))][kind]
        stone(d, rng, (int(rng.integers(6, 13)), int(rng.integers(5, 10))), colour, light)
    for _ in range(3):                    # crumbs
        x, y = rng.integers(2, T - 3, 2)
        d.rectangle((x, y, x + 1, y + 1), fill=(152, 108, 70, 255))
    return im


def grass_column(x, variant, slide):
    """The colours of one column of turf, from the surface downwards. Repeats every 32 px."""
    wave = np.sin(x / T * 2 * np.pi * 3 + variant)
    depth = 9 + int(round(2 * wave + np.sin(x / T * 2 * np.pi * 7)))
    light, mid, dark = (176, 226, 72), (104, 178, 50), (58, 122, 52)
    if slide:                            # wet and blue: slippery
        light, mid, dark = (206, 248, 255), (88, 190, 214), (42, 112, 156)
    column = []
    for y in range(depth):
        column.append(light if y < 3 else (mid if y < 6 + (x * 7 + variant) % 3 else dark))
    column += [INK[:3]]
    return column


def lay_grass(a, x, top, variant, slide=False):
    for y, colour in enumerate(grass_column(x, variant, slide)):
        if 0 <= top + y < T:
            a[top + y, x] = colour + (255,)


def ground_tile(mask, variant=0):
    im = earth(variant)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(mask * 11 + variant)
    if not mask & S:
        d.rectangle((0, 27, T - 1, T - 1), fill=(46, 26, 30, 255))
        d.line((0, 31, T - 1, 31), fill=INK)
        for x in (6, 17, 26):
            d.line((x, 25, x + int(rng.integers(-2, 3)), 31), fill=(134, 90, 52, 255), width=2)
    for flag, x, step in ((W, 0, 1), (E, T - 1, -1)):
        if not mask & flag:
            d.rectangle(sorted([x, x + step])[:1] + [0] + sorted([x, x + step])[1:] + [T - 1], fill=INK)
            d.line((x + step * 2, 0, x + step * 2, T - 1), fill=(150, 104, 62, 255))
            d.line((x + step * 3, 0, x + step * 3, T - 1), fill=(108, 72, 46, 255))
            y = int(rng.integers(8, 22))
            d.ellipse(sorted([x + step, x + step * 7])[:1] + [y] + sorted([x + step, x + step * 7])[1:] + [y + 6],
                      fill=(78, 112, 52, 255), outline=INK)
    for corner, a_side, b_side, x, y in ((NW, N, W, 0, 0), (NE, N, E, T - 7, 0), (SW, S, W, 0, T - 7), (SE, S, E, T - 7, T - 7)):
        if mask & a_side and mask & b_side and not mask & corner:
            d.rectangle((x, y, x + 6, y + 6), fill=INK)
            inner = (104, 178, 50, 255) if a_side == N else (150, 104, 62, 255)
            d.rectangle((x + (0 if x == 0 else 2), y + (0 if y == 0 else 2), x + (4 if x == 0 else 6), y + (4 if y == 0 else 6)), fill=inner)
    a = np.array(im)
    if not mask & N:
        for x in range(T):
            lay_grass(a, x, 0, variant % 3)
            if (x * 5 + variant * 3) % 11 in (0, 4):     # ragged tips
                a[0, x] = 0
        for flag, xs in ((W, range(0, 6)), (E, range(T - 6, T))):
            if not mask & flag:                          # round the end of the lawn
                for x in xs:
                    k = x if flag == W else T - 1 - x
                    cut = 6 - int(round((36 - (6 - k) ** 2) ** .5))
                    a[:cut, x] = 0
                    a[cut:cut + 2, x] = INK
    return Image.fromarray(a)


def slope_tile(left, right, slide):
    a = np.array(earth(0))
    for x in range(T):
        top = round(left + (right - left) * (x + .5) / T)
        a[:min(top, T), x] = 0
        lay_grass(a, x, top, 0, slide)
        if slide and (x + left) % 16 < 9 and top + 5 < T:
            a[top + 4:top + 6, x] = (232, 252, 255, 255)
    return Image.fromarray(a)


def ledge_tile(kind, part):
    """A one-way platform: she jumps up through it and stands on top."""
    im = Image.new("RGBA", (T, T))
    d = ImageDraw.Draw(im)
    x0, x1 = (2 if part == 0 else 0), (T - 3 if part == 2 else T - 1)
    if kind == "wood":
        for y0, y1, colour in ((0, 0, INK), (1, 2, (214, 160, 92, 255)), (3, 6, (170, 112, 62, 255)),
                               (7, 9, (112, 68, 42, 255)), (10, 10, INK)):
            d.rectangle((x0, y0, x1, y1), fill=colour)
        d.line((15, 2, 15, 9), fill=(104, 62, 40, 255))
        d.point([(5, 4), (26, 4)], fill=INK)
        if part != 1:
            x, dx = (7, 10) if part == 0 else (T - 8, -10)
            d.line((x, 10, x + dx, 26), fill=INK, width=5)
            d.line((x, 10, x + dx, 26), fill=(128, 80, 46, 255), width=3)
            end = x0 if part == 0 else x1
            d.line((end, 0, end, 10), fill=INK)
    else:
        body = np.array(earth(2))
        body[17:] = 0
        for x in range(T):
            if x < x0 or x > x1:
                body[:, x] = 0
                continue
            lay_grass(body, x, 0, part)
            body[15:17, x] = INK
        for flag, edge in ((0, x0), (2, x1)):
            if part == flag:
                body[:, edge] = INK
                body[:3, edge] = 0
        im = Image.fromarray(body)
        d = ImageDraw.Draw(im)
        for x in (7, 22):
            d.line((x, 17, x + 2, 24 + part), fill=(134, 90, 52, 255), width=2)
    return im


def wall_tile(variant):
    """The back wall of a cave: dim rock, with a few ferns and crystals."""
    im = noise([(42, 36, 58), (36, 30, 50), (48, 42, 66)], [.5, .3, .2], 2)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(300 + variant)
    for _ in range(int(rng.integers(1, 3))):
        w, h = int(rng.integers(9, 18)), int(rng.integers(7, 13))
        x, y = int(rng.integers(1, T - w - 1)), int(rng.integers(1, T - h - 1))
        d.rounded_rectangle((x, y, x + w, y + h), 4, fill=(54, 48, 74, 255), outline=(26, 20, 40, 255))
        d.line((x + 3, y + 1, x + w - 4, y + 1), fill=(78, 70, 102, 255))
    if variant == 5:
        for dx, dy in ((-7, -5), (-3, -10), (3, -10), (7, -5)):
            d.line((16, 26, 16 + dx, 26 + dy), fill=(46, 98, 90, 255), width=2)
    if variant == 7:
        for x, y, s in ((11, 24, 7), (17, 21, 10), (22, 25, 5)):
            d.polygon([(x - 2, y), (x, y - s), (x + 2, y)], fill=(86, 196, 204, 255), outline=(30, 70, 96, 255))
    return im


def water_frame(surface, frame, frames=8):
    y, x = np.mgrid[0:T, 0:T]
    x2, y2 = (x // 2) * 2, (y // 2) * 2
    turn = 2 * np.pi
    a = np.zeros((T, T, 4), np.uint8)
    a[...] = (30, 92, 134, 235)
    ripple = np.sin(turn * (x2 / T + frame / frames) + np.sin(turn * y2 / T)) * \
        np.sin(turn * (2 * y2 / T - frame / frames) + np.sin(turn * x2 / T))
    a[ripple > .7] = (58, 140, 170, 235)
    a[ripple < -.8] = (24, 74, 116, 235)
    if surface:
        wave = 6 + np.round(2 * np.sin(turn * (x2 / T + frame / frames)) + np.sin(turn * (2 * x2 / T - frame / frames)))
        a[y < wave + 16] = (52, 136, 168, 235)
        a[y < wave + 8] = (88, 186, 204, 235)
        a[y < wave + 3] = (222, 252, 250, 245)
        a[y < wave] = 0
        a[14:16, (frame * 4 + 3) % T:(frame * 4 + 3) % T + 6] = (190, 244, 244, 245)
    elif frame % 4 < 2:
        sx, sy = (frame * 8 + 5) % 28, 9 + (frame // 4) * 12
        a[sy:sy + 2, sx:sx + 2] = (220, 250, 255, 255)
    return Image.fromarray(a)


def atlas():
    """Returns the picture and the list of tiles with their data."""
    tiles = []

    def add(im, name, kind, mask=None, terrain=0, weight=1.0, left=0, right=0, slide=False):
        tiles.append({"im": im, "name": name, "kind": kind, "mask": mask, "terrain": terrain,
                      "weight": weight, "left": left, "right": right, "slide": slide})

    for mask in BLOB:
        if mask == FULL:                                  # many fillings, picked at random
            for v in range(12):
                add(ground_tile(mask, v), ("ground", mask, v), 0, mask, weight=1.0 if v % 3 == 0 else 0.4)
        else:
            top = not mask & N and mask & E and mask & W
            for v in range(3 if top else 1):
                add(ground_tile(mask, v * 3), ("ground", mask, v), 0, mask)
    for slide in (False, True):
        for name, left, right in SLOPES:
            # slopes count as ground for their neighbours, but autotiling never picks them
            mask = S | (W if left < right or left == 0 else 0) | (E if right < left or right == 0 else 0)
            add(slope_tile(left, right, slide), ("slope", name, slide), 0, mask, weight=0.0,
                left=left, right=right, slide=slide)
    for kind in ("wood", "grass"):
        for part in range(3):
            add(ledge_tile(kind, part), ("ledge", kind, part), 1)
    for v in range(8):
        add(wall_tile(v), ("wall", v), 3, N | E | S | W, terrain=2, weight=1.0 if v < 5 else 0.25)
    sheet = Image.new("RGBA", (COLS * T, (len(tiles) + COLS - 1) // COLS * T))
    for i, tile in enumerate(tiles):
        tile["at"] = (i % COLS, i // COLS)
        sheet.paste(tile["im"], (tile["at"][0] * T, tile["at"][1] * T))
    return sheet, tiles


def water_sheet():
    sheet = Image.new("RGBA", (T * 8, T * 2))
    for row, surface in enumerate((True, False)):
        for frame in range(8):
            sheet.paste(water_frame(surface, frame), (frame * T, row * T))
    return sheet


def tile_set(tiles):
    lines = ['[gd_resource type="TileSet" load_steps=5 format=3]', "",
             '[ext_resource type="Texture2D" path="res://levels/level1/tiles/ground.png" id="ground"]',
             '[ext_resource type="Texture2D" path="res://levels/level1/tiles/water.png" id="water"]', "",
             '[sub_resource type="TileSetAtlasSource" id="ground_source"]', 'resource_name = "Земля"',
             'texture = ExtResource("ground")', f"texture_region_size = Vector2i({T}, {T})"]
    for tile in tiles:
        k = f"{tile['at'][0]}:{tile['at'][1]}/0"
        lines.append(f"{k} = 0")
        if tile["mask"] is not None:
            lines += [f"{k}/terrain_set = {tile['terrain']}", f"{k}/terrain = 0"]
            lines += [f"{k}/terrains_peering_bit/{name} = 0" for bit, name in BITS if tile["mask"] & bit]
        if tile["weight"] != 1.0:
            lines.append(f"{k}/probability = {tile['weight']}")
        lines += [f"{k}/custom_data_0 = {tile['kind']}", f"{k}/custom_data_1 = {float(tile['left'])}",
                  f"{k}/custom_data_2 = {float(tile['right'])}", f"{k}/custom_data_3 = {str(tile['slide']).lower()}"]
    lines += ["", '[sub_resource type="TileSetAtlasSource" id="water_source"]', 'resource_name = "Вода"',
              'texture = ExtResource("water")', f"texture_region_size = Vector2i({T}, {T})"]
    for row, bits in ((0, ("right_side", "bottom_side", "left_side")), (1, ("top_side", "right_side", "bottom_side", "left_side"))):
        a, k = f"0:{row}", f"0:{row}/0"
        lines += [f"{a}/animation_speed = 7.0", f"{a}/animation_frames_count = 8"]
        lines += [f"{a}/animation_frame_{f}/duration = 1.0" for f in range(8)]
        lines += [f"{k} = 0", f"{k}/terrain_set = 1", f"{k}/terrain = 0"]
        lines += [f"{k}/terrains_peering_bit/{name} = 0" for name in bits]
        lines.append(f"{k}/custom_data_0 = 2")
    lines += ["", "[resource]", f"tile_size = Vector2i({T}, {T})"]
    for i, (mode, name, colour) in enumerate(((0, "Земля", "0.45, 0.8, 0.25, 1"), (2, "Вода", "0.2, 0.7, 0.9, 1"),
                                              (2, "Стена пещеры", "0.55, 0.45, 0.8, 1"))):
        lines += [f"terrain_set_{i}/mode = {mode}", f'terrain_set_{i}/terrain_0/name = "{name}"',
                  f"terrain_set_{i}/terrain_0/color = Color({colour})"]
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
    return sheet, tiles


if __name__ == "__main__":
    build()
