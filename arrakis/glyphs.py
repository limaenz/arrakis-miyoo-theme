"""Original glyphs, each drawn on a unit square with a Pen."""

import math

SIN, COS, TAU = math.sin, math.cos, 2 * math.pi


def polar(r, a, cx=.5, cy=.5):
    return cx + r * SIN(a), cy - r * COS(a)


# ---------------------------------------------------------------- thematic
def maw(p, teeth=14):
    """A sandworm's mouth seen from the front."""
    p.circle(.5, .5, .47, .06)
    for ring, (outer, inner, n) in enumerate(((.42, .2, teeth), (.2, .09, teeth // 2))):
        for k in range(n):
            a = TAU * (k + .5 * ring) / n
            half = TAU / n * .4
            p.poly(polar(outer, a - half), polar(outer, a + half), polar(inner, a))


def maw_small(p): maw(p, 8)


def hourglass(p):
    p.line((.22, .1), (.78, .1), w=.09)
    p.line((.22, .9), (.78, .9), w=.09)
    p.line((.28, .12), (.28, .26), (.5, .5), (.28, .74), (.28, .88), w=.06)
    p.line((.72, .12), (.72, .26), (.5, .5), (.72, .74), (.72, .88), w=.06)
    p.poly((.36, .29), (.64, .29), (.5, .44))
    p.poly((.34, .86), (.66, .86), (.5, .66))


def thopter(p):
    """An ornithopter from above: long body, four pairs of insect wings."""
    p.poly((.5, .04), (.57, .16), (.56, .5), (.52, .96), (.48, .96), (.44, .5), (.43, .16))
    for side in (-1, 1):
        for y, tip_y, reach in ((.24, .12, .46), (.31, .27, .48), (.38, .42, .46), (.45, .58, .4)):
            x = .5 + side * .04
            tx = .5 + side * reach
            p.poly((x, y - .015), (tx - side * .06, tip_y - .03), (tx, tip_y), (tx - side * .05, tip_y + .025), (x, y + .02))
    p.line((.43, .92), (.57, .92), w=.035)


def spice(p):
    """A honeycomb of melange crystals."""
    r = .165
    for x, y, full in ((.5, .5, 1), (.5, .2, 0), (.5, .8, 0), (.24, .35, 0), (.76, .35, 1), (.24, .65, 1), (.76, .65, 0)):
        # flat-topped cells pack in this layout
        points = [(x + r * COS(k * math.pi / 3), y + r * SIN(k * math.pi / 3)) for k in range(6)]
        if full:
            p.poly(*points)
        else:
            p.line(*points, points[0], w=.035)


def melange(p):
    """The same crystals for small sizes: three of them."""
    r = .235
    for x, y, full in ((.29, .5, 0), (.655, .29, 1), (.655, .71, 0)):
        points = [(x + r * COS(k * math.pi / 3), y + r * SIN(k * math.pi / 3)) for k in range(6)]
        if full:
            p.poly(*points)
        else:
            inner = [(x + (r - .035) * COS(k * math.pi / 3), y + (r - .035) * SIN(k * math.pi / 3)) for k in range(6)]
            p.line(*inner, inner[0], w=.08)


def gear(p, eye=True):
    p.circle(.5, .5, .33, .1)
    for k in range(8):
        p.line(polar(.34, TAU * k / 8), polar(.43, TAU * k / 8), w=.13)
    if eye:
        p.circle(.5, .5, .11)


def dune(p):
    p.circle(.68, .3, .15)
    p.poly((.02, .84), (.2, .7), (.42, .46), (.52, .62), (.7, .76), (.98, .84))
    p.erase((.42, .5), (.46, .66), (.4, .74), (.46, .845), (.4, .845), (.34, .74), (.41, .64))


def mouse(p):
    """Muad'Dib, the desert mouse."""
    p.circle(.3, .27, .17)
    p.circle(.7, .27, .17)
    p.cut(.3, .27, .08)
    p.cut(.7, .27, .08)
    p.poly((.2, .42), (.5, .3), (.8, .42), (.62, .76), (.5, .88), (.38, .76))
    p.cut(.38, .53, .05)
    p.cut(.62, .53, .05)


def curve(points, steps=8, closed=True):
    """Smooth line through the points (Catmull-Rom)."""
    n, out = len(points), []
    for i in range(n if closed else n - 1):
        a, b, c, d = (points[(i + k) % n] if closed else points[min(max(i + k, 0), n - 1)] for k in (-1, 0, 1, 2))
        for s in range(steps):
            t = s / steps
            out.append(tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - e) * t * t + (3 * q - p - 3 * r + e) * t ** 3)
                             for p, q, r, e in zip(a, b, c, d)))
    return out if closed else out + [points[-1]]


