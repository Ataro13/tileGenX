#!/usr/bin/env python3
"""Turns the approved professional pixel-art candidates into in-game textures.

    python3 tools/build_pixel_candidates.py

Sources are the AI candidates in source/pixel_candidates/ (white background).
The white is keyed out by flood-filling the connected near-white background
(enclosed cream spots stay), then every picture gets the same treatment as
the rest of the game (build_level.pixels: majority colour per pixel).
The torch gains its 8-frame flame loop and each butterfly a 6-frame cyclic
wing flap (wing halves foreshorten toward the body and back).

    python3 tools/build_pixel_candidates.py   # from the cozy-game/ folder
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
import build_level as lv

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source" / "pixel_candidates"
WORLD = ROOT / "levels" / "level1" / "world"
LAYOUT = ROOT / "levels" / "level1" / "layout"


def keyed_white(name):
    """RGBA picture with the connected near-white background removed."""
    im = Image.open(SRC / f"{name}.png").convert("RGB")
    a = np.array(im).astype(int)
    near_white = (a.min(axis=2) > 205) & (a.max(axis=2) - a.min(axis=2) < 45)
    mask = Image.fromarray((near_white.astype(np.uint8) * 255)).copy()  # writable: floodfill needs it
    seeds = ([(x, 0) for x in np.where(near_white[0])[0]]
             + [(x, im.height - 1) for x in np.where(near_white[-1])[0]]
             + [(0, y) for y in np.where(near_white[:, 0])[0]]
             + [(im.width - 1, y) for y in np.where(near_white[:, -1])[0]])
    for seed in seeds:                      # paint 128 over every border-connected white region
        if mask.getpixel(seed) == 255:
            ImageDraw.floodfill(mask, seed, 128)
    pocket = np.zeros(near_white.shape, bool)   # big enclosed pockets (e.g. between bridge ropes) are background too,
    ys, xs = np.where(np.array(mask) == 255)    # small enclosed near-white bits (wing spots, white petals) stay solid
    for y, x in zip(ys.tolist(), xs.tolist()):
        if mask.getpixel((x, y)) != 255:
            continue
        ImageDraw.floodfill(mask, (x, y), 200)
        comp = np.array(mask) == 200
        if comp.sum() > 2500:
            pocket |= comp
    alpha = np.where((np.array(mask) == 128) | pocket, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([a, alpha]).astype(np.uint8), "RGBA")


def cropped(im, pad=6):
    box = im.getbbox()
    box = (max(0, box[0] - pad), max(0, box[1] - pad),
           min(im.width, box[2] + pad), min(im.height, box[3] + pad))
    return im.crop(box)


def fitted(name, canvas_size, valign="center", colours=96):
    """The candidate, contain-fit into a transparent canvas of the game's size."""
    im = cropped(keyed_white(name))
    k = min(canvas_size[0] / im.width, canvas_size[1] / im.height)
    size = (max(1, round(im.width * k)), max(1, round(im.height * k)))
    small = lv.pixels(im, size, colours)
    out = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
    x = (canvas_size[0] - size[0]) // 2
    y = {"top": 0, "bottom": canvas_size[1] - size[1]}.get(valign, (canvas_size[1] - size[1]) // 2)
    out.paste(small, (x, y), small)
    return out


def rows_alpha(im):
    return (np.array(im)[..., 3] > 0).sum(axis=1)


def anchor_report(name, im):
    rows = rows_alpha(im)
    bbox = im.getbbox()
    info = f"{name}: {im.size[0]}x{im.size[1]} content {bbox}"
    if "bridge" in name:
        deck = next((y for y in range(im.height - 6)
                     if all(c > 0.65 * im.width for c in rows[y:y + 7])), -1)
        info += f" deck_top={deck}"
    if "horizontal_vine" in name:
        smooth = np.convolve(rows, np.ones(5), "valid")
        info += f" stem_y={int(np.argmax(smooth)) + 2}"
    if "mushroom" in name:
        info += f" cap_top={next((y for y, c in enumerate(rows) if c >= 10), -1)}"
    if "torch" in name:
        info += f" bottom={len(rows) - 1 - int(np.argmax(rows[::-1] > 0))}"
    print(info)


def torch_sheet():
    """One approved torch -> the 8-frame loop: flame sways and breathes, embers drift."""
    im = cropped(keyed_white("torch"))
    k = 132 / im.height                       # headroom above the flame for the tall frames
    small = lv.pixels(im, (max(1, round(im.width * k)), 132), 96)
    base = Image.new("RGBA", (72, 144), (0, 0, 0, 0))
    base.paste(small, ((72 - small.width) // 2, 12), small)
    a = np.array(base).astype(int)
    flame = (a[..., 3] > 0) & (a[..., 0] > 170) & (a[..., 1] < 190) & (a[..., 2] < 120)
    cup_top = max(y for y in range(110) if flame[y].sum() > 4)
    print(f"torch: cup_top={cup_top}")
    sheet = Image.new("RGBA", (72 * 8, 144), (0, 0, 0, 0))
    for f in range(8):
        phase = 2 * math.pi * f / 8
        sway = round(4 * math.sin(phase))
        tall = 1.0 + 0.09 * math.sin(phase + 0.7)
        frame = base.copy()
        flame_im = base.crop((0, 0, 72, cup_top + 1))
        flame_im = flame_im.resize((72, max(1, round(flame_im.height * tall))), Image.Resampling.NEAREST)
        arr = np.array(frame)
        arr[:cup_top + 1] = 0
        frame = Image.fromarray(arr)
        frame.paste(flame_im, (0, cup_top + 1 - flame_im.height), flame_im)
        arr = np.array(frame)
        for y in range(cup_top + 1):          # shear: the flame tip leans furthest
            dx = round(sway * (cup_top - y) / max(1, cup_top))
            if dx:
                row = np.roll(arr[y], dx, axis=0)
                if dx > 0:
                    row[:dx] = 0
                else:
                    row[dx:] = 0
                arr[y] = row
        frame = Image.fromarray(arr)
        d = ImageDraw.Draw(frame)
        for x, y in ((18, 16), (52, 24), (33, 8)):
            x, y = x + sway, y + (f % 3) - 1
            d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(255, 220, 120, 255))
        sheet.paste(frame, (f * 72, 0), frame)
    return sheet


def butterfly_frames(side_crop):
    """One butterfly -> 6 frames of a cyclic flap: wings foreshorten toward the body."""
    W, H = 760, 532
    k = min(W / side_crop.width, H / side_crop.height)
    fit = side_crop.resize((round(side_crop.width * k), round(side_crop.height * k)), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.paste(fit, ((W - fit.width) // 2, (H - fit.height) // 2))
    cx, body_half = W // 2, 20
    frames = Image.new("RGBA", (80 * 6, 56), (0, 0, 0, 0))
    for i, s in enumerate((1.0, 0.90, 0.74, 0.60, 0.74, 0.90)):
        frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        left = canvas.crop((0, 0, cx - body_half, H))
        right = canvas.crop((cx + body_half, 0, W, H))
        lw = max(1, round(left.width * s))
        rw = max(1, round(right.width * s))
        frame.paste(left.resize((lw, H), Image.Resampling.LANCZOS), (cx - body_half - lw, 0))
        frame.paste(right.resize((rw, H), Image.Resampling.LANCZOS), (cx + body_half, 0))
        frame.paste(canvas.crop((cx - body_half, 0, cx + body_half, H)), (cx - body_half, 0))
        small = lv.pixels(frame, (80, 56), 64)
        frames.paste(small, (i * 80, 0), small)
    return frames


def butterfly_sheets():
    """The approved pair -> two cyclic sheets: orange (butterflies.png) and blue."""
    im = keyed_white("butterflies")
    cols = (np.array(im)[..., 3] > 0).sum(axis=0)
    lo, hi = im.width * 35 // 100, im.width * 65 // 100
    split = lo + int(np.argmin(cols[lo:hi]))
    orange = cropped(im.crop((0, 0, split - 4, im.height)))
    blue = cropped(im.crop((split + 4, 0, im.width, im.height)))
    print(f"butterflies: split={split} orange={orange.size} blue={blue.size}")
    return butterfly_frames(orange), butterfly_frames(blue)


def main():
    WORLD.mkdir(parents=True, exist_ok=True)
    LAYOUT.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("bridge_steps.png", WORLD / "wood_bridge.png", (640, 144), "center"),
        ("mushroom.png", WORLD / "mushroom_trampoline.png", (116, 96), "bottom"),
        ("vine_horizontal.png", WORLD / "horizontal_vine.png", (512, 64), "center"),
        ("vine_vertical.png", WORLD / "vine.png", (40, 302), "center"),
        ("grass_flowers.png", LAYOUT / "flowers_patch.png", (144, 72), "bottom"),
        ("grass.png", LAYOUT / "grass_tuft.png", (112, 72), "bottom"),
        ("spikes_wood.png", WORLD / "wood_spikes.png", (176, 52), "bottom"),
        ("spikes_stone.png", WORLD / "spikes_stone.png", (176, 52), "bottom"),
        ("spikes_crystal.png", WORLD / "spikes_crystal.png", (176, 52), "bottom"),
        ("beam_a.png", WORLD / "wood_beam.png", (240, 56), "bottom"),
    ]
    for src, dst, size, valign in jobs:
        im = fitted(src[:-4], size, valign)
        im.save(dst)
        anchor_report(dst.name, im)
    torch_sheet().save(WORLD / "torch.png")
    print("torch.png: 576x144 (8 frames)")
    orange, blue = butterfly_sheets()
    orange.save(LAYOUT / "butterflies.png")
    blue.save(LAYOUT / "butterflies_blue.png")
    print("butterflies.png / butterflies_blue.png: 480x56 (6 frames each)")


if __name__ == "__main__":
    main()
