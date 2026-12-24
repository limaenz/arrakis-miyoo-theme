"""Charging animations: 24 frames that run back into the first.

Frames are 360x360, not 640x480: the device centres them on black and keeps them all in memory,
so a smaller frame costs 12 MB instead of 28 MB.
"""

import json
import math
import os

import numpy as np

from .canvas import to_image
from .plates import plate

FRAMES, SIZE, DELAY = 24, 360, 80


def worm(edition):
    """Shai-Hulud from the front, rendered in art/: the throat glows and the baleen turns by one step per loop."""
    return lambda k: plate(edition["plates"], f"charging{k:02d}")


def eclipse(edition):
    """The black sun of Giedi Prime. Only whole turns of the phase are used, so the loop closes."""
    y, x = np.mgrid[0:SIZE, 0:SIZE] - SIZE / 2 + .5
    q, a = np.hypot(x, y) / 74, np.arctan2(y, x)
    out = np.clip(q - 1, 0, None)
    rim = np.clip(1.02 * SIZE / 2 / 74 - q, 0, 1) ** 1.5

    def frame(k):
        t = 2 * math.pi * k / FRAMES
        fine = .16 * np.sin(23 * a + t) * np.sin(9 * a - t) + .10 * np.sin(41 * a - 2 * t)
        reach = .40 * (1 + .30 * np.sin(5 * a + t) * np.sin(3 * a) + .26 * np.sin(7 * a - t + 2) + fine)
        light = 1.0 * np.exp(-out / .055) + .62 * np.exp(-out / np.maximum(reach, .05)) * (1 + .12 * math.sin(t)) + .10 * np.exp(-out / 1.3)
        light = light / (1 + .25 * light) * np.clip((q - 1) * 74 + .5, 0, 1) * rim
        return np.repeat((255 * np.clip(light, 0, 1) ** .8)[..., None], 3, 2)
    return frame


STYLES = {"worm": worm, "eclipse": eclipse}


def frames(edition):
    y, x = np.mgrid[0:SIZE, 0:SIZE] - SIZE / 2 + .5
    edge = np.clip(SIZE / 2 - 2 - np.hypot(x, y), 0, 1)[..., None]
    draw = STYLES[edition["charging"]](edition)
    for k in range(FRAMES):
        yield to_image(draw(k) * edge)


def build(edition, root):
    folder = os.path.join(root, "skin", "extra")
    os.makedirs(folder, exist_ok=True)
    for k, frame in enumerate(frames(edition)):
        frame.save(os.path.join(folder, f"chargingState{k}.png"), optimize=True)
    with open(os.path.join(folder, "chargingState.json"), "w") as f:
        json.dump({"frame_delay": DELAY}, f)
