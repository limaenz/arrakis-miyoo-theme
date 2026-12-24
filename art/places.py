"""Scenes that belong to one theme only: the sietch by night, the capital at dusk, and Giedi Prime. Loaded by shots.py."""

import math

import models as md
import numpy as np
import people as pp
import studio as st
from caladan import Coast

CARD = (264, 480)


def shoot(*args, **kw):
    from shots import shoot as go
    go(*args, **kw)


def ridge(*args, **kw):
    from shots import Ridge
    return Ridge(*args, **kw)


def crag():
    """Sand where the ground is flat, layered rock where it is steep."""
    m, nodes, links, bsdf = st.material("crag")
    bsdf.inputs["Roughness"].default_value = .9
    bsdf.inputs["Specular IOR Level"].default_value = .15
    geo, split, ramp, noise, mix, bump, squash = (nodes.new(n) for n in (
        "ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeBump", "ShaderNodeMapping"))
    links.new(geo.outputs["Normal"], split.inputs["Vector"])
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = .70, .86
    links.new(split.outputs["Z"], ramp.inputs["Value"])
    mix.data_type = "RGBA"
    links.new(ramp.outputs["Result"], mix.inputs[0])
    mix.inputs[6].default_value, mix.inputs[7].default_value = (.135, .098, .070, 1), (.45, .31, .19, 1)
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    squash.inputs["Scale"].default_value = (.35, .35, 1.7)  # strata
    links.new(geo.outputs["Position"], squash.inputs["Vector"])
    links.new(squash.outputs["Vector"], noise.inputs["Vector"])
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = .5, 12
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .9, .8
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


class Rocks:
    """Cliffs standing in the dunes."""

    def __init__(self, heads, seed=6, rough=1.0, grain=1.0, height=9):
        self.rock, self.land = Coast(heads, seed, rough, grain), st.Dunes(seed + 20, height=height)

    def at(self, x, y):
        return np.maximum(self.rock.at(x, y), self.land.at(x, y))


def glow(name, color, power):
    m, _, _, bsdf = st.material(name)
    bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (*color, 1), power
    return m


def lamp(at, power, color=(1, .62, .30), size=.3):
    import bpy
    data = bpy.data.lights.new("lamp", "POINT")
    data.energy, data.color, data.shadow_soft_size = power, color, size
    ob = bpy.data.objects.new("lamp", data)
    ob.location = at
    bpy.context.collection.objects.link(ob)


# ----------------------------------------------------------- the desert by night
def nt_pair():
    """Shutdown: two Fremen on a crest, and the first moon."""
    st.reset()
    dune = ridge(29, tall=26, bend=8, pace=80, offset=1.7)
    y = float(dune.line(0))
    eye = (-19, y - 1.5, float(dune.at(0, y)) + .4)
    st.ground(dune, eye, 0, st.sand())
    coat = st.plain("cloak", (.10, .078, .058), .93, bump=.2, scale=90)
    for x, dy, pose, tall, turn in ((0, .55, "stand", 1.86, .1), (.35, -.62, "calm", 1.70, .35)):
        pp.person(x, y + dy, float(dune.at(x, y + dy)) - .04, turn, pose, height=tall, cloth=coat)
    st.light(24, 14, 8, (1, .77, .52), (.52, .45, .39), .8)
    st.camera(eye, (0, y + .1, eye[2] + 1.9), 56, shift=(0, .02))
    shoot("nt_pair")


def nt_file():
    """Saving: a file of people on the way home to the rocks."""
    st.reset()
    land = Rocks([(120, 330, 90, 60, 92), (-70, 430, 120, 60, 70), (300, 380, 90, 60, 120)], rough=1.3, grain=2.2, height=6)
    eye = (0, 0, float(land.at(0, 0)) + 5.5)
    st.ground(land, eye, math.radians(90), crag(), rings=1000, spokes=1500, near=1, far=1400)
    for k in range(9):
        x, y = -13 + k * 3.3 + .5 * math.sin(k * 7), 46 + k * 3.1
        pp.person(x, y, float(land.at(x, y)) - .04, math.radians(43), "walk" if k % 3 else "stand", height=1.8 + .1 * math.sin(k * 5), fine=False)
    st.light(200, 20, 8, (1, .78, .55), (.50, .44, .39), .34)
    st.camera(eye, (16, 200, eye[2] + 24), 40)
    shoot("nt_file")


