#!/usr/bin/env python3
"""Make the two theme fonts from Jost (SIL OFL 1.1).

  Arrakis Text     Jost at a weight between Regular and Medium, with numerals of one width; for lists.
  Arrakis Display  Jost Book, capitals only, widely spaced, A without a crossbar; for titles, hints and counters.

Jost has no Greek, Vietnamese, Ukrainian, Chinese, Japanese or Korean, and the menu shows nothing at all for a letter that is missing. So:

  Vietnamese, Ukrainian, Belarusian   composed here from Jost's own parts
  Greek                               Didact Gothic, brought to Jost's height
  Chinese, Japanese, Korean           Noto Sans JP, SC, TC and KR, in this order: the first that has a character gives its shape

Usage: python3 tools/build_font.py FOLDER
The folder holds, from https://github.com/google/fonts/tree/main/ofl: Jost.ttf, DidactGothic-Regular.ttf and NotoSans{JP,SC,TC,KR}.ttf (the variable
fonts, without "[wght]" in the name). Requires fonttools and skia-pathops. The results are committed, so a normal build does not run this.
"""

import math
import os
import sys
import unicodedata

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
    for number, text in ((1, family), (2, "Regular"), (3, family + " 1.2"), (4, family), (6, family.replace(" ", "") + "-Regular")):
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


HERE_TOO = "\u3000\u3001\u3002\u300c\u300d\u300e\u300f\u3010\u3011\u3005\u3006\u301c\u30fb\u30fc"


def wanted(display):
    """Which East Asian characters to carry: what the menu says, both kana, and for lists the everyday characters, so that game names work too."""
    with open(os.path.join(HERE, "tools", "menu-characters.txt"), encoding="utf-8") as f:
        chars = {c for c in f.read() if ord(c) >= 0x1100}
    chars |= set(HERE_TOO) | {chr(k) for k in (*range(0x3041, 0x3097), *range(0x30A1, 0x30F7), *range(0xFF01, 0xFF5F))}
    if not display:
        def rows(codec, first, last):  # the 94 x 94 tables sort characters by use: the first level holds the common ones
            out = set()
            for row in range(first, last + 1):
                for cell in range(1, 95):
                    try:
                        out.add(bytes((row + 0xA0, cell + 0xA0)).decode(codec))
                    except UnicodeDecodeError:
                        pass
            return out
        chars |= rows("euc_jp", 16, 47) | rows("gb2312", 16, 55) | rows("euc_kr", 16, 40)
    return chars


def moved(path, dx=0.0, dy=0.0, sx=1.0, sy=None):
    out = pathops.Path()
    path.draw(TransformPen(out.getPen(), (sx, 0, 0, sx if sy is None else sy, dx, dy)))
    return out


