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


# --- the pixel art -----------------------------------------------------------
# Every tile is cut out of one and the same picture: the shape of the ground around
# it decides outline, grass and shading for each pixel, and all patterns repeat
# every 32 px. So neighbouring tiles always meet, whatever the autotile picks.
def rgb(text):
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


PAD = 32                       # how much of the neighbourhood is looked at
OUTLINE = rgb("1d1020")
SOIL = {"line": OUTLINE, "lit": rgb("b07a4c"), "rim": rgb("8a5a3c"), "shade": rgb("3a2230"),
        "near": rgb("6b4234"), "deep": rgb("523231"), "speck": rgb("80523a"), "pit": rgb("45292d")}
CAVE = {"line": rgb("17101f"), "lit": rgb("5a5078"), "rim": rgb("453c60"), "shade": rgb("211a30"),
        "near": rgb("332c49"), "deep": rgb("2b253e"), "speck": rgb("3a3252"), "pit": rgb("251f36")}
TURF = [rgb("e4f57a"), rgb("a6dc4e"), rgb("6cb944"), rgb("41914a"), rgb("2a6648")]
ICE = [rgb("f4ffff"), rgb("bdeef6"), rgb("72c8e0"), rgb("3f8fbc"), rgb("2a628f")]

OFFSETS = sorted(((dx, dy) for dx in range(-14, 15) for dy in range(-14, 15) if 0 < dx * dx + dy * dy <= 196),
                 key=lambda o: (o[0] * o[0] + o[1] * o[1], abs(o[1])))


def around(a, dx, dy, fill):
    """a moved so that each place holds the value found at (+dx, +dy) from it."""
    out = np.full(a.shape, fill, a.dtype)
    h, w = a.shape
    out[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)] = a[max(0, dy):h - max(0, -dy), max(0, dx):w - max(0, -dx)]
    return out


def rounded(solid, radius=6):
    """Outer corners become round; inner corners stay."""
    disk = [(dx, dy) for dx in range(-radius, radius + 1) for dy in range(-radius, radius + 1) if dx * dx + dy * dy <= radius * radius + 1]
    big = np.pad(solid, radius + 1, mode="edge")
    core = big.copy()
    for dx, dy in disk:
        core &= around(big, dx, dy, True)
    out = np.zeros_like(big)
    for dx, dy in disk:
        out |= around(core, dx, dy, False)
    return out[radius + 1:-radius - 1, radius + 1:-radius - 1] & solid


# wobble of the walls and the ceiling, one value for every pixel of the 32 px period
WALL_L = [0, 0, 0, 1, 1, 1, 2, 2, 1, 1, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 2, 2, 2, 1, 1, 0, 0, 0, 1, 1, 0]
WALL_R = WALL_L[11:] + WALL_L[:11]
UNDER = [0, 1, 1, 3, 2, 1, 0, 0, 1, 4, 3, 1, 1, 0, 0, 0, 2, 3, 2, 1, 0, 0, 1, 1, 5, 3, 1, 0, 0, 1, 2, 1]
TURF_DEPTH = [8, 9, 10, 11, 10, 9, 8, 8, 9, 10, 12, 13, 11, 9, 8, 7, 8, 9, 10, 10, 9, 8, 9, 11, 12, 11, 9, 8, 7, 8, 8, 8]


def ragged(solid):
    """Uneven walls and ceilings. The top stays flat: that is where she walks."""
    h, w = solid.shape
    keep = solid.copy()
    for dx, dy, table, axis in ((-1, 0, WALL_L, 0), (1, 0, WALL_R, 0), (0, 1, UNDER, 1)):
        step = np.full((h, w), 99)
        for k in range(6, 0, -1):
            step[~around(solid, dx * k, dy * k, True)] = k
        index = np.indices((h, w))[axis] % T
        keep &= step > np.array(table)[index]
    return keep


def stamp(a, mask, x, y, shape, colours):
    for dy, row in enumerate(shape):
        for dx, ch in enumerate(row):
            if ch != "." and 0 <= y + dy < T and 0 <= x + dx < T and mask[y + dy, x + dx]:
                a[y + dy, x + dx] = colours[ch] + (255,)


