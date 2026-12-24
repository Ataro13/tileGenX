"""Cuts the approved concept art into parts, builds Godot 4 scenes with
AnimationPlayer animations and renders GIF previews from the same key data.

    python tools/build_heroes.py          (needs pillow and numpy)

Running it overwrites characters/*/*.png and *.tscn.
"""
import math
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SCALE = 5.0            # concept pixels per game pixel
FPS = 20

art = Image.open(ROOT / "source" / "heroes_concept.png").convert("RGB")
W, H = art.size
rgb = np.array(art).astype(int)


def background():
    bg = rgb[5, 5]
    close = np.abs(rgb - bg).max(axis=2) <= 11
    seen = np.zeros(close.shape, bool)
    # the border, plus pockets enclosed by the drawing
    todo = deque([(0, 0), (0, W - 1), (H - 1, 0), (H - 1, W - 1)])
    while todo:
        y, x = todo.popleft()
        if 0 <= y < H and 0 <= x < W and close[y, x] and not seen[y, x]:
            seen[y, x] = True
            todo.extend(((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)))
    return seen


solid = ~background()
# one shared palette keeps the pixel art crisp
# the palette comes from the characters only, not the cream background
strip = Image.fromarray(np.array(art)[solid].reshape(1, -1, 3))
flat = strip.quantize(48, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)
palette = np.array(flat.getpalette()[:144]).reshape(-1, 3)
index = np.array(art.quantize(palette=flat, dither=Image.Dither.NONE))
dark = palette.sum(axis=1) < 90


def polygon(points):
    mask = Image.new("1", (W, H))
    ImageDraw.Draw(mask).polygon(points, fill=1)
    return np.array(mask)


def largest(mask):
    """The biggest connected piece of a mask."""
    left = set(zip(*np.nonzero(mask)))
    best = []
    while left:
        piece = [left.pop()]
        for y, x in piece:
            for n in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if n in left:
                    left.remove(n)
                    piece.append(n)
        best = max(best, piece, key=len)
    out = np.zeros(mask.shape, bool)
    out[tuple(zip(*best))] = True
    return out


def shrink(rgba):
    """Downscale by picking the dominant colour of each block; keeps outlines."""
    h, w = rgba.shape[:2]
    out_h, out_w = round(h / SCALE), round(w / SCALE)
    out = np.zeros((out_h, out_w, 4), np.uint8)
    for j in range(out_h):
        for i in range(out_w):
            block = rgba[int(j * SCALE):int((j + 1) * SCALE), int(i * SCALE):int((i + 1) * SCALE)].reshape(-1, 4)
            opaque = block[block[:, 3] > 0]
            if len(opaque) < len(block) * 0.5:
                continue
            colours, counts = np.unique(opaque, axis=0, return_counts=True)
            black = colours[:, :3].astype(int).sum(axis=1) < 90
            if counts[black].sum() >= len(opaque) * 0.38:
                out[j, i] = colours[black][counts[black].argmax()]
            else:
                out[j, i] = colours[counts.argmax()]
    return Image.fromarray(out, "RGBA")


class Part:
    """A sprite with its joint. `joint` is in concept coordinates."""

    def __init__(self, name, image, origin, joint):
        self.name = name
        self.image = image
        self.offset = ((origin[0] - joint[0]) / SCALE, (origin[1] - joint[1]) / SCALE)
        self.joint = joint


def cut(name, mask, joint, colours=None):
    mask = mask & (solid if colours is None else colours >= 0)
    colours = index if colours is None else colours
    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    rgba[..., :3] = palette[np.maximum(colours[y0:y1, x0:x1], 0)]
    rgba[..., 3] = mask[y0:y1, x0:x1] * 255
    rgba[rgba[..., 3] == 0] = 0
    return Part(name, shrink(rgba), (x0, y0), joint)


