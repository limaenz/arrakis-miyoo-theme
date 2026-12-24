"""The consoles as relics: thinking machines, forbidden since the Butlerian Jihad, half swallowed by the sand.

  python3 art/relics.py maps                                        draws the height maps (needs Pillow, not Blender)
  blender -b --factory-startup -P art/relics.py -- [--draft] [name ...]
"""

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
WORK = os.environ.get("ARRAKIS_WORK", os.path.expanduser("~/.cache/arrakis/exr"))
K, UNIT = 6, .20  # map pixels per unit; metres per unit: a pad is 24 m wide
SIZE = (588, 780)


def write_maps():
    from arrakis import machines
    font = os.path.join(os.path.dirname(HERE), "arrakis", "fonts", "ArrakisDisplay.ttf")
    os.makedirs(WORK, exist_ok=True)
    for name in (*machines.CONSOLES, *machines.EXTRA):
        level, glow = machines.draw(name, font, K)
        np.savez_compressed(os.path.join(WORK, f"map-{name}.npz"), level=level.astype("f2"), glow=glow.astype("f2"))
    print(len(machines.CONSOLES) + len(machines.EXTRA), "maps")


def soft(a, sigma):
    p = int(sigma * 3) + 1
    pad = np.pad(a, p, "constant")
    fy, fx = np.fft.fftfreq(pad.shape[0])[:, None], np.fft.rfftfreq(pad.shape[1])[None]
    return np.fft.irfft2(np.fft.rfft2(pad) * np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2)), s=pad.shape)[p:-p, p:-p]


def solid(name, rng):
    """A map as a closed shell: the front is the height map, worn round at the edges; the sides run straight back."""
    import bpy
    import studio as st
    with np.load(os.path.join(WORK, f"map-{name}.npz")) as f:
        level, glow = f["level"].astype(float), f["glow"].astype(float)
    inside = level > 0
    deep = np.interp(level, [0, 1.35, 1.45, 1.75, 2.0, 2.45, 4], [0, 12, 13.5, 17, 20, 23.5, 42])
    # smooth inside the outline only, so the rim does not collapse
    cover = soft(inside.astype(float), 3)
    z = np.where(inside, soft(deep * inside, 3) / np.maximum(cover, .2), 0) * .7 + deep * .3
    near = np.clip(soft(inside.astype(float), 14) * 2 - 1, 0, 1)  # 0 at the rim, 1 well inside
    z = z - 4.2 * (1 - near) ** 2.5
    wear = st.field(level.shape[0], 70, rng)[:, :level.shape[1]]
    chips = st.field(level.shape[0], 14, rng)[:, :level.shape[1]]
    z = z + .22 * wear - .7 * np.clip(chips - 1.3, 0, 2) * (1.4 - near)
    rows, cols = level.shape
    y, x = np.mgrid[0:rows, 0:cols]
    bottom = np.nonzero(inside.any(1))[0].max()
    px, py = (x / K - 60) * UNIT, (bottom - y) / K * UNIT
    index = -np.ones(level.shape, int)
    index[inside] = np.arange(inside.sum())
    count = inside.sum()
    front = np.stack([px[inside], -z[inside] * UNIT, py[inside]], -1)  # the machine looks along -y
    back = front * (1, 0, 1)
    a, b, c, d = index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]
    whole = (a >= 0) & (b >= 0) & (c >= 0) & (d >= 0)
    quads = [np.stack([a[whole], d[whole], c[whole], b[whole]], -1)]
    padded = np.pad(whole, 1)
    for (p, q), (dy, dx) in ((((0, 0), (0, 1)), (-1, 0)), (((0, 1), (1, 1)), (0, 1)), (((1, 1), (1, 0)), (1, 0)), (((1, 0), (0, 0)), (0, -1))):
        edge = whole & ~padded[1 + dy:padded.shape[0] - 1 + dy, 1 + dx:padded.shape[1] - 1 + dx]
        r, s = np.nonzero(edge)
        i, j = index[r + p[0], s + p[1]], index[r + q[0], s + q[1]]
        quads.append(np.stack([i, j, j + count, i + count], -1))
    quads = np.concatenate(quads)
    points = np.concatenate([front, back]).astype("f4")
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set("co", points.ravel())
    mesh.loops.add(quads.size)
    mesh.loops.foreach_set("vertex_index", quads.ravel().astype("i4"))
    mesh.polygons.add(len(quads))
    mesh.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype="i4"))
    mesh.polygons.foreach_set("loop_total", np.full(len(quads), 4, "i4"))
    mesh.polygons.foreach_set("use_smooth", np.arange(len(quads)) < whole.sum())
    # what the material needs: how much glows, and how high each part stands
    for key, values in (("glow", glow), ("part", level)):
        layer = mesh.attributes.new(key, "FLOAT", "POINT")
        layer.data.foreach_set("value", np.concatenate([values[inside], np.zeros(count)]).astype("f4"))
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    return ob, (cols, np.ptp(np.nonzero(inside.any(1))[0]) / K * UNIT, np.ptp(np.nonzero(inside.any(0))[0]) / K * UNIT)


