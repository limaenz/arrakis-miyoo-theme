"""Drawing primitives. Shapes are drawn 4x larger and reduced, which gives smooth edges."""

import math

import numpy as np
from PIL import Image, ImageDraw

S = 4  # supersampling factor

# 4x4 Bayer matrix: ordered dithering hides gradient bands and, unlike noise, still compresses well.
_BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


def rgb(color):
    """'#RRGGBB' to a float array."""
    return np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], float)


def rgba(color, alpha=255):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5)) + (int(alpha),)


def mix(a, b, t):
    """Blend two '#RRGGBB' colours: t=0 gives a, t=1 gives b."""
    return "#%02X%02X%02X" % tuple(int(round(v)) for v in rgb(a) * (1 - t) + rgb(b) * t)


def blank(w, h, color=None):
    return Image.new("RGBA", (w, h), rgba(color) if color else (0, 0, 0, 0))


def to_image(array):
    """Float RGB array (0..255) to an image, with ordered dithering."""
    h, w = array.shape[:2]
    threshold = np.tile(_BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    return Image.fromarray(np.clip(np.floor(array + threshold), 0, 255).astype("uint8"), "RGB")


def gradient(w, h, start, end, horizontal=False):
    t = np.linspace(0, 1, w if horizontal else h)[:, None]
    line = rgb(start) * (1 - t) + rgb(end) * t
    grid = np.broadcast_to(line[None] if horizontal else line[:, None], (h, w, 3))
    return to_image(grid).convert("RGBA")


def mask(w, h, points):
    """Antialiased coverage of a polygon."""
    im = Image.new("L", (w * S, h * S))
    ImageDraw.Draw(im).polygon([(x * S, y * S) for x, y in points], fill=255)
    return im.resize((w, h), Image.LANCZOS)


def shape(w, h, points, fill=None, outline=None, width=2):
    """Polygon filled with a colour or an image, with an optional outline kept inside the shape."""
    out = blank(w, h)
    if outline:
        layer = blank(w, h, outline)
        layer.putalpha(mask(w, h, points))
        out.alpha_composite(layer)
        points = inset(points, width)
    if fill is not None:
        layer = fill.copy() if isinstance(fill, Image.Image) else blank(w, h, fill)
        layer.putalpha(mask(w, h, points))
        out.alpha_composite(layer)
    elif outline:
        hole = Image.new("L", (w, h))
        hole.paste(out.getchannel("A"))
        inner = np.asarray(mask(w, h, points)).astype(int)
        out.putalpha(Image.fromarray(np.clip(np.asarray(hole).astype(int) - inner, 0, 255).astype("uint8")))
    return out


def inset(points, distance):
    """Move every edge of a convex, clockwise polygon inwards."""
    lines = []
    for i, (x0, y0) in enumerate(points):
        x1, y1 = points[(i + 1) % len(points)]
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy)
        lines.append((x0 - dy / n * distance, y0 + dx / n * distance, dx, dy))
    out = []
    for i, (x, y, dx, dy) in enumerate(lines):
        px, py, pdx, pdy = lines[i - 1]
        t = ((x - px) * dy - (y - py) * dx) / (pdx * dy - pdy * dx)
        out.append((px + t * pdx, py + t * pdy))
    return out


def paste(im, art, cx, cy):
    """Composite art centred on (cx, cy)."""
    im.alpha_composite(art, (round(cx - art.width / 2), round(cy - art.height / 2)))
    return im


def rounded(w, h, box, r, fill=None, outline=None, width=2):
    """Rounded rectangle, antialiased."""
    im = Image.new("RGBA", (w * S, h * S), rgba(fill or outline)[:3] + (0,))
    ImageDraw.Draw(im).rounded_rectangle([v * S - (i > 1) for i, v in enumerate(box)], r * S, fill=rgba(fill) if fill else None,
                                         outline=rgba(outline) if outline else None, width=round(width * S))
    return im.resize((w, h), Image.LANCZOS)


class Pen:
    """Draws one glyph on a unit square: coordinates run from 0 to 1. Lines are thinned to LINE of their nominal width."""

    LINE = .74

    def __init__(self, size, color):
        self.t, self.color = size * S, rgba(color)
        self.im = Image.new("RGBA", (self.t, self.t), self.color[:3] + (0,))
        self.d = ImageDraw.Draw(self.im)

    def _box(self, x, y, r):
        return [v * self.t for v in (x - r, y - r, x + r, y + r)]

    def line(self, *points, w=.08):
        points = [(x * self.t, y * self.t) for x, y in points]
        self.d.line(points, fill=self.color, width=round(w * self.LINE * self.t), joint="curve")
        r = w * self.LINE * self.t / 2
        for x, y in points:
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=self.color)

    def circle(self, x, y, r, w=None):
        self.d.ellipse(self._box(x, y, r), fill=None if w else self.color, outline=self.color, width=round((w or 0) * self.LINE * self.t))

    def arc(self, x, y, r, start, end, w=.08):
        self.d.arc(self._box(x, y, r), start, end, fill=self.color, width=round(w * self.LINE * self.t))

    def rect(self, x0, y0, x1, y1, r=.05, w=None):
        self.d.rounded_rectangle([v * self.t for v in (x0, y0, x1, y1)], r * self.t, fill=None if w else self.color,
                                 outline=self.color, width=round((w or 0) * self.LINE * self.t))

    def poly(self, *points):
        self.d.polygon([(x * self.t, y * self.t) for x, y in points], fill=self.color)

    def cut(self, x, y, r):
        """Erase a disc."""
        self.d.ellipse(self._box(x, y, r), fill=self.color[:3] + (0,))

    def erase(self, *points):
        self.d.polygon([(x * self.t, y * self.t) for x, y in points], fill=self.color[:3] + (0,))


def draw_glyph(fn, size, color):
    pen = Pen(size, color)
    fn(pen)
    return pen.im.resize((size, size), Image.LANCZOS)
