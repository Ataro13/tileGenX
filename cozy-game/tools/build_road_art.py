#!/usr/bin/env python3
"""Turns the AI road-art candidates into game sprites and road prefabs.

    python3 tools/build_road_art.py

Sources (generated, kept for approval history):
    source/ai_tilesets/road_art/strip_raw.png   seamless terrain band
    source/ai_tilesets/road_art/slope_raw.png   grassy slope wedge
    source/ai_tilesets/road_art/cap_raw.png     cliff-end chunk

Outputs (the road is built from these sprites, Dead Forest style, no tiles):
    levels/level1/prefabs/road/strip_a|b|c.png  256x64 seamless flat segments
    levels/level1/prefabs/road/slope_down.png   256 wide wedge (+ flipped up)
    levels/level1/prefabs/road/cap_l.png        64 tall end chunk (+ flipped r)
    levels/level1/prefabs/road_flat_*.tscn, road_slope_*.tscn, road_cap_*.tscn
        StaticBody2D prefabs: sprite + collision rectangles (slopes stepped,
        like the bridge), so the hero walks on them through the usual islets.
    levels/level1/tiles/water.png + water.tres  the pond keeps its animated
        water tiles (the sink mechanic reads them), everything else tile-free.

build() returns the surface-line constants the painter needs.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "source" / "ai_tilesets" / "road_art"
TEX = ROOT / "levels" / "level1" / "prefabs" / "road"
PREFABS = ROOT / "levels" / "level1" / "prefabs"
TILES = ROOT / "levels" / "level1" / "tiles"


def _ramp(*hexes):
    return np.array([tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in hexes], float)


# palette ramps sampled from the level background (same as build_ai_textures.py)
GRASS_RAMP = _ramp("0a4423", "12702f", "24963f", "4cb84f", "8ad45f", "dcf2a8")
EARTH_RAMP = _ramp("3a2a48", "5c4262", "7d5a74", "a37f8c", "c8a894", "ecd2b8")


def grade_arr(a, ramp, amount, sat=1.22):
    """Cartoon grade: saturation/contrast boost, then blend toward the ramp by luminance."""
    a = a.astype(float)
    lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) / 255.0
    stops = np.linspace(0, 1, len(ramp))
    mapped = np.stack([np.interp(lum, stops, ramp[:, c]) for c in range(3)], axis=-1)
    gray = lum[..., None] * 255.0
    boosted = (gray + (a - gray) * sat - 128.0) * 1.10 + 128.0
    return (1 - amount) * boosted + amount * mapped


def grade_road(a):
    """Unify the three candidates: mint grass graded to the grass ramp,
    everything else (violet-brown earth, flowers) to the earth ramp."""
    grass = (a[..., 1] > a[..., 0]) & (a[..., 1] >= a[..., 2] - 6)
    g = grade_arr(a, GRASS_RAMP, 0.45, sat=1.3)
    e = grade_arr(a, EARTH_RAMP, 0.45, sat=1.35)
    return np.where(grass[..., None], g, e)


def make_tileable(a, bx=12):
    """Blend the left edge toward the wrapped right edge so the strip repeats."""
    h, w = a.shape[:2]
    out = a.copy()
    src = a.copy()
    for i in range(min(bx, w)):
        t = 0.5 * (bx - i) / bx
        out[:, i] = (1 - t) * src[:, i] + t * src[:, w - 1 - i]
    return out


def quantize(rgb, colours=96):
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    return np.asarray(im.quantize(colors=colours, method=Image.MEDIANCUT).convert("RGB")).astype(float)


def corner_colour(a):
    patches = [a[:6, :6], a[:6, -6:], a[-6:, :6], a[-6:, -6:]]
    return np.median(np.concatenate([p.reshape(-1, p.shape[-1]) for p in patches]), axis=0)


def alpha_from_bg(a):
    """Alpha for a solid-background picture: colour distance from the corner
    colour, scaled so every earth/grass tone is fully opaque, then the edge
    eroded by one pixel to kill the anti-aliased fringe."""
    bg = corner_colour(a)
    dist = np.sqrt(((a - bg) ** 2).sum(axis=-1) / 3.0)
    alpha = np.clip((dist - 10.0) / 14.0, 0, 1) * 255.0
    im = Image.fromarray(alpha.astype(np.uint8)).filter(ImageFilter.MinFilter(3))
    alpha = np.asarray(im).astype(float)
    alpha = np.where(dist > 34, 255.0, alpha)
    return np.where(alpha < 60, 0.0, np.where(alpha > 205, 255.0, alpha))


def bbox_of(alpha, threshold=110):
    ys, xs = np.where(alpha > threshold)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def to_pil(rgb):
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


def build_strip():
    a = np.asarray(Image.open(SRC / "strip_raw.png").convert("RGB")).astype(float)
    bg = corner_colour(a)
    dist = np.sqrt(((a - bg) ** 2).sum(axis=-1) / 3.0)
    rows = np.where((dist > 25).mean(axis=1) > 0.4)[0]
    a = a[rows.min():rows.max() + 1]
    a = grade_road(a)
    im = to_pil(a)
    scale = 64.0 / im.height
    im = im.resize((round(im.width * scale), 64), Image.LANCZOS)
    arr = quantize(np.asarray(im).astype(float))
    x0 = max(0, (arr.shape[1] - 128) // 2)
    base = arr[:, x0:x0 + 128]
    # the walking surface: first row that is mostly grass
    grass = (base[..., 1] > base[..., 0]) & (base[..., 1] >= base[..., 2] - 6)
    surf = int(np.where(grass.mean(axis=1) > 0.25)[0][0]) + 2
    TEX.mkdir(parents=True, exist_ok=True)
    for name, roll in (("strip_a", 0), ("strip_b", 43), ("strip_c", 86)):
        v = make_tileable(np.roll(base, roll, axis=1), bx=12)
        to_pil(v[:, :, :3]).save(TEX / f"{name}.png")
    return {"strip_w": 128, "strip_h": 64, "strip_surf": surf}


def build_piece(raw_name, out_name, target_w=None, target_h=None, crop_frac=1.0):
    a = np.asarray(Image.open(SRC / raw_name).convert("RGB")).astype(float)
    alpha = alpha_from_bg(a)
    x0, y0, x1, y1 = bbox_of(alpha)
    if crop_frac < 1.0:
        x1 = x0 + int((x1 - x0) * crop_frac)
    rgb = grade_road(a[y0:y1, x0:x1])
    al = alpha[y0:y1, x0:x1]
    solid = al > 128
    fill = np.median(rgb[solid], axis=0) if solid.any() else np.array([110.0, 80.0, 110.0])
    rgb = np.where(solid[..., None], rgb, fill)   # no colour bleed at the edges when resizing
    rgba = np.dstack([rgb, al])
    im = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA")
    if target_w:
        im = im.resize((target_w, round(im.height * target_w / im.width)), Image.LANCZOS)
    elif target_h:
        im = im.resize((round(im.width * target_h / im.height), target_h), Image.LANCZOS)
    arr = np.asarray(im).astype(float)
    masked = arr[:, :, :3].copy()
    rgb_q = quantize(masked)                     # background already one flat fill colour
    out = np.dstack([rgb_q, arr[:, :, 3]])
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA").save(TEX / out_name)
    return out


def surface_line(alpha):
    """First opaque row per column -> (left y, right y) medians."""
    ys = []
    for x in range(alpha.shape[1]):
        col = np.where(alpha[:, x] > 128)[0]
        ys.append(col.min() if len(col) else alpha.shape[0] - 1)
    ys = np.array(ys, float)
    return float(np.median(ys[:8])), float(np.median(ys[-8:]))


def write_prefab(file_name, root_name, tex_file, shapes):
    """shapes: [(centre_x, centre_y, width, height), ...] collision rectangles."""
    lines = [f'[gd_scene load_steps={2 + len(shapes)} format=3]', "",
             f'[ext_resource type="Texture2D" path="res://levels/level1/prefabs/road/{tex_file}" id="1_tex"]', ""]
    for i, (cx, cy, w, h) in enumerate(shapes):
        lines += [f'[sub_resource type="RectangleShape2D" id="RectangleShape2D_{i}"]', f"size = Vector2({w}.0, {h}.0)", ""]
    lines += [f'[node name="{root_name}" type="StaticBody2D"]', "",
              '[node name="Картинка" type="Sprite2D" parent="."]',
              'texture = ExtResource("1_tex")', "centered = false", ""]
    for i, (cx, cy, w, h) in enumerate(shapes):
        lines += [f'[node name="Коллизия{i + 1}" type="CollisionShape2D" parent="."]',
                  f"position = Vector2({cx}, {cy})", f'shape = SubResource("RectangleShape2D_{i}")', ""]
    (PREFABS / file_name).write_text("\n".join(lines), encoding="utf-8")


def build_prefabs(cfg):
    surf = cfg["strip_surf"]
    for key in ("a", "b", "c"):
        write_prefab(f"road_flat_{key}.tscn", f"RoadFlat{key.upper()}", f"strip_{key}.png",
                     [(64, surf + 6, 128, 12)])
    y0, y1, w = cfg["slope_y0"], cfg["slope_y1"], cfg["slope_w"]
    for down in (True, False):
        shapes = []
        for i in range(8):
            xc = i * 32 + 16
            t = (xc + 0.5) / w
            top = (y1 + (y0 - y1) * t) if down else (y0 + (y1 - y0) * t)
            shapes.append((xc, round(top) + 6, 32, 12))
        write_prefab(f"road_slope_{'down' if down else 'up'}.tscn",
                     "RoadSlopeDown" if down else "RoadSlopeUp",
                     f"slope_{'down' if down else 'up'}.png", shapes)
    cap_w, cap_surf = cfg["cap_w"], cfg["cap_surf"]
    write_prefab("road_cap_l.tscn", "RoadCapL", "cap_l.png", [(cap_w // 2, cap_surf + 6, cap_w, 12)])
    write_prefab("road_cap_r.tscn", "RoadCapR", "cap_r.png", [(cap_w // 2, cap_surf + 6, cap_w, 12)])


def build_water():
    src = TILES / "road" / "water.png"
    if src.exists():
        (TILES / "water.png").write_bytes(src.read_bytes())
    lines = ['[gd_resource type="TileSet" load_steps=3 format=3]', "",
             '[ext_resource type="Texture2D" path="res://levels/level1/tiles/water.png" id="water"]', "",
             '[sub_resource type="TileSetAtlasSource" id="water_source"]', 'resource_name = "Вода"',
             'texture = ExtResource("water")', "texture_region_size = Vector2i(32, 32)"]
    for row in (0, 1):
        a, k = f"0:{row}", f"0:{row}/0"
        lines += [f"{a}/animation_speed = 7.0", f"{a}/animation_frames_count = 8"]
        lines += [f"{a}/animation_frame_{f}/duration = 1.0" for f in range(8)]
        lines += [f"{k} = 0", f"{k}/terrain_set = 0", f"{k}/terrain = 0"]
        bits = ("right_side", "bottom_side", "left_side") if row == 0 else ("top_side", "right_side", "bottom_side", "left_side")
        lines += [f"{k}/terrains_peering_bit/{b} = 0" for b in bits]
        lines.append(f"{k}/custom_data_0 = 2")
    lines += ["", "[resource]", "tile_size = Vector2i(32, 32)",
              "terrain_set_0/mode = 2", 'terrain_set_0/terrain_0/name = "Вода"',
              'terrain_set_0/terrain_0/color = Color(0.2, 0.7, 0.9, 1)']
    for i, (name, kind) in enumerate((("kind", 2), ("left", 3), ("right", 3), ("slide", 1))):
        lines += [f'custom_data_layer_{i}/name = "{name}"', f"custom_data_layer_{i}/type = {kind}"]
    lines += ["", 'sources/1 = SubResource("water_source")']
    (TILES / "water.tres").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build():
    TEX.mkdir(parents=True, exist_ok=True)
    cfg = build_strip()
    slope = build_piece("slope_raw.png", "slope_down.png", target_w=256)
    Image.fromarray(np.fliplr(np.asarray(Image.open(TEX / "slope_down.png")))).save(TEX / "slope_up.png")
    y0, y1 = surface_line(slope[:, :, 3])
    cfg.update({"slope_w": slope.shape[1], "slope_h": slope.shape[0],
                "slope_y0": y0, "slope_y1": y1, "slope_drop": y1 - y0})
    cap = build_piece("cap_raw.png", "cap_l.png", target_h=64, crop_frac=0.62)
    Image.fromarray(np.fliplr(np.asarray(Image.open(TEX / "cap_l.png")))).save(TEX / "cap_r.png")
    occ = (cap[:, :, 3] > 128).mean(axis=1)
    cap_surf = int(np.where(occ > 0.5)[0][0]) + 1
    cfg.update({"cap_w": cap.shape[1], "cap_h": cap.shape[0], "cap_surf": cap_surf})
    build_prefabs(cfg)
    build_water()
    print("road art built:", cfg)
    return cfg


if __name__ == "__main__":
    build()
