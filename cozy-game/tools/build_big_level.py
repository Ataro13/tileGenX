#!/usr/bin/env python3
"""Assemble the big level 1 scene from the compact starter strip.

    python3 tools/build_big_level.py

Reads tools/check_level_fixture.tscn (the first, compact strip of the level) and
writes levels/level1/level1.tscn: the same opening, then a tall three-route level
(ground, canopy and caves) about 25k px long with bridges, vines, mushroom
trampolines, wooden spikes, torches and grass. Re-running rebuilds the same scene
from the starter strip; afterwards the scene is yours to edit in Godot.

Tile pictures are never moved: new ground/wall tiles are chosen from the existing
TileSet by their neighbour mask, slopes by name from build_tiles.atlas().
Needs numpy and Pillow (through build_tiles).
"""
import re
import sys
from pathlib import Path

from PIL import Image

sys.dont_write_bytecode = True
import build_tiles as bt

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "tools" / "check_level_fixture.tscn"
SCENE = ROOT / "levels" / "level1" / "level1.tscn"
T = 32

# ---------------------------------------------------------------- tile data

def u16(rec, i):
    return rec[i] | (rec[i + 1] << 8)


def s16(rec, i):
    v = u16(rec, i)
    return v - 65536 if v >= 32768 else v


def load_layers(text):
    layers = {}
    for name in ("Фон", "Земля", "Вода"):
        block = re.search(rf'\[node name="{name}" type="TileMapLayer" parent="Уровень"\](.*?)(?=\n\[node |\Z)', text, re.S)
        nums = [int(v) for v in re.findall(r"-?\d+", re.search(r"tile_map_data = PackedByteArray\(([^)]*)\)", block.group(1)).group(1))]
        cells = {}
        for i in range(2, len(nums), 12):
            r = nums[i:i + 12]
            if len(r) < 12:
                break
            cells[(s16(r, 0), s16(r, 2))] = (u16(r, 4), u16(r, 6), u16(r, 8), u16(r, 10))
        layers[name] = cells
    return layers


def encode(cells):
    out = [0, 0]
    for (x, y), (src, ax, ay, alt) in sorted(cells.items()):
        for v in (x, y, src, ax, ay, alt):
            out += [v & 255, (v >> 8) & 255]
    return ", ".join(str(v) for v in out)


_, _, all_tiles = bt.atlas()
tile_by_coord, ground_by_mask, wall_by_mask, slope_by_key, extra_by_name = {}, {}, {}, {}, {}
for t in all_tiles:
    coord = (t["source"], t["at"][0], t["at"][1])
    tile_by_coord[coord] = t
    nm = t["name"]
    if t["source"] == 0 and nm[0] == "ground":
        ground_by_mask.setdefault(t["mask"], []).append(coord)
    elif t["source"] == 0 and nm[0] == "wall":
        wall_by_mask.setdefault(t["mask"], []).append(coord)
    elif t["source"] == 0 and nm[0] == "extra":
        extra_by_name[nm[1]] = coord
    elif nm[0] == "slope":
        base = nm[1]
        for pre in ("sum_", "r_", "i_", "g_"):
            if base.startswith(pre):
                base = base[len(pre):]
                break
        key = f"{nm[3]}_{base}" if len(nm) > 3 else f"{'ice' if nm[2] else 'grass'}_{base}"
        slope_by_key[key] = coord


def choose(cands, x, y):
    return cands[(x * 31 + y * 17 + (x ^ y)) % len(cands)]


def mask_for(occ, x, y):
    mask = 0
    for bit, dx, dy in bt.STEPS:
        if (x + dx, y + dy) in occ:
            mask |= bit
    return bt.tidy(mask)


def recompute(cells, by_mask, want):
    occ = {p for p, c in cells.items() if want(tile_by_coord.get(c[:3]))}
    for (x, y), c in list(cells.items()):
        if want(tile_by_coord.get(c[:3])):
            coord = choose(by_mask[mask_for(occ, x, y)], x, y)
            cells[(x, y)] = (coord[0], coord[1], coord[2], 0)


# ---------------------------------------------------------------- scene text

def num(v):
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else ("%g" % v)
    return str(v)


def vec(x, y):
    return f"Vector2({num(x)}, {num(y)})"


