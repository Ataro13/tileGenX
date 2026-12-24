#!/usr/bin/env python3
"""Copies the approved graphics into /graphics, one file per frame and one GIF per animation.

    python3 cozy-game/tools/export_graphics.py
"""
import shutil
import sys

sys.dont_write_bytecode = True
from PIL import Image

import build_heroes as b
import light_fx

OUT = b.ROOT.parent / "graphics" / "lumi"


def gif(images, times, path):
    """Transparent GIF, enlarged 3x with sharp pixels."""
    big = [i.resize((i.width * 3, i.height * 3), Image.Resampling.NEAREST) for i in images]
    big[0].save(path, save_all=True, append_images=big[1:], duration=times, loop=0, disposal=2)


shutil.rmtree(OUT, ignore_errors=True)
(OUT / "frames").mkdir(parents=True)
(OUT / "animations").mkdir()
sheet = Image.open(b.OUT / "lumi_sheet.png").convert("RGBA")
shutil.copy(b.OUT / "lumi_sheet.png", OUT)
shutil.copy(b.OUT / "light_fx.png", OUT)
cells = {}
for i, (name, _) in enumerate(b.POSES):
    x, y = i % b.COLS * b.CELL[0], i // b.COLS * b.CELL[1]
    cells[name] = sheet.crop((x, y, x + b.CELL[0], y + b.CELL[1]))
    cells[name].save(OUT / "frames" / f"{name}.png")
for anim, (steps, _) in b.ANIMS.items():
    if anim != "skill":
        gif([cells[p] for p, _ in steps], [int(s * 1000) for _, s in steps], OUT / "animations" / f"{anim}.gif")
# the skill: the pose with the light playing over it
fx, frames = light_fx.sheet(), []
for i in range(light_fx.COUNT):
    stage = Image.new("RGBA", (b.CELL[0], 170), (0, 0, 0, 0))
    stage.alpha_composite(cells["skill"], (0, 40))
    stage.alpha_composite(fx.crop((i * 128, 0, i * 128 + 128, 128)), (b.FOOT[0] + b.GLOW[0] - 64, b.FOOT[1] + 40 + b.GLOW[1] - 64))
    frames.append(stage)
gif(frames, [90] * len(frames), OUT / "animations" / "skill.gif")

# level backgrounds: the layers and a whole view
LEVEL = b.ROOT.parent / "graphics" / "level1"
shutil.rmtree(LEVEL, ignore_errors=True)
shutil.copytree(b.ROOT / "levels" / "level1", LEVEL, ignore=shutil.ignore_patterns("*.gd*", "*.tscn", "*.json", "*.import"))
shutil.copy(b.ROOT / "preview" / "level1.png", LEVEL / "view.png")

# cutscene and interface
for name, folder in [("intro", b.ROOT / "levels" / "intro"), ("ui", b.ROOT / "ui")]:
    shutil.rmtree(b.ROOT.parent / "graphics" / name, ignore_errors=True)
    (b.ROOT.parent / "graphics" / name).mkdir(parents=True)
    for png in folder.glob("*.png"):
        shutil.copy(png, b.ROOT.parent / "graphics" / name)
