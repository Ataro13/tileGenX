#!/usr/bin/env python3
"""Turns the drawings in source/level1 into the object pictures of the level.

    python3 tools/build_level.py            # redraw the pictures and the preview

Needs numpy and Pillow. The places of objects live in levels/level1/level1.tscn and are
edited in Godot; this script only reads them for the preview.
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source" / "level1"
OUT = ROOT / "levels" / "level1"
ART = OUT / "objects"
SCENE = OUT / "level1.tscn"
HAZE = np.array((100, 112, 180))     # distant things fade towards the sky
VIEW = (960, 540)
LENGTH = 2880               # how far Lumi can walk, in pixels
GROUND_Y = 450              # where her feet stand


def rgb(name):
    return Image.open(SRC / f"{name}.png").convert("RGB")


def keyed(name):
    """Removes the flat magenta screen, together with its blended edge."""
    a = np.array(rgb(name)).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mask = ~((r > 150) & (b > 150) & (g < 110) & (np.abs(r - b) < 80))
    mask = np.array(Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3))) > 0
    return Image.fromarray(np.dstack([a, mask * 255]).astype(np.uint8), "RGBA")


def without_cliffs(im):
    """The island drawing also caught two bits of the foreground cliffs: erase them."""
    a = np.array(im)
    draw = ImageDraw.Draw(holes := Image.new("L", im.size, 0))
    for outline in ([(0, 340), (110, 420), (215, 520), (340, 575), (500, 640), (500, 700), (0, 700)],
                    [(1180, 700), (1250, 590), (1350, 520), (1440, 440), (1600, 400), (1600, 700)]):
        draw.polygon([(round(x / 1.5) + 200, round(y / 1.5) + 250) for x, y in outline], fill=255)
    a[..., 3][np.array(holes) > 0] = 0
    return Image.fromarray(a, "RGBA")


def star_bridge(im):
    """The drawn bridge glows into the screen colour and keys badly, so it is redrawn here."""
    a = np.array(im)
    a[:, 628:808, 3] = 0
    im = Image.fromarray(a, "RGBA")
    draw = ImageDraw.Draw(im)
    start, pull, end = np.array((590, 512)), np.array((718, 402)), np.array((848, 512))
    path = [tuple((1 - t) ** 2 * start + 2 * (1 - t) * t * pull + t ** 2 * end) for t in np.linspace(0, 1, 40)]
    for width, colour in ((24, (32, 24, 72)), (18, (138, 122, 214)), (8, (200, 188, 250))):
        draw.line(path, fill=(*colour, 255), width=width, joint="curve")
    for i in range(2, 39, 4):
        x, y = path[i]
        r = 11 if i % 8 == 2 else 8
        y -= 3 if i % 8 == 2 else 15
        draw.polygon([(x, y - r), (x + r * 0.3, y - r * 0.3), (x + r, y), (x + r * 0.3, y + r * 0.3),
                      (x, y + r), (x - r * 0.3, y + r * 0.3), (x - r, y), (x - r * 0.3, y - r * 0.3)],
                     fill=(255, 232, 130, 255))
        draw.rectangle((x - 2, y - 2, x + 2, y + 2), fill=(255, 255, 236, 255))
    return im


def pixels(im, size, colours=128):
    """The same treatment as Lumi: a small palette and one solid colour per pixel, never a blend."""
    im = im.convert("RGBA")
    alpha = np.array(im.getchannel("A")) > 127
    solid = np.array(im.convert("RGB"))[alpha]
    palette = Image.fromarray(solid[None]).quantize(colours, method=Image.Quantize.MEDIANCUT)
    index = np.array(im.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE))
    best, score = np.zeros(size[::-1], int), np.zeros(size[::-1])
    cover = np.zeros(size[::-1])
    for i in np.unique(index[alpha]):
        share = np.array(Image.fromarray(((index == i) & alpha).astype(np.float32)).resize(size, Image.Resampling.BOX))
        cover += share
        best[share > score] = i
        score = np.maximum(score, share)
    table = np.array(palette.getpalette()).reshape(-1, 3)
    return Image.fromarray(np.dstack([table[best], (cover > 0.5) * 255]).astype(np.uint8), "RGBA")


def mirrored(im):
    """A strip next to its mirror image repeats without a seam."""
    out = Image.new("RGBA", (im.width * 2, im.height), (0, 0, 0, 0))
    out.paste(im, (0, 0))
    out.paste(im.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (im.width, 0))
    return out


def sized(im, width=None, height=None):
    im = im.crop(im.getbbox())
    k = width / im.width if width else height / im.height
    return pixels(im, (round(im.width * k), round(im.height * k)))


def sky():
    return pixels(rgb("sky"), VIEW)


def mountains():
    im = keyed("mountains")
    return mirrored(pixels(im.crop(im.getbbox()), (960, 290)))


def tree():
    return sized(keyed("tree"), height=396)


def islands():
    """The two near islands and the bridge as separate objects, plus where they belong."""
    crop = (270, 270, 1160, 640)
    clean = without_cliffs(keyed("islands"))
    a = np.array(clean)
    a[:, 628:808, 3] = 0
    clean = Image.fromarray(a, "RGBA")
    blank = np.zeros_like(a)
    blank[:, 628:808, 3] = 0
    bridge = star_bridge(Image.fromarray(blank, "RGBA"))
    k = 360 / 872                                   # one scale for all three, so the bridge still fits
    art, places = {}, {}
    for name, im, window in [("island_left", clean, (270, 270, 628, 640)), ("bridge", bridge, (560, 380, 880, 560)),
                             ("island_right", clean, (808, 270, 1160, 640))]:
        part = im.crop(window)
        box = part.getbbox()
        part = part.crop(box)
        art[name] = pixels(part, (round(part.width * k), round(part.height * k)))
        # bottom centre of the piece inside the group
        cx = (window[0] + (box[0] + box[2]) / 2 - crop[0]) * k
        bottom = (window[1] + box[3] - crop[1]) * k
        places[name] = (round(cx), round(bottom))
    return art, places


def far_houses():
    """Every small distant island becomes its own faded object."""
    im = keyed("far_houses")
    small = np.array(im.getchannel("A").resize((im.width // 4, im.height // 4), Image.Resampling.NEAREST)) > 0
    h, w = small.shape
    seen = np.zeros_like(small)
    found = []
    for y0, x0 in zip(*np.nonzero(small)):
        if seen[y0, x0]:
            continue
        seen[y0, x0] = True
        todo, part, cut = [(y0, x0)], [], False
        while todo:
            y, x = todo.pop()
            part.append((y, x))
            cut |= x < 2 or x > w - 3
            for ny in (y - 1, y, y + 1):
                for nx in (x - 1, x, x + 1):
                    if 0 <= ny < h and 0 <= nx < w and small[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        todo.append((ny, nx))
        if not cut and len(part) > 300:
            found.append(part)
    found.sort(key=lambda part: min(x for _, x in part))
    out = {}
    for i, part in enumerate(found, 1):
        mine = np.zeros_like(small)
        for y, x in part:
            mine[y, x] = True
        mine = Image.fromarray(mine.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3)).resize(im.size, Image.Resampling.NEAREST)
        a = np.array(im)
        a[..., 3][np.array(mine) == 0] = 0
        one = Image.fromarray(a, "RGBA")
        one = one.crop(one.getbbox())
        a = np.array(pixels(one, (round(one.width * 0.5), round(one.height * 0.5)), 64)).astype(float)
        grey = a[..., :3].mean(-1, keepdims=True)
        a[..., :3] += (grey - a[..., :3]) * 0.2                     # less saturated
        a[..., :3] += (HAZE - a[..., :3]) * 0.42                    # and further away
        out[f"far_house_{i}"] = Image.fromarray(a.astype(np.uint8), "RGBA")
    return out


def lumi_house():
    return sized(keyed("lumi_house"), height=200)


def whale():
    """The whale glows, so its edge stays soft: opacity follows how much it differs from the backdrop."""
    a = np.array(rgb("whale")).astype(float)
    far = np.abs(a - a[3, 3]).sum(-1)
    alpha = np.clip((far - 24) / 300, 0, 1)
    im = Image.fromarray(np.dstack([a, alpha * 235]).astype(np.uint8), "RGBA")
    box = Image.fromarray((alpha > 0.25).astype(np.uint8) * 255).getbbox()
    im = im.crop((box[0] - 12, box[1] - 12, box[2] + 12, box[3] + 12))
    return im.resize((200, round(200 * im.height / im.width)), Image.Resampling.BOX)


def ground():
    im = keyed("ground")
    a = np.array(im)
    cover = (a[..., 3] > 0).mean(axis=1)
    top = int(np.argmax(cover > 0.95))                                     # first solid row of grass
    k = 0.75
    above = 14                                                             # grass tufts and mushrooms
    below = VIEW[1] - GROUND_Y
    cut = im.crop((0, top - round(above / k), im.width, top + round(below / k)))
    return mirrored(pixels(cut, (round(im.width * k), above + below), 192)), above


def build():
    ART.mkdir(parents=True, exist_ok=True)
    grass, above = ground()
    main, places = islands()
    art = {"sky": sky(), "mountains": mountains(), "tree": tree(), "whale": whale(), "ground": grass,
           "lumi_house": lumi_house(), **main, **far_houses()}
    for name, im in art.items():
        im.save(ART / f"{name}.png")
    if "--scene" in sys.argv:
        sys.exit("level1.tscn holds the painted level now and is never regenerated")
    return art


def write_scene(art, places, grass_top):
    """The starting arrangement. Objects stand on their bottom centre, so y = where they touch down."""
    textures, nodes = [], []

    def texture(name):
        if name not in textures:
            textures.append(name)
        return textures.index(name) + 1

    def sprite(node, parent, name, x, y, corner=False):
        lines = [f'[node name="{node}" type="Sprite2D" parent="{parent}"]', f"position = Vector2({x}, {y})",
                 f'texture = ExtResource("t{texture(name)}")', "centered = false"]
        if not corner:
            lines.append(f"offset = Vector2({-(art[name].width // 2)}, {-art[name].height})")
        nodes.append("\n".join(lines))

    def layer(node, scroll, repeat=0):
        lines = [f'[node name="{node}" type="Parallax2D" parent="."]', f"scroll_scale = Vector2({scroll}, 1)"]
        if repeat:
            lines += [f"repeat_size = Vector2({repeat}, 0)", "repeat_times = 3"]
        nodes.append("\n".join(lines))

    def group(node, kind="Node2D", parent=".", extra=""):
        nodes.append(f'[node name="{node}" type="{kind}" parent="{parent}"]' + extra)

    layer("Небо", 0)
    sprite("Картинка", "Небо", "sky", 0, 0, corner=True)
    layer("Горы", 0.1, art["mountains"].width)
    sprite("Картинка", "Горы", "mountains", 0, 270, corner=True)
    layer("ДальниеДомики", 0.13)
    spots = [(75, 232), (548, 152), (392, 405), (905, 150), (1130, 320), (1290, 190)]
    far = [n for n in art if n.startswith("far_house_")]
    for i, (name, (x, y)) in enumerate(zip(far, spots), 1):
        sprite(f"Домик{i}", "ДальниеДомики", name, x, y)
    layer("Древо", 0.16)
    sprite("ДревоЭха", "Древо", "tree", 735, 548)
    layer("Китенок", 0.2)
    sprite("Кит", "Китенок", "whale", 300, 165)
    layer("Острова", 0.3)
    for node, name in [("ОстровЛевый", "island_left"), ("Мост", "bridge"), ("ОстровПравый", "island_right")]:
        x, y = places[name]
        sprite(node, "Острова", name, 205 + x, 165 + y)
    group("Земля")
    for i in range(2):
        sprite(f"Кусок{i + 1}", "Земля", "ground", i * art["ground"].width, grass_top, corner=True)
    group("Декорации")
    sprite("ДомЛуми", "Декорации", "lumi_house", 140, 458)
    group("Враги")
    for i, x in enumerate((760, 1620, 2450), 1):
        group(f"Клякса{i}", parent="Враги", extra=f'\nposition = Vector2({x}, {GROUND_Y})\nscale = Vector2(1.5, 1.5)\nscript = ExtResource("blot")')
    group("Старт", "Marker2D", extra=f"\nposition = Vector2(262, {GROUND_Y})\ngizmo_extents = 24.0")
    head = [f"[gd_scene load_steps={len(textures) + 3} format=3]", "",
            '[ext_resource type="Script" path="res://levels/level1/level1.gd" id="script"]',
            '[ext_resource type="Script" path="res://enemies/blot.gd" id="blot"]']
    head += [f'[ext_resource type="Texture2D" path="res://levels/level1/objects/{n}.png" id="t{i}"]' for i, n in enumerate(textures, 1)]
    root = f'[node name="Level1" type="Node2D"]\nscript = ExtResource("script")\nlength = {LENGTH}.0\nground_y = {GROUND_Y}.0'
    SCENE.write_text("\n".join(head) + "\n\n" + root + "\n\n" + "\n\n".join(nodes) + "\n", encoding="utf-8")


def read_scene():
    """Sprites of the scene as (picture, x, y, scroll, repeat), in drawing order."""
    text = SCENE.read_text(encoding="utf-8")
    paths = {m[2]: m[1] for m in re.finditer(r'\[ext_resource type="Texture2D"[^\]]*?path="([^"]+)"[^\]]*?id="([^"]+)"', text)}
    layers, out = {}, []

    def vector(body, key, default):
        m = re.search(rf"^{key} = Vector2\(([-\d.]+), ([-\d.]+)\)", body, re.M)
        return (float(m[1]), float(m[2])) if m else default

    for block in re.split(r"\n(?=\[node )", text):
        head, _, body = block.partition("\n")
        name, parent = re.search(r'name="([^"]+)"', head), re.search(r'parent="([^"]+)"', head)
        if not name or not parent:
            continue
        depths = {"Небо": 0.0, "Горы": 0.1, "ДальниеДомики": 0.2, "Древо": 0.16, "Китенок": 0.2, "Острова": 0.3}
        if 'type="Parallax2D"' in head:
            layers[name[1]] = (vector(body, "scroll_scale", (1, 1))[0], vector(body, "repeat_size", (0, 0))[0], vector(body, "position", (0, 0)))
        elif name[1] in depths:
            layers[name[1]] = (depths[name[1]], 0, vector(body, "position", (0, 0)))
        m = re.search(r'^texture = ExtResource\("([^"]+)"\)', body, re.M)
        if 'type="Sprite2D"' in head and m:
            scroll, repeat, base = layers.get(parent[1], (1.0, 0, (0, 0)))
            pos, off = vector(body, "position", (0, 0)), vector(body, "offset", (0, 0))
            path = ROOT / paths[m[1]].replace("res://", "")
            out.append((path.stem, base[0] + pos[0] + off[0], base[1] + pos[1] + off[1], scroll, repeat))
    return out


def view(art, scene, camera):
    """What the screen shows when its left edge is at `camera`."""
    screen = Image.new("RGBA", VIEW, (0, 0, 0, 255))
    for name, x, y, scroll, repeat in scene:
        im = art[name]
        x, y = x - camera * scroll, round(y)
        places = [x]
        if repeat:
            x %= repeat
            places = [x - repeat, x, x + repeat]
        for x in places:
            x = round(x)
            if -im.width < x < VIEW[0]:
                screen.alpha_composite(im, (max(x, 0), max(y, 0)), (max(-x, 0), max(-y, 0)))
    return screen


def preview(art):
    """Lumi runs through the level."""
    import build_heroes as h
    sheet = Image.open(h.OUT / "lumi_sheet.png").convert("RGBA")
    index = {name: i for i, (name, _) in enumerate(h.POSES)}
    scene = read_scene()
    frames = []
    for n in range(64):
        t = n * 0.07
        x = 262 + 250 * t
        camera = int(min(max(x - VIEW[0] / 2, 0), LENGTH - VIEW[0]))
        screen = view(art, scene, camera)
        i = index[f"run{n % 8 + 1}" if n else "idle"]
        cell = sheet.crop((i % h.COLS * h.CELL[0], i // h.COLS * h.CELL[1], (i % h.COLS + 1) * h.CELL[0], (i // h.COLS + 1) * h.CELL[1]))
        screen.alpha_composite(cell, (int(x - camera) - h.FOOT[0], GROUND_Y - h.FOOT[1]))
        frames.append(screen.convert("RGB"))
        if n == 0:
            frames[0].save(ROOT / "preview" / "level1.png")
    frames = [f.resize((640, 360), Image.Resampling.NEAREST) for f in frames]
    shared = frames[40].quantize(255)
    small = [f.quantize(palette=shared, dither=Image.Dither.NONE) for f in frames]
    small[0].save(ROOT / "preview" / "level1.gif", save_all=True, append_images=small[1:], duration=70, loop=0)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    preview(build())
