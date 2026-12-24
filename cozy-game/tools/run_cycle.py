"""The run: one drawing of head, body and tail, plus legs and arms posed by numbers.

Every frame shares the same body pixels, so nothing flickers; only the limbs move.
Coordinates are sprite pixels, x forward, y up being negative, (0, 0) = on the ground under the body.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

FRAMES = 8
OUTLINE, ORANGE, SHADE = (22, 8, 24), (242, 98, 48), (186, 58, 50)
BROWN, BROWN_DARK, TEAL = (96, 56, 52), (66, 36, 40), (30, 116, 120)

# near leg through the cycle: ankle position (x from the hip, height above ground), paw angle (degrees down)
ANKLE = [(15, 5, -15), (5, 4, 0), (-6, 4, 5), (-16, 8, 50), (-19, 17, 75), (-8, 18, 50), (6, 16, 10), (16, 11, -20)]
BOB = [0, 2, 0, -3, 0, 2, 0, -3]            # hips and body, down is positive
HIP_Y, THIGH, SHIN = -29, 14, 13
SHOULDER, UPPER, FORE = (-1, -49), 12, 11


def knee_of(hip, ankle):
    """Two-bone joint that bends forward."""
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    d = max(1e-3, min(math.hypot(dx, dy), THIGH + SHIN - 0.01))
    base = math.atan2(dy, dx)
    bend = math.acos((THIGH ** 2 + d ** 2 - SHIN ** 2) / (2 * THIGH * d))
    return (hip[0] + THIGH * math.cos(base - bend), hip[1] + THIGH * math.sin(base - bend))


def limb(size, foot, segments, far):
    """segments: (start, end, width at start, width at end, colour). One outline around all of them."""
    S = 6
    masks = []
    for a, b, wa, wb, colour in segments:
        big = Image.new("L", (size[0] * S, size[1] * S), 0)
        d = ImageDraw.Draw(big)
        for i in range(25):
            k = i / 24
            x, y = foot[0] + a[0] + (b[0] - a[0]) * k, foot[1] + a[1] + (b[1] - a[1]) * k
            r = (wa + (wb - wa) * k) / 2
            d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=255)
        masks.append((np.array(big.resize(size, Image.Resampling.BOX)) > 110, colour))
    full = np.zeros((size[1], size[0]), bool)
    out = np.zeros((size[1], size[0], 4), np.uint8)
    for mask, colour in masks:
        full |= mask
        out[mask] = (*colour, 255)
    # one row of shade along the lower back edge
    under = full & ~np.roll(np.roll(full, -2, axis=0), 2, axis=1)
    fur = under & (out[..., 0] == ORANGE[0]) & (out[..., 1] == ORANGE[1])
    out[fur, :3] = SHADE
    out[under & (out[..., 0] == BROWN[0]) & (out[..., 1] == BROWN[1]), :3] = BROWN_DARK
    if far:
        out[..., :3] = (out[..., :3] * np.array([0.66, 0.58, 0.66])).astype(np.uint8)
    edge = ~full & (np.roll(full, 1, 0) | np.roll(full, -1, 0) | np.roll(full, 1, 1) | np.roll(full, -1, 1))
    out[edge] = (*OUTLINE, 255)
    return Image.fromarray(out)


def leg(size, foot, phase, bob, far):
    x, height, tilt = ANKLE[phase % FRAMES]
    hip = (-3 if far else 2, HIP_Y + bob)
    ankle = (hip[0] + x, -height)
    knee = knee_of(hip, ankle)
    a = math.radians(tilt)
    toe = (ankle[0] + 7 * math.cos(a), ankle[1] + 7 * math.sin(a))
    cuff = (ankle[0] + (knee[0] - ankle[0]) * 0.28, ankle[1] + (knee[1] - ankle[1]) * 0.28)
    return limb(size, foot, [(hip, knee, 11, 7, ORANGE), (knee, ankle, 7, 5, ORANGE),
                             (cuff, ankle, 6, 6, TEAL), (ankle, toe, 7, 5, BROWN)], far)


def arm(size, foot, phase, bob, far):
    swing = -62 * math.cos(2 * math.pi * phase / FRAMES)          # 0 = hanging, + = forward
    shoulder = (SHOULDER[0] + (4 if far else -2), SHOULDER[1] + bob)
    a = math.radians(swing)
    elbow = (shoulder[0] + UPPER * math.sin(a), shoulder[1] + UPPER * math.cos(a))
    b = math.radians(swing + 75)
    hand = (elbow[0] + FORE * math.sin(b), elbow[1] + FORE * math.cos(b))
    wrist = (elbow[0] + (hand[0] - elbow[0]) * 0.45, elbow[1] + (hand[1] - elbow[1]) * 0.45)
    return limb(size, foot, [(shoulder, elbow, 7, 5.5, ORANGE), (elbow, wrist, 5.5, 5, ORANGE),
                             (wrist, hand, 5, 6, BROWN), (hand, hand, 7, 7, BROWN)], far)


def frames(body, size, foot):
    """body: RGBA sprite of head, torso and tail, already standing at its place inside a cell."""
    a = np.array(body)
    y, x = np.mgrid[0:size[1], 0:size[0]]
    tail_part = (x < foot[0] - 8) & (y > foot[1] - 56)
    out = []
    for i in range(FRAMES):
        bob = BOB[i]
        torso, tail = np.zeros_like(a), np.zeros_like(a)
        # lean forward by sliding whole rows: keeps every pixel crisp
        for row in range(size[1]):
            lean = round(max(0, foot[1] - 28 - row) * 0.07)
            torso[row] = np.roll(np.where(tail_part[row][:, None], 0, a[row]), lean, axis=0)
        # the tail trails and waves, more towards its tip
        tail_src = np.where(tail_part[..., None], a, 0)
        for col in range(size[0]):
            far_out = max(0, foot[0] - 8 - col) / 50
            wave = round(math.sin(2 * math.pi * (i / FRAMES) - far_out * 2.2) * 3 * far_out - 6 * far_out)
            tail[:, col] = np.roll(tail_src[:, col], wave + bob, axis=0)
        torso = np.roll(torso, bob, axis=0)
        cell = Image.new("RGBA", size, (0, 0, 0, 0))
        for layer in (arm(size, foot, i + 4, bob, True), leg(size, foot, i + 4, bob, True),
                      Image.fromarray(tail), leg(size, foot, i, bob, False),
                      Image.fromarray(torso), arm(size, foot, i, bob, False)):
            cell.alpha_composite(layer)
        out.append(cell)
    return out
