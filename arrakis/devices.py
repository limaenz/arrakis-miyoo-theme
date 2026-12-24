"""Console and app icons, drawn from scratch: bone-coloured hardware with a dark outline.

The outline keeps every icon readable on the dark page and on the light selection tile.
"""

from PIL import Image, ImageDraw, ImageFont

from . import glyphs
from .canvas import S, blank, hexagon, draw_glyph, mix, paste, rgba, shape

W, H = 120, 130  # size of a console icon


class Sheet:
    """A 120x130 drawing surface with outlined shapes."""

    def __init__(self, colors, font_path, plain=False):
        self.c, self.font_path, self.plain = colors, font_path, plain  # plain: no engraved code, for small sizes
        self.im = Image.new("RGBA", (W * S, H * S), rgba(colors["ink"])[:3] + (0,))
        self.d = ImageDraw.Draw(self.im)
        self.body = mix(colors["text"], colors["sand_lit"], .12)
        self.side = mix(colors["text"], colors["sand_dark"], .42)
        self.glass = mix(colors["ink"], colors["accent"], .28)

    def box(self, x0, y0, x1, y1, r=6, fill=None, line=3):
        self.d.rounded_rectangle([v * S for v in (x0, y0, x1, y1)], r * S, fill=rgba(fill or self.body),
                                 outline=rgba(self.c["ink"]) if line else None, width=line * S)

    def poly(self, *points, fill=None, line=3):
        points = [(x * S, y * S) for x, y in points]
        self.d.polygon(points, fill=rgba(fill or self.body))
        if line:
            self.d.line(points + points[:2], fill=rgba(self.c["ink"]), width=line * S, joint="curve")

    def disc(self, x, y, r, fill=None, line=0):
        self.d.ellipse([v * S for v in (x - r, y - r, x + r, y + r)], fill=rgba(fill or self.c["ink"]),
                       outline=rgba(self.c["ink"]) if line else None, width=line * S)

    def stroke(self, *points, w=3, fill=None):
        self.d.line([(x * S, y * S) for x, y in points], fill=rgba(fill or self.c["ink"]), width=w * S, joint="curve")

    def cross(self, x, y, r=8, w=6):
        self.stroke((x - r, y), (x + r, y), w=w)
        self.stroke((x, y - r), (x, y + r), w=w)

    def screen(self, x0, y0, x1, y1, code=""):
        self.box(x0, y0, x1, y1, 3, self.glass, 2)
        if code and not self.plain:
            self.text((x0 + x1) / 2, (y0 + y1) / 2, code, x1 - x0 - 6, y1 - y0 - 6, self.c["accent"])

    def text(self, x, y, code, width, height, color):
        size = 22
        while size > 7:
            font = ImageFont.truetype(self.font_path, size * S)
            a, b, c, d = font.getbbox(code, anchor="mm")
            if c - a <= width * S and d - b <= height * S:
                break
            size -= 1
        self.d.text((x * S, y * S - (b + d) / 2), code, font=font, fill=rgba(color), anchor="mm")


# ---------------------------------------------------------------- families
def upright(s, code, buttons=2):
    s.box(30, 8, 90, 122, 9)
    s.screen(38, 18, 82, 58, code)
    s.cross(48, 80)
    s.disc(76, 76, 5, s.c["accent"], 1)
    if buttons > 1:
        s.disc(66, 86, 5, s.c["accent"], 1)
    s.stroke((52, 104), (60, 101), w=3)
    s.stroke((62, 104), (70, 101), w=3)


def wide(s, code):
    s.box(4, 34, 116, 96, 20)
    s.screen(34, 43, 86, 87, code)
    s.cross(19, 62, 7, 5)
    s.disc(103, 57, 5, s.c["accent"], 1)
    s.disc(96, 70, 5, s.c["accent"], 1)


def clamshell(s, code):
    s.box(18, 10, 102, 64, 7)
    s.screen(32, 18, 88, 56, code)
    s.box(18, 64, 102, 120, 7)
    s.screen(40, 73, 80, 109)
    s.cross(29, 88, 6, 4)
    s.disc(91, 88, 5, s.c["accent"], 1)


def tag(s, code):
    """The code engraved under a controller."""
    if s.plain:
        return
    s.box(26, 98, 94, 122, 5, s.glass, 2)
    s.text(60, 110, code, 60, 14, s.c["accent"])


def brick(s, code):
    s.box(6, 36, 114, 88, 5)
    s.box(12, 48, 108, 80, 3, s.side, 0)
    s.cross(28, 64)
    s.box(48, 68, 58, 73, 2, s.c["ink"], 0)
    s.box(62, 68, 72, 73, 2, s.c["ink"], 0)
    s.disc(84, 66, 6, s.c["accent"], 2)
    s.disc(99, 66, 6, s.c["accent"], 2)
    tag(s, code)


def round_pad(s, code, buttons=4):
    s.disc(32, 58, 27, s.body, 3)
    s.disc(88, 58, 27, s.body, 3)
    s.box(32, 34, 88, 72, 1, s.body, 0)
    s.stroke((34, 32.5), (86, 32.5))
    s.stroke((50, 73), (70, 73))
    s.cross(32, 58)
    spots = ((88, 47), (99, 58), (88, 69), (77, 58))[:buttons] if buttons == 4 else ((78, 64), (89, 57), (100, 50))
    for x, y in spots:
        s.disc(x, y, 5, s.c["accent"], 1)
    s.stroke((52, 56), (57, 52), w=3)
    s.stroke((62, 56), (67, 52), w=3)
    tag(s, code)