def hood(p):
    """A hooded face, only the eyes lit."""
    p.poly(*curve([(.5, .03), (.7, .12), (.82, .36), (.84, .62), (.97, .93), (.5, .98), (.03, .93), (.16, .62), (.18, .36), (.3, .12)]))
    p.erase(*curve([(.5, .2), (.65, .28), (.69, .48), (.64, .7), (.5, .8), (.36, .7), (.31, .48), (.35, .28)]))
    for s in (-1, 1):
        p.poly((.5 + s * .05, .5), (.5 + s * .11, .455), (.5 + s * .17, .47), (.5 + s * .11, .53))


def hood_off(p):
    hood(p)
    p.erase((.02, .16), (.10, .08), (.98, .90), (.90, .98))
    p.line((.10, .12), (.92, .92), w=.07)


def drop(p):
    p.poly((.5, .06), (.72, .44), (.28, .44))
    p.circle(.5, .62, .29)


# -------------------------------------------------------------- functional
def star(p):
    points = [polar(.46 if k % 2 == 0 else .19, k * math.pi / 5, .5, .53) for k in range(10)]
    p.poly(*points)


def clock(p):
    p.circle(.5, .5, .42, .08)
    p.line((.5, .26), (.5, .5), (.67, .6), w=.08)


def pad(p):
    p.rect(.06, .26, .94, .76, .22, .08)
    p.line((.24, .51), (.42, .51), w=.07)
    p.line((.33, .42), (.33, .6), w=.07)
    p.circle(.64, .57, .055)
    p.circle(.76, .45, .055)


def sliders(p):
    for y, x in ((.25, .66), (.5, .34), (.75, .58)):
        p.line((.12, y), (.88, y), w=.07)
        p.circle(x, y, .11)


def power(p):
    p.arc(.5, .54, .36, -55, 235, .1)
    p.line((.5, .12), (.5, .5), w=.1)


def sun(p):
    p.circle(.5, .5, .18)
    for k in range(8):
        p.line(polar(.31, TAU * k / 8), polar(.42, TAU * k / 8), w=.08)


def wifi(p):
    p.circle(.5, .78, .08)
    for r in (.26, .43, .6):
        p.arc(.5, .78, r, 225, 315, .09)


def speaker(p):
    p.poly((.08, .38), (.25, .38), (.46, .18), (.46, .82), (.25, .62), (.08, .62))
    p.arc(.46, .5, .22, -50, 50, .08)
    p.arc(.46, .5, .4, -50, 50, .08)


def crescent(p):
    p.circle(.48, .52, .38)
    p.cut(.64, .38, .32)


def screen(p):
    p.rect(.08, .18, .92, .72, .07, .08)
    p.line((.34, .87), (.66, .87), w=.08)


def wrench(p):
    p.line((.2, .8), (.58, .42), w=.15)
    p.arc(.68, .32, .21, -10, 280, .13)


def planet(p):
    p.circle(.46, .52, .32)
    p.arc(.46, .52, .44, 285, 80, .05)
    p.circle(.84, .2, .07)


def info(p):
    p.circle(.5, .5, .42, .08)
    p.line((.5, .47), (.5, .71), w=.09)
    p.circle(.5, .29, .06)


def folder(p):
    p.line((.1, .8), (.1, .2), (.4, .2), (.5, .33), (.9, .33), (.9, .8), (.1, .8), w=.08)


def undo(p):
    p.arc(.5, .54, .32, -40, 250, .1)
    p.poly((.48, .04), (.74, .2), (.48, .38))


def search(p):
    p.circle(.42, .42, .28, .1)
    p.line((.64, .64), (.86, .86), w=.13)


