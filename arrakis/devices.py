"""Console and app icons.

The consoles are photographs of relics: colossal machines half buried in the sand (art/relics.py). The apps are signs cut in stone.
"""

import functools

import numpy as np
from PIL import Image

from . import glyphs, machines
from .canvas import blank, draw_glyph, mix, paste, rgb, rounded
from .inscriptions import inscription
from .machines import CONSOLES, EXPERT
from .plates import crop, dim, picture, plate, wordmark
from .relief import K, carve, soft

W, H = 120, 130  # size of a console icon
POSTER = (196, 260)  # the most the carousel shows with a name below, so nothing is ever scaled there


def slab(height):
    """Round off the edges of the stone."""
    h, w = height.shape
    y, x = np.mgrid[0:h, 0:w]
    border = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / K
    return (height - np.clip((1.8 - border) / 1.8, 0, 1) ** 2 * .8) / 2


APPS = {
    "activity": glyphs.chart, "advancemenu": glyphs.cabinet, "audiotune": glyphs.sliders, "backup": glyphs.archive,
    "battery_monitor": glyphs.battery, "buttonlab": glyphs.pad, "clock": glyphs.clock, "commander": glyphs.panes, "dice": glyphs.die,
    "displaycal": glyphs.dial, "display": glyphs.screen, "ereader": glyphs.book, "expert": glyphs.thopter, "ffplay": glyphs.play,
    "filebrowser": glyphs.folder, "gallery": glyphs.picture, "gameswitcher": glyphs.swap, "guest_off": glyphs.hood_off,
    "guest_on": glyphs.hood, "kidsmode": glyphs.mouse, "manual": glyphs.info, "minicinema": glyphs.film, "mixtape": glyphs.tape,
    "music": glyphs.note, "otaupdate": glyphs.download, "pacman": glyphs.crate, "pdf": glyphs.page, "redamp": glyphs.headphones,
    "redonion_ota": glyphs.renew, "retroarch": glyphs.maw_small, "sdcarddoctor": glyphs.card, "search": glyphs.search,
    "terminal": glyphs.terminal, "themes": glyphs.dune, "tweaks_advanced": glyphs.gear, "tweaks_icons": glyphs.melange,
    "tweaks_menu_button": glyphs.press, "tweaks_network": glyphs.wifi, "tweaks": glyphs.wrench, "tweaks_system": glyphs.chip,
    "tweaks_tools": glyphs.blades, "tweaks_user_interface": glyphs.layout,
}


def relic(edition, name, w, h, zoom=1.0):
    """Match the console images to the muted stone of the Arrakis portraits."""
    art = crop(plate(edition["plates"], name), w, h, zoom)
    if edition["plates"] == "arrakis":
        art = dim((art - 24) * 1.08 + 16, .81, .32)
    return art


def console_icon(name, edition):
    """120x130: the relic in a small frame. The menu writes the console's name over the last 25 rows, so the frame ends above them."""
    c = edition["colors"]
    art = relic(edition, "relics/" + name, 100, 100)
    y = np.linspace(0, 1, 100)[:, None, None]
    shade = .46 * np.clip(1 - y / .55, 0, 1) + .42 * np.clip((y - .66) / .34, 0, 1) ** 1.5  # dusk above, the ground lost below
    im = blank(W, H)
    im.paste(picture(art * (1 - shade) * .94 + rgb(c["ink"]) * shade), (10, 3))
    im.alpha_composite(rounded(W, H, (10, 3, 110, 103), 0, None, mix(c["ink"], c["text"], .30), 1))
    return im


def eclipse(p):
    p.circle(.5, .5, .45)
    p.cut(.5, .38, .40)