def nt_wall():
    """The page behind the lists: the Shield Wall along the horizon."""
    st.reset()
    land = Rocks([(-60, 760, 330, 90, 88), (420, 700, 220, 110, 128), (-520, 900, 260, 90, 110)], seed=9, rough=1.25, grain=1.9, height=20)
    eye = (0, 0, float(land.at(0, 0)) + 15)
    st.ground(land, eye, math.radians(90), crag(), rings=1000, spokes=1600, near=1, far=2600)
    st.light(172, 15, 7, (1, .77, .54), (.48, .42, .38), .38)
    st.camera(eye, (40, 700, 30), 32, shift=(0, .05))
    shoot("nt_wall")


def nt_rise():
    """Games: Shai-Hulud stands up out of the sand."""
    st.reset()
    land = st.Dunes(5, height=9)
    eye = (0, 0, float(land.at(0, 0)) + 3)
    x, r = 172.0, 21.0

    def heave(px, py, z):
        d = np.hypot(px - x, py)
        q = np.arctan2(py, px - x)
        return z + 13 * np.exp(-((d - r * 1.15) / 15) ** 2) * (.85 + .14 * np.sin(q * 5) + .06 * np.sin(q * 13))
    st.ground(land, eye, 0, st.sand(), change=heave)
    skin = md.worm_skin((.062, .044, .031), (.235, .165, .110), cracks=.3)
    base = float(land.at(x, 0))
    way = np.array([-.80, .22, .56])
    way /= np.linalg.norm(way)
    head = np.array([x - 13, 0, base + 107])
    md.maw(head, way, r * .98, skin, open_=1, lobe=.07)
    neck = head - way * r * .5
    md.worm_body([head - way * (r * .1), neck, neck + (13, -2, -14), (x + 7, -4, base + 52), (x + 2, 0, base + 10), (x, 0, base - 40)], r, skin, ring=.34)
    pp.person(34, 2.4, float(heave(np.array([34.]), np.array([2.4]), land.at(np.array([34.]), np.array([2.4])))[0]) - .03, 0, "stand", height=2.1)
    st.light(118, 30, 9, (1, .77, .52), (.50, .43, .37), .32)
    st.camera(eye, (x, 0, base + 58), 34)
    shoot("nt_rise", *CARD)


def nt_track():
    """Recents: the furrow a worm has left, running to the horizon."""
    st.reset()
    land = st.Dunes(43, height=13)
    eye = (0, 0, float(land.at(0, 0)) + 34)

    def furrow(x, y, z):
        d = y - 26 * np.sin(x / 105 + .3) * np.clip(x / 160, 0, 1.4)
        q = np.abs(d) / 11
        rough = 1 + .10 * np.sin(x / 9 + d * .2) + .05 * np.sin(x / 4)
        return z * (1 - .55 * np.exp(-(q / 2.4) ** 4)) + (3.4 * np.exp(-((q - 1.25) / .42) ** 2) - 4.6 * np.exp(-(q / .95) ** 4)) * rough
    st.ground(land, eye, 0, st.sand(), rings=1200, spokes=1600, near=8, change=furrow)
    st.light(76, 15, 8, (1, .78, .55), (.48, .43, .39), .4)
    st.camera(eye, (170, 3, eye[2] - 22), 27)
    shoot("nt_track", *CARD)


def nt_gate():
    """Favorites: a cleft in the rocks; both moons stand in it (see develop.py)."""
    st.reset()
    land = Rocks([(150, 47, 32, 27, 118), (168, -46, 30, 27, 96), (270, 80, 40, 40, 80)], seed=11, rough=1.4, grain=3.2, height=7)
    eye = (0, 0, float(land.at(0, 0)) + 3)
    st.ground(land, eye, 0, crag(), rings=1000, spokes=1600, near=1, far=900, spread=math.radians(120))
    pp.person(66, -1.5, float(land.at(66, -1.5)) - .04, 0, "walk", height=2.0)
    st.light(140, 24, 8, (1, .80, .58), (.46, .42, .40), .4)
    st.camera(eye, (150, 0, eye[2] + 50), 27)
    shoot("nt_gate", *CARD)