TEXTURES, SCRIPTS = {}, {}
SIZES = {}


def img_size(rel):
    if rel not in SIZES:
        SIZES[rel] = Image.open(ROOT / rel).size
    return SIZES[rel]


blocks = []


def sprite(parent, name, tex, pos, offset, scale=None, flip=False, hframes=0, vframes=0, script=None, props=(), z=None):
    lines = [f'[node name="{name}" type="Sprite2D" parent="{parent}"]', f"position = {vec(*pos)}",
             f'texture = ExtResource("{TEXTURES[tex]}")', "centered = false", f"offset = {vec(*offset)}"]
    if flip:
        lines.append("flip_h = true")
    if scale is not None and scale != (1, 1):
        lines.append(f"scale = {vec(*scale)}")
    if hframes:
        lines.append(f"hframes = {hframes}")
    if vframes:
        lines.append(f"vframes = {vframes}")
    if z is not None:
        lines += [f"z_index = {num(z)}", "z_as_relative = false"]
    if script:
        lines.append(f'script = ExtResource("{SCRIPTS[script]}")')
    lines += [f"{k} = {v}" for k, v in props]
    blocks.append("\n".join(lines))


def plain(node_type, parent, name, pos=None, script=None, props=()):
    lines = [f'[node name="{name}" type="{node_type}" parent="{parent}"]']
    if pos is not None:
        lines.append(f"position = {vec(*pos)}")
    if node_type == "Marker2D":
        lines.append("gizmo_extents = 24.0")
    if script:
        lines.append(f'script = ExtResource("{SCRIPTS[script]}")')
    lines += [f"{k} = {v}" for k, v in props]
    blocks.append("\n".join(lines))


def cx(cell):
    return cell * T + 16


def top(row):
    return row * T + 2


# ---------------------------------------------------------------- the build

