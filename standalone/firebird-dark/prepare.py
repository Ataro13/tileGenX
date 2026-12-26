"""art/*.png -> assets/*.png. Run: python prepare.py (needs pillow, numpy, opencv-python-headless)."""
import json
import numpy as np, cv2
from PIL import Image, ImageDraw

SCALE = 100 / 590          # source pixels -> game pixels (hero ≈100 px on a 360 px screen)
HERO = {'idle': 656, 'run1': 632, 'run2': 656, 'jump': 682, 'windup': 660, 'strike': 648,
        'follow': 660, 'parry': 690, 'dodge': 740, 'kneel': 660,
        'upslash': 690}   # hip x in the source picture
key = Image.open('art/keyframe.png').convert('RGB')

def outline(im, color=(9, 7, 12, 255)):
    if len(color) == 3: color = (*color, 255)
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

# ---- run cycle: one torso, legs posed along a computed path (no foot sliding) ----
import math
from PIL import ImageDraw, ImageEnhance
STRIDE, FRAMES, DUTY = 96, 8, 0.4            # ground covered per cycle (game pixels), frames, stance share
INK = (9, 7, 12)
base = np.array(Image.open('assets/hero_run1.png').convert('RGBA'))
base[(np.abs(base[..., :3].astype(int) - INK).sum(-1) == 0), 3] = 0      # strip the outline, redraw later

def part(poly):
    m = Image.new('L', (base.shape[1], base.shape[0])); ImageDraw.Draw(m).polygon(poly, fill=255)
    a = base.copy(); a[np.array(m) == 0, 3] = 0
    return Image.fromarray(a)

torso = part([(0, 0), (101, 0), (101, 52), (80, 52), (74, 64), (69, 68), (57, 68), (52, 62), (45, 62), (22, 81), (7, 81), (7, 62), (0, 62)])
thigh = (part([(66, 50), (80, 48), (88, 67), (86, 73), (77, 73), (68, 60)]), (72, 54), (82, 70))
shin = (part([(75, 66), (87, 65), (90, 85), (101, 88), (101, 98), (81, 98), (81, 86), (76, 76)]), (82, 69), (87, 90))

def limb(piece, a, b, dark):
    """rotate a cut-out so its joint axis runs from a to b"""
    im, p0, p1 = piece
    turn = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]) - math.atan2(b[1] - a[1], b[0] - a[0]))
    k, size = 4, 200
    big = Image.new('RGBA', (size * k, size * k))
    big.paste(im.resize((im.width * k, im.height * k), Image.Resampling.NEAREST), (size * k // 2 - p0[0] * k, size * k // 2 - p0[1] * k))
    big = big.rotate(turn, Image.Resampling.NEAREST, center=(size * k // 2, size * k // 2))
    out = big.resize((size, size), Image.Resampling.NEAREST)
    if dark:
        al = out.getchannel('A'); out = ImageEnhance.Brightness(out.convert('RGB')).enhance(.6).convert('RGBA'); out.putalpha(al)
    return out, (round(a[0] - size // 2), round(a[1] - size // 2))

def leg(canvas_, hip, phase, dark, floor):
    sweep = STRIDE * DUTY
    if phase < DUTY:                                   # planted: moves back exactly as fast as the world
        u = phase / DUTY; foot = (hip[0] + sweep * (.52 - u), floor)
    else:                                              # swinging forward, heel kicked up early
        u = (phase - DUTY) / (1 - DUTY); e = u * u * (3 - 2 * u)
        foot = (hip[0] + sweep * (-.48 + e), floor - math.sin(math.pi * u ** .8) * 17)
    l1, l2 = 19.0, 21.5
    dx, dy = foot[0] - hip[0], foot[1] - hip[1]
    d = max(8.0, min(math.hypot(dx, dy), l1 + l2 - .01))
    ang = math.atan2(dy, dx) - math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    knee = (hip[0] + l1 * math.cos(ang), hip[1] + l1 * math.sin(ang))
    layer = Image.new('RGBA', canvas_.size)
    for piece, a, b in ((shin, knee, foot), (thigh, hip, knee)):
        img_, pos = limb(piece, a, b, dark); layer.alpha_composite(img_, pos) if min(pos) >= 0 else layer.paste(img_, pos, img_)
    canvas_.alpha_composite(outline(layer, (*INK, 255)))

PAD = 14
for f in range(FRAMES):
    t = f / FRAMES
    bob = round(1.6 * math.cos((t - DUTY / 2) * 4 * math.pi))          # lowest in the middle of a step
    size = (base.shape[1] + PAD * 2, base.shape[0] + 6)
    floor_ankle = base.shape[0] - 1 - 7 + 3
    hip = (PAD + 66, 57 + 3 + bob)
    frame = Image.new('RGBA', size)
    leg(frame, (hip[0] + 2, hip[1] - 1), (t + .5) % 1, True, floor_ankle - 1)
    body = np.array(torso)
    n_, lab, stats, _ = cv2.connectedComponentsWithStats((body[..., 3] > 0).astype(np.uint8))
    body[lab != 1 + np.argmax(stats[1:, 4]), 3] = 0          # stray boot pixels
    cape = body.copy()
    for x in range(52):                                                 # the cloak ripples
        dy = round(math.sin(x * .17 + t * math.tau * 2) * 2.4 * (52 - x) / 52)
        cape[:50, x] = np.roll(body[:, x], dy, axis=0)[:50]
    layer = Image.new('RGBA', size); layer.paste(Image.fromarray(cape), (PAD, 3 + bob))
    leg_layer = Image.new('RGBA', size)
    leg(leg_layer, hip, t, False, floor_ankle)
    frame.alpha_composite(leg_layer)
    frame.alpha_composite(outline(layer, (*INK, 255)))
    frame.save(f'assets/hero_run{f}.png')
    meta[f'run{f}'] = [PAD + 65, floor_ankle + 8]
json.dump(meta, open('assets/hero.json', 'w'))

# ---- firebird (keyed from black), training dummy, cut-scene stills ----
for name in ('bird_up', 'bird_down'):
    a = np.array(Image.open(f'art/{name}.png').convert('RGB'))
    alpha = (a.max(-1) > 60).astype(np.uint8) * 255
    rgba = Image.fromarray(np.dstack([a, alpha]), 'RGBA')
    small = shrink(rgba.crop(rgba.getchannel('A').getbbox()), 0.17)
    small.save(f'assets/{name}.png')
d = chroma('art/dummy.png'); d = d.crop(d.getchannel('A').getbbox()); d = shrink(d, 92 / d.height)
pad = Image.new('RGBA', (d.width + 2, d.height + 2)); pad.paste(d, (1, 1)); outline(pad).save('assets/dummy.png')
for i in range(1, 5):
    Image.open(f'art/cut{i}.png').convert('RGB').resize((640, 360), Image.Resampling.BOX).quantize(96, dither=Image.Dither.NONE).save(f'assets/cut{i}.png')
print('run, firebird, dummy, cut-scenes done')