def nt_flier():
    """Expert: an ornithopter coming straight on."""
    st.reset()
    land = Rocks([(260, 90, 60, 60, 60), (330, -110, 80, 60, 84)], seed=15, rough=1.2, grain=2.2, height=16)
    eye = (0, 0, float(land.at(0, 0)) + 4)
    st.ground(land, eye, 0, crag(), rings=1000, spokes=1500, near=1, far=1600)
    md.ornithopter((46, 0, eye[2] + 23), math.radians(176), math.radians(9), math.radians(6), beat=.42)
    st.light(222, 34, 11, (1, .80, .58), (.50, .45, .41), .8)
    st.camera(eye, (46, 0, eye[2] + 16.5), 34)
    shoot("nt_flier", *CARD)


def nt_sietch():
    """Apps: from inside the sietch, looking out."""
    st.reset()
    rng = np.random.default_rng(4)
    rows, around = 420, 420
    t = np.linspace(0, 1, rows)[:, None]
    a = np.linspace(0, 2 * math.pi, around, endpoint=False)[None]
    lumps = st.field(420, 34, rng) * .55 + st.field(420, 12, rng) * .22 + st.field(420, 4, rng) * .05
    lumps = lumps * np.clip(np.abs(np.linspace(-1, 1, around)) * -8 + 8, 0, 1)[None]  # the seam at the back is out of sight
    wide = 5.4 - 2.3 * np.exp(-((t - .92) / .10) ** 2)
    r = wide * (1 + .26 * lumps * (1 - .3 * t))
    x = r * .80 * np.cos(a)
    z = np.maximum(r * 1.45 * np.sin(a) + 5.4, 0)
    y = np.broadcast_to(-9 + 42 * t, x.shape)
    cave = st.grid_mesh("cave", np.stack([x, y, z], -1), rows, around, wrap=True)
    cave.data.materials.append(st.plain("rock", (.20, .140, .095), .9, bump=.7, scale=.9))
    md.box((60, 80, 1), (0, 10, -.42), mat=st.plain("floor", (.22, .155, .10), .55, bump=.25, scale=1.1))
    land = st.Dunes(31, height=22)
    drop = float(land.at(0, 60)) + 9

    class Below:
        def at(self, px, py):
            return land.at(px, py) - drop
    st.ground(Below(), (0, 34, 0), math.radians(90), st.sand(), near=3)
    pp.person(.6, 27, .08, math.radians(90), "stand", height=1.86)
    pp.person(-.75, 28.2, .08, math.radians(80), "calm", height=1.72)
    lamp((-2.3, 9, 2.6), 420)
    lamp((2.1, 19, 2.4), 300)
    ball = glow("globe", (1, .60, .28), 9)
    import bpy
    for at in ((-2.75, 9.4, 2.65), (2.6, 19.2, 2.45)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.16, location=at)
        bpy.context.object.data.materials.append(ball)
    st.light(100, 26, 9, (1, .80, .58), (.50, .45, .41), .8)
    st.camera((0, -7, 1.7), (0, 30, 6.6), 27)
    shoot("nt_sietch", *CARD)


def nt_hooks():
    """Settings: maker hooks, waiting for their worm."""
    st.reset()
    dune = ridge(37, tall=16, bend=8, pace=55, offset=.2)
    x, y = 2.9, float(dune.line(2.9)) + .1
    base = float(dune.at(x, y))
    eye = (0, float(dune.line(0)) + .1, base + .42)

    def pits(px, py, z):
        for dy in (.17, -.20):
            z = z + .03 * np.exp(-(((np.hypot(px - x, py - y - dy) - .07) / .04) ** 2))
        return z
    st.ground(dune, eye, 0, st.sand(ripple=.07), rings=1700, spokes=1800, near=.3, change=pits)
    metal, wrap = st.plain("steel", (.32, .29, .25), .32, .85), st.plain("wrap", (.07, .05, .036), .9, bump=.6, scale=90)
    for dy, lean, turn in ((.17, .13, 1), (-.20, -.10, -1)):
        foot = np.array([x, y + dy, base - .1])
        top = foot + (.05, lean, 1.42)
        way = (top - foot) / np.linalg.norm(top - foot)
        md.rod(foot, top, .013, metal)
        md.rod(foot + way * .62, foot + way * .98, .021, wrap)
        last = top
        for k in range(1, 15):  # the hook itself
            q = k / 14 * math.radians(215)
            now = top + np.array([0, turn * .12 * (1 - math.cos(q)), .12 * math.sin(q)])
            md.rod(last, now, .013 * (1 - .55 * k / 14), metal)
            last = now
    st.light(60, 20, 8, (1, .78, .55), (.50, .44, .39), .5)
    st.camera(eye, (x, y - .02, base + .74), 33)
    shoot("nt_hooks", *CARD)


