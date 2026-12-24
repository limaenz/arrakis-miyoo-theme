"""The photographs. art/ renders and develops them; this module only opens, crops and prints them."""

import functools
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .canvas import S, blank, rgb, rgba, to_image

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plates")
LOOKS = sorted(d for d in os.listdir(HERE) if os.path.isdir(os.path.join(HERE, d)))
LUMA = np.array([.2126, .7152, .0722])


@functools.lru_cache(maxsize=64)
def plate(look, name):
    """A float RGB array, 0..255. Do not write to it."""
    with Image.open(os.path.join(HERE, look, name + ".webp")) as im:
        return np.asarray(im.convert("RGB")).astype(float)


def crop(array, w, h, zoom=1.0, x=.5, y=.5):
    """The largest part with the shape w:h, reduced to that size. zoom goes closer; x and y choose the centre."""
    H, W = array.shape[:2]
    k = min(W / w, H / h) / zoom
    cw, ch = w * k, h * k
    left, top = np.clip(x * W - cw / 2, 0, W - cw), np.clip(y * H - ch / 2, 0, H - ch)
    im = Image.fromarray(np.clip(array, 0, 255).astype("uint8"))
    return np.asarray(im.resize((w, h), Image.LANCZOS, (left, top, left + cw, top + ch))).astype(float)


def dim(array, level, color=1.0):
    """Less light and, below color=1, less colour."""
    grey = (array @ LUMA)[..., None]
    return (grey + (array - grey) * color) * level


def background(edition):
    """The page behind every list: the landscape at dusk, held down so that text always reads."""
    im = dim(plate(edition["plates"], "background"), 1, 1.35)
    im = np.clip(im, 0, None)
    light = im @ LUMA
    return im * (edition.get("background_level", 80) / np.percentile(light[60:420], 99.7))


def wordmark(text, height, color, font_path, spacing=.62):
    """Widely spaced capitals; height is that of the letters."""
    size = height * S
    font = ImageFont.truetype(font_path, size)
    font = ImageFont.truetype(font_path, round(size * size / -font.getbbox("H", anchor="ls")[1]))
    x, places = 0, []
    for ch in text:
        places.append((ch, x))
        x += size * (.5 + spacing) if ch == " " else font.getlength(ch) + size * spacing
    im = blank(round(x - size * spacing), size + 2 * S)
    d = ImageDraw.Draw(im)
    for ch, left in places:
        d.text((left, size + S), ch, font=font, fill=rgba(color), anchor="ls")
    im = im.resize((max(1, im.width // S), im.height // S), Image.LANCZOS)
    rows = np.asarray(im).copy()
    rows[..., :3] = rgb(color)
    return Image.fromarray(rows.astype("uint8"))


def picture(array):
    return to_image(array).convert("RGBA")
