"""Bas-relief: flat shapes become heights in stone, and one low light from the left does the drawing."""

import functools
import math

import numpy as np
from PIL import Image

from .canvas import rgb

K = 3  # carved this much larger than printed


def soft(a, radius):
    """Gaussian blur of a float array, edges repeated."""
    n = min(int(radius * 3) + 1, 60)
    kernel = np.exp(-.5 * (np.arange(-n, n + 1) / radius) ** 2)
    kernel /= kernel.sum()
    for axis in (0, 1):
        size = a.shape[axis] + 2 * n
        pad = np.pad(a, [(n, n) if k == axis else (0, 0) for k in (0, 1)], "edge")
        spread = np.fft.rfft(kernel, size)
        spread = spread[:, None] if axis == 0 else spread[None]
        a = np.take(np.fft.irfft(np.fft.rfft(pad, axis=axis) * spread, size, axis=axis), range(2 * n, size), axis)
    return a


@functools.lru_cache(maxsize=8)
def stone(w, h, seed=2):
    """Uneven tone and a pitted surface."""
    rng = np.random.default_rng(seed)
    tone = np.zeros((h, w))
    for size, weight in ((44, .5), (15, .3), (5, .14)):
        n = soft(rng.standard_normal((h, w)), size)
        tone += weight * n / n.std()
    pits = soft(rng.standard_normal((h, w)), .8)
    return tone, pits / pits.std()


def carve(height, color, out, alpha=None, azimuth=128, elevation=22, depth=9.0, tone=.07, rough=.035, light=1.7, paint=None):
    """Light a height map (1 = the top of the relief). out = printed size; paint = extra lightness per pixel."""
    h, w = height.shape
    mottle, pits = stone(w, h)
    z = soft(height, 1.1) * .6 + soft(height, 2.6) * .4
    z = z * depth + pits * rough
    gy, gx = np.gradient(z)
    a, e = math.radians(azimuth), math.radians(elevation)
    lx, ly, lz = math.cos(a) * math.cos(e), -math.sin(a) * math.cos(e), math.sin(e)
    facing = np.clip((-gx * lx - gy * ly + lz) / np.sqrt(gx ** 2 + gy ** 2 + 1), 0, 1)
    shadow = np.ones_like(z)
    rise = math.tan(e)
    for k in range(1, 15):  # walk towards the light and look for something taller
        dx, dy = round(math.cos(a) * k), round(-math.sin(a) * k)
        blocked = np.roll(z, (-dy, -dx), (0, 1)) - z - rise * k
        shadow = np.minimum(shadow, 1 - np.clip(blocked * 1.2, 0, 1))
    shadow = soft(shadow, .9)
    hollow = np.clip(1 - .16 * np.clip(soft(z, 7) - z, 0, 5), .45, 1)
    shade = (.20 * hollow + light * facing * shadow * (.55 + .45 * hollow)) * (1 + tone * mottle)
    y, x = np.mgrid[0:1:h * 1j, 0:1:w * 1j]
    shade = shade * (1.28 - .85 * (.45 * x + .55 * y))  # the light falls off
    if paint is not None:
        shade = shade * (1 + paint)
    body = np.clip(rgb(color)[None, None] / 255 * shade[..., None], 0, None)
    body = body / (1 + .22 * body)
    im = Image.fromarray(np.clip(body * 255, 0, 255).astype("uint8"), "RGB")
    cover = Image.fromarray(np.clip((np.ones((h, w)) if alpha is None else alpha) * 255, 0, 255).astype("uint8"), "L")
    im = im.convert("RGBA")
    im.putalpha(cover)
    return im.resize(out, Image.LANCZOS)
