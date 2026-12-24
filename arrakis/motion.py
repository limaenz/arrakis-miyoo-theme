"""Charging animations: 24 frames that run back into the first.

The device centres the frames on black and holds all of them in memory.
Render at 360 square, then pack the sandworm sequence at 320 with one shared palette.
"""

import json
import math
import os

import numpy as np
from PIL import Image

from .canvas import mask, rgb, to_image
from .plates import plate
from .relief import soft

FRAMES, SIZE, DELAY = 24, 360, 80
WORM_SIZE, WORM_DELAY = 320, 60
TAU = 2 * math.pi


def field():
    """Distance from the centre in pixels, and angle."""
    y, x = np.mgrid[0:SIZE, 0:SIZE] - SIZE / 2 + .5
    return x, y, np.hypot(x, y), np.arctan2(y, x)


def sparks(x, y, light, size=.75):
    """Points of light, placed between pixels so that slow ones do not jump."""
    out = np.zeros((SIZE + 8, SIZE + 8))
    x, y = np.clip(x + SIZE / 2 + 4, 1, SIZE + 5), np.clip(y + SIZE / 2 + 4, 1, SIZE + 5)
    i, j = np.floor(y).astype(int), np.floor(x).astype(int)
    v, u = y - i, x - j
    for di, dj, w in ((0, 0, (1 - v) * (1 - u)), (0, 1, (1 - v) * u), (1, 0, v * (1 - u)), (1, 1, v * u)):
        np.add.at(out, (i + di, j + dj), light * w)
    return soft(out, size)[4:-4, 4:-4] * size * size * 6


def worm(edition):
    """A pulse of spice travels up the baleen against the flow of sand."""
    rng = np.random.default_rng(12)
    n = 720
    start, angle, speed, weight = rng.random(n), rng.uniform(0, TAU, n), rng.uniform(.75, 1.25, n), rng.random(n) ** 2
    tint = rgb(edition["colors"]["accent"]) * .6 + rgb(edition["colors"]["text"]) * .4
    _, _, radius, azimuth = field()
    # Uneven ridges catch the flash at slightly different times.
    distance = radius + 4 * np.sin(5 * azimuth) + 2 * np.cos(13 * azimuth)
    amber = np.array([1., .53, .16])
    bolt = np.asarray(mask(SIZE, SIZE, [(184, 164), (170, 182), (179, 182),
                                        (176, 196), (190, 177), (181, 177)])) / 255
    core = np.exp(-(radius / 19) ** 4)
    # Light skims the two edges of the lip. Long, faint tails make the rotation
    # legible at 24 frames without introducing a discontinuity at the seam.
    rim = np.exp(-((radius - 168) / 1.15) ** 2)
    bloom = np.exp(-((radius - 168) / 4.5) ** 2)

    def frame(k):
        t = k / FRAMES
        base = plate(edition["plates"], f"charging{k:02d}")
        # One wave crosses the throat as the previous one dissipates at the lip.
        front = 24 + 147 * t
        pulse = np.sin(np.pi * t) ** 2 * np.exp(-((distance - front) / 24) ** 2)
        lit = base * (np.array([.90, .78, .68]) + .95 * pulse[..., None] * amber)
        light = np.zeros((SIZE, SIZE))
        for trail, dim in ((0, 1), (.009, .65), (.018, .4), (.027, .2)):
            p = (t + start - trail) % 1
            r = 156 * (1 - p ** (1.5 * speed)) + 18
            a = angle + .55 * p ** 2
            light += dim * sparks(r * np.cos(a), r * np.sin(a), weight * np.sin(np.pi * p) ** .7)
        breath = .5 - .5 * math.cos(TAU * t)
        lit += np.minimum(light, 1.2)[..., None] * tint
        lit += (core * (22 + 50 * breath))[..., None] * amber
        phase = azimuth - TAU * t
        arc = (.5 + .5 * np.cos(2 * phase)) ** 3 * (.68 + .32 * np.cos(phase))
        lit += (arc * (rim * 115 + bloom * 36))[..., None] * tint / 255
        return lit * (1 - bolt[..., None]) + bolt[..., None] * tint * (1 + .25 * breath)
    return frame


