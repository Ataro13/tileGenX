#!/usr/bin/env python3
"""LEGACY tile generator, retired: the level road is painted sprites now
(tools/build_road_art.py + tools/paint_road.py); the blob sets survive
only in tools/fixture_tiles/ for the mechanics fixture.

The tile set of level 1: one long road with descents and ascents.

    python3 tools/build_tiles.py        # safe to run: it does not touch any level

The set is a road, Metroidvania style, not a blob autotile: flat stretches,
half-height steps, floating slabs, quarter-step chains for gentle climbs and
descents, end caps with a stone face, one-way ledges and road decor (signpost,
lantern, tufts, flowers). Steep ramps live in the "Склоны" source (32x64 slope
tiles with left/right/slide custom data, the same semantics LevelMap has always
used). Water and the walk-through Фон backdrop walls are their own sources,
like before.

The old blob tilemap (ground/temple/cave autotile sets) was retired at the
user's request; it is preserved untouched in tools/fixture_tiles/ for the
mechanics fixture (tools/check_level_fixture.tscn).

Plain 32 x 32 pictures and a standard Godot TileSet: no shaders, no scripts, so
the editor shows exactly what the game shows. Needs numpy and Pillow.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "levels" / "level1" / "tiles" / "road"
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


SLOPES = [("down1", 0, 16), ("down2", 16, 32), ("up1", 32, 16), ("up2", 16, 0), ("down45", 0, 32), ("up45", 32, 0)]


# --- the pixel art -----------------------------------------------------------
# Every tile is cut out of one and the same picture: the shape of the ground around
# it decides outline, grass and shading for each pixel, and all patterns repeat
# every 32 px. So neighbouring tiles always meet, whatever is painted next to them.
def rgb(text):
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


PAD = 32                       # how much of the neighbourhood is looked at
OUTLINE = rgb("241a2e")
SOIL = {"line": OUTLINE, "lit": rgb("d8b4a2"), "rim": rgb("a87f78"), "shade": rgb("54405f"),
        "near": rgb("7d5c6e"), "deep": rgb("66455c"), "speck": rgb("b08d84"), "pit": rgb("40304e")}  # violet earth under the indigo sky
CAVE = {"line": rgb("141a2e"), "lit": rgb("a8b4d8"), "rim": rgb("6678b8"), "shade": rgb("2b3a63"),
        "near": rgb("44579c"), "deep": rgb("36497e"), "speck": rgb("5b6fa8"), "pit": rgb("202c4c")}  # indigo slate of the sky/mountains
TEMPLE = {"line": rgb("33241a"), "lit": rgb("f7e6c2"), "rim": rgb("cbaa7e"), "shade": rgb("77593c"),
          "near": rgb("a3805c"), "deep": rgb("93765a"), "speck": rgb("bd9c72"), "pit": rgb("5e4630")}  # sandstone to the house cream
TURF = [rgb("dcf2a8"), rgb("8ad45f"), rgb("4cb84f"), rgb("24963f"), rgb("0f5a2c")]
ICE = [rgb("f7fdff"), rgb("cfeef8"), rgb("8fcce4"), rgb("58a8c8"), rgb("3d7fa8")]
ROCK_TURF = [rgb("e8dcc4"), rgb("bfae94"), rgb("93805f"), rgb("6e5a4c"), rgb("50423c")]
MOSS = [rgb("dcf2a8"), rgb("8fd48a"), rgb("57a86b"), rgb("39784e"), rgb("24543a")]
# wet summer grass on a slippery slope: deep green with dew, so it reads apart from the dry grass slopes
SUMMER_SLIDE = [rgb("e2f0b4"), rgb("abd37a"), rgb("66a857"), rgb("3e7f44"), rgb("275536")]
STRATA = [0, 0, 1, 2, 3, 2, 1, 0, 0, 1, 2, 3, 2, 1, 0, 0, 0, 1, 1, 2, 1, 0, 0, 0, 1, 2, 3, 2, 1, 0, 0, 0]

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
TURF_DEPTH = [10, 11, 12, 13, 12, 11, 10, 10, 11, 12, 14, 15, 13, 11, 10, 9, 10, 11, 12, 12, 11, 10, 10, 13, 13, 10, 9, 10, 10, 10, 10, 10]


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
    [
".ooo.", "ollmo", "olmdo", "omddo", ".ooo."],
    ["...ooooo...", ".oolllmmoo.", "ollmmmmmmdo", "olmmmmmdddo", "ommmmddddo.", ".oodddddo..", "...oooooo.."],
    [
".oo.", "olmo", "omdo", ".oo."],
]
STONE = {"o": rgb("33241f"), "l": rgb("c9b096"), "m": rgb("a3896f"), "d": rgb("7d6650")}
CLAY = {"o": rgb("33241f"), "l": rgb("d29a5f"), "m": rgb("a97146"), "d": rgb("7d5136")}
ROOT = ["oo.............", "obboo.......oo.", ".oobbboo..oobbo", "....oobbbbbboo.", "......ooobbo...", ".........obbo..", "..........oo..."]
FERN = ["......g......", "..g...g...g..", "...g..g..g...", ".gg.g.g.g.gg.", "...ggggggg...", "..g..ggg..g..", ".....ggg....."]
CRYSTAL = ["....o.....", "...olo....", "...olmo...", ".o.olmo...", "olooolmo.o", "olmoolmooo", "olmoolmolo", "oooooooooo"]
CRACK = [".....o....", "....ob....", "..o.ob....", "..ob..o...", ".ob...ob..", "ob.....o..", ".o......o.", ".........o"]
GLYPH = ["...o...", "..olo..", ".ollllo.", "..olo..", "...o..."]
FLOWER_TOP = ["..w....", ".wyw...", "..y..g.", ".g..g..", "g...g.."]
TUFT = ["....g.......g.....", "...g.g.....g.g....", "...g.g..g..g.g....", "..g..g..g.g..g....", "..g.g.g.g.g.g.....", ".gg.gg.gg.gg.g....", ".gggggggggggg....."]
FLOWERS = ["....w......y........", "...wyw....y.y...p...", "....w..g.gg..pyp..p.", "..g..g..g....p..g...", ".g...gg......gg.....", "gg....g.....g......."]
MUSHROOMS = ["....rrrr........", "..rrwwrr...rrr..", ".rwwrrrrrr.rrrr.", "rrrrrrrrrr.r...r", "...ss......ss...", "...ss......ss...", "..sss......sss.."]
HANGING_ROOTS = ["oooooooooooooooo", "ob.b....b..b....", ".b..b...b...b...", ".b...b...b...b..", "..b...b....b....", "...b...b........"]
STALACTITES = ["oooooooooooooooo", "ommmdoomddommmdo", ".omdo..omdo..om.", "..oo....oo...oo."]


def decor_tile(shape, colours, x=7, y=18):
    """A little hand-drawn picture on a transparent 32x32 tile, to paint by hand."""
    a = np.zeros((T, T, 4), np.uint8)
    stamp(a, np.ones((T, T), bool), x, y, shape, colours)
    return Image.fromarray(a)


def details(a, mask, variant, style):
    """Stones, roots and crumbs. They stay inside the tile, so seams never cut them."""
    rng = np.random.default_rng(500 + variant)
    if style == "temple":
        if variant % 8 == 3:
            stamp(a, mask, 11, 12, CRACK, {"o": rgb("3a2a18"), "b": rgb("c19a68")})
        elif variant % 8 == 5:
            stamp(a, mask, 12, 12, GLYPH, {"o": rgb("6b4e30"), "l": rgb("e8cf9e")})
        return
    if style == "cave":
        if variant >= 25:
            stamp(a, mask, 11, 10, CRACK, {"o": rgb("1e2733"), "b": rgb("8b9bb4")})
        elif variant % 8 == 5:
            stamp(a, mask, 9, 20, FERN, {"g": rgb("4d8a74")})
        elif variant % 8 == 7:
            stamp(a, mask, 11, 19, CRYSTAL, {"o": rgb("1e4a68"), "l": rgb("b8f4ee"), "m": rgb("56b4c4")})
        return
    if variant % 12 == 2:                       # calm filling: one small pebble at most
        stamp(a, mask, int(rng.integers(3, 25)), int(rng.integers(3, 25)), PEBBLES[3], CLAY)
    elif variant % 12 == 9:
        stamp(a, mask, int(rng.integers(3, 14)), int(rng.integers(6, 18)), ROOT, {"o": rgb("241a2e"), "b": rgb("7a5a48")})
    elif variant % 12 == 7:
        stamp(a, mask, int(rng.integers(3, 25)), int(rng.integers(3, 25)), PEBBLES[3], STONE)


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


def paint(solid, variant=0, cave=False, turf=None, oy=0, surface_only=False, turf_depth=1.0, style=None):
    """solid: the shape with PAD px around the tile. Returns the 32 x 32 tile at height oy."""
    style = style or ("cave" if cave else "soil")
    pal = {"soil": SOIL, "cave": CAVE, "temple": TEMPLE}[style]
    smooth = rounded(solid)
    shape = smooth if style in ("cave", "temple") else ragged(smooth)   # cave rock and temple stone keep clean slab edges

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
    if style != "temple":   # temple stone is dressed smooth: no earth cracks in it
        fill(crack & (d >= 6), pal["pit"])
        fill(light & (d >= 11), pal["near"])
    fill(speck & ~crack, pal["speck"])
    fill(pit & ~crack, pal["pit"])
    if style == "soil":
        # large soft tonal patches and strata; both wrap every 32 px, so seams never show
        patch = (np.sin(2 * np.pi * (2 * x + 3 * y) / T) + np.sin(2 * np.pi * (-x + 2 * y) / T)
                 + 0.6 * np.sin(2 * np.pi * (5 * x - y) / T))
        fill(inside & (d >= 6) & (patch > 1.25), pal["rim"])
        fill(inside & (d >= 6) & (patch < -1.25), pal["pit"])
        strata = (y + np.array(STRATA)[x]) % 14
        fill(inside & (d >= 8) & (strata < 2), pal["pit"])
        fill(inside & (d >= 8) & (strata == 3) & ((x % 3) == 0), pal["rim"])
        fill(inside & (d >= 8) & (strata == 4) & ((x % 4) == 1), pal["speck"])
    elif style == "cave":
        row = y // 11
        joint = (x + (row % 2) * 8) % 16
        block = ((x + (row % 2) * 8) // 16) * 3 + row * 7
        fill((block % 4 == 0) & (d > 3.5), pal["near"])
        fill((block % 4 == 2) & (d > 3.5) & checker, pal["lit"])
        fill((((y % 11) == 0) | (joint == 0)) & (d > 3.5), pal["pit"])
        fill(((y % 11) == 1) & (d > 3.5), pal["rim"])
        fill((joint == 1) & (d > 3.5), pal["shade"])
        fill((joint == 15) & (d > 3.5) & ((y % 11) > 1), pal["near"])
    else:   # temple: big dressed sandstone blocks with carved joints
        row = y // 16
        joint = (x + (row % 2) * 8) % 16
        block = ((x + (row % 2) * 8) // 16) * 3 + row * 7
        fill((block % 4 == 0) & (d > 3.5), pal["near"])
        fill((((y % 16) == 0) | (joint == 0)) & (d > 3.5), pal["pit"])
        fill(((y % 16) == 1) & (d > 3.5), pal["rim"])
        fill((joint == 1) & (d > 3.5), pal["shade"])
        fill((joint == 15) & (d > 3.5) & ((y % 16) > 1), pal["near"])
    details(a, inside & (d > 4), variant, style)
    under_edge = (dy > 0) & (np.abs(dy) >= np.abs(dx))
    if style != "soil":
        fill(under_edge & (d <= 5) & (d > 2.5) & ((x % 11) >= 8), pal["pit"])
    else:
        fill(under_edge & (d <= 6) & (d > 2) & ((x % 9) == 3), pal["pit"])
        fill(under_edge & (d <= 6) & (d > 3) & ((x % 9) == 4), pal["line"])
    # the rim: light from the upper left, shadow on the right and below
    left, right, below = (dx < 0) & (np.abs(dx) >= np.abs(dy)), (dx > 0) & (np.abs(dx) >= np.abs(dy)), dy > np.abs(dx)
    fill((d <= 4.5) & left, pal["rim"])
    fill((d <= 2.3) & left, pal["lit"])
    fill((d <= 4.5) & right, pal["shade"])
    fill((d <= 2.3) & right, pal["rim"])
    fill((d <= 6) & below, pal["shade"])
    fill((d <= 1.5), pal["line"])
    if turf:
        depth = np.array(TURF_DEPTH)[x] * turf_depth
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
        fill(grass & (gd > 3) & (gd <= depth - 3) & checker, turf[2])
        a[inside & grass & (gd <= 1.2) & np.isin(x % 16, (3, 12))] = 0
        if variant % 4 == 2:
            stamp(a, inside & grass, 6, 0, TUFT, {"g": turf[3]})
        if not cave and turf is TURF and variant % 4 == 1:
            stamp(a, inside & grass, 5, 1, FLOWER_TOP, {"w": rgb("fff6d8"), "y": rgb("ffd23e"), "g": rgb("3f7a3c")})
        elif not cave and turf is TURF and variant % 4 == 3:
            stamp(a, inside & grass, 20, 2, FLOWER_TOP, {"w": rgb("ffb7d9"), "y": rgb("fff3b0"), "g": rgb("3f7a3c")})
    if surface_only:
        keep = (gy < 0) & (gd <= np.array(TURF_DEPTH)[x] + 3.5) & inside
        a[~keep] = 0
    return Image.fromarray(a)


# --- AI-generated textures (tools/build_ai_textures.py) ----------------------
# The sheets in ../source/ai_tilesets/ are pretty but their edges do not meet and
# corners are missing. So the builder takes seamless 32 px textures from them and
# paints the same complete, connecting sets from those, neighbourhood and all.
# If the textures are absent the procedural paint() above is used instead.
AI_DIR = Path(__file__).resolve().parent.parent / "source" / "ai_tilesets" / "textures"


def _tex(name):
    path = AI_DIR / f"{name}.png"
    return np.asarray(Image.open(path).convert("RGB")).astype(float) if path.exists() else None


AI_FILL = {"grass": _tex("grass_fill"), "cave": _tex("cave_fill"), "temple": _tex("temple_fill")}
AI_TOP = {"grass": _tex("grass_top"), "cave": _tex("cave_top"), "temple": _tex("temple_top")}
AI_PAL = {"grass": SOIL, "cave": CAVE, "temple": TEMPLE}
AI_STYLE = {"grass": "soil", "cave": "cave", "temple": "temple"}


def paint_ai(solid, variant=0, theme="grass", oy=0, surface_only=False):
    """paint() geometry with AI textures: fill everywhere, the theme's top band
    (grass / moss / capstone) where the sky shows, shaded rims, then stamps."""
    pal = AI_PAL[theme]
    smooth = rounded(solid)
    shape = ragged(smooth) if theme == "grass" else smooth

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

    def cut(m):
        return m[PAD + oy:PAD + oy + T, PAD:PAD + T]

    inside, d, dx, dy = cut(shape), cut(dist), cut(ux), cut(uy)
    gd, gx, gy = cut(gd), cut(gx), cut(gy)
    y, x = np.mgrid[0:T, 0:T]
    fill = AI_FILL[theme]
    img = fill[y % fill.shape[0], x % fill.shape[1]].copy()
    # the top band: grass, moss or capstone where air is above the surface
    depth = np.array(TURF_DEPTH)[x] * (1.0 if theme == "grass" else 0.62 if theme == "cave" else 0.55)
    above = (gy < 0) & (np.abs(gy) * 1.25 >= np.abs(gx))
    top = AI_TOP[theme]
    if top is not None:
        band = above & (gd <= depth) & inside
        rowm = np.minimum((np.clip(gd / np.maximum(depth, 1.0), 0, 1) * (top.shape[0] - 1)).astype(int), top.shape[0] - 1)
        img[band] = top[rowm[band], (x % top.shape[1])[band]]
        under = above & (gd > depth) & (gd <= depth + 3.5) & inside
        img[under] = img[under] * 0.62 + np.array(pal["shade"], float) * 0.38
    # rim light from the upper left, shade on the right and below
    left = (dx < 0) & (np.abs(dx) >= np.abs(dy))
    right = (dx > 0) & (np.abs(dx) >= np.abs(dy))
    below = dy > np.abs(dx)
    img[left & (d <= 4.5)] *= 1.06
    li = left & (d <= 2.3)
    img[li] = img[li] * 0.82 + np.array(pal["lit"], float) * 0.18
    img[right & (d <= 4.5)] *= 0.82
    img[right & (d <= 2.3)] = img[right & (d <= 2.3)] * 0.75 + np.array(pal["rim"], float) * 0.25
    img[below & (d <= 6)] *= 0.76
    a = np.zeros((T, T, 4), float)
    a[inside, :3] = img[inside]
    a[inside, 3] = 255
    details(a, inside & (d > 4), variant, AI_STYLE[theme])
    if theme == "grass" and variant % 4 == 2 and (below & (d <= 3)).sum() > 24 and (above & (gd <= 2)).sum() > 24:
        stamp(a, inside, 8, 20, HANGING_ROOTS, {"o": OUTLINE, "b": rgb("7a5a48")})   # thin turf, roots under it
    outline = np.clip((3.0 - d) / 1.5, 0, 1) * 0.85
    a[inside, :3] = a[inside, :3] * (1 - outline[inside, None]) + np.array(pal["line"], float) * outline[inside, None]
    if surface_only:
        keep = (gy < 0) & (gd <= np.array(TURF_DEPTH)[x] + 3.5) & inside
        a[~keep] = 0
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def slope_tile(left, right, slide, surface="grass"):
    """Two cells tall: the slope and the fringe of grass that hangs into the cell below."""
    x = np.arange(PAD * 3) - PAD
    line = np.clip(left + (right - left) * (x + .5) / T, 0, T)
    y = np.arange(PAD * 4)[:, None] - PAD
    solid = y >= np.round(line)[None, :]
    if surface == "rock":
        turf = ROCK_TURF
    elif surface == "summer":
        turf = SUMMER_SLIDE
    elif slide:
        turf = ICE
    else:
        turf = TURF
    im = Image.new("RGBA", (T, T * 2))
    if surface == "grass" and AI_FILL["grass"] is not None:
        im.paste(paint_ai(solid, 0, "grass"), (0, 0))
        im.paste(paint_ai(solid, 0, "grass", oy=T, surface_only=True), (0, T))
    else:
        im.paste(paint(solid, 0, turf=turf), (0, 0))
        im.paste(paint(solid, 0, turf=turf, oy=T, surface_only=True), (0, T))
    if slide:                                                  # glints: on ice, dew drops on summer grass
        a = np.array(im)
        glint = (255, 250, 214, 255) if surface == "summer" else (255, 255, 255, 255)
        for px in range(T):
            top = int(round(line[PAD + px]))
            if (px + left) % 16 < 7 and top + 5 < T * 2 and a[top + 4, px, 3]:
                a[top + 4, px] = glint
            if surface == "summer" and px % 5 == 2:              # wet streaks running down the slope
                for k in range(2, 7):
                    if top + k < T * 2 and a[top + k, px, 3]:
                        a[top + k, px] = (186, 232, 148, 255)
        im = Image.fromarray(a)
    return im


def ledge_tile(kind, part):
    """A one-way platform: she jumps up through it and stands on top."""
    if kind == "grass":
        solid = np.zeros((PAD * 3, PAD * 3), bool)
        solid[PAD:PAD + 17, PAD * (1 if part == 0 else 0):PAD * (2 if part == 2 else 3)] = True
        im = paint_ai(solid, 0, "grass") if AI_FILL["grass"] is not None else paint(solid, 0, turf=TURF)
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
    for x in (10, 21):   # plank joints with a lit edge, and extra grain
        d.line((x, 1, x, 10), fill=rgb("4c2e20") + (255,))
        d.line((x + 1, 1, x + 1, 10), fill=rgb("d09a5c") + (255,))
    for x, y, w in ((3, 8, 6), (14, 5, 5), (24, 9, 6)):
        d.line((x, y, x + w, y), fill=rgb("c98d54") + (255,))
    d.line((15, 1, 15, 10), fill=rgb("6b4633") + (255,))
    d.line((16, 2, 16, 9), fill=rgb("d09a5c") + (255,))
    for x in (12, 19):
        d.point((x, 3), fill=rgb("2b1d18") + (255,))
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
    """Hand pixel water: wavy depth bands, caustic diamonds, dashes, sparkles and bubbles."""
    y, x = np.mgrid[0:T, 0:T]
    x2, y2 = (x // 2) * 2, (y // 2) * 2
    turn = 2 * np.pi
    a = np.zeros((T, T, 4), np.uint8)
    drift = np.round(2 * np.sin(turn * ((x2 + frame * 4) / T)) + np.sin(turn * (y2 / T)))
    depth_y = y2 + drift
    a[...] = (18, 34, 92, 238)
    a[depth_y < 27] = (31, 58, 140, 238)
    a[depth_y < 20] = (50, 83, 180, 238)
    a[depth_y < 13] = (79, 120, 210, 240)
    a[depth_y < 7] = (143, 171, 236, 244)

    def put(px, py, colour):
        a[py % T, px % T] = colour

    # caustic diamonds drifting across the tile (2x2 chunky pixels, wrapping at the seams)
    for gy in range(4):
        for gx in range(4):
            cx = (gx * 8 + frame * 2 + (gy % 2) * 4) % T
            cy = gy * 8 + 4 + ((frame + gx) % 3)
            for dx, dy in ((0, 0), (1, 0), (0, 1)):
                put(cx + dx, cy + dy, (150, 190, 248, 242))
            put(cx - 1, cy + 1, (120, 160, 230, 240))
            put(cx + 2, cy + 1, (100, 140, 215, 238))
    # long light dashes that slide along
    for row, length in ((9, 6), (18, 8), (26, 5)):
        start = (frame * 3 + row * 5) % T
        for k in range(length):
            put(start + k, row, (170, 205, 250, 245))
            put(start + k, row + 1, (125, 165, 235, 240))
    # sparkles only on the surface, so the depths stay calm
    for i, (gx, gy) in enumerate((((3, 5), (19, 13), (11, 24), (26, 28)) if surface else ())):
        sx, sy = (gx + frame * 3 + i * 5) % T, (gy + ((frame * 2 + i * 3) % 5)) % T
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, -1), (0, 1)):
            put(sx + dx, sy + dy, (240, 246, 255, 255))
    if surface:
        wave = 7 + np.round(2 * np.sin(turn * (x2 / T + frame / frames)) + np.sin(turn * (2 * x2 / T - frame / frames)))
        a[y < wave + 16] = (58, 92, 180, 240)
        a[y < wave + 9] = (95, 135, 215, 245)
        a[y < wave + 4] = (150, 180, 240, 250)
        foam = (y >= wave) & (y < wave + 2) & (((x + frame * 2) % 8) < 5)
        a[foam] = (238, 244, 255, 255)
        foam_low = (y >= wave + 3) & (y < wave + 5) & (((x - frame * 3) % 16) < 4)
        a[foam_low] = (185, 210, 245, 248)
        foam_low2 = (y >= wave + 7) & (y < wave + 8) & (((x + frame * 2) % 13) < 3)
        a[foam_low2] = (140, 175, 235, 245)
        a[y < wave] = 0
    else:
        for i in range(2):
            bx = (7 + i * 16 + frame * 2) % 29
            by = (26 - frame * 2 - i * 13) % 29
            for dx, dy in ((0, 0), (1, 0), (2, 0), (0, 1), (2, 1), (0, 2), (1, 2), (2, 2)):
                put(bx + dx, by + dy, (200, 225, 250, 250))
            put(bx + 1, by + 1, (50, 90, 175, 238))
    return Image.fromarray(a)


def water_frame_ai(surface, frame):
    """AI water: the foam-crest texture flows sideways, bubbles rise through the fill."""
    if surface:
        tex = np.roll(np.asarray(Image.open(AI_DIR / "water_surf.png").convert("RGBA")), frame * 4, axis=1)
    else:
        tex = np.roll(np.asarray(Image.open(AI_DIR / "water_fill.png").convert("RGBA")), (-frame * 4, frame * 4), axis=(0, 1))
    return Image.fromarray(tex)


def water_sheet():
    sheet = Image.new("RGBA", (T * 8, T * 2))
    ai = (AI_DIR / "water_surf.png").exists() and (AI_DIR / "water_fill.png").exists()
    for row, surface in enumerate((True, False)):
        for frame in range(8):
            frame_im = water_frame_ai(surface, frame) if ai else water_frame(surface, frame)
            sheet.paste(frame_im, (frame * T, row * T))
    return sheet


# --- the road ------------------------------------------------------------------
# Road tile kinds, all one cell (32x32), painted from a 3x3 neighbourhood so the
# surface line continues into the neighbours and seams never show:
#   ("flat", y0)        solid from row y0 down; y0=0 full height, y0=16 a step
#   ("ribbon",)         one-tile-thick road strip: air above and below (Dead Forest style)
#   ("slab",)           a floating band, rows 12..27 (bridges over dips)
#   ("slope", a, b)     the surface runs from depth a (left edge) to depth b (right)
#   ("cap", side, y0, y1)  flat/slab ending against air, with a stone face at the end
ROAD_KINDS = [
    (("flat", 0), 4), (("flat", 16), 2), (("ribbon",), 4), (("slab",), 3),
    (("slope", 32, 24), 2), (("slope", 24, 16), 2), (("slope", 16, 8), 2), (("slope", 8, 0), 2),
    (("slope", 0, 8), 2), (("slope", 8, 16), 2), (("slope", 16, 24), 2), (("slope", 24, 32), 2),
    (("cap", "L", 0, 31), 1), (("cap", "R", 0, 31), 1),
    (("cap", "L", 16, 31), 1), (("cap", "R", 16, 31), 1),
    (("cap", "L", 12, 27), 1), (("cap", "R", 12, 27), 1),
]


def road_shape(kind):
    solid = np.zeros((PAD * 3, PAD * 3), bool)
    if kind[0] == "flat":
        solid[PAD + kind[1]:PAD * 2, :] = True
    elif kind[0] == "slab":
        solid[PAD + 12:PAD + 28, :] = True
    elif kind[0] == "ribbon":
        solid[PAD:PAD * 2, :] = True
    elif kind[0] == "slope":
        a, b = kind[1], kind[2]
        x = np.arange(PAD * 3) - PAD
        line = np.clip(a + (b - a) * (x + .5) / T, 0, T)
        y = np.arange(PAD * 3)[:, None] - PAD
        solid = y >= np.round(line)[None, :]
    elif kind[0] == "cap":
        _, side, y0, y1 = kind
        if side == "L":
            solid[PAD + y0:PAD + y1 + 1, PAD + 6:] = True
        else:
            solid[PAD + y0:PAD + y1 + 1, :PAD + T - 6] = True
    return solid


def shape_bits(solid):
    """Peering bits for the editor's terrain painter: which neighbour cells are solid."""
    bits = 0
    for bit, dx, dy in STEPS:
        cx, cy = PAD * 1 + T // 2 + dx * T, PAD * 1 + T // 2 + dy * T
        if solid[cy - 8:cy + 8, cx - 8:cx + 8].mean() > 0.5:
            bits |= bit
    return tidy(bits)


