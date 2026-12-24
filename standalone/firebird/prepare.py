"""art/*.png -> pixel-grid sprites in assets/. Usage: python prepare.py (pillow, numpy)."""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent


def sprite(name, height):
    a = np.asarray(Image.open(ROOT / 'art' / f'{name}.png').convert('RGB'), dtype=np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    key = np.median(np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3)]), 0)
    alpha = (np.linalg.norm(a - key, axis=2) > 110) & ~((np.minimum(r, b) - g > 90) & (np.minimum(r, b) > 140))
    ys, xs = np.nonzero(alpha)
    a, alpha = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], alpha[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = alpha.shape
    width = round(w * height / h)
    out = np.zeros((height, width, 4), np.uint8)
    for y in range(height):
        for x in range(width):
            ys_, xs_ = slice(y * h // height, (y + 1) * h // height), slice(x * w // width, (x + 1) * w // width)
            solid = alpha[ys_, xs_]
            if solid.mean() < 0.5:
                continue
            block = a[ys_, xs_][solid]
            median = np.median(block, 0)
            out[y, x, :3] = block[np.argmin(((block - median) ** 2).sum(1))]
            out[y, x, 3] = 255
    rgb = Image.fromarray(out[..., :3]).quantize(40, dither=Image.Dither.NONE).convert('RGB')
    out[..., :3] = np.asarray(rgb)
    out[out[..., 3] == 0] = 0
    Image.fromarray(out).save(ROOT / 'assets' / f'{name}.png', optimize=True)


for name, height in {'izba': 104, 'oak': 136, 'birch': 112}.items():
    sprite(name, height)
sky = Image.open(ROOT / 'art' / 'sky.png').convert('RGB')
sky = sky.resize((round(sky.width * 216 / sky.height), 216), Image.Resampling.BOX)
sky.quantize(64, dither=Image.Dither.NONE).save(ROOT / 'assets' / 'sky.png', optimize=True)
