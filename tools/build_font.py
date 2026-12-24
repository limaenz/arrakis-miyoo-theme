#!/usr/bin/env python3
"""Make the two theme fonts from Jost (SIL OFL 1.1).

  Arrakis Text     Jost Medium with a barless A and an eyed zero; for lists. Medium, because the menu
                   thickens this font itself in Settings, Apps and context menus.
  Arrakis Display  Jost SemiBold, all capitals, wide, with knife cuts through letters and numerals; for titles, hints and counters.

Usage: python3 tools/build_font.py 'Jost[wght].ttf'
Requires fonttools and skia-pathops. The source is https://github.com/google/fonts/tree/main/ofl/jost. The results are committed, so a normal build does not run this.
"""

import math
import os
import sys

import pathops
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUT = 30  # degrees, the angle of every knife cut


def outline(font, name, matrix=(1, 0, 0, 1, 0, 0)):
    path = pathops.Path()
    glyphs = font.getGlyphSet()
    glyphs[name].draw(TransformPen(path.getPen(glyphSet=glyphs), matrix))
    path.simplify()
    return path


def polygon(*points):
    path = pathops.Path()
    pen = path.getPen()
    pen.moveTo(points[0])
    for p in points[1:]:
        pen.lineTo(p)
    pen.closePath()
    return path


def circle(cx, cy, r, k=.5523):
    path = pathops.Path()
    pen = path.getPen()
    pen.moveTo((cx + r, cy))
    for (a, b), (c, d), (e, f) in (((1, k), (k, 1), (0, 1)), ((-k, 1), (-1, k), (-1, 0)), ((-1, -k), (-k, -1), (0, -1)), ((k, -1), (1, -k), (1, 0))):
        pen.curveTo((cx + a * r, cy + b * r), (cx + c * r, cy + d * r), (cx + e * r, cy + f * r))
    pen.closePath()
    return path


def join(a, b, op):
    return pathops.op(a, b, op, fix_winding=True)


def slit(cx, cy, width, reach, angle=CUT):
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return polygon(*[(cx + x * c - y * s, cy + x * s + y * c) for x, y in ((-reach, -width / 2), (reach, -width / 2), (reach, width / 2), (-reach, width / 2))])


def write(font, name, path, advance):
    pen = TTGlyphPen(None)
    path.draw(Cu2QuPen(pen, 1.0, reverse_direction=False))
    glyph = font["glyf"][name] = pen.glyph()
    glyph.recalcBounds(font["glyf"])
    font["hmtx"][name] = (round(advance), getattr(glyph, "xMin", 0))


def peak(font, cap, stem):
    """A as a bare dune: no crossbar."""
    width = cap * .92
    mid = width / 2 + 25
    half, foot = stem * .56, stem * 1.13
    return polygon((25, 0), (mid - half, cap), (mid + half, cap), (25 + width, 0), (25 + width - foot, 0), (mid, cap - stem * 1.45), (25 + foot, 0)), width + 50


def rename(font, family):
    names = font["name"]
    for record in list(names.names):
        if record.nameID in (1, 3, 4, 6, 16, 17, 21, 22, 25):
            names.removeNames(nameID=record.nameID)
    for number, text in ((1, family), (2, "Regular"), (3, family + " 1.0"), (4, family), (6, family.replace(" ", "") + "-Regular")):
        names.setName(text, number, 3, 1, 0x409)
        names.setName(text, number, 1, 0, 0)
    font["OS/2"].usWeightClass = 400  # so no renderer adds a second bold


def drop_layout(font):
    for table in ("GSUB", "GPOS", "GDEF", "kern", "STAT", "DSIG"):
        if table in font:
            del font[table]


def main(source):
    out = os.path.join(HERE, "arrakis", "fonts")
    for family, weight in (("Arrakis Text", 500), ("Arrakis Display", 600)):
        make(source, family, weight, out)