# ------------------------------------------------------------- the capital
def town(stone, seed, spots):
    """Slabs without windows, all leaning in against the wind."""
    rng = np.random.default_rng(seed)
    for x, y, w, h in spots:
        md.pyramid(x, y, 0, w, w * rng.uniform(.70, .84), h, 7, stone)
        md.slits(x, y - w * .47, 3, w * .7, h * .7, 7, 1.2, stone)


def na_town():
    """The page behind the lists: the city against the last light."""
    st.reset()
    stone = md.concrete((.24, .17, .11))
    land = st.Dunes(51, height=10)
    eye = (0, 0, float(land.at(0, 0)) + 20)
    st.ground(land, eye, math.radians(90), st.sand())
    town(stone, 3, [(-330, 900, 190, 78), (-150, 1010, 150, 112), (20, 940, 210, 62), (190, 1040, 170, 146), (360, 930, 200, 96), (520, 1060, 190, 170), (-520, 1040, 190, 120)])
    md.pyramid(110, 1350, 0, 420, 90, 260, 18, stone)
    st.light(84, 9, 7, (1, .64, .36), (.42, .30, .21), .34)
    st.camera(eye, (40, 900, 34), 34, shift=(0, .04))
    shoot("na_town")


def na_guard():
    """Saving: the guard goes up the great ramp."""
    st.reset()
    stone = md.concrete((.25, .175, .115))
    rise = math.radians(15)
    md.box((400, 14, 160), (80 * math.sin(rise), 47, -80 * math.cos(rise)), (0, -rise, 0), stone)
    for x, y, w, h in ((-170, 520, 130, 120), (120, 640, 150, 190), (330, 700, 170, 150), (-420, 700, 200, 150)):
        md.pyramid(x, y, -60, w, w * .72, h + 60, 9, stone)
    for k in range(15):
        x = -30 + k * 4.5
        pp.person(x, 41.4, x * math.tan(rise) + .02, 0, "walk" if k % 2 else "stand", height=2.05, fine=False)
        md.rod((x + .42, 41.2, x * math.tan(rise)), (x + .42, 41.2, x * math.tan(rise) + 3.7), .04, stone)
    st.light(78, 14, 9, (1, .66, .38), (.42, .30, .21), .28)
    st.camera((0, 2, -3), (2, 60, 8.2), 38)
    shoot("na_guard")


def na_stairs():
    """Recents: a stair between two walls."""
    st.reset()
    stone = md.concrete((.27, .19, .125))
    for k in range(90):
        md.box((14, 1.2, .5), (0, 6 + k * .9, .25 + k * .42), mat=stone, bevel=.02)
    for side in (-1, 1):
        md.box((30, 130, 150), (side * 22.6, 50, 60), (0, side * .06, 0), stone)
        for k in range(7):
            md.box((1.1, 3, 150), (side * 7.3, 10 + k * 12, 60), (0, side * .06, 0), stone, bevel=.1)
    md.box((14, 16, 1), (0, -2.6, -.5), mat=stone)
    k = 17
    pp.person(.6, 6 + k * .9, .5 + k * .42 - .03, math.radians(90), "walk", height=2.0)
    st.light(84, 56, 13, (1, .68, .40), (.45, .33, .24), .7)
    st.camera((0, -6, 1.8), (0, 40, 22), 27)
    shoot("na_stairs", *CARD)


def na_moons():
    """Favorites: an obelisk, and the moons (see develop.py)."""
    st.reset()
    stone = md.concrete((.25, .175, .115))
    md.box((2000, 2000, 1), (400, 0, -.5), mat=st.plain("floor", (.30, .215, .14), .85, bump=.15, scale=.06))
    for x, y, w, h in ((190, -34, 26, 104), (250, 62, 40, 74), (330, -80, 60, 90), (420, 20, 90, 52)):
        md.pyramid(x, y, 0, w, w * .55, h, 9, stone)
    for k in range(7):
        pp.person(50 + 3 * (k % 3), -4 + k * 1.1, 0, math.radians(8), "calm" if k % 2 else "walk", height=1.9, fine=False)
    st.light(120, 14, 8, (1, .64, .36), (.42, .30, .21), .34)
    st.camera((0, 0, 3), (200, 0, 62), 28)
    shoot("na_moons", *CARD)