def capsule(name, length, width, fill, shade):
    """A limb segment hidden partly under the clothes, drawn from its joint down."""
    w, h = round(width / SCALE) + 2, round((length + width) / SCALE) + 2
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=w // 2, fill=(8, 4, 12, 255))
    d.rounded_rectangle((1, 1, w - 2, h - 2), radius=w // 2 - 1, fill=fill)
    d.rectangle((1, w // 2, 2, h - w // 2), fill=shade)
    part = Part(name, img, (0, 0), (0, 0))
    part.offset = (-w / 2, -width / 2 / SCALE - 1)
    return part


def darker(part, name, k=0.68):
    a = np.array(part.image).astype(float)
    a[..., :3] *= k
    copy = Part(name, Image.fromarray(a.astype(np.uint8), "RGBA"), (0, 0), (0, 0))
    copy.offset = part.offset
    return copy


def glow(name, radius, colour):
    y, x = np.mgrid[-radius:radius, -radius:radius] + 0.5
    fall = np.clip(1 - np.hypot(x, y) / radius, 0, 1)
    steps = np.ceil(fall * 4) / 4       # banded, like the rest of the pixel art
    a = np.zeros((radius * 2, radius * 2, 4), np.uint8)
    a[..., :3] = colour
    a[..., 3] = (steps * 190).astype(np.uint8)
    part = Part(name, Image.fromarray(a, "RGBA"), (0, 0), (0, 0))
    part.offset = (-radius, -radius)
    return part


def sprout():
    img = Image.new("RGBA", (26, 30))
    d = ImageDraw.Draw(img)
    ink, stem, leaf, light = (8, 4, 12, 255), (66, 110, 78, 255), (105, 164, 128, 255), (170, 220, 150, 255)
    d.rectangle((11, 12, 15, 29), fill=ink)
    d.rectangle((12, 12, 14, 29), fill=stem)
    for box in ((0, 8, 13, 16), (13, 4, 25, 13), (7, 0, 17, 9)):
        d.ellipse(box, fill=leaf, outline=ink)
        d.line((box[0] + 3, box[1] + 3, box[2] - 4, box[1] + 3), fill=light)
    img = img.resize((44, 50), Image.Resampling.NEAREST)
    part = Part("sprout", img, (0, 0), (0, 0))
    part.offset = (-22, -50)
    return part


# ---------------------------------------------------------------- Lumi the fox
def lumi():
    ground = (490, 714)
    tail = polygon([(205, 265), (262, 268), (330, 320), (378, 370), (380, 440), (398, 450), (398, 505), (425, 515), (425, 600),
                    (400, 642), (300, 648), (215, 590), (200, 470), (230, 390), (250, 350)])
    arm = polygon([(562, 428), (598, 424), (600, 396), (642, 394), (660, 420), (660, 445), (642, 455), (640, 470), (562, 476)])
    lantern = polygon([(628, 440), (648, 440), (650, 470), (690, 485), (690, 556), (588, 556), (588, 485), (624, 470)])
    lower = polygon([(380, 577), (470, 577), (525, 572), (585, 545), (600, 545), (600, 768), (380, 768)])
    body = polygon([(150, 0), (700, 0), (700, 600), (150, 600)]) & ~tail & ~arm & ~lantern & ~lower
    body &= polygon([(360, 0), (640, 0), (640, 600), (398, 600), (398, 300), (360, 300)])
    boot = polygon([(482, 622), (535, 620), (548, 660), (566, 684), (594, 706), (594, 722), (518, 722), (506, 668), (484, 640)])
    parts = {p.name: p for p in [
        cut("tail", tail, (420, 556)),
        cut("body", body, (485, 550)),
        cut("arm", arm, (566, 452)),
        cut("lantern", lantern, (636, 444)),
        cut("boot_front", boot, (508, 628)),
        capsule("thigh_front", 82, 46, (255, 118, 72, 255), (200, 62, 70, 255)),
        glow("glow", 46, (255, 226, 120)),
    ]}
    parts["boot_back"] = darker(parts["boot_front"], "boot_back")
    parts["thigh_back"] = darker(parts["thigh_front"], "thigh_back")

    def game(x, y):
        return ((x - ground[0]) / SCALE, (y - ground[1]) / SCALE)

    hip_back, hip_front = game(462, 548), game(515, 545)
    hip_y = hip_front[1]
    tail_at, body_at = game(420, 556), game(485, 550)
    arm_local = ((566 - 485) / SCALE, (452 - 550) / SCALE)
    lantern_local = ((636 - 566) / SCALE, (444 - 452) / SCALE)
    knee = (0, 82 / SCALE)

    nodes = [  # name, parent, part; listed back to front
        ("Tail", "", "tail"),
        ("LegBack", "", "thigh_back"), ("ShinBack", "LegBack", "boot_back"),
        ("LegFront", "", "thigh_front"), ("ShinFront", "LegFront", "boot_front"),
        ("Body", "", "body"),
        ("Arm", "Body", "arm"), ("Lantern", "Body/Arm", "lantern"),
        ("Glow", "Body/Arm", "glow"),
    ]

    def pose(bob=0.0, lean=0.0, legs=((0, 0), (0, 0)), tail=0.0, arm=0.0, lamp=0.0, flash=0.0, squash=0.0):
        (tb, sb), (tf, sf) = legs
        frame = {
            "Tail": dict(position=(tail_at[0], tail_at[1] + bob), rotation=tail),
            "LegBack": dict(position=(hip_back[0], hip_y + bob), rotation=tb),
            "ShinBack": dict(position=knee, rotation=sb),
            "LegFront": dict(position=(hip_front[0], hip_y + bob), rotation=tf),
            "ShinFront": dict(position=knee, rotation=sf),
            "Body": dict(position=(body_at[0], body_at[1] + bob), rotation=lean, scale=(1 + squash, 1 - squash)),
            "Arm": dict(position=arm_local, rotation=arm),
            "Lantern": dict(position=lantern_local, rotation=lamp - arm - lean),   # hangs down
            "Glow": dict(position=(lantern_local[0], lantern_local[1] + 14), scale=(flash, flash), visible=flash > 0.05),
        }
        return frame

    def idle(t):
        s = math.sin(t * math.tau)
        return pose(bob=0.9 * max(0, s), tail=7 * math.sin(t * math.tau + 0.8), arm=2 * s, lamp=6 * math.sin(t * math.tau - 0.6),
                    legs=((4, -3), (-2, 1)))

    def run(t):
        p = t * math.tau
        leg = lambda q: (-40 * math.sin(q) - 4, 8 + 78 * max(0.0, math.cos(q)))
        return pose(bob=-3.2 * abs(math.cos(p)) + 0.5, lean=8, legs=(leg(p + math.pi), leg(p)),
                    tail=-30 + 9 * math.sin(2 * p + 1), arm=-12 * math.sin(p), lamp=-18 + 16 * math.sin(2 * p))

    def jump(t):
        k = min(1.0, t * 2.5)
        return pose(bob=-2 * k, lean=4, legs=((24 * k, 55 * k), (-48 * k, 70 * k)), tail=18 * k, arm=-30 * k, lamp=-10, squash=-0.07 * (1 - k))

    def fall(t):
        s = math.sin(t * math.tau)
        return pose(lean=2, legs=((20 + 4 * s, 20), (-26 - 4 * s, 28)), tail=-34 + 6 * s, arm=-52 + 6 * s, lamp=8 * s)

    def skill(t):              # flash of light: reveals hidden things
        up = min(1.0, t / 0.22) if t < 0.75 else max(0.0, (1 - t) / 0.25)
        burst = max(0.0, math.sin(max(0, min(1, (t - 0.2) / 0.6)) * math.pi))
        return pose(bob=1.5 * up, lean=-4 * up, legs=((10 * up, -6), (-12 * up, 6)), tail=14 * up,
                    arm=-58 * up, lamp=4 * math.sin(t * 30), flash=1.9 * burst)

    anims = {"idle": (idle, 1.8, True), "run": (run, 0.6, True), "jump": (jump, 0.5, False), "fall": (fall, 0.5, True), "skill": (skill, 0.9, False)}
    return "Lumi", parts, nodes, anims


# ---------------------------------------------------------------- Nix the druid
def nix():
    ground = (878, 716)
    shaft = polygon([(918, 728), (940, 728), (988, 560), (1022, 440), (1046, 400), (1070, 265), (1048, 260), (1028, 396), (1003, 436), (968, 560), (915, 718)])
    top = polygon([(1042, 146), (1122, 146), (1122, 228), (1110, 240), (1100, 268), (1040, 268), (1040, 190)])
    hand = polygon([(1006, 400), (1048, 398), (1050, 446), (1008, 450)])
    staff = (shaft | top | hand) & solid
    grey = (rgb[..., 2] >= rgb[..., 0]) & (rgb.sum(axis=2) > 110) & solid
    grey[:604] = False
    black = dark[index] & solid
    near = grey.copy()
    for dy, dx in ((0, 5), (0, -5), (5, 0), (-5, 0), (3, 3), (-3, -3), (3, -3), (-3, 3)):
        near |= np.roll(grey, (dy, dx), (0, 1))
    shoes = (grey | (near & black)) & ~staff
    leg_back = shoes & polygon([(740, 600), (866, 600), (866, 730), (740, 730)])
    leg_front = shoes & polygon([(895, 600), (1020, 600), (1020, 730), (895, 730)])
    leg_back, leg_front = largest(leg_back), largest(leg_front)

    # body: repaint what was behind the staff and the legs
    colours = np.where(solid, index.astype(int), -1)
    removed = staff | ((leg_back | leg_front) & (np.arange(H)[:, None] > 610))
    for y in range(H):
        xs = np.nonzero(removed[y])[0]
        for x in xs:
            sides = []
            for step in (-1, 1):
                i = x + step
                while 0 < i < W - 1 and removed[y, i]:
                    i += step
                sides.append(colours[y, i])
            inside = y > 400 and y < 640 and min(sides) >= 0
            colours[y, x] = sides[0] if inside else -1
    body = polygon([(690, 0), (1200, 0), (1200, 700), (690, 700)])

    parts = {p.name: p for p in [
        cut("body", body, (878, 600), colours),
        cut("leg_front", leg_front, (955, 604)),
        cut("leg_back", leg_back, (815, 604)),
        cut("staff", staff, (1027, 424)),
        glow("glow", 26, (170, 245, 150)),
        sprout(),
    ]}

    def game(x, y):
        return ((x - ground[0]) / SCALE, (y - ground[1]) / SCALE)

    hip_back, hip_front, body_at = game(815, 604), game(955, 604), game(878, 600)
    hand_local = ((1027 - 878) / SCALE, (424 - 600) / SCALE)
    tip_local = ((1080 - 1027) / SCALE, (190 - 424) / SCALE)
    nodes = [
        ("Body", "", "body"), ("LegBack", "", "leg_back"), ("LegFront", "", "leg_front"),
        ("Staff", "Body", "staff"), ("Glow", "Body/Staff", "glow"), ("Sprout", "", "sprout"),
    ]

    def pose(bob=0.0, lean=0.0, legs=((0, 0, 0), (0, 0, 0)), staff=0.0, lift=(0, 0), flash=0.0, grow=0.0, squash=0.0):
        (ab, xb, yb), (af, xf, yf) = legs
        return {
            "Body": dict(position=(body_at[0], body_at[1] + bob), rotation=lean, scale=(1 + squash, 1 - squash)),
            "LegBack": dict(position=(hip_back[0] + xb, hip_back[1] + yb), rotation=ab),
            "LegFront": dict(position=(hip_front[0] + xf, hip_front[1] + yf), rotation=af),
            "Staff": dict(position=(hand_local[0] + lift[0], hand_local[1] + lift[1]), rotation=staff),
            "Glow": dict(position=tip_local, scale=(flash, flash), visible=flash > 0.05),
            "Sprout": dict(position=(52, 0), scale=(min(1, grow * 1.6), grow), visible=grow > 0.05),
        }

    def idle(t):
        s = math.sin(t * math.tau)
        return pose(bob=1.0 * max(0, s), staff=1.5 * math.sin(t * math.tau - 0.7), squash=0.012 * max(0, s))

    def run(t):
        p = t * math.tau
        leg = lambda q: (-24 * math.sin(q), 8 * math.sin(q), -6 * max(0.0, math.cos(q)))
        return pose(bob=-2.6 * abs(math.cos(p)) + 0.5, lean=7, legs=(leg(p + math.pi), leg(p)),
                    staff=12 + 7 * math.sin(p), lift=(1, -3 + 1.5 * math.sin(2 * p)))

    def jump(t):
        k = min(1.0, t * 2.5)
        return pose(bob=-2 * k, lean=3, legs=((20 * k, -2 * k, -4 * k), (-32 * k, 4 * k, -7 * k)), staff=28 * k, lift=(0, -6 * k), squash=-0.06 * (1 - k))

    def fall(t):
        s = math.sin(t * math.tau)
        return pose(lean=1, legs=((14 + 3 * s, -3, -1), (-16 - 3 * s, 3, -2)), staff=-14 + 3 * s, lift=(0, -8), squash=-0.03)

    def skill(t):              # raise the staff, then plant it: a sprout trampoline grows
        up = min(1.0, t / 0.3) if t < 0.45 else max(0.0, (0.6 - t) / 0.15)
        grow = 0.0 if t < 0.55 else min(1.0, (t - 0.55) / 0.2) * (1.0 + 0.15 * math.sin((t - 0.55) * 26) * max(0, 1 - t))
        flash = max(0.0, math.sin(max(0, min(1, (t - 0.15) / 0.65)) * math.pi))
        return pose(bob=2 * max(0, 1 - abs(t - 0.62) * 8), lean=-4 * up + (5 if 0.55 < t < 0.8 else 0),
                    staff=-10 * up + (16 if 0.55 < t < 0.85 else 0), lift=(2 * up, -18 * up), flash=1.3 * flash, grow=grow)

    anims = {"idle": (idle, 2.0, True), "run": (run, 0.64, True), "jump": (jump, 0.5, False), "fall": (fall, 0.5, True), "skill": (skill, 1.2, False)}
    return "Nix", parts, nodes, anims


# ---------------------------------------------------------------- output
def key_frames(fn, length, loop):
    count = max(2, round(length * FPS))
    return [(i * length / count, fn(i / count)) for i in range(count)] + ([] if loop else [(length, fn(1.0))])


def value(prop, v):
    if prop == "rotation":
        return "%.4f" % math.radians(v)
    if prop == "visible":
        return "true" if v else "false"
    return "Vector2(%.2f, %.2f)" % v


def write_scene(folder, name, parts, nodes, anims):
    lines = []
    used = [n[2] for n in nodes]
    for i, part in enumerate(used):
        parts[part].image.save(folder / f"{part}.png")
        lines.append(f'[ext_resource type="Texture2D" path="res://characters/{folder.name}/{part}.png" id="{i + 1}"]')
    subs = []
    everything = dict(anims, RESET=(lambda t: anims["idle"][0](0), 0.05, False))
    for anim, (fn, length, loop) in everything.items():
        frames = key_frames(fn, length, loop)
        if anim == "RESET":
            frames = frames[:1]
        out = [f'[sub_resource type="Animation" id="a_{anim}"]', f'resource_name = "{anim}"', f"length = {length}"]
        if loop:
            out.append("loop_mode = 1")
        track = 0
        for node, parent, _ in nodes:
            path = f"{parent}/{node}" if parent else node
            for prop in frames[0][1][node]:
                times = ", ".join("%.3f" % t for t, _ in frames)
                values = ", ".join(value(prop, f[node][prop]) for _, f in frames)
                out += [f'tracks/{track}/type = "value"', f'tracks/{track}/path = NodePath("{path}:{prop}")',
                        f"tracks/{track}/interp = 1", f"tracks/{track}/loop_wrap = true",
                        f'tracks/{track}/keys = {{"times": PackedFloat32Array({times}), "transitions": PackedFloat32Array({", ".join("1" for _ in frames)}), '
                        f'"update": {1 if prop == "visible" else 0}, "values": [{values}]}}']
                track += 1
        subs.append("\n".join(out))
    table = ",\n".join(f'&"{a}": SubResource("a_{a}")' for a in everything)
    subs.append('[sub_resource type="AnimationLibrary" id="lib"]\n_data = {\n' + table + "\n}")

    text = [f"[gd_scene load_steps={len(lines) + len(subs) + 1} format=3]", ""] + lines + [""] + subs + ["", f'[node name="{name}" type="Node2D"]', ""]
    rest = anims["idle"][0](0)
    for node, parent, part in nodes:
        i = used.index(part) + 1
        p = parts[part]
        text.append(f'[node name="{node}" type="Sprite2D" parent="{parent or "."}"]')
        for prop, v in rest[node].items():
            text.append(f"{prop} = {value(prop, v)}")
        # children keep their own draw order; the back arm parts stay above the body
        text += [f'texture = ExtResource("{i}")', "centered = false", f"offset = Vector2({p.offset[0]:.2f}, {p.offset[1]:.2f})", ""]
    text += ['[node name="AnimationPlayer" type="AnimationPlayer" parent="."]', 'libraries = {\n&"": SubResource("lib")\n}', 'autoplay = "idle"', ""]
    (folder / f"{folder.name}.tscn").write_text("\n".join(text), encoding="utf-8")


def matrix(position, rotation=0.0, scale=(1, 1)):
    r = math.radians(rotation)
    c, s = math.cos(r), math.sin(r)
    return np.array([[c * scale[0], -s * scale[1], position[0]], [s * scale[0], c * scale[1], position[1]], [0, 0, 1]])


def render(parts, nodes, frame, size, feet):
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    world = {"": matrix(feet)}
    for node, parent, part in nodes:
        key = f"{parent}/{node}" if parent else node
        f = frame[node]
        world[key] = world[parent] @ matrix(f["position"], f.get("rotation", 0), f.get("scale", (1, 1)))
    for node, parent, part in nodes:
        key = f"{parent}/{node}" if parent else node
        if not frame[node].get("visible", True):
            continue
        m = world[key] @ matrix(parts[part].offset)
        if abs(np.linalg.det(m)) < 1e-4:
            continue
        inv = np.linalg.inv(m)
        layer = parts[part].image.transform(size, Image.Transform.AFFINE, data=tuple(inv[:2].ravel()), resample=Image.Resampling.NEAREST)
        canvas.alpha_composite(layer)
    return canvas


def preview(heroes):
    order = [("idle", 1.8), ("run", 2.4), ("jump", 0.5), ("fall", 0.8), ("skill", 1.4)]
    names = {"idle": "стоит", "run": "бежит", "jump": "прыжок", "fall": "падение", "skill": "навык"}
    from PIL import ImageFont
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 12)
    except OSError:
        font = ImageFont.load_default(14)
    frames = []
    for anim, seconds in order:
        for i in range(round(seconds * FPS)):
            t = i / FPS
            stage = Image.new("RGBA", (360, 190), (39, 52, 78, 255))
            d = ImageDraw.Draw(stage)
            d.rectangle((0, 164, 360, 190), fill=(62, 104, 78, 255))
            d.rectangle((0, 164, 360, 167), fill=(126, 184, 106, 255))
            if anim == "run":
                for x in range(-40, 400, 40):
                    d.rectangle(((x - t * 150) % 440 - 40, 172, (x - t * 150) % 440 - 26, 174), fill=(46, 80, 62, 255))
            for hero, x in zip(heroes, (100, 255)):
                _, parts, nodes, anims = hero
                fn, length, loop = anims[anim]
                k = (t / length) % 1 if loop else min(1.0, t / length)
                lift = 0
                if anim == "jump":
                    lift = 34 * math.sin(min(1, t / 0.5) * math.pi / 2)
                if anim == "fall":
                    lift = max(0, 34 * (1 - (t / 0.8) ** 2))
                stage.alpha_composite(render(parts, nodes, fn(k), stage.size, (x, 164 - lift)))
            d = ImageDraw.Draw(stage)
            d.text((10, 8), names[anim], fill=(255, 236, 190, 255), font=font)
            frames.append(stage.convert("RGB").resize((1080, 570), Image.Resampling.NEAREST))
    frames[0].save(ROOT / "preview" / "heroes.gif", save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0, optimize=True)
    return frames


if __name__ == "__main__":
    heroes = [lumi(), nix()]
    for name, parts, nodes, anims in heroes:
        write_scene(ROOT / "characters" / name.lower(), name, parts, nodes, anims)
    frames = preview(heroes)
    sheet = Image.new("RGB", (1620, 285 * 4))
    picks = [0, 40, 44, 48, 52, 86, 92, 96, 100, 112, 118, len(frames) - 8]
    for n, i in enumerate(picks):
        sheet.paste(frames[min(i, len(frames) - 1)].resize((540, 285), 0), (n % 3 * 540, n // 3 * 285))
    sheet.save("/tmp/sheet.png")