def poster(name, edition, font_path):
    """The carousel's picture: the whole scene, with the machine's code as a title in the sky."""
    c = edition["colors"]
    w, h = POSTER
    art = relic(edition, "posters/" + name, w, h)
    desert = edition["plates"] == "arrakis"
    if desert:
        t = np.clip(np.arange(h) / 105, 0, 1)[:, None, None]
        down = .78 * (1 - t * t * (3 - 2 * t))
    else:
        down = np.clip(1 - np.arange(h) / 86, 0, 1)[:, None, None] * .55
    im = picture(art * (1 - down) + rgb(c["ink"]) * down)
    code = CONSOLES[name][1]
    if desert:
        title = blank(154, 22, c["selection_text"])
        title.putalpha(inscription(code, *title.size))
        paste(im, title, w / 2, 29)
        paste(im, draw_glyph(eclipse, 10, c["accent"]), w / 2, 52)
        for x in (w // 2 - 32, w // 2 + 10):
            im.alpha_composite(blank(22, 1, mix(c["ink"], c["accent"], .72)), (x, 52))
    else:
        title = wordmark(code, 15 if len(code) < 5 else 12, "#FFFFFF", font_path, .55)
        paste(im, title, w / 2, 27)
        im.alpha_composite(blank(26, 1, c["accent"]), (w // 2 - 13, 44))
    im.alpha_composite(rounded(w, h, (0, 0, w, h), 0, None, mix(c["ink"], c["text"], .38), 1))
    return im


def small(name, edition):
    """96x96: the master of the little pictures in the console list."""
    return picture(dim(relic(edition, "relics/" + name, 96, 96, 1.04), 1.08, 1.05))


TILE = (192, 72)  # Expert's icons; the menu writes the emulator's full name below


def expert_tile(name, edition, font_path):
    """One emulator: the relic of its machine on the left, its name beside it, and what sets it apart below the line."""
    c = edition["colors"]
    machine, title, detail, _ = EXPERT[name]
    w, h = TILE
    im = blank(w, h)
    art = relic(edition, "relics/" + machine, 68, 68, 1.06)
    x = np.linspace(0, 1, 68)[None, :, None]
    im.paste(picture(art * 1.04 * (1 - .25 * x ** 3)), (2, 2))
    im.alpha_composite(rounded(w, h, (2, 2, 70, 70), 0, None, mix(c["ink"], c["text"], .34), 1))

    def words(text, height, tint, spacing, room):
        line = wordmark(text, height, tint, font_path, spacing)
        while line.width > room and height > 7:  # a long name gives up space first, then height
            height, spacing = (height, spacing - .08) if spacing > .2 else (height - 1, spacing)
            line = wordmark(text, height, tint, font_path, spacing)
        return line
    head = words(title.upper(), 13, c["text"], .30, w - 82)
    im.alpha_composite(head, (80, 35 - head.height))
    im.alpha_composite(blank(20, 1, c["accent"]), (81, 41))
    foot = words(detail.upper(), 9, c["muted"], .28, w - 82)
    im.alpha_composite(foot, (80, 48))
    return im


@functools.lru_cache(maxsize=None)
def outline(name):
    """The machine's height map, cut to its edges."""
    height, _ = machines.draw(name, k=K)
    rows, cols = np.nonzero(height > 0)
    return height[rows.min():rows.max() + 1, cols.min():cols.max() + 1]


def header_icon(name, colors):
    """32x32, for the header of a console's game list: the machine alone."""
    height = outline(name)
    scale = 32 / max(height.shape)
    size = max(1, round(height.shape[1] * scale)), max(1, round(height.shape[0] * scale))
    art = carve(np.maximum(height, .8) / 2, colors["text"], size, alpha=(height > 0).astype(float), tone=0, rough=0, light=2.6)
    im = blank(32, 32)
    im.alpha_composite(art, ((32 - art.width) // 2, (32 - art.height) // 2))
    return im


def app_icon(name, colors):
    """74x74: a sign cut into stone and lit from inside."""
    art = draw_glyph(APPS[name], 40 * K, "#FFFFFF").getchannel("A")
    sign = Image.new("L", (74 * K, 74 * K))
    sign.paste(art, (17 * K, 17 * K))
    cover = np.asarray(sign) / 255
    height = slab(np.ones_like(cover) - cover * .55 + soft(cover, 5) * .18)
    im = carve(height, colors["stone"], (74, 74), paint=np.full(cover.shape, -.66))
    on = 1.0 if name != "guest_off" else .35
    spill = soft(cover, 9) * .55 + soft(cover, 26) * .35            # what the light does to the stone around it
    down = np.linspace(1.12, .82, cover.shape[0])[:, None]
    glow = np.clip(cover * down + spill * (1 - cover) * .42, 0, 1)
    glow = np.asarray(Image.fromarray((glow * 255).astype("uint8")).resize((74, 74), Image.LANCZOS)) / 255 * on
    base = np.asarray(im.convert("RGB")).astype(float)
    ink = rgb(mix(colors["accent"], colors["text"], .45))
    return picture(base * (1 - glow[..., None]) + ink * glow[..., None])
