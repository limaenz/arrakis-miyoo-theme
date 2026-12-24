#!/usr/bin/env python3
"""Make the two theme fonts from Jost (SIL OFL 1.1).

  Arrakis Text     Jost at a weight between Regular and Medium, with numerals of one width; for lists.
  Arrakis Display  Jost Book, capitals only, widely spaced, A without a crossbar; for titles, hints and counters.

Usage: python3 tools/build_font.py 'Jost[wght].ttf'
Requires fonttools and skia-pathops. The source is https://github.com/google/fonts/tree/main/ofl/jost. The results are committed, so a normal build does not run this.
"""

import os
import sys

import pathops
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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


def join(a, b, op):
    return pathops.op(a, b, op, fix_winding=True)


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
    for number, text in ((1, family), (2, "Regular"), (3, family + " 1.1"), (4, family), (6, family.replace(" ", "") + "-Regular")):
        names.setName(text, number, 3, 1, 0x409)
        names.setName(text, number, 1, 0, 0)
    # The menu asks for bold in Settings and Apps, and for italics in the hints. SDL_ttf fakes both by smearing and
    # slanting the letters, unless the font says that it already is bold or italic. So these say so, and stay as drawn.
    font["OS/2"].usWeightClass = 400
    font["OS/2"].fsSelection = (font["OS/2"].fsSelection & ~(1 << 6)) | 1 << 5 | 1
    font["head"].macStyle |= 3


def drop_layout(font):
    for table in ("GSUB", "GPOS", "GDEF", "kern", "STAT", "DSIG"):
        if table in font:
            del font[table]


def main(source):
    out = os.path.join(HERE, "arrakis", "fonts")
    for family, weight in (("Arrakis Text", 450), ("Arrakis Display", 430)):
        make(source, family, weight, out)


def make(source, family, weight, out):
    base = instantiateVariableFont(TTFont(source), {"wght": weight})
    cmap, upm = base.getBestCmap(), base["head"].unitsPerEm
    cap = base["OS/2"].sCapHeight or 700
    stem = .112 * cap
    font = instantiateVariableFont(TTFont(source), {"wght": weight})
    display = family.endswith("Display")
    # decompose first, so composites do not change with their parts
    flat = {n: outline(base, n) for n in base.getGlyphOrder()}
    widths = {n: base["hmtx"][n][0] for n in flat}
    if display:
        a_path, a_width = peak(font, cap, stem)
        for code, name in cmap.items():
            if chr(code) in "ÀÁÂÃÄÅĀĂǍ":  # keep the accent, swap the letter
                mark = join(flat[name], polygon((-200, -300), (2000, -300), (2000, cap + 8), (-200, cap + 8)), pathops.PathOp.DIFFERENCE)
                box = flat[cmap[ord("A")]].bounds
                shifted = pathops.Path()
                mark.draw(TransformPen(shifted.getPen(), (1, 0, 0, 1, a_width / 2 - (box[0] + box[2]) / 2, 0)))
                flat[name], widths[name] = join(a_path, shifted, pathops.PathOp.UNION), a_width
        flat[cmap[ord("A")]], widths[cmap[ord("A")]] = a_path, a_width

    # one width for all numerals, so counters and percentages do not jitter
    digits = [cmap[ord(d)] for d in "0123456789"]
    same = max(widths[n] for n in digits)
    for name in digits:
        moved = pathops.Path()
        flat[name].draw(TransformPen(moved.getPen(), (1, 0, 0, 1, (same - widths[name]) / 2, 0)))
        flat[name], widths[name] = moved, same

    if display:
        for code, name in cmap.items():  # small letters take the capitals' shapes
            upper = chr(code).upper()
            if len(upper) == 1 and upper != chr(code) and ord(upper) in cmap:
                flat[name], widths[name] = flat[cmap[ord(upper)]], widths[cmap[ord(upper)]]
        track = upm * .11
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