def cap_strip(a, side, y0):
    """The dressed stone face of a road end: sandstone joints, lit top, dark edge."""
    x0, x1 = (0, 6) if side == "L" else (T - 6, T)
    y1 = min(y0 + 18, T)
    if y1 <= y0:
        return
    stone, joint, hi = rgb("b59a72"), rgb("6e5638"), rgb("e8d0a4")
    ys, xs = np.mgrid[y0:y1, x0:x1]
    seg = a[y0:y1, x0:x1]
    m = seg[:, :, 3] > 0
    seg[:, :, :3] = np.where(m[:, :, None], np.array(stone, float), seg[:, :, :3])
    seg[((ys - y0) % 9 == 0) & m] = joint + (255,)
    seg[(((xs + ((ys - y0) // 9) * 4) % 11) == 0) & m] = joint + (255,)
    edge = (xs == x0) if side == "L" else (xs == x1 - 1)
    seg[edge & m] = SOIL["line"] + (255,)
    seg[(ys == y0) & m] = hi + (255,)


def road_paint(solid, variant, cap=None, roots=False):
    """One road tile: earth fill, a grass band on the walking surface, rim shading,
    then roots under slabs, a flower now and then, and the stone face on ends."""
    pal = SOIL
    band = None
    if AI_FILL["grass"] is None:
        im = paint(solid, variant, turf=TURF)
        a = np.asarray(im).astype(float)
        inside = a[:, :, 3] > 0
        band = inside & (a[:, :, 1] > a[:, :, 0] + 10)
    else:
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

        def cut(m):
            return m[PAD:PAD + T, PAD:PAD + T]

        inside, d, dx, dy = cut(shape), cut(dist), cut(ux), cut(uy)
        gd, gx, gy = cut(gd), cut(gx), cut(gy)
        y, x = np.mgrid[0:T, 0:T]
        fill = np.roll(AI_FILL["grass"], (variant * 11 % T, variant * 7 % T), axis=(0, 1))
        img = fill[y % fill.shape[0], x % fill.shape[1]].copy()
        depth = 11.0
        above = (gy < 0) & (np.abs(gy) * 1.25 >= np.abs(gx))
        top = AI_TOP["grass"]
        band = above & (gd <= depth) & inside
        if top is not None:
            rowm = np.minimum((np.clip(gd[band] / depth, 0, 1) * (top.shape[0] - 1)).astype(int), top.shape[0] - 1)
            img[band] = top[rowm, (x % top.shape[1])[band]]
            under = above & (gd > depth) & (gd <= depth + 3.5) & inside
            img[under] = img[under] * 0.62 + np.array(pal["shade"], float) * 0.38
        left = (dx < 0) & (np.abs(dx) >= np.abs(dy))
        right = (dx > 0) & (np.abs(dx) >= np.abs(dy))
        below = dy > np.abs(dx)
        img[left & (d <= 4.5)] *= 1.06
        li = left & (d <= 2.3)
        img[li] = img[li] * 0.82 + np.array(pal["lit"], float) * 0.18
        img[right & (d <= 4.5)] *= 0.82
        img[right & (d <= 2.3)] = img[right & (d <= 2.3)] * 0.75 + np.array(pal["rim"], float) * 0.25
        img[below & (d <= 6)] *= 0.76
        a = np.zeros((T, T, 4), float)
        a[inside, :3] = img[inside]
        a[inside, 3] = 255
        details(a, inside & (d > 4), variant, "soil")
        outline = np.clip((3.0 - d) / 1.5, 0, 1) * 0.85
        a[inside, :3] = a[inside, :3] * (1 - outline[inside, None]) + np.array(pal["line"], float) * outline[inside, None]
    if roots:
        stamp(a, np.ones((T, T), bool), 8, 26, HANGING_ROOTS, {"o": OUTLINE, "b": rgb("7a5a48")})
    if variant % 5 == 2 and band is not None:
        rows = np.where(band.sum(axis=1) > 20)[0]
        if len(rows):
            stamp(a, inside, 8, int(rows[0]) + 1, FLOWER_TOP, {"w": rgb("fff6d8"), "y": rgb("ffd23e"), "g": rgb("3f7a3c")})
    if cap is not None:
        cap_strip(a, cap[0], cap[1])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def road_tile(kind, variant=0):
    cap = None
    roots = False
    if kind[0] == "cap":
        cap = (kind[1], kind[2])
        roots = kind[2] == 12
    elif kind[0] == "slab":
        roots = variant % 3 == 1
    elif kind[0] == "ribbon":
        roots = variant % 3 == 1
    return road_paint(road_shape(kind), variant, cap=cap, roots=roots)


def signpost_tile():
    """A wooden fingerpost for the roadside (decor, walk-through)."""
    im = Image.new("RGBA", (T, T))
    d = ImageDraw.Draw(im)
    post, post_l = rgb("6b4630"), rgb("8c5836")
    board, board_l, line = rgb("b57a46"), rgb("d09a5c"), rgb("33241f")
    d.rectangle((14, 6, 17, 31), fill=post + (255,))
    d.rectangle((14, 6, 15, 31), fill=post_l + (255,))
    d.rectangle((4, 8, 24, 17), fill=board + (255,))
    d.polygon([(24, 8), (29, 12), (24, 17)], fill=board + (255,))
    d.rectangle((4, 8, 24, 9), fill=board_l + (255,))
    d.line((4, 8, 24, 8), fill=line + (255,))
    d.line((24, 8, 29, 12, 24, 17), fill=line + (255,))
    d.line((4, 17, 24, 17), fill=line + (255,))
    d.point((6, 12), fill=line + (255,))
    d.point((6, 13), fill=line + (255,))
    for x in (10, 14, 18):
        d.line((x, 12, x + 3, 12), fill=rgb("5e3c26") + (255,))
    return im


def lantern_tile():
    """A roadside lantern on a post (decor, walk-through)."""
    im = Image.new("RGBA", (T, T))
    d = ImageDraw.Draw(im)
    iron, iron_l = rgb("2b2438"), rgb("4a4266")
    glow, glass = rgb("ffd98a"), rgb("ffca5f")
    d.rectangle((15, 15, 16, 31), fill=iron + (255,))
    d.line((15, 29, 11, 31), fill=iron + (255,), width=2)
    d.line((16, 29, 20, 31), fill=iron + (255,), width=2)
    d.rectangle((10, 4, 21, 14), fill=glass + (255,))
    d.rectangle((13, 6, 18, 12), fill=glow + (255,))
    d.line((10, 4, 21, 4), fill=iron + (255,), width=2)
    d.line((10, 14, 21, 14), fill=iron + (255,), width=2)
    d.line((10, 4, 10, 14), fill=iron + (255,))
    d.line((21, 4, 21, 14), fill=iron + (255,))
    d.line((15, 1, 15, 4), fill=iron + (255,))
    d.line((15, 1, 16, 1), fill=iron_l + (255,))
    return im


def atlas():
    """The pictures and data of all tiles of the road set."""
    tiles, slopes, backgrounds = [], [], []

    def add(im, name, kind, mask=None, weight=1.0, left=0, right=0, slide=False, into=None):
        source = 0 if into is None else {id(slopes): 2, id(backgrounds): 5}[id(into)]
        (tiles if into is None else into).append(
            {"im": im, "name": name, "kind": kind, "mask": mask,
             "weight": weight, "left": left, "right": right, "slide": slide, "source": source})

    # the road itself: flats, steps, slabs, quarter climbs/descents, end caps
    for kind, variants in ROAD_KINDS:
        shape = road_shape(kind)
        mask = shape_bits(shape)
        left = kind[1] if kind[0] == "slope" else 0
        right = kind[2] if kind[0] == "slope" else 0
        for v in range(variants):
            add(road_tile(kind, v), ("road", kind, v), 0, mask, left=left, right=right)
    # one-way ledges to paint by hand on the road layer
    for kind in ("wood", "grass"):
        for part in range(3):
            add(ledge_tile(kind, part), ("ledge", kind, part), 1)
    # hand-painted extras for the Tiles tab: tufts, flowers, mushrooms, roots,
    # a fern patch, and roadside furniture
    extras = [
        ("tuft", decor_tile(TUFT, {"g": rgb("7fb35a")}, 7, 16)),
        ("flowers_a", decor_tile(FLOWERS, {"w": rgb("fff6d8"), "y": rgb("ffd23e"), "p": rgb("ffb7d9"), "g": rgb("4c8438")}, 6, 14)),
        ("flowers_b", decor_tile(FLOWERS, {"w": rgb("bdeef6"), "y": rgb("fff3b0"), "p": rgb("c4b5fd"), "g": rgb("6fae4e")}, 6, 14)),
        ("mushrooms", decor_tile(MUSHROOMS, {"r": rgb("c96a4a"), "w": rgb("fff1dc"), "s": rgb("f4e3c2")}, 8, 15)),
        ("roots", decor_tile(HANGING_ROOTS, {"o": rgb("33241f"), "b": rgb("9a6642")}, 8, 0)),
        ("fern_patch", decor_tile(FERN, {"g": rgb("2f6a66")}, 9, 14)),
        ("signpost", signpost_tile()),
        ("lantern", lantern_tile()),
    ]
    for name, im in extras:
        add(im, ("extra", name), 3)
    # background walls for the Фон layer: one seamless dark tile per type and variant,
    # painted by hand behind the level (earth / cave / temple)
    for bg_theme in ("earth", "cave", "temple"):
        for v in range(3):
            path = AI_DIR / f"bg_{bg_theme}_{v}.png"
            if path.exists():
                add(Image.open(path).convert("RGBA"), ("bg", bg_theme, v), 3, into=backgrounds)
    # steep ramps: the "Склоны" source, 32x64 tiles, left/right/slide for LevelMap
    for slide in (False, True):
        for name, left, right in SLOPES:
            # slopes count as ground for their neighbours, but autotiling never picks them
            mask = S | (W if left < right or left == 0 else 0) | (E if right < left or right == 0 else 0)
            add(slope_tile(left, right, slide, "ice" if slide else "grass"), ("slope", name, slide), 0, mask, weight=0.0,
                left=left, right=right, slide=slide, into=slopes)
    # quarter steps for long gentle slopes, shallow ice lanes and stone (rock) slopes,
    # plus wet summer-grass slippery slopes
    extra_slopes = [
        ("g_down_q1", 0, 8, False, "grass"), ("g_down_q2", 8, 16, False, "grass"),
        ("g_down_q3", 16, 24, False, "grass"), ("g_down_q4", 24, 32, False, "grass"),
        ("g_up_q1", 32, 24, False, "grass"), ("g_up_q2", 24, 16, False, "grass"),
        ("g_up_q3", 16, 8, False, "grass"), ("g_up_q4", 8, 0, False, "grass"),
        ("i_down_s", 0, 8, True, "ice"), ("i_up_s", 8, 0, True, "ice"),
        ("i_down_m", 0, 16, True, "ice"), ("i_up_m", 16, 0, True, "ice"),
        ("r_down45", 0, 32, False, "rock"), ("r_up45", 32, 0, False, "rock"),
        ("r_down_h", 0, 16, False, "rock"), ("r_up_h", 32, 16, False, "rock"),
        ("sum_down45", 0, 32, True, "summer"), ("sum_up45", 32, 0, True, "summer"),
        ("sum_down_h", 0, 16, True, "summer"), ("sum_up_h", 32, 16, True, "summer"),
        ("sum_down_q", 0, 8, True, "summer"), ("sum_up_q", 8, 0, True, "summer"),
    ]
    for name, left, right, slide, surface in extra_slopes:
        mask = S | (W if left < right or left == 0 else 0) | (E if right < left or right == 0 else 0)
        add(slope_tile(left, right, slide, surface), ("slope", name, slide, surface), 0, mask, weight=0.0,
            left=left, right=right, slide=slide, into=slopes)
    return (sheet_of(tiles, T), sheet_of(slopes, T * 2), sheet_of(backgrounds, T),
            tiles + slopes + backgrounds)


def sheet_of(tiles, height):
    sheet = Image.new("RGBA", (COLS * T, (len(tiles) + COLS - 1) // COLS * height))
    for i, tile in enumerate(tiles):
        tile["at"] = (i % COLS, i // COLS)
        if tile["im"] is not None:
            sheet.paste(tile["im"], (tile["at"][0] * T, tile["at"][1] * height))
    return sheet


def tile_set(tiles):
    lines = ['[gd_resource type="TileSet" load_steps=9 format=3]', "",
             '[ext_resource type="Texture2D" path="res://levels/level1/tiles/road/slopes.png" id="slopes"]',
             '[ext_resource type="Texture2D" path="res://levels/level1/tiles/road/road.png" id="road"]',
             '[ext_resource type="Texture2D" path="res://levels/level1/tiles/road/water.png" id="water"]',
             '[ext_resource type="Texture2D" path="res://levels/level1/tiles/road/backgrounds.png" id="backgrounds"]', "",
             '[sub_resource type="TileSetAtlasSource" id="road_source"]', 'resource_name = "Дорога"',
             'texture = ExtResource("road")', f"texture_region_size = Vector2i({T}, {T})"]

    def describe(tile):
        k = f"{tile['at'][0]}:{tile['at'][1]}/0"
        lines.append(f"{k} = 0")
        if tile["source"] == 2:
            # drawn from its cell downwards, over the earth under it
            lines.extend([f"{k}/texture_origin = Vector2i(0, {-T // 2})", f"{k}/z_index = 1"])
        if tile["mask"] is not None:
            lines.extend([f"{k}/terrain_set = 0", f"{k}/terrain = 0"])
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
    lines += ["", '[sub_resource type="TileSetAtlasSource" id="bg_source"]', 'resource_name = "Фон"',
              'texture = ExtResource("backgrounds")', f"texture_region_size = Vector2i({T}, {T})"]
    for tile in tiles:
        if tile["source"] == 5:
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
    for i, (mode, name, colour) in enumerate(((0, "Дорога", "0.45, 0.8, 0.25, 1"), (2, "Вода", "0.2, 0.7, 0.9, 1"))):
        lines += [f"terrain_set_{i}/mode = {mode}", f'terrain_set_{i}/terrain_0/name = "{name}"',
                  f"terrain_set_{i}/terrain_0/color = Color({colour})"]
    for i, (name, kind) in enumerate((("kind", 2), ("left", 3), ("right", 3), ("slide", 1))):
        lines += [f'custom_data_layer_{i}/name = "{name}"', f"custom_data_layer_{i}/type = {kind}"]
    lines += ['sources/0 = SubResource("road_source")', 'sources/1 = SubResource("water_source")',
              'sources/2 = SubResource("slope_source")', 'sources/5 = SubResource("bg_source")']
    return "\n".join(lines) + "\n"


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    road, slopes, backgrounds, tiles = atlas()
    road.save(OUT / "road.png")
    slopes.save(OUT / "slopes.png")
    backgrounds.save(OUT / "backgrounds.png")
    water = water_sheet()
    water.save(OUT / "water.png")
    (OUT / "tiles.tres").write_text(tile_set(tiles), encoding="utf-8")
    preview = Image.new("RGBA", (512, road.height * 2 + slopes.height * 2 + backgrounds.height * 2 + 128 + 64))
    py = 0
    for part in (road, slopes, backgrounds):
        preview.paste(part.resize((512, part.height * 2), Image.NEAREST), (0, py))
        py += part.height * 2 + 16
    preview.paste(water.resize((512, 128), Image.NEAREST), (0, py))
    preview.save(OUT / "preview.png")
    return road, slopes, backgrounds, tiles


if __name__ == "__main__":
    build()
