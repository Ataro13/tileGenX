"""art/*.png -> assets/*.png. Run: python prepare.py (needs pillow, numpy, opencv-python-headless)."""
import json
import numpy as np, cv2
from PIL import Image, ImageDraw

SCALE = 100 / 590          # source pixels -> game pixels (hero ≈100 px on a 360 px screen)
HERO = {'idle': 656, 'run1': 632, 'run2': 656, 'jump': 682, 'windup': 660, 'strike': 648,
        'follow': 660, 'parry': 690, 'dodge': 740, 'kneel': 660,
        'run_down': 656, 'run_air': 653, 'upslash': 690}   # hip x in the source picture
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

def chroma(path, cut_left=0):
    a = np.array(Image.open(path).convert('RGB')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    bg = (r > 150) & (b > 150) & (g < 100) & (r - g > 90) & (b - g > 90)
    solid = cv2.erode((~bg).astype(np.uint8), np.ones((3, 3), np.uint8))
    solid[:, :cut_left] = 0
    spill = (r - g > 40) & (b - g > 40)
    a[..., 0][spill] = a[..., 1][spill] + 12; a[..., 2][spill] = a[..., 1][spill] + 18
    return Image.fromarray(np.dstack([a, solid * 255]).astype(np.uint8), 'RGBA')

# ---- hero: chroma key, one shared scale and one shared palette ----
frames = {}
for name, hip in HERO.items():
    rgba = chroma(f'art/{name if name != "idle" else "hero_idle"}.png')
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

# monsters: one sprite per pose, pivot = the planted foot
foes = {}
for name, foot, scale, cut_left in [('leshy_idle', 648, .31, 340), ('leshy_wind', 660, .31, 0), ('leshy_claw', 648, .31, 0), ('upyr_idle', 610, .165, 0)]:
    rgba = chroma(f'art/{name}.png', cut_left)
    x0, y0, x1, y1 = rgba.getchannel('A').getbbox()
    small = shrink(rgba.crop((x0, y0, x1, y1)), scale)
    pad = Image.new('RGBA', (small.width + 2, small.height + 2)); pad.paste(small, (1, 1))
    outline(pad).save(f'assets/{name}.png')
    foes[name] = [round((foot - x0) * scale) + 1, small.height + 1]
json.dump(foes, open('assets/foes.json', 'w'))

# (old cut-out list continues)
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

# ---- parallax layers ----
far = Image.open('art/bg_far.png').convert('RGB')
far = far.resize((round(far.width * 360 / far.height), 360), Image.Resampling.BOX)
Image.blend(far, Image.new('RGB', far.size, (30, 34, 48)), .2).quantize(40, dither=Image.Dither.NONE).save('assets/sky.png')
mid = chroma('art/bg_mid.png')
mid = shrink(mid.crop((0, mid.getchannel('A').getbbox()[1], mid.width, mid.height)), .45)
haze = Image.blend(mid.convert('RGB'), Image.new('RGB', mid.size, (78, 86, 108)), .42).convert('RGBA'); haze.putalpha(mid.getchannel('A'))
tile = Image.new('RGBA', (haze.width * 2, haze.height)); tile.paste(haze, (0, 0)); tile.paste(haze.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (haze.width, 0))
tile.save('assets/mid.png')

json.dump(meta, open('assets/hero.json', 'w'))
print(meta)
