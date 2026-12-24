"""Landscapes: dunes, moons, sandworms and brutalist blocks, computed with numpy."""

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .canvas import S, blank, mix, paste, rgb, rgba, to_image
from . import glyphs

# One dune: (crest x, crest height, reach to the left, reach to the right), as fractions of the picture.
FAR = [(.12, .05, .4, .3), (.55, .07, .35, .4), (.93, .06, .3, .3)]
MIDDLE = [(.3, .13, .45, .35), (.85, .1, .4, .3)]
NEAR = [(.02, .08, .3, .4), (.66, .15, .6, .5)]
LAYERS = [(FAR, .7, .55), (MIDDLE, .8, .25), (NEAR, .93, 0)]  # dunes, base line, haze


def smooth(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0, 1)
    return t * t * (3 - 2 * t)


def sky(w, h, c, horizon):
    y = np.linspace(0, 1, h)[:, None, None]
    t = np.clip(y / horizon, 0, 1) ** 2.2
    return np.broadcast_to(rgb(c["sky_top"]) * (1 - t) + rgb(c["sky_low"]) * t, (h, w, 3)).copy()


def disc(img, cx, cy, r, color, halo=0.0, strength=.35):
    """A filled circle with an optional soft halo."""
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    d = np.hypot(x - cx, y - cy)
    if halo:
        glow = strength * np.exp(-np.clip(d - r, 0, None) / halo)[..., None]
        img[:] = img * (1 - glow) + rgb(color) * glow
    cover = np.clip(r - d + .5, 0, 1)[..., None]
    img[:] = img * (1 - cover) + rgb(color) * cover


def dunes(img, c, layers=LAYERS, scale=1.0):
    """Sharp-crested dunes: a lit side, a shadow side and a curved line between them."""
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(float)
    for ridges, base, haze in layers:
        heights, borders = [], []
        for cx, tall, left_reach, right_reach in ridges:
            u = (x[0] / w - cx) / np.where(x[0] / w < cx, left_reach, right_reach)
            heights.append(base * h - tall * scale * h * np.clip(1 - np.abs(u), 0, 1) ** 1.45)
            top = (base - tall * scale) * h
            down = np.clip(y - top, 0, None)
            borders.append(cx * w + .55 * down + .045 * w * np.sin(down / (h * .055)) * np.clip(down / (h * .1), 0, 1))
        heights, borders = np.array(heights), np.array(borders)
        ridge = heights.min(0)
        # Where two dunes meet, the right one runs in front of the left one along a diagonal.
        reach = np.clip(x + .9 * np.clip(y - ridge, 0, None), 0, w - 1).astype(int)
        owner = np.argmin(heights, 0)[reach]
        border = np.take_along_axis(borders, owner[None], 0)[0]
        depth = np.clip((y - ridge) / (h * .3), 0, 1)
        lit = smooth(-1.5, 1.5, border - x)
        ripple = 1 + .05 * np.sin((y * .9 + x * .06) * 480 / h + 5 * np.sin(x * 480 / h / 47)) * (1 - depth)
        light = rgb(mix(c["sand_lit"], c["sky_low"], haze))
        dark = rgb(mix(c["sand_dark"], c["sky_low"], haze * .8))
        light = light * (1 - .55 * depth[..., None]) * ripple[..., None] + dark * .55 * depth[..., None]
        shade = dark * (1 - .35 * depth[..., None])
        color = light * lit[..., None] + shade * (1 - lit[..., None])
        cover = np.clip(y - ridge + .5, 0, 1)[..., None]
        img[:] = img * (1 - cover) + color * cover


