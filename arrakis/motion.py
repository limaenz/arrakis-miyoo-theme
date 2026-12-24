"""Charging animations. All 24 frames come from periodic functions, so frame 23 runs into frame 0.

Frames are 360x360, not 640x480: the device centres them on black and keeps them all in memory,
so a smaller frame costs 12 MB instead of 28 MB.
"""

import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw

from . import scenes
from .canvas import mix, rgb, rgba, to_image

FRAMES, SIZE, DELAY = 24, 360, 80
TAU = 2 * math.pi


def round_mask():
    im = Image.new("L", (SIZE * 4, SIZE * 4))
    ImageDraw.Draw(im).ellipse((16, 16, SIZE * 4 - 16, SIZE * 4 - 16), fill=255)
    return im.resize((SIZE, SIZE), Image.LANCZOS)


def maw(edition):
    """Shai-Hulud from the front: rings of teeth turning around a glowing throat, sand falling in."""
    c, k = edition["colors"], 3
    t, mid = SIZE * k, SIZE * k / 2
    y, x = np.mgrid[0:SIZE, 0:SIZE] - SIZE / 2 + .5
    dist = np.hypot(x, y)
    depth_shade = (.16 + .84 * np.clip((dist - 34) / 140, 0, 1) ** 1.25)[..., None]
    rng = np.random.default_rng(8)
    sand = list(zip(rng.random(70) * TAU, rng.random(70), rng.random(70)))

    def at(r, a):
        return mid + r * math.sin(a), mid - r * math.cos(a)

    def frame(phase):
        im = Image.new("RGB", (t, t), rgba(c["ink"])[:3])
        d = ImageDraw.Draw(im)
        breath = 1 + .06 * math.sin(phase)
        for radius, teeth, depth, turn in ((178, 40, 0, 1), (136, 30, .35, -1), (98, 22, .7, 1), (64, 14, 1, -1)):
            r = radius * k * (1 if depth == 0 else breath)
            flesh = mix(c["sand_dark"], c["ink"], .45 + .3 * depth)
            d.ellipse((mid - r, mid - r, mid + r, mid + r), fill=rgba(flesh)[:3])
            for w in range(3):  # folds of the gum
                q = r - w * 3.2 * k
                d.ellipse((mid - q, mid - q, mid + q, mid + q), outline=rgba(mix(flesh, c["sand_lit"], .5 - .15 * w))[:3], width=k)
            pitch, gum = TAU / teeth, r - 9 * k
            for i in range(teeth):
                a = i * pitch + turn * pitch * phase / TAU  # one tooth per loop: seamless
                tip = at(gum - radius * k * .27, a)
                root = at(gum, a - pitch * .27), at(gum, a + pitch * .27)
                d.polygon([*root, tip], fill=rgba(c["sand_lit"])[:3])
                d.polygon([root[0], at(gum, a - pitch * .03), tip], fill=rgba(c["text"])[:3])
        r = 34 * k * breath
        d.ellipse((mid - r, mid - r, mid + r, mid + r), fill=rgba(c["ink"])[:3])
        img = np.asarray(im.resize((SIZE, SIZE), Image.LANCZOS)) * depth_shade
        glow = ((.42 + .18 * math.sin(phase)) * np.exp(-(dist / 40) ** 2))[..., None]
        img = img * (1 - glow) + rgb(c["selection_end"]) * glow
        for angle, start, size in sand:  # grains spiralling inwards
            life = (start + phase / TAU) % 1
            r, a = 176 - 140 * life, angle + 1.1 * life
            px, py = SIZE / 2 + r * math.sin(a), SIZE / 2 - r * math.cos(a)
            x0, y0 = max(0, int(px) - 6), max(0, int(py) - 6)
            patch = img[y0:y0 + 13, x0:x0 + 13]
            gy, gx = np.mgrid[y0:y0 + patch.shape[0], x0:x0 + patch.shape[1]]
            spot = math.sin(math.pi * life) * np.exp(-((gx - px) ** 2 + (gy - py) ** 2) / (1.2 + 3.5 * size))
            patch += spot[..., None] * (rgb(c["sun"]) - patch)
        return img
    return frame


def breach(edition):
    """A worm crosses the moonlit sand and dives. It is fully buried at both ends of the loop."""
    c, ground = edition["colors"], 268
    back = to_image(scenes.landscape(edition, SIZE, SIZE, layers=scenes.LAYERS[:1])).convert("RGBA")
    near = [([(.3, .1, .9, .9)], .82, 0)]
    front = np.zeros((SIZE, SIZE, 3))
    scenes.dunes(front, c, near)
    front, cover = to_image(front), scenes.ground_mask(near, SIZE, SIZE)
    rng = np.random.default_rng(5)
    plumes = [(x0, centre, span, list(zip(rng.uniform(-1.1, 1.1, 60), rng.uniform(.3, 1, 60), rng.uniform(1, 4, 60))))
              for x0, centre, span in ((74, .10, .22), (278, .57, .24))]  # on the way out and on the way in

    def frame(phase):
        turn, im = phase / TAU, back.copy()
        head = 170 + 355 * turn
        start, end = max(head - 150, 168), min(head, 372)
        if end - start > 8:
            im.alpha_composite(scenes.worm(SIZE, SIZE, 176, ground + 8, 104, start, end, 58, c, tail=.4 + .3 * (end - start) / 150))
        for x0, centre, span, grains in plumes:
            life = (turn - centre + span / 2) / span
            if 0 < life < 1:
                cloud = Image.new("RGBA", (SIZE, SIZE), rgba(c["sand_lit"])[:3] + (0,))
                d = ImageDraw.Draw(cloud)
                for a, v, s in grains:
                    x, y = x0 + 66 * v * math.sin(a) * life ** .7, ground - 8 - 240 * v * math.cos(a) * life * (1 - life)
                    d.ellipse((x - s, y - s, x + s, y + s), fill=rgba(mix(c["sand_lit"], "#FFFFFF", .25), 170 * math.sin(math.pi * life)))
                im.alpha_composite(cloud)
        im.paste(front, mask=cover)
        return np.asarray(im.convert("RGB")).astype(float)
    return frame


def eclipse(edition):
    """The black sun of Giedi Prime: a corona that breathes and turns."""
    c = edition["colors"]

    def frame(phase):
        img = 10 + scenes.corona(SIZE, SIZE, SIZE / 2, SIZE / 2, 88, c, phase, .95)
        scenes.disc(img, SIZE / 2, SIZE / 2, 88, c["ink"])
        return img
    return frame


STYLES = {"maw": maw, "breach": breach, "eclipse": eclipse}


def frames(edition):
    cover, draw = round_mask(), STYLES[edition["charging"]](edition)
    for k in range(FRAMES):
        frame = Image.new("RGB", (SIZE, SIZE))
        frame.paste(to_image(draw(TAU * k / FRAMES)), mask=cover)
        yield frame


def build(edition, root):
    folder = os.path.join(root, "skin", "extra")
    os.makedirs(folder, exist_ok=True)
    for k, frame in enumerate(frames(edition)):
        frame.save(os.path.join(folder, f"chargingState{k}.png"), optimize=True)
    with open(os.path.join(folder, "chargingState.json"), "w") as f:
        json.dump({"frame_delay": DELAY}, f)