def skin():
    """Pitted metal under centuries of dust; the glass is black, and something behind it is still awake."""
    import studio as st
    m, nodes, links, bsdf = st.material("relic")
    bsdf.inputs["Roughness"].default_value = .62
    bsdf.inputs["Metallic"].default_value = .1
    bsdf.inputs["Specular IOR Level"].default_value = .12

    def attribute(name):
        node = nodes.new("ShaderNodeAttribute")
        node.attribute_name = name
        return node.outputs["Fac"]
    part = nodes.new("ShaderNodeValToRGB")
    part.color_ramp.interpolation = "CONSTANT"
    ramp = part.color_ramp.elements
    ramp[0].position, ramp[0].color = 0, (.06, .046, .036, 1)
    ramp[1].position, ramp[1].color = (1.3) / 4, (.010, .009, .008, 1)   # cuts and glass
    for at, color in ((1.6, (.045, .036, .029, 1)), (1.87, (.105, .080, .060, 1)), (2.2, (.27, .195, .130, 1))):
        ramp.new(at / 4).color = color
    scale = nodes.new("ShaderNodeMath")
    scale.operation = "DIVIDE"
    scale.inputs[1].default_value = 4
    part_height = attribute("part")
    links.new(part_height, scale.inputs[0])
    links.new(scale.outputs[0], part.inputs["Fac"])
    geo = nodes.new("ShaderNodeNewGeometry")
    stains = nodes.new("ShaderNodeTexNoise")
    stains.inputs["Scale"].default_value, stains.inputs["Detail"].default_value = .28, 12
    stretch = nodes.new("ShaderNodeMapping")
    stretch.inputs["Scale"].default_value = (1, 1, .35)
    links.new(geo.outputs["Position"], stretch.inputs["Vector"])
    links.new(stretch.outputs["Vector"], stains.inputs["Vector"])
    # dust settles on what faces up and in patches
    up = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geo.outputs["Normal"], up.inputs["Vector"])
    dust = nodes.new("ShaderNodeMath")
    dust.operation = "MULTIPLY_ADD"
    links.new(up.outputs["Z"], dust.inputs[0])
    dust.inputs[1].default_value = .75
    patch = nodes.new("ShaderNodeMapRange")
    patch.inputs["From Min"].default_value, patch.inputs["From Max"].default_value = .47, .74
    patch.inputs["To Max"].default_value = .34
    links.new(stains.outputs["Fac"], patch.inputs["Value"])
    links.new(patch.outputs["Result"], dust.inputs[2])
    mix = nodes.new("ShaderNodeMix")
    mix.data_type, mix.clamp_factor = "RGBA", True
    # glass and recesses keep little of it
    held = nodes.new("ShaderNodeMapRange")
    held.inputs["From Min"].default_value, held.inputs["From Max"].default_value = 1.5, 1.9
    held.inputs["To Min"].default_value = .06
    links.new(part_height, held.inputs["Value"])
    kept = nodes.new("ShaderNodeMath")
    kept.operation = "MULTIPLY"
    links.new(dust.outputs[0], kept.inputs[0])
    links.new(held.outputs["Result"], kept.inputs[1])
    links.new(kept.outputs[0], mix.inputs[0])
    links.new(part.outputs["Color"], mix.inputs[6])  # by number: the node has one "A" per data type
    mix.inputs[7].default_value = (.34, .235, .145, 1)
    links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    pits = nodes.new("ShaderNodeTexNoise")
    pits.inputs["Scale"].default_value, pits.inputs["Detail"].default_value = 1.6, 9
    links.new(geo.outputs["Position"], pits.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .45, .25
    links.new(pits.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(attribute("glow"), bsdf.inputs["Emission Strength"])
    bsdf.inputs["Emission Color"].default_value = (3.2, 1.55, .55, 1)
    return m


def shoot(name, draft=False):
    import bpy
    import people as pp
    import studio as st
    from mathutils import Matrix, Vector
    st.reset()
    pp.forget()
    seed = sum(ord(c) * (i + 3) for i, c in enumerate(name))
    rng = np.random.default_rng(seed)
    ob, (_, tall, across) = solid(name, rng)
    ob.data.materials.append(skin())
    sunk = .09 * tall + .5
    roll, turn = rng.uniform(-5, 5), rng.uniform(-24, -15)
    ob.matrix_world = (Matrix.Translation((0, 0, -sunk)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(-7), 4, "X")
                       @ Matrix.Rotation(math.radians(roll), 4, "Y"))
    land = st.Dunes(5, height=12)
    eye = Vector((0, -74, 4.2))
    base = float(land.at(0, 0))
    half = across / 2

    def heave(x, y, z):  # flat around the relic; sand drifted against it, with a hollow on the windward side
        d = np.hypot(x, y)
        flat = np.exp(-((d / 70) ** 4))
        z = (z - base) * (1 - flat)
        z = z + 1.9 * np.exp(-(((np.abs(x) - half) / 5) ** 2) - ((y - .5) / 5.5) ** 2) * (.75 + .25 * np.sin(x * .9 + seed))
        z = z + .9 * np.exp(-((x / (half + 3)) ** 4) - ((y + 5.2) / 2.6) ** 2)
        z = z + .35 * np.sin(x * .16 + y * .11 + seed) * np.exp(-((d / 60) ** 2))
        return z + 11 * np.exp(-(((y - 80) / 26) ** 2)) * (.6 + .4 * np.sin(x / 31 + seed))
    st.ground(land, eye, math.radians(90), st.sand(ripple=.5, strength=.7), rings=900, spokes=1100, near=8, change=heave)
    side = 1 if rng.random() < .5 else -1
    px, py = side * (half * .55 + 1.2), -13.0
    pz = float(heave(np.array([px]), np.array([py]), land.at(np.array([px]), np.array([py])))[0])
    pp.person(px, py, pz - .03, math.radians(90), "stand", height=2.0)
    st.light(201, 22, 8.2, (1, .78, .55), (.46, .42, .40), .30, soft=1.2)
    cam = st.camera(eye, (0, 0, 13.2), 78)
    # where the relic stands in the picture: the icon is cut around it
    bpy.context.view_layer.update()
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = SIZE
    box = [world_to_camera_view(s, cam, ob.matrix_world @ Vector(c)) for c in ob.bound_box]
    ground = world_to_camera_view(s, cam, Vector((0, -4, 0))).y
    frame = (min(p.x for p in box), 1 - max(p.y for p in box), max(p.x for p in box), 1 - ground)
    k = .5 if draft else 1
    st.render("relic-" + name, int(SIZE[0] * k), int(SIZE[1] * k), 12 if draft else 40)
    path = os.path.join(WORK, f"relic-{name}.npz")
    info = dict(np.load(path))
    np.savez(path, frame=np.array(frame), **info)


if __name__ == "__main__":
    if "maps" in sys.argv:
        write_maps()
    else:
        args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
        names = [a for a in args if not a.startswith("--")] or sorted(f[4:-4] for f in os.listdir(WORK) if f.startswith("map-"))
        for each in names:
            shoot(each, "--draft" in args)
            print("DONE", each, flush=True)
