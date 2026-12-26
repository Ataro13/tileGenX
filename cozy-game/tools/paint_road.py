#!/usr/bin/env python3
"""Paints the long road into levels/level1/level1.tscn as SPRITE prefabs.

    python3 tools/paint_road.py

The road is built the Dead Forest way: painted terrain sprites (converted in
tools/build_road_art.py) laid along the profile — flat strip segments, slope
wedges with stepped collision, end caps — under a new "Дорога" group. No tiles
on the road: the Земля/Фон layers are emptied and Вода keeps no cells for now
(its animated water tileset stays assigned, ready to paint a pond later).

Profile for now: ONE straight flat strip at y=450 made of a single segment
texture (road_flat_a repeated, seamless by construction) — one layer, nothing
else. Slopes/caps/pond prefabs stay in prefabs/ as assets for later.

The painter is re-runnable: it removes its own previous output (the Дорога
group, its instances, the managed ext_resources and decor instances) first.
It also renders prefabs/road/road_preview.png from the placements.
"""
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_road_art as bra

SCENE = Path(__file__).resolve().parent.parent / "levels" / "level1" / "level1.tscn"
PREFAB_DIR = Path(__file__).resolve().parent.parent / "levels" / "level1" / "prefabs"
MANAGED_EXT = {"r_flat_a", "r_flat_b", "r_flat_c", "r_slope_d", "r_slope_u",
               "r_cap_l", "r_cap_r", "p_platform", "p_checkpoint", "p_torch",
               "p_mushrooms", "p_flowers", "p_grass"}
DECOR_NAMES = {"ЗнакДороги", "ФакелДороги", "ГрибыДороги", "ЦветыДороги",
               "ТраваДороги", "ЦветыДороги2", "ПрыжокПровал"}


def build_placements(cfg):
    """Returns (placements, decor, water_cells, end_x). Placements are
    (ext_id, x, y) node top-left positions in world pixels."""
    seg_w, seg_surf = cfg["strip_w"], cfg["strip_surf"]
    surf = 450                       # Старт stands on y=450
    placements = [("r_flat_a", i * seg_w, surf - seg_surf) for i in range(68)]
    decor = [
        ("p_checkpoint", "ЗнакДороги", "Уровень/Чекпоинты", 3300, surf),
        ("p_torch", "ФакелДороги", "Уровень/Декор", 4840, surf),
        ("p_mushrooms", "ГрибыДороги", "Уровень/Декор", 1700, surf),
        ("p_flowers", "ЦветыДороги", "Уровень/Декор", 700, surf),
        ("p_grass", "ТраваДороги", "Уровень/Декор", 2900, surf),
        ("p_flowers", "ЦветыДороги2", "Уровень/Декор", 8200, surf),
    ]
    return placements, decor, [], 68 * seg_w


def encode_water(cells):
    out = [0]
    for x, y, source, ax, ay, alt in cells:
        out += [x, y, source, ax, ay, alt]
    return struct.pack("<%dh" % len(out), *out)


def block_name_parent(header):
    m = re.search(r'name="([^"]+)"', header)
    p = re.search(r'parent="([^"]+)"', header)
    return (m.group(1) if m else ""), (p.group(1) if p else "")


def split_blocks(lines):
    preamble, blocks, cur = [], [], None
    for ln in lines:
        if ln.startswith("[node "):
            if cur is not None:
                blocks.append(cur)
            cur = [ln]
        elif cur is None:
            preamble.append(ln)
        else:
            cur.append(ln)
    if cur is not None:
        blocks.append(cur)
    return preamble, blocks


def instance_block(name, parent, ext_id, pos):
    return [f'[node name="{name}" parent="{parent}" instance=ExtResource("{ext_id}")]',
            f"position = Vector2({pos[0]}, {pos[1]})", ""]


