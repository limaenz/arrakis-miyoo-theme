"""Monoline console capitals. The same paths cut the glass and set the title in the sky."""

import math

from PIL import Image, ImageDraw


def arc(x, y, r, start, end):
    angles = (math.radians(start + (end - start) * i / 64) for i in range(65))
    return tuple((x + r * math.cos(a), y + r * math.sin(a)) for a in angles)


# Coordinates in hundredths of cap height. The open bowls and free crossbars
# keep the counters clear when the side posters shrink to three quarters.
C = arc(50, 50, 50, 40, 320)
O = arc(50, 50, 50, 0, 360)
U = ((0, 0), *arc(50, 50, 50, 180, 0), (100, 0))
P = ((0, 0), *arc(46, 27, 27, -90, 90), (0, 54))
S = ((76, 0), *arc(25, 25, 25, 270, 90), *arc(51, 75, 25, -90, 90), (0, 100))
STROKES = {
    "A": [((0, 100), (50, 0), (100, 100))],
    "B": [((-5, 0), *arc(43, 24, 24, -90, 90), (22, 48)),
          ((22, 48), *arc(49, 74, 26, -90, 90), (0, 100), (0, 22))],
    "C": [C],
    "D": [((0, 0), *arc(38, 50, 50, -90, 90), (0, 100))],
    "E": [((0, 0), (82, 0)), ((0, 50), (60, 50)), ((0, 100), (82, 100))],
    "F": [((0, 100), (0, 0), (80, 0)), ((24, 48), (65, 48))],
    "G": [(*arc(50, 50, 50, 322, 5), (54, 54))],
    "H": [((0, 0), (0, 100)), ((0, 50), (84, 50)), ((84, 0), (84, 100))],
    "I": [((0, 0), (0, 100))],
    "J": [((0, 65), *arc(36, 64, 36, 180, 0), (72, 0))],
    "K": [((0, 0), (0, 100)), ((78, 0), (21, 50), (78, 100))],
    "L": [((0, 0), (0, 100), (77, 100))],
    "M": [((0, 100), (0, 0), (54, 67), (108, 0), (108, 100))],
    "N": [((0, 100), *arc(50, 50, 50, 180, 360), (100, 100))],
    "O": [O],
    "P": [P, ((0, 49), (0, 100))],
    "R": [P, ((0, 49), (0, 100)), ((33, 54), (79, 100))],
    "S": [S],
    "T": [((0, 0), (94, 0)), ((47, 19), (47, 100))],
    "U": [U],
    "V": [((0, 0), (50, 100), (100, 0))],
    "W": [((0, 0), (29, 100), (61, 36), (93, 100), (122, 0))],
    "X": [((0, 0), (90, 100)), ((90, 0), (0, 100))],
    "Y": [((0, 0), (48, 54), (96, 0)), ((48, 53), (48, 100))],
    "Z": [((0, 0), (84, 0), (0, 100), (84, 100))],
    "0": [O, ((40, 50), (60, 50))],
    "1": [((0, 27), (32, 0), (32, 100))],
    "2": [((0, 0), *arc(50, 25, 25, -90, 55), (0, 100), (80, 100))],
    "3": [((0, 0), (72, 0), (31, 43), *arc(46, 71.5, 28.5, -90, 90), (0, 100))],
    "4": [((54, 0), (0, 69), (93, 69)), ((69, 32), (69, 100))],
    "5": [((74, 0), (0, 0), (0, 43), *arc(46, 71.5, 28.5, -90, 90), (0, 100))],
    "6": [((55, 0), *arc(37, 65, 35, 215, -145))],
    "7": [((0, 0), (81, 0), (22, 100))],
    "8": [arc(35, 23, 23, 0, 360), arc(35, 73, 27, 0, 360)],
    "9": [((15, 100), *arc(35, 35, 35, 35, -325))],
    "&": [(*arc(40, 21, 21, 135, -240), *arc(30, 73, 27, 245, 48), (88, 53)), ((25, 36), (89, 100))],
    "-": [((0, 50), (46, 50))],
}


def inscription(code, width, height, *, glass=False):
    """Fit actual ink bounds, including the stroke, into a centred coverage mask."""
    weight, tracking = (12, 35) if glass else (9, 52)
    pen = 0
    paths = []
    for char in code:
        if char == " ":
            pen += 45
            continue
        strokes = STROKES[char]
        xs = [x for path in strokes for x, y in path]
        left = min(xs)
        paths.extend([(pen + x - left, y) for x, y in path] for path in strokes)
        pen += max(xs) - left + tracking + weight

    # Draw at a fixed scale so both the mesh and the menu sample the same outlines.
    master = Image.new("L", (math.ceil(pen * 4), 500))
    draw = ImageDraw.Draw(master)
    for path in paths:
        points = [(round(4 * x) + 30, round(4 * y) + 30) for x, y in path]
        draw.line(points, 255, weight * 4, joint="curve")
    ink = master.crop(master.getbbox())
    scale = min(width / ink.width, height / ink.height)
    size = round(ink.width * scale), round(ink.height * scale)
    mask = Image.new("L", (width, height))
    mask.paste(ink.resize(size, Image.LANCZOS), ((width - size[0]) // 2, (height - size[1]) // 2))
    return mask