def grips(s, code):
    s.poly((20, 32), (100, 32), (112, 48), (116, 90), (102, 94), (86, 74), (34, 74), (18, 94), (4, 90), (8, 48))
    s.cross(30, 52)
    for x, y in ((90, 43), (99, 52), (90, 61), (81, 52)):
        s.disc(x, y, 4, s.c["accent"], 1)
    s.disc(48, 66, 7, s.side, 2)
    s.disc(72, 66, 7, s.side, 2)
    tag(s, code)


def joystick(s, code):
    s.disc(60, 18, 12, s.c["accent"], 3)
    s.box(55, 28, 65, 66, 2)
    s.poly((26, 64), (94, 64), (106, 92), (14, 92))
    s.disc(34, 76, 6, s.c["danger"], 2)
    tag(s, code)


def keypad(s, code):
    s.box(38, 4, 82, 94, 8)
    s.disc(60, 24, 13, s.side, 3)
    for y in (50, 63, 76):
        for x in (48, 60, 72):
            s.box(x - 4, y - 4, x + 4, y + 4, 1, s.c["ink"], 0)
    tag(s, code)


def cabinet(s, code):
    s.poly((30, 6), (90, 6), (90, 60), (100, 74), (94, 124), (26, 124), (20, 74), (30, 60))
    s.box(35, 11, 85, 24, 2, s.c["accent"], 2)
    s.screen(37, 29, 83, 60, code)
    s.poly((30, 62), (90, 62), (99, 74), (21, 74), fill=s.side, line=2)
    s.disc(44, 66, 4, s.c["danger"], 1)
    for x in (62, 71, 80):
        s.disc(x, 68, 2.5, s.c["accent"], 0)
    s.box(50, 88, 70, 108, 2, s.c["ink"], 0)


def stick(s, code):
    s.box(6, 52, 114, 94, 6)
    s.box(33, 34, 39, 66, 2, s.side, 2)
    s.disc(36, 28, 11, s.c["danger"], 3)
    for x, y in ((62, 74), (76, 68), (90, 66), (103, 68)):
        s.disc(x, y, 5.5, s.c["accent"], 2)
    tag(s, code)


def computer(s, code):
    s.box(26, 8, 94, 70, 6)
    s.screen(34, 16, 86, 60, code)
    s.poly((14, 78), (106, 78), (116, 118), (4, 118))
    for row, y in enumerate((87, 97)):
        s.stroke((22 - row * 3, y), (98 + row * 3, y), w=5)
    s.stroke((36, 108), (84, 108), w=5)


def disc_drive(s, code):
    s.disc(60, 48, 42, s.body, 3)
    s.disc(60, 48, 32, s.side, 0)
    s.poly((60, 48), (84, 18), (97, 32), fill=s.c["accent"], line=0)
    s.disc(60, 48, 14, s.body, 3)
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
    s.box(8, 14, 112, 66, 10, s.c["danger"])
    s.box(18, 26, 54, 54, 5, s.c["ink"], 0)
    s.box(66, 26, 102, 54, 5, s.c["ink"], 0)
    s.poly((52, 66), (68, 66), (82, 92), (38, 92))
    tag(s, code)


def quad(s, code):
    """A palm-sized watch-like handheld."""
    s.box(12, 26, 108, 100, 12)
    s.screen(36, 38, 84, 80, code)
    s.disc(24, 62, 6, s.c["accent"], 2)
    s.disc(96, 62, 6, s.c["accent"], 2)
    s.stroke((44, 90), (76, 90), w=3)


def badge(glyph):
    def draw(s, code):
        s.d.polygon([(x * S, y * S) for x, y in hexagon(60, 62, 56)], fill=rgba(s.c["ink"]))
        s.d.polygon([(x * S, y * S) for x, y in hexagon(60, 62, 52.5)], fill=rgba(s.body))
        s.im.alpha_composite(draw_glyph(glyph, 62 * S, s.c["ink"]), ((60 - 31) * S, (62 - 31) * S))
    return draw


# icon file name: (family, engraved code, folders under Emu/ that use it)
CONSOLES = {
    "32X": (grips, "32X", "thirtytwox"), "5200": (keypad, "5200", "fiftytwohundred"), "7800": (joystick, "7800", "seventyeighthundred"),
    "allgames": (badge(glyphs.spice), "", "allgames"), "amiga": (computer, "AMI", "amiga"), "arcade": (cabinet, "ARC", "arcade"),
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
    "saturn": (round_pad, "SAT", "saturn"), "scummvm": (computer, "SCU", "scummvm"), "search": (badge(glyphs.search), "", "search"),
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
    """120x130. The menu writes the console's name over the last 25 rows, so the art stays above them."""
    family, code, _ = CONSOLES[name]
    sheet = Sheet(colors, font_path)
    family(sheet, code)
    art = sheet.im.resize((96, 104), Image.LANCZOS)
    im = blank(W, H)
    im.alpha_composite(art, (12, 1))
    return im


def header_icon(name, colors, font_path):
    """32x32, for the header of a console's game list."""
    family, _, _ = CONSOLES[name]
    sheet = Sheet(colors, font_path, plain=True)
    family(sheet, "")
    art = sheet.im.crop(sheet.im.getbbox())
    scale = 32 / max(art.size)
    art = art.resize((max(1, round(art.width * scale)), max(1, round(art.height * scale))), Image.LANCZOS)
    im = blank(32, 32)
    im.alpha_composite(art, ((32 - art.width) // 2, (32 - art.height) // 2))
    return im


def app_icon(name, colors):
    """74x74 hexagonal badge."""
    im = shape(74, 74, hexagon(37, 37, 36), colors["panel"], colors["ink"], 2)
    im.alpha_composite(shape(74, 74, hexagon(37, 37, 33.5), None, colors["sand_lit"], 2))
    tint = colors["accent"] if name == "guest_on" else colors["text"]
    return paste(im, draw_glyph(APPS[name], 38, tint), 37, 37)