def moons(edition):
    """The two moons of Arrakis: the first turns through its phases while the second goes once around it."""
    x, y, r, _ = field()
    rng = np.random.default_rng(4)
    big, small, orbit = 88.0, 17.0, 139.0
    c = edition["colors"]
    pale, sky = rgb(c["text"]), rgb(c["accent"])
    face = np.zeros((SIZE, SIZE))
    seas = soft(rng.standard_normal((SIZE, SIZE)), 17)
    face -= .30 * np.clip(seas / seas.std() - .1, 0, 1.4)
    for _ in range(90):
        a, d, s = rng.uniform(0, TAU), 88 * rng.random() ** .5, 2.2 + 13 * rng.random() ** 4
        e = np.hypot(x - d * math.cos(a), y - d * math.sin(a)) / s
        face += .16 * np.exp(-((e - 1) / .22) ** 2) - .13 * np.exp(-e ** 4)
    face += .05 * soft(rng.standard_normal((SIZE, SIZE)), 1.2) * 4
    hand = np.exp(-(((x + 16) / 21) ** 2 + ((y - 18) / 25) ** 2) ** 2)     # the shape the Fremen see on the first moon
    face -= .16 * hand
    far = rng.uniform(-SIZE / 2, SIZE / 2, (2, 150))
    beat, shine = rng.integers(1, 4, 150), rng.random(150) ** 4

    def ball(cx, cy, size, turn, marks=0.0):
        u, v = (x - cx) / size, (y - cy) / size
        q = np.hypot(u, v)
        z = np.sqrt(np.clip(1 - q * q, 0, 1))
        lit = np.clip(u * math.sin(turn) + z * math.cos(turn) - .12 * v, 0, 1) ** .62
        cover = np.clip((1 - q) * size + .5, 0, 1)
        return cover, lit * (.80 + marks) * (1 - .25 * q ** 6) + .018

    def frame(k):
        t = TAU * k / FRAMES
        light = sparks(*far, shine * (.6 + .4 * np.sin(beat * t + far[0])) * 1.6, .7)
        out = light[..., None] * (pale * .8)
        full = .5 + .5 * math.cos(t)
        out = out + (np.exp(-np.clip(r - big, 0, None) / 24) * (.05 + .20 * full) * (r > big - 1))[..., None] * sky
        behind = math.sin(t) < 0
        px, py, near = orbit * math.cos(t), 30 * math.sin(t) - 26 * math.cos(t), 1 + .16 * math.sin(t)
        parts = [(ball(px, py, small * near, .75), sky * .35 + pale * .65), (ball(0, 0, big, t, face), pale)]
        for (cover, body), tint in parts if behind else parts[::-1]:
            out = out * (1 - cover[..., None]) + (cover * body)[..., None] * tint
        return out
    return frame


def spice(edition):
    """A spice blow seen from above: grains wind inwards around a heart that swells once per loop."""
    rng = np.random.default_rng(8)
    x, y, r, angle = field()
    c = edition["colors"]
    hot, gold = rgb(c["accent"]), rgb(c["text"])
    n = 2600
    start, a0, lane, weight = rng.random(n), rng.uniform(0, TAU, n), rng.random(n), rng.random(n) ** 3

    def frame(k):
        t = TAU * k / FRAMES
        fine, bold = np.zeros((SIZE, SIZE)), np.zeros((SIZE, SIZE))
        for trail, dim in ((0, 1), (.010, .75), (.020, .5), (.032, .3), (.046, .16)):
            p = (k / FRAMES + start - trail) % 1
            radius = 174 * (1 - p) ** (.65 + .5 * lane) + 6 + 9 * lane
            a = a0 + 1.15 * np.log(180 / radius) * (1.15 + .35 * lane)
            glow = np.sin(np.pi * np.clip(p, 0, 1)) ** .6
            fine += dim * sparks(radius * np.cos(a), radius * np.sin(a), (.12 + weight) * glow)
            some = weight > .86
            bold += dim * sparks(radius[some] * np.cos(a[some]), radius[some] * np.sin(a[some]), glow[some] * .8, 1.15)
        arms = np.sin(3 * (angle - 1.35 * np.log(180 / np.maximum(r, 8))) - t) * .5 + .5
        smoke = np.exp(-r / 62) * (.30 + .10 * math.sin(t)) + .10 * arms * np.exp(-((r - 80) / 60) ** 2)
        heart = np.exp(-(r / (15 + 2.5 * math.sin(t))) ** 2) * .95
        return (smoke + np.minimum(fine, 1.6) * .80)[..., None] * hot + (np.minimum(bold, 1.5) * .8 + heart)[..., None] * gold
    return frame


