"""Things that stand in the desert: worm, people, ornithopter, thumper and architecture. All modelled in code."""

import math

import bpy
import numpy as np
import studio as st
from mathutils import Matrix, Vector


def soft(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# -------------------------------------------------------------------- worm
def worm_skin(dark=(.115, .080, .055), light=(.30, .215, .145), cracks=.7):
    """Hide like cracked, sand-polished stone, with dust in the folds."""
    m, nodes, links, bsdf = st.material("worm")
    bsdf.inputs["Roughness"].default_value = .82
    bsdf.inputs["Specular IOR Level"].default_value = .25
    coords = nodes.new("ShaderNodeTexCoord")
    scales = nodes.new("ShaderNodeTexVoronoi")
    scales.feature = "DISTANCE_TO_EDGE"
    scales.inputs["Scale"].default_value = .55
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = .35, 12
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*dark, 1), (*light, 1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .34, .68
    links.new(coords.outputs["Object"], scales.inputs["Vector"])
    links.new(coords.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    b1, b2 = nodes.new("ShaderNodeBump"), nodes.new("ShaderNodeBump")
    b1.inputs["Strength"].default_value, b1.inputs["Distance"].default_value = cracks, .5
    b2.inputs["Strength"].default_value, b2.inputs["Distance"].default_value = .8, .9
    links.new(scales.outputs["Distance"], b1.inputs["Height"])
    links.new(noise.outputs["Fac"], b2.inputs["Height"])
    links.new(b1.outputs["Normal"], b2.inputs["Normal"])
    links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
    if cracks < .5:  # seen from close by: fine wrinkles do what the cracks do from afar
        fine, b3 = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump")
        fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value, fine.inputs["Roughness"].default_value = 1.5, 12, .7
        squash = nodes.new("ShaderNodeMapping")
        squash.inputs["Scale"].default_value = (1.8, 1, .28)
        b3.inputs["Strength"].default_value, b3.inputs["Distance"].default_value = .7, .55
        links.new(coords.outputs["Object"], squash.inputs["Vector"])
        links.new(squash.outputs["Vector"], fine.inputs["Vector"])
        links.new(fine.outputs["Fac"], b3.inputs["Height"])
        links.new(b2.outputs["Normal"], b3.inputs["Normal"])
        links.new(b3.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def frame_to(ob, position, direction):
    ob.matrix_world = Matrix.Translation(Vector(position)) @ Vector(direction).to_track_quat("Z", "Y").to_matrix().to_4x4()


def maw(position, direction, radius, skin, open_=1.0, spin=0.0, seed=9, lobe=.045):
    """The mouth: a heavy rim, a throat that falls away, and ring after ring of fine baleen."""
    rings, around = 260, 480
    a = np.linspace(0, 2 * math.pi, around, endpoint=False)
    s = np.linspace(0, 1, rings)
    # profile from the outside of the lip, over it, down the throat: (radius, height)
    keys = np.array([[1.0, -.35], [1.06, -.1], [1.05, .10], [.97, .22], [.86, .20], [.76, .06], [.66, -.18], [.54, -.55], [.42, -1.1], [.30, -1.9], [.2, -3.0]])
    k = np.linspace(0, 1, len(keys))
    r, z = np.interp(s, k, keys[:, 0]), np.interp(s, k, keys[:, 1])
    kernel = np.hanning(25) / np.hanning(25).sum()
    r, z = (np.convolve(np.pad(q, 12, "edge"), kernel, "valid") for q in (r, z))
    inner = soft(.36, .5, s)
    r = np.where(inner > 0, r * (1 - inner * (1 - open_) * .5), r)
    lobes = 1 + (lobe * np.cos(3 * a)[None] + .02 * np.sin(5 * a + 1)[None]) * np.exp(-((s - .28) / .2) ** 2)[:, None]
    crease = 1 + (.012 * np.sin(61 * a)[None] + .01 * np.sin(97 * a + 2)[None]) * (.35 + inner[:, None])
    fold = 1 + .02 * np.sin(s * 95)[:, None] * inner[:, None]
    R = r[:, None] * lobes * crease * fold
    v = np.stack([R * np.cos(a)[None], R * np.sin(a)[None], np.broadcast_to(z[:, None], R.shape)], -1) * radius
    parts = [st.grid_mesh("maw", v, rings, around, wrap=True)]
    parts[0].data.materials.append(skin)

    rng = np.random.default_rng(seed)
    bone = st.plain("baleen", (.30, .215, .135), .5)
    verts, faces = [], []
    for ring, (at, count, long, thick) in enumerate(((.85, 300, .30, .0085), (.78, 280, .34, .0085), (.70, 250, .34, .008), (.62, 220, .33, .008),
                                                     (.54, 190, .30, .0075), (.46, 160, .26, .007), (.38, 130, .2, .0065))):
        height = float(np.interp(at, r[::-1][:180], z[::-1][:180]))
        at_r = at * (1 - (1 - open_) * .5 * soft(.36, .5, np.array(.7)))
        turn = 1.1 * 2 * math.pi / count * math.sin(2 * math.pi * spin + ring * .8)  # sways like weed, ring after ring; whole at spin = 1
        for i in range(count):
            q = 2 * math.pi * (i + rng.uniform(-.3, .3)) / count + turn
            size = long * rng.uniform(.65, 1.1)
            lean = rng.uniform(.25, .6)  # towards the viewer
            out = np.array([math.cos(q), math.sin(q), 0])
            tang = np.array([-math.sin(q), math.cos(q), 0])
            root = out * at_r + np.array([0, 0, height])
            tip = root - out * size * .92 + np.array([0, 0, size * lean * .55]) + tang * rng.uniform(-.03, .03)
            mid = (root + tip) / 2 + np.array([0, 0, size * .13])
            n = len(verts)
            for centre, w in ((root, thick), (mid, thick * .72)):
                verts += [centre + tang * w, centre + np.array([0, 0, w * 1.3]), centre - tang * w, centre - np.array([0, 0, w * 1.3])]
            verts.append(tip)
            for e in range(4):
                f = (e + 1) % 4
                faces += [(n + e, n + f, n + 4 + f, n + 4 + e), (n + 4 + e, n + 4 + f, n + 8)]
    mesh = bpy.data.meshes.new("baleen")
    mesh.from_pydata((np.array(verts) * radius).tolist(), [], faces)
    ob = bpy.data.objects.new("baleen", mesh)
    bpy.context.collection.objects.link(ob)
    mesh.materials.append(bone)
    parts.append(ob)
    for ob in parts:
        frame_to(ob, position, direction)
    return parts


def worm_body(points, radius, skin, ring=.42, seed=5):
    """The animal behind the mouth: a tube of overlapping plates along a path (from the head backwards)."""
    path = np.array(points, float)
    step = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    rows, around = 620, 360
    t = np.linspace(0, step[-1], rows)
    line = np.stack([np.interp(t, step, path[:, k]) for k in range(3)], -1)
    kernel = np.hanning(121) / np.hanning(121).sum()
    line = np.stack([np.convolve(np.pad(line[:, k], 60, "reflect", reflect_type="odd"), kernel, "valid") for k in range(3)], -1)
    ahead = np.gradient(line, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    side = np.cross(ahead, [0, 0, 1.0])
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, ahead)
    a = np.linspace(0, 2 * math.pi, around, endpoint=False)
    rng = np.random.default_rng(seed)
    wave = sum(rng.uniform(.3, 1) * np.sin(k * a + rng.uniform(0, 6)) for k in (3, 5, 8, 13)) / 3
    u = (t / (ring * radius))[:, None] + .10 * wave[None]
    saw = u - np.floor(u)
    plate = .07 * (1 - saw) ** .6 - .05 * np.exp(-((saw - .97) / .035) ** 2)  # each ring laps over the next
    seams = .010 * np.sin(47 * a + np.floor(u) * 2.1) * (1 - saw) + .008 * np.sin(83 * a + np.floor(u) * 4)
    r = radius * (1 + plate + seams)
    v = line[:, None] + r[..., None] * (np.cos(a)[None, :, None] * side[:, None] + np.sin(a)[None, :, None] * up[:, None])
    ob = st.grid_mesh("worm", v, rows, around, wrap=True)
    ob.data.materials.append(skin)
    return ob


def rod(a, b, r, mat):
    """A straight bar between two points: ropes, hooks, blades."""
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=(b - a).length, vertices=12, location=(a + b) / 2)
    ob = bpy.context.object
    ob.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    ob.data.materials.append(mat)
    return ob


def crysknife(x, y, z, length=.30, lean=.10):
    """A blade ground from a worm's tooth, standing in the sand."""
    tooth = st.plain("tooth", (.72, .64, .50), .32, bump=.12, scale=30)
    grip = st.plain("grip", (.05, .036, .026), .8, bump=.6, scale=120)
    rows, around = 120, 48
    s = np.linspace(0, 1, rows)
    a = np.linspace(0, 2 * math.pi, around, endpoint=False)
    wide = np.interp(s, [0, .1, .35, .7, .9, 1], [.0005, .013, .0245, .0265, .021, .014])  # tip in the sand at s = 0
    thick = wide * .34
    bend = .075 * (1 - s) ** 2
    lens = np.abs(np.sin(a)) ** 1.6 * np.sign(np.sin(a))
    v = np.stack([bend[:, None] + wide[:, None] * np.cos(a), thick[:, None] * lens, np.broadcast_to((s * length)[:, None], (rows, around))], -1)
    blade = st.grid_mesh("blade", v, rows, around, wrap=True)
    blade.data.materials.append(tooth)
    turns = [(.0135 + .0014 * (k % 2), length + .004 + k * .0042) for k in range(26)]
    handle = lathe([(0, length - .002), (.019, length), (.019, length + .006)] + [(r, h + .004) for r, h in turns] + [(.018, length + .122), (.014, length + .132), (0, length + .134)], grip)
    for ob in (blade, handle):
        ob.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(lean, 4, "Y") @ Matrix.Rotation(1.25, 4, "Z")


def tube(position, direction, radius, length, mat, wall=.12, ribs=26):
    """A Guild heighliner: a hollow cylinder large enough to hold cities."""
    keys = []
    for k in range(ribs):
        x0, x1 = -length / 2 + length * k / ribs, -length / 2 + length * (k + .82) / ribs
        keys += [(radius, x0), (radius, x1), (radius * .985, x1), (radius * .985, x1 + length / ribs * .18)]
    keys += [(radius * (1 - wall), length / 2)] + [(radius * (1 - wall - .012 * (k % 2)), length / 2 - length * k / 40) for k in range(41)] + [(radius, -length / 2)]
    ob = lathe(keys, mat, around=160)
    frame_to(ob, position, direction)
    return ob


def plug(depth):
    """Close the far end of the throat."""
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -depth))
    bpy.context.object.data.materials.append(st.plain("dark", (.004, .003, .002), 1))