def strokes(points, width):
    """A line with round ends, as an outline: enough for a hook or a horn."""
    out = pathops.Path()
    pen = out.getPen()
    pen.moveTo(points[0])
    for p in points[1:]:
        pen.lineTo(p)
    pen.endPath()
    out.stroke(width, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    out.convertConicsToQuads()
    out.simplify(fix_winding=True)
    return out


def arc(cx, cy, rx, ry, start, end, steps=18):
    return [(cx + rx * math.cos(math.radians(start + (end - start) * k / steps)), cy + ry * math.sin(math.radians(start + (end - start) * k / steps))) for k in range(steps + 1)]


def compose(flat, widths, cmap, cap, small):
    """Letters Jost lacks, from the parts it has. Returns {character: (outline, width)}."""
    out = {}
    pen = 62                                                                  # width of a thin mark
    dot = moved(flat[cmap[ord(".")]], -150)
    hook = strokes([*arc(0, 118, 52, 48, 165, -55), (4, 52), (4, 20)], pen * .86)  # a small question mark without its dot
    marks = {0x0309: (hook, "above"), 0x0323: (dot, "below")}
    for code in (0x0300, 0x0301, 0x0302, 0x0303, 0x0306, 0x0308):
        shape = flat[cmap[code]]
        x0, y0, x1, _ = shape.bounds
        marks[code] = (moved(shape, -(x0 + x1) / 2, -y0), "above")

    def letter(ch):
        if ord(ch) in cmap:
            return flat[cmap[ord(ch)]], widths[cmap[ord(ch)]]
        if ch in out:
            return out[ch]
        parts = unicodedata.normalize("NFD", ch)
        body, wide = letter({"i": "ı"}.get(parts[0], parts[0]))
        big = parts[0].isupper()
        x0, _, x1, _ = body.bounds
        middle, level = (x0 + x1) / 2, (cap + 42 if big else small + 78)
        if "\u031b" in parts:                                                # the horn grows from the right shoulder
            high = cap if big else small
            edge = x1 - (.06 if parts[0] in "uU" else .10) * (x1 - x0)
            body = join(body, strokes([*arc(edge + 6, high + 34, 74, 88, -70, 38)], pen), pathops.PathOp.UNION)
            wide += 46
        above = [m for m in parts[1:] if ord(m) in marks and marks[ord(m)][1] == "above"]
        if any(ord(m) == 0x0323 for m in parts[1:]):
            body = join(body, moved(dot, middle, -190), pathops.PathOp.UNION)
        for k, m in enumerate(above):
            shape = marks[ord(m)][0]
            squeeze = .80 if len(above) > 1 else .92
            if k == 0:
                body = join(body, moved(shape, middle, level, squeeze), pathops.PathOp.UNION)
                first = shape.bounds
            else:                                                             # the tone stands beside the circumflex's peak, or on the breve
                beside = ord(above[0]) == 0x0302 and ord(m) != 0x0303
                dx, dy = (first[2] * squeeze + 34, 44) if beside else (0, first[3] * squeeze + 24)
                body = join(body, moved(shape, middle + dx, level + dy, .70), pathops.PathOp.UNION)
        out[ch] = body, wide
        return out[ch]

    for ch in map(chr, (*range(0x1EA0, 0x1EFA), *map(ord, "ƠơƯư"))):
        letter(ch)
    # Ukrainian and Belarusian
    out["І"], out["Ї"] = letter("I"), letter("Ï")
    out["і"], out["ї"] = letter("i"), letter("ï")
    for ch, mirror in (("Є", "Э"), ("є", "э")):
        path, wide = letter(mirror)
        turned = pathops.Path()
        path.draw(TransformPen(turned.getPen(), (-1, 0, 0, 1, wide, 0)))
        turned.simplify(fix_winding=True)
        out[ch] = turned, wide
    for ch, plain_, high in (("Ґ", "Г", cap), ("ґ", "г", small)):
        path, wide = letter(plain_)
        x1 = path.bounds[2]
        out[ch] = join(path, polygon((x1 - 78, high - 60), (x1, high - 60), (x1, high + 105), (x1 - 78, high + 105)), pathops.PathOp.UNION), wide
    return out


def borrow(folder, chars, weight, display):
    """Characters of the other fonts, at Jost's size: {character: (outline, width)}."""
    out = {}
    for file in ("DidactGothic-Regular", "NotoSansJP", "NotoSansSC", "NotoSansTC", "NotoSansKR"):
        greek = file.startswith("Didact")
        todo = {chr(k) for k in (*range(0x0384, 0x03CF), 0x20AC)} if greek else chars - out.keys()
        source = TTFont(os.path.join(folder, file + ".ttf"))
        if "fvar" in source:
            source = instantiateVariableFont(source, {"wght": weight - 60})  # dense characters need a lighter pen to look as dark
        cmap, glyphs, metrics = source.getBestCmap(), source.getGlyphSet(), source["hmtx"]
        size = 700 / 682 if greek else .94 * 1000 / source["head"].unitsPerEm
        for ch in sorted(todo):
            if ord(ch) in cmap:
                path = pathops.Path()
                glyphs[cmap[ord(ch)]].draw(TransformPen(path.getPen(glyphSet=glyphs), (size, 0, 0, size, 0, 0 if greek else 14)))
                path.simplify(fix_winding=True)
                if greek:  # a little heavier, to stand beside Jost
                    edge = pathops.Path(path)
                    edge.stroke(15, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
                    edge.convertConicsToQuads()
                    path = join(path, edge, pathops.PathOp.UNION)
                out[ch] = path, metrics[cmap[ord(ch)]][0] * size
    return out


def make(folder, family, weight, out):
    source = os.path.join(folder, "Jost.ttf")
    base = instantiateVariableFont(TTFont(source), {"wght": weight})
    cmap, upm = base.getBestCmap(), base["head"].unitsPerEm
    cap = base["OS/2"].sCapHeight or 700
    stem = .112 * cap
    font = instantiateVariableFont(TTFont(source), {"wght": weight})
    display = family.endswith("Display")
    # decompose first, so composites do not change with their parts
    flat = {n: outline(base, n) for n in base.getGlyphOrder()}
    widths = {n: base["hmtx"][n][0] for n in flat}
    new = compose(flat, widths, cmap, cap, base["OS/2"].sxHeight)
    for ch, made in borrow(folder, wanted(display), weight, display).items():
        if ord(ch) not in cmap or 0x370 <= ord(ch) < 0x400:  # Jost has four Greek letters, for formulas only
            new.setdefault(ch, made)
    order = font.getGlyphOrder()
    for ch, (path, wide) in sorted(new.items()):
        name = f"uni{ord(ch):04X}"
        flat[name], widths[name], cmap[ord(ch)] = path, wide, name
        if name not in order:
            order.append(name)
    font.setGlyphOrder(order)
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap.update({code: name for code, name in cmap.items() if code < 0x10000})
    if display:
        a_path, a_width = peak(font, cap, stem)
        for code, name in cmap.items():
            if chr(code) in "ÀÁÂÃÄÅĀĂǍẢẠẤẦẨẪẬẮẰẲẴẶ":  # keep the accent, swap the letter
                mark = join(flat[name], polygon((-200, 0), (2000, 0), (2000, cap + 8), (-200, cap + 8)), pathops.PathOp.DIFFERENCE)
                box = flat[cmap[ord("A")]].bounds
                shifted = pathops.Path()
                mark.draw(TransformPen(shifted.getPen(), (1, 0, 0, 1, a_width / 2 - (box[0] + box[2]) / 2, 0)))
                flat[name], widths[name] = join(a_path, shifted, pathops.PathOp.UNION), a_width
        flat[cmap[ord("A")]], widths[cmap[ord("A")]] = a_path, a_width

    # one width for all numerals, so counters and percentages do not jitter
    digits = [cmap[ord(d)] for d in "0123456789"]
    same = max(widths[n] for n in digits)
    for name in digits:
        flat[name], widths[name] = moved(flat[name], (same - widths[name]) / 2), same

    if display:
        for code, name in cmap.items():  # small letters take the capitals' shapes
            upper = chr(code).upper()
            if 0x370 <= code < 0x400:  # Greek capitals carry no accents
                upper = unicodedata.normalize("NFD", upper)[0]
            if len(upper) == 1 and upper != chr(code) and ord(upper) in cmap:
                flat[name], widths[name] = flat[cmap[ord(upper)]], widths[cmap[ord(upper)]]
        track = upm * .11
        east = {name for code, name in cmap.items() if code >= 0x1100}
        for name in widths:
            if widths[name]:
                wide = track * (.35 if name in east else 1)
                flat[name], widths[name] = moved(flat[name], wide / 2), widths[name] + wide

    drop_layout(font)
    for table in ("fpgm", "prep", "cvt ", "gasp", "HVAR", "MVAR", "avar", "fvar"):
        if table in font:
            del font[table]
    for name, path in flat.items():
        write(font, name, path, widths[name])
    rename(font, family)
    font["post"].formatType = 3.0  # no glyph names: smaller, and nothing reads them
    path = os.path.join(out, family.replace(" ", "") + ".ttf")
    font["head"].modified = font["head"].created
    font.recalcTimestamp = False
    font.save(path)
    print(path, os.path.getsize(path))


if __name__ == "__main__":
    main(sys.argv[1])