def main():
    cfg = bra.build()
    placements, decor, water_cells, end_x = build_placements(cfg)

    lines = SCENE.read_text(encoding="utf-8").split("\n")
    preamble, blocks = split_blocks(lines)

    # drop managed ext_resources from the preamble
    def managed_ext(ln):
        m = re.search(r'id="([^"]+)"', ln)
        return ln.startswith("[ext_resource") and m and m.group(1) in MANAGED_EXT

    preamble = [ln for ln in preamble if not managed_ext(ln)]
    text_pre = "\n".join(preamble)
    text_pre = text_pre.replace('path="res://levels/level1/tiles/road/tiles.tres" id="tileset"',
                                'path="res://levels/level1/tiles/water.tres" id="tileset"', 1)
    assert 'tiles/water.tres' in text_pre, "tileset ext_resource not found"
    new_ext = [
        '[ext_resource type="PackedScene" path="res://levels/level1/prefabs/road_flat_a.tscn" id="r_flat_a"]',
        '[ext_resource type="PackedScene" path="res://levels/level1/prefabs/checkpoint.tscn" id="p_checkpoint"]',
        '[ext_resource type="PackedScene" path="res://levels/level1/prefabs/torch.tscn" id="p_torch"]',
        '[ext_resource type="PackedScene" path="res://levels/level1/prefabs/mushrooms.tscn" id="p_mushrooms"]',
        '[ext_resource type="PackedScene" path="res://levels/level1/prefabs/flowers.tscn" id="p_flowers"]',
        '[ext_resource type="PackedScene" path="res://levels/level1/prefabs/grass.tscn" id="p_grass"]',
    ]
    preamble = text_pre.split("\n") + new_ext + [""]

    # filter blocks: drop our previous road/decor output, clean Земля/Фон/Вода
    data = ", ".join(str(b if b < 128 else b - 256) for b in encode_water(water_cells))
    water_line = f"tile_map_data = PackedByteArray({data})"
    kept = []
    for block in blocks:
        name, parent = block_name_parent(block[0])
        if name == "Дорога" or parent == "Уровень/Дорога" or name in DECOR_NAMES:
            continue
        if name in ("Земля", "Фон"):
            block = [ln for ln in block if not ln.startswith("tile_map_data") and not ln.startswith("tile_set =")]
        if name == "Вода":
            block = [ln for ln in block if not ln.startswith("tile_map_data")]
            for i, ln in enumerate(block):
                if ln.startswith("position ="):
                    block.insert(i + 1, water_line)
                    break
        kept.append(block)
    blocks = kept

    def find_group(group_name):
        for i, block in enumerate(blocks):
            if block_name_parent(block[0]) == (group_name, "Уровень"):
                return i
        raise AssertionError(f"group {group_name} not found")

    # road group right after Земля, instances inside it
    road_group = ['[node name="Дорога" type="Node2D" parent="Уровень"]',
                  "z_index = 0", "z_as_relative = false", ""]
    road_blocks = [instance_block(f"Сегмент{i + 1}", "Уровень/Дорога", ext_id, (x, y))
                   for i, (ext_id, x, y) in enumerate(placements)]
    gi = find_group("Земля")
    blocks[gi + 1:gi + 1] = [road_group] + road_blocks

    # decor into its groups
    decor_blocks = {}
    for ext_id, name, parent, x, y in decor:
        decor_blocks.setdefault(parent, []).append(instance_block(name, parent, ext_id, (x, y)))
    for parent, blks in decor_blocks.items():
        group = parent.split("/")[-1]
        gi = find_group(group)
        blocks[gi + 1:gi + 1] = blks

    out_lines = preamble + [ln for block in blocks for ln in block]
    text = "\n".join(out_lines)
    steps = text.count("[ext_resource") + text.count("[sub_resource") + 1
    text = re.sub(r"load_steps=\d+", f"load_steps={steps}", text, count=1)
    SCENE.write_text(text, encoding="utf-8")
    print(f"sprite road painted: {len(placements)} segments + {len(decor)} decor, "
          f"{len(water_cells)} water cells, road ends at x={end_x}")

    render_preview(cfg, placements)


def render_preview(cfg, placements):
    from PIL import Image, ImageDraw
    tex_for = {"r_flat_a": "strip_a.png", "r_flat_b": "strip_b.png", "r_flat_c": "strip_c.png",
               "r_slope_d": "slope_down.png", "r_slope_u": "slope_up.png",
               "r_cap_l": "cap_l.png", "r_cap_r": "cap_r.png"}
    y0, y1 = 240, 720
    img = Image.new("RGBA", (9000, y1 - y0), (30, 36, 72, 255))
    d = ImageDraw.Draw(img)
    for gy in range(0, y1 - y0, 160):
        d.rectangle((0, gy, 9000, gy + 79), fill=(38, 44, 84, 255))
    for ext_id, x, y in placements:
        if ext_id in tex_for:
            im = Image.open(PREFAB_DIR / "road" / tex_for[ext_id]).convert("RGBA")
            img.paste(im, (x, y - y0), im)
    img.save(PREFAB_DIR / "road" / "road_preview.png")
    print("preview rendered:", img.size)


if __name__ == "__main__":
    main()