def rings(edition):
    """Caladan: a drop falls into dark water, and the rings of the last three are still travelling."""
    x, y, r, _ = field()
    c = edition["colors"]
    deep, bright, warm = rgb(c["panel"]) * .8, rgb(c["text"]), rgb(c["accent"])
    flat = y / .80                                       # seen a little from the side
    r = np.hypot(x, flat - 14)
    ripple = soft(np.random.default_rng(3).standard_normal((SIZE, SIZE)), 5)
    ripple = ripple / ripple.std()

    def height(t):
        out = np.zeros_like(r)
        for age in (t, t + 1, t + 2):
            front = 74 * age
            out += np.cos((r - front) / 5.2) * np.exp(-((r - front) / (13 + 6 * age)) ** 2) * math.exp(-age * .95) * (1 - math.exp(-age * 9))
        return out

    def frame(k):
        t = k / FRAMES
        z = height(t) * 5.5 + .10 * ripple * math.cos(TAU * t) + .10 * np.roll(ripple, 40, 1) * math.sin(TAU * t)
        gy, gx = np.gradient(z)
        sky = np.clip(.5 + .5 * np.tanh(2.1 * (gy * 1.0 + gx * .45)), 0, 1)          # which part of the sky each slope mirrors
        glint = np.clip((gy * .8 + gx * .6 - .42) * 2.4, 0, 1) ** 1.6
        base = np.exp(-(((x + 30) / 120) ** 2 + ((flat + 60) / 90) ** 2))            # the pale window above the water
        light = (.20 + 1.0 * base)[..., None] * (sky[..., None] * bright * .62 + deep * .7) + glint[..., None] * bright
        fall = t * 1.12 - .12 if t < .5 else (t - 1) * 1.12 - .12                    # the drop arrives as the loop begins
        drop_y = 14 * .8 + 620 * fall * abs(fall) * 1.0 if fall < 0 else None
        if drop_y is not None and drop_y > -175:
            d = np.hypot(x / 4.6, (y - drop_y) / 7.4)
            light = light + (np.exp(-d ** 4) * (.55 + .45 * np.clip(-x - (y - drop_y), -3, 3) / 3))[..., None] * (warm * .5 + bright * .6)
        rim = np.clip((SIZE / 2 - np.hypot(x, y)) / 46, 0, 1) ** 1.2
        return light * rim[..., None]
    return frame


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


STYLES = {"worm": worm, "eclipse": eclipse, "moons": moons, "spice": spice, "rings": rings}


def sand_frame(frame):
    """The same intensity always maps to the same ink, avoiding palette shimmer."""
    image = frame.resize((WORM_SIZE, WORM_SIZE), Image.LANCZOS).convert("L")
    stops = [0, 20, 65, 115, 165, 210, 255]
    tones = [(0, 0, 0), (20, 18, 16), (65, 58, 50), (116, 103, 87),
             (170, 152, 126), (210, 192, 166), (238, 229, 214)]
    palette = np.stack([np.interp(np.arange(256), stops, channel) for channel in zip(*tones)], axis=1)
    image.putpalette(palette.round().astype("uint8").tobytes())
    return image


def frames(edition):
    y, x = np.mgrid[0:SIZE, 0:SIZE] - SIZE / 2 + .5
    edge = np.clip(SIZE / 2 - 2 - np.hypot(x, y), 0, 1)[..., None]
    draw = STYLES[edition["charging"]](edition)
    for k in range(FRAMES):
        frame = to_image(draw(k) * edge)
        yield sand_frame(frame) if edition["charging"] == "worm" else frame


def build(edition, root):
    folder = os.path.join(root, "skin", "extra")
    os.makedirs(folder, exist_ok=True)
    for k, frame in enumerate(frames(edition)):
        frame.save(os.path.join(folder, f"chargingState{k}.png"), optimize=True)
    with open(os.path.join(folder, "chargingState.json"), "w") as f:
        json.dump({"frame_delay": WORM_DELAY if edition["charging"] == "worm" else DELAY}, f)
