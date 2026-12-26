"""Pixel-art light burst for Lumi's skill: star flash, rays, a ring of motes and rising sparks."""
import math
import random

from PIL import Image, ImageDraw

SIZE, COUNT = 128, 10
WHITE, CREAM, GOLD, AMBER = (255, 255, 255), (255, 244, 190), (255, 208, 84), (244, 146, 56)


def star(d, x, y, r, core=WHITE, edge=GOLD):
    """A four-point twinkle built from single pixels."""
    x, y = round(x), round(y)
    for i in range(r, 0, -1):
        colour = core if i <= r * 0.4 else (CREAM if i <= r * 0.7 else edge)
        for dx, dy in ((i, 0), (-i, 0), (0, i), (0, -i)):
            d.point((x + dx, y + dy), fill=colour)
    k = r // 4
    d.rectangle((x - k, y - k, x + k, y + k), fill=core)


def sheet():
    out = Image.new("RGBA", (SIZE * COUNT, SIZE), (0, 0, 0, 0))
    rng = random.Random(7)
    sparks = [(rng.uniform(0, math.tau), rng.uniform(14, 46), rng.randrange(2, 6), rng.uniform(0, 1)) for _ in range(22)]
    c = SIZE // 2
    for f in range(COUNT):
        im = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        k = f / (COUNT - 1)
        # core twinkle: grows fast, then shrinks
        star(d, c, c, [4, 10, 18, 15, 12, 10, 8, 6, 4, 2][f])
        # eight rays shooting outwards
        if 1 <= f <= 5:
            inner, length = 6 + f * 8, 13 - f * 2
            for i in range(8):
                a = i * math.tau / 8 + math.tau / 16
                for s in range(length):
                    r = inner + s
                    d.point((round(c + r * math.cos(a)), round(c + r * math.sin(a))),
                            fill=CREAM if s > length // 2 else GOLD)
        # ring of square motes, widening and thinning out
        if 2 <= f <= 8:
            radius = 12 + (f - 2) * 7.5
            for i in range(36):
                if f >= 6 and i % (f - 4):
                    continue
                a = i * math.tau / 36 + f * 0.09
                x, y = round(c + radius * math.cos(a)), round(c + radius * math.sin(a))
                big = 1 if i % 3 == 0 and f < 6 else 0
                d.rectangle((x, y, x + big, y + big), fill=WHITE if f < 4 else (GOLD if f < 6 else AMBER))
        # sparks drifting up
        for angle, reach, r, start in sparks:
            life = (k - start * 0.35) / 0.65
            if 0 < life < 1:
                x = c + math.cos(angle) * reach * (0.3 + life * 0.7)
                y = c + math.sin(angle) * reach * (0.3 + life * 0.7) - life * 14
                star(d, x, y, max(1, round(r * (1 - life))), edge=GOLD if life < 0.6 else AMBER)
        out.paste(im, (f * SIZE, 0))
    return out
