#!/usr/bin/env python3
"""Builds Lumi's sprite sheet and Godot scene from whole-pose drawings.

    python3 tools/build_heroes.py          # redraw the sheet from source/ (overwrites it!)
    python3 tools/build_heroes.py --scene  # keep a hand-edited sheet, rebuild scene and preview

Needs numpy and Pillow. Every frame is one complete drawing: nothing is cut into limbs.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "characters" / "lumi"
# name, source picture. "keep_*" are finished frames that are copied unchanged.
POSES = [("idle", "idle"), ("breathe", None), ("run1", "run1"), ("run2", "run2"), ("run3", "run3"),
         ("run4", "run4"), ("jump", "keep_jump"), ("fall", "keep_fall"), ("windup", "attack1"),
         ("swipe", "attack2"), ("skill", "skill")]
GLOW = (22, -84)            # where the light appears, from the feet
COLS = 5
CELL = (240, 128)           # one frame on the sheet
FOOT = (112, 124)            # where the body stands inside a frame
SCALE = {}                  # pose: factor, if a drawing came out bigger or smaller
LIFT = {"run4": 6}        # airborne frames hang above the ground
ART_PIXEL = 7.7             # source pixels per sprite pixel, in a 1568 px wide drawing
HEIGHT = 101                # ears to toes of the standing pose, in sprite pixels


def load(name):
    """RGB picture and the mask of the character (magenta background removed)."""
    rgb = np.array(Image.open(ROOT / "source" / "lumi" / f"{name}.png").convert("RGB")).astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    # anything with a purple cast is background or its blended edge: Lumi has no purple
    mask = ~((r > 90) & (b > 90) & (g < np.minimum(r, b) * 0.65) & (b > r * 0.6))
    # shave the outermost pixels, where the background bleeds into the outline
    shaved = Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3))
    return rgb, np.array(shaved) > 0


def shrink(rgb, mask, palette, cell):
    """One sprite pixel = the most common palette colour of its source block."""
    w, h = int(rgb.shape[1] / cell), int(rgb.shape[0] / cell)
    index = np.array(Image.fromarray(rgb.astype(np.uint8)).quantize(palette=palette, dither=Image.Dither.NONE))
    index = np.where(mask, index.astype(int), -1)
    out = np.full((h, w), -1)
    for y in range(h):
        for x in range(w):
            block = index[int(y * cell):int((y + 1) * cell), int(x * cell):int((x + 1) * cell)].ravel()
            solid = block[block >= 0]
            if solid.size > block.size * 0.45:
                out[y, x] = np.bincount(solid).argmax()
    colours = np.array(palette.getpalette()).reshape(-1, 3)
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[out >= 0, :3] = colours[out[out >= 0]]
    rgba[out >= 0, 3] = 255
    return rgba


def body_x(a):
    """The middle of the teal tunic keeps frames from jittering sideways."""
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    teal = (a[..., 3] > 0) & (g > r + 30) & (b > r + 30)
    return int(np.median(np.nonzero(teal)[1]))


def build_sheet():
    loaded = {name: load(src) for name, src in POSES if src and not src.startswith("keep_")}
    sample = np.concatenate([rgb[mask][::7] for rgb, mask in loaded.values()])
    palette = Image.fromarray(sample[None].astype(np.uint8)).quantize(32, method=Image.Quantize.MEDIANCUT)
    # one scale for every drawing of the same width, measured on the standing pose
    rgb, mask = loaded["idle"]
    ys = np.nonzero(mask.sum(1) > 3)[0]
    cell = (ys.max() - ys.min() + 1) / HEIGHT / rgb.shape[1]
    frames = {}
    for name, src in POSES:
        if src and src.startswith("keep_"):
            frames[name] = Image.open(ROOT / "source" / "lumi" / f"{src}.png").convert("RGBA")
            continue
        if not src:
            continue
        rgb, mask = loaded[name]
        a = shrink(rgb, mask, palette, cell * rgb.shape[1] * SCALE.get(name, 1.0))
        ys, xs = np.nonzero(a[..., 3])
        x, y = FOOT[0] - body_x(a), FOOT[1] - (ys.max() + 1) - LIFT.get(name, 0)
        box = (xs.min() + x, xs.max() + x, ys.min() + y)
        assert box[0] >= 0 and box[1] < CELL[0] and box[2] >= 0, f"{name} does not fit: {box}"
        frame = Image.new("RGBA", CELL, (0, 0, 0, 0))
        frame.paste(Image.fromarray(a), (x, y))
        frames[name] = frame
        print(name, "height", ys.max() - ys.min() + 1)
    # breathing: everything above the belt sinks by one pixel
    idle = frames["idle"]
    belt = FOOT[1] - 34
    breathe = idle.copy()
    breathe.paste((0, 0, 0, 0), (0, 0, CELL[0], belt))
    top = idle.crop((0, 0, CELL[0], belt))
    breathe.alpha_composite(top, (0, 1))
    frames["breathe"] = breathe
    sheet = Image.new("RGBA", (CELL[0] * COLS, CELL[1] * ((len(POSES) + COLS - 1) // COLS)), (0, 0, 0, 0))
    for i, (name, _) in enumerate(POSES):
        sheet.paste(frames[name], (i % COLS * CELL[0], i // COLS * CELL[1]))
    OUT.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT / "lumi_sheet.png")
    glow()


def glow():
    """Stepped circle of warm light for the skill."""
    y, x = np.mgrid[-64:64, -64:64] + 0.5
    d = np.hypot(x, y)
    a = np.zeros((128, 128, 4), np.uint8)
    for radius, colour in [(62, (255, 214, 110, 34)), (46, (255, 224, 130, 60)),
                           (30, (255, 236, 160, 96)), (13, (255, 250, 214, 210))]:
        a[d < radius] = colour
    Image.fromarray(a).save(OUT / "glow.png")


# name: (list of (pose, seconds), loop)
ANIMS = {
    "idle": ([("idle", 0.7), ("breathe", 0.7)], True),
    "run": ([("run1", 0.1), ("run2", 0.1), ("run3", 0.1), ("run4", 0.1)], True),
    "jump": ([("jump", 0.3)], False),
    "fall": ([("fall", 0.3)], False),
    "attack": ([("windup", 0.09), ("swipe", 0.18), ("windup", 0.09)], False),
    "skill": ([("skill", 0.8)], False),
}


def glow_tracks(anim):
    lit = anim == "skill"
    keys = [("visible", "0", ["true" if lit else "false"], 1)]
    keys.append(("scale", "0, 0.15, 0.4, 0.65, 0.8",
                 [f"Vector2({v}, {v})" for v in (0.2, 0.9, 1.15, 1.0, 1.3)], 0) if lit
                else ("scale", "0", ["Vector2(1, 1)"], 0))
    out = []
    for i, (prop, times, values, update) in enumerate(keys, 1):
        out += [f'tracks/{i}/type = "value"', f'tracks/{i}/path = NodePath("Glow:{prop}")',
                f'tracks/{i}/keys = {{"times": PackedFloat32Array({times}), '
                f'"transitions": PackedFloat32Array({", ".join("1" for _ in values)}), '
                f'"update": {update}, "values": [{", ".join(values)}]}}']
    return out


def write_scene():
    index = {name: i for i, (name, _) in enumerate(POSES)}
    subs = []
    for anim, (steps, loop) in dict(ANIMS, RESET=([("idle", 0.05)], False)).items():
        times, values, t = [], [], 0.0
        for pose, seconds in steps:
            times.append("%.3f" % t)
            values.append(str(index[pose]))
            t += seconds
        subs.append("\n".join([
            f'[sub_resource type="Animation" id="a_{anim}"]', f'resource_name = "{anim}"', f"length = {t:.3f}"]
            + (["loop_mode = 1"] if loop else []) + [
            'tracks/0/type = "value"', 'tracks/0/path = NodePath("Sprite:frame")',
            f'tracks/0/keys = {{"times": PackedFloat32Array({", ".join(times)}), '
            f'"transitions": PackedFloat32Array({", ".join("1" for _ in times)}), '
            f'"update": 1, "values": [{", ".join(values)}]}}'] + glow_tracks(anim)))
    table = ",\n".join(f'&"{a}": SubResource("a_{a}")' for a in [*ANIMS, "RESET"])
    subs.append('[sub_resource type="AnimationLibrary" id="lib"]\n_data = {\n' + table + "\n}")
    text = [f"[gd_scene load_steps={len(subs) + 3} format=3]", "",
            '[ext_resource type="Texture2D" path="res://characters/lumi/lumi_sheet.png" id="1"]',
            '[ext_resource type="Texture2D" path="res://characters/lumi/glow.png" id="2"]', ""]
    text += ["\n\n".join(subs), "", '[node name="Lumi" type="Node2D"]', "",
             '[node name="Glow" type="Sprite2D" parent="."]', "visible = false",
             f"position = Vector2({GLOW[0]}, {GLOW[1]})", 'texture = ExtResource("2")', "",
             '[node name="Sprite" type="Sprite2D" parent="."]', 'texture = ExtResource("1")', "centered = false",
             f"offset = Vector2({-FOOT[0]}, {-FOOT[1]})", f"hframes = {COLS}",
             f"vframes = {(len(POSES) + COLS - 1) // COLS}", "",
             '[node name="AnimationPlayer" type="AnimationPlayer" parent="."]',
             'libraries = {\n&"": SubResource("lib")\n}', 'autoplay = "idle"', ""]
    (OUT / "lumi.tscn").write_text("\n".join(text), encoding="utf-8")


def preview():
    sheet = Image.open(OUT / "lumi_sheet.png").convert("RGBA")
    cells = {name: sheet.crop((i % COLS * CELL[0], i // COLS * CELL[1], (i % COLS + 1) * CELL[0], (i // COLS + 1) * CELL[1]))
             for i, (name, _) in enumerate(POSES)}
    frames, times = [], []
    for anim, repeat in [("idle", 2), ("run", 6), ("attack", 3), ("jump", 1), ("fall", 1), ("skill", 2)]:
        for _ in range(repeat):
            for pose, seconds in ANIMS[anim][0]:
                stage = Image.new("RGBA", (240, 150), (39, 52, 78, 255))
                d = ImageDraw.Draw(stage)
                d.rectangle((0, 134, 240, 150), fill=(62, 104, 78, 255))
                d.rectangle((0, 134, 240, 137), fill=(126, 184, 106, 255))
                lift = 24 if anim in ("jump", "fall") else 0
                if anim == "skill":
                    light = Image.open(OUT / "glow.png").convert("RGBA")
                    stage.alpha_composite(light, (120 + GLOW[0] - 64, 134 + GLOW[1] - 64))
                stage.alpha_composite(cells[pose], (120 - FOOT[0], 134 - FOOT[1] - lift))
                frames.append(stage.convert("RGB").resize((960, 600), Image.Resampling.NEAREST))
                times.append(int(seconds * 1000))
    (ROOT / "preview").mkdir(exist_ok=True)
    frames[0].save(ROOT / "preview" / "lumi.gif", save_all=True, append_images=frames[1:], duration=times, loop=0)


if __name__ == "__main__":
    if "--scene" not in sys.argv:
        build_sheet()
    write_scene()
    preview()
