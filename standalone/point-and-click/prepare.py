"""art/*.png (green key) -> assets/. Usage: python prepare.py (needs pillow, numpy)."""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent


def cut(name):
    a = np.asarray(Image.open(ROOT / 'art' / f'{name}.png').convert('RGB'), dtype=np.float32)
    key = np.median(np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3)]), 0)
    dist = np.linalg.norm(a - key, axis=2)
    alpha = np.clip((dist - 80) / 80, 0, 1)
    r, g, b = a[..., 0].copy(), a[..., 1].copy(), a[..., 2].copy()
    spill = np.maximum(r, b)
    a[..., 1] = np.where(g > spill + 20, spill + 20, g)  # remove green fringe
    rgba = np.dstack([a, alpha * 255]).astype(np.uint8)
    ys, xs = np.nonzero(alpha > 0.5)
    return Image.fromarray(rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1])


# all hero frames are scaled so the hat-to-sole height matches
for name, height in {'hero': 520, 'walk1': 510, 'walk2': 520, 'walrus': 520, 'goat': 460}.items():
    img = cut(name)
    img = img.resize((round(img.width * height / img.height), height), Image.Resampling.LANCZOS)
    img.save(ROOT / 'assets' / f'{name}.png', optimize=True)
    print(name, img.size)
Image.open(ROOT / 'art' / 'background.png').convert('RGB').resize((1152, 864), Image.Resampling.LANCZOS).save(
    ROOT / 'assets' / 'background.jpg', quality=88)
# cutscene frames (the office render comes with a white frame, crop it off)
for name, box in {'museum': None, 'office': (34, 24, 1166, 874)}.items():
    frame = Image.open(ROOT / 'art' / f'{name}.png').convert('RGB')
    frame = frame.crop(box) if box else frame
    frame.resize((1152, 864), Image.Resampling.LANCZOS).save(ROOT / 'assets' / f'{name}.jpg', quality=88)
