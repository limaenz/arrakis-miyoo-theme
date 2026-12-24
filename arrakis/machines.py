"""The machines, drawn once. Each is a height map of 120x130 units: later shapes replace earlier ones.

art/relics.py turns the maps into colossal relics in the sand for the icons and the carousel; devices.py carves
the small pictures of the list headers from the same maps.
"""

import numpy as np
from PIL import Image, ImageDraw

from .inscriptions import inscription

W, H = 120, 130
CUT, GLASS, SIDE, BODY, RAISED = 1.35, 1.45, 1.75, 2.0, 2.45  # heights; 0 is nothing


class Sheet:
    """A drawing surface with two layers: how high the machine is, and what still glows on it."""

    def __init__(self, lettering=False, k=3):
        self.lettering, self.k = lettering, k
        self.im = Image.new("F", (W * k, H * k), 0.0)
        self.glow = Image.new("F", (W * k, H * k), 0.0)
        self.d, self.g = ImageDraw.Draw(self.im), ImageDraw.Draw(self.glow)

    def box(self, x0, y0, x1, y1, r=6, fill=BODY):
        at = [v * self.k for v in (x0, y0, x1, y1)]
        self.d.rounded_rectangle(at, r * self.k, fill=fill)
        self.g.rounded_rectangle(at, r * self.k, fill=0)

    def poly(self, *points, fill=BODY):
        points = [(x * self.k, y * self.k) for x, y in points]
        self.d.polygon(points, fill=fill)
        self.g.polygon(points, fill=0)

    def curve(self, *points, fill=BODY, steps=10):
        """A closed curve through the points (Catmull-Rom)."""
        p, n, out = np.array(points, float), len(points), []
        for i in range(n):
            a, b, c, d = p[i - 1], p[i], p[(i + 1) % n], p[(i + 2) % n]
            for t in np.arange(steps) / steps:
                out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)))
        self.poly(*out, fill=fill)

    def disc(self, x, y, r, fill=CUT):
        at = [v * self.k for v in (x - r, y - r, x + r, y + r)]
        self.d.ellipse(at, fill=fill)
        self.g.ellipse(at, fill=0)

    def dome(self, x, y, r, base=2.6, top=3.7):
        """Half a ball."""
        for q in np.linspace(1, 0, 24, endpoint=False):
            self.disc(x, y, r * q, base + (top - base) * (1 - q * q) ** .5)

    def stroke(self, *points, w=3, fill=CUT):
        self.d.line([(x * self.k, y * self.k) for x, y in points], fill=fill, width=round(w * self.k), joint="curve")

    def cross(self, x, y, r=8, w=6, fill=RAISED):
        self.stroke((x - r, y), (x + r, y), w=w, fill=fill)
        self.stroke((x, y - r), (x, y + r), w=w, fill=fill)

    def screen(self, x0, y0, x1, y1, code=""):
        self.box(x0, y0, x1, y1, 3, GLASS)
        self.g.rounded_rectangle([v * self.k for v in (x0 + 1, y0 + 1, x1 - 1, y1 - 1)], 2 * self.k, fill=.025)
        self.write((x0 + x1) / 2, (y0 + y1) / 2, code, x1 - x0 - 10, 12, .86)

    def inlay(self, x, y, code, width, height):
        """Flush with the stone so the letters cast no shadows across one another."""
        self.write(x, y, code, width, height, .39)

    def write(self, x, y, code, width, height, value):
        if not code or not self.lettering:
            return
        w, h = round(width * self.k), round(height * self.k)
        mask = inscription(code, w, h, glass=True)
        left, top = round(x * self.k - w / 2), round(y * self.k - h / 2)
        self.glow.paste(float(value), (left, top, left + w, top + h), mask)

    def maps(self):
        return np.asarray(self.im), np.asarray(self.glow)