def left(p): p.line((.62, .16), (.3, .5), (.62, .84), w=.14)
def right(p): p.line((.38, .16), (.7, .5), (.38, .84), w=.14)


def lock(p):
    p.rect(.2, .45, .8, .9, .07)
    p.arc(.5, .45, .22, 180, 360, .1)


def check(p): p.line((.16, .52), (.4, .76), (.84, .26), w=.13)


def note(p):
    p.circle(.28, .76, .15)
    p.circle(.74, .68, .15)
    p.line((.4, .76), (.4, .2), (.86, .12), (.86, .68), w=.07)
    p.line((.4, .28), (.86, .2), w=.09)


def headphones(p):
    p.arc(.5, .52, .38, 180, 360, .09)
    p.rect(.06, .5, .28, .88, .07)
    p.rect(.72, .5, .94, .88, .07)


def chart(p):
    for x, y in ((.2, .6), (.42, .36), (.64, .5), (.86, .18)):
        p.line((x, .84), (x, y), w=.13)


def battery(p):
    p.rect(.06, .3, .84, .7, .07, .08)
    p.rect(.88, .42, .96, .58, .02)
    p.rect(.18, .42, .56, .58, .02)


def book(p):
    p.line((.5, .24), (.5, .86), w=.05)
    for s in (-1, 1):
        p.line((.5, .24), (.5 + s * .2, .15), (.5 + s * .42, .2), (.5 + s * .42, .78), (.5 + s * .2, .75), (.5, .86), w=.07)


def picture(p):
    p.rect(.06, .14, .94, .86, .06, .08)
    p.poly((.16, .76), (.38, .44), (.54, .62), (.66, .5), (.84, .76))
    p.circle(.7, .32, .07)


def play(p):
    p.rect(.05, .16, .95, .84, .1, .08)
    p.poly((.38, .32), (.7, .5), (.38, .68))


def download(p):
    p.line((.5, .1), (.5, .54), w=.12)
    p.poly((.24, .46), (.76, .46), (.5, .74))
    p.line((.12, .7), (.12, .88), (.88, .88), (.88, .7), w=.09)


def archive(p):
    p.rect(.08, .14, .92, .36, .04)
    p.rect(.14, .32, .86, .88, .04, .08)
    p.line((.38, .54), (.62, .54), w=.09)


def terminal(p):
    p.rect(.05, .12, .95, .88, .08, .08)
    p.line((.22, .34), (.4, .5), (.22, .66), w=.08)
    p.line((.5, .68), (.74, .68), w=.08)


def die(p):
    p.rect(.1, .1, .9, .9, .14, .08)
    for x, y in ((.32, .32), (.68, .32), (.5, .5), (.32, .68), (.68, .68)):
        p.circle(x, y, .075)


def card(p):
    p.poly((.18, .08), (.62, .08), (.84, .3), (.84, .92), (.18, .92))
    for x in (.3, .44, .58):
        p.erase((x, .16), (x + .07, .16), (x + .07, .34), (x, .34))


def swap(p):
    p.line((.16, .34), (.8, .34), w=.09)
    p.line((.62, .16), (.82, .34), (.62, .52), w=.09)
    p.line((.84, .68), (.2, .68), w=.09)
    p.line((.38, .5), (.18, .68), (.38, .86), w=.09)


def cabinet(p):
    p.poly((.22, .06), (.78, .06), (.78, .5), (.9, .62), (.82, .94), (.18, .94), (.1, .62), (.22, .5))
    p.erase((.31, .18), (.69, .18), (.69, .46), (.31, .46))
    p.erase((.3, .6), (.7, .6), (.7, .66), (.3, .66))


def crate(p):
    """A package, seen from its corner."""
    top, left, right, foot = (.5, .08), (.12, .28), (.88, .28), (.5, .94)
    p.line(top, right, (.88, .72), foot, (.12, .72), left, top, w=.075)
    p.line(left, (.5, .49), right, w=.075)
    p.line((.5, .49), foot, w=.075)
    p.line((.31, .18), (.69, .385), w=.06)