def build():
    text = BASE.read_text(encoding="utf-8")
    for m in re.finditer(r'\[ext_resource type="Texture2D" path="res://([^"]+)" id="([^"]+)"\]', text):
        TEXTURES[Path(m.group(1)).stem] = m.group(2)
    for m in re.finditer(r'\[ext_resource type="Script" path="res://([^"]+)" id="([^"]+)"\]', text):
        SCRIPTS[Path(m.group(1)).stem] = m.group(2)

    layers = load_layers(text)
    ground, back, water = layers["Земля"], layers["Фон"], layers["Вода"]

    def rect(layer, x0, x1, y0, y1, coord):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                layer[(x, y)] = coord

    def grect(x0, x1, y0, y1):
        rect(ground, x0, x1, y0, y1, (0, 0, 0, 0))

    def wrect(x0, x1, y0, y1):
        rect(water, x0, x1, y0, y1, (1, 0, 1, 0))
        for x in range(x0, x1 + 1):
            water[(x, y0)] = (1, 0, 0, 0)

    def slope(x, y, key):
        ground[(x, y)] = slope_by_key[key] + (0,)
        ground.setdefault((x, y + 1), (0, 0, 0, 0))

    # ---- ground route, continuing east from the starter strip (surface row 14 = y450)
    for x0, x1 in [(313, 360), (377, 430), (438, 505), (550, 625), (642, 664), (671, 689), (746, 749), (756, 789)]:
        grect(x0, x1, 14, 20)
    # summer-slippery basin: down the wet slope to a low floor, then back up grass
    grect(506, 509, 15, 24)
    grect(510, 545, 18, 24)
    grect(546, 549, 18, 24)
    for x, y in [(506, 14), (507, 15), (508, 16), (509, 17)]:
        slope(x, y, "summer_down45")
    for x, y in [(546, 17), (547, 16), (548, 15), (549, 14)]:
        slope(x, y, "grass_up45")
    # the double-jump mesa (top row 10 = y322, a 4-cell face at x690)
    grect(690, 745, 10, 20)
    grect(746, 758, 10, 13)
    wrect(361, 376, 15, 25)      # bridge pit 1
    wrect(626, 641, 15, 25)      # bridge pit 2

    # ---- towers: ground -> row10 -> row6 -> row2, by slopes, mushrooms and vines
    # row-10 terraces sit on the west banks (solid to the ground); the floors above are
    # thin floating slabs, so the bridges pass underneath the tower stacks
    for x0, x1 in [(350, 360), (466, 490), (600, 625)]:
        grect(x0, x1, 10, 13)
    for x0, x1 in [(362, 390), (476, 516), (616, 642), (732, 758)]:
        grect(x0, x1, 6, 7)
    for x0, x1 in [(376, 430), (520, 562), (650, 688), (746, 772)]:
        grect(x0, x1, 2, 3)
    for base in (346, 462, 596):  # grass ramps up to the row-10 terraces
        grect(base, base + 3, 11, 20)
        for i in range(4):
            slope(base + i, 13 - i, "grass_up45")
    for x, y in [(519, 2), (518, 3), (517, 4), (516, 5)]:   # the old ice, sliding west
        slope(x, y, "ice_up45")
    grect(514, 519, 6, 9)

    # ---- caves below (floor row 28 = y898, deep floor row 36 = y1154)
    for x0, x1 in [(330, 438), (444, 560), (566, 690), (696, 782)]:
        grect(x0, x1, 28, 31)
        rect(back, x0, x1, 22, 27, (0, 6, 10, 0))
    for x0, x1 in [(430, 452), (558, 574)]:
        grect(x0, x1, 36, 39)
        rect(back, x0, x1, 33, 35, (0, 6, 10, 0))
    grect(691, 695, 28, 31)       # rock ramp foot, up to a ledge cave
    grect(696, 724, 24, 27)
    for x, y in [(690, 27), (691, 26), (692, 25), (693, 24)]:
        slope(x, y, "rock_up45")

    # ---- the canopy chain and the sky islands
    canopy = [(-18, 40, 58), (-18, 64, 82), (-18, 88, 106), (-16, 112, 130), (-18, 136, 154),
              (-16, 160, 178), (-16, 184, 202), (-18, 208, 226), (-18, 232, 250), (-18, 256, 274), (-18, 280, 298),
              (-16, 304, 322), (-18, 328, 346), (-18, 352, 370), (-18, 376, 394), (-20, 400, 418), (-20, 424, 442),
              (-18, 448, 466), (-18, 472, 490), (-18, 496, 514), (-16, 520, 538), (-16, 544, 562), (-16, 568, 586),
              (-18, 592, 610), (-18, 616, 634), (-18, 640, 658), (-20, 664, 682), (-20, 688, 706),
              (-18, 712, 730), (-18, 736, 754), (-18, 760, 778)]
    for row, x0, x1 in canopy:
        grect(x0, x1, row, row + 2)
    for x0, x1 in [(176, 200), (470, 494), (676, 700)]:
        grect(x0, x1, -26, -24)
    for x0, x1 in [(178, 205), (468, 495), (668, 695)]:
        grect(x0, x1, -30, -27)

    # hand-painted tufts along the main path, on the Фон layer
    for i, x in enumerate(range(20, 789, 23)):
        name = ("tuft", "flowers_a", "fern_patch", "tuft")[i % 4]
        back.setdefault((x, 13), extra_by_name[name] + (0,))

    recompute(ground, ground_by_mask, lambda t: t is not None and t["name"][0] == "ground")
    recompute(back, wall_by_mask, lambda t: t is not None and t["name"][0] == "wall")

    # ---- new resources
    new_ext = [
        ('Texture2D', 'res://levels/level1/world/wood_spikes.png', 't_spikes'),
        ('Texture2D', 'res://levels/level1/world/mushroom_trampoline.png', 't_bounce'),
        ('Texture2D', 'res://levels/level1/world/horizontal_vine.png', 't_hvine'),
        ('Texture2D', 'res://levels/level1/world/wood_bridge.png', 't_bridge'),
        ('Texture2D', 'res://levels/level1/world/torch.png', 't_torch'),
        ('Texture2D', 'res://levels/level1/world/vine.png', 't_vine'),
        ('Texture2D', 'res://levels/level1/layout/grass_tuft.png', 't_grass'),
        ('Texture2D', 'res://levels/level1/layout/grass_tuft_b.png', 't_grassb'),
        ('Texture2D', 'res://levels/level1/layout/grass_tuft_tall.png', 't_grasstall'),
        ('Texture2D', 'res://levels/level1/layout/flowers_patch.png', 't_flowers'),
        ('Texture2D', 'res://levels/level1/layout/butterflies.png', 't_butterflies'),
        ('Texture2D', 'res://levels/level1/training/portal.png', 't_portal'),
        ('Texture2D', 'res://levels/level1/tiles/summer/runout_puddle.png', 't_puddle'),
        ('Script', 'res://levels/level1/world/wood_spikes.gd', 's_spikes'),
        ('Script', 'res://levels/level1/world/mushroom_trampoline.gd', 's_bounce'),
        ('Script', 'res://levels/level1/world/horizontal_vine.gd', 's_hvine'),
        ('Script', 'res://levels/level1/world/wood_bridge.gd', 's_bridge'),
        ('Script', 'res://levels/level1/world/vine.gd', 's_vine'),
    ]
    for typ, path, rid in new_ext:
        (TEXTURES if typ == 'Texture2D' else SCRIPTS)[Path(path).stem] = rid
    ins = "\n".join(f'[ext_resource type="{t}" path="{p}" id="{i}"]' for t, p, i in new_ext)
    text = text.replace('\n[node name="Level1"', "\n" + ins + '\n\n[node name="Level1"', 1)
    text = re.sub(r"load_steps=\d+", f"load_steps={text.count('[ext_resource') + 1}", text, count=1)
    text = text.replace("length = 10000.0", "length = 25280.0", 1)
    text = text.replace("Пробел в воздухе — второй прыжок, выше первого.",
                        "Глубже в лесу Древо научит тебя второму прыжку. Ух-ху!", 1)
    text = text.replace(r"Умница! Здесь тропа пока обрывается.\nЛозы и новые таланты ждут тебя на следующем острове. Ух-ху!",
                        r"Тропа продолжается: канопия над головой, пещеры под ногами.\nВверх, вниз и снова вверх, Луми! Ух-ху!", 1)

    # ---- far background for the new stretch (same depth trick as the old houses)
    for i, (tex, x, y) in enumerate([("far_house_1", 12500, 190), ("far_house_3", 15200, 250),
                                     ("far_house_5", 18100, 170), ("far_house_2", 20800, 290),
                                     ("far_house_4", 23300, 200)], 16):
        w, h = img_size(f"levels/level1/objects/{tex}.png")
        sprite("ДальниеДомики", f"Домик{i}", tex, (x, y), (-w // 2, -h))
    for i, (tex, x, y) in enumerate([("island_left", 14800, 300), ("island_right", 20200, 260), ("island_left", 23100, 330)], 13):
        w, h = img_size(f"levels/level1/objects/{tex}.png")
        sprite("Острова", f"Остров{i}", tex, (x, y), (-w // 2, -h))
    w, h = img_size("levels/level1/objects/whale.png")
    sprite("Китенок", "Кит3", "whale", (21800, 150), (-w // 2, -h))

    def decor(tex, rel, name, x, y, scale=1.0, flip=False):
        w, h = img_size(rel)
        sprite("Уровень/Декор", name, tex, (x, y), (-round(w / 2), -h), scale=(scale, scale), flip=flip)

    # trees, bushes, ruins and mushrooms along the new ground and terraces
    for i, (tex, rel, x, y, s) in enumerate([
            ("tree", "layout/tree.png", 10576, 450, .9), ("bush", "layout/bush.png", 12512, 450, .9),
            ("ruin", "layout/ruin.png", 13664, 450, .8), ("tree", "layout/tree.png", 15072, 450, 1.0),
            ("bush", "layout/bush.png", 16704, 578, .8), ("tree", "layout/tree.png", 17952, 450, .85),
            ("ruin", "layout/ruin.png", 19552, 450, .95), ("bush", "layout/bush.png", 20832, 450, .9),
            ("tree", "layout/tree.png", 22464, 322, .7), ("bush", "layout/bush.png", 23328, 322, .8),
            ("tree", "layout/tree.png", 24864, 450, .9), ("mushrooms", "world/mushrooms.png", 11552, 898, .8),
            ("mushrooms", "world/mushrooms.png", 16672, 898, .7), ("mushrooms", "world/mushrooms.png", 21152, 898, .9),
            ("bush", "layout/bush.png", 3216, -574, .55), ("bush", "layout/bush.png", 9632, -574, .55),
            ("bush", "layout/bush.png", 16032, -510, .55), ("bush", "layout/bush.png", 22432, -638, .55)]):
        decor(tex, f"levels/level1/{rel}", f"Новое{i + 1}", x, y, s, i % 3 == 0)

    # grass everywhere the eye lands: ground, terraces, canopy, cave mouths
    grass_surfaces = [(313, 360, 14), (377, 430, 14), (438, 505, 14), (510, 545, 18), (550, 625, 14),
                      (642, 664, 14), (671, 689, 14), (690, 745, 10), (746, 749, 14), (756, 789, 14),
                      (350, 360, 10), (466, 490, 10), (600, 625, 10), (362, 390, 6), (476, 516, 6),
                      (616, 642, 6), (732, 758, 6), (376, 430, 2), (520, 562, 2), (650, 688, 2), (746, 772, 2)]
    gi = 0
    for x0, x1, row in grass_surfaces:
        x = x0 + 4
        while x < x1 - 2:
            gi += 1
            tex, rel = [("grass_tuft", "layout/grass_tuft.png"), ("grass_tuft_b", "layout/grass_tuft_b.png"),
                        ("flowers_patch", "layout/flowers_patch.png"), ("grass_tuft_tall", "layout/grass_tuft_tall.png")][gi % 4]
            decor(tex, f"levels/level1/{rel}", f"Трава{gi}", cx(x), top(row) + 2, .7 + (gi % 3) * .12, gi % 5 == 0)
            x += 7 + gi % 4
    for x0, x1, row in canopy[::2]:       # sparser grass up in the canopy
        for x in (x0 + 6, x1 - 5):
            gi += 1
            decor("grass_tuft_tall", "levels/level1/layout/grass_tuft_tall.png", f"Трава{gi}", cx(x), top(row) + 2, .6, x % 3 == 0)
    for x in range(335, 782, 37):          # mossy tufts in the caves
        gi += 1
        decor("grass_tuft_b", "levels/level1/layout/grass_tuft_b.png", f"Трава{gi}", cx(x), 900, .6, x % 2 == 0)
    for i, (x, y) in enumerate([(1000, 320), (7000, 290), (13200, 240), (19000, 170), (23200, -210)], 1):
        sprite("Уровень/Декор", f"Бабочки{i}", "butterflies", (x, y), (-40, -28), scale=(1.2, 1.2), hframes=4)
    sprite("Уровень/Декор", "ПорталФинал", "portal", (24800, 450), (-70, -148), hframes=12)
    w, h = img_size("levels/level1/tiles/summer/runout_puddle.png")
    sprite("Уровень/Декор", "Лужа", "runout_puddle", (16704, 578), (-w // 2, -h + 4))

    # torches: checkpoints, cave floors, tower tops
    torch_spots = [(10880, 450), (16800, 450), (21400, 450), (24600, 450), (11264, 898), (12800, 898),
                   (16000, 898), (19200, 898), (22400, 898), (11808, 322), (15440, 322), (19968, 322),
                   (12240, 194), (4112, -574), (16320, -510), (22048, -638)]
    for i, (x, y) in enumerate(torch_spots, 1):
        sprite("Уровень/Декор", f"Факел{i}", "torch", (x, y), (-36, -136), scale=(.85, .85), hframes=8)
    for i, (x, y) in enumerate([(11008, 450), (13952, 898), (24800, 450)], 3):
        w, h = img_size("levels/level1/training/sign.png")
        sprite("Уровень/Декор", f"Табличка{i}", "sign", (x, y), (-w // 2, -h))

    # ---- walkable things: platforms in canopy gaps, bridges, horizontal vines
    pn = 100
    for i in range(len(canopy) - 1):
        if i % 2:
            continue
        (r0, _, x1), (r1, x2, _) = canopy[i], canopy[i + 1]
        if 3 <= x2 - x1 - 1 <= 8:
            pn += 1
            sprite("Уровень/Уступы", f"platform_{pn}", "platform", (cx((x1 + x2) // 2), top(r0)), (-68, -5),
                   script="platform", props=[("half_width", "62.0"), ("grab", "true")])
    for name, x, y in [("УступПещера", 13456, 706), ("УступМост1", 11792, 386), ("УступМост2", 20288, 386)]:
        sprite("Уровень/Уступы", name, "platform", (x, y), (-68, -5), script="platform",
               props=[("half_width", "62.0"), ("grab", "false")])
    sprite("Уровень/Уступы", "Мост1", "wood_bridge", (11792, 450), (-320, -30), scale=(.8, .8),
           script="wood_bridge", props=[("half_width", "240.0"), ("grab", "false")])
    sprite("Уровень/Уступы", "Мост2", "wood_bridge", (20288, 450), (-320, -30), scale=(.8, .8),
           script="wood_bridge", props=[("half_width", "240.0"), ("grab", "false")])
    sprite("Уровень/Уступы", "МостПещера", "wood_bridge", (14112, 898), (-320, -30), scale=(.3, .3),
           script="wood_bridge", props=[("half_width", "96.0"), ("grab", "false")])
    sprite("Уровень/Уступы", "ЛианаШахта", "horizontal_vine", (13840, 446), (-256, -14), scale=(.44, .44),
           script="horizontal_vine", props=[("half_width", "100.0"), ("grab", "false")])
    sprite("Уровень/Уступы", "ЛианаФинал", "horizontal_vine", (24096, 446), (-256, -14), scale=(.38, .38),
           script="horizontal_vine", props=[("half_width", "92.0"), ("grab", "false")])
    sprite("Уровень/Уступы", "ЛианаПещера", "horizontal_vine", (18016, 894), (-256, -14), scale=(.38, .38),
           script="horizontal_vine", props=[("half_width", "92.0"), ("grab", "false")])

    # mushroom trampolines: (cell, surface row) — the cap top is 98 px above the ground it stands on
    for i, (cell, row) in enumerate([(343, 14), (355, 10), (382, 6), (482, 10), (496, 6), (622, 10), (632, 6),
                                     (738, 10), (748, 6), (192, -16), (188, -26), (480, -16), (482, -26),
                                     (688, -20), (692, -26), (441, 36), (566, 36), (420, 28)], 1):
        sprite("Уровень/Уступы", f"Гриб{i}", "mushroom_trampoline", (cx(cell), top(row) - 98), (-72, -12),
               script="mushroom_trampoline", props=[("half_width", "52.0")])

    # vertical vines: (cell, top row, bottom y)
    for i, (cell, trow, bottom) in enumerate([(112, -16, 162), (386, 6, 450), (384, 2, 194), (430, -20, 66),
                                              (508, 6, 482), (560, -16, 66), (636, 6, 322), (688, -20, 66),
                                              (752, 6, 450), (772, -18, 66), (434, 14, 898), (667, 14, 898),
                                              (428, 14, 898), (752, 14, 898)], 1):
        # (752,14,898) is the same shaft as (752,6,450) seen from below; keep both out of the way:
        if i == 14:
            continue
        y0, ln = top(trow), bottom - top(trow)
        sprite("Уровень/Уступы", f"Лиана{i}", "vine", (cx(cell), y0), (-20, 0), scale=(1, ln / 302),
               script="vine", props=[("length", f"{float(ln)}")])

    # wooden spikes, stars, checkpoints, blots, obstacles
    for i, (x, y) in enumerate([(13008, 450), (18960, 450), (16656, 898), (24720, 450)], 1):
        sprite("Уровень/Преграды", f"Шипы{i}", "wood_spikes", (x, y), (-112, -68),
               script="wood_spikes", props=[("half_width", "96.0")])
    star_spots = []
    for row, x0, x1 in canopy:
        star_spots.append((cx((x0 + x1) // 2), top(row) - 48))
    for x0, x1 in [(176, 200), (470, 494), (676, 700)]:
        star_spots += [(cx(x0 + 6), top(-26) - 48), (cx(x1 - 6), top(-26) - 48)]
    for x0, x1 in [(178, 205), (468, 495), (668, 695)]:
        star_spots.append((cx((x0 + x1) // 2), top(-30) - 48))
    for x0, x1, row in [(350, 360, 10), (476, 516, 6), (520, 562, 2), (616, 642, 6), (650, 688, 2), (732, 758, 6), (746, 772, 2)]:
        star_spots.append((cx((x0 + x1) // 2), top(row) - 48))
    for cell in range(330, 790, 29):
        star_spots.append((cx(cell), 410))
    for cell in range(345, 780, 31):
        star_spots.append((cx(cell), 858))
    for i, (x, y) in enumerate(star_spots, 30):
        sprite("Уровень/Осколки", f"Осколок{i}", "star", (x, y), (-12, -12), script="star")
    for i, (x, y) in enumerate([(10880, 450), (13920, 898), (16800, 450), (17600, 898), (21400, 450),
                                (24600, 450), (21600, -958), (6160, -510)], 7):
        w, h = img_size("levels/level1/training/sign.png")
        sprite("Уровень/Чекпоинты", f"Точка{i}", "sign", (x, y), (-w // 2, -h), script="checkpoint")
    for i, (x, y) in enumerate([(15056, 450), (20496, 898), (21776, 450), (16016, 898), (11536, 322),
                                (24336, 450), (8016, -574), (20176, 194)], 9):
        plain("Node2D", "Уровень/Враги", f"Клякса{i}", (x, y), script="blot")
    sprite("Уровень/Преграды", "ДымПещера", "smoke", (17296, 898), (-48, -212), hframes=12,
           script="obstacle", props=[('kind', '"дым"'), ("half_width", "34.0")])
    sprite("Уровень/Преграды", "КолючкиФинал", "brambles", (24304, 450), (-75, -187),
           script="obstacle", props=[('kind', '"колючки"'), ("half_width", "66.0")])

    # owl points for the new things
    import json
    for name, x, y, lesson, txt, skill in [
            ("СовунДвойной", 10400, 450, "double", "Древо хранит и второй прыжок. Открой его клавишей I — это 2 осколка.\nПробел в воздухе — ещё раз, выше первого. Забирайся на высокие уступы!", "double"),
            ("СовунГриб", 10976, 450, "mushroom", "Видишь гриб с большой шляпкой? Прыгни на неё — подбросит выше обычного прыжка.", ""),
            ("СовунМост", 11792, 450, "bridge", "Деревянный мост! По таким переходят пропасти и воду.", ""),
            ("СовунЛиана", 13840, 450, "hvines", "Живая лиана натянута между берегами. По ней идут, как по мостику.", ""),
            ("СовунЛето", 16200, 450, "summer", "Мокрая летняя трава скользкая не хуже льда. Вниз — с ветерком!", ""),
            ("СовунНиз", 13920, 898, "cave", "Пещеры под тропой хранят осколки — и шипы. Смотри под ноги, Луми.", ""),
            ("СовунНебо", 6160, -510, "sky", "Выше канопии — небесные островки. Грибы подбросят и туда.", ""),
            ("СовунФинал2", 24800, 450, "end2", "Ух-ху! Большой остров пройден — сверху донизу. Древо довольно тобой!", "")]:
        props = [("lesson_id", json.dumps(lesson, ensure_ascii=False)), ("lines", json.dumps(txt, ensure_ascii=False)),
                 ("trigger_radius", "260.0")]
        if skill:
            props.append(("skill_hint", json.dumps(skill, ensure_ascii=False)))
        plain("Marker2D", "Уровень/ТочкиСовуна", name, (x, y), script="owl_point", props=props)

    # ---- write tile data and append nodes
    for name in ("Фон", "Земля", "Вода"):
        pat = rf'(\[node name="{name}" type="TileMapLayer" parent="Уровень"\][^\[]*?tile_map_data = PackedByteArray\()[^)]*(\))'
        text, n = re.subn(pat, lambda m: m.group(1) + encode(layers[name]) + m.group(2), text, count=1, flags=re.S)
        assert n == 1, name
    text = text.rstrip() + "\n\n" + "\n\n".join(blocks) + "\n"
    SCENE.write_text(text, encoding="utf-8")
    print("wrote", SCENE)
    for name, cells in layers.items():
        xs = [c[0] for c in cells]
        ys = [c[1] for c in cells]
        print(name, len(cells), "cells x", min(xs), max(xs), "y", min(ys), max(ys))
    print("new nodes:", len(blocks), "stars total:", 29 + len(star_spots))


if __name__ == "__main__":
    build()
