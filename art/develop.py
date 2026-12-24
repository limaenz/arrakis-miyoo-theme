"""Develop the renders: one negative, four looks. Writes arrakis/plates/<look>/*.webp, which build.py uses.

  uv run --no-project --with OpenEXR --with numpy --with pillow python art/develop.py [look ...]

  arrakis        Part One and Two: pale dust, low sun, deep warm shade
  night          day for night: the same desert by moonlight
  giedi-prime    infrared: black sky, white skin of the stone, a sun that is only an edge
  new-arrakeen   Part Three: amber and near-black, light in shafts
"""

import concurrent.futures
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade as g  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "arrakis", "plates")
FRAMES = 24


def toward(azimuth, elevation):
    a, e = math.radians(azimuth), math.radians(elevation)
    return np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])


# where each shot's sun stands, and how far one can see
SUN = {"boot": (112, 30), "walkers": (-12, 13), "field": (74, 11), "figure": (14, 10), "card_steps": (66, 11), "card_dune": (98, 15), "card_thopter": (120, 30),
       "card_thumper": (52, 15), "arrakeen": (66, 15)}
SIGHT = {"boot": 520, "walkers": 520, "field": 420, "figure": 260, "card_steps": 420, "card_dune": 420, "card_thopter": 700, "card_hall": 150, "card_thumper": 260,
         "giedi": 520, "gp_sun": 1200, "gp_arena": 1500, "gp_corridor": 130, "gp_fins": 2000, "arrakeen": 460, "mouth": 1e7}

LOOKS = {
    "arrakis": dict(haze=(.50, .345, .215), horizon=(.60, .43, .275), zenith=(.25, .235, .235), sun_color=(1, .84, .60), tint=(1.03, .985, .985), contrast=1.16,
                    saturation=.84, exposure=.88),
    "night": dict(haze=(.040, .062, .105), horizon=(.055, .085, .145), zenith=(.006, .010, .022), sun_color=(.55, .70, 1), tint=(.92, 1, 1.12), contrast=1.10,
                  saturation=.86, exposure=1.0, wash=(.97, (.105, .175, .29))),
    "giedi-prime": dict(haze=(.055, .055, .055), horizon=(.020, .020, .020), zenith=(.002, .002, .002), sun_color=(1, 1, 1), mono=True, contrast=1.14, exposure=1.35),
    "new-arrakeen": dict(haze=(.180, .088, .042), horizon=(.33, .160, .075), zenith=(.026, .018, .016), sun_color=(1, .64, .34), tint=(1.04, .98, .92), contrast=1.22,
                         saturation=.88, exposure=.80, wash=(.45, (.52, .33, .20))),
}

DESERT = {"boot": "boot", "off": "figure", "save": "walkers", "background": "field", "recent": "card_steps", "favorite": "card_dune", "game": "mouth",
          "retroarch": "card_thopter", "app": "card_hall", "setting": "card_thumper"}
PICTURES = {
    "arrakis": DESERT, "night": DESERT,
    "giedi-prime": dict(DESERT, boot="giedi", save="walkers", background="field", recent="gp_corridor", favorite="gp_sun", game="gp_arena", app="giedi", setting="gp_fins"),
    "new-arrakeen": dict(DESERT, boot="arrakeen", app="arrakeen"),
}