PEBBLES = [
    ["..oooo..", ".ollllo.", "ollmmmmo", "olmmmmdo", "ommmmddo", ".odddddo", "..ooooo."],
    [".ooo.", "ollmo", "olmdo", "omddo", ".ooo."],
    ["...ooooo...", ".oolllmmoo.", "ollmmmmmmdo", "olmmmmmdddo", "ommmmddddo.", ".oodddddo..", "...oooooo.."],
    [".oo.", "olmo", "omdo", ".oo."],
]
STONE = {"o": rgb("2a1a27"), "l": rgb("b3a0a0"), "m": rgb("877480"), "d": rgb("5d4c62")}
CLAY = {"o": rgb("2a1a27"), "l": rgb("c28a58"), "m": rgb("9a6642"), "d": rgb("704536")}
CAVE_ROCK = {"o": rgb("1b1428"), "l": rgb("5a5078"), "m": rgb("443b60"), "d": rgb("362e4f")}
ROOT = ["oo.............", "obboo.......oo.", ".oobbboo..oobbo", "....oobbbbbboo.", "......ooobbo...", ".........obbo..", "..........oo..."]
FERN = ["......g......", "..g...g...g..", "...g..g..g...", ".gg.g.g.g.gg.", "...ggggggg...", "..g..ggg..g..", ".....ggg....."]
CRYSTAL = ["....o.....", "...olo....", "...olmo...", ".o.olmo...", "olooolmo.o", "olmoolmooo", "olmoolmolo", "oooooooooo"]


def details(a, mask, variant, cave):
    """Stones, roots and crumbs. They stay inside the tile, so seams never cut them."""
    rng = np.random.default_rng(500 + variant)
    if cave:
        if variant % 8 == 5:
            stamp(a, mask, 9, 20, FERN, {"g": rgb("2f6a66")})
        elif variant % 8 == 7:
            stamp(a, mask, 11, 19, CRYSTAL, {"o": rgb("1e4a68"), "l": rgb("b8f4ee"), "m": rgb("56b4c4")})
        elif variant % 8:
            shape = PEBBLES[variant % 3]
            stamp(a, mask, int(rng.integers(2, 30 - len(shape[0]))), int(rng.integers(2, 30 - len(shape))), shape, CAVE_ROCK)
        return
    if variant % 12 < 3:                       # calm filling: one small pebble at most
        if variant % 12:
            stamp(a, mask, int(rng.integers(3, 25)), int(rng.integers(3, 25)), PEBBLES[3], CLAY)
    elif variant % 12 in (5, 9):
        stamp(a, mask, int(rng.integers(3, 14)), int(rng.integers(6, 18)), ROOT, {"o": rgb("2a1a27"), "b": rgb("9a6642")})
    else:
        shape = PEBBLES[(variant * 5) % 3]
        x, y = int(rng.integers(2, 30 - len(shape[0]))), int(rng.integers(2, 30 - len(shape)))
        stamp(a, mask, x, y, shape, STONE if variant % 2 else CLAY)
        stamp(a, mask, (x + 15) % 26 + 2, (y + 14) % 24 + 3, PEBBLES[3], CLAY if variant % 2 else STONE)


