#!/usr/bin/env python3
"""Builds Lumi's sprite sheet and Godot scene from whole-pose drawings.

    python3 tools/build_heroes.py          # redraw the sheet from source/ (overwrites it!)
    python3 tools/build_heroes.py --scene  # keep a hand-edited sheet, rebuild scene and preview

Needs numpy and Pillow. Every frame is one complete drawing: nothing is cut into limbs.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "characters" / "lumi"
# name, source picture
POSES = [("idle", "lumi_v3"), ("breathe", None), ("run1", "lumi/run1"), ("run2", "lumi/run2"),
         ("run3", "lumi/run3"), ("run4", "lumi/run4"), ("jump", "lumi/jump"), ("fall", "lumi/fall"),
         ("windup", "lumi/attack1"), ("swipe", "lumi/attack2")]
COLS = 5
CELL = (240, 128)           # one frame on the sheet
FOOT = (112, 124)            # where the body stands inside a frame
PAWS = {"run1": 9}        # rows of bare orange feet to paint brown, to match the other frames
LIFT = {"run3": 6}        # airborne frames hang above the ground
ART_PIXEL = 7.7             # source pixels per sprite pixel, in a 1568 px wide drawing


def load(name):
    """RGB picture and the mask of the character (background removed)."""
    im = Image.open(ROOT / "source" / f"{name}.png").convert("RGB")
    rgb = np.array(im).astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    if r[5, 5] > 200 and b[5, 5] > 200 and g[5, 5] < 80:        # magenta
        return rgb, ~((r > 150) & (b > 140) & (g < 110) & (b > r * 0.75))
    # plain light background: flood it from the border, so light fur stays
    near = (np.abs(rgb - rgb[5, 5]).sum(-1) < 30).astype(np.uint8) * 255
    flood = Image.fromarray(near).convert("L")
    ImageDraw.floodfill(flood, (0, 0), 128)
    return rgb, np.array(flood) != 128


def shrink(rgb, mask, palette):
    """One sprite pixel = the most common palette colour of its source block."""
    cell = ART_PIXEL * rgb.shape[1] / 1568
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
    loaded = {name: load(src) for name, src in POSES if src}
    sample = np.concatenate([rgb[mask][::7] for rgb, mask in loaded.values()])
    palette = Image.fromarray(sample[None].astype(np.uint8)).quantize(32, method=Image.Quantize.MEDIANCUT)
    frames = {}
    for name, (rgb, mask) in loaded.items():
        a = shrink(rgb, mask, palette)
        ys, xs = np.nonzero(a[..., 3])
        if name in PAWS:
            low = a[ys.max() + 1 - PAWS[name]:ys.max() + 1]
            orange = (low[..., 3] > 0) & (low[..., 0] > 140) & (low[..., 2] < 100)
            light = low[..., 0] > 225
            low[orange & light, :3] = (104, 60, 52)
            low[orange & ~light, :3] = (78, 42, 40)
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


# name: (list of (pose, seconds), loop)
ANIMS = {
    "idle": ([("idle", 0.7), ("breathe", 0.7)], True),
    "run": ([("run1", 0.1), ("run2", 0.1), ("run3", 0.1), ("run4", 0.1)], True),
    "jump": ([("jump", 0.3)], False),
    "fall": ([("fall", 0.3)], False),
    "attack": ([("windup", 0.09), ("swipe", 0.18), ("windup", 0.09)], False),
    "skill": ([("windup", 0.2), ("idle", 0.6)], False),
}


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
            f'"update": 1, "values": [{", ".join(values)}]}}']))
    table = ",\n".join(f'&"{a}": SubResource("a_{a}")' for a in [*ANIMS, "RESET"])
    subs.append('[sub_resource type="AnimationLibrary" id="lib"]\n_data = {\n' + table + "\n}")
    text = [f"[gd_scene load_steps={len(subs) + 2} format=3]", "",
            '[ext_resource type="Texture2D" path="res://characters/lumi/lumi_sheet.png" id="1"]', ""]
    text += ["\n\n".join(subs), "", '[node name="Lumi" type="Node2D"]', "",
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
    for anim, repeat in [("idle", 2), ("run", 6), ("attack", 3), ("jump", 1), ("fall", 1)]:
        for _ in range(repeat):
            for pose, seconds in ANIMS[anim][0]:
                stage = Image.new("RGBA", (240, 150), (39, 52, 78, 255))
                d = ImageDraw.Draw(stage)
                d.rectangle((0, 134, 240, 150), fill=(62, 104, 78, 255))
                d.rectangle((0, 134, 240, 137), fill=(126, 184, 106, 255))
                lift = 24 if anim in ("jump", "fall") else 0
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