def na_well():
    """Apps: a hall lit from one opening far above."""
    st.reset()
    stone = md.concrete((.27, .19, .125))
    md.box((40, 60, 1), (0, 20, -.5), mat=st.plain("floor", (.16, .11, .072), .22, bump=.02, scale=.5))
    for side in (-1, 1):
        md.box((4, 60, 70), (side * 11, 20, 35), mat=stone)
        for k in range(5):
            md.box((3, 2.4, 70), (side * 8, 2 + k * 9, 35), mat=stone, bevel=.1)
    md.box((40, 4, 70), (0, 46, 35), mat=stone)
    for k in range(6):  # the far wall steps back towards the light
        md.box((14 - k * 1.6, 3, 4), (0, 43, 4 + k * 7), mat=stone, bevel=.1)
    md.box((40, 26, 4), (0, 1, 62), mat=stone)
    md.box((14, 40, 4), (-13, 32, 62), mat=stone)
    md.box((14, 40, 4), (13, 32, 62), mat=stone)
    pp.person(0, 30, 0, math.radians(90), "stand", height=2.1)
    st.light(262, 70, 34, (1, .66, .38), (.42, .30, .21), .16, soft=1.5)
    st.camera((0, -11, 1.7), (0, 40, 15.5), 27)
    shoot("na_well", *CARD)


def na_fires():
    """Settings: bowls of fire along a wall."""
    st.reset()
    stone, iron = md.concrete((.25, .175, .115)), st.plain("iron", (.05, .036, .026), .5, .6)
    md.box((60, 120, 1), (0, 40, -.5), mat=st.plain("floor", (.15, .10, .066), .30, bump=.03, scale=.7))
    md.box((4, 120, 60), (7.6, 40, 30), mat=stone)
    fire = glow("fire", (1, .40, .10), 16)
    import bpy
    for k in range(6):
        y = 3.6 + k * 6.4
        md.box((2.2, 2.0, 60), (5.2, y + 3.2, 30), mat=stone, bevel=.08)
        md.lathe([(.02, 0), (.42, 0), (.30, .10), (.10, .3), (.09, 1.05), (.30, 1.18), (.62, 1.42), (.66, 1.52), (.60, 1.50), (.02, 1.36)], iron, location=(1.5, y, 0))
        for q in range(9):  # tongues
            a, tall = q * 2.4, .95 - .07 * q
            bpy.ops.mesh.primitive_cone_add(radius1=.17, depth=tall, vertices=14, location=(1.5 + .20 * math.cos(a) * (q > 0), y + .20 * math.sin(a) * (q > 0), 1.44 + tall / 2))
            ob = bpy.context.object
            ob.rotation_euler = (.10 * math.sin(a), .10 * math.cos(a), 0)
            ob.data.materials.append(fire)
        lamp((1.5, y, 2.3), 700, (1, .46, .16), .3)
    pp.person(-.9, 21, 0, math.radians(90), "walk", height=1.9)
    md.pyramid(-46, 190, 0, 60, 34, 66, 9, stone)
    st.light(100, 20, .4, (1, .66, .38), (.30, .22, .17), .12)
    st.camera((-1.6, -4.4, 1.7), (1.2, 12, 3.2), 28)
    shoot("na_fires", *CARD)


# ------------------------------------------------------------- Giedi Prime
def black():
    return st.plain("cloth", (.02, .02, .02), .9)


def gp_balcony():
    """Shutdown: one man above the ranks, and the black sun."""
    st.reset()
    stone = md.concrete((.14, .14, .14))
    md.box((3000, 3000, 1), (0, 900, -60), mat=st.plain("floor", (.40, .40, .40), .8, bump=.1, scale=.03))
    md.box((40, 12, 2), (0, -1.5, -1), mat=stone, bevel=.05)
    md.box((40, .7, .55), (0, 4.0, .26), mat=stone, bevel=.05)
    pp.person(0, 1.2, -.03, math.radians(90) + .1, "stand", height=1.9, cloth=st.plain("cloak", (.05, .05, .05), .92, bump=.2, scale=90))
    for side in (-1, 1):
        for k in range(6):
            md.box((60, 60, 150 + 20 * (k % 3)), (side * (190 + 16 * (k % 2)), 260 + k * 130, 20), mat=stone, bevel=1)
    for i in range(14):
        for j in range(8):  # squares of soldiers, far below
            md.box((13, 9, 2), ((i - 6.5) * 19, 210 + j * 34, -59), mat=stone)
    st.light(100, 24, 8, (1, 1, 1), (.5, .5, .5), .5)
    st.camera((-.5, -6.6, 1.75), (0, 1.2, 1.62), 44)
    shoot("gp_balcony")


