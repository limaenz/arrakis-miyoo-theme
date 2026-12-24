"""People: a body from a skeleton, and a hooded cloak that Blender's cloth solver drapes over it in the wind.

  blender -b --factory-startup -P people.py        makes the poses once and keeps them in the work folder
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio as st  # noqa: E402

# joints of a 1.82 m person who looks along +x: (forward, left, up), radius
STAND = {
    "pelvis": ((0, 0, .96), .125), "waist": ((.0, 0, 1.12), .115), "chest": ((.01, 0, 1.34), .145), "neck": ((.02, 0, 1.52), .055),
    "head": ((.04, 0, 1.66), .092), "crown": ((.03, 0, 1.76), .075),
    "shoulder_l": ((0, .19, 1.45), .062), "elbow_l": ((-.05, .27, 1.18), .045), "hand_l": ((.04, .27, .94), .035),
    "shoulder_r": ((0, -.19, 1.45), .062), "elbow_r": ((-.05, -.27, 1.18), .045), "hand_r": ((.04, -.27, .94), .035),
    "hip_l": ((0, .10, .90), .092), "knee_l": ((.03, .13, .50), .062), "foot_l": ((-.02, .15, .08), .05), "toe_l": ((.13, .17, .04), .04),
    "hip_r": ((0, -.10, .90), .092), "knee_r": ((.03, -.13, .50), .062), "foot_r": ((-.02, -.15, .08), .05), "toe_r": ((.13, -.17, .04), .04),
}
WALK = dict(STAND, knee_l=((.24, .11, .52), .062), foot_l=((.36, .11, .09), .05), toe_l=((.50, .12, .05), .04), knee_r=((-.10, -.11, .50), .062),
            foot_r=((-.42, -.12, .14), .05), toe_r=((-.30, -.12, .04), .04), chest=((.06, 0, 1.33), .145), neck=((.10, 0, 1.51), .055), head=((.14, 0, 1.64), .092),
            crown=((.13, 0, 1.74), .075), hand_l=((-.12, .27, .96), .035), hand_r=((.18, -.27, 1.0), .035), shoulder_l=((.04, .19, 1.44), .062),
            shoulder_r=((.06, -.19, 1.44), .062))
RIDE = dict(STAND, waist=((-.10, 0, 1.10), .115), chest=((-.24, 0, 1.29), .145), neck=((-.27, 0, 1.47), .055), head=((-.24, 0, 1.61), .092), crown=((-.26, 0, 1.71), .075),
            shoulder_l=((-.22, .19, 1.41), .062), shoulder_r=((-.22, -.19, 1.41), .062), elbow_l=((.05, .25, 1.30), .045), elbow_r=((.05, -.25, 1.30), .045),
            hand_l=((.30, .20, 1.33), .035), hand_r=((.30, -.20, 1.33), .035), knee_l=((.22, .15, .52), .062), foot_l=((.24, .17, .08), .05), toe_l=((.39, .19, .04), .04),
            knee_r=((-.02, -.15, .49), .062), foot_r=((-.22, -.17, .08), .05), toe_r=((-.08, -.19, .04), .04))
BONES = [("pelvis", "waist"), ("waist", "chest"), ("chest", "neck"), ("neck", "head"), ("head", "crown")] + [
    (a + s, b + s) for s in ("_l", "_r") for a, b in (("shoulder", "elbow"), ("elbow", "hand"), ("hip", "knee"), ("knee", "foot"), ("foot", "toe"))] + [
    ("chest", "shoulder_l"), ("chest", "shoulder_r"), ("pelvis", "hip_l"), ("pelvis", "hip_r")]
POSES = {"stand": (STAND, (-.55, .83), 26.0), "calm": (STAND, (-.9, .35), 6.0), "walk": (WALK, (-1, .15), 9.0),
         "ride": (RIDE, (-1, .10), 34.0)}  # joints, wind direction, wind strength


def body(joints):
    """Capsules along the bones, melted together."""
    verts, faces = [], []
    for a, b in BONES:
        (pa, ra), (pb, rb) = joints[a], joints[b]
        pa, pb = np.array(pa), np.array(pb)
        d = (pb - pa) / np.linalg.norm(pb - pa)
        u = np.cross(d, [0, 1, .01] if abs(d[1]) < .9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        n, rows = 20, []
        for t in np.linspace(-math.pi / 2, 0, 7):
            rows.append((pa + d * ra * math.sin(t), ra * math.cos(t)))
        for t in np.linspace(0, math.pi / 2, 7):
            rows.append((pb + d * rb * math.sin(t), rb * math.cos(t)))
        base = len(verts)
        for c, r in rows:
            for k in range(n):
                q = 2 * math.pi * k / n
                verts.append(c + (u * math.cos(q) + w * math.sin(q)) * max(r, 1e-4))
        for j in range(len(rows) - 1):
            for k in range(n):
                m = (k + 1) % n
                faces.append((base + j * n + k, base + j * n + m, base + (j + 1) * n + m, base + (j + 1) * n + k))
    mesh = bpy.data.meshes.new("body")
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    ob = bpy.data.objects.new("body", mesh)
    bpy.context.collection.objects.link(ob)
    mod = ob.modifiers.new("melt", "REMESH")
    mod.mode, mod.voxel_size, mod.use_smooth_shade = "VOXEL", .018, True
    ob.modifiers.new("smooth", "SMOOTH").iterations = 6
    return ob


def cloak(joints, rows=84, around=128, narrow=1.0, hem=.26):
    """The pattern before gravity: a hood round the head, a cape open at the front."""
    head, neck, chest = (np.array(joints[k][0]) for k in ("head", "neck", "chest"))
    keys = [0, .10, .20, .29, .36, .46, 1]
    # distance from the crown along the cloth against radius (sideways, forward) and height
    side = np.interp(np.linspace(0, 1, rows), keys, [.015, .105, .135, .125, .20, .25 + .05 * narrow, .60 * narrow])
    fore = np.interp(np.linspace(0, 1, rows), keys, [.015, .125, .155, .135, .165, .22, .52 * narrow])
    high = np.interp(np.linspace(0, 1, rows), keys, [1.86, 1.80, 1.68, 1.56, 1.505, 1.40, hem])
    lead = np.interp(high, [1.2, 1.5, 1.66], [chest[0], neck[0], head[0]])
    gap = np.interp(np.linspace(0, 1, rows), [0, .05, .12, .24, .32, .42, 1], [.02, .5, .74, .62, .30, .42, 1.05])  # half opening at the front
    v = np.zeros((rows, around, 3))
    for i in range(rows):
        q = np.linspace(gap[i], 2 * math.pi - gap[i], around)
        ripple = 1 + .06 * np.sin(q * 13) * np.clip((i / rows - .4) * 2, 0, 1)
        v[i] = np.stack([lead[i] + fore[i] * np.cos(q) * ripple, side[i] * np.sin(q) * ripple, np.full(around, high[i])], -1)
    return v


def simulate(name, frames=64):
    joints, wind, power = POSES[name]
    st.reset()
    figure = body(joints)
    figure.modifiers.new("hit", "COLLISION")
    figure.collision.thickness_outer = .012
    figure.collision.cloth_friction = 12
    v = cloak(joints, narrow=.62, hem=.56 if name == "walk" else .66) if name in ("walk", "ride") else cloak(joints)
    rows, around = v.shape[:2]
    cape = st.grid_mesh("cape", v, rows, around)
    pin = cape.vertex_groups.new(name="pin")
    for i in range(rows):
        weight = 1.0 if i < 7 else .55 if i < 16 else .25 if i < 22 else .8 if 27 <= i <= 30 else 0
        if weight:
            pin.add(range(i * around, (i + 1) * around), weight, "REPLACE")
    cloth = cape.modifiers.new("cloth", "CLOTH")
    s = cloth.settings
    s.quality, s.mass, s.vertex_group_mass = 8, .35, "pin"
    s.tension_stiffness = s.compression_stiffness = 22
    s.shear_stiffness, s.bending_stiffness, s.air_damping = 8, .35, 1.2
    c = cloth.collision_settings
    c.collision_quality, c.distance_min, c.use_self_collision, c.self_distance_min = 3, .012, True, .008
    cloth.point_cache.frame_end = frames
    bpy.ops.object.effector_add(type="WIND", location=(0, 0, 1))
    blow = bpy.context.object
    blow.rotation_euler = (0, math.pi / 2 - .12, math.atan2(wind[1], wind[0]))
    blow.field.strength, blow.field.noise, blow.field.seed = power * 60, power * 20, 3
    scene = bpy.context.scene
    scene.frame_end = frames
    for f in range(1, frames + 1):
        scene.frame_set(f)
    graph = bpy.context.evaluated_depsgraph_get()
    out = {}
    for key, ob in (("body", figure), ("cape", cape)):
        mesh = ob.evaluated_get(graph).to_mesh()
        co = np.empty(len(mesh.vertices) * 3, "f4")
        mesh.vertices.foreach_get("co", co)
        out[key] = co.reshape(-1, 3)
        mesh.calc_loop_triangles()
        tri = np.empty(len(mesh.loop_triangles) * 3, "i4")
        mesh.loop_triangles.foreach_get("vertices", tri)
        out[key + "_faces"] = tri.reshape(-1, 3)
    os.makedirs(st.WORK, exist_ok=True)
    np.savez_compressed(os.path.join(st.WORK, f"person-{name}.npz"), **out)
    print("DONE", name, [round(float(q), 2) for q in out["cape"].min(0)], [round(float(q), 2) for q in out["cape"].max(0)])


_meshes = {}


def forget():
    """Call after the scene is emptied."""
    _meshes.clear()


def person(x, y, z, facing=0.0, pose="stand", height=1.82, cloth=None, mirror=False, fine=True):
    """Place a finished pose. Meshes are shared, so a crowd costs little."""
    key = (pose, cloth.name if cloth else "", mirror)
    if key not in _meshes:
        path = os.path.join(st.WORK, f"person-{pose}.npz")
        data = np.load(path)
        cloth = cloth or st.plain("cloth", (.085, .066, .050), .95, bump=.25, scale=60)
        suit = st.plain("suit", (.03, .026, .022), .7)
        made = []
        for part, mat in (("body", suit), ("cape", cloth)):
            co = data[part] * ((1, -1, 1) if mirror else (1, 1, 1))
            mesh = bpy.data.meshes.new(part)
            mesh.from_pydata(co.tolist(), [], data[part + "_faces"].tolist())
            mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
            mesh.materials.append(mat)
            made.append(mesh)
        _meshes[key] = made
    for mesh in _meshes[key]:
        ob = bpy.data.objects.new("person", mesh)
        bpy.context.collection.objects.link(ob)
        if fine and mesh.name.startswith("cape"):
            sub = ob.modifiers.new("fine", "SUBSURF")
            sub.levels = sub.render_levels = 1
            ob.modifiers.new("thick", "SOLIDIFY").thickness = .008
        ob.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(facing, 4, "Z") @ Matrix.Scale(height / 1.82, 4)


if __name__ == "__main__":
    import sys
    for pose in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else POSES:
        simulate(pose)