def blocks(img, c):
    """Giedi Prime: monoliths instead of dunes."""
    h, w = img.shape[:2]
    layers = [([(.03, .11, .3), (.2, .07, .42), (.33, .1, .24), (.62, .12, .34), (.8, .06, .46), (.9, .1, .28)], .45),
              ([(-.02, .13, .18), (.13, .1, .26), (.42, .16, .15), (.7, .13, .22), (.86, .16, .13)], 0)]
    for towers, haze in layers:
        light, dark = mix(c["sand_lit"], c["sky_low"], haze), mix(c["sand_dark"], c["sky_low"], haze)
        for x0, wide, tall in towers:
            a, b, top = int(x0 * w), int((x0 + wide) * w), int((1 - tall) * h)
            split = a + int((b - a) * .3)
            fade = np.linspace(1, .45, h - top)[:, None, None]
            img[top:, max(a, 0):max(split, 0)] = rgb(light) * fade
            img[top:, max(split, 0):b] = rgb(dark) * fade
            for slot in range(top + int(h * .03), h, int(h * .055)):  # window slits
                img[slot:slot + 4, max(split, 0) + int(w * .015):b - int(w * .015)] *= .6


def stars(img, n=130, seed=10191):
    rng = np.random.default_rng(seed)
    h, w = img.shape[:2]
    for x, y, v in zip(rng.integers(0, w, n), (rng.random(n) ** 1.5 * h * .6).astype(int), rng.random(n)):
        img[y:y + 2, x:x + 2] += 60 + 130 * v ** 3


def corona(w, h, cx, cy, r, c, phase=0.0, power=1.0):
    """Light around a black sun. Repeats exactly when phase goes from 0 to 2*pi."""
    y, x = np.mgrid[0:h, 0:w]
    d, a = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
    reach = r * (.42 + .10 * np.sin(5 * a + phase) + .08 * np.sin(8 * a - 2 * phase) + .05 * np.sin(13 * a + 3 * phase))
    light = np.exp(-np.clip(d - r, 0, None) / np.maximum(reach, 1)) * power
    light = np.clip(light + .9 * np.exp(-((d - r) / (r * .05)) ** 2), 0, 1)
    light *= np.clip(d - r + .5, 0, 1)
    return light[..., None] * rgb(c["sun"])


# ------------------------------------------------------------------- worm
def worm(w, h, cx, cy, r, start, end, thick, c, tail=.55):
    """A sandworm whose body follows a circle, from angle start (tail) to end (mouth), in degrees."""
    im = Image.new("RGBA", (w * 3, h * 3), rgba(c["sand_dark"])[:3] + (0,))
    d = ImageDraw.Draw(im)
    light, dark, line = c["sand_lit"], c["sand_dark"], c["ink"]
    n = max(6, int(abs(end - start) / 4.5))
    m = thick / 2

    def at(t, radius):
        a = math.radians(start + (end - start) * t)
        return ((cx + radius * math.cos(a)) * 3, (cy + radius * math.sin(a)) * 3)

    def half(t):
        return m * (tail + (1 - tail) * min(1, t * 1.6)) * (1 + .22 * max(0, (t - .86) / .14) ** 2)

    for i in range(n):  # overlapping ring segments, lit from above
        a, b = i / n, min(1, (i + 1.1) / n)
        for inner, outer, color in ((-1, 1, dark), (-.2, 1, mix(dark, light, .5)), (.4, .92, light)):
            d.polygon([at(a, r + half(a) * inner), at(a, r + half(a) * outer), at(b, r + half(b) * outer * 1.05), at(b, r + half(b) * inner * 1.05)],
                      fill=rgba(color))
        d.line([at(a, r - half(a)), at(a, r + half(a))], fill=rgba(line, 170), width=4)

    # the open mouth: a foreshortened ring of teeth around a dark throat
    heading = math.radians(end)
    x, y = at(1, r)

    def rim(size, depth):
        out = []
        for k in range(48):
            u, v = size * m * 3 * math.cos(math.tau * k / 48), size * m * 3 * depth * math.sin(math.tau * k / 48)
            out.append((x + u * math.cos(heading) - v * math.sin(heading), y + u * math.sin(heading) + v * math.cos(heading)))
        return out
    outer, inner = rim(1.3, .55), rim(.55, .5)
    d.polygon(outer, fill=rgba(light))
    d.polygon(rim(1.12, .5), fill=rgba(line))
    for k in range(0, 48, 4):
        d.polygon([outer[k - 1], outer[(k + 1) % 48], inner[k]], fill=rgba(mix(light, "#FFFFFF", .25)))
    return im.resize((w, h), Image.LANCZOS)