def gp_ranks():
    """Saving: ranks cross the white ground, and their shadows with them."""
    st.reset()
    md.box((3000, 3000, 1), (0, 0, -.5), mat=st.plain("floor", (.52, .52, .52), .85, bump=.12, scale=.08))
    cloth = black()
    for i in range(11):
        for j in range(7):
            pp.person(-30 + i * 5.0 + .2 * math.sin(i * 7 + j), -10 + j * 4.6, 0, 0, "walk", height=2.0, cloth=cloth, mirror=(i + j) % 2 > 0, fine=False)
    st.light(148, 17, 8, (1, 1, 1), (.5, .5, .5), .30)
    st.camera((-46, -52, 36), (0, 2, 0), 42)
    shoot("gp_ranks")


def gp_plain():
    """The page behind the lists: monoliths on an empty plain."""
    st.reset()
    stone = md.concrete((.12, .12, .12))
    land = st.Dunes(61, height=5)
    eye = (0, 0, float(land.at(0, 0)) + 14)
    st.ground(land, eye, math.radians(90), st.plain("floor", (.36, .36, .36), .85, bump=.2, scale=.05))
    for x, y, w, h in ((-300, 900, 70, 150), (-205, 960, 40, 96), (210, 900, 60, 210), (290, 980, 44, 120), (380, 900, 80, 170), (40, 1300, 60, 110), (-60, 1500, 50, 140)):
        md.box((w, w * .7, h), (x, y, h / 2), mat=stone, bevel=1)
        md.slits(x, y - w * .36, 3, w * .7, h * .8, 5, 1.6, stone)
    st.light(150, 22, 7, (1, 1, 1), (.5, .5, .5), .3)
    st.camera(eye, (30, 900, 26), 34, shift=(0, .05))
    shoot("gp_plain")


def gp_flier():
    """Expert: a black flier between the towers."""
    st.reset()
    stone = md.concrete((.15, .15, .15))
    for side in (-1, 1):
        for k in range(5):
            md.box((26, 26, 240), (70 + k * 44, side * (33 + 3 * k), 90), mat=stone, bevel=.6)
            md.slits(70 + k * 44, side * (19.5 + 3 * k), 3, 20, 200, 8, 1.4, stone)
    md.box((900, 900, 1), (300, 0, -.5), mat=st.plain("floor", (.42, .42, .42), .8))
    md.ornithopter((44, 0, 26), math.radians(205), math.radians(20), math.radians(8), beat=.1)
    st.light(150, 44, 9, (1, 1, 1), (.6, .6, .6), .5)
    st.camera((0, 0, 3), (44, 0, 20.5), 32)
    shoot("gp_flier", *CARD)


def gp_door():
    """Apps: a round door, and the white day behind it."""
    st.reset()
    stone = md.concrete((.14, .14, .14))
    md.box((60, 90, 1), (0, 20, -.5), mat=st.plain("floor", (.10, .10, .10), .16, bump=.015, scale=.5))
    for y, r, thick in ((34, 6.4, 3), (24, 8.2, 1.6), (14, 9.8, 1.6), (4, 11.2, 1.6)):  # rings, one inside the other
        ob = md.lathe([(r, -thick / 2), (r + 30, -thick / 2), (r + 30, thick / 2), (r, thick / 2), (r, -thick / 2)], stone, around=160)
        ob.rotation_euler = (math.pi / 2, 0, 0)
        ob.location = (0, y, 5.2)
        ob.scale = (.72, 1.35, 1)
    pp.person(0, 28, 0, math.radians(90), "stand", height=2.0, cloth=black())
    st.light(92, 40, 9, (1, 1, 1), (.6, .6, .6), .55)
    st.camera((0, -10, 1.7), (0, 34, 9.6), 28)
    shoot("gp_door", *CARD)


SHOTS = (nt_pair, nt_file, nt_wall, nt_rise, nt_track, nt_gate, nt_flier, nt_sietch, nt_hooks, na_town, na_guard, na_stairs, na_moons, na_well, na_fires,
         gp_balcony, gp_ranks, gp_plain, gp_flier, gp_door)