def make(source, family, weight, out):
    base = instantiateVariableFont(TTFont(source), {"wght": weight})
    cmap, upm = base.getBestCmap(), base["head"].unitsPerEm
    cap = base["OS/2"].sCapHeight or 700
    stem = (.155 if weight > 550 else .132) * cap
    font = instantiateVariableFont(TTFont(source), {"wght": weight})
    display = family.endswith("Display")
    # decompose first, so composites do not change with their parts
    flat = {n: outline(base, n) for n in base.getGlyphOrder()}
    a_path, a_width = peak(font, cap, stem)
    accents = {}
    for code, name in cmap.items():
        ch = chr(code)
        if ch in "ÀÁÂÃÄÅĀĂǍ":  # keep the accent, swap the letter
            mark = join(flat[name], polygon((-200, -300), (2000, -300), (2000, cap + 8), (-200, cap + 8)), pathops.PathOp.DIFFERENCE)
            box = flat[cmap[ord("A")]].bounds
            shifted = pathops.Path()
            mark.draw(TransformPen(shifted.getPen(), (1, 0, 0, 1, a_width / 2 - (box[0] + box[2]) / 2, 0)))
            accents[name] = join(a_path, shifted, pathops.PathOp.UNION)
    flat[cmap[ord("A")]] = a_path
    flat.update(accents)
    widths = {n: base["hmtx"][n][0] for n in flat}
    for name in (cmap[ord("A")], *accents):
        widths[name] = a_width

    thin = stem * (.42 if display else .36)
    for digit in "0123456789":
        name = cmap[ord(digit)]
        x0, y0, x1, y1 = flat[name].bounds
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if digit == "0":  # the eye of Ibad
            flat[name] = join(flat[name], circle(cx, cy, stem * (.62 if display else .5)), pathops.PathOp.UNION)
        elif display and digit not in "18":  # a cut 8 reads as an S
            at = {"2": .3, "3": .5, "4": .62, "5": .58, "6": .66, "7": .45, "9": .36}[digit]
            flat[name] = join(flat[name], slit(cx, y0 + (y1 - y0) * at, thin, cap * 1.2), pathops.PathOp.DIFFERENCE)
    # one width for all numerals, so counters and percentages do not jitter
    digits = [cmap[ord(d)] for d in "0123456789"]
    same = max(widths[n] for n in digits)
    for name in digits:
        moved = pathops.Path()
        flat[name].draw(TransformPen(moved.getPen(), (1, 0, 0, 1, (same - widths[name]) / 2, 0)))
        flat[name], widths[name] = moved, same

    if display:
        for ch in "ODQSGCB":
            name = cmap[ord(ch)]
            x0, y0, x1, y1 = flat[name].bounds
            flat[name] = join(flat[name], slit((x0 + x1) / 2, (y0 + y1) / 2, thin, cap * 1.2), pathops.PathOp.DIFFERENCE)
        for code, name in cmap.items():  # small letters take the capitals' shapes
            upper = chr(code).upper()
            if len(upper) == 1 and upper != chr(code) and ord(upper) in cmap:
                flat[name], widths[name] = flat[cmap[ord(upper)]], widths[cmap[ord(upper)]]
        track = upm * .055
        for name in widths:
            if widths[name]:
                moved = pathops.Path()
                flat[name].draw(TransformPen(moved.getPen(), (1, 0, 0, 1, track / 2, 0)))
                flat[name], widths[name] = moved, widths[name] + track

    drop_layout(font)
    for table in ("fpgm", "prep", "cvt ", "gasp", "HVAR", "MVAR", "avar", "fvar"):
        if table in font:
            del font[table]
    for name, path in flat.items():
        write(font, name, path, widths[name])
    rename(font, family)
    path = os.path.join(out, family.replace(" ", "") + ".ttf")
    font["head"].modified = font["head"].created
    font.recalcTimestamp = False
    font.save(path)
    print(path, os.path.getsize(path))


if __name__ == "__main__":
    main(sys.argv[1])
