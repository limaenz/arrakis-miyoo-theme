"""Every picture the menu and the RedOnion apps read from a theme.

The screen is a film frame: 640x360 of picture between two black bars, thin lines, wide capitals and nothing else.
"""

import os

import numpy as np
from PIL import Image

from . import devices, glyphs, machines
from .canvas import blank, draw_glyph, mix, paste, rgb, rgba, rounded, shape, to_image
from .inscriptions import inscription
from .plates import LUMA, background, crop, dim, picture, plate, wordmark

# home card: (plate, how close, where)
CARDS = {"recent": (1.0, .5, .5), "favorite": (1.0, .5, .5), "game": (1.12, .5, .5), "retroarch": (1.25, .5, .36), "app": (1.0, .5, .5), "setting": (1.0, .5, .5)}
SIGNS = {"recent": glyphs.hourglass, "favorite": glyphs.star, "game": glyphs.maw_small, "retroarch": glyphs.thopter, "app": glyphs.melange, "setting": glyphs.gear}


class Skin:
    def __init__(self, edition, root, font_path):
        self.e, self.c = edition, edition["colors"]
        self.root, self.font = root, font_path
        self.desert = edition["plates"] == "arrakis"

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
        w0, h0 = x1 - x0, y1 - y0
        t = np.linspace(0, 1, w0)[None, :, None] ** .8
        light = rgb(self.c["selection"]) * (1 - t) + rgb(self.c["selection_end"]) * t
        light = np.repeat(light, h0, 0)
        light = light * (1 + .10 * np.cos(np.linspace(-1, 1, h0) * 1.5)[:, None, None] - .06)     # a little rounder than flat
        near = np.exp(-np.arange(w0) / 26)[None, :, None] * .20                                      # the edge shines on the row
        light = light * (1 - near) + rgb(self.c["accent"]) * near
        if self.desert:
            # A long, low dune crest in the selection. Keep the lit edge clear of text.
            u = np.linspace(0, 1, w0)[None, :]
            v = np.linspace(0, 1, h0)[:, None]
            ridge = .9 - .24 * np.sin(5 * u + .7) - .27 * u
            glint = np.exp(-abs(v - ridge) * h0 / 2.6) * u ** 1.4
            light += (13 * glint - 7 * (v > ridge) * u)[..., None]
        im.paste(to_image(light).convert("RGBA"), (x0, y0))
        hair = np.zeros((1, w0, 4), "uint8")
        hair[..., :3] = rgb(mix(self.c["accent"], self.c["text"], .3))
        hair[0, :, 3] = 105 * np.clip(1 - np.arange(w0) / (w0 * .72), 0, 1) ** 1.3
        for y in (y0, y1 - 1):
            im.alpha_composite(Image.fromarray(hair, "RGBA"), (x0, y))
        im.paste(rgba(self.c["accent"]), (x0, y0, x0 + 3, y1))
        if self.desert and h0 >= 30:
            paste(im, shape(8, 12, [(0, 0), (8, 6), (0, 12)], self.c["accent"]), x0 + 6, (y0 + y1) // 2)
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
        # the black bars of a wide picture; along each edge runs a horizon, brightest where the title stands
        x = np.arange(640)
        glow = (.16 + .62 * np.exp(-((x - 40) / 210) ** 2))[:, None]
        line = rgb(c["bar"]) * (1 - glow) + rgb(mix(c["border"], c["accent"], .35)) * glow
        for name, row in (("bg-title", 59), ("tips-bar-bg", 0)):
            bar = np.broadcast_to(rgb(c["bar"]), (60, 640, 3)).copy()
            bar[row] = line if row else line[::-1] * .8 + rgb(c["bar"]) * .2
            save(to_image(bar), name, True)
        im = blank(164 if self.desert else 148, 42)
        if self.desert:
            paste(im, draw_glyph(glyphs.sunset, 28, c["accent"]), 16, 21)
        if self.desert and self.e["wordmark"] == "ARRAKIS":
            paste(im, self.signature(121, 13), 101, 21)
            save(im, "miyoo-topbar")
            return
        lines = self.e["wordmark"].split()
        size, y = (12, 14) if len(lines) == 1 else (9, 8)
        for line in lines[:2]:
            im.alpha_composite(wordmark(line, size, c["text"], self.font, .5), (40 if self.desert else 2, y))
            y += 15
        save(im, "miyoo-topbar")

    def signature(self, w, h):
        mark = blank(w, h, self.c["selection_text"])
        mark.putalpha(inscription("ARRAKIS", w, h))
        return mark

    def desert_card(self, still, name, on):
        """Frame a portrait above MainUI's two fixed label lines."""
        c = self.c
        left, top, bottom = (6, 12, 286) if on else (11, 30, 266)
        w, h = 156 - 2 * left, bottom - top
        # Anchor the moon and thumper at the top. Lift the distant figure clear of the Apps glyph.
        zoom = (1.24 if on else 1.11) if name == "app" else 1
        art = crop(still, w, h, zoom, y=1 if name == "app" else 0)
        # Keep the darker interiors and moons legible at the same exposure as the sky.
        gain = np.clip(180 / np.percentile(art @ LUMA, 98), 1, 1.55)
        art = (art - 16) * gain + 12
        if not on:
            art = dim(art, .68, .75)
        fade = np.clip((np.arange(top, bottom)[:, None, None] - 116) / 88, 0, 1)
        fade = fade ** 2 * (3 - 2 * fade)
        art = art * (1 - fade) + rgb(c["ink"]) * fade

        im = blank(156, 328)
        im.paste(picture(art), (left, top))
        edge = c["accent"] if on else mix(c["ink"], c["border"], .58)
        im.alpha_composite(rounded(156, 328, (left, top, 156 - left, bottom), 0, None, edge, 2 if on else 1))
        paste(im, draw_glyph(SIGNS[name], 23 if on else 20, c["accent"] if on else c["muted"]), 78, 188)
        if on:
            for start in (43, 87):
                im.paste(rgba(c["border"]), (start, 263, start + 26, 264))
            paste(im, shape(11, 11, [(5.5, 0), (11, 5.5), (5.5, 11), (0, 5.5)], c["accent"]), 78, 263)
        return im

    def home(self):
        """Six stills from the edition's film. The focused one is lit; the others wait at dusk."""
        c = self.c
        for name, (zoom, x, y) in CARDS.items():
            still = self.plate(name)
            if self.desert:
                for state in "nf":
                    self.save(self.desert_card(still, name, state == "f"), f"ic-{name}-{state}")
                continue
            still = still * np.clip(205 / np.percentile(still @ LUMA, 97), 1, 1.7)  # night shots still have to read at 132 pixels
            for state in "nf":
                on = state == "f"
                top, bottom = (16, 268) if on else (32, 254)
                h = bottom - top
                # the camera steps back when the card is not chosen: the change of size is the movement
                art = crop(still, 132, 252, zoom * (1.10 if on else 1.0), x, y)[(252 - h) // 2:][:h]
                art = art * 1.05 if on else dim(art, .60, .80)
                # the menu writes the name near the bottom edge
                down = np.clip((np.arange(h) + top - 148) / 70, 0, 1)[:, None, None] ** 1.2
                art = art * (1 - .88 * down) + rgb(c["ink"]) * .88 * down
                y0, x0 = np.mgrid[0:h, 0:132]
                spot = .55 * np.exp(-(((x0 - 65.5) / 17) ** 2 + ((y0 + top - 188) / 17) ** 2) ** 1.5)[..., None]  # so that the sign reads on any picture
                art = art * (1 - spot) + rgb(c["ink"]) * spot
                if on:  # light from below the name, as from a door
                    lit = np.exp(-(((x0 - 65.5) / 58) ** 2) - (((h - y0) / 30) ** 2))[..., None] * .30
                    art = art * (1 - lit) + rgb(c["accent"]) * lit * .8
                im = blank(156, 328)
                if on:  # and a little of it falls outside the frame
                    y0, x0 = np.mgrid[0:328, 0:156]
                    out = np.hypot(np.clip(np.abs(x0 - 77.5) - 60, 0, None) / 9, np.clip(np.abs(y0 - bottom + 4), 0, None) / 13)
                    halo = np.zeros((328, 156, 4), "uint8")
                    halo[..., :3], halo[..., 3] = rgb(c["accent"]), np.clip(78 * np.exp(-out ** 2), 0, 255)
                    im = Image.fromarray(halo, "RGBA")
                im.paste(picture(art), (12, top))
                sign = draw_glyph(SIGNS[name], 20 if on else 18, c["text"] if on else c["muted"])
                paste(im, sign, 78, 188)
                if on:
                    im.alpha_composite(rounded(156, 328, (12, top, 144, bottom), 0, None, mix(c["ink"], c["text"], .55), 1))
                    im.paste(rgba(c["accent"]), (12, bottom - 3, 144, bottom))
                else:
                    im.alpha_composite(rounded(156, 328, (12, top, 144, bottom), 0, None, mix(c["ink"], c["muted"], .28), 1))
                self.save(im, f"ic-{name}-{state}")
        self.save(rounded(24, 14, (1, 5, 23, 9) if self.desert else (1, 6, 23, 8), 0, c["accent"]), "dot-a")
        self.save(rounded(24, 14, (7, 6, 17, 8), 0, c["border"]), "dot-n")

    def lists(self):
        c, save = self.c, self.save
        # Settings and Apps start at y=62. Leave air above the footer at y=420.
        save(self.bar(640, 60, (0, 3, 640, 57)), "bg-list-s")
        save(self.bar(640, 90, (0, 3, 640, 87)), "bg-list-l")
        for rows in range(6, 21):  # one bar per row count the user can choose
            h = 360 // rows
            gap = 2 if h >= 45 else 0
            save(self.bar(640, h, (0, gap, 640, h - gap)), f"bg-list-s_{rows}")
        save(paste(blank(60, 60), draw_glyph(glyphs.folder, 28, c["text"]), 30, 30), "icon-folder")
        save(blank(1, 60), "icon-game")
        save(draw_glyph(glyphs.star, 24, c["accent"]).resize((28, 28), Image.LANCZOS), "ic-favorite-mark")
        save(blank(640, 4), "div-line-h")
        save(blank(4, 360), "div-line-v-01")
        pane = np.zeros((420, 250, 4), "uint8")  # behind a cover: the picture sinks into shadow
        pane[..., :3], pane[..., 3] = rgb(c["ink"]), 235 * np.clip(np.arange(250) / 60, 0, 1) ** .8
        save(Image.fromarray(pane, "RGBA"), "preview-bg")
        # a game without a cover shows the empty desert
        cover = blank(212, 304)
        cover.paste(picture(dim(crop(self.plate("favorite"), 200, 292), .5, .8)), (6, 6))
        cover.alpha_composite(self.frame(212, 304, (6, 6, 206, 298)))
        save(cover, "thumb-default")
        empty = blank(208, 62)
        if self.desert:
            for start in (18, 139):
                empty.paste(rgba(c["border"]), (start, 38, start + 51, 39))
            paste(empty, draw_glyph(glyphs.sunset, 46, c["accent"]), 104, 31)
        else:
            paste(empty, draw_glyph(glyphs.dune, 44, c["muted"]), 104, 31)
        save(empty, "Empty")

    def tile(self, w, h, box):
        """A niche lit from below: dark at the top, warm at the foot, with bright corners."""
        c = self.c
        x0, y0, x1, y1 = box
        v = np.linspace(0, 1, y1 - y0)[:, None, None]
        u = np.linspace(-1, 1, x1 - x0)[None, :, None]
        glow = np.clip(.10 + .55 * v ** 1.6 + .35 * v ** 6 * (1 - u ** 2), 0, 1)
        im = blank(w, h)
        im.paste(to_image(rgb(c["ink"]) * (1 - glow) + rgb(c["selection"]) * glow).convert("RGBA"), (x0, y0))
        if self.desert:
            im.alpha_composite(rounded(w, h, box, 0, None, c["accent"], 2))
            return im
        im.alpha_composite(rounded(w, h, box, 0, None, mix(c["selection"], c["text"], .22), 1))
        for cx, sx in ((x0, 1), (x1 - 1, -1)):
            for cy, sy in ((y0, 1), (y1 - 1, -1)):
                im.paste(rgba(c["text"]), (min(cx, cx + 9 * sx), cy, max(cx, cx + 9 * sx) + 1, cy + 1))
                im.paste(rgba(c["text"]), (cx, min(cy, cy + 9 * sy), cx + 1, max(cy, cy + 9 * sy) + 1))
        im.paste(rgba(c["accent"]), (x0 + 1, y1 - 3, x1 - 1, y1))
        return im

    def grids(self):
        c, save = self.c, self.save
        # MainUI offsets both grid highlights by (+2, +2), but centres text
        # on the original cell. Compensate inside the fixed-size PNGs.
        save(self.tile(154, 170, (0, 4, 152, 166)), "bg-game-item-f")
        save(blank(154, 170), "bg-game-item-n")
        save(self.tile(214, 120, (3, 2, 206, 114)), "bg-ra-list-item")
        self.popups()
        save(self.frame(640, 330, (70, 10, 570, 320), c["panel"]), "pop-bg")
        save(self.tile(232, 68, (2, 2, 230, 66)), "bg-button-f")

    def popups(self):
        # The highlight is blitted over the panel, at (0, row * 60).
        # Both the rail and the arrow must stay inside the transparent gutter.
        c = self.c
        width, row_height, inset = 385, 60, 5
        self.save(self.bar(width, row_height, (inset, inset, width - inset, row_height - inset)), "bg-list-popup-s")
        for rows in range(1, 7):
            h = row_height * rows
            panel = rounded(width, h, (0, 0, width, h), 0, c["panel"], c["border"], 2)
            if self.desert:
                sky = dim(crop(self.plate("background"), width - 4, h - 4), .18, .42)
                panel.paste(picture(sky + rgb(c["ink"]) * .85), (2, 2))
                for row in range(1, rows):
                    y = row * row_height
                    panel.paste(rgba(mix(c["panel"], c["border"], .38)), (20, y, width - 20, y + 1))
            self.save(panel, f"bg-pop-menu-{rows}")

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
            if self.desert:
                icon = rounded(48, 48, (4, 4, 44, 44), 20, c["ink"], c["border"], 1)
                paste(icon, draw_glyph(glyph, 23, c["accent"]), 24, 24)
            else:
                icon = paste(blank(48, 48), draw_glyph(glyph, 26, c["text"]), 24, 24)
            self.save(icon, name)

        self.save(rounded(32, 32, (1, 1, 31, 31), 15, None, c["border"], 1.4), "header-badge")
        for name, glyph in {
            "settings": glyphs.gear, "display": glyphs.screen, "wifi": glyphs.wifi, "about": glyphs.info, "language": glyphs.planet,
            "apps": glyphs.melange, "favorites": glyphs.star, "recents": glyphs.hourglass, "games": glyphs.maw_small, "expert": glyphs.thopter,
            "search": glyphs.search,
        }.items():
            self.save(paste(blank(20, 20), draw_glyph(glyph, 16, c["text"]), 10, 10), "header/" + name)

    def keyboard(self):
        c = self.c
        for name, w in (("01", 52), ("02", 112)):
            self.save(rounded(w, 52, (1, 1, w - 1, 51), 2, c["panel"], mix(c["panel"], c["border"], .6), 1.2), f"bg-btn-{name}-n")
            key = rounded(w, 52, (1, 1, w - 1, 51), 2, c["selection"], c["accent"], 2.2)
            if self.desert:
                key.paste(rgba(c["accent"]), (w // 2 - 9, 45, w // 2 + 9, 47))
            self.save(key, f"bg-btn-{name}-f")
        field = rounded(592, 52, (0, 0, 592, 52), 2, mix(c["muted"], c["text"], .35), c["accent"], 2)
        self.save(field, "input")
        t, m = c["text"], c["muted"]

        def word(text, height, tint, w, h, x=None, spacing=.10):
            art = wordmark(text, height, tint, self.font, spacing)
            return paste(blank(w, h), art, w / 2 if x is None else x, h / 2)
        self.save(word("OK", 14, c["accent"], 54, 26, 35, .16), "icon-OK")       # the menu keeps 14 px free on the right of these two
        space = blank(36, 8)
        for box in ((14, 1, 15, 7), (14, 6, 36, 7), (35, 1, 36, 7)):
            space.paste(rgba(t), box)
        self.save(space, "icon-space")
        self.save(word("ABC", 11, t, 36, 36), "icon-abc")
        self.save(word("#+=", 11, t, 32, 32), "icon-character")
        self.save(draw_glyph(glyphs.shift, 22, t).crop((0, 1, 22, 21)), "icon-shift")
        self.save(draw_glyph(glyphs.shifted, 22, c["accent"]).crop((0, 1, 22, 21)), "icon-shift-active")
        self.save(paste(blank(32, 32), draw_glyph(glyphs.backspace, 27, t), 16, 16), "icon-delete")
        for name in ("L2", "R2"):
            self.save(word(name, 8, m, 24, 24), "icon-" + name)
        ring = rounded(24, 24, (4, 4, 20, 20), 8, None, m, 1.2)
        self.save(paste(ring, draw_glyph(glyphs.letter("Y"), 9, m), 12, 12), "icon-y")
        # the four digits over a game's cover, and the dot of a running search
        digits = blank(90, 14)
        for k in range(10):
            paste(digits, wordmark(str(k), 10, c["accent"], self.font, 0), 9 * k + 4.5, 7)
        self.save(digits, "list-num")
        self.save(rounded(44, 24, (0, 0, 44, 24), 0, c["bar"], c["border"], 1), "num-bg")
        self.save(rounded(8, 8, (1, 1, 7, 7), 3, c["accent"]), "progress-dot")

    # -------------------------------------------------------------- events
    def events(self):
        """Full-screen pictures and overlays shown when something happens."""
        c, save = self.c, self.save
        boot = self.plate("boot").copy()
        top = np.clip(1 - np.arange(480) / 150, 0, 1)[:, None, None] * .45  # shade behind the title
        boot = picture(boot * (1 - top) + rgb(c["ink"]) * top)
        if self.desert and self.e["wordmark"] == "ARRAKIS":
            title = self.signature(320, 32)
            paste(boot, draw_glyph(devices.eclipse, 14, c["accent"]), 320, 89)
            for x in (265, 334):
                boot.paste(rgba(c["accent"]), (x, 89, x + 41, 90))
        else:
            title = wordmark(self.e["wordmark"], 24 if len(self.e["wordmark"]) < 9 else 18, "#FFFFFF", self.font, 1.15)
        save(paste(boot, title, 320, 52), "extra/bootScreen", True)
        save(picture(self.plate("off")), "extra/Screen_Off", True)
        saving = self.plate("save")
        behind = np.median(saving[38:82, 556:600] @ LUMA)
        sign = draw_glyph(glyphs.hourglass, 44, c["ink"] if behind > 120 else "#FFFFFF")  # dark on a bright sky, white on a dark one
        save(paste(picture(saving), sign, 578, 60), "extra/Screen_Off_Save", True)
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
        if self.desert:
            # The water metaphor alone is easily mistaken for a saving screen.
            low.alpha_composite(rounded(640, 480, (294, 402, 344, 428), 4, c["ink"], c["text"], 2))
            low.alpha_composite(rounded(640, 480, (346, 410, 350, 420), 1, c["text"]))
            low.alpha_composite(rounded(640, 480, (299, 407, 306, 423), 1, c["danger"]))
        save(low, "extra/lowBat", True)
        for step in range(11):
            im = rounded(40, 369, (2, 2, 38, 367), 2, c["bar"], c["border"], 1.2)
            im.alpha_composite(rounded(40, 369, (18, 24, 22, 330), 0, c["border"]))
            if self.desert:
                im.paste(rgba(c["bar"]), (16, 23, 24, 331))
                for tick in range(10):
                    y = 330 - 31 * tick
                    im.paste(rgba(c["accent"] if tick < step else c["border"]), (16, y - 26, 24, y))
            elif step:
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
            self.save(devices.console_icon(name, self.e), name, folder="icons")
            self.save(devices.header_icon(name, self.c), folder, folder="skin/header/consoles")
            self.save(devices.poster(name, self.e, self.font), folder, True, "consoles")
            self.save(devices.small(name, self.e), folder, True, "consoles/small-src")
        self.save(devices.poster("allgames", self.e, self.font), "_default", True, "consoles")
        self.save(devices.small("allgames", self.e), "_default", True, "consoles/small-src")
        for name, (relic, _, _, folders) in machines.EXPERT.items():
            self.save(devices.expert_tile(name, self.e, self.font), name, folder="icons/rapp")
            for folder in folders:
                self.save(devices.header_icon(relic, self.c), folder, folder="skin/header/consoles/expert")
        for name in devices.APPS:
            self.save(devices.app_icon(name, self.c), name, True, "icons/app")

    def build(self):
        for step in (self.page, self.home, self.lists, self.grids, self.status, self.settings, self.keyboard, self.events, self.icons):
            step()
