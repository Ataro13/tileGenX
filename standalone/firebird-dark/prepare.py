"""art/*.png -> assets/*.png. Run: python prepare.py (needs pillow, numpy, opencv-python-headless)."""
import json, random
import numpy as np, cv2
from PIL import Image, ImageDraw

SCALE = 100 / 590          # source pixels -> game pixels (hero ≈100 px on a 360 px screen)
HERO = {'idle': 656, 'run1': 632, 'run2': 656, 'jump': 682, 'windup': 660, 'strike': 648,
        'follow': 660, 'parry': 690, 'dodge': 740, 'kneel': 660}   # hip x in the source picture
key = Image.open('art/keyframe.png').convert('RGB')

def outline(im, color=(9, 7, 12, 255)):
    a = np.array(im); m = a[..., 3] > 0
    grown = cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))) > 0
    a[grown & ~m] = color
    return Image.fromarray(a)

def shrink(rgba, scale):
    """Downscale with premultiplied alpha, then make the edge hard."""
    a = np.array(rgba).astype(np.float32); al = a[..., 3:] / 255
    size = (max(1, round(rgba.width * scale)), max(1, round(rgba.height * scale)))
    pm = cv2.resize(a[..., :3] * al, size, interpolation=cv2.INTER_AREA)
    al = cv2.resize(al[..., 0], size, interpolation=cv2.INTER_AREA)
    rgb = np.clip(pm / np.maximum(al[..., None], 1e-3), 0, 255)
    return Image.fromarray(np.dstack([rgb, (al > 0.5) * 255]).astype(np.uint8), 'RGBA')

