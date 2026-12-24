"""Every picture the menu and the RedOnion apps read from a theme.

The screen is a film frame: 640x360 of picture between two black bars, thin lines, wide capitals and nothing else.
"""

import os

import numpy as np
from PIL import Image

from . import devices, glyphs
from .canvas import blank, draw_glyph, gradient, mix, paste, rgb, rgba, rounded
from .plates import LUMA, background, crop, dim, picture, plate, wordmark

# home card: (plate, how close, where)
CARDS = {"recent": (1.0, .5, .5), "favorite": (1.0, .5, .5), "game": (1.12, .5, .5), "retroarch": (1.25, .5, .36), "app": (1.0, .5, .5), "setting": (1.0, .5, .5)}


class Skin:
    def __init__(self, edition, root, font_path):
        self.e, self.c = edition, edition["colors"]
        self.root, self.font = root, font_path

    # ------------------------------------------------------------ helpers
    def save(self, im, name, opaque=False, folder="skin"):
        path = os.path.join(self.root, folder, name + ".png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if not opaque:  # invisible pixels all alike: smaller files
            data = np.array(im.convert("RGBA"))
            data[data[..., 3] == 0] = 0
            im = Image.fromarray(data)
        im.convert("RGB" if opaque else "RGBA").save(path, optimize=True)

    def plate(self, name):
        return plate(self.e["plates"], name)

    def bar(self, w, h, box):
        """The selected row: a band of light that fades to the right, with a bright edge."""
        x0, y0, x1, y1 = box
        im = blank(w, h)
        band = gradient(x1 - x0, y1 - y0, self.c["selection"], self.c["selection_end"], horizontal=True)
        im.paste(band, (x0, y0))
        im.paste(rgba(self.c["accent"]), (x0, y0, x0 + 3, y1))
        return im

    def frame(self, w, h, box, fill=None, line="border", width=1.5):
        return rounded(w, h, box, 2, fill, self.c[line] if line else None, width)

    def button(self, name, tint):
        im = blank(32, 32)
        im.alpha_composite(rounded(32, 32, (2, 2, 30, 30), 14, None, tint, 1.6))
        return paste(im, draw_glyph(glyphs.letter(name), 16, tint), 16, 16)

    def battery(self, level, charging=False):
        c = self.c
        im = rounded(88, 48, (0, 16, 22, 32), 2, None, c["text"], 1.5)
        im.alpha_composite(rounded(88, 48, (23, 21, 25, 27), 0, c["text"]))
        if level or charging:
            wide = max(2, round(16 * (1 if charging else level)))
            tint = c["accent"] if charging else c["danger"] if level <= .2 else c["text"]
            im.alpha_composite(rounded(88, 48, (3, 19, 3 + wide, 29), 0, tint))
        return im

    # ------------------------------------------------------------- screens
    def page(self):
        c, save = self.c, self.save
        save(picture(background(self.e)).rotate(180), "background", True)  # the format stores it upside down
        for name in ("bg-title", "tips-bar-bg"):
            save(blank(640, 60, c["bar"]), name, True)
        im = blank(148, 42)
        lines = self.e["wordmark"].split()
        size, y = (12, 14) if len(lines) == 1 else (9, 8)
        for line in lines[:2]:
            im.alpha_composite(wordmark(line, size, c["text"], self.font, .5), (2, y))
            y += 15
        save(im, "miyoo-topbar")

    def home(self):
        """Six stills from the edition's film. The focused one is lit; the others wait in the dark."""
        c = self.c
        for name, (zoom, x, y) in CARDS.items():
            still = self.plate(name)
            still = still * np.clip(205 / np.percentile(still @ LUMA, 97), 1, 1.7)  # night shots still have to read at 132 pixels
            for state in "nf":
                on = state == "f"
                top, bottom = (20, 264) if on else (34, 252)
                h = bottom - top
                art = crop(still, 132, 244, zoom, x, y)[(244 - h) // 2:][:h]
                art = art * 1.04 if on else dim(art, .46, .5)
                # the menu writes the name near the bottom edge
                down = np.clip((np.arange(h) + top - 168) / 62, 0, 1)[:, None, None]
                art = art * (1 - .84 * down) + rgb(c["ink"]) * .84 * down
                im = blank(156, 328)
                im.paste(picture(art), (12, top))
                if on:
                    im.alpha_composite(rounded(156, 328, (12, top, 144, bottom), 0, None, mix(c["ink"], c["text"], .62), 1))
                    im.paste(rgba(c["accent"]), (12, bottom - 3, 144, bottom))
                self.save(im, f"ic-{name}-{state}")
        self.save(rounded(24, 14, (2, 6, 22, 8), 0, c["accent"]), "dot-a")
        self.save(rounded(24, 14, (6, 6, 18, 8), 0, c["border"]), "dot-n")

    def lists(self):
        c, save = self.c, self.save
        save(self.bar(640, 60, (0, 2, 640, 58)), "bg-list-s")
        save(self.bar(640, 90, (0, 2, 640, 88)), "bg-list-l")
        for rows in range(6, 21):  # one bar per row count the user can choose
            h = 360 // rows
            gap = 2 if h >= 45 else 0
            save(self.bar(640, h, (0, gap, 640, h - gap)), f"bg-list-s_{rows}")
        save(paste(blank(60, 60), draw_glyph(glyphs.folder, 28, c["text"]), 30, 30), "icon-folder")
        save(blank(1, 60), "icon-game")
        save(draw_glyph(glyphs.star, 24, c["accent"]).resize((28, 28), Image.LANCZOS), "ic-favorite-mark")
        save(blank(640, 4), "div-line-h")
        save(blank(4, 360), "div-line-v-01")
        save(self.frame(250, 420, (4, 4, 246, 416), c["panel"]), "preview-bg")
        # a game without a cover shows the empty desert
        cover = blank(212, 304)
        cover.paste(picture(dim(crop(self.plate("favorite"), 200, 292), .5, .8)), (6, 6))
        cover.alpha_composite(self.frame(212, 304, (6, 6, 206, 298)))
        save(cover, "thumb-default")
        save(paste(blank(208, 62), draw_glyph(glyphs.dune, 44, c["muted"]), 104, 31), "Empty")

    def tile(self, w, h, box):
        im = rounded(w, h, box, 2, self.c["selection"], mix(self.c["selection"], self.c["text"], .45), 1.2)
        x0, _, x1, y1 = box
        im.paste(rgba(self.c["accent"]), (x0, y1 - 3, x1, y1))
        return im

    def grids(self):
        c, save = self.c, self.save
        save(self.tile(154, 170, (4, 4, 150, 166)), "bg-game-item-f")
        save(blank(154, 170), "bg-game-item-n")
        save(self.tile(214, 120, (2, 2, 212, 118)), "bg-ra-list-item")
        save(self.bar(385, 60, (0, 2, 385, 58)), "bg-list-popup-s")
        for rows in range(1, 7):
            h = 10 + 60 * rows
            save(rounded(385, h, (0, 0, 385, h), 0, c["panel"], c["border"], 1.5), f"bg-pop-menu-{rows}")
        save(self.frame(640, 330, (70, 10, 570, 320), c["panel"]), "pop-bg")
        save(self.tile(232, 68, (2, 2, 230, 66)), "bg-button-f")

    def status(self):
        c, save = self.c, self.save
        save(self.button("A", c["accent"]), "icon-A-54")
        save(self.button("B", c["muted"]), "icon-B-54")
        save(self.button("X", c["muted"]), "extra/icon-X-54")
        for name, glyph in (("left", glyphs.left), ("right", glyphs.right)):
            save(draw_glyph(glyph, 24, c["text"]), f"icon-{name}-arrow-24")
            save(draw_glyph(glyph, 24, c["text"]), f"extra/arrow{name.title()}")
        for name, level in (("0%-icon", 0), ("20%-icon", .2), ("50%-icon", .5), ("80%-icon", .8), ("full-icon", 1)):
            save(self.battery(level), "power-" + name)
        save(self.battery(1, True), "ic-power-charge-100%")
        for bars in range(1, 5):
            def signal(p, bars=bars):
                p.circle(.5, .8, .07)
                for i, r in enumerate((.26, .43, .6)):
                    p.color = rgba(c["text"] if i < bars - 1 else c["border"])
                    p.arc(.5, .8, r, 225, 315, .1)
            save(paste(blank(46, 46), draw_glyph(signal, 28, c["text"]), 23, 23), f"icon-wifi-signal-0{bars}")
        save(draw_glyph(glyphs.check, 30, c["accent"]), "icon-wifi-connected")
        save(draw_glyph(glyphs.lock, 28, c["muted"]), "icon-wifi-locked")
        save(draw_glyph(glyphs.wifi, 32, c["accent"]), "icon-hotspot-wifi")

    def settings(self):
        """Line icons. The menu does not recolour them on the selected row, so both rows must carry them."""
        c = self.c
        for name, glyph in {
            "icon-Shutdown": glyphs.power, "icon-brightness-48": glyphs.sun, "icon-setting-wifi": glyphs.wifi, "sound-icon": glyphs.speaker,
            "icon-sleep-48": glyphs.crescent, "color": glyphs.screen, "fixit": glyphs.wrench, "icon-theme": glyphs.dune,
            "icon-language-48": glyphs.planet, "icon-device-info-48": glyphs.info, "icon-factory-reset-48": glyphs.undo,
            "icon-key-setting-48": glyphs.pad,
        }.items():
            self.save(paste(blank(48, 48), draw_glyph(glyph, 26, c["text"]), 24, 24), name)

        self.save(rounded(32, 32, (1, 1, 31, 31), 15, None, c["border"], 1.4), "header-badge")
        for name, glyph in {
            "settings": glyphs.gear, "display": glyphs.screen, "wifi": glyphs.wifi, "about": glyphs.info, "language": glyphs.planet,
            "apps": glyphs.spice, "favorites": glyphs.star, "recents": glyphs.hourglass, "games": glyphs.maw_small, "expert": glyphs.thopter,
            "search": glyphs.search,
        }.items():
            self.save(paste(blank(20, 20), draw_glyph(glyph, 16, c["text"]), 10, 10), "header/" + name)

    def keyboard(self):
        c = self.c
        for name, w in (("01", 52), ("02", 112)):
            self.save(rounded(w, 52, (1, 1, w - 1, 51), 2, c["panel"], mix(c["panel"], c["border"], .6), 1.2), f"bg-btn-{name}-n")
            self.save(rounded(w, 52, (1, 1, w - 1, 51), 2, c["selection"], c["accent"], 2.2), f"bg-btn-{name}-f")
        self.save(rounded(592, 52, (0, 0, 592, 52), 2, c["text"]), "input")

    # -------------------------------------------------------------- events
    def events(self):
        """Full-screen pictures and overlays shown when something happens."""
        c, save = self.c, self.save
        boot = self.plate("boot").copy()
        top = np.clip(1 - np.arange(480) / 150, 0, 1)[:, None, None] * .45  # shade behind the title
        boot = picture(boot * (1 - top) + rgb(c["ink"]) * top)
        save(paste(boot, wordmark(self.e["wordmark"], 24 if len(self.e["wordmark"]) < 9 else 18, "#FFFFFF", self.font, 1.15), 320, 52), "extra/bootScreen", True)
        save(picture(self.plate("off")), "extra/Screen_Off", True)
        saving = picture(self.plate("save"))
        save(paste(saving, draw_glyph(glyphs.hourglass, 44, "#FFFFFF"), 578, 60), "extra/Screen_Off_Save", True)
        # low battery is low water: a drop with a fifth left in it
        low = picture(dim(self.plate("save"), .30, .5))
        outline = np.asarray(draw_glyph(glyphs.drop, 132, "#FFFFFF").getchannel("A")).astype(int)
        inner = Image.new("L", (132, 132))
        inner.paste(draw_glyph(glyphs.drop, 124, "#FFFFFF").getchannel("A"), (4, 5))
        ring = np.clip(outline - np.asarray(inner), 0, 255).astype("uint8")
        for cover, tint in ((ring, c["text"]), (np.where(np.arange(132)[:, None] > 98, np.asarray(inner), 0).astype("uint8"), c["danger"])):
            layer = blank(132, 132, tint)
            layer.putalpha(Image.fromarray(cover))
            paste(low, layer, 320, 318)
        save(low, "extra/lowBat", True)
        for step in range(11):
            im = rounded(40, 369, (2, 2, 38, 367), 2, c["bar"], c["border"], 1.2)
            im.alpha_composite(rounded(40, 369, (18, 24, 22, 330), 0, c["border"]))
            if step:
                im.alpha_composite(rounded(40, 369, (17, 330 - round(30.6 * step), 23, 330), 0, c["accent"]))
            save(paste(im, draw_glyph(glyphs.sun, 20, c["text"]), 20, 348), f"extra/lum{step}")
        for name, on in (("on", True), ("off", False)):
            im = rounded(68, 48, (10, 13, 58, 35), 11, c["accent"] if on else None, c["accent"] if on else c["muted"], 1.6)
            x = 47 if on else 21
            im.alpha_composite(rounded(68, 48, (x - 7, 17, x + 7, 31), 7, c["accent_text"] if on else c["muted"]))
            save(im, f"extra/toggle-{name}")

    # --------------------------------------------------------------- icons
    def icons(self):
        for name, (_, _, folder) in devices.CONSOLES.items():
            self.save(devices.console_icon(name, self.c, self.font), name, folder="icons")
            self.save(devices.header_icon(name, self.c, self.font), folder, folder="skin/header/consoles")
        for name in devices.APPS:
            self.save(devices.app_icon(name, self.c), name, folder="icons/app")

    def build(self):
        for step in (self.page, self.home, self.lists, self.grids, self.status, self.settings, self.keyboard, self.events, self.icons):
            step()