def upright(s, code, w=30, top=8, screen=(38, 20, 82, 58), dots=False, buttons=((76, 76), (66, 86))):
    s.box(60 - w, top, 60 + w, 122, 8)
    x0, y0, x1, y1 = screen
    s.box(x0 - 4, y0 - 5, x1 + 4, y1 + 7, 5, SIDE)
    s.screen(x0, y0, x1, y1, code)
    s.cross(47, 82, 8, 7)
    for x, y in buttons:
        s.disc(x, y, 5.5, RAISED)
    for x in (52, 63):
        s.stroke((x - 3, 105), (x + 4, 102), w=3, fill=RAISED)
    if dots:
        for i in range(9):
            s.disc(72 + i % 3 * 6, 104 + i // 3 * 6, 1.6)
    else:
        for i in range(4):
            s.stroke((70 + i * 5, 115), (77 + i * 5, 104), w=2)


def gb(s, code): upright(s, code)


def gbc(s, code): upright(s, code, 28, 12, (40, 24, 80, 58), True, ((77, 77), (65, 82)))


def duck(s, code): upright(s, code, 33, 14, (34, 26, 72, 58), True, ((80, 78), (68, 84)))


def supervision(s, code): upright(s, code, 26, 6, (42, 18, 78, 50), False, ((74, 78), (62, 78)))


def wide(s, code, height=(34, 96), screen=(36, 44, 84, 82), r=22, left=18, right=(103, 95)):
    s.box(3, height[0], 117, height[1], r)
    x0, y0, x1, y1 = screen
    s.box(x0 - 5, y0 - 5, x1 + 5, y1 + 6, 4, SIDE)
    s.screen(x0, y0, x1, y1, code)
    s.cross(left, 60, 8, 6)
    s.disc(right[0] + 3, 56, 5, RAISED)
    s.disc(right[1] + 1, 68, 5, RAISED)


def gba(s, code):
    s.box(10, 28, 44, 50, 9, SIDE)
    s.box(76, 28, 110, 50, 9, SIDE)
    wide(s, code)
    for y in (78, 86):
        s.disc(20, y, 2.4, RAISED)
    for i in range(3):
        s.stroke((97 + i * 5, 90), (100 + i * 5, 80), w=2)


def gg(s, code):
    wide(s, code, (28, 100), (38, 42, 82, 78), 16)
    s.stroke((40, 93), (80, 93), w=2)
    s.disc(101, 40, 3, SIDE)


def lynx(s, code):
    wide(s, code, (34, 92), (37, 42, 81, 76), 12, 18, (102, 98))
    for x in (96, 107):
        s.box(x - 4, 78, x + 4, 84, 2, RAISED)
    for i in range(4):
        s.stroke((8, 74 + i * 4), (26, 74 + i * 4), w=1.6)


def palm(s, code, stick=False, two=False):
    s.box(10, 28, 110, 98, 13)
    s.box(33, 34, 87, 86, 5, SIDE)
    s.screen(37, 39, 83, 79, code)
    if stick:
        s.disc(22, 60, 9, SIDE)
        s.dome(22, 60, 7)
    elif two:
        s.cross(22, 48, 6, 4)
        s.cross(22, 74, 6, 4)
    else:
        s.cross(22, 62, 7, 5)
    s.disc(99, 55, 5, RAISED)
    s.disc(96, 70, 5, RAISED)
    s.stroke((52, 92), (68, 92), w=3, fill=RAISED)


def ngp(s, code): palm(s, code, stick=True)


def ws(s, code): palm(s, code, two=True)


def poke(s, code):
    s.box(24, 20, 96, 108, 16)
    s.box(36, 28, 84, 70, 5, SIDE)
    s.screen(40, 32, 80, 65, code)
    s.cross(44, 88, 8, 6)
    s.disc(80, 82, 6, RAISED)
    s.disc(70, 95, 5, RAISED)
    s.box(94, 48, 101, 62, 3, SIDE)


def clamshell(s, code, low=False):
    s.box(16, 8, 104, 64, 7)
    s.box(27, 13, 93, 60, 3, SIDE)
    s.screen(32, 17, 88, 56, code)
    s.box(26, 61, 94, 69, 3, CUT)
    s.box(16, 66, 104, 122, 7)
    s.box(36, 72, 84, 114, 3, SIDE)
    s.box(40, 76, 80, 110, 2, GLASS)
    if low:
        s.disc(26, 92, 6, RAISED)
        s.disc(94, 84, 5, RAISED)
        s.disc(94, 100, 5, RAISED)
    else:
        s.cross(26, 88, 7, 5)
        for x, y in ((94, 81), (99.5, 88), (94, 95), (88.5, 88)):
            s.disc(x, y, 2.9, RAISED)


def gw(s, code): clamshell(s, code, True)


def nds(s, code): clamshell(s, code)


def brick(s, code):
    """The first pad with a cross."""
    s.box(3, 36, 117, 90, 5)
    s.box(9, 46, 111, 84, 3, SIDE)
    s.cross(26, 65, 10, 8)
    s.box(43, 62, 76, 74, 3, BODY)
    for x in (47, 61):
        s.box(x, 66, x + 11, 70.5, 2, CUT)
    for x in (87, 102):
        s.box(x - 7, 58, x + 7, 72, 2, BODY)
        s.disc(x, 65, 5.8, RAISED)


def ms(s, code):
    s.box(5, 34, 115, 88, 7)
    s.box(11, 44, 47, 80, 3, SIDE)
    s.disc(29, 62, 15, RAISED)
    s.cross(29, 62, 9, 5, SIDE)
    for x in (78, 100):
        s.disc(x, 66, 9.5, SIDE)
        s.disc(x, 66, 8, RAISED)


def sg1000(s, code):
    s.box(22, 16, 98, 112, 8)
    s.disc(60, 46, 23, SIDE)
    s.dome(60, 46, 15)
    s.disc(42, 92, 8, RAISED)
    s.disc(78, 92, 8, RAISED)


def pce(s, code):
    s.box(4, 34, 116, 90, 9)
    s.disc(29, 62, 17, SIDE)
    s.cross(29, 62, 12, 9)
    for x, y in ((80, 66), (100, 60)):
        s.disc(x, y, 9, SIDE)
        s.disc(x, y, 7, RAISED)
        s.box(x - 5, y - 20, x + 5, y - 14, 2, RAISED)
    for x in (50, 60):
        s.stroke((x, 74), (x + 6, 71), w=4, fill=RAISED)


def supergrafx(s, code):
    """A console like an engine block."""
    s.box(6, 30, 114, 104, 5)
    s.box(20, 16, 100, 116, 8, SIDE)
    s.disc(60, 62, 34, BODY)
    s.disc(60, 62, 25, RAISED)
    s.box(40, 54, 80, 70, 3, CUT)
    for x in (10, 104):
        for y in range(38, 98, 8):
            s.box(x, y, x + 6, y + 4, 1, CUT)


def disk_drive(s, code):
    s.box(14, 14, 106, 116, 5)
    s.box(20, 20, 100, 40, 3, SIDE)
    s.box(24, 52, 96, 60, 2, CUT)
    s.box(50, 56, 70, 72, 2, RAISED)
    s.box(24, 84, 96, 106, 3, SIDE)
    s.disc(34, 95, 4, RAISED)
    s.inlay(70, 95, code, 40, 11)


def md(s, code):
    s.curve((60, 32), (96, 34), (116, 52), (118, 78), (106, 96), (90, 88), (76, 74), (60, 72), (44, 74), (30, 88), (14, 96), (2, 78), (4, 52), (24, 34))
    s.disc(28, 58, 17, SIDE)
    s.cross(28, 58, 11, 9)
    for x, y in ((74, 65), (88, 57), (103, 53)):
        s.disc(x, y, 7, RAISED)
    s.stroke((56, 46), (66, 46), w=5, fill=RAISED)


def ps(s, code):
    s.curve((22, 30), (38, 30), (46, 38), (74, 38), (82, 30), (98, 30), (110, 42), (117, 86), (112, 102), (100, 100), (88, 80), (74, 74), (46, 74), (32, 80), (20, 100), (8, 102),
            (3, 86), (10, 42))
    for x in (30, 90):
        s.disc(x, 54, 17.5, SIDE)
    for dx, dy in ((0, -9), (0, 9), (-9, 0), (9, 0)):
        s.box(30 + dx - 4.5, 54 + dy - 4.5, 30 + dx + 4.5, 54 + dy + 4.5, 2, RAISED)
        s.disc(90 + dx * 1.1, 54 + dy * 1.1, 5, RAISED)
    s.box(50, 53, 57, 57, 1, CUT)
    s.box(63, 53, 70, 57, 1, CUT)


def n64(s, code):
    """Three prongs, one stick in the middle, and the six buttons on the right."""
    s.curve((22, 24), (42, 22), (60, 18), (78, 22), (98, 24), (113, 36), (118, 58), (113, 88), (104, 102), (94, 92), (87, 72), (76, 72), (73, 100), (60, 119), (47, 100), (44, 72),
            (33, 72), (26, 92), (16, 102), (7, 88), (2, 58), (7, 36))
    s.disc(25, 48, 15, SIDE)
    s.cross(25, 48, 10, 7)
    s.disc(60, 46, 5, RAISED)
    s.disc(60, 78, 12, SIDE)
    s.disc(60, 78, 9, CUT)
    s.dome(60, 78, 6.5)
    for x, y in ((96, 34), (105, 43), (96, 52), (87, 43)):
        s.disc(x, y, 4.2, RAISED)
    for x, y in ((77, 48), (85, 60)):
        s.disc(x, y, 5.6, RAISED)


def sword(s, code):
    """A blade driven into the sand, for role-playing games."""
    s.poly((45, 46), (75, 46), (73, 122), (47, 122))
    s.box(56, 52, 64, 122, 3, SIDE)
    s.box(53, 16, 67, 42, 3, SIDE)
    for y in (22, 28, 34):
        s.box(51, y, 69, y + 3, 1, RAISED)
    s.curve((16, 34), (30, 40), (60, 37), (90, 40), (104, 34), (108, 44), (92, 52), (60, 50), (28, 52), (12, 44), fill=RAISED)
    s.dome(60, 43, 6)
    s.disc(60, 11, 10, RAISED)
    s.disc(60, 11, 5, CUT)


def dogbone(s, code, face=((88, 47), (99, 58), (88, 69), (77, 58))):
    s.curve((30, 30), (60, 34), (90, 30), (110, 38), (118, 58), (110, 80), (90, 88), (72, 78), (48, 78), (30, 88), (10, 80), (2, 58), (10, 38))
    s.disc(32, 59, 17, SIDE)
    s.disc(88, 59, 20, SIDE)
    s.cross(32, 59, 11, 8)
    for x, y in face:
        s.disc(x, y + 1, 5.6, RAISED)
    for x in (51, 62):
        s.stroke((x, 63), (x + 6, 57), w=4, fill=RAISED)


def saturn(s, code):
    dogbone(s, code, ())
    s.disc(88, 59, 20, BODY)
    for x, y in ((78, 66), (89, 61), (100, 57)):
        s.disc(x, y, 5.6, RAISED)
        s.disc(x - 3, y - 12, 3.8, RAISED)
    s.disc(60, 62, 4, RAISED)


def gametank(s, code): dogbone(s, code, ((80, 64), (94, 54), (97, 70)))


def vcs(s, code):
    """One stick, one button."""
    s.box(18, 62, 102, 120, 6)
    s.box(25, 68, 95, 114, 5, SIDE)
    s.disc(60, 91, 21, BODY)
    s.poly((52, 90), (68, 90), (66, 22), (54, 22))
    s.dome(60, 19, 11)
    s.disc(33, 76, 6, RAISED)


def proline(s, code):
    s.box(38, 46, 82, 122, 12)
    s.poly((54, 60), (66, 60), (65, 20), (55, 20))
    s.dome(60, 18, 12)
    s.disc(60, 62, 14, SIDE)
    s.disc(60, 62, 7, RAISED)
    for x in (38, 78):
        s.box(x - 2, 78, x + 6, 96, 3, RAISED)


def keypad(s, code, rows=4, stick=True, disc=False):
    s.box(34, 6, 86, 122, 9)
    if stick:
        s.disc(60, 28, 18, SIDE)
        s.dome(60, 28, 12)
    top = 14 if disc else 54
    s.box(41, top - 4, 79, top + 4 + rows * 13, 3, SIDE)
    for row in range(rows):
        for col in range(3):
            x, y = 42.5 + col * 12, top + row * 13
            s.box(x, y, x + 11, y + 9.5, 2, RAISED)
    if disc:
        s.disc(60, 95, 20, SIDE)
        s.disc(60, 95, 17, RAISED)
        s.disc(60, 95, 5, SIDE)


def itv(s, code): keypad(s, code, 4, False, True)


def a5200(s, code):
    keypad(s, code)
    for x in (30, 82):
        s.box(x, 56, x + 8, 76, 3, RAISED)


def fairchild(s, code):
    s.box(46, 44, 74, 122, 12)
    for y in range(66, 116, 9):
        s.stroke((49, y), (71, y), w=2.5)
    s.poly((52, 48), (68, 48), (74, 26), (46, 26))
    s.poly((40, 26), (60, 8), (80, 26), fill=RAISED)


def odyssey(s, code):
    s.box(14, 44, 106, 116, 5)
    s.box(20, 82, 100, 110, 2, SIDE)
    for row in range(3):
        for col in range(9):
            s.box(23 + col * 8.5, 85 + row * 8, 29.5 + col * 8.5, 90.5 + row * 8, 1, RAISED)
    s.box(30, 52, 90, 74, 3, SIDE)
    s.box(38, 14, 82, 66, 3, RAISED)
    s.screen(43, 20, 77, 46, code)


def fightstick(s, code):
    s.box(3, 50, 117, 112, 8)
    s.box(9, 57, 111, 105, 4, SIDE)
    s.disc(33, 82, 13, BODY)
    s.poly((29, 82), (37, 82), (36, 36), (30, 36))
    s.dome(33, 32, 12)
    for x, y in ((60, 88), (74, 79), (89, 76), (103, 79)):
        s.disc(x, y, 7, BODY)
        s.disc(x, y, 5.6, RAISED)


def cabinet(s, code, wide_screen=False):
    s.poly((28, 4), (92, 4), (92, 60), (101, 76), (95, 124), (25, 124), (19, 76), (28, 60))
    s.box(33, 8, 87, 21, 2, RAISED)
    s.box(33, 25, 87, 60, 2, SIDE)
    s.screen(*((35, 30, 85, 56) if wide_screen else (39, 28, 81, 58)), code)
    s.poly((29, 63), (91, 63), (100, 77), (20, 77), fill=RAISED)
    s.dome(42, 68, 4.5)
    for x in (60, 69, 78):
        s.disc(x, 70, 3, SIDE)
    s.box(47, 88, 73, 112, 2, SIDE)
    s.box(52, 93, 57, 102, 1, CUT)
    s.box(63, 93, 68, 102, 1, CUT)


def cps3(s, code): cabinet(s, code, True)


def vectrex(s, code):
    s.box(20, 4, 100, 124, 8)
    s.box(27, 11, 93, 90, 4, SIDE)
    s.screen(33, 17, 87, 84, code)
    s.box(27, 97, 93, 118, 3, SIDE)
    s.dome(40, 107, 6)
    for x in (57, 67, 77, 87):
        s.disc(x, 107, 3.4, RAISED)


def keys(s, x0, y0, x1, y1, rows, cols, gap=1.4):
    dx, dy = (x1 - x0) / cols, (y1 - y0) / rows
    for r in range(rows):
        for c in range(cols):
            if r == rows - 1 and cols * .25 < c < cols * .75 - 1:
                continue
            s.box(x0 + c * dx, y0 + r * dy, x0 + (c + 1) * dx - gap, y0 + (r + 1) * dy - gap, 1, RAISED)
    y = y0 + (rows - 1) * dy
    s.box(x0 + int(cols * .25 + 1) * dx, y, x0 + int(cols * .75) * dx - gap, y + dy - gap, 1, RAISED)


def breadbin(s, code):
    """A computer in its keyboard, with a set above it."""
    s.box(40, 55, 80, 80, 0, CUT)
    s.box(24, 4, 96, 62, 7)
    s.screen(32, 11, 88, 53, code)
    s.poly((10, 70), (110, 70), (118, 122), (2, 122))
    s.box(14, 80, 106, 112, 2, SIDE)
    keys(s, 17, 83, 104.5, 111, 4, 11)


def monitor(s, code):
    s.box(34, 55, 86, 100, 0, CUT)
    s.box(26, 4, 94, 64, 4)
    s.box(31, 9, 89, 55, 3, SIDE)
    s.screen(34, 12, 86, 52, code)
    s.box(18, 68, 102, 88, 3)
    s.box(68, 75, 96, 79, 1, CUT)
    s.disc(26, 78, 2.4, RAISED)
    s.poly((14, 94), (106, 94), (114, 122), (6, 122), fill=SIDE)
    keys(s, 15, 98, 106.5, 118, 3, 12, 1.2)


def spectrum(s, code):
    s.box(3, 34, 117, 112, 6)
    s.box(9, 52, 111, 106, 2, SIDE)
    keys(s, 14, 57, 107, 102, 4, 10, 2.6)
    s.inlay(30, 43, code, 40, 9)
    for i in range(4):
        s.stroke((92 + i * 5, 49), (97 + i * 5, 38), w=3, fill=RAISED)


def tower(s, code):
    s.box(30, 70, 110, 112, 0, CUT)
    s.box(6, 10, 38, 120, 3)
    s.box(11, 18, 33, 26, 1, SIDE)
    s.box(11, 30, 33, 38, 1, SIDE)
    s.box(13, 33, 31, 35, 1, CUT)
    s.disc(22, 106, 5, RAISED)
    s.box(44, 14, 116, 78, 4)
    s.screen(50, 20, 110, 70, code)
    s.box(68, 78, 92, 90, 1, SIDE)
    s.box(46, 98, 116, 120, 2, SIDE)
    keys(s, 49, 101, 114.5, 118, 3, 10, 1.2)


def disc(s, code):
    s.disc(60, 62, 56, BODY)
    s.disc(60, 62, 52, SIDE)
    s.disc(60, 62, 24, BODY)
    s.poly((60, 62), (88, 17), (103, 32), fill=RAISED)
    s.disc(60, 62, 17, SIDE)
    s.disc(60, 62, 9, CUT)


def floppy(s, code):
    s.poly((10, 10), (98, 10), (110, 22), (110, 114), (10, 114))
    s.box(32, 10, 86, 44, 2, RAISED)
    s.box(66, 15, 78, 39, 1, CUT)
    s.box(22, 58, 98, 112, 3, SIDE)
    s.screen(28, 64, 92, 106, code)


def cartridge(s, code):
    s.poly((16, 8), (104, 8), (104, 104), (94, 104), (94, 121), (26, 121), (26, 104), (16, 104))
    s.box(25, 17, 95, 78, 4, SIDE)
    s.screen(30, 22, 90, 73, code)
    for y in (85, 91, 97):
        s.stroke((34, y), (86, y), w=2.4)
    for x in range(33, 91, 9):
        s.box(x, 108, x + 5, 119, 1, CUT)


def visor(s, code):
    s.box(5, 12, 115, 66, 14)
    s.box(14, 22, 56, 56, 8, SIDE)
    s.box(64, 22, 106, 56, 8, SIDE)
    s.screen(20, 28, 50, 50)
    s.screen(70, 28, 100, 50)
    s.poly((53, 66), (67, 66), (72, 104), (48, 104), fill=SIDE)
    s.poly((36, 122), (60, 98), (84, 122))


def mushroom(s, code):
    """A machine that sat on top of another."""
    s.box(6, 66, 114, 120, 7)
    s.disc(60, 92, 25, SIDE)
    s.box(12, 104, 34, 110, 2, CUT)
    s.box(86, 104, 108, 110, 2, CUT)
    s.box(28, 24, 92, 86, 20, BODY)
    s.box(38, 34, 82, 74, 12, RAISED)
    s.box(42, 50, 78, 57, 2, CUT)


def hive(s, code):
    """All games: a comb of spice."""
    s.disc(60, 62, 40, CUT)
    for x, y, level in ((60, 62, RAISED), (60, 25, BODY), (60, 99, BODY), (28, 43.5, BODY), (92, 43.5, BODY), (28, 80.5, BODY), (92, 80.5, BODY)):
        points = [(x + 20 * np.cos(k * np.pi / 3), y + 20 * np.sin(k * np.pi / 3)) for k in range(6)]
        s.poly(*points, fill=level)
        inner = [(x + 12 * np.cos(k * np.pi / 3), y + 12 * np.sin(k * np.pi / 3)) for k in range(6)]
        s.poly(*inner, fill=GLASS if level == RAISED else SIDE)


def lens(s, code):
    """Search: a glass on a stand."""
    s.disc(52, 48, 44, BODY)
    s.disc(52, 48, 34, GLASS)
    s.poly((78, 84), (88, 74), (116, 108), (104, 120))


def jaguar(s, code):
    """A heavy pad with a telephone's worth of keys."""
    s.curve((8, 40), (30, 26), (60, 30), (90, 26), (112, 40), (118, 78), (104, 100), (84, 92), (78, 108), (42, 108), (36, 92), (16, 100), (2, 78))
    s.disc(26, 54, 15, SIDE)
    s.cross(26, 54, 10, 8)
    for x, y in ((84, 66), (95, 56), (106, 46)):
        s.disc(x, y, 6, RAISED)
    s.box(41, 58, 79, 102, 3, SIDE)
    for row in range(4):
        for col in range(3):
            s.box(43.5 + col * 11.5, 61 + row * 10, 53.5 + col * 11.5, 69 + row * 10, 2, RAISED)


def calculator(s, code):
    s.box(28, 4, 92, 124, 9)
    s.box(33, 9, 87, 47, 4, SIDE)
    s.screen(37, 13, 83, 42, code)
    for row in range(7):
        for col in range(5):
            s.box(33.5 + col * 10.8, 53 + row * 9.6, 42.5 + col * 10.8, 60 + row * 9.6, 1.5, RAISED if (row + col) % 4 else SIDE)


def phone(s, code):
    s.box(34, 4, 86, 124, 14)
    s.box(39, 14, 81, 58, 4, SIDE)
    s.screen(42, 17, 78, 55, code)
    s.disc(60, 69, 8, SIDE)
    s.disc(60, 69, 4.5, RAISED)
    for row in range(4):
        for col in range(3):
            s.box(41 + col * 13, 82 + row * 9.4, 52 + col * 13, 89 + row * 9.4, 3, RAISED)


def tablet(s, code):
    """A Palm: mostly glass."""
    s.box(24, 4, 96, 124, 10)
    s.box(30, 11, 90, 98, 4, SIDE)
    s.screen(33, 14, 87, 78, code)
    s.stroke((60, 81), (60, 95), w=2)
    for x, r in ((36, 5), (51, 4), (69, 4), (84, 5)):
        s.disc(x, 110, r, RAISED)


def memory(s, code):
    """A memory card that is also a console."""
    s.box(32, 6, 88, 124, 10)
    s.box(44, 2, 76, 14, 3, SIDE)
    s.box(38, 22, 82, 62, 4, SIDE)
    s.screen(41, 25, 79, 59, code)
    s.cross(49, 86, 9, 7)
    for x, y in ((69, 90), (80, 82)):
        s.disc(x, y, 5, RAISED)
    s.stroke((50, 110), (58, 110), w=3, fill=RAISED)
    s.stroke((63, 110), (71, 110), w=3, fill=RAISED)


def card(s, code):
    """A console the size of a bank card."""
    s.box(26, 26, 94, 122, 6)
    s.box(36, 33, 84, 64, 3, SIDE)
    s.screen(39, 36, 81, 61, code)
    s.cross(46, 92, 10, 7)
    for x, y in ((72, 97), (84, 89)):
        s.disc(x, y, 5.5, RAISED)


def deck(s, code):
    """A box with a lid for discs, seen from above."""
    s.box(6, 18, 114, 116, 7)
    s.disc(60, 60, 38, SIDE)
    s.disc(60, 60, 34, BODY)
    s.disc(60, 60, 12, SIDE)
    s.disc(60, 60, 5, CUT)
    s.box(12, 100, 108, 112, 3, SIDE)
    s.inlay(60, 106, code, 60, 9)
    s.disc(18, 28, 4, RAISED)
    s.disc(102, 28, 4, RAISED)


def cassette(s, code):
    s.box(4, 30, 116, 108, 6)
    s.box(14, 38, 106, 84, 4, SIDE)
    s.box(20, 42, 100, 56, 2, RAISED)
    s.inlay(60, 49, code, 60, 10)
    for x in (40, 80):
        s.disc(x, 70, 10, CUT)
        s.disc(x, 70, 5, RAISED)
    s.poly((30, 108), (36, 92), (84, 92), (90, 108), fill=SIDE)


# icon file name: (machine, code, folder under Emu/ that uses it)
CONSOLES = {
    "32X": (mushroom, "32X", "thirtytwox"), "5200": (a5200, "5200", "fiftytwohundred"), "7800": (proline, "7800", "seventyeighthundred"),
    "allgames": (hive, "ALL", "allgames"), "amiga": (monitor, "AMI", "amiga"), "arcade": (cabinet, "ARC", "arcade"),
    "atari": (vcs, "2600", "atari"), "atarist": (monitor, "ST", "atarist"), "c64": (breadbin, "C64", "commodore"),
    "col": (keypad, "COL", "coleco"), "cpc": (monitor, "CPC", "cpc"), "cps1": (cabinet, "CP1", "cps1"), "cps2": (cabinet, "CP2", "cps2"),
    "cps3": (cps3, "CP3", "cps3"), "dos": (tower, "DOS", "dos"), "easyrpg": (sword, "RPG", "easyrpg"), "fairchild": (fairchild, "CHF", "fairchild"), "fc": (brick, "NES", "fc"),
    "fds": (disk_drive, "FDS", "fds"), "gametank": (gametank, "TANK", "gametank"), "gb": (gb, "GB", "gb"), "gba": (gba, "GBA", "gba"),
    "gbc": (gbc, "GBC", "gbc"), "gg": (gg, "GG", "gg"), "gw": (gw, "G&W", "gw"), "itv": (itv, "ITV", "intellivision"),
    "lynx": (lynx, "LYNX", "lynx"), "md": (md, "MD", "md"), "megaduck": (duck, "DUCK", "megaduck"), "ms": (ms, "MS", "ms"),
    "msx": (breadbin, "MSX", "msx"), "n64": (n64, "N64", "n64"), "nds": (nds, "NDS", "nds"), "neocd": (disc, "NEO CD", "neocd"),
    "neogeo": (fightstick, "NEO", "neogeo"), "ngp": (ngp, "NGP", "ngp"), "ody": (odyssey, "ODY", "odyssey"), "pce": (pce, "PCE", "pce"),
    "pcecd": (disc, "PCE CD", "pcecd"), "pico": (cartridge, "P8", "pico"), "poke": (poke, "MINI", "poke"),
    "ports": (tower, "PORT", "ports"), "ps": (ps, "PS", "psx"), "satella": (disc, "BS-X", "satellaview"),
    "saturn": (saturn, "SAT", "saturn"), "scummvm": (floppy, "SCUMM", "scummvm"), "search": (lens, "FIND", "search"),
    "segacd": (disc, "SCD", "segacd"), "segasgone": (sg1000, "SG", "segasgone"), "sfc": (dogbone, "SNES", "sfc"),
    "sgb": (cartridge, "SGB", "sgb"), "sgfx": (supergrafx, "SGX", "sgfx"), "sufami": (cartridge, "SUFA", "sufami"),
    "supervision": (supervision, "SV", "supervision"), "tic": (floppy, "TIC", "tic"), "vb": (visor, "VB", "vb"),
    "vdp": (odyssey, "VDP", "videopac"), "vectrex": (vectrex, "VEC", "vectrex"), "ws": (ws, "WS", "ws"), "zxs": (spectrum, "ZX", "zxs"),
}


# relics that only the Expert section shows: (machine, code)
EXTRA = {
    "a800": (breadbin, "800"), "bk": (breadbin, "BK"), "to7": (breadbin, "TO7"), "jaguar": (jaguar, "JAG"), "x68": (tower, "X68"), "pcfx": (tower, "FX"),
    "pc98": (monitor, "PC98"), "pc88": (monitor, "PC88"), "x1": (monitor, "X1"), "ti83": (calculator, "TI83"), "uze": (cartridge, "UZE"), "vmu": (memory, "VMU"),
    "ardu": (card, "ARDU"), "3do": (deck, "3DO"), "cd32": (deck, "CD32"), "ld": (deck, "LASER"), "j2me": (phone, "J2ME"), "pda": (tablet, "PALM"),
    "nx": (upright, "NX"), "love": (cartridge, "LOVE"), "uw8": (cartridge, "UW8"), "chai": (cartridge, "CHAI"), "rpg": (floppy, "RPG"), "puzzle": (floppy, "PZL"),
    "brawl": (cabinet, "BOR"), "tape": (cassette, "GME"),
}

# Expert has one entry per emulator. picture in icons/rapp: (relic, name, what sets it apart, folders under RApp/)
EXPERT = {
    "advancemame": ("arcade", "Advance", "MAME", ("advancemame",)), "arcade": ("arcade", "Arcade", "FB Alpha", ("arcade",)),
    "fba2012": ("cps1", "FBA", "2012", ("fba2012",)), "fbneo": ("cps2", "FB Neo", "Arcade", ("fbneo",)), "mbamini": ("cps3", "MBA", "Mini", ("mba-mini",)),
    "mame2000": ("arcade", "MAME", "2000", ("mame2000",)), "mame2003": ("arcade", "MAME", "2003", ("mame2003",)),
    "mame2003-xtreme": ("arcade", "MAME", "2003 Xtreme", ("mame2003-xtreme",)), "daphne": ("ld", "Daphne", "Laserdisc", ("daphne",)),
    "openbor": ("brawl", "OpenBOR", "Beats of Rage", ("openbor",)), "gngeo": ("neogeo", "GnGeo", "Neo Geo", ("gngeo",)),
    "arduous": ("ardu", "Arduous", "Arduboy", ("arduous",)), "uzem": ("uze", "Uzem", "Uzebox", ("uzem",)), "vemulator": ("vmu", "VeMUlator", "VMU", ("vemulator",)),
    "5200": ("5200", "Atari", "5200", ()), "atari5200": ("5200", "Atari", "5200", ("atari5200",)), "atari800": ("a800", "Atari", "800", ("atari800",)),
    "atarist": ("atarist", "Atari", "ST", ("atarist",)), "jaguar": ("jaguar", "Jaguar", "Atari", ("jaguar",)),
    "mednafen_lynx": ("lynx", "Lynx", "Mednafen", ("mednafen_lynx",)), "bk": ("bk", "BK", "Elektronika", ("bk",)),
    "puae-xtreme": ("amiga", "Amiga", "PUAE Xtreme", ("puae-xtreme",)), "uae4arm": ("amiga", "Amiga", "UAE4ARM", ("uae4arm",)),
    "uae4arm_cd32": ("cd32", "Amiga", "CD32", ("uae4arm_cd32",)), "frodo": ("c64", "Frodo", "C64", ("frodo",)), "x1": ("x1", "X1", "Sharp", ("x1",)),
    "X68000": ("x68", "X68000", "Sharp", ("x68000",)), "quasi88": ("pc88", "PC-88", "Quasi88", ("quasi88",)),
    "nekop2": ("pc98", "PC-98", "Neko 2", ("nekop2",)), "nekop2kai": ("pc98", "PC-98", "Neko 2 Kai", ("nekop2kai",)),
    "theodore": ("to7", "Theodore", "Thomson", ("theodore",)), "ti-83": ("ti83", "TI-83", "Calculator", ("ti-83",)), "mu": ("pda", "Mu", "Palm OS", ("mu",)),
    "caprice32": ("cpc", "Caprice", "CPC", ("cpc",)), "zx81": ("zxs", "ZX81", "Sinclair", ("zx81",)), "fMSX": ("msx", "fMSX", "MSX", ("fmsx",)),
    "blueMSX": ("msx", "blueMSX", "MSX", ("bluemsx",)), "dosbox_pure": ("dos", "DOSBox", "Pure", ("dos",)), "squirreljme": ("j2me", "Squirrel", "Java ME", ("sqirreljme", "squirreljme")),
    "gme": ("tape", "Game Music", "Player", ("gme",)), "chai": ("chai", "ChaiLove", "Games", ("chai",)), "easyrpg": ("rpg", "EasyRPG", "2000 / 2003", ("easyrpg",)),
    "lowresnx": ("nx", "LowRes", "NX", ("lowresnx",)), "lutro": ("love", "Lutro", "Lua games", ("lutro",)), "uw8": ("uw8", "MicroW8", "UW8", ("uw8",)),
    "puzzlescript": ("puzzle", "Puzzle", "Script", ("puzzlescript",)), "scummvm": ("scummvm", "ScummVM", "Adventures", ("scummvm",)),
    "FAKE08": ("pico", "PICO-8", "FAKE-08", ("pico",)), "pico-8": ("pico", "PICO-8", "RetroArch", ("pico-8",)),
    "opera": ("3do", "Opera", "3DO", ("opera",)), "mednafen_pcfx": ("pcfx", "PC-FX", "Mednafen", ("mednafen_pcfx",)),
    "beetlepce": ("pce", "PC Engine", "Beetle", ("beetlepce",)), "gearboy": ("gb", "Gearboy", "GB", ("gearboy",)),
    "gearboygbc": ("gbc", "Gearboy", "GBC", ("gearboy_gbc",)), "TGB_Dual": ("gbc", "TGB Dual", "Two players", ("tgb_dual", "tgb_dual_gbc")),
    "mednafen_gba": ("gba", "GBA", "Mednafen", ("mednafen_gba",)), "meteor": ("gba", "Meteor", "GBA", ("meteor",)), "gpsp": ("gba", "gpSP", "GBA", ()),
    "vba_next": ("gba", "VBA", "Next", ("vba_next",)), "vbam": ("gba", "VBA", "M", ("vba_m",)), "nestopia": ("fc", "Nestopia", "NES", ("nestopia",)),
    "chimerasnes": ("sfc", "Chimera", "SNES", ("chimerasnes",)), "snes9x": ("sfc", "Snes9x", "Current", ("snes9x",)), "snes9x2002": ("sfc", "Snes9x", "2002", ("snes9x2002",)),
    "snes9x2005": ("sfc", "Snes9x", "2005", ("snes9x2005",)), "snes9x2005plus": ("sfc", "Snes9x", "2005 Plus", ("snes9x2005p",)),
    "snes9x2010": ("sfc", "Snes9x", "2010", ("snes9x2010",)), "gearsystem_gg": ("gg", "Gearsystem", "GG", ("gearsystem_gg",)),
    "gearsystem_ms": ("ms", "Gearsystem", "MS", ("gearsystem_ms",)), "genesis_plus_gx_gg": ("gg", "Genesis+", "GG", ("genesis_plus_gx_gg",)),
    "genesis_plus_gx_md": ("md", "Genesis+", "MD", ("genesis_plus_gx_md",)), "genesis_plus_gx_ms": ("ms", "Genesis+", "MS", ("genesis_plus_gx_ms",)),
    "genesis_plus_gx_hacks": ("md", "Genesis+", "Hacks", ("genesis_plus_gx_hacks",)), "genesis_plus_gx_segacd": ("segacd", "Genesis+", "CD", ("genesis_plus_gx_segacd",)),
    "pcsx_rearmed": ("ps", "PCSX", "ReARMed", ("pcsx-rearmed",)), "swanstation": ("ps", "Swan", "Station", ("swanstation",)),
}


def draw(name, lettering=False, k=3):
    machine, code = (CONSOLES.get(name) or EXTRA[name])[:2]
    sheet = Sheet(lettering, k)
    machine(sheet, code)
    return sheet.maps()
