#!/usr/bin/env python3
"""Paints the long road into levels/level1/level1.tscn (layers Земля and Вода).

    python3 tools/paint_road.py

The profile: a flat start, a gentle descent to a lowland, a long climb to a
hilltop plateau, a steep grass ramp down, a pond in a hollow, a rise, a leap
over a pit with a wooden ledge, a final hilltop and a gentle way down.

    soft  start -> descent -> lowland -> climb -> hilltop -> steep drop ->
          pond -> rise -> leap -> hilltop -> descent -> end

Tiles come from the road set (tools/build_tiles.py); the painter reads the
atlas positions from the same build, varies the alternative tile per cell with
a fixed seed, and writes Godot's tile_map_data (uint16 count + int16 cells
[alt, x, y, source, atlas_x, atlas_y]) into the two layers. Everything else in
the scene stays untouched.
"""
import random
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_tiles as bt

SCENE = Path(__file__).resolve().parent.parent / "levels" / "level1" / "level1.tscn"
BOTTOM = 21                      # the earth body under the road ends at this row
DOWN_Q = [("slope", 0, 8), ("slope", 8, 16), ("slope", 16, 24), ("slope", 24, 32)]
UP_Q = [("slope", 32, 24), ("slope", 24, 16), ("slope", 16, 8), ("slope", 8, 0)]


def build_profile():
    ground, water = {}, {}

    def put(x, y, key):
        ground[(x, y)] = key

    def fill(x, y_from):
        for y in range(y_from, BOTTOM + 1):
            put(x, y, ("road", ("flat", 0)))

    def flatrun(x0, x1, row):
        for x in range(x0, x1 + 1):
            fill(x, row)

    def qchain(x0, row, kinds):
        for i, kind in enumerate(kinds):
            put(x0 + i, row, ("road", kind))
            fill(x0 + i, row + 1)

    def slope_at(x, row, name):
        put(x, row, ("slope", name, False))
        fill(x, row + 1)

    flatrun(0, 34, 14)                       # start flat (surface y = 450 at Старт)
    qchain(35, 14, DOWN_Q)                   # gentle descent 14 -> 15
    qchain(39, 15, DOWN_Q)                   # ... -> 16
    flatrun(43, 78, 16)                      # lowland
    for i in range(5):                       # the long climb, 16 -> 11
        qchain(79 + 4 * i, 15 - i, UP_Q)
    flatrun(99, 118, 11)                     # hilltop plateau
    slope_at(119, 11, "down45")              # steep grass ramp down
    slope_at(120, 12, "down45")
    slope_at(121, 13, "down45")
    flatrun(122, 146, 14)
    qchain(147, 14, DOWN_Q)                  # down to the pond hollow
    qchain(151, 15, DOWN_Q)
    flatrun(155, 158, 16)                    # west bank
    slope_at(159, 16, "down45")              # into the water
    flatrun(160, 171, 18)                    # pond floor
    for x in range(160, 172):
        water[(x, 16)] = ("water_surface",)
        water[(x, 17)] = ("water_fill",)
    slope_at(172, 17, "up45")                # out of the water
    slope_at(173, 16, "up45")
    flatrun(174, 186, 16)                    # east bank and the rise
    qchain(187, 15, UP_Q)
    qchain(191, 14, UP_Q)
    flatrun(195, 213, 14)
    put(214, 14, ("road", ("cap", "R", 0, 31)))   # the leap: road ends over a pit
    fill(214, 15)
    for i in range(3):
        put(215 + i, 15, ("ledge", "wood", i))
    put(218, 14, ("road", ("cap", "L", 0, 31)))
    fill(218, 15)
    flatrun(219, 248, 14)
    qchain(249, 13, UP_Q)                    # final rise 14 -> 12
    qchain(253, 12, UP_Q)
    flatrun(257, 284, 12)                    # last hilltop
    qchain(285, 12, DOWN_Q)                  # gentle way down
    qchain(289, 13, DOWN_Q)
    flatrun(293, 307, 14)
    put(308, 14, ("road", ("cap", "R", 0, 31)))
    fill(308, 15)
    # roadside decor (walk-through kind 3 tiles on the row above the surface)
    for x, y, name in ((104, 10, "flowers_a"), (120, 10, "tuft"), (150, 13, "lantern"),
                       (60, 15, "mushrooms"), (176, 15, "fern_patch"), (276, 11, "signpost"),
                       (282, 11, "lantern"), (300, 13, "signpost"), (20, 13, "flowers_b")):
        ground[(x, y)] = ("extra", name)
    return ground, water


