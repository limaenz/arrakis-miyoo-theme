"""Scene parts for the Blender renders: dunes, light, cameras and render settings. Runs inside Blender."""

import math
import os

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get("ARRAKIS_WORK", os.path.expanduser("~/.cache/arrakis/exr"))


# ------------------------------------------------------------------ terrain
def field(n, scale, rng, power=2.0):
    """Smooth periodic noise, unit variance; scale = feature size in cells."""
    f = np.fft.fftfreq(n)
    k = np.hypot(*np.meshgrid(f, f))
    spectrum = np.fft.fft2(rng.standard_normal((n, n))) * np.exp(-(k * scale) ** power * 6)
    out = np.fft.ifft2(spectrum).real
    return (out - out.mean()) / out.std()


class Dunes:
    """A square kilometre-scale heightfield of wind-built dunes with slip faces at sand's angle of repose."""

    def __init__(self, seed=1, size=2400.0, n=2048, length=230.0, height=34.0, wind=.35, relax=260):
        rng = np.random.default_rng(seed)
        self.size, self.n, self.cell = size, n, size / n
        cache = os.path.join(WORK, f"dunes-{seed}-{size}-{n}-{length}-{height}-{wind}-{relax}.npy")
        if os.path.exists(cache):
            self.z = np.load(cache)
            return
        y, x = np.mgrid[0:n, 0:n] * self.cell
        total = np.zeros((n, n))
        for wave, tall, turn, bend, weight in ((length, height, wind, .42, 1), (length * .43, height * .3, wind + .5, .5, .8), (length * .16, height * .07, wind - .35, .5, .6)):
            warp = field(n, wave * 1.5 / self.cell, rng) * bend + field(n, wave * .6 / self.cell, rng) * bend * .16
            phase = (x * math.cos(turn) + y * math.sin(turn)) / wave + warp
            u = phase - np.floor(phase)
            a = .74
            rise = np.sin(np.clip(u / a, 0, 1) * math.pi / 2) ** 1.5
            profile = np.where(u < a, rise, 1 - ((u - a) / (1 - a)))
            swell = np.clip(.62 + .34 * field(n, wave * 1.8 / self.cell, rng), .08, 1.5)
            total += profile * swell * tall * weight
        total += field(n, 620 / self.cell, rng) * height * .3
        self.z = self.settle(total, relax).astype("f4")
        os.makedirs(WORK, exist_ok=True)
        np.save(cache, self.z)

    def settle(self, z, steps):
        """Let sand slide until no slope is steeper than 33 degrees."""
        limit = math.tan(math.radians(33)) * self.cell
        for _ in range(steps):
            for axis in (0, 1):
                step = np.roll(z, -1, axis) - z
                over = np.clip(np.abs(step) - limit, 0, None) * np.sign(step) * .25
                z = z + over - np.roll(over, 1, axis)
        return z

    def at(self, x, y):
        """Height at world positions; the field is centred on the origin and repeats."""
        u, v = np.asarray(x) / self.cell + self.n / 2, np.asarray(y) / self.cell + self.n / 2
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        s, t = u - i, v - j

        def g(a, b):
            return self.z[b % self.n, a % self.n]
        return (g(i, j) * (1 - s) + g(i + 1, j) * s) * (1 - t) + (g(i, j + 1) * (1 - s) + g(i + 1, j + 1) * s) * t


def grid_mesh(name, points, rows, cols, wrap=False, smooth=True):
    """A quad mesh from a rows x cols array of points."""
    points = np.asarray(points, "f4").reshape(-1, 3)
    c = cols if wrap else cols - 1
    r, k = np.mgrid[0:rows - 1, 0:c]
    a = r * cols + k
    b = r * cols + (k + 1) % cols
    quads = np.stack([a, b, b + cols, a + cols], -1).reshape(-1, 4)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set("co", points.ravel())
    mesh.loops.add(quads.size)
    mesh.loops.foreach_set("vertex_index", quads.ravel().astype("i4"))
    mesh.polygons.add(len(quads))
    mesh.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype="i4"))
    mesh.polygons.foreach_set("loop_total", np.full(len(quads), 4, "i4"))
    if smooth:
        mesh.polygons.foreach_set("use_smooth", np.ones(len(quads), bool))
    mesh.update()
    mesh.validate()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    return ob