# ---- hero: chroma key, one shared scale and one shared palette ----
frames = {}
for name, hip in HERO.items():
    a = np.array(Image.open(f'art/{name if name != "idle" else "hero_idle"}.png').convert('RGB')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    bg = (r > 150) & (b > 150) & (g < 100) & (r - g > 90) & (b - g > 90)
    solid = cv2.erode((~bg).astype(np.uint8), np.ones((3, 3), np.uint8))
    spill = (r - g > 60) & (b - g > 60)
    a[..., 0][spill] = a[..., 1][spill] + 20; a[..., 2][spill] = a[..., 1][spill] + 20
    rgba = Image.fromarray(np.dstack([a, solid * 255]).astype(np.uint8), 'RGBA')
    x0, y0, x1, y1 = rgba.getchannel('A').getbbox()
    small = shrink(rgba.crop((x0, y0, x1, y1)), SCALE)
    frames[name] = (small, round((hip - x0) * SCALE))

strip = Image.new('RGB', (sum(f.width for f, _ in frames.values()), max(f.height for f, _ in frames.values())))
x = 0
for f, _ in frames.values():
    strip.paste(f, (x, 0), f); x += f.width
pal = strip.quantize(48, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
meta = {}
for name, (f, ax) in frames.items():
    q = f.convert('RGB').quantize(palette=pal, dither=Image.Dither.NONE).convert('RGBA')
    q.putalpha(f.getchannel('A'))
    pad = Image.new('RGBA', (q.width + 2, q.height + 2)); pad.paste(q, (1, 1))
    outline(pad).save(f'assets/hero_{name}.png')
    meta[name] = [ax + 1, q.height + 1]        # pivot: hips x, feet y

# ---- cut-outs from the key frame with GrabCut ----
bgr = cv2.cvtColor(np.array(key), cv2.COLOR_RGB2BGR)
def cut(rect, sure_fg=(), sure_bg=(), scale=0.33, name='x', desky=0):
    x, y, w, h = rect
    mask = np.full(bgr.shape[:2], cv2.GC_BGD, np.uint8); mask[y:y + h, x:x + w] = cv2.GC_PR_FGD
    lum = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    zone = mask == cv2.GC_PR_FGD
    mask[zone & (lum > 105)] = cv2.GC_PR_BGD
    for p in sure_fg: cv2.fillPoly(mask, [np.array(p)], int(cv2.GC_FGD))
    for p in sure_bg: cv2.fillPoly(mask, [np.array(p)], int(cv2.GC_BGD))
    cv2.grabCut(bgr, mask, None, np.zeros((1, 65)), np.zeros((1, 65)), 8, cv2.GC_INIT_WITH_MASK)
    alpha = np.isin(mask, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(alpha)
    alpha = np.isin(lab, [i for i in range(1, n) if stats[i, 4] > 250]).astype(np.uint8)
    if desky:                                  # drop left-over blue-grey sky
        a = np.array(key).astype(int)
        alpha[(a[..., 2] - a[..., 0] > 7) & (lum > desky)] = 0
    rgba = Image.fromarray(np.dstack([np.array(key), alpha * 255]), 'RGBA')
    rgba = rgba.crop(rgba.getchannel('A').getbbox())
    out = outline(shrink(rgba, scale)); out.save(f'assets/{name}.png')
    return out

# the leshy faces left
cut((590, 10, 545, 660), name='leshy', scale=0.36, desky=68,
    sure_fg=[[(628, 305), (662, 250), (700, 200), (750, 170), (772, 180), (738, 235), (730, 300), (700, 345), (690, 300), (660, 320)],
             [(830, 190), (960, 170), (1010, 260), (960, 330), (840, 320)],
             [(905, 430), (940, 420), (905, 560), (885, 560)]],
    sure_bg=[[(590, 420), (760, 420), (760, 610), (590, 610)], [(600, 30), (640, 30), (600, 150)]])
cut((0, 225, 120, 420), name='idol', scale=0.42, desky=52, sure_bg=[[(95, 225), (120, 225), (120, 420), (95, 420)]])
# the idol is cut off by the key frame edge: crown it with a little grave-post roof
idol = Image.open('assets/idol.png'); w = idol.width + 8
post = Image.new('RGBA', (w, idol.height + 12)); post.paste(idol, (4, 12), idol); d = ImageDraw.Draw(post)
d.polygon([(0, 20), (w // 2, 1), (w - 1, 20), (w - 6, 21), (w // 2, 9), (5, 21)], fill=(92, 66, 54, 255))
d.polygon([(6, 21), (w // 2, 10), (w - 7, 21)], fill=(52, 46, 56, 255))
d.line((1, 19, w // 2, 1), fill=(150, 112, 84, 255), width=2)
outline(post).save('assets/idol.png')
cut((92, 8, 90, 175), name='bell', scale=0.36)
cut((1166, 8, 85, 175), name='bell2', scale=0.36, desky=60)
key.resize((1280, 731), Image.Resampling.NEAREST).save('assets/title.jpg', quality=90)
cut((1210, 355, 70, 210), name='cross', scale=0.45)
cut((150, 420, 100, 200), name='cross2', scale=0.45)

# ground: the log pavement and earth at the bottom of the key frame
g = key.crop((262, 686, 942, 748))
g = g.resize((340, 31), Image.Resampling.BOX)
tex = Image.new('RGB', (680, 31)); tex.paste(g, (0, 0)); tex.paste(g.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (340, 0))
tex.save('assets/ground.png')

# ---- distant layers painted in the key frame palette ----
random.seed(7)
def sky():
    W, H = 640, 360
    stops = [(0, (38, 42, 54)), (110, (82, 90, 106)), (220, (132, 141, 156)), (300, (150, 158, 170)), (359, (96, 103, 118))]
    yy, xx = np.mgrid[0:H, 0:W]
    bayer = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .5)
    t = yy + bayer[yy % 4, xx % 4] * 14
    img = np.dstack([np.interp(t, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)])
    img = (img // 7 * 7).astype(np.uint8)
    im = Image.fromarray(img); d = ImageDraw.Draw(im)
    d.ellipse((372, 18, 492, 138), fill=(196, 199, 196)); d.ellipse((378, 24, 486, 132), fill=(238, 234, 214))
    for _ in range(26):
        cx, cy, r = random.randint(385, 470), random.randint(35, 118), random.randint(2, 9)
        if (cx - 432) ** 2 + (cy - 78) ** 2 < 48 ** 2: d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(222, 218, 200))
    for base, col, n in [(90, (90, 98, 114), 9), (150, (112, 120, 137), 11), (205, (134, 142, 158), 8)]:
        for _ in range(n):
            cx, cy = random.randint(0, W), base + random.randint(-22, 22)
            if base < 180 and 320 < cx < 545: cx = (cx + 250) % W
            for k in range(14):
                r = random.randint(7, 20); x = cx + random.randint(-55, 55); y = cy + random.randint(-6, 6)
                for dx in (-W, 0, W): d.ellipse((x - r + dx, y - r // 2, x + r + dx, y + r // 2), fill=col)
    return im
sky().save('assets/sky.png')

def onion(d, cx, base, r, col):
    d.ellipse((cx - r, base - r * 1.5, cx + r, base), fill=col)
    d.polygon([(cx - r * .72, base - r * 1.2), (cx - 2, base - r * 2.1), (cx, base - r * 2.3), (cx + 2, base - r * 2.1), (cx + r * .72, base - r * 1.2)], fill=col)
    d.line((cx, base - r * 2.3, cx, base - r * 3), fill=col, width=2); d.line((cx - 5, base - r * 2.75, cx + 5, base - r * 2.75), fill=col, width=2)

def churches(col, base, count, size, name, window=None):
    W, H = 960, 360
    im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im)
    for i in range(count):
        cx = int((i + .5) * W / count) + random.randint(-35, 35); s = size * random.uniform(.7, 1.15)
        d.rectangle((cx - 38 * s, base - 55 * s, cx + 38 * s, H), fill=col)
        d.polygon([(cx - 46 * s, base - 52 * s), (cx, base - 92 * s), (cx + 46 * s, base - 52 * s)], fill=col)
        d.rectangle((cx - 14 * s, base - 130 * s, cx + 14 * s, base - 60 * s), fill=col)
        onion(d, cx, base - 128 * s, 24 * s, col)
        for side in (-1, 1):
            d.rectangle((cx + side * 34 * s - 7 * s, base - 92 * s, cx + side * 34 * s + 7 * s, base - 50 * s), fill=col)
            onion(d, cx + side * 34 * s, base - 90 * s, 12 * s, col)
        if window:
            for wx in (-6, 6): d.rectangle((cx + wx * s - 2, base - 112 * s, cx + wx * s + 1, base - 100 * s), fill=window)
    for x in range(0, W, 5):
        h = random.randint(6, 26)
        d.polygon([(x - 7, base), (x, base - h), (x + 7, base)], fill=col)
    d.rectangle((0, base, W, H), fill=col)
    im.save(f'assets/{name}.png')
churches((112, 121, 138, 255), 285, 5, .9, 'far', (170, 176, 186, 255))
churches((68, 74, 90, 255), 325, 4, .62, 'mid', (206, 160, 92, 255))

json.dump(meta, open('assets/hero.json', 'w'))
print(meta)
