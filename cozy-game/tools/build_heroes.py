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
SCALE = 1.0            # concept pixels per game pixel
FPS = 20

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


def load(source, scale):
    """Makes one source drawing current: pixels, mask, palette and size."""
    global art, W, H, SCALE, rgb, solid, palette, index, dark
    art = Image.open(ROOT / "source" / source).convert("RGB")
    W, H = art.size
    SCALE = scale
    rgb = np.array(art).astype(int)
    solid = ~background()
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
            if counts[black].sum() >= len(opaque) * 0.42:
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


def nearest(rgb_value):
    return int(np.abs(palette - np.array(rgb_value)).sum(axis=1).argmin())


def outline(image):
    """A one pixel ink edge wherever the sprite touches empty space."""
    a = np.array(image)
    on = np.pad(a[..., 3] > 0, 1)
    edge = on[1:-1, 1:-1] & ~(on[:-2, 1:-1] & on[2:, 1:-1] & on[1:-1, :-2] & on[1:-1, 2:])
    a[edge, :3] = INK[:3]
    return Image.fromarray(a, "RGBA")


def cut(name, mask, joint, colours=None, inked=False):
    mask = mask & (solid if colours is None else colours >= 0)
    colours = index if colours is None else colours
    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    rgba[..., :3] = palette[np.maximum(colours[y0:y1, x0:x1], 0)]
    rgba[..., 3] = mask[y0:y1, x0:x1] * 255
    rgba[rgba[..., 3] == 0] = 0
    image = shrink(rgba)
    return Part(name, outline(image) if inked else image, (x0, y0), joint)


INK = (8, 4, 12, 255)


