"""Caladan: the ocean world the Atreides leave behind. Wet stone, grass and a grey sea."""

import math

import models as md
import numpy as np
import people as pp
import studio as st

CARD = (264, 480)


def shoot(name, w=640, h=480, samples=64):
    from shots import shoot as take
    take(name, w, h, samples)


class Sea:
    """Wind waves from a spectrum, sharpened at the crests."""

    def __init__(self, seed=3, size=1200.0, n=2048, swell=46.0, height=1.5):
        rng = np.random.default_rng(seed)
        self.size, self.n, self.cell = size, n, size / n
        f = np.fft.fftfreq(n, self.cell) * 2 * math.pi
        kx, ky = np.meshgrid(f, f)
        k = np.hypot(kx, ky) + 1e-9
        peak = 2 * math.pi / swell
        power = np.exp(-1.25 * (peak / k) ** 2) / k ** 4.1 * (np.abs(kx * .5 + ky * .87) / k) ** 3
        z = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * np.sqrt(power)).real
        z /= z.std()
        self.z = height * .62 * (z + .10 * z ** 2 - .10)

    at = st.Dunes.at


class Coast:
    """Land that breaks off into the sea: a height function made of headlands."""

    def __init__(self, heads, seed=5, rough=1.0, grain=1.0):
        self.heads, self.land, self.rough, self.grain = heads, st.Dunes(seed, length=90, height=9, wind=1.1, relax=0), rough, grain

    def at(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        k = self.grain
        n = self.land.at(x * 1.7 * k, y * 1.7 * k) / 9
        m = self.land.at(x * 6.1 * k + 40, y * 6.1 * k) / 9
        out = np.full(x.shape, -6.0)
        for cx, cy, rx, ry, tall in self.heads:
            q = np.hypot((x - cx) / rx, (y - cy) / ry) + self.rough * (.24 * n + .10 * m + .05 * self.land.at(x * 15.3 * k, y * 15.3 * k + 70) / 9)
            rise = 1 / (1 + np.exp((q - 1) * 30))           # the cliff
            top = tall * (1 - .35 * np.clip(q, 0, 1) ** 2) + self.rough * (5 * n + 1.2 * m) / k ** .5
            out = np.maximum(out, -6 + (top + 6) * rise)
        return out


def water():
    m, nodes, links, bsdf = st.material("water")
    bsdf.inputs["Base Color"].default_value = (.012, .022, .024, 1)
    bsdf.inputs["Roughness"].default_value = .13
    bsdf.inputs["Specular IOR Level"].default_value = .55
    geo, noise, bump = (nodes.new(n) for n in ("ShaderNodeNewGeometry", "ShaderNodeTexNoise", "ShaderNodeBump"))
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = .9, 10
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .55, .22
    links.new(geo.outputs["Position"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def turf():
    """Grass where the ground is flat, dark wet rock where it is steep."""
    m, nodes, links, bsdf = st.material("turf")
    bsdf.inputs["Roughness"].default_value = .85
    bsdf.inputs["Specular IOR Level"].default_value = .2
    geo, split, ramp, noise, mix, bump = (nodes.new(n) for n in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeTexNoise",
                                                                 "ShaderNodeMix", "ShaderNodeBump"))
    links.new(geo.outputs["Normal"], split.inputs["Vector"])
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = .62, .86
    links.new(split.outputs["Z"], ramp.inputs["Value"])
    mix.data_type = "RGBA"
    links.new(ramp.outputs["Result"], mix.inputs[0])
    mix.inputs[6].default_value, mix.inputs[7].default_value = (.040, .040, .038, 1), (.082, .098, .046, 1)
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1.3, 12
    links.new(geo.outputs["Position"], noise.inputs["Vector"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .8, .5
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def sea(eye, heading, **more):
    waves = Sea(**more)
    st.ground(waves, eye, heading, water(), rings=1300, spokes=1500, near=1.2, far=9000)
    return waves


def overcast(azimuth=60, elevation=28, strength=1.6, sky=1.0):
    st.light(azimuth, elevation, strength, (.86, .95, 1), (.62, .72, .74), sky, soft=18)


def hull(x, y, z, w, d, h, mat, turn=0.0, lean=0.0):
    """A frigate: a slab with a waist, ribs and a lit slot."""
    import bpy
    root = bpy.data.objects.new("hull", None)
    bpy.context.collection.objects.link(root)
    parts = [md.box((w, d, h * .52), (0, 0, h * .24), mat=mat, bevel=h * .07), md.box((w * .92, d * .9, h * .14), (0, 0, h * -.08), mat=mat, bevel=h * .02),
             md.box((w * .97, d * .96, h * .34), (0, 0, h * -.31), mat=mat, bevel=h * .06), md.box((w * .34, d * .7, h * .12), (0, 0, h * .54), mat=mat, bevel=h * .03)]
    for k in range(13):
        parts.append(md.box((w * .018, d * 1.012, h * .40), (w * (-.42 + .07 * k), 0, h * .24), mat=mat, bevel=h * .004))
    for ob in parts:
        ob.parent = root
    root.location, root.rotation_euler = (x, y, z), (lean, 0, turn)


def cal_ships():
    """Boot: the household ships hang over the water; tomorrow they leave."""
    st.reset()
    land = Coast([(-20, -8, 60, 23, 9.0)], rough=.55)
    eye = (0, -14, 12.4)
    st.ground(land, eye, math.radians(90), turf(), rings=900, spokes=1300, near=.8, far=300)
    sea(eye, math.radians(90), swell=30, height=.8)
    metal = st.plain("hull", (.075, .082, .084), .5, .35, bump=.12, scale=.12)
    hull(14, 330, 112, 190, 80, 58, metal, .10)
    hull(-205, 620, 118, 190, 80, 58, metal, .10)
    hull(265, 760, 150, 190, 80, 58, metal, .10)
    md.box((150, 60, 22), (14, 330, -4), mat=metal, bevel=2)
    dark = st.plain("coat", (.018, .020, .022), .9)
    for x, y, pose in ((-1.7, 7.4, "stand"), (.6, 7.8, "calm"), (2.0, 7.2, "calm")):
        pp.person(x, y, float(land.at(x, y)) - .05, math.radians(90), pose, cloth=dark, height=1.86 if x < 0 else 1.75)
    overcast(120, 30, 1.8)
    st.camera(eye, (4, 120, 44), 29)
    shoot("cal_ships")


def cal_shore():
    """Shutdown: a last look at the sea."""
    st.reset()

    class Beach:
        def at(self, x, y):
            x, y = np.asarray(x), np.asarray(y)
            return -.045 * (y - 6) + .05 * np.sin(x * .35 + y * .2) + .02 * np.sin(x * 1.3 - y)
    eye = (.3, -7.4, 1.65)
    wet = st.plain("wet", (.030, .031, .030), .16, bump=.10, scale=5)
    st.ground(Beach(), eye, math.radians(90), wet, near=.4, far=60)
    sea(eye, math.radians(90), swell=20, height=.36)
    far = Coast([(-520, 900, 260, 200, 150), (-300, 1350, 200, 150, 95), (560, 1500, 300, 200, 175)], rough=.9)
    st.ground(far, (0, 300, 0), math.radians(90), turf(), rings=700, spokes=1100, near=150, far=2200)
    coat = st.plain("coat", (.030, .034, .038), .92, bump=.2, scale=90)
    pp.person(0, 0, .24, math.radians(90) + .1, "stand", height=1.86, cloth=coat)
    overcast(100, 22, 1.2)
    st.camera(eye, (-.22, 0, 1.55), 46)
    shoot("cal_shore")


def cal_cliffs():
    """The page behind the lists: headlands in the mist, one behind the other."""
    st.reset()
    eye = (0, 0, 62)
    sea(eye, math.radians(90), swell=60, height=1.8)
    coast = Coast([(330, 620, 190, 300, 96), (150, 1150, 150, 220, 74), (-420, 1700, 260, 260, 120), (420, 300, 150, 170, 58)], rough=.8)
    st.ground(coast, (0, -50, 0), math.radians(90), turf(), rings=1000, spokes=1500, near=130, far=2600)
    overcast(150, 20, 2.2, .8)
    st.camera(eye, (40, 700, 30), 34)
    shoot("cal_cliffs")


def cal_walk():
    """Saving: the household on the cliff path."""
    from shots import Ridge, crowd
    st.reset()
    dune = Ridge(8, tall=34, bend=20, pace=110, offset=.4)
    eye = (-58, -58, float(dune.at(-58, -58)) + 9)
    st.ground(dune, eye, math.radians(44), turf())
    crowd(dune, (6, 9.2, 13.5, 16, 20.5, 23.2, 28), math.radians(4), cloth=st.plain("coat", (.02, .023, .026), .92))
    overcast(-12, 30, 1.5)
    st.camera(eye, (15.5, 0, 30.6), 118, shift=(-.17, 0))
    shoot("cal_walk")


def cal_path():
    """Recents: the path along the headland."""
    from shots import Ridge
    st.reset()
    hill = Ridge(17, tall=20, bend=7, pace=60, offset=.3)
    eye = (-3.2, float(hill.line(-3.2)) + .2, float(hill.at(-3.2, hill.line(-3.2))) + 2.1)

    def path(x, y, z):  # worn by feet, and by the water that follows them
        d = np.abs(y - hill.line(x) - .25 * np.sin(x / 3.1))
        rough = .05 * np.sin(x * 5.1) * np.sin(y * 6.3) + .04 * np.sin(x * 11.7 + y * 9.1)
        return z + rough * np.clip(d / .6, 0, 1) * 1.3 - .16 * np.exp(-((d / .38) ** 4))
    st.ground(hill, eye, 0, turf(), rings=1700, spokes=2000, near=.5, change=path)
    x = 40
    pp.person(x, float(hill.line(x)), float(hill.at(x, hill.line(x))), 0, "walk", cloth=st.plain("coat", (.02, .023, .026), .92), height=1.95)
    overcast(66, 26, 1.6)
    st.camera(eye, (12, float(hill.line(12)), float(hill.at(12, hill.line(12))) + .1), 30)
    shoot("cal_path", *CARD)


def cal_sea():
    """Favorites: sea stacks; the moon is added in the grade."""
    st.reset()
    eye = (0, 0, 3.4)
    sea(eye, math.radians(90), swell=26, height=.55)
    coast = Coast([(-26, 190, 13, 11, 46), (12, 240, 9, 8, 30), (34, 320, 16, 12, 60)], rough=1.3, grain=4.5)
    st.ground(coast, (0, 0, 0), math.radians(90), turf(), rings=900, spokes=2600, near=120, far=420, spread=math.radians(60))
    overcast(80, 24, 1.2, .8)
    st.camera(eye, (0, 200, 46), 30)
    shoot("cal_sea", *CARD)


def cal_duel():
    """Games: training before a window, blades and shields."""
    st.reset()
    stone = md.concrete((.085, .088, .086))
    md.box((30, 40, 1), (0, 8, -.5), mat=st.plain("floor", (.04, .042, .042), .14, bump=.02, scale=.6))
    for side in (-1, 1):
        md.box((2, 40, 24), (side * 7, 8, 12), mat=stone)
        md.box((4.6, 1, 24), (side * 4.9, 13, 12), mat=stone, bevel=.05)
    for x in (-1.55, 0, 1.55):
        md.box((.22, .5, 24), (x, 13, 12), mat=stone)
    for z in range(2, 24, 3):
        md.box((6, .4, .16), (0, 13, z), mat=stone)
    dark, steel = st.plain("cloth", (.014, .016, .018), .85), st.plain("steel", (.6, .62, .62), .2, .9)
    pp.person(-.92, 5, 0, .15, "ride", cloth=dark, height=1.86)
    pp.person(.98, 5.4, 0, math.pi - .1, "walk", cloth=dark, height=1.9)
    md.rod((-.60, 4.85, 1.36), (-.02, 4.8, 1.74), .014, steel)
    md.rod((.75, 5.7, 1.05), (.14, 5.6, 1.40), .014, steel)
    overcast(92, 34, 3.2, 1.0)
    st.camera((0, -4.8, 1.2), (0, 6, 2.75), 30)
    shoot("cal_duel", *CARD)


def cal_thopter():
    """Expert: an ornithopter leaves the cliffs."""
    st.reset()
    eye = (0, 0, 9)
    sea(eye, 0, swell=34, height=.9)
    coast = Coast([(420, -120, 130, 90, 70), (640, 70, 160, 80, 96)], rough=.8)
    st.ground(coast, (100, 0, 0), 0, turf(), rings=800, spokes=1400, near=120, far=900)
    md.ornithopter((50, 0, eye[2] + 21), math.radians(203), math.radians(13), math.radians(-10), beat=.2)
    overcast(120, 34, 2.0)
    st.camera(eye, (50, 0, eye[2] + 13.5), 38)
    shoot("cal_thopter", *CARD)


def cal_hall():
    """Apps: the great window of the castle."""
    st.reset()
    stone = md.concrete((.095, .098, .094))
    md.box((40, 90, 1), (0, 20, -.5), mat=st.plain("floor", (.045, .047, .046), .16, bump=.03, scale=.5))
    for side in (-1, 1):
        md.box((3, 90, 40), (side * 8, 20, 20), mat=stone)
        for k in range(6):
            md.box((1.4, 1.6, 40), (side * 5.9, -4 + k * 7, 20), mat=stone, bevel=.05)
            md.box((1.2, 1.3, 9), (side * 3.4, -4 + k * 7, 19.5), (0, side * -.75, 0), stone, bevel=.05)
        md.box((5.6, 2, 40), (side * 5.0, 38, 20), mat=stone, bevel=.05)
    md.box((18, 2, 20), (0, 38, 28), mat=stone)
    for x in (-1.1, 0, 1.1):
        md.box((.16, .4, 20), (x, 38, 9), mat=stone)
    for z in (3, 6, 9, 12, 15):
        md.box((5, .3, .12), (0, 38, z), mat=stone)
    pp.person(.5, 29, 0, math.radians(90), "calm", cloth=st.plain("coat", (.014, .016, .018), .9))
    overcast(90, 30, 4.0, 1.0)
    st.camera((0, -12, 1.7), (0, 38, 9.4), 27)
    shoot("cal_hall", *CARD)


def cal_globe():
    """Settings: a glowglobe waits on its suspensors."""
    import bpy
    st.reset()
    stone = md.concrete((.10, .098, .090))
    md.box((12, 40, .2), (0, 8, -.1), mat=st.plain("floor", (.05, .05, .048), .18, bump=.03, scale=1.5))
    for side in (-1, 1):
        md.box((1, 40, 9), (side * 2.6, 8, 4.5), mat=stone)
        for k in range(8):
            md.box((.5, .55, 9), (side * 1.95, 1.5 + k * 2.6, 4.5), mat=stone, bevel=.04)
    md.box((8, 40, .4), (0, 8, 6.4), mat=stone)
    glass, _, _, bsdf = st.material("globe")
    bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (1, .66, .34, 1), 7
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.30, segments=64, ring_count=32, location=(0, 3.4, 1.95))
    bpy.context.object.data.materials.append(glass)
    bpy.ops.object.shade_smooth()
    brass = st.plain("brass", (.20, .15, .09), .3, .9)
    for h, r in ((1.95, .335), (2.07, .305), (1.83, .305)):
        md.lathe([(r, h - .012), (r + .018, h - .012), (r + .018, h + .012), (r, h + .012), (r, h - .012)], brass, location=(0, 3.4, 0))
    lamp = bpy.data.lights.new("globe", "POINT")
    lamp.energy, lamp.color, lamp.shadow_soft_size = 170, (1, .66, .36), .36
    ob = bpy.data.objects.new("globe", lamp)
    ob.location = (0, 3.0, 1.95)
    bpy.context.collection.objects.link(ob)
    for z, y in ((2.6, 10.5), (2.6, 17)):
        far = bpy.data.objects.new("far", lamp)
        far.location = (0, y, z)
        bpy.context.collection.objects.link(far)
    st.light(90, 20, .2, (.8, .9, 1), (.5, .6, .62), .10)
    st.camera((0, -1.6, 1.35), (0, 3.4, 1.86), 30)
    shoot("cal_globe", *CARD)


SHOTS = (cal_ships, cal_shore, cal_cliffs, cal_walk, cal_path, cal_sea, cal_duel, cal_thopter, cal_hall, cal_globe)
