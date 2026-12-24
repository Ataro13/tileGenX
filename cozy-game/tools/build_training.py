#!/usr/bin/env python3
"""Pictures for the training part of level 1 and the talent tree.

    python3 tools/build_training.py           # redraw the pictures
    python3 tools/build_training.py --scene   # ALSO rewrite training.tscn (loses hand-placed objects!)

Needs numpy and Pillow.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
import build_level as lv

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source" / "training"
OUT = ROOT / "levels" / "level1" / "training"
UI = ROOT / "ui"
INK, GOLD, CREAM, WHITE = (24, 12, 32, 255), (255, 208, 84, 255), (255, 244, 190, 255), (255, 255, 255, 255)
ORANGE, TEAL, RED, SKY = (240, 110, 45, 255), (50, 170, 165, 255), (232, 70, 90, 255), (127, 224, 255, 255)


def cut(name, height=0, width=0, near=55, fringe=False):
    """The object without its flat pink screen, at the size it has in the game."""
    a = np.array(Image.open(SRC / f"{name}.png").convert("RGB")).astype(int)
    screen = np.median(np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3)]), axis=0)
    solid = np.linalg.norm(a - screen, axis=2) > near
    if fringe:          # the screen shows through thin vines: drop every pink or violet pixel
        solid &= ~((a[..., 0] > a[..., 1] + 45) & (a[..., 2] > a[..., 1] + 45))
    im = Image.fromarray(np.dstack([a, solid * 255]).astype(np.uint8), "RGBA")
    im = im.crop(im.getbbox())
    size = (width, round(im.height * width / im.width)) if width else (round(im.width * height / im.height), height)
    return lv.pixels(im, size, 64)


def outlined(size, draw):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im))
    a = np.array(im)
    solid = a[..., 3] > 0
    grown = solid.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        grown |= np.roll(solid, (dy, dx), (0, 1))
    a[grown & ~solid] = INK
    return Image.fromarray(a, "RGBA")


def sparkle(d, x, y, r, outer=GOLD, inner=CREAM):
    d.polygon([(x, y - r), (x + r * .3, y - r * .3), (x + r, y), (x + r * .3, y + r * .3),
               (x, y + r), (x - r * .3, y + r * .3), (x - r, y), (x - r * .3, y - r * .3)], fill=outer)
    d.rectangle((x - r // 5, y - r // 5, x + r // 5, y + r // 5), fill=inner)


def heart(d, x, y, r, colour):
    d.ellipse((x - r, y - r, x, y), fill=colour)
    d.ellipse((x, y - r, x + r, y), fill=colour)
    d.polygon([(x - r, y - r // 2), (x + r, y - r // 2), (x, y + r)], fill=colour)


def tail(d, big=False):
    w = 2 if big else 0
    d.polygon([(6, 34), (8 - w, 18 - w), (18, 8 - w), (31 + w, 8), (33 + w, 18), (24, 20), (18, 26), (16, 36)], fill=ORANGE)
    d.polygon([(24, 8 - w), (31 + w, 8), (33 + w, 18), (27, 19), (29, 14)], fill=WHITE)


def medallion(size, rim, fill):
    """A round slice of the Tree: bark ring, coloured rim, dark heart."""
    n = size // 2
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for inset, colour in [(0, INK), (1, (122, 74, 40, 255)), (3, rim), (5, INK), (6, fill)]:
        d.ellipse((inset, inset, n - 1 - inset, n - 1 - inset), fill=colour)
    d.arc((2, 2, n - 3, n - 3), 190, 280, fill=(214, 150, 82, 255))
    for x, y, flip in [(1, n - 9, 1), (n - 10, 1, -1)]:          # two little leaves
        d.polygon([(x, y + 4), (x + 4, y), (x + 9, y + 3), (x + 4, y + 7)], fill=(120, 190, 60, 255), outline=INK)
    return im.resize((size, size), Image.Resampling.NEAREST)


def fitted(im, size):
    """Cut to the drawing and centre it in a square icon."""
    im = im.crop(im.getbbox())
    k = size / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.Resampling.NEAREST)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
    return out


def icons():
    """Talent icons are cut from Lumi's own frames and the level's own art."""
    sheet = Image.open(ROOT / "characters" / "lumi" / "lumi_sheet.png").convert("RGBA")
    fx = Image.open(ROOT / "characters" / "lumi" / "light_fx.png").convert("RGBA")

    def frame(i):
        return sheet.crop((i % 6 * 272, i // 6 * 128, i % 6 * 272 + 272, i // 6 * 128 + 128))

    swipe = frame(14)
    box = swipe.getbbox()
    wave = swipe.crop((box[2] - 66, box[1], box[2], box[3]))
    power = fitted(wave, 48)
    ImageDraw.Draw(power).polygon([(34, 2), (46, 14), (39, 14), (39, 24), (29, 24), (29, 14), (22, 14)], fill=GOLD, outline=INK)
    life = Image.new("RGBA", (48, 48), (0, 0, 0, 0))
    heart_art = Image.open(UI / "heart.png").convert("RGBA")
    life.alpha_composite(fitted(heart_art, 40), (2, 6))
    d = ImageDraw.Draw(life)
    d.rectangle((35, 3, 39, 17), fill=CREAM, outline=INK)
    d.rectangle((30, 8, 44, 12), fill=CREAM)
    wide = outlined(48, lambda d: (d.ellipse((2, 2, 45, 45), outline=SKY, width=3),
                                   d.ellipse((8, 8, 39, 39), outline=GOLD, width=2), sparkle(d, 24, 24, 13, GOLD, WHITE)))
    for name, im in [("tail", fitted(wave, 48)), ("roll", fitted(frame(16), 44)), ("light", fitted(fx.crop((256, 0, 384, 128)), 52)),
                     ("power", power), ("heart", life), ("glow", wide)]:
        im.save(UI / f"talent_{name}.png")
    fitted(Image.open(ROOT / "levels" / "level1" / "objects" / "tree.png").convert("RGBA"), 44).save(UI / "talent_tree.png")

    def lock(d):
        d.arc((13, 6, 27, 24), 180, 360, fill=(180, 180, 200, 255), width=3)
        d.rectangle((13, 15, 15, 19), fill=(180, 180, 200, 255))
        d.rectangle((25, 15, 27, 19), fill=(180, 180, 200, 255))
        d.rectangle((9, 19, 31, 34), fill=(232, 176, 84, 255))
        d.rectangle((18, 24, 22, 29), fill=INK)

    outlined(40, lock).save(UI / "lock.png")
    for size, tag in [(80, ""), (52, "_hud")]:
        for state, rim, fill in [("owned", GOLD, (74, 46, 34, 255)), ("ready", SKY, (28, 58, 82, 255)),
                                 ("locked", (110, 100, 134, 255), (32, 26, 50, 255))]:
            medallion(size, rim, fill).save(UI / f"slot_{state}{tag}.png")


def smoke(frames=12, w=96, h=216):
    """A looping column of dark smoke in the colours of the blots."""
    rng = np.random.default_rng(11)
    puffs = [(k / 34 + rng.uniform(0, .02), rng.uniform(-1, 1), rng.uniform(0, 6.3), rng.uniform(.75, 1.15)) for k in range(34)]
    sw, sh = w // 2, h // 2                         # drawn small, then doubled: chunky pixels
    sheet = Image.new("RGBA", (w * frames, h), (0, 0, 0, 0))
    for f in range(frames):
        now = []
        for offset, side, phase, size in puffs:
            p = (offset + f / frames) % 1.0         # every puff climbs the column once per loop
            grow = min(1.0, p * 6 + .45) * (1.0 if p < .72 else max(0.0, 1 - (p - .72) / .28))
            r = 12.5 * size * grow
            x = sw / 2 + side * (sw / 2 - 16) + np.sin(p * 9 + phase) * 4
            y = sh - 8 - p * (sh - 20)
            if r > 1.5:
                now.append((y, x, r))
        im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for y, x, r in now:
            d.ellipse((x - r - 1, y - r - 1, x + r + 1, y + r + 1), fill=INK)
        for y, x, r in sorted(now):
            d.ellipse((x - r, y - r, x + r, y + r), fill=(38, 25, 66, 255))
            d.ellipse((x - r * .75, y - r * .82, x + r * .35, y + r * .15), fill=(66, 44, 106, 255))
            d.ellipse((x - r * .55, y - r * .66, x - r * .02, y - r * .2), fill=(104, 74, 152, 255))
        for i in range(7):                          # pale sparks of stolen memories
            p = (i / 7 + f / frames) % 1.0
            x, y = sw / 2 + np.sin(p * 11 + i * 2) * 14, sh - 10 - p * (sh - 24)
            d.rectangle((x, y, x + (i % 2), y + (i % 2)), fill=(255, 232, 160, 255) if i % 3 else (190, 160, 255, 255))
        sheet.paste(im.resize((w, h), Image.Resampling.NEAREST), (f * w, 0))
    return sheet


def key(name, near=55):
    """The drawing with its flat pink screen made transparent, not cropped."""
    a = np.array(Image.open(SRC / f"{name}.png").convert("RGB")).astype(int)
    screen = np.median(np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3)]), axis=0)
    solid = np.linalg.norm(a - screen, axis=2) > near
    return Image.fromarray(np.dstack([a, solid * 255]).astype(np.uint8), "RGBA")


def owl():
    """Two frames with one crop, so the owl does not jump when it talks."""
    a, b = key("owl", 70), key("owl_talk", 70)
    b = b.resize(a.size, Image.Resampling.NEAREST)
    boxes = [a.getbbox(), b.getbbox()]
    box = (min(x[0] for x in boxes), min(x[1] for x in boxes), max(x[2] for x in boxes), max(x[3] for x in boxes))
    size = (round((box[2] - box[0]) * 96 / (box[3] - box[1])), 96)
    frames = [lv.pixels(im.crop(box), size, 48) for im in (a, b)]
    sheet = Image.new("RGBA", (size[0] * 2, size[1]), (0, 0, 0, 0))
    for i, im in enumerate(frames):
        sheet.paste(im, (i * size[0], 0))
    # the face for the speech box, framed like Lumi's portrait
    head = key("owl", 70).crop(a.getbbox())
    head = head.crop((round(head.width * .22), 0, round(head.width * .84), round(head.width * .62)))
    face = Image.open(UI / "portrait.png").convert("RGBA")
    inner = face.width - 12
    plate = Image.new("RGBA", face.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(plate)
    d.rounded_rectangle((0, 0, face.width - 1, face.height - 1), 10, fill=(232, 176, 84, 255), outline=INK, width=2)
    d.rounded_rectangle((5, 5, face.width - 6, face.height - 6), 7, fill=(44, 34, 92, 255))
    plate.alpha_composite(lv.pixels(head, (inner, inner), 48), (6, 6))
    plate.save(UI / "owl_portrait.png")
    return sheet


def portal(frames=12):
    """The drawn ring stays still while the vortex inside it turns."""
    base = cut("portal", height=150)
    w, h = base.size
    hole = Image.new("L", (w, h), 0)
    ImageDraw.Draw(hole).ellipse((w * .17, h * .15, w * .83, h * .85), fill=255)
    box = hole.getbbox()
    swirl = base.crop(box)
    side = max(swirl.size)
    round_swirl = swirl.resize((side, side), Image.Resampling.NEAREST)
    mask = Image.new("L", swirl.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, swirl.width - 1, swirl.height - 1), fill=255)
    sheet = Image.new("RGBA", (w * frames, h), (0, 0, 0, 0))
    for f in range(frames):
        turned = round_swirl.rotate(-360 * f / frames, Image.Resampling.NEAREST).resize(swirl.size, Image.Resampling.NEAREST)
        frame = base.copy()
        frame.paste(turned, box[:2], mask)
        sheet.paste(frame, (f * w, 0))
    return sheet


def top_of(im):
    """The row of the grassy surface, ignoring flowers that stick out above it."""
    a = np.array(im)[..., 3] > 0
    middle = a[:, im.width // 5: -im.width // 5]
    return int(np.argmax(middle.mean(axis=1) > 0.85)) + 2


def pictures():
    OUT.mkdir(parents=True, exist_ok=True)
    art = {"platform": cut("platform", width=136), "brambles": cut("brambles", width=150, fringe=True),
           "sign": cut("sign", height=78, near=40), "smoke": smoke(), "owl": owl(), "portal": portal()}
    art["star"] = outlined(24, lambda d: sparkle(d, 12, 12, 10))
    for name, im in art.items():
        im.save(OUT / f"{name}.png")
    back = Image.open(SRC / "talents.png").convert("RGB").point(lambda v: int(v * 0.86))
    lv.pixels(back, (960, 540), 128).save(UI / "talents.png")
    icons()
    return art


# 4 before the thorns (Roll costs 3), 4 more before the smoke (Light costs 4)
STARS = [(420, 412), (540, 340), (660, 270), (940, 412),
         (1270, 412), (1380, 340), (1500, 270), (1830, 360),
         (2600, 340)]
ISLETS = [(540, 385), (660, 318), (1380, 385), (1500, 318), (2600, 385)]
WALLS = [("Колючки", "колючки", "brambles", 1120, 66), ("Дым", "дым", "smoke", 2120, 34)]
GAP = 62                # room under the brambles: enough for a roll, not for walking
SIGNS = [360, 1040, 2030, 2790]


def write_scene(art):
    lines = ['[gd_scene load_steps=10 format=3]', ""]
    for script in ("star", "platform", "obstacle"):
        lines.append(f'[ext_resource type="Script" path="res://levels/level1/training/{script}.gd" id="s_{script}"]')
    for name in ("platform", "brambles", "sign", "smoke", "star"):
        lines.append(f'[ext_resource type="Texture2D" path="res://levels/level1/training/{name}.png" id="{name}"]')
    lines += ["", '[node name="Обучение" type="Node2D"]']

    def node(name, parent, x, y, texture, offset, extra=()):
        lines.extend(["", f'[node name="{name}" type="Sprite2D" parent="{parent}"]', f"position = Vector2({x}, {y})",
                      f'texture = ExtResource("{texture}")', "centered = false",
                      f"offset = Vector2({offset[0]}, {offset[1]})", *extra])

    def group(name):
        lines.extend(["", f'[node name="{name}" type="Node2D" parent="."]'])

    def standing(name):
        return (-(art[name].width // 2), -art[name].height + 4)

    group("Таблички")
    for i, x in enumerate(SIGNS):
        node(f"Табличка{i + 1}", "Таблички", x, 450, "sign", standing("sign"))
    group("Островки")
    top = top_of(art["platform"])
    for i, (x, y) in enumerate(ISLETS):
        node(f"Островок{i + 1}", "Островки", x, y, "platform", (-(art["platform"].width // 2), -top),
             ['script = ExtResource("s_platform")', "half_width = 62.0"])
    group("Осколки")
    for i, (x, y) in enumerate(STARS):
        node(f"Осколок{i + 1}", "Осколки", x, y, "star", (-12, -12), ['script = ExtResource("s_star")'])
    group("Преграды")
    for name, kind, texture, x, half in WALLS:
        extra = ['script = ExtResource("s_obstacle")', f'kind = "{kind}"', f"half_width = {half}.0"]
        if kind == "дым":
            node(name, "Преграды", x, 450, texture, (-48, -art[texture].height + 4), extra + ["hframes = 12"])
        else:
            node(name, "Преграды", x, 450, texture, (-(art[texture].width // 2), -art[texture].height - GAP), extra)
    (OUT / "training.tscn").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    pictures_made = pictures()
    if "--scene" in sys.argv:
        write_scene(pictures_made)