def clods():
    """Masks of the cracks between packed lumps of earth and of the light on them.
    The lumps wrap round the tile, so they cross the seams."""
    seeds = [(3, 4), (17, 2), (27, 11), (9, 14), (20, 19), (2, 24), (13, 28), (28, 26)]
    y, x = np.mgrid[0:T, 0:T]
    near = []
    for sx, sy in seeds:
        dx, dy = (x - sx + T // 2) % T - T // 2, (y - sy + T // 2) % T - T // 2
        near.append(np.hypot(dx, dy * 1.25))
    owner = np.argmin(near, axis=0)
    first, second = np.sort(near, axis=0)[:2]
    crack = (second - first < 1.3) & ((x * 3 + y * 5) % 17 > 4)      # broken lines, not a net
    light = ~crack & (np.roll(crack, 1, 0)) & (owner % 3 != 0)
    return crack, light


def base_soil(pal):
    """The grain of the earth, the same in every tile."""
    rng = np.random.default_rng(7)
    speck, pit = np.zeros((T, T), bool), np.zeros((T, T), bool)
    for target, count, sizes in ((speck, 9, (1, 2)), (pit, 11, (2, 3))):
        for _ in range(count):
            x, y = rng.integers(0, T, 2)
            w = int(rng.integers(sizes[0], sizes[1] + 1))
            for dx in range(w + 1):
                target[y % T, (x + dx) % T] = True
                if dx not in (0, w):
                    target[(y - 1) % T, (x + dx) % T] = True
    return speck, pit


def paint(solid, variant=0, cave=False, turf=None, oy=0, surface_only=False):
    """solid: the shape with PAD px around the tile. Returns the 32 x 32 tile at height oy."""
    pal = CAVE if cave else SOIL
    smooth = rounded(solid)
    shape = ragged(smooth)

    def distances(of):
        dist = np.full(of.shape, 99.0)
        ux, uy = np.zeros(of.shape, int), np.zeros(of.shape, int)
        for dx, dy in OFFSETS:
            found = (dist == 99.0) & ~around(of, dx, dy, True)
            dist[found] = (dx * dx + dy * dy) ** .5
            ux[found], uy[found] = dx, dy
        return dist, ux, uy

    dist, ux, uy = distances(shape)
    gd, gx, gy = distances(smooth)
    cut = lambda m: m[PAD + oy:PAD + oy + T, PAD:PAD + T]
    inside, d, dx, dy = cut(shape), cut(dist), cut(ux), cut(uy)
    gd, gx, gy = cut(gd), cut(gx), cut(gy)

    y, x = np.mgrid[0:T, 0:T]
    a = np.zeros((T, T, 4), np.uint8)
    speck, pit = base_soil(pal)
    checker = (x + y) % 2 == 0

    def fill(where, colour):
        a[where & inside] = colour + (255,)

    fill(inside, pal["deep"])
    fill((d < 11) | ((d < 13.5) & checker), pal["near"])
    crack, light = clods()
    fill(crack & (d >= 6), pal["pit"])
    fill(light & (d >= 11), pal["near"])
    fill(speck & ~crack, pal["speck"])
    fill(pit & ~crack, pal["pit"])
    details(a, inside & (d > 4), variant, cave)
    # the rim: light from the upper left, shadow on the right and below
    left, right, below = (dx < 0) & (np.abs(dx) >= np.abs(dy)), (dx > 0) & (np.abs(dx) >= np.abs(dy)), dy > np.abs(dx)
    fill((d <= 4.5) & left, pal["rim"])
    fill((d <= 2.3) & left, pal["lit"])
    fill((d <= 4.5) & right, pal["shade"])
    fill((d <= 2.3) & right, pal["rim"])
    fill((d <= 6) & below, pal["shade"])
    fill((d <= 1.5), pal["line"])
    if turf:
        depth = np.array(TURF_DEPTH)[x]
        above = (gy < 0) & (np.abs(gy) * 1.25 >= np.abs(gx))      # air is above: grass grows here
        grass = above & (gd <= depth)
        under = above & (gd > depth) & (gd <= depth + 3.5)
        fill(under, pal["shade"])
        fill(above & (gd > depth) & (gd <= depth + 1.2), OUTLINE)
        fill(grass, turf[3])
        fill(grass & (gd <= depth - 2), turf[2])
        fill(grass & (gd <= 4 + ((x * 7) % 5 == 0)), turf[1])
        fill(grass & (gd <= 2), turf[0])
        # little blades: light strokes and dark notches break the bands
        fill(grass & (gd > 4) & (gd <= 6) & ((x % 8) == 2), turf[1])
        fill(grass & (gd > 5) & (gd <= depth - 1) & ((x % 8) == 6), turf[4])
        fill(grass & (gd > depth - 1.2), turf[4])
        fill(grass & (gd <= 1.2) & ((x % 8) == 5), turf[1])
        a[inside & grass & (gd <= 1.2) & np.isin(x % 16, (3, 12))] = 0
    if surface_only:
        keep = (gy < 0) & (gd <= np.array(TURF_DEPTH)[x] + 3.5) & inside
        a[~keep] = 0
    return Image.fromarray(a)


def cells_shape(mask, height=3):
    """The ground around a tile, from its autotile mask."""
    solid = np.zeros((PAD * height, PAD * 3), bool)
    solid[PAD:PAD * 2, PAD:PAD * 2] = True
    for bit, dx, dy in STEPS:
        if mask & bit:
            solid[PAD * (1 + dy):PAD * (2 + dy), PAD * (1 + dx):PAD * (2 + dx)] = True
    return solid


def ground_tile(mask, variant=0):
    return paint(cells_shape(mask), variant, turf=TURF)


def wall_tile(mask, variant=0):
    return paint(cells_shape(mask), variant, cave=True)


def slope_tile(left, right, slide):
    """Two cells tall: the slope and the fringe of grass that hangs into the cell below."""
    x = np.arange(PAD * 3) - PAD
    line = np.clip(left + (right - left) * (x + .5) / T, 0, T)
    y = np.arange(PAD * 4)[:, None] - PAD
    solid = y >= np.round(line)[None, :]
    turf = ICE if slide else TURF
    im = Image.new("RGBA", (T, T * 2))
    im.paste(paint(solid, 0, turf=turf), (0, 0))
    im.paste(paint(solid, 0, turf=turf, oy=T, surface_only=True), (0, T))
    if slide:                                                  # glints along the ice
        a = np.array(im)
        for px in range(T):
            top = int(round(line[PAD + px]))
            if (px + left) % 16 < 7 and top + 5 < T * 2 and a[top + 4, px, 3]:
                a[top + 4, px] = (255, 255, 255, 255)
        im = Image.fromarray(a)
    return im


def ledge_tile(kind, part):
    """A one-way platform: she jumps up through it and stands on top."""
    if kind == "grass":
        solid = np.zeros((PAD * 3, PAD * 3), bool)
        solid[PAD:PAD + 17, PAD * (1 if part == 0 else 0):PAD * (2 if part == 2 else 3)] = True
        im = paint(solid, 0, turf=TURF)
        d = ImageDraw.Draw(im)
        for x, length in ((7, 7), (21, 10)):
            d.line((x, 15, x + 1, 15 + length // 2, x, 15 + length), fill=OUTLINE + (255,), width=3)
            d.line((x, 15, x + 1, 15 + length // 2, x, 14 + length), fill=rgb("9a6642") + (255,))
        return im
    im = Image.new("RGBA", (T, T))
    d = ImageDraw.Draw(im)
    x0, x1 = (1 if part == 0 else 0), (T - 2 if part == 2 else T - 1)
    for y0, y1, colour in ((0, 0, "1d1020"), (1, 2, "e0ac6a"), (3, 5, "b57a46"), (6, 8, "8c5836"), (9, 10, "633c2e"), (11, 11, "1d1020")):
        d.rectangle((x0, y0, x1, y1), fill=rgb(colour) + (255,))
    for x, y, w in ((4, 4, 7), (19, 7, 8), (25, 3, 4), (9, 8, 3)):
        d.line((x, y, x + w, y), fill=rgb("7a4a30") + (255,))
    d.line((15, 1, 15, 10), fill=rgb("3a2230") + (255,))
    d.line((16, 2, 16, 9), fill=rgb("d09a5c") + (255,))
    for x in (12, 19):
        d.point((x, 3), fill=rgb("1d1020") + (255,))
        d.point((x, 2), fill=rgb("f4d090") + (255,))
    if part != 1:
        end = x0 if part == 0 else x1
        d.line((end, 0, end, 11), fill=OUTLINE + (255,))
        x, dx = (6, 11) if part == 0 else (T - 7, -11)
        d.line((x, 12, x + dx, 27), fill=OUTLINE + (255,), width=5)
        d.line((x, 12, x + dx, 26), fill=rgb("8c5836") + (255,), width=3)
        d.line((x, 12, x + dx, 26), fill=rgb("b57a46") + (255,))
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
    """The pictures and data of all tiles. Places in the first sheet must never change:
    a painted level remembers tiles by their place."""
    tiles, slopes = [], []

    def add(im, name, kind, mask=None, terrain=0, weight=1.0, left=0, right=0, slide=False, into=None):
        (tiles if into is None else into).append(
            {"im": im, "name": name, "kind": kind, "mask": mask, "terrain": terrain,
             "weight": weight, "left": left, "right": right, "slide": slide, "source": 0 if into is None else 2})

    for mask in BLOB:
        if mask == FULL:                                  # many fillings, picked at random
            for v in range(12):
                add(ground_tile(mask, v), ("ground", mask, v), 0, mask, weight=1.0 if v < 3 else 0.22)
        else:
            top = not mask & N and mask & E and mask & W
            for v in range(3 if top else 1):
                add(ground_tile(mask, v), ("ground", mask, v), 0, mask)
    holes = 12                                            # where the one-cell slopes used to be
    for _ in range(holes):
        add(None, ("hole",), 0)
    for kind in ("wood", "grass"):
        for part in range(3):
            add(ledge_tile(kind, part), ("ledge", kind, part), 1)
    for v in range(8):
        add(wall_tile(FULL, v), ("wall", FULL, v), 3, FULL, terrain=2, weight=1.0 if v == 0 else 0.15)
    for mask in BLOB:
        if mask != FULL:
            add(wall_tile(mask, 0), ("wall", mask, 0), 3, mask, terrain=2)
    for slide in (False, True):
        for name, left, right in SLOPES:
            # slopes count as ground for their neighbours, but autotiling never picks them
            mask = S | (W if left < right or left == 0 else 0) | (E if right < left or right == 0 else 0)
            add(slope_tile(left, right, slide), ("slope", name, slide), 0, mask, weight=0.0,
                left=left, right=right, slide=slide, into=slopes)
    return sheet_of(tiles, T), sheet_of(slopes, T * 2), tiles + slopes


def sheet_of(tiles, height):
    sheet = Image.new("RGBA", (COLS * T, (len(tiles) + COLS - 1) // COLS * height))
    for i, tile in enumerate(tiles):
        tile["at"] = (i % COLS, i // COLS)
        if tile["im"] is not None:
            sheet.paste(tile["im"], (tile["at"][0] * T, tile["at"][1] * height))
    return sheet


def water_sheet():
    sheet = Image.new("RGBA", (T * 8, T * 2))
    for row, surface in enumerate((True, False)):
        for frame in range(8):
            sheet.paste(water_frame(surface, frame), (frame * T, row * T))
    return sheet


def tile_set(tiles):
    lines = ['[gd_resource type="TileSet" load_steps=7 format=3]', "",
             '[ext_resource type="Texture2D" path="res://levels/level1/tiles/slopes.png" id="slopes"]',
             '[ext_resource type="Texture2D" path="res://levels/level1/tiles/ground.png" id="ground"]',
             '[ext_resource type="Texture2D" path="res://levels/level1/tiles/water.png" id="water"]', "",
             '[sub_resource type="TileSetAtlasSource" id="ground_source"]', 'resource_name = "Земля"',
             'texture = ExtResource("ground")', f"texture_region_size = Vector2i({T}, {T})"]
    def describe(tile):
        if tile["name"] == ("hole",):
            return
        k = f"{tile['at'][0]}:{tile['at'][1]}/0"
        lines.append(f"{k} = 0")
        if tile["source"] == 2:
            # drawn from its cell downwards, over the earth under it
            lines.extend([f"{k}/texture_origin = Vector2i(0, {-T // 2})", f"{k}/z_index = 1"])
        if tile["mask"] is not None:
            lines.extend([f"{k}/terrain_set = {tile['terrain']}", f"{k}/terrain = 0"])
            lines.extend([f"{k}/terrains_peering_bit/{name} = 0" for bit, name in BITS if tile["mask"] & bit])
        if tile["weight"] != 1.0:
            lines.append(f"{k}/probability = {tile['weight']}")
        lines.extend([f"{k}/custom_data_0 = {tile['kind']}", f"{k}/custom_data_1 = {float(tile['left'])}",
                      f"{k}/custom_data_2 = {float(tile['right'])}", f"{k}/custom_data_3 = {str(tile['slide']).lower()}"])

    for tile in tiles:
        if tile["source"] == 0:
            describe(tile)
    lines += ["", '[sub_resource type="TileSetAtlasSource" id="slope_source"]', 'resource_name = "Склоны"',
              'texture = ExtResource("slopes")', f"texture_region_size = Vector2i({T}, {T * 2})"]
    for tile in tiles:
        if tile["source"] == 2:
            describe(tile)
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
                                              (0, "Стена пещеры", "0.55, 0.45, 0.8, 1"))):
        lines += [f"terrain_set_{i}/mode = {mode}", f'terrain_set_{i}/terrain_0/name = "{name}"',
                  f"terrain_set_{i}/terrain_0/color = Color({colour})"]
    for i, (name, kind) in enumerate((("kind", 2), ("left", 3), ("right", 3), ("slide", 1))):
        lines += [f'custom_data_layer_{i}/name = "{name}"', f"custom_data_layer_{i}/type = {kind}"]
    lines += ['sources/0 = SubResource("ground_source")', 'sources/1 = SubResource("water_source")',
              'sources/2 = SubResource("slope_source")']
    return "\n".join(lines) + "\n"


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    sheet, slopes, tiles = atlas()
    sheet.save(OUT / "ground.png")
    slopes.save(OUT / "slopes.png")
    water_sheet().save(OUT / "water.png")
    (OUT / "tiles.tres").write_text(tile_set(tiles), encoding="utf-8")
    return sheet, slopes, tiles


if __name__ == "__main__":
    build()
