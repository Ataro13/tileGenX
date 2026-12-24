#!/usr/bin/env python3
"""Pictures for the opening cutscene and the HUD, plus a preview of the cutscene.

    python3 tools/build_intro.py

Needs numpy and Pillow. It never touches intro.tscn, so objects moved in Godot stay put.
"""
import sys

sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont

import build_level as lv

ROOT = lv.ROOT
SRC = "../intro/"               # relative to source/level1, where the helpers look
OUT = ROOT / "levels" / "intro"
UI = ROOT / "ui"
HAMMOCK_WIDTH = 340
ROPE_DARK, ROPE = (22, 12, 24, 255), (214, 190, 142, 255)


def outside(size):
    """The view through the window: the very layers of level 1, so inside and outside agree."""
    objects = ROOT / "levels" / "level1" / "objects"
    view = Image.open(objects / "sky.png").convert("RGBA").crop((0, 60, 270, 330))
    hills = Image.open(objects / "mountains.png").convert("RGBA").crop((180, 0, 450, 150))
    view.alpha_composite(hills, (0, 150))
    tree = Image.open(objects / "tree.png").convert("RGBA")
    tree = tree.resize((tree.width * 150 // tree.height, 150), Image.Resampling.NEAREST)
    view.alpha_composite(tree, (105, 92))
    d = ImageDraw.Draw(view)
    d.rectangle((0, 228, 270, 270), fill=(92, 168, 52, 255))           # the meadow in front
    d.rectangle((0, 228, 270, 233), fill=(168, 220, 72, 255))
    return lv.pixels(view, (size, size), 64)


def room():
    """The drawn room with its night window repainted to the daytime of level 1."""
    im = lv.pixels(lv.rgb(SRC + "room"), lv.VIEW, 160)
    (cx, cy), radius = WINDOW, 71
    size = radius * 2 + 1
    glass = Image.new("L", (size, size), 0)
    ImageDraw.Draw(glass).ellipse((0, 0, size - 1, size - 1), fill=255)
    view = outside(size)
    d = ImageDraw.Draw(view)
    d.line((22, 62, 56, 28), fill=(232, 244, 255, 255), width=5)        # glare on the glass
    d.line((34, 72, 48, 58), fill=(232, 244, 255, 255), width=3)
    d.ellipse((0, 0, size - 1, size - 1), outline=(32, 18, 30, 255), width=3)
    im.paste(view, (cx - radius, cy - radius), glass)
    return im


def hammock(name):
    """All three drawings share one framing, so swapping them does not make anything jump."""
    im = lv.keyed(SRC + name)
    k = HAMMOCK_WIDTH / im.width
    small = lv.pixels(im, (HAMMOCK_WIDTH, round(im.height * k)), 96)
    # carry the ropes on up to two hooks near the ceiling
    out = Image.new("RGBA", (small.width + 80, small.height + 40), (0, 0, 0, 0))
    out.paste(small, (40, 40))
    d = ImageDraw.Draw(out)
    top = [y for y in range(3) for _ in (0,)]
    for side, step in ((range(0, 40), -1), (range(small.width - 40, small.width), 1)):
        xs = [x for x in side if any(small.getpixel((x, y))[3] for y in top)]
        if not xs:
            continue
        x = sum(xs) / len(xs) + 40
        end = (x + step * 34, 6)
        d.line([(x, 42), end], fill=ROPE_DARK, width=6)
        d.line([(x, 42), end], fill=ROPE, width=2)
        d.ellipse((end[0] - 6, 0, end[0] + 6, 12), outline=ROPE_DARK, width=3, fill=(150, 150, 160, 255))
    return out


def portrait():
    im = lv.keyed(SRC + "portrait")
    head = lv.pixels(im, (52, 52), 24)
    frame = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(frame)
    d.rounded_rectangle((0, 0, 63, 63), 10, fill=(22, 12, 34, 255))
    d.rounded_rectangle((2, 2, 61, 61), 9, fill=(232, 176, 84, 255))
    d.rounded_rectangle((5, 5, 58, 58), 6, fill=(44, 40, 96, 255))
    frame.alpha_composite(head.crop((0, 0, 52, 52)), (6, 6))
    return frame


HEART = ["..###...###..",
         ".#ooo#.#rrr#.",
         "#oowrr#rrrrr#",
         "#owrrrrrrrrr#",
         "#orrrrrrrrrd#",
         "#rrrrrrrrrdd#",
         ".#rrrrrrrdd#.",
         "..#rrrrrdd#..",
         "...#rrrdd#...",
         "....#rdd#....",
         ".....#d#.....",
         "......#......"]


def heart(full):
    colours = {"#": (22, 8, 24), "r": (232, 62, 86), "o": (255, 128, 136), "w": (255, 236, 232), "d": (168, 34, 72)}
    if not full:
        colours.update({k: (58, 50, 92) for k in "rowd"})
    im = Image.new("RGBA", (len(HEART[0]), len(HEART)), (0, 0, 0, 0))
    for y, row in enumerate(HEART):
        for x, c in enumerate(row):
            if c != ".":
                im.putpixel((x, y), (*colours[c], 255))
    return im.resize((im.width * 2, im.height * 2), Image.Resampling.NEAREST)


def preview(art):
    """A rough picture of the three beats of the cutscene."""
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 18)
    except OSError:
        font = ImageFont.load_default(18)

    def beat(hammock_name, text="", shake=0, z=0):
        screen = Image.new("RGBA", lv.VIEW, (0, 0, 0, 255))
        screen.alpha_composite(art["room"], (max(shake, 0), 0), (max(-shake, 0), 0))
        swing = art[hammock_name]
        screen.alpha_composite(swing, (HAMMOCK_AT[0] - swing.width // 2 + shake, HAMMOCK_AT[1]))
        d = ImageDraw.Draw(screen)
        for i in range(z):
            d.text((366 + i * 16, 205 - i * 20), "z" if i < 2 else "Z", fill=(255, 244, 214, 255), font=font)
        if text:
            d.rounded_rectangle((170, 440, 790, 522), 12, fill=(26, 18, 52, 240), outline=(232, 176, 84, 255), width=3)
            screen.alpha_composite(art["portrait"], (182, 449))
            d.text((262, 468), text, fill=(255, 244, 214, 255), font=font)
        return screen.convert("RGB")

    frames, times = [], []
    for i in range(6):
        frames.append(beat("hammock_sleep", z=i % 3 + 1)); times.append(450)
    for i in range(8):
        frames.append(beat("hammock_sleep", shake=7 if i % 2 else -7)); times.append(80)
    frames.append(beat("hammock_awake", "Ой!.. Что это было?!")); times.append(2200)
    frames.append(beat("hammock_awake", "Всё трясётся… Неужели это Древо? Надо бежать!")); times.append(2600)
    last = frames[-1]
    for i in range(1, 7):
        frames.append(Image.blend(last, Image.new("RGB", lv.VIEW, (8, 5, 20)), i / 6)); times.append(100 if i < 6 else 600)
    frames[14].save(ROOT / "preview" / "intro.png")
    frames = [f.resize((640, 360), Image.Resampling.NEAREST).quantize(255) for f in frames]
    frames[0].save(ROOT / "preview" / "intro.gif", save_all=True, append_images=frames[1:], duration=times, loop=0)


HAMMOCK_AT = (272, 150)         # top middle of the hammock picture (see intro.tscn)
WINDOW = (481, 248)

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    UI.mkdir(exist_ok=True)
    art = {"room": room(), "hammock_sleep": hammock("sleep"), "hammock_awake": hammock("awake")}
    for name, im in art.items():
        im.save(OUT / f"{name}.png")
    art["portrait"] = portrait()
    art["portrait"].save(UI / "portrait.png")
    heart(True).save(UI / "heart.png")
    heart(False).save(UI / "heart_empty.png")
    preview(art)