def capsule(name, length, width, fill):
    """A limb bone in game pixels: rounded, outlined, joint at the upper end."""
    w, h = width + 2, length + width + 2
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=w // 2, fill=INK)
    d.rounded_rectangle((1, 1, w - 2, h - 2), radius=w // 2 - 1, fill=fill)
    d.line((1, w // 2, 1, h - w // 2), fill=tuple(int(c * 0.72) for c in fill[:3]) + (255,))
    part = Part(name, img, (0, 0), (0, 0))
    part.offset = (-w / 2, -w / 2)
    return part


def swoosh():
    img = Image.new("RGBA", (46, 40))
    d = ImageDraw.Draw(img)
    d.pieslice((-22, 0, 45, 39), -80, 80, fill=(255, 244, 205, 235))
    d.ellipse((-30, 3, 33, 36), fill=(0, 0, 0, 0))
    d.pieslice((-16, 6, 39, 33), -70, 70, fill=(255, 176, 92, 170))
    d.ellipse((-28, 7, 29, 32), fill=(0, 0, 0, 0))
    part = Part("swoosh", img, (0, 0), (0, 0))
    part.offset = (-8, -20)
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


# ---------------------------------------------------------------- the rig
def colour(x, y):
    """The palette colour around a point of the source drawing."""
    block = index[y - 6:y + 7, x - 6:x + 7].ravel()
    values, counts = np.unique(block, return_counts=True)
    return tuple(int(c) for c in palette[values[counts.argmax()]]) + (255,)


def lighter(c, k=1.3):
    return tuple(min(255, int(v * k)) for v in c[:3]) + (255,)


def spline(keys, p):
    """Smooth cyclic interpolation through (phase, value) keys."""
    n = len(keys)
    i = max(k for k in range(n) if keys[k][0] <= p % 1)
    at = lambda k: (keys[k % n][0] + (k // n), keys[k % n][1])
    (t0, v0), (t1, v1), (t2, v2), (t3, v3) = at(i - 1), at(i), at(i + 1), at(i + 2)
    u = (p % 1 - t1) / (t2 - t1)
    m1, m2 = (v2 - v0) / (t2 - t0) * (t2 - t1), (v3 - v1) / (t3 - t1) * (t2 - t1)
    return ((2 * u**3 - 3 * u**2 + 1) * v1 + (u**3 - 2 * u**2 + u) * m1 + (-2 * u**3 + 3 * u**2) * v2 + (u**3 - u**2) * m2)


# One leg through a running stride. Thigh: degrees forward; knee: degrees bent back.
THIGH = [(0.00, 32), (0.14, 6), (0.30, -30), (0.44, -38), (0.58, -6), (0.72, 40), (0.87, 48)]
KNEE = [(0.00, 18), (0.14, 38), (0.30, 16), (0.44, 80), (0.58, 118), (0.72, 92), (0.87, 34)]


def hero(name, ground, spec):
    """Builds the parts, the node tree and the pose function of one hero.

    Angles given to pose() are "forward" angles; positive Godot rotation is
    clockwise, which for a hanging limb means backwards.
    """
    def game(x, y):
        return ((x - ground[0]) / SCALE, (y - ground[1]) / SCALE)

    hip, shoulder = game(*spec["hip"]), game(*spec["shoulder"])
    thigh, shin = spec["thigh"], spec["shin"]
    upper, fore = spec["upper"], spec["fore"]
    boot, hand = spec["boot"], spec["hand"]

    parts = {p.name: p for p in [spec["body"], boot, hand,
             capsule("thigh", thigh, spec["leg_width"], spec["leg_colour"]),
             capsule("shin", shin, spec["leg_width"] - 1, spec["shin_colour"]),
             capsule("upper", upper, spec["arm_width"], lighter(spec["sleeve"], spec.get("tint", 1.3))),
             capsule("fore", fore, spec["arm_width"] - 1, lighter(spec["sleeve"], spec.get("tint", 1.3))),
             glow("glow", 22, spec["light"])] + spec.get("extra", [])}
    for part in ("boot", "hand", "thigh", "shin", "upper", "fore"):
        parts[part + "_back"] = darker(parts[part], part + "_back", 0.66)

    nodes = list(spec.get("behind", []))
    for side in ("Back", "Front"):
        suffix = "_back" if side == "Back" else ""
        if side == "Front":
            nodes.append(("Body", "", "body"))
        arm_root = "Body/" if side == "Front" else ""
        leg = [("Leg" + side, "", "thigh" + suffix), ("Shin" + side, f"Leg{side}", "shin" + suffix),
               ("Boot" + side, f"Leg{side}/Shin{side}", "boot" + suffix)]
        arm = [("Arm" + side, arm_root.rstrip("/"), "upper" + suffix), ("Fore" + side, f"{arm_root}Arm{side}", "fore" + suffix),
               ("Hand" + side, f"{arm_root}Arm{side}/Fore{side}", "hand" + suffix)]
        nodes += (arm + leg) if side == "Back" else (leg + arm)
    nodes += [("Glow", "Body/ArmFront/ForeFront", "glow")]
    if "behind" in spec:          # the tail swings round to the front when attacking
        parts["swoosh"] = swoosh()
        nodes += [("TailFront", "", "tail"), ("Swoosh", "", "swoosh")]

    body_local = (shoulder[0] - hip[0], shoulder[1] - hip[1])

    def reach(t, k):
        """How far below the hip the sole is for these leg angles."""
        a, b = math.radians(t), math.radians(t - k)
        return thigh * math.cos(a) + shin * math.cos(b) + spec["sole"] * math.cos(b)

    def pose(legs=((0, 2), (0, 2)), arms=((0, 10), (0, 10)), lean=0.0, bob=None, air=0.0, tail=0.0, flash=0.0, squash=0.0, strike=False, turn=1.0, sweep=0.0):
        (tb, kb), (tf, kf) = legs
        (sb, eb), (sf, ef) = arms
        ground_y = -max(reach(tb, kb), reach(tf, kf))       # the lower foot stands on the floor
        hip_y = ground_y - air + (bob or 0.0)
        root = (hip[0], hip_y)
        rad = math.radians(lean)

        def onbody(x, y):       # a point of the leaning upper body, seen from the root
            return (root[0] + x * math.cos(rad) - y * math.sin(rad), root[1] + x * math.sin(rad) + y * math.cos(rad))

        anchor = spec["anchor"]                               # body sprite joint relative to the hip
        frame = {
            "Body": dict(position=onbody(*anchor), rotation=lean, scale=((1 + squash) * turn, 1 - squash)),
            "LegBack": dict(position=(root[0] - 1, root[1]), rotation=-tb),
            "LegFront": dict(position=(root[0] + 1, root[1]), rotation=-tf),
            "ShinBack": dict(position=(0, thigh), rotation=kb), "ShinFront": dict(position=(0, thigh), rotation=kf),
            "BootBack": dict(position=(0, shin), rotation=0.0), "BootFront": dict(position=(0, shin), rotation=0.0),
            "ArmFront": dict(position=(body_local[0] - anchor[0], body_local[1] - anchor[1]), rotation=-sf - lean),
            "ArmBack": dict(position=onbody(body_local[0] + 2, body_local[1]), rotation=-sb),
            "ForeBack": dict(position=(0, upper), rotation=-eb), "ForeFront": dict(position=(0, upper), rotation=-ef),
            "HandBack": dict(position=(0, fore), rotation=0.0), "HandFront": dict(position=(0, fore), rotation=0.0),
            "Glow": dict(position=(0, fore + 3), scale=(flash, flash), visible=flash > 0.05),
        }
        if "behind" in spec:
            tx, ty = spec["tail_at"]
            frame["Tail"] = dict(position=onbody(tx, ty), rotation=tail, visible=not strike)
            frame["TailFront"] = dict(position=(-tx, hip_y + ty - 3), rotation=-sweep, scale=(-1.0, 1.0), visible=strike)
            frame["Swoosh"] = dict(position=(14, hip_y - 6), rotation=-sweep * 0.6, visible=strike)
        return frame

    def idle(t):
        s = math.sin(t * math.tau)
        breathe = max(0.0, s)
        return pose(legs=((-7, 3), (7, 3)), arms=((-6 - 2 * s, 12), (4 + 2 * s, 14)), bob=0.0,
                    squash=0.015 * breathe, tail=6 * math.sin(t * math.tau + 0.8))

    def run(t):
        front = (spline(THIGH, t), spline(KNEE, t))
        back = (spline(THIGH, t + 0.5), spline(KNEE, t + 0.5))
        swing = math.cos(t * math.tau)                        # arms oppose the legs
        flight = (t % 0.5 - 0.30) / 0.2                       # both feet leave the ground
        air = 4.5 * math.sin(flight * math.pi) if 0 < flight < 1 else 0.0
        return pose(legs=(back, front), arms=((62 * swing - 6, 88 + 14 * swing), (-62 * swing - 6, 88 - 14 * swing)),
                    lean=15 + 2 * math.cos(2 * t * math.tau), air=air, tail=20 + 9 * math.sin(2 * t * math.tau + 0.6))

    def jump(t):
        k = min(1.0, t * 3)
        return pose(legs=((-34 * k, 72 * k), (62 * k, 96 * k)), arms=((-55 * k, 40), (105 * k, 55)), lean=8, air=4 * k,
                    tail=-6 * k, squash=-0.08 * (1 - k))

    def fall(t):
        s = math.sin(t * math.tau)
        return pose(legs=((-20 - 5 * s, 34), (28 + 5 * s, 30)), arms=((-95 + 12 * s, 30), (120 - 12 * s, 25)), lean=5, air=3,
                    tail=34 + 8 * s)

    def smooth(a, b, x):
        u = max(0.0, min(1.0, (x - a) / (b - a)))
        return u * u * (3 - 2 * u)

    def skill(t):
        burst = max(0.0, math.sin(max(0.0, min(1.0, (t - 0.2) / 0.6)) * math.pi))
        if name == "Lumi":            # both paws thrust forward: a flash of light
            k = smooth(0, 0.22, t) * (1 - smooth(0.78, 1, t))
            return pose(legs=((-7 - 15 * k, 3 + 8 * k), (7 + 24 * k, 3 + 20 * k)), arms=((74 * k - 6, 12 + 14 * k), (88 * k + 4, 14)),
                        lean=-7 * k, tail=26 * k, flash=1.6 * burst)
        k = smooth(0, 0.3, t) * (1 - smooth(0.8, 1, t))   # kneel, touch the ground, wake its magic
        return pose(legs=((-7 + 2 * k, 3 + 92 * k), (7 + 62 * k, 3 + 92 * k)), arms=((-6 - 20 * k, 12 + 30 * k), (4 + 40 * k, 14 + 6 * k)),
                    lean=30 * k, flash=0.8 * burst)

    def attack(t):             # crouch, spin round and whip the tail forward
        if t < 0.28:
            k = t / 0.28
            return pose(legs=((-20 * k, 30 * k), (26 * k, 40 * k)), arms=((40 * k, 40), (-30 * k, 60)), lean=-10 * k,
                        tail=38 * k, squash=0.08 * k)
        if t < 0.72:
            k = (t - 0.28) / 0.44
            return pose(legs=((-34, 22), (38, 34)), arms=((-70, 30), (-35, 50)), lean=12, turn=-1.0 if k < 0.4 else 1.0,
                        strike=True, sweep=34 - 62 * k, squash=0.04)
        k = 1 - (t - 0.72) / 0.28
        return pose(legs=((-20 * k, 16 * k), (22 * k, 20 * k)), arms=((-30 * k, 20), (-10 * k, 20)), lean=8 * k, tail=-14 * k)

    anims = {"idle": (idle, 1.8, True), "run": (run, 0.44, True), "jump": (jump, 0.4, False), "fall": (fall, 0.45, True),
             "skill": (skill, 0.9 if name == "Lumi" else 1.3, False)}
    if "behind" in spec:
        anims["attack"] = (attack, 0.36, False)
    return name, parts, nodes, anims


def lumi():
    K = 2016 / 1568                 # the numbers below are for a 1568 px wide view
    at = lambda x, y: (round(x * K), round(y * K))
    area = lambda points: polygon([at(x, y) for x, y in points])
    shade = lambda x, y: colour(*at(x, y))
    load("lumi_v3.png", 11.3 * K)
    ground = at(962, 836)
    tail = area([(372, 530), (500, 466), (610, 436), (724, 470), (822, 545), (848, 600), (846, 700), (760, 748),
                    (690, 770), (560, 764), (448, 692), (372, 572)])
    near_arm = area([(846, 428), (912, 428), (920, 470), (890, 510), (884, 560), (904, 600), (894, 648), (856, 662),
                        (812, 642), (806, 590), (818, 556), (820, 505)])
    far_arm = area([(1036, 470), (1068, 470), (1102, 590), (1096, 644), (1044, 644), (1036, 580)])
    paw = area([(810, 562), (878, 558), (900, 600), (890, 646), (852, 658), (814, 638)])
    legs = area([(836, 660), (900, 648), (1060, 648), (1120, 700), (1120, 860), (780, 860), (780, 740), (836, 716)])
    boot = area([(968, 746), (1042, 746), (1048, 776), (1090, 790), (1106, 836), (972, 838)])

    colours = np.where(solid, index.astype(int), -1)
    tunic = nearest((34, 108, 112))
    belt = nearest((96, 56, 44))
    yy = np.arange(H)[:, None]
    xx = np.arange(W)[None, :]
    inside = near_arm & solid & (xx >= 846 * K)
    colours[near_arm & solid] = -1
    colours[inside & (yy < 648 * K)] = tunic
    colours[inside & (yy >= 548 * K) & (yy < 606 * K)] = belt
    body = area([(700, 0), (1150, 0), (1150, 660), (700, 660)]) & ~tail & ~legs & ~far_arm
    tail = tail & ~near_arm & ~legs
    orange = shade(1012, 705)
    spec = dict(
        hip=at(942, 614), shoulder=at(884, 456), thigh=7, shin=6, sole=7, upper=7, fore=7, leg_width=7, arm_width=6,
        leg_colour=orange, shin_colour=orange, sleeve=orange, tint=1.0, light=(255, 226, 120),
        body=cut("body", body, at(942, 614), colours, inked=True), anchor=(0.0, 0.0),
        boot=cut("boot", boot, at(1006, 756)), hand=cut("hand", paw, at(850, 570), inked=True),
        behind=[("Tail", "", "tail")], extra=[cut("tail", tail, at(832, 600))], tail_at=((832 - 942) * K / SCALE, (600 - 614) * K / SCALE))
    return hero("Lumi", ground, spec)


def nix():
    load("heroes_v2.png", 9.4)
    ground = (945, 734)
    hand = polygon([(880, 530), (932, 530), (934, 562), (920, 580), (888, 580), (878, 556)])
    arm = polygon([(858, 430), (905, 396), (946, 430), (950, 536), (936, 582), (880, 584), (868, 540), (852, 520)])
    legs = polygon([(840, 606), (1050, 606), (1050, 750), (840, 750)])
    boot = polygon([(952, 668), (996, 668), (1000, 690), (1028, 704), (1028, 738), (950, 738)])

    colours = np.where(solid, index.astype(int), -1)
    cloak = nearest((86, 132, 92))
    colours[arm & solid] = cloak
    body = polygon([(760, 0), (1100, 0), (1100, 606), (760, 606)])
    spec = dict(
        hip=(935, 568), shoulder=(903, 432), thigh=9, shin=9, sole=7, upper=7, fore=7, leg_width=7, arm_width=6,
        leg_colour=colour(915, 640), shin_colour=colour(975, 668), sleeve=colour(875, 480), light=(170, 245, 150),
        body=cut("body", body, (935, 568), colours, inked=True), anchor=(0.0, 0.0),
        boot=cut("boot", boot, (974, 674), inked=True), hand=cut("hand", hand, (906, 535), inked=True))
    return hero("Nix", ground, spec)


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
                        f"tracks/{track}/interp = {0 if anim == 'attack' else 1}", f"tracks/{track}/loop_wrap = true",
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


def render(parts, nodes, frame, size, feet, flip=False):
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    world = {"": matrix(feet, scale=(-1 if flip else 1, 1))}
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
    order = [("run", 2.2), ("attack", 1.44), ("idle", 1.8), ("jump", 0.5), ("fall", 0.8), ("skill", 1.4)]
    names = {"idle": "стоит", "run": "бежит", "attack": "атака хвостом", "jump": "прыжок", "fall": "падение", "skill": "навык"}
    from PIL import ImageFont
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 12)
    except OSError:
        font = ImageFont.load_default(14)
    frames = []
    for anim, seconds in order:
        for i in range(round(seconds * FPS)):
            t = i / FPS
            stage = Image.new("RGBA", (240, 130), (39, 52, 78, 255))
            d = ImageDraw.Draw(stage)
            d.rectangle((0, 108, 240, 130), fill=(62, 104, 78, 255))
            d.rectangle((0, 108, 240, 111), fill=(126, 184, 106, 255))
            if anim == "run":
                for x in range(0, 320, 40):
                    d.rectangle(((x - t * 170) % 320 - 40, 116, (x - t * 170) % 320 - 26, 118), fill=(46, 80, 62, 255))
            for hero, x in zip(heroes, (90, 196)):
                who, parts, nodes, anims = hero
                if who == "Nix":
                    fn, length, loop = anims["idle"]
                    idle_frame = fn((t / length) % 1)
                    stage.alpha_composite(render(parts, nodes, idle_frame, stage.size, (x, 108), flip=True))
                    continue
                fn, length, loop = anims[anim]
                if anim == "attack":
                    t = t % 0.72
                k = (t / length) % 1 if loop else min(1.0, t / length)
                lift = 0
                if anim == "jump":
                    lift = 26 * math.sin(min(1, t / 0.5) * math.pi / 2)
                if anim == "fall":
                    lift = max(0, 26 * (1 - (t / 0.8) ** 2))
                stage.alpha_composite(render(parts, nodes, fn(k), stage.size, (x, 108 - lift)))
            d = ImageDraw.Draw(stage)
            d.text((8, 6), names[anim], fill=(255, 236, 190, 255), font=font)
            frames.append(stage.convert("RGB").resize((960, 520), Image.Resampling.NEAREST))
    frames[0].save(ROOT / "preview" / "heroes.gif", save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0, optimize=True)
    return frames


if __name__ == "__main__":
    heroes = [lumi(), nix()]
    for name, parts, nodes, anims in heroes:
        write_scene(ROOT / "characters" / name.lower(), name, parts, nodes, anims)
    preview(heroes)