# --------------------------------------------------------------- machines
def box(size, location, rotation=(0, 0, 0), mat=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location, rotation=rotation)
    ob = bpy.context.object
    ob.scale = size
    if mat:
        ob.data.materials.append(mat)
    if bevel:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = bevel, 3
    return ob


def lathe(profile, mat, around=64, location=(0, 0, 0)):
    """Turn (radius, height) pairs around the z axis."""
    a = np.linspace(0, 2 * math.pi, around, endpoint=False)
    pr = np.asarray(profile, float)
    v = np.stack([pr[:, :1] * np.cos(a), pr[:, :1] * np.sin(a), np.broadcast_to(pr[:, 1:], (len(pr), around))], -1)
    ob = st.grid_mesh("lathe", v, len(pr), around, wrap=True, smooth=False)
    ob.location = location
    ob.data.materials.append(mat)
    return ob


def ornithopter(position, heading=0.0, bank=0.0, pitch=0.0, scale=1.0, beat=.25):
    """Dragonfly-like flier: glazed nose, thin tail and four pairs of blade wings."""
    metal = st.plain("hull", (.10, .088, .072), .5, .55, bump=.12, scale=3)
    glass = st.plain("glass", (.02, .022, .025), .12, .2)
    blade = st.plain("blade", (.16, .135, .105), .45, .3)
    root = bpy.data.objects.new("thopter", None)
    bpy.context.collection.objects.link(root)
    parts = []
    rows, around = 90, 40
    s = np.linspace(0, 1, rows)
    a = np.linspace(0, 2 * math.pi, around, endpoint=False)
    x = 6.5 - 21 * s
    wide = np.interp(s, [0, .03, .12, .25, .38, .5, .62, .85, 1], [.05, .75, 1.45, 1.75, 1.6, .95, .5, .34, .12])
    tall = np.interp(s, [0, .03, .12, .25, .38, .5, .62, .85, 1], [.05, .7, 1.45, 1.8, 1.7, 1.05, .55, .42, .3])
    mid = np.interp(s, [0, .12, .3, .5, 1], [-.5, -.1, .1, .35, .75])
    c, q = np.cos(a), np.sin(a)
    boxy = (np.abs(c) ** 2.6 + np.abs(q) ** 2.6) ** (-1 / 2.6)
    v = np.stack([np.broadcast_to(x[:, None], (rows, around)), wide[:, None] * c * boxy, mid[:, None] + tall[:, None] * q * boxy], -1)
    hull = st.grid_mesh("hull", v, rows, around, wrap=True)
    hull.data.materials.append(metal)
    hull.data.materials.append(glass)
    for poly in hull.data.polygons:
        if 2.4 < poly.center[0] < 6.2 and poly.center[2] > -.15:
            poly.material_index = 1
    parts.append(hull)
    for side in (-1, 1):
        parts.append(box((4.6, .9, 1.0), (.2, side * 1.7, .75), mat=metal, bevel=.25))
        for k in range(4):
            sweep = math.radians((24, 8, -9, -26)[k])
            lift = beat * (1 if k % 2 else -1) + .05
            span, chord = np.linspace(0, 1, 40), np.linspace(-.5, .5, 9)
            wide_at = np.interp(span, [0, .08, .3, .72, .93, 1], [.22, .30, .95, 1.0, .62, .08])
            ob = st.grid_mesh("blade", np.stack([wide_at[:, None] * chord + .12 * np.sin(span * 3)[:, None], np.broadcast_to(span[:, None] - .5, (40, 9)),
                                                 np.broadcast_to(.05 * np.cos(chord * math.pi), (40, 9))], -1), 40, 9)
            ob.data.materials.append(blade)
            ob.modifiers.new("thick", "SOLIDIFY").thickness = .03
            ob.matrix_world = (Matrix.Translation((1.6 - 1.05 * k, side * 1.9, 1.15)) @ Matrix.Rotation(-side * sweep, 4, "Z") @ Matrix.Rotation(side * lift, 4, "X")
                               @ Matrix.Translation((0, side * 6.75, 0)) @ Matrix.Rotation(.85, 4, "Y") @ Matrix.Diagonal((1.25, 14, 1, 1)))
            parts.append(ob)
        parts.append(box((1.4, 1.9, .06), (-13.6, side * .8, .95), (side * .35, 0, side * .3), metal))
        parts.append(box((3.6, .14, .14), (1.2, side * 1.5, -2.5), mat=metal))
        for px in (0, 2.4):
            parts.append(box((.12, .12, 1.4), (px, side * 1.3, -1.85), (side * -.25, 0, 0), metal))
    bpy.context.view_layer.update()
    for ob in parts:
        ob.parent = root
    root.matrix_world = (Matrix.Translation(Vector(position)) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Rotation(-pitch, 4, "Y") @ Matrix.Rotation(bank, 4, "X")
                         @ Matrix.Scale(scale, 4))
    return root


