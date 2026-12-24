"""Every shot. blender -b --factory-startup -P art/shots.py -- [--draft] name [name...]"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import models as md  # noqa: E402
import numpy as np  # noqa: E402
import people as pp  # noqa: E402
import studio as st  # noqa: E402

DRAFT = "--draft" in sys.argv
CARD = (264, 480)


def shoot(name, w=640, h=480, samples=64):
    k = .5 if DRAFT else 1
    st.render(name, int(w * k), int(h * k), 14 if DRAFT else samples)


class Ridge:
    """One great dune with a winding crest that runs along +x, on a field of smaller ones."""

    def __init__(self, seed=2, tall=30, bend=16, pace=95, crest=.25, base=.45, offset=0.0):
        self.land, self.tall, self.bend, self.pace, self.crest, self.base, self.offset = st.Dunes(seed), tall, bend, pace, crest, base, offset

    def line(self, x):
        return self.bend * np.sin(np.asarray(x) / self.pace + self.offset) + .3 * self.bend * np.sin(np.asarray(x) / self.pace * 2.3 + 1.1)

    def top(self, x):
        x = np.asarray(x)
        return self.tall * (.80 + self.crest * np.sin(x / 130 + .6 + self.offset) + .05 * np.sin(x / 37))

    def at(self, x, y):
        d = np.asarray(y) - self.line(x)
        top = self.top(x)
        lee = top + d * math.tan(math.radians(33))        # d < 0: the slip face
        windward = top * (1 / (1 + (np.clip(d, 0, None) / 62) ** 1.55))
        face = np.where(d < 0, lee, windward)
        return np.maximum(face, self.land.at(x, y) * self.base)


def mark(z, x, y, px, py, depth, wide, rim=.35):
    d2 = ((x - px) ** 2 + (y - py) ** 2) / wide ** 2
    return z - depth * np.exp(-d2) + depth * rim * np.exp(-((np.sqrt(d2) - 1.6) / .45) ** 2)


def crowd(dune, spots, facing, cloth=None, pose="walk"):
    for i, x in enumerate(spots):
        y = float(dune.line(x))
        pp.person(x, y, float(dune.at(x, y)) - .03, facing, pose if i % 3 else "stand", height=1.75 + .12 * ((i * 7) % 3) / 2, cloth=cloth)


# -------------------------------------------------------------------- shots
def boot():
    """The worm opens before one person: scale is the subject."""
    st.reset()
    land = st.Dunes(5, height=12)
    eye = (0, 0, float(land.at(0, 0)) + 2.2)
    gx, gy, r = 156.0, 6.0, 47
    base = float(land.at(gx, 0))

    def heave(x, y, z):  # sand pushed up around the body, and a hollow in front
        d = np.hypot(x - gx - 8, (y - gy) / 1.12)
        z = z * (1 - .75 * np.exp(-((d / 95) ** 4))) + base * .75 * np.exp(-((d / 95) ** 4))
        q = np.arctan2(y - gy, x - gx)
        z = z + 12 * np.exp(-((d - 54) / 17) ** 2) * (.86 + .16 * np.sin(q * 3 + 1.1) + .05 * np.sin(q * 8 + 2)) + land.at(x * 2.3, y * 2.3) * .14 * np.exp(-((d - 54) / 30) ** 2)
        return z + 1.6 * np.exp(-((x - 24) / 9) ** 2 - (y / 30) ** 2)
    st.ground(land, eye, 0, st.sand(), change=heave)
    skin = md.worm_skin((.062, .044, .031), (.235, .165, .110))
    way = np.array([-1, .62, .34])
    way /= np.linalg.norm(way)
    head = np.array([gx, gy, base + 31])
    md.maw(head, way, r * .93, skin, open_=1, lobe=.075)
    neck = [head - way * (r * k) for k in (.12, .5, 1.0)]
    md.worm_body([*neck, neck[-1] + (44, -48, -10), neck[-1] + (110, -130, -14), neck[-1] + (230, -230, -40)], r, skin)
    z = float(heave(np.array([24.]), np.array([0.]), land.at(np.array([24.]), np.array([0.])))[0])
    pp.person(24, 0, z - .03, .15, "stand")
    st.light(118, 27, 9.5, (1, .76, .50), (.50, .43, .37), .30)
    st.camera(eye, (100, 0, eye[2] + 21), 31)
    shoot("boot")


def rider():
    """Night: a Fremen stands on the back of a worm, hooks set, against the sky."""
    st.reset()
    land = st.Dunes(19, height=9)
    eye = (0, -82, float(land.at(0, -82)) + 7)
    r = 34
    top = 25.0

    def furrow(x, y, z):  # the desert runs off the animal like water off a whale
        d = np.abs(y - 6 * np.sin(x / 90))
        return z + 9 * np.exp(-((d - r * .92) / 9) ** 2) * (.8 + .2 * np.sin(x / 13)) - 3 * np.exp(-((d / 16) ** 2))
    st.ground(land, eye, math.radians(90), st.sand(), change=furrow)
    skin = md.worm_skin((.05, .038, .029), (.20, .145, .10), cracks=.12)
    x = np.linspace(-330, 210, 19)
    md.worm_body([(q, 6 * math.sin(q / 90), top - r + 5.5 * math.sin(q / 74 + 1.15) - max(0, abs(q + 20) - 150) * .10) for q in x[::-1]], r, skin, ring=.36)
    import bpy
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()

    def on_top(px, py):
        hit, where, *_ = bpy.context.scene.ray_cast(graph, (px, py, 200), (0, 0, -1))
        return where.z if hit else 0
    px, py = 9.0, 6 * math.sin(9 / 90)
    z = on_top(px, py)
    size = 3.0  # larger than life, or the rider is four pixels
    pp.person(px, py, z - .05, 0, "ride", height=1.82 * size)
    rope = st.plain("rope", (.05, .04, .03), .9)
    for side in (-1, 1):
        far = px + 13 + side
        hook = (far, py + side * 2.4, on_top(far, py + side * 2.4) + .2)
        md.rod((px + .30 * size, py + side * .2 * size, z + 1.33 * size), hook, .06, rope)
        md.rod(hook, (hook[0] + 1.6, hook[1], hook[2] - 1.2), .12, rope)
    for q, (cx, turn) in enumerate(((-13, 0), (-19.5, .2), (-24.5, -.1))):  # others hold on behind
        pp.person(cx, py + (q % 2) * 1.5, on_top(cx, py) - .05, turn, "calm", height=1.72 * size)
    st.light(-24, 15, 9, (1, .78, .55), (.50, .44, .39), .30)
    st.camera(eye, (4, 0, 27.5), 44)
    shoot("rider")


def walkers():
    """The sandwalk along a crest at dusk."""
    st.reset()
    dune = Ridge(8, tall=34, bend=20, pace=110, offset=.4)
    eye = (-58, -58, float(dune.at(-58, -58)) + 9)
    st.ground(dune, eye, math.radians(44), st.sand())
    crowd(dune, (6, 9.2, 13.5, 16, 20.5, 23.2, 28), math.radians(4))
    st.light(-12, 13, 7, (1, .76, .52), (.48, .42, .38), .4)
    st.camera(eye, (15.5, 0, 30.6), 118, shift=(-.17, 0))
    shoot("walkers")


def field():
    """The menu background: a crest that leads the eye away, light on one side and shade on the other."""
    st.reset()
    dune = Ridge(11, tall=30, bend=15, pace=52, offset=.9)
    eye = (-34, float(dune.line(-34)) - 1, float(dune.at(-34, dune.line(-34))) + 9)
    st.ground(dune, eye, 0, st.sand())
    crowd(dune, (30, 35.5, 39, 46), math.radians(184))
    st.light(74, 11, 7, (1, .77, .54), (.48, .42, .38), .38)
    st.camera(eye, (60, 3, 29), 30, shift=(0, .06))
    shoot("field")


def figure():
    """Seen from behind, hooded, against the light."""
    st.reset()
    dune = Ridge(14, tall=24, bend=9, pace=90, offset=1.0)
    y = float(dune.line(0))
    ground = float(dune.at(0, y))
    eye = (-7.5, y - .5, ground + 1.15)
    st.ground(dune, eye, 0, st.sand())
    pp.person(0, y, ground - .03, .12, "stand", height=1.86, cloth=st.plain("cloak", (.12, .092, .068), .93, bump=.2, scale=90))
    st.light(14, 10, 8, (1, .77, .52), (.52, .45, .39), .8)
    st.camera(eye, (0, y - .25, ground + 1.35), 46)
    shoot("figure")


def mouth(frame=None, count=24):
    """Looking into the worm. With a frame number: one step of the charging loop."""
    st.reset()
    skin = md.worm_skin((.07, .048, .034), (.24, .165, .105))
    phase = 2 * math.pi * (frame or 0) / count
    md.maw((0, 0, 0), (0, 0, 1), 10, skin, open_=1 + .10 * math.sin(phase), spin=(frame or 0) / count)
    md.plug(26)
    st.light(115, 38, 5.5, (1, .80, .58), (.42, .36, .31), .16, soft=4)
    import bpy
    lamp = bpy.data.lights.new("throat", "POINT")
    lamp.energy, lamp.color, lamp.shadow_soft_size = 5200 * (1 + .45 * math.sin(phase)), (1, .42, .12), 1.6
    ob = bpy.data.objects.new("throat", lamp)
    ob.location = (0, 0, -15)
    bpy.context.collection.objects.link(ob)
    st.camera((0, 0, 34), (0, 0, 0), 52)
    if frame is None:
        shoot("mouth", 480, 480)
    else:
        shoot(f"mouth{frame:02d}", 360, 360, 48)


def card_steps():
    """Recents: footprints leading away, not yet covered."""
    st.reset()
    dune = Ridge(17, tall=20, bend=7, pace=60, offset=.3)
    eye = (-3.2, float(dune.line(-3.2)) + .2, float(dune.at(-3.2, dune.line(-3.2))) + 2.0)

    def steps(x, y, z):
        for k in range(64):
            px = -1.6 + k * .74
            py = float(dune.line(px)) + (.16 if k % 2 else -.16)
            near = (np.abs(x - px) < 1.2) & (np.abs(y - py) < 1.2)
            z[near] = mark(z[near], x[near], y[near], px, py, .085, .15)
        return z
    st.ground(dune, eye, 0, st.sand(), rings=1700, spokes=2000, near=.5, change=steps)
    x = 52
    pp.person(x, float(dune.line(x)), float(dune.at(x, dune.line(x))), 0, "walk")
    st.light(66, 11, 7, (1, .78, .55), (.48, .43, .39), .45)
    st.camera(eye, (12, float(dune.line(12)), float(dune.at(12, dune.line(12))) + .1), 30)
    shoot("card_steps", *CARD)


def card_dune():
    """Favorites: one clean crest; the moons are added in the grade."""
    st.reset()
    dune = Ridge(23, tall=30, bend=12, pace=46, offset=2.2)
    eye = (-30, float(dune.line(-30)), float(dune.at(-30, dune.line(-30))) + 6)
    st.ground(dune, eye, 0, st.sand())
    st.light(98, 15, 6.5, (1, .80, .58), (.46, .42, .40), .4)
    st.camera(eye, (40, 0, eye[2] + 9), 30)
    shoot("card_dune", *CARD)


def card_thopter():
    """Expert: an ornithopter low over the sand."""
    st.reset()
    land = st.Dunes(31, height=26)
    eye = (0, 0, float(land.at(0, 0)) + 4)
    st.ground(land, eye, 0, st.sand())
    md.ornithopter((50, 0, eye[2] + 24), math.radians(203), math.radians(13), math.radians(-14), beat=.2)
    st.light(120, 30, 7, (1, .80, .58), (.50, .45, .41), .55)
    st.camera(eye, (50, 0, eye[2] + 16.5), 38)
    shoot("card_thopter", *CARD)


def card_hall():
    """Apps: out of a dark hall in Arrakeen, into the light."""
    st.reset()
    stone = md.concrete((.32, .25, .18))
    md.box((60, 160, 1), (0, 40, -.5), mat=stone)
    for side in (-1, 1):
        md.box((4, 70, 60), (side * 9, 5, 30), mat=stone)
        for k in range(6):
            md.box((1.6, 2.2, 60), (side * 6.7, -8 + k * 8, 30), mat=stone, bevel=.05)
        md.box((20, 3, 60), (side * 12.6, 41, 30), mat=stone, bevel=.05)
    md.box((40, 3, 40), (0, 41, 44), mat=stone, bevel=.05)
    md.box((24, 70, 4), (0, 5, 40), mat=stone)
    pp.person(.5, 33, 0, math.radians(90), "calm")
    md.pyramid(0, 190, 0, 150, 40, 90, 9, stone)
    st.light(104, 40, 9, (1, .82, .60), (.50, .44, .37), .7)
    st.camera((0, -14, 1.7), (0, 40, 12.5), 26)
    shoot("card_hall", *CARD)


def card_thumper():
    """Settings: a thumper planted in the sand."""
    st.reset()
    dune = Ridge(37, tall=16, bend=8, pace=55, offset=.2)
    x, y = 2.35, float(dune.line(2.35)) + .25
    eye = (0, float(dune.line(0)) + .1, float(dune.at(x, y)) + .52)

    def ring(px, py, z):
        for r in (.5, .8, 1.12, 1.46):
            d = np.hypot(px - x, py - y)
            z = z + .022 * np.exp(-((d - r) / .07) ** 2) - .02 * np.exp(-((d - r - .13) / .07) ** 2)
        return z
    st.ground(dune, eye, 0, st.sand(ripple=.09), rings=1700, spokes=1800, near=.3, change=ring)
    md.thumper(x, y, float(dune.at(x, y)))
    st.light(52, 15, 7, (1, .78, .55), (.50, .44, .39), .5)
    st.camera(eye, (x, y - .02, eye[2] + .12), 36)
    shoot("card_thumper", *CARD)


# ------------------------------------------------------------- Giedi Prime
def giedi():
    """A processional way between black monoliths, under a sun that gives no colour."""
    st.reset()
    stone = md.concrete((.13, .13, .13))
    md.box((900, 1600, 1), (0, 600, -.5), mat=st.plain("floor", (.42, .42, .42), .75, bump=.1, scale=.05))
    for side in (-1, 1):
        for k in range(9):
            y, tall = 40 + k * 46, 74 + 26 * math.sin(k * 1.7 + side) + k * 5
            x = side * (44 + 5 * math.sin(k * 2.1))
            md.box((26, 30, tall), (x, y, tall / 2), mat=stone, bevel=.6)
            md.slits(x - side * 13.4, y, 5, 27, tall * .86, 9, 1.6, stone, axis="y")
            md.box((34, 34, 5), (x, y, tall * .93), mat=stone, bevel=.5)
    md.pyramid(0, 620, 0, 210, 34, 150, 16, stone)
    for side in (-1, 1):
        md.box((20, 26, 230), (side * 86, 600, 115), (0, side * -.10, 0), stone, bevel=.6)
    black = st.plain("cloth", (.02, .02, .02), .9)
    for i in range(46):
        pp.person((i % 6 - 2.5) * 4.2, 58 + (i // 6) * 9, 0, math.radians(90), "calm", cloth=black, fine=False)
    st.light(148, 40, 7, (1, 1, 1), (.5, .5, .5), .35)
    st.camera((0, -6, 3.0), (0, 200, 42), 28)
    shoot("giedi")


def gp_sun():
    """Favorites: the black sun over a plain."""
    st.reset()
    stone = md.concrete((.13, .13, .13))
    md.box((9000, 9000, 1), (0, 0, -.5), mat=st.plain("floor", (.42, .42, .42), .8, bump=.2, scale=.02))
    for k, (x, tall) in enumerate(((-60, 60), (-34, 96), (44, 78), (70, 50))):
        md.box((17, 17, tall), (x, 330 + k * 9, tall / 2), mat=stone, bevel=.5)
    st.light(140, 30, 7, (1, 1, 1), (.5, .5, .5), .35)
    st.camera((0, 0, 3), (0, 330, 70), 34)
    shoot("gp_sun", *CARD)


def gp_arena():
    """Games: two people on the floor of the arena."""
    st.reset()
    stone = md.concrete((.16, .16, .16))
    white = st.plain("floor", (.26, .26, .26), .8, bump=.5, scale=.5)
    profile = [(0, 0), (34, 0)]
    r, z = 34, 0
    for k in range(17):
        z += 9 if k == 0 else 2.2
        profile += [(r, z), (r + 3.6, z)]
        r += 3.6
    md.lathe(profile[1:], stone, around=192)
    md.lathe([(0, .02), (34, .02)], white, around=96)
    black = st.plain("cloth", (.02, .02, .02), .9)
    pp.person(-3.2, -2, 0, .4, "stand", cloth=black)
    pp.person(3.6, 1, 0, 3.5, "walk", cloth=black)
    st.light(130, 34, 8, (1, 1, 1), (.5, .5, .5), .32)
    st.camera((0, -60, 50), (.2, -3.5, 0), 88)
    shoot("gp_arena", *CARD)


def gp_corridor():
    """Recents: a corridor of ribs."""
    st.reset()
    stone = md.concrete((.15, .15, .15))
    md.box((40, 400, 1), (0, 150, -.5), mat=st.plain("floor", (.12, .12, .12), .22, bump=.02, scale=.4))
    for k in range(26):
        y = 3 + k * 5.2
        for side in (-1, 1):
            md.box((1.3, 1.5, 17), (side * 5.3, y, 7.6), (0, side * -.26, 0), stone, bevel=.12)
        md.box((3.4, 1.5, 1.4), (0, y, 15.6), mat=stone, bevel=.12)
    black = st.plain("cloth", (.02, .02, .02), .9)
    pp.person(.4, 34, 0, math.radians(90), "calm", cloth=black)
    st.light(98, 24, 8, (1, 1, 1), (.6, .6, .6), .55)
    st.camera((0, -5, 1.6), (0, 60, 8.6), 27)
    shoot("gp_corridor", *CARD)


def gp_fins():
    """Settings: a wall of fins, all rhythm."""
    st.reset()
    stone = md.concrete((.16, .16, .16))
    for k in range(18):
        md.box((1.1, 7, 90), (-15 + k * 2.6, 26 + 7 * math.sin(k * .36), 40), (0, 0, .25), stone, bevel=.06)
    md.box((90, 1, 100), (0, 36, 40), mat=stone)
    for z in (17, 34):
        md.box((60, 4, 1.6), (0, 21, z), mat=stone, bevel=.1)
    st.light(200, 46, 8, (1, 1, 1), (.5, .5, .5), .3)
    st.camera((-9, -26, 2), (0, 26, 23), 38)
    shoot("gp_fins", *CARD)


# ----------------------------------------------------------- New Arrakeen
def arrakeen():
    """A pyramid standing on its head above the crowd."""
    st.reset()
    stone = md.concrete((.27, .19, .125))
    md.box((1600, 1800, 1), (0, 600, -.5), mat=st.plain("floor", (.30, .215, .14), .85, bump=.15, scale=.06))
    md.pyramid(0, 330, 22, 52, 250, 128, 15, stone)
    md.box((44, 44, 24), (0, 330, 12), mat=stone, bevel=.4)
    for side in (-1, 1):
        for k in range(6):
            md.box((18, 24, 62 + 7 * k), (side * (84 + 6 * k), 90 + k * 66, 31 + 3.5 * k), mat=stone, bevel=.5)
            md.slits(side * (74.4 + 6 * k), 90 + k * 66, 3, 20, 50 + 5 * k, 7, 1.4, stone, axis="y")
    md.pyramid(-250, 700, 0, 240, 60, 130, 12, stone)
    md.pyramid(270, 760, 0, 260, 70, 150, 12, stone)
    rng = np.random.default_rng(6)
    for i in range(90):
        side = -1 if i % 2 else 1
        pp.person(side * rng.uniform(5, 26), 30 + (i // 2) * 4.4 + rng.uniform(-1, 1), 0, math.radians(90) + rng.uniform(-.3, .3),
                  ("calm", "walk", "stand")[i % 3], mirror=i % 4 > 1, fine=False)
    st.light(66, 15, 8, (1, .62, .34), (.40, .28, .20), .32)
    st.camera((0, -8, 3.4), (0, 200, 48), 30)
    shoot("arrakeen")


def throne():
    """Shutdown: the emperor at the top of the steps, before a door of light."""
    st.reset()
    stone = md.concrete((.25, .175, .115))
    md.box((400, 400, 1), (0, 100, -.5), mat=st.plain("floor", (.20, .14, .092), .20, bump=.015, scale=.5))
    for k in range(22):
        md.box((46 - k * .7, 60, .40), (0, 48 + k * .95, .2 + k * .4), mat=stone, bevel=.03)
    for side in (-1, 1):
        for k in range(8):
            md.box((5, 4.2, 90), (side * (17.5 + k * .45), 2 + k * 9.5, 45), mat=stone, bevel=.15)
            md.box((1.6, 2.6, 90), (side * (14.4 + k * .45), 2 + k * 9.5, 45), mat=stone, bevel=.1)
        md.box((40, 7, 130), (side * 30.4, 84, 50), (0, side * .075, 0), stone)
    top = 8.8
    y = 48 + 21 * .95 - 30 + .5
    pp.person(0, y, top - .03, math.radians(90), "stand", height=2.7)
    for side in (-1, 1):
        for k in range(9):
            step = max(0, min(21, int((8 + k * 4.4 - 18) / .95) + 1)) * .4
            pp.person(side * (7.6 + .2 * (k % 2)), 8 + k * 4.4, step, math.radians(90 + side * 90), "calm", height=1.95, mirror=side > 0, fine=False)
    st.light(90, 24, 30, (1, .66, .38), (.42, .30, .21), .22, soft=1.2)
    st.camera((0, 1.5, 1.7), (0, 40, 13.2), 36)
    shoot("throne")


def card_knife():
    """Games in the capital: a crysknife, drawn and not yet blooded."""
    st.reset()
    dune = Ridge(41, tall=4, bend=1.5, pace=9, offset=.6)
    x, y = 0.0, float(dune.line(0)) + .2
    base = float(dune.at(x, y))

    def pit(px, py, z):
        d = np.hypot(px - x, py - y)
        return z - .02 * np.exp(-((d / .035) ** 2)) + .010 * np.exp(-(((d - .06) / .022) ** 2))
    eye = (-1.02, y - .10, base + .16)
    st.ground(dune, eye, 0, st.sand(ripple=.035, strength=.35), rings=1500, spokes=1500, near=.2, change=pit)
    md.crysknife(x, y, base - .03, length=.36)
    st.light(38, 24, 9, (1, .70, .44), (.50, .40, .32), .35)
    st.camera(eye, (x, y - .02, base + .235), 56)
    shoot("card_knife", *CARD)


def card_liner():
    """Expert in the capital: a heighliner over the landing field."""
    st.reset()
    metal = md.concrete((.16, .125, .095))
    md.box((9000, 9000, 1), (0, 2000, -.5), mat=st.plain("floor", (.30, .215, .14), .85, bump=.15, scale=.02))
    md.tube((40, 1250, 640), (.52, -.80, .10), 200, 1150, metal)
    for x, y, w, h in ((-150, 760, 60, 44), (120, 900, 90, 60), (-40, 1150, 120, 70), (220, 1200, 90, 100), (-260, 1000, 80, 90)):
        md.box((w, w, h), (x, y, h / 2), mat=metal, bevel=2)
        md.box((w * .6, w * .6, h * .5), (x, y, h * 1.2), mat=metal, bevel=2)
    for k, (x, y, z) in enumerate(((-60, 700, 250), (60, 900, 330), (-20, 620, 160))):
        md.box((16, 34, 9), (x, y, z), (0, 0, .3 * k), metal, bevel=2)
    for i in range(9):
        pp.person(-3 + i * .9 + .3 * math.sin(i * 5), 26 + (i % 3) * 3, 0, math.radians(90), "calm" if i % 2 else "walk", fine=False)
    st.light(150, 24, 8, (1, .68, .40), (.45, .33, .24), .35)
    st.camera((0, 0, 2.4), (0, 1000, 372), 27)
    shoot("card_liner", *CARD)


import caladan as cal  # noqa: E402
import places  # noqa: E402

SHOTS = {f.__name__: f for f in (boot, rider, throne, card_knife, card_liner, *cal.SHOTS, *places.SHOTS, walkers, field, figure, mouth, card_steps, card_dune, card_thopter, card_hall, card_thumper,
                                  giedi, gp_sun, gp_arena, gp_corridor, gp_fins, arrakeen)}

if __name__ == "__main__":
    for name in [a for a in sys.argv[sys.argv.index("--") + 1:] if not a.startswith("--")]:
        if name.startswith("frames"):  # frames:0-7
            lo, hi = map(int, name.split(":")[1].split("-"))
            for k in range(lo, hi + 1):
                mouth(k)
        else:
            pp.forget()
            SHOTS[name]()
        print("DONE", name, flush=True)