def ground(dunes, eye, heading, material, rings=1100, spokes=1500, near=.6, far=5000, spread=math.radians(200), change=None):
    """Terrain that is dense near the camera: rings grow with distance."""
    r = near * (far / near) ** (np.linspace(0, 1, rings) ** .92)
    a = heading + np.linspace(-.5, .5, spokes) * spread
    x, y = eye[0] + np.outer(r, np.cos(a)), eye[1] + np.outer(r, np.sin(a))
    z = dunes.at(x, y)
    if change:
        z = change(x, y, z)
    ob = grid_mesh("ground", np.stack([x, y, z], -1), rings, spokes)
    ob.data.materials.append(material)
    return ob


# ---------------------------------------------------------------- materials
def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def sand(color=(.50, .335, .20), wind=.35, ripple=.16, strength=.55):
    """Fine sand: grain, patches of tone and wind ripples across the wind."""
    m, nodes, links, bsdf = material("sand")
    bsdf.inputs["Roughness"].default_value = .92
    bsdf.inputs["Specular IOR Level"].default_value = .18
    geo = nodes.new("ShaderNodeNewGeometry")
    patches = nodes.new("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value = .035
    patches.inputs["Detail"].default_value = 8
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .3, .72
    ramp.color_ramp.elements[0].color = (*(v * .80 for v in color), 1)
    ramp.color_ramp.elements[1].color = (*(min(1, v * 1.13) for v in color), 1)
    links.new(geo.outputs["Position"], patches.inputs["Vector"])
    links.new(patches.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    turn = nodes.new("ShaderNodeMapping")
    turn.inputs["Rotation"].default_value[2] = -wind
    links.new(geo.outputs["Position"], turn.inputs["Vector"])
    wave = nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = .314 / ripple / 2
    wave.inputs["Distortion"].default_value = 5
    wave.inputs["Detail"].default_value = 3
    wave.inputs["Detail Scale"].default_value = .6
    links.new(turn.outputs["Vector"], wave.inputs["Vector"])
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 60
    links.new(geo.outputs["Position"], grain.inputs["Vector"])
    add = nodes.new("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = .25
    links.new(grain.outputs["Fac"], add.inputs[0])
    links.new(wave.outputs["Fac"], add.inputs[2])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = .035
    links.new(add.outputs["Value"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def plain(name, color, roughness=.8, metallic=0.0, bump=0.0, scale=4.0):
    m, nodes, links, bsdf = material(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if bump:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = scale, 10
        coords = nodes.new("ShaderNodeTexCoord")
        links.new(coords.outputs["Object"], noise.inputs["Vector"])
        node = nodes.new("ShaderNodeBump")
        node.inputs["Strength"].default_value = bump
        links.new(noise.outputs["Fac"], node.inputs["Height"])
        links.new(node.outputs["Normal"], bsdf.inputs["Normal"])
    return m


# ------------------------------------------------------------ light, camera
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def light(azimuth, elevation, strength=5.0, color=(1, .80, .58), sky=(.42, .40, .40), sky_strength=.45, soft=.6):
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.color, sun.angle = strength, color, math.radians(soft)
    ob = bpy.data.objects.new("sun", sun)
    bpy.context.collection.objects.link(ob)
    a, e = math.radians(azimuth), math.radians(elevation)
    toward = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    ob.rotation_euler = toward.to_track_quat("Z", "Y").to_euler()
    world = bpy.data.worlds.new("world")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (*sky, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = sky_strength
    return toward


def camera(eye, target, lens=50, shift=(0, 0)):
    data = bpy.data.cameras.new("camera")
    data.lens, data.clip_start, data.clip_end = lens, .05, 20000
    data.shift_x, data.shift_y = shift
    ob = bpy.data.objects.new("camera", data)
    bpy.context.collection.objects.link(ob)
    ob.location = eye
    ob.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = ob
    return ob


def render(name, w=640, h=480, samples=96, transparent=True):
    """Render to a multilayer EXR with depth; grading happens in grade.py."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces, s.cycles.diffuse_bounces = 4, 3
    s.render.threads_mode, s.render.threads = "FIXED", int(os.environ.get("ARRAKIS_THREADS", 10))
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.film_transparent = transparent
    s.view_settings.view_transform = "Raw"
    s.view_layers[0].use_pass_z = True
    s.view_layers[0].use_pass_position = True
    s.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
    s.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    s.render.image_settings.color_depth = "16"
    os.makedirs(WORK, exist_ok=True)
    s.render.filepath = os.path.join(WORK, name + ".exr")
    # what grade.py needs to put the sun and the haze in the right place
    cam = s.camera
    bpy.context.view_layer.update()
    np.savez(os.path.join(WORK, name + ".npz"), matrix=np.array(cam.matrix_world), lens=cam.data.lens, sensor=cam.data.sensor_width,
             shift=(cam.data.shift_x, cam.data.shift_y))
    bpy.ops.render.render(write_still=True)
