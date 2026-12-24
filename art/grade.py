"""From a linear render to a finished picture: haze by distance, sun, glow, film curve and grain."""

import os

import numpy as np
import OpenEXR
from PIL import Image

WORK = os.environ.get("ARRAKIS_WORK", os.path.expanduser("~/.cache/arrakis/exr"))


def load(name):
    with OpenEXR.File(os.path.join(WORK, name + ".exr")) as f:
        channels = {}
        for part in f.parts:
            for key, ch in part.channels.items():
                channels[key] = np.asarray(ch.pixels).astype("f4")
    def get(want):
        """A pass, whether the file keeps it as one array or as one channel per letter."""
        whole = [v for k, v in channels.items() if k.endswith(want) and v.ndim == 3]
        if whole:
            return whole[0]
        parts = {k[-1]: v for k, v in channels.items() if want + "." in k}
        return np.stack([parts[c] for c in ("RGBA" if "R" in parts else "XYZ") if c in parts], -1)
    color = get("Combined")
    depth = next(v for k, v in channels.items() if "Depth" in k)
    position = get("Position")
    info = dict(np.load(os.path.join(WORK, name + ".npz")))
    return color[..., :3], color[..., 3], depth.reshape(color.shape[:2]), position[..., :3], info


def rays(info, w, h):
    m = info["matrix"]
    k = float(info["sensor"]) / float(info["lens"])
    x = ((np.arange(w) + .5) / w - .5 + info["shift"][0]) * k
    y = (.5 - (np.arange(h) + .5) / h) * h / w * k + info["shift"][1] * k
    d = np.stack([np.broadcast_to(x, (h, w)), np.broadcast_to(y[:, None], (h, w)), -np.ones((h, w))], -1)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return d @ m[:3, :3].T


def blur(a, sigma):
    """Gaussian blur through the Fourier transform, with mirrored edges."""
    p = int(sigma * 3) + 1
    pad = np.pad(a, [(p, p), (p, p)] + [(0, 0)] * (a.ndim - 2), "reflect" if p < min(a.shape[:2]) else "edge")
    fy, fx = np.fft.fftfreq(pad.shape[0])[:, None], np.fft.rfftfreq(pad.shape[1])[None]
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))
    out = np.fft.irfft2(np.fft.rfft2(pad, axes=(0, 1)) * (g[..., None] if a.ndim == 3 else g), s=pad.shape[:2], axes=(0, 1))
    return out[p:-p, p:-p]


def noise(h, w, size, seed):
    return blur(np.random.default_rng(seed).standard_normal((h, w)), size) * size * 3.5


def film(x):
    """A soft shoulder and toe (ACES-like fit)."""
    x = np.clip(x, 0, None)
    return np.clip(x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14), 0, 1)


def grade(name, haze, sun=None, visibility=900, ceiling=90, floor=0, exposure=1.0, saturation=1.0, glow=.16, grain=.016, sun_color=(1, .86, .62),
          sun_size=.0, sun_power=.9, horizon=None, zenith=None, tint=(1, 1, 1), contrast=1.0, gusts=.0, seed=4, mono=False, extra=None, wash=None, source=None):
    """haze, horizon and zenith are linear colours; visibility is the distance in metres at which haze takes over."""
    color, alpha, depth, position, info = load(source or name)
    if wash:  # pull the light towards one colour: moonlight, embers
        amount, hue = wash
        color = color * (1 - amount) + amount * (color @ np.array([.30, .55, .15]))[..., None] * np.array(hue)
    h, w = alpha.shape
    d = rays(info, w, h)
    haze = np.array(haze)
    horizon, zenith = np.array(horizon if horizon is not None else haze), np.array(zenith if zenith is not None else haze)
    up = np.clip(d[..., 2:], 0, 1)
    sky = horizon + (zenith - horizon) * (1 - np.exp(-up * 5))
    veil = np.broadcast_to(haze, sky.shape).copy()
    if sun is not None:
        s = np.asarray(sun) / np.linalg.norm(sun)
        angle = np.degrees(np.arccos(np.clip(d @ s, -1, 1)))[..., None]
        scatter = sun_power * (.55 * np.exp(-angle / 7) + .32 * np.exp(-angle / 24))
        sky = sky + scatter * np.array(sun_color)
        veil = veil + .8 * scatter * np.array(sun_color)
        if sun_size:
            edge = np.clip((sun_size - angle) * w / 40 + .5, 0, 1)
            sky = sky * (1 - edge) + edge * np.array(sun_color) * 6
    solid = alpha[..., None]
    far = np.where(alpha > .5, depth, 1e5)
    amount = np.where(alpha > .5, 1 - np.exp(-far / visibility), 0)
    height = np.exp(-np.clip(position[..., 2] - floor, 0, None) / ceiling)
    amount = amount * (.35 + .65 * height)
    if gusts:
        cloud = np.clip(.5 + noise(h, w, 34, seed) * .5 + noise(h, w, 11, seed + 1) * .2, 0, 1)
        amount = np.clip(amount + gusts * cloud * np.clip(far / visibility, 0, 1) * height * (alpha > .5), 0, 1)
    amount = amount[..., None]
    out = (color * (1 - amount) + veil * amount * solid) + sky * (1 - solid)
    if extra:
        out = extra(out, d, alpha, depth, position)
    out *= exposure
    out += glow * (blur(np.clip(out - .7, 0, 4), 14) + .6 * blur(np.clip(out - .7, 0, 4), 46))
    out = film(out * np.array(tint))
    grey = (out @ np.array([.2126, .7152, .0722]))[..., None]
    out = grey if mono else grey + (out - grey) * saturation
    out = np.broadcast_to(out, (h, w, 3))
    out = np.clip(.5 + (out ** (1 / 2.2) - .5) * contrast, 0, 1)
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
    out = out * (1 - .16 * (x ** 2 + y ** 2)[..., None] ** 1.3)
    speck = blur(np.random.default_rng(seed).standard_normal((h, w)), .6) * 2.0
    return np.clip(out + grain * speck[..., None], 0, 1)


def save(array, path, size=None):
    im = Image.fromarray((array * 255 + .5).astype("uint8"))
    (im.resize(size, Image.LANCZOS) if size else im).save(path)