# ------------------------------------------------------------------ scenes
def landscape(edition, w=640, h=480, level=1.0, layers=LAYERS):
    """The edition's place. level below 1 fades it towards the background colour, to keep text readable."""
    out_w, out_h = w, h
    w, h = w * 2, h * 2  # computed at twice the size, then averaged, for smooth crests
    c, scene = edition["colors"], edition["scene"]
    img = sky(w, h, c, .72)
    if scene == "desert":
        disc(img, .7 * w, .47 * h, .145 * w, c["sun"], halo=.13 * w)
        dunes(img, c, layers)
    elif scene == "night":
        stars(img)
        for cx, cy, r, mark in ((.8, .38, .08, glyphs.mouse), (.93, .25, .035, None)):
            disc(img, cx * w, cy * h, r * w, c["sun"], halo=.05 * w, strength=.22)
            if mark:
                img[:] = stamp(img, mark, cx * w, cy * h, int(r * w * 1.15), mix(c["sun"], c["sky_low"], .35))
        dunes(img, c, layers)
    elif scene == "industrial":
        cx, cy, r = .5 * w, .45 * h, .13 * w
        img += corona(w, h, cx, cy, r, c, power=.7)
        disc(img, cx, cy, r, c["ink"])
        blocks(img, c)
    else:
        raise ValueError(f"unknown scene: {scene}")
    img = np.clip(img, 0, 255).reshape(out_h, 2, out_w, 2, 3).mean((1, 3))
    base = rgb(c["background"])
    return base + (img - base) * level


def stamp(img, glyph, cx, cy, size, color):
    from .canvas import draw_glyph
    layer = to_image(np.clip(img, 0, 255)).convert("RGBA")
    return np.asarray(paste(layer, draw_glyph(glyph, size, color), cx, cy).convert("RGB")).astype(float)


def background(edition):
    """The menu background: the landscape, dimmed, darker where the lists are read."""
    level = edition.get("background_level", {"desert": .24, "night": .28, "industrial": .3}[edition["scene"]])
    im = to_image(landscape(edition, level=level)).convert("RGBA")
    return figures(im, edition, .8).convert("RGB")


# ---------------------------------------------------------------- wordmark
def wordmark(text, height, color, accent, font_path, spacing=.42):
    """Lettering with A drawn as a bare peak, like a dune."""
    size = height * S
    font = ImageFont.truetype(font_path, round(size * 1.3))
    ascent = -font.getbbox("H", anchor="ls")[1]
    font = ImageFont.truetype(font_path, round(size * 1.3 * size / ascent))
    stroke = size * .17
    x, parts = 0, []
    for ch in text:
        width = size * .98 if ch == "A" else size * .35 if ch == " " else font.getlength(ch)
        parts.append((ch, x, width))
        x += width + size * spacing
    im = blank(math.ceil(x - size * spacing), size)
    d = ImageDraw.Draw(im)
    first = True
    for ch, left, width in parts:
        if ch == "A":
            mid = left + width / 2
            d.polygon([(mid - stroke * .55, 0), (mid + stroke * .55, 0), (left + width, size), (left + width - stroke * 1.12, size),
                       (mid, stroke * 1.35), (left + stroke * 1.12, size), (left, size)], fill=rgba(color))
            if first:
                r = size * .12
                d.ellipse((mid - r, size * .72 - r, mid + r, size * .72 + r), fill=rgba(accent))
                first = False
        elif ch != " ":
            d.text((left, size), ch, font=font, fill=rgba(color), anchor="ls")
    return im.resize((math.ceil(im.width / S), height), Image.LANCZOS)