def press(p):
    """A finger's worth of button, pushed."""
    p.arc(.5, .60, .34, 0, 360, .08)
    p.circle(.5, .60, .17)
    p.poly((.36, .06), (.64, .06), (.5, .22))


def panes(p):
    p.rect(.05, .14, .95, .86, .06, .08)
    p.line((.5, .16), (.5, .84), w=.07)
    for x in (.18, .62):
        for y in (.34, .5, .66):
            p.line((x, y), (x + .19, y), w=.065)


def layout(p):
    p.rect(.06, .10, .94, .34, .05)
    p.rect(.06, .44, .40, .90, .05, .08)
    p.rect(.52, .44, .94, .62, .05, .08)
    p.rect(.52, .72, .94, .90, .05, .08)


def page(p):
    p.line((.18, .08), (.60, .08), (.82, .30), (.82, .92), (.18, .92), (.18, .08), w=.08)
    p.poly((.58, .10), (.58, .33), (.80, .33))
    for y in (.50, .63, .76):
        p.line((.33, y), (.67, y), w=.065)


def film(p):
    p.rect(.05, .12, .95, .88, .05)
    for x in (.12, .275, .43, .585, .74):
        for y in (.18, .74):
            p.erase((x, y), (x + .10, y), (x + .10, y + .08), (x, y + .08))
    p.erase((.40, .36), (.66, .50), (.40, .64))


def tape(p):
    p.rect(.05, .18, .95, .82, .08, .08)
    p.circle(.32, .47, .11, .08)
    p.circle(.68, .47, .11, .08)
    p.poly((.30, .80), (.36, .67), (.64, .67), (.70, .80))


def renew(p):
    p.arc(.5, .5, .37, -60, 100, .09)
    p.arc(.5, .5, .37, 120, 280, .09)
    p.poly((.56, .00), (.56, .28), (.76, .14))
    p.poly((.44, 1.0), (.44, .72), (.24, .86))
    p.circle(.5, .5, .10)


def chip(p):
    p.rect(.22, .22, .78, .78, .05, .08)
    p.rect(.38, .38, .62, .62, .03)
    for v in (.34, .5, .66):
        p.line((v, .06), (v, .2), w=.07)
        p.line((v, .8), (v, .94), w=.07)
        p.line((.06, v), (.2, v), w=.07)
        p.line((.8, v), (.94, v), w=.07)


def blades(p):
    """Two crysknives, crossed."""
    for s in (-1, 1):
        def at(x, y, s=s):
            return .5 + s * (x - .5), y
        p.poly(at(.10, .04), at(.30, .16), at(.70, .62), at(.62, .70), at(.18, .30))
        p.line(at(.57, .76), at(.76, .57), w=.07)
        p.line(at(.72, .72), at(.90, .90), w=.12)


def dial(p):
    p.arc(.5, .58, .40, 150, 390, .09)
    p.line((.5, .58), (.68, .34), w=.09)
    p.circle(.5, .58, .085)
    p.line((.30, .90), (.70, .90), w=.07)


def shift(p, full=False):
    points = ((.5, .10), (.92, .52), (.70, .52), (.70, .88), (.30, .88), (.30, .52), (.08, .52))
    if full:
        p.poly(*points)
    p.line(*points, points[0], w=.09)


def shifted(p): shift(p, True)


def backspace(p):
    p.line((.06, .5), (.32, .22), (.94, .22), (.94, .78), (.32, .78), (.06, .5), w=.08)
    p.line((.50, .39), (.72, .61), w=.08)
    p.line((.72, .39), (.50, .61), w=.08)


LETTERS = {  # drawn, so the buttons do not depend on a font
    "A": [((.24, .82), (.5, .18), (.76, .82)), ((.34, .62), (.66, .62))],
    "B": [((.32, .2), (.32, .8), (.56, .8), (.7, .65), (.56, .5), (.32, .5)), ((.56, .5), (.66, .35), (.54, .2), (.32, .2))],
    "X": [((.26, .2), (.74, .8)), ((.74, .2), (.26, .8))],
    "Y": [((.26, .2), (.5, .5), (.74, .2)), ((.5, .5), (.5, .8))],
}


def letter(name):
    def draw(p):
        for stroke in LETTERS[name]:
            p.line(*stroke, w=.14)
    return draw
