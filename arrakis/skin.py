"""Every picture the menu and the RedOnion apps read from a theme."""

import math
import os

import numpy as np
from PIL import Image, ImageFilter

from . import devices, glyphs, scenes
from .canvas import (blank, chamfer, draw_glyph, gradient, hexagon, mask, mix, paste, rgba, shape)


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

    def tile(self, w, h, points, selected):
        c = self.c
        if selected:
            return shape(w, h, points, gradient(w, h, c["selection"], c["selection_end"]))
        return shape(w, h, points, gradient(w, h, mix(c["panel"], c["border"], .18), c["panel"]), mix(c["panel"], c["border"], .6), 2)

    def bar(self, w, h, box):
        """The selection bar: a blade, square at the hilt and cut at the point."""
        x0, y0, x1, y1 = box
        cut = min(16, (y1 - y0) * .4)
        points = chamfer(box, (3, cut, 3, 3))
        im = shape(w, h, points, gradient(w, h, self.c["selection"], self.c["selection_end"], horizontal=True))
        edge = shape(w, h, chamfer((x0, y0, x0 + 6, y1), (3, 0, 0, 3)), self.c["accent"])
        im.alpha_composite(edge)
        return im

    def hex_badge(self, size, glyph, radius, fill, tint, part=.98):
        im = shape(size, size, hexagon(size / 2, size / 2, radius), fill)
        return paste(im, draw_glyph(glyph, round(radius * part), tint), size / 2, size / 2)

    def button(self, name, fill, tint):
        def disc(p): p.circle(.5, .5, .47)
        im = draw_glyph(disc, 32, fill)
        return paste(im, draw_glyph(glyphs.letter(name), 18, tint), 16, 16)

    def battery(self, level, charging=False):
        c = self.c
        im = shape(88, 48, chamfer((0, 15, 23, 33), (3, 3, 3, 3)), None, c["text"], 2)
        im.alpha_composite(shape(88, 48, [(23, 20), (26, 20), (26, 28), (23, 28)], c["text"]))
        if level or charging:
            wide = max(3, round(15 * (1 if charging else level)))
            tint = c["accent"] if charging else c["danger"] if level <= .2 else c["text"]
            im.alpha_composite(shape(88, 48, [(4, 19), (4 + wide, 19), (4 + wide, 29), (4, 29)], tint))
        return im

    # ------------------------------------------------------------- screens
    def page(self):
        c, save = self.c, self.save
        save(scenes.background(self.e).rotate(180), "background", True)  # the format stores it upside down
        for name, line in (("bg-title", 58), ("tips-bar-bg", 0)):
            im = blank(640, 60, c["bar"])
            im.paste(rgba(mix(c["bar"], c["border"], .55)), (0, line, 640, line + 2))
            save(im, name, True)
        im = blank(148, 42)
        crest = glyphs.gear if self.e["scene"] == "industrial" else glyphs.hawk
        im.alpha_composite(draw_glyph(crest, 30, c["accent"]), (0, 6))
        lines = self.e["wordmark"].split()
        size, spacing = (14, .42) if len(lines) == 1 else (11, .42)
        y = 14 if len(lines) == 1 else 8
        for line in lines[:2]:
            mark = scenes.wordmark(line, size, c["text"], c["accent"], self.font, spacing)
            while mark.width > 110 and size > 7:
                size -= 1
                mark = scenes.wordmark(line, size, c["text"], c["accent"], self.font, .2)
            im.alpha_composite(mark, (38, y))
            y += 16
        save(im, "miyoo-topbar")

    def home(self):
        """Home cards: sietch doors. Focus raises the door, fills it with spice and lifts the sand."""
        c = self.c
        cards = {"recent": glyphs.hourglass, "favorite": glyphs.moons, "game": glyphs.maw,
                 "retroarch": glyphs.thopter, "app": glyphs.spice, "setting": glyphs.gear}
        for name, glyph in cards.items():
            for state in "nf":
                on = state == "f"
                top, bottom = (20, 264) if on else (34, 252)
                door = chamfer((12, top, 144, bottom), (22, 22, 5, 5))
                im = blank(156, 328)
                if on:
                    glow = shape(156, 328, chamfer((12, top, 144, bottom), (22, 22, 5, 5)), c["selection"])
                    glow.putalpha(glow.getchannel("A").point(lambda v: int(v * .55)))
                    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(5)))
                body = self.tile(156, 328, door, on)
                im.alpha_composite(body)
                sand = self.sand(156, 328, bottom - (44 if on else 22), 9 if on else 6,
                                 mix(c["selection"], "#FFFFFF", .22) if on else mix(c["panel"], c["border"], .55))
                clip = np.asarray(sand.getchannel("A")).astype(int) * np.asarray(mask(156, 328, door)) // 255
                sand.putalpha(Image.fromarray(clip.astype("uint8")))
                im.alpha_composite(sand)
                self.save(paste(im, draw_glyph(glyph, 92 if on else 84, c["selection_text"] if on else c["text"]), 78, 118 if on else 124),
                          f"ic-{name}-{state}")
        self.save(shape(24, 14, chamfer((1, 4, 23, 10), (3, 3, 3, 3)), c["accent"]), "dot-a")
        self.save(shape(24, 14, hexagon(12, 7, 4), c["border"]), "dot-n")

    def sand(self, w, h, level, amp, color):
        x = np.arange(0, w + 1, 2)
        points = [*zip(x.tolist(), (level + amp * np.sin(x / w * 2 * math.pi - .6)).tolist()), (w, h), (0, h)]
        return shape(w, h, points, color)

    def lists(self):
        c, save = self.c, self.save
        save(self.bar(640, 60, (8, 4, 632, 56)), "bg-list-s")
        save(self.bar(640, 90, (8, 4, 632, 86)), "bg-list-l")
        for rows in range(6, 21):  # one bar per row count the user can choose
            h = 360 // rows
            gap = 4 if h >= 45 else 1
            save(self.bar(640, h, (8, gap, 632, h - gap)), f"bg-list-s_{rows}")
        save(self.hex_badge(60, glyphs.folder, 18, c["ink"], c["text"]), "icon-folder")
        save(blank(1, 60), "icon-game")
        save(draw_glyph(glyphs.star, 28, c["accent"]), "ic-favorite-mark")
        save(blank(640, 4), "div-line-h")
        save(blank(4, 360), "div-line-v-01")
        save(shape(250, 420, chamfer((4, 4, 246, 416), (18, 18, 5, 5)), c["panel"]), "preview-bg")
        cover = shape(212, 304, chamfer((6, 6, 206, 298), (16, 16, 5, 5)), c["background"])
        save(paste(cover, draw_glyph(glyphs.hood, 120, c["border"]), 106, 152), "thumb-default")
        save(paste(blank(208, 62), draw_glyph(glyphs.dune, 48, c["muted"]), 104, 31), "Empty")

    def grids(self):
        c, save = self.c, self.save
        save(self.tile(154, 170, chamfer((4, 4, 150, 166), (18, 18, 5, 5)), True), "bg-game-item-f")
        save(blank(154, 170), "bg-game-item-n")
        save(self.tile(214, 120, chamfer((2, 2, 212, 118), (16, 16, 4, 4)), True), "bg-ra-list-item")
        save(self.bar(385, 60, (8, 4, 377, 56)), "bg-list-popup-s")
        for rows in range(1, 7):
            h = 10 + 60 * rows
            save(shape(385, h, chamfer((0, 0, 385, h), (0, 0, 18, 0)), c["panel"], c["border"], 2), f"bg-pop-menu-{rows}")
        save(shape(640, 330, chamfer((70, 10, 570, 320), (24, 24, 6, 6)), c["panel"], c["border"]), "pop-bg")
        save(self.tile(232, 68, chamfer((2, 2, 230, 66), (10, 10, 3, 3)), True), "bg-button-f")

    def status(self):
        c, save = self.c, self.save
        save(self.button("A", c["accent"], c["accent_text"]), "icon-A-54")
        save(self.button("B", c["border"], c["text"]), "icon-B-54")
        save(self.button("X", c["selection"], c["selection_text"]), "extra/icon-X-54")
        for name, glyph in (("left", glyphs.left), ("right", glyphs.right)):
            # Settings shows arrows on the selected row only (list.arrows), so they take its text colour
            save(draw_glyph(glyph, 24, c["selection_text"]), f"icon-{name}-arrow-24")
            save(draw_glyph(glyph, 24, c["text"]), f"extra/arrow{name.title()}")
        for name, level in (("0%-icon", 0), ("20%-icon", .2), ("50%-icon", .5), ("80%-icon", .8), ("full-icon", 1)):
            save(self.battery(level), "power-" + name)
        save(self.battery(1, True), "ic-power-charge-100%")
        for bars in range(1, 5):
            def signal(p, bars=bars):
                p.circle(.5, .8, .08)
                for i, r in enumerate((.26, .43, .6)):
                    p.color = rgba(c["text"] if i < bars - 1 else c["border"])
                    p.arc(.5, .8, r, 225, 315, .09)
            save(paste(blank(46, 46), draw_glyph(signal, 30, c["text"]), 23, 23), f"icon-wifi-signal-0{bars}")
        save(draw_glyph(glyphs.check, 30, c["accent"]), "icon-wifi-connected")
        save(draw_glyph(glyphs.lock, 28, c["muted"]), "icon-wifi-locked")
        save(draw_glyph(glyphs.wifi, 32, c["accent"]), "icon-hotspot-wifi")

    def settings(self):
        """Settings icons sit on their own hexagon: the menu does not recolour them on the selected row."""
        c = self.c
        for name, glyph in {
            "icon-Shutdown": glyphs.power, "icon-brightness-48": glyphs.sun, "icon-setting-wifi": glyphs.wifi, "sound-icon": glyphs.speaker,
            "icon-sleep-48": glyphs.crescent, "color": glyphs.screen, "fixit": glyphs.wrench, "icon-theme": glyphs.dune,
            "icon-language-48": glyphs.planet, "icon-device-info-48": glyphs.info, "icon-factory-reset-48": glyphs.undo,
            "icon-key-setting-48": glyphs.pad,
        }.items():
            self.save(self.hex_badge(48, glyph, 20, c["ink"], c["text"]), name)

        self.save(shape(32, 32, hexagon(16, 16, 16), c["accent"]), "header-badge")
        for name, glyph in {
            "settings": glyphs.gear, "display": glyphs.screen, "wifi": glyphs.wifi, "about": glyphs.info, "language": glyphs.planet,
            "apps": glyphs.spice, "favorites": glyphs.star, "recents": glyphs.hourglass, "games": glyphs.maw_small, "expert": glyphs.thopter,
            "search": glyphs.search,
        }.items():
            im = paste(blank(20, 20), draw_glyph(glyph, 18, c["accent_text"]), 10, 10)
            self.save(im, "header/" + name)

    def keyboard(self):
        c = self.c
        for name, w in (("01", 52), ("02", 112)):
            key = chamfer((1, 1, w - 1, 51), (9, 9, 3, 3))
            self.save(self.tile(w, 52, key, False), f"bg-btn-{name}-n")
            self.save(shape(w, 52, key, mix(c["panel"], c["border"], .5), c["accent"], 3), f"bg-btn-{name}-f")
        self.save(shape(592, 52, chamfer((0, 0, 592, 52), (3, 14, 3, 3)), c["text"]), "input")

    # -------------------------------------------------------------- events
    def events(self):
        """Full-screen pictures and overlays shown when something happens."""
        c, save = self.c, self.save
        save(scenes.splash(self.e, self.font), "extra/bootScreen", True)
        save(scenes.portrait(self.e), "extra/Screen_Off", True)
        dim = scenes.to_image(scenes.landscape(self.e, level=.55)).convert("RGBA")
        scenes.figures(dim, self.e)
        saving = self.medallion(dim, c["accent"])
        save(paste(saving, draw_glyph(glyphs.hourglass, 96, c["accent"]), 320, 176), "extra/Screen_Off_Save", True)
        # low battery is low water: a drop with a fifth left in it
        low = self.medallion(dim, c["danger"])
        drop = draw_glyph(glyphs.drop, 116, c["border"])
        paste(low, drop, 320, 176)
        left = draw_glyph(glyphs.drop, 116, c["danger"])
        left.paste((0, 0, 0, 0), (0, 0, 116, 84))
        save(paste(low, left, 320, 176), "extra/lowBat", True)
        for step in range(11):  # brightness: a wind trap filling with light
            im = shape(40, 369, chamfer((4, 4, 36, 365), (12, 12, 4, 4)), c["bar"], c["border"])
            if step:
                im.alpha_composite(shape(40, 369, chamfer((12, 330 - 30 * step, 28, 330), (5, 5, 2, 2)),
                                         gradient(40, 369, c["selection"], c["selection_end"])))
            save(paste(im, draw_glyph(glyphs.sun, 22, c["text"]), 20, 346), f"extra/lum{step}")
        for name, on in (("on", True), ("off", False)):
            im = shape(68, 48, chamfer((6, 11, 62, 37), (8, 8, 8, 8)), c["accent"] if on else c["border"])
            im.alpha_composite(shape(68, 48, hexagon(48 if on else 20, 24, 10), c["accent_text"] if on else c["text"]))
            save(im, f"extra/toggle-{name}")

    def medallion(self, scene, tint):
        im = scene.copy()
        im.alpha_composite(shape(640, 480, hexagon(320, 176, 98), self.c["bar"], tint, 4))
        return im

    # --------------------------------------------------------------- icons
    def icons(self):
        for name, (_, _, folder) in devices.CONSOLES.items():
            icon = devices.console_icon(name, self.c, self.font)
            self.save(icon, name, folder="icons")
            self.save(devices.header_icon(name, self.c, self.font), folder, folder="skin/header/consoles")
        for name in devices.APPS:
            self.save(devices.app_icon(name, self.c), name, folder="icons/app")

    def build(self):
        for step in (self.page, self.home, self.lists, self.grids, self.status, self.settings, self.keyboard, self.events, self.icons):
            step()