def splash(edition, font_path):
    """Boot screen."""
    from .canvas import draw_glyph
    c = edition["colors"]
    if edition["scene"] == "industrial":
        im = to_image(landscape(edition, level=.9)).convert("RGBA")
    else:
        im = to_image(landscape(edition, level=.9, layers=LAYERS[:1])).convert("RGBA")
        im.alpha_composite(worm(640, 480, 236, 384, 96, 185, 322, 52, c))
        front = to_image(landscape(edition, level=.9, layers=LAYERS[1:]))
        im.paste(front, mask=ground_mask(LAYERS[1:]))
        im = figures(im, edition)
        for x, y, s in ((524, 132, 52), (588, 172, 30)) if edition["scene"] == "desert" else ():
            paste(im, draw_glyph(glyphs.thopter, s, c["ink"]).rotate(70, expand=True), x, y)
    shadow = blank(640, 480)
    mark = wordmark(edition["wordmark"], 38, c["text"], c["accent"], font_path)
    paste(shadow, wordmark(edition["wordmark"], 38, c["ink"], c["ink"], font_path), 320, 72)
    im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(7)))
    return paste(im, mark, 320, 70)


def portrait(edition, level=1.0):
    """Muad'Dib under his hood, or a Harkonnen under the black sun. Drawn from the books' descriptions, not from any actor."""
    c = edition["colors"]
    k = 3
    if edition["scene"] == "industrial":
        img = sky(640, 480, c, 1.1) * .55 + corona(640, 480, 320, 210, 150, c, .8, .6)
    else:
        img = sky(640, 480, c, 1.1)
        disc(img, 320, 205, 172, c["sun"] if edition["scene"] == "desert" else c["sky_low"], halo=60)
    im = to_image(np.clip(img, 0, 255)).resize((640 * k, 480 * k), Image.BILINEAR).convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")

    def fill(points, color, alpha=255, smooth_line=True):
        points = glyphs.curve(points, 10) if smooth_line else points
        d.polygon([(x * k, y * k) for x, y in points], fill=rgba(color, alpha))

    def stroke(points, color, width, alpha=255):
        d.line([(x * k, y * k) for x, y in glyphs.curve(points, 10, closed=False)], fill=rgba(color, alpha), width=round(width * k), joint="curve")

    ink, dark, lit = c["ink"], mix(c["ink"], c["sand_dark"], .55), c["sand_lit"]
    if edition["scene"] == "industrial":
        fill([(320, 330), (420, 372), (560, 410), (610, 520), (30, 520), (80, 410), (220, 372)], ink)
        fill([(320, 62), (392, 90), (420, 170), (408, 262), (372, 330), (320, 352), (268, 330), (232, 262), (220, 170), (248, 90)], "#D9D9DB")
        fill([(330, 62), (392, 90), (420, 170), (408, 262), (372, 330), (324, 352), (352, 300), (366, 220), (360, 130)], "#77777B")
        for s in (-1, 1):
            fill([(320 + s * 22, 212), (320 + s * 44, 196), (320 + s * 70, 204), (320 + s * 62, 226), (320 + s * 38, 230)], ink)
        stroke([(318, 214), (312, 258), (322, 266)], "#77777B", 3)
        stroke([(292, 304), (320, 300), (350, 304)], ink, 3)
        fill([(232, 330), (320, 366), (408, 330), (446, 520), (194, 520)], ink)
        stroke([(236, 336), (320, 370), (404, 336)], c["border"], 3)
    else:
        fill([(320, 40), (398, 66), (446, 140), (462, 240), (478, 320), (560, 380), (640, 520), (0, 520), (80, 380), (162, 320), (178, 240), (194, 140), (242, 66)], dark)
        fill([(320, 40), (242, 66), (194, 140), (178, 240), (162, 320), (80, 380), (0, 520), (120, 520), (190, 400), (222, 300), (218, 200), (244, 110)], mix(dark, lit, .5))
        for pts in ([(232, 92), (204, 180), (206, 290), (150, 400), (110, 500)], [(404, 90), (440, 190), (446, 300), (506, 400), (540, 500)],
                    [(300, 420), (290, 460), (270, 500)], [(360, 424), (378, 460), (400, 500)]):
            stroke(pts, ink, 3, 150)
        fill([(320, 88), (376, 112), (406, 186), (404, 270), (372, 350), (320, 380), (268, 350), (236, 270), (234, 186), (264, 112)], ink)
        skin = mix(c["sand_lit"], c["ink"], .42)
        fill([(320, 130), (368, 150), (384, 214), (372, 290), (348, 334), (320, 346), (292, 334), (268, 290), (256, 214), (272, 150)], mix(skin, ink, .45))
        fill([(320, 200), (300, 206), (268, 206), (260, 230), (272, 290), (294, 330), (318, 342), (316, 280)], skin)
        fill([(256, 128), (320, 112), (384, 128), (392, 186), (356, 192), (330, 206), (310, 206), (284, 192), (250, 186)], ink)
        fill([(264, 284), (300, 276), (320, 284), (340, 276), (376, 284), (372, 330), (346, 366), (320, 376), (294, 366), (268, 330)], mix(dark, ink, .35))
        for y in (302, 320, 338):  # ribs of the stillsuit's mask
            stroke([(276 + (y - 302) * .4, y), (320, y + 8), (364 - (y - 302) * .4, y)], c["border"], 2.5)
        stroke([(322, 262), (344, 268), (372, 250), (398, 262), (410, 300)], ink, 9)
        stroke([(322, 262), (344, 268), (372, 250), (398, 262), (410, 300)], c["muted"], 5)
        for s in (-1, 1):
            x = 320 + s * 34
            fill([(x - 21, 226), (x - 6, 215), (x + 9, 215), (x + 21, 226), (x + 7, 234), (x - 9, 234)], "#0B2E52")
            fill([(x - 17, 226), (x - 5, 218), (x + 7, 218), (x + 17, 226), (x + 5, 232), (x - 7, 232)], mix("#1F7FD0", c["accent"], .5))
            d.ellipse([v * k for v in (x - 5, 219, x + 5, 231)], fill=rgba("#08233F"))
            d.ellipse([v * k for v in (x - 3, 220, x, 223)], fill=rgba("#FFFFFF"))
    im = im.resize((640, 480), Image.LANCZOS)
    if edition["scene"] != "industrial":  # the light of the spice
        light = blank(640, 480)
        for x in (286, 354):
            ImageDraw.Draw(light).ellipse((x - 26, 214, x + 26, 238), fill=rgba(c["accent"], 120))
        im.alpha_composite(light.filter(ImageFilter.GaussianBlur(12)))
    base = np.asarray(im.convert("RGB")).astype(float)
    return to_image(base * level).convert("RGBA")