def thumper(x, y, z):
    """The machine that calls the worm."""
    dark = st.plain("steel", (.06, .055, .05), .42, .8, bump=.08, scale=20)
    worn = st.plain("brass", (.30, .20, .10), .38, .85, bump=.1, scale=25)
    lathe([(0, -.4), (.05, -.4), (.05, .12), (.085, .13), (.085, .30), (.06, .31), (.06, .62), (.092, .63), (.1, .66), (.1, .80), (.085, .83), (.05, .84), (.05, .98), (.075, .99),
           (.075, 1.09), (.03, 1.12), (0, 1.12)], dark, location=(x, y, z))
    for h in (.2, .36, .46, .56, .73, 1.04):
        lathe([(.0, h - .012), (.112 if h == .73 else .092, h - .012), (.112 if h == .73 else .092, h + .012), (0, h + .012)], worn, location=(x, y, z))
    for k in range(3):
        q = 2 * math.pi * k / 3 + .5
        ob = box((.026, .05, .62), (x + .17 * math.cos(q), y + .17 * math.sin(q), z + .2), mat=dark, bevel=.006)
        ob.rotation_euler = Vector((-math.cos(q) * .33, -math.sin(q) * .33, 1)).to_track_quat("Z", "X").to_euler()


# ------------------------------------------------------------ architecture
def concrete(color=(.20, .165, .13)):
    m = st.plain("concrete", color, .9, bump=.25, scale=.12)
    return m


def slits(x, y, z, w, h, n, depth, mat, axis="x"):
    """A row of deep vertical fins."""
    for k in range(n):
        t = (k + .5) / n - .5
        place = (x + t * w, y, z + h / 2) if axis == "x" else (x, y + t * w, z + h / 2)
        size = (w / n * .45, depth, h) if axis == "x" else (depth, w / n * .45, h)
        box(size, place, mat=mat)


def pyramid(x, y, z, base, top, height, steps, mat, turn=0.0):
    """A stepped pyramid; with top wider than base it stands on its head."""
    for k in range(steps):
        t = k / max(1, steps - 1)
        side = base + (top - base) * t
        box((side, side, height / steps * .93), (x, y, z + height * (k + .5) / steps), (0, 0, turn), mat, bevel=min(base, top) * .004)
        box((side * .97, side * .97, height / steps * .12), (x, y, z + height * (k + 1) / steps), (0, 0, turn), mat)
