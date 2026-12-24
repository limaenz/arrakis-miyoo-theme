"""Console and app icons: a frieze. Each machine is carved in relief on a slab of the edition's stone.

The families below draw flat shapes; the "colour" they pass is a height, and relief.py lights the result.
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import glyphs
from .canvas import blank, draw_glyph
from .relief import K, carve, soft

W, H = 120, 130  # size of a console icon
BASE, CUT, GLASS, SIDE, BODY, RAISED = 1.0, 1.35, 1.45, 1.75, 2.0, 2.45  # heights


class Sheet:
    """A drawing surface of 120x130 units on which later shapes replace earlier ones."""

    def __init__(self, font_path, plain=False):
        self.font_path, self.plain = font_path, plain  # plain: no engraved code, for small sizes
        self.im = Image.new("F", (W * K, H * K), BASE if not plain else 0.0)
        self.d = ImageDraw.Draw(self.im)

    def box(self, x0, y0, x1, y1, r=6, fill=BODY, line=3):
        at = [v * K for v in (x0, y0, x1, y1)]
        self.d.rounded_rectangle(at, r * K, fill=fill, outline=fill - .32 if line else None, width=int(line * K * .6))

    def poly(self, *points, fill=BODY, line=3):
        points = [(x * K, y * K) for x, y in points]
        self.d.polygon(points, fill=fill)
        if line:
            self.d.line(points + points[:2], fill=fill - .32, width=int(line * K * .6), joint="curve")

    def disc(self, x, y, r, fill=CUT, line=0):
        self.d.ellipse([v * K for v in (x - r, y - r, x + r, y + r)], fill=fill)

    def stroke(self, *points, w=3, fill=CUT):
        self.d.line([(x * K, y * K) for x, y in points], fill=fill, width=w * K, joint="curve")

    def cross(self, x, y, r=8, w=6):
        self.stroke((x - r, y), (x + r, y), w=w, fill=RAISED)
        self.stroke((x, y - r), (x, y + r), w=w, fill=RAISED)

    def screen(self, x0, y0, x1, y1, code=""):
        self.box(x0, y0, x1, y1, 3, GLASS, 0)
        if code and not self.plain:
            self.text((x0 + x1) / 2, (y0 + y1) / 2, code, x1 - x0 - 8, 15, BODY + .1)

    def text(self, x, y, code, width, height, level):
        size = 24
        while size > 7:
            font = ImageFont.truetype(self.font_path, size * K)
            a, b, c, d = font.getbbox(code, anchor="mm")
            if c - a <= width * K and d - b <= height * K:
                break
            size -= 1
        self.d.text((x * K, y * K - (b + d) / 2), code, font=font, fill=level, anchor="mm")

    def glyph(self, fn, x, y, size, level=BODY + .2):
        art = draw_glyph(fn, size * K, "#FFFFFF").getchannel("A")
        self.im.paste(level, (round((x - size / 2) * K), round((y - size / 2) * K)), art.point(lambda v: 255 if v > 127 else 0))

    def height(self):
        return np.asarray(self.im)


def slab(height):
    """Round off the edges of the stone."""
    h, w = height.shape
    y, x = np.mgrid[0:h, 0:w]
    border = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / K
    return (height - np.clip((1.8 - border) / 1.8, 0, 1) ** 2 * .8) / 2


def worn(height):
    """The ground stays dark with age; what stands out is polished by hands and sand."""
    return -.62 + 1.25 * np.clip((soft(height, 1.2) - BASE - .1) / (BODY - BASE), 0, 1.25)


# ---------------------------------------------------------------- families
def upright(s, code, buttons=2):
    s.box(30, 8, 90, 122, 9)
    s.screen(38, 18, 82, 58, code)
    s.cross(48, 80)
    s.disc(76, 76, 5, RAISED, 1)
    if buttons > 1:
        s.disc(66, 86, 5, RAISED, 1)
    s.stroke((52, 104), (60, 101), w=3)
    s.stroke((62, 104), (70, 101), w=3)


def wide(s, code):
    s.box(4, 34, 116, 96, 20)
    s.screen(34, 43, 86, 87, code)
    s.cross(19, 62, 7, 5)
    s.disc(103, 57, 5, RAISED, 1)
    s.disc(96, 70, 5, RAISED, 1)


def clamshell(s, code):
    s.box(18, 10, 102, 64, 7)
    s.screen(32, 18, 88, 56, code)
    s.box(18, 64, 102, 120, 7)
    s.screen(40, 73, 80, 109)
    s.cross(29, 88, 6, 4)
    s.disc(91, 88, 5, RAISED, 1)


def tag(s, code):
    """The code engraved under a controller."""
    if not s.plain:
        s.text(60, 110, code, 76, 12, BODY)


def brick(s, code):
    s.box(6, 36, 114, 88, 5)
    s.box(12, 48, 108, 80, 3, SIDE, 0)
    s.cross(28, 64)
    s.box(48, 68, 58, 73, 2, CUT, 0)
    s.box(62, 68, 72, 73, 2, CUT, 0)
    s.disc(84, 66, 6, RAISED, 2)
    s.disc(99, 66, 6, RAISED, 2)
    tag(s, code)


def round_pad(s, code, buttons=4):
    s.disc(32, 58, 27, BODY, 3)
    s.disc(88, 58, 27, BODY, 3)
    s.box(32, 34, 88, 72, 1, BODY, 0)
    s.stroke((34, 32.5), (86, 32.5))
    s.stroke((50, 73), (70, 73))
    s.cross(32, 58)
    spots = ((88, 47), (99, 58), (88, 69), (77, 58))[:buttons] if buttons == 4 else ((78, 64), (89, 57), (100, 50))
    for x, y in spots:
        s.disc(x, y, 5, RAISED, 1)
    s.stroke((52, 56), (57, 52), w=3)
    s.stroke((62, 56), (67, 52), w=3)
    tag(s, code)


def grips(s, code):
    s.poly((20, 32), (100, 32), (112, 48), (116, 90), (102, 94), (86, 74), (34, 74), (18, 94), (4, 90), (8, 48))
    s.cross(30, 52)
    for x, y in ((90, 43), (99, 52), (90, 61), (81, 52)):
        s.disc(x, y, 4, RAISED, 1)
    s.disc(48, 66, 7, SIDE, 2)
    s.disc(72, 66, 7, SIDE, 2)
    tag(s, code)


def joystick(s, code):
    s.disc(60, 18, 12, RAISED, 3)
    s.box(55, 28, 65, 66, 2)
    s.poly((26, 64), (94, 64), (106, 92), (14, 92))
    s.disc(34, 76, 6, RAISED, 2)
    tag(s, code)


def keypad(s, code):
    s.box(38, 4, 82, 94, 8)
    s.disc(60, 24, 13, SIDE, 3)
    for y in (50, 63, 76):
        for x in (48, 60, 72):
            s.box(x - 4, y - 4, x + 4, y + 4, 1, CUT, 0)
    tag(s, code)


def cabinet(s, code):
    s.poly((30, 6), (90, 6), (90, 60), (100, 74), (94, 124), (26, 124), (20, 74), (30, 60))
    s.box(35, 11, 85, 24, 2, RAISED, 2)
    s.screen(37, 29, 83, 60, code)
    s.poly((30, 62), (90, 62), (99, 74), (21, 74), fill=SIDE, line=2)
    s.disc(44, 66, 4, RAISED, 1)
    for x in (62, 71, 80):
        s.disc(x, 68, 2.5, RAISED, 0)
    s.box(50, 88, 70, 108, 2, CUT, 0)


def stick(s, code):
    s.box(6, 52, 114, 94, 6)
    s.box(33, 34, 39, 66, 2, SIDE, 2)
    s.disc(36, 28, 11, RAISED, 3)
    for x, y in ((62, 74), (76, 68), (90, 66), (103, 68)):
        s.disc(x, y, 5.5, RAISED, 2)
    tag(s, code)


def computer(s, code):
    s.box(26, 8, 94, 70, 6)
    s.screen(34, 16, 86, 60, code)
    s.poly((14, 78), (106, 78), (116, 118), (4, 118))
    for row, y in enumerate((87, 97)):
        s.stroke((22 - row * 3, y), (98 + row * 3, y), w=5)
    s.stroke((36, 108), (84, 108), w=5)


def disc_drive(s, code):
    s.disc(60, 48, 42, BODY, 3)
    s.disc(60, 48, 32, SIDE, 0)
    s.poly((60, 48), (84, 18), (97, 32), fill=RAISED, line=0)
    s.disc(60, 48, 14, BODY, 3)
    s.disc(60, 48, 4)
    tag(s, code)


def cartridge(s, code):
    s.poly((22, 10), (98, 10), (98, 104), (88, 104), (88, 120), (32, 120), (32, 104), (22, 104))
    s.screen(32, 22, 88, 72, code)
    for x in (42, 54, 66, 78):
        s.stroke((x, 108), (x, 116), w=4)
    for y in (82, 90):
        s.stroke((36, y), (84, y), w=2)


def visor(s, code):
    s.box(8, 14, 112, 66, 10, RAISED)
    s.box(18, 26, 54, 54, 5, CUT, 0)
    s.box(66, 26, 102, 54, 5, CUT, 0)
    s.poly((52, 66), (68, 66), (82, 92), (38, 92))
    tag(s, code)


def quad(s, code):
    """A palm-sized watch-like handheld."""
    s.box(12, 26, 108, 100, 12)
    s.screen(36, 38, 84, 80, code)
    s.disc(24, 62, 6, RAISED, 2)
    s.disc(96, 62, 6, RAISED, 2)
    s.stroke((44, 90), (76, 90), w=3)


def sign(glyph):
    def draw(s, code):
        s.glyph(glyph, 60, 52, 78)
    return draw


# icon file name: (family, engraved code, folders under Emu/ that use it)
CONSOLES = {
    "32X": (grips, "32X", "thirtytwox"), "5200": (keypad, "5200", "fiftytwohundred"), "7800": (joystick, "7800", "seventyeighthundred"),
    "allgames": (sign(glyphs.spice), "", "allgames"), "amiga": (computer, "AMI", "amiga"), "arcade": (cabinet, "ARC", "arcade"),
    "atari": (joystick, "2600", "atari"), "atarist": (computer, "ST", "atarist"), "c64": (computer, "C64", "commodore"),
    "col": (keypad, "COL", "coleco"), "cpc": (computer, "CPC", "cpc"), "cps1": (cabinet, "CP1", "cps1"), "cps2": (cabinet, "CP2", "cps2"),
    "cps3": (cabinet, "CP3", "cps3"), "dos": (computer, "DOS", "dos"), "fairchild": (keypad, "CHF", "fairchild"), "fc": (brick, "FC", "fc"),
    "fds": (brick, "FDS", "fds"), "gametank": (round_pad, "TANK", "gametank"), "gb": (upright, "GB", "gb"), "gba": (wide, "GBA", "gba"),
    "gbc": (upright, "GBC", "gbc"), "gg": (wide, "GG", "gg"), "gw": (clamshell, "G&W", "gw"), "itv": (keypad, "ITV", "intellivision"),
    "lynx": (wide, "LYNX", "lynx"), "md": (grips, "MD", "md"), "megaduck": (upright, "DUCK", "megaduck"), "ms": (brick, "MS", "ms"),
    "msx": (computer, "MSX", "msx"), "nds": (clamshell, "NDS", "nds"), "neocd": (disc_drive, "NEO CD", "neocd"),
    "neogeo": (stick, "NEO", "neogeo"), "ngp": (quad, "NGP", "ngp"), "ody": (joystick, "ODY", "odyssey"), "pce": (brick, "PCE", "pce"),
    "pcecd": (disc_drive, "PCE CD", "pcecd"), "pico": (cartridge, "P8", "pico"), "poke": (quad, "MINI", "poke"),
    "ports": (cartridge, "PORT", "ports"), "ps": (grips, "PS", "psx"), "satella": (disc_drive, "BS-X", "satellaview"),
    "saturn": (round_pad, "SAT", "saturn"), "scummvm": (computer, "SCU", "scummvm"), "search": (sign(glyphs.search), "", "search"),
    "segacd": (disc_drive, "SEGA CD", "segacd"), "segasgone": (brick, "SG", "segasgone"), "sfc": (round_pad, "SFC", "sfc"),
    "sgb": (cartridge, "SGB", "sgb"), "sgfx": (brick, "SGX", "sgfx"), "sufami": (cartridge, "SUFA", "sufami"),
    "supervision": (upright, "SV", "supervision"), "tic": (computer, "TIC", "tic"), "vb": (visor, "VB", "vb"),
    "vdp": (keypad, "VDP", "videopac"), "vectrex": (cabinet, "VEC", "vectrex"), "ws": (quad, "WS", "ws"), "zxs": (computer, "ZX", "zxs"),
}

APPS = {
    "activity": glyphs.chart, "advancemenu": glyphs.cabinet, "audiotune": glyphs.sliders, "backup": glyphs.archive,
    "battery_monitor": glyphs.battery, "buttonlab": glyphs.pad, "clock": glyphs.clock, "commander": glyphs.folder, "dice": glyphs.die,
    "displaycal": glyphs.sun, "display": glyphs.screen, "ereader": glyphs.book, "expert": glyphs.thopter, "ffplay": glyphs.play,
    "filebrowser": glyphs.folder, "gallery": glyphs.picture, "gameswitcher": glyphs.swap, "guest_off": glyphs.hood,
    "guest_on": glyphs.hood, "kidsmode": glyphs.mouse, "manual": glyphs.info, "minicinema": glyphs.play, "mixtape": glyphs.note,
    "music": glyphs.note, "otaupdate": glyphs.download, "pacman": glyphs.archive, "pdf": glyphs.book, "redamp": glyphs.headphones,
    "redonion_ota": glyphs.download, "retroarch": glyphs.maw_small, "sdcarddoctor": glyphs.card, "search": glyphs.search,
    "terminal": glyphs.terminal, "themes": glyphs.dune, "tweaks_advanced": glyphs.gear, "tweaks_icons": glyphs.spice,
    "tweaks_menu_button": glyphs.pad, "tweaks_network": glyphs.wifi, "tweaks": glyphs.wrench, "tweaks_system": glyphs.gear,
    "tweaks_tools": glyphs.wrench, "tweaks_user_interface": glyphs.screen,
}


def console_icon(name, colors, font_path):
    """120x130. The menu writes the console's name over the last 25 rows, so the slab ends above them."""
    family, code, _ = CONSOLES[name]
    sheet = Sheet(font_path)
    family(sheet, code)
    size = (100, 104)
    art = Image.fromarray(sheet.height()).resize((round(92 * K * .92), round(100 * K * .92)), Image.BILINEAR)
    field = Image.new("F", (size[0] * K, size[1] * K), BASE)
    field.paste(art, ((field.width - art.width) // 2, (field.height - art.height) // 2))
    im = blank(W, H)
    height = np.asarray(field)
    im.alpha_composite(carve(slab(height), colors["stone"], size, paint=worn(height)), (10, 1))
    return im


def header_icon(name, colors, font_path):
    """32x32, for the header of a console's game list: the machine alone, without its slab."""
    family, _, _ = CONSOLES[name]
    sheet = Sheet(font_path, plain=True)
    family(sheet, "")
    height = sheet.height()
    rows, cols = np.nonzero(height > 0)
    height = height[rows.min():rows.max() + 1, cols.min():cols.max() + 1]
    scale = 32 / max(height.shape)
    size = max(1, round(height.shape[1] * scale)), max(1, round(height.shape[0] * scale))
    art = carve(np.maximum(height, .8) / 2, colors["text"], size, alpha=(height > 0).astype(float), tone=0, rough=0, light=2.6)
    im = blank(32, 32)
    im.alpha_composite(art, ((32 - art.width) // 2, (32 - art.height) // 2))
    return im


def app_icon(name, colors):
    """74x74: a sign cut in a small slab. It is painted, because the detail is finer than on the consoles."""
    field = Image.new("F", (74 * K, 74 * K), BASE)
    art = draw_glyph(APPS[name], 42 * K, "#FFFFFF").getchannel("A")
    sign_on = Image.new("L", field.size)
    sign_on.paste(art, (16 * K, 16 * K))
    cover = np.asarray(sign_on) / 255
    height = slab(np.asarray(field) + cover * .8)
    lit = 2.1 if name != "guest_off" else .5
    return carve(height, colors["stone"], (74, 74), paint=cover * lit - .62)