def crest_y(layer, x, h=480):
    """Height of a layer's skyline at x (0..1)."""
    ridges, base, _ = layer
    return min(base * h - tall * h * max(0, 1 - abs((x - cx) / (a if x < cx else b))) ** 1.45 for cx, tall, a, b in ridges)


def figures(im, edition, level=1.0):
    """Fremen on the ridges of the near dunes."""
    from .canvas import draw_glyph
    if edition["scene"] == "industrial":
        return im
    tint = mix(edition["colors"]["background"], edition["colors"]["ink"], level)
    for glyph, x, size in ((glyphs.fremen, .662, 74), (glyphs.walker, .77, 40), (glyphs.walker, .83, 36), (glyphs.walker, .885, 33)):
        art = draw_glyph(glyph, size, tint)
        layer = LAYERS[2] if size == 74 else LAYERS[1]
        im.alpha_composite(art, (round(x * 640 - size / 2), round(crest_y(layer, x) - size + 3)))
    return im


def ground_mask(layers, w=640, h=480):
    """Where the given dunes cover the sky."""
    probe = np.zeros((h, w, 3))
    white = dict.fromkeys(("sand_lit", "sand_dark", "sky_low"), "#FFFFFF")
    dunes(probe, white, layers)
    return Image.fromarray((np.clip(probe.max(2) / 60, 0, 1) * 255).astype("uint8"))