def encode(cells):
    """cells: (x, y, source, ax, ay, alt) -> PackedByteArray bytes, Godot format:
    a uint16 format id (0), then per cell six int16: x, y, source, atlas_x,
    atlas_y, alternative (three packed uint32s in the engine)."""
    out = [0]
    for x, y, source, ax, ay, alt in cells:
        out += [x, y, source, ax, ay, alt]
    return struct.pack("<%dh" % len(out), *out)


def insert_layer_data(text, layer_name, data_bytes):
    header = f'[node name="{layer_name}" type="TileMapLayer" parent="Уровень"]'
    start = text.index(header)
    end = text.index("\n[node", start)
    block = text[start:end]
    values = ", ".join(str(b if b < 128 else b - 256) for b in data_bytes)
    line = f"tile_map_data = PackedByteArray({values})"
    # drop any previous tile_map_data of this layer, then insert after position
    import re
    block = re.sub(r"tile_map_data = PackedByteArray\([^)]*\)\n", "", block, count=1, flags=re.S)
    pos_end = block.index("\n", block.index("position =")) + 1
    block = block[:pos_end] + line + "\n" + block[pos_end:]
    return text[:start] + block + text[end:]


def main():
    _, _, _, tiles = bt.build()
    rng = random.Random(20251226)
    variants = {}
    atlas = {}
    for t in tiles:
        name = t["name"]
        if name[0] == "road":
            key = ("road", name[1])
            variants[key] = variants.get(key, 0) + 1
            atlas.setdefault(key, []).append((t["source"], t["at"]))
        elif name[0] == "slope":
            atlas.setdefault(("slope", name[1], name[2]), []).append((t["source"], t["at"]))
        elif name[0] == "ledge":
            atlas.setdefault(("ledge", name[1], name[2]), []).append((t["source"], t["at"]))
        elif name[0] == "extra":
            atlas.setdefault(("extra", name[1]), []).append((t["source"], t["at"]))

    ground_profile, water_profile = build_profile()
    ground_cells, water_cells = [], []
    for (x, y), key in sorted(ground_profile.items()):
        spots = atlas[key]
        # every variant is its own atlas cell with alternative 0 (like the fixture):
        # pick a variant cell at random, the alternative index stays 0
        source, (ax, ay) = spots[rng.randrange(len(spots))]
        ground_cells.append((x, y, source, ax, ay, 0))
    for (x, y), key in sorted(water_profile.items()):
        ay = 0 if key == ("water_surface",) else 1
        water_cells.append((x, y, 1, 0, ay, 0))

    text = SCENE.read_text(encoding="utf-8")
    old_path = 'path="res://levels/level1/tiles/tiles.tres" id="tileset"'
    new_path = 'path="res://levels/level1/tiles/road/tiles.tres" id="tileset"'
    assert old_path in text or new_path in text
    text = text.replace(old_path, new_path, 1)
    text = insert_layer_data(text, "Земля", encode(ground_cells))
    text = insert_layer_data(text, "Вода", encode(water_cells))
    SCENE.write_text(text, encoding="utf-8")
    print(f"road painted: {len(ground_cells)} ground cells, {len(water_cells)} water cells")


if __name__ == "__main__":
    main()