# ------------------------------------------------------------------- in the sky
def disc(out, d, at, size, w):
    """Unit coordinates on a disc in the sky and its soft edge."""
    at = at / np.linalg.norm(at)
    right = np.cross(at, [0, 0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, at)
    r = math.tan(math.radians(size))
    front = np.maximum(d @ at, 1e-3)
    return (d @ right) / front / r, (d @ up) / front / r


def moon(out, d, alpha, at, size, light=(-.75, .45), bright=.85, seed=3, color=(1, .95, .86)):
    h, w = alpha.shape
    x, y = disc(out, d, at, size, w)
    q = np.hypot(x, y)
    px = np.abs(np.gradient(x, axis=1)).mean()
    cover = np.clip((1 - q) / px + .5, 0, 1) * (d @ at > 0) * (1 - alpha)
    z = np.sqrt(np.clip(1 - q ** 2, 0, 1))
    shade = np.clip(x * light[0] + y * light[1] + z * .48, 0, 1) ** .7
    # seas and craters
    rng = np.random.default_rng(seed)
    face = np.zeros_like(x)
    for k in range(5):
        fx, fy, a, b = rng.uniform(-1, 1, 4) * (1.7 * 1.6 ** k)
        face += np.sin(x * fx * 2 + y * fy * 2 + a * 3) * np.sin(y * fx * 1.6 - x * fy * 1.8 + b * 3) / (k + 1.2)
    for _ in range(26):
        cx, cy, r = *rng.uniform(-.85, .85, 2), rng.uniform(.04, .16)
        e = np.hypot(x - cx, y - cy) / r
        face += -.55 * np.exp(-e ** 4) + .5 * np.exp(-((e - 1.05) / .16) ** 2)
    glow = np.exp(-np.clip(q - 1, 0, None) * 1.9) * .10 * (1 - alpha) * (q > 1)
    out = out + glow[..., None] * np.array(color) * bright
    body = bright * shade * (.78 + .20 * face)
    veil = out * .35
    return out * (1 - cover[..., None]) + cover[..., None] * (np.clip(body, 0, None)[..., None] * np.array(color) + veil)


def stars(out, d, alpha, seed=7):
    h, w = alpha.shape
    rng = np.random.default_rng(seed)
    sky = np.zeros((h, w))
    n = h * w // 700
    y, x = rng.integers(0, h, n), rng.integers(0, w, n)
    sky[y, x] = rng.random(n) ** 9 * .9 + .03
    sky = g.blur(sky, .5) * 1.6
    return out + (sky * (1 - alpha) * np.clip(d[..., 2] * 5, 0, 1))[..., None] * np.array([.8, .9, 1])


def black_sun(out, d, alpha, at, size, power=1.0):
    """Infrared: the disc is a hole, its light only an edge."""
    h, w = alpha.shape
    x, y = disc(out, d, at, size, w)
    q, a = np.hypot(x, y), np.arctan2(y, x)
    px = np.abs(np.gradient(x, axis=1)).mean()
    rays = 1 + .30 * np.sin(5 * a + 1) * np.sin(3 * a) + .22 * np.sin(11 * a + 2) + .12 * np.sin(29 * a)
    light = (.95 * np.exp(-np.clip(q - 1, 0, None) / .10) + .30 * np.exp(-np.clip(q - 1, 0, None) / (.55 * rays)) + .07 * np.exp(-np.clip(q - 1, 0, None) / 2.6)) * power
    hole = np.clip((q - 1) / px + .5, 0, 1)
    sky = (out + light[..., None]) * hole[..., None]
    solid = alpha[..., None]
    return sky * (1 - solid) + out * solid


def sky_of(look, shot):
    """What a look adds to a shot's sky."""
    def add(out, d, alpha, depth, position):
        if look == "night":
            out = stars(out, d, alpha)
        if shot == "card_dune" and look != "giedi-prime":  # the two moons of Arrakis
            k = {"arrakis": .62, "night": 1.0, "new-arrakeen": .55}[look]
            warm = (1, .93, .82) if look == "night" else (1, .90, .74)
            out = moon(out, d, alpha, toward(4.5, 27), 5.6, bright=k, color=warm)
            out = moon(out, d, alpha, toward(-6.5, 37.5), 2.5, bright=k * .9, seed=12, color=warm)
        if shot == "figure":
            if look == "night":
                out = moon(out, d, alpha, toward(13, 12.5), 2.6, light=(-.5, .5), bright=1.0)
            if look == "giedi-prime":
                out = black_sun(out, d, alpha, toward(13, 10.5), 3.6, .9)
        if shot == "gp_sun":
            out = black_sun(out, d, alpha, toward(90, 21), 6.2)
        return out
    return add


# --------------------------------------------------------------------- printing
def printed(look, shot, **more):
    s = dict(LOOKS[look])
    s.update({"grain": .010, **more})
    sun = toward(*SUN[shot]) if shot in SUN and look not in ("night", "giedi-prime") else None
    size = {"figure": 1.5}.get(shot, 0) if sun is not None else 0
    if shot == "mouth":  # already in the dark: no haze, only the look's colour
        s.update(haze=(0, 0, 0), horizon=(0, 0, 0), zenith=(0, 0, 0))
        if look == "night":
            s["wash"] = (.96, (.15, .27, .46))
        s["exposure"] = s["exposure"] * 1.25
        sun = None
    if shot.startswith("gp_") or shot in ("giedi", "card_hall"):
        sun = None
    if shot == "card_hall" and look != "arrakis":
        s["exposure"] = s["exposure"] * 1.25
    if shot in ("giedi", "gp_corridor"):
        s["exposure"] = s["exposure"] * 1.5
    gust = .22 if shot in ("boot", "walkers", "field", "figure", "arrakeen") else 0
    return g.grade(shot, s.pop("haze"), sun, SIGHT[shot], ceiling=60, sun_size=size, gusts=gust, extra=sky_of(look, shot), **s)


def frame(look, k):
    """One step of the charging loop, fading to black at the rim."""
    a = printed(look, "mouth", source=f"mouth{k:02d}", grain=.004)
    y, x = np.mgrid[-1:1:a.shape[0] * 1j, -1:1:a.shape[1] * 1j]
    return a * np.clip((1.0 - np.hypot(x, y)) / .10, 0, 1)[..., None]


def work(job):
    look, name, shot = job
    folder = os.path.join(OUT, look)
    os.makedirs(folder, exist_ok=True)
    a = frame(look, shot) if name.startswith("charging") else printed(look, shot)
    if a.shape[0] < (360 if name.startswith("charging") else 480):
        print(f"warning: {shot} is a draft; render it in full before a build")
    Image.fromarray((a * 255 + .5).astype("uint8")).save(os.path.join(folder, name + ".webp"), quality=90 if name.startswith("charging") else 94, method=6)
    return f"{look}/{name}"


def main(looks):
    jobs = [(look, name, shot) for look in looks for name, shot in PICTURES[look].items()]
    if os.path.exists(os.path.join(g.WORK, f"mouth{FRAMES - 1:02d}.exr")):
        jobs += [(look, f"charging{k:02d}", k) for look in looks if look != "giedi-prime" for k in range(FRAMES)]
    jobs = [j for j in jobs if os.path.exists(os.path.join(g.WORK, (f"mouth{j[2]:02d}" if isinstance(j[2], int) else j[2]) + ".exr"))]
    with concurrent.futures.ProcessPoolExecutor(5) as pool:
        print(len(list(pool.map(work, jobs))), "plates")


if __name__ == "__main__":
    main(sys.argv[1:] or list(LOOKS))
