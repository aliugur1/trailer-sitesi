"""Shared parts of the Blender trailer scripts. Original geometry, no third-party assets.

Coordinates are (x = right, f = forward, h = up) in metres; f maps to Blender -Y,
which the glTF exporter turns into the site's +Z (front).
"""

import argparse
import math
from dataclasses import dataclass
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

WIDTH = 2.55


@dataclass
class Layout:
    length: float
    axles: tuple
    kingpin: float
    landing: float
    tyre_r: float = 0.54
    track: float = 1.05
    beam_x: float = 0.55

    @property
    def front(self):
        return self.length / 2

    @property
    def rear(self):
        return -self.length / 2


# name: (sRGB hex, metallic, roughness, emission strength). "govde" is what the site's configurator repaints.
MATERIALS = {
    "govde": (0x6E7884, 0.65, 0.38, 0),
    "celik_ic": (0x6B625A, 0.75, 0.62, 0),
    "sase": (0x17191D, 0.5, 0.55, 0),
    "celik": (0x4C5259, 0.85, 0.42, 0),
    "aluminyum": (0xBCC2C9, 0.9, 0.34, 0),
    "krom": (0xE1E5EA, 1.0, 0.14, 0),
    "lastik": (0x0E0E10, 0.0, 0.88, 0),
    "jant": (0xC6CBD1, 0.95, 0.3, 0),
    "siyah": (0x0C0D0F, 0.15, 0.6, 0),
    "branda": (0x1D2A3A, 0.0, 0.7, 0),
    "govde_branda": (0x1F4F86, 0.0, 0.62, 0),
    "ahsap": (0x7C5F42, 0.0, 0.8, 0),
    "kasa_beyaz": (0xE9EDF0, 0.1, 0.42, 0),
    "cati": (0xC9CDD1, 0.0, 0.75, 0),
    "sari": (0xFFC400, 0.2, 0.42, 0),
    "bant_kirmizi": (0xD3121C, 0.0, 0.4, 0.15),
    "lamba_kirmizi": (0xFF2020, 0.0, 0.3, 1.2),
    "lamba_amber": (0xFF9A1F, 0.0, 0.3, 1.2),
    "lamba_beyaz": (0xD8DCE0, 0.0, 0.25, 0.25),
}


def linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def make_material(name):
    color, metallic, roughness, glow = MATERIALS[name]
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    node = mat.node_tree.nodes["Principled BSDF"]
    rgba = [linear((color >> s & 255) / 255) for s in (16, 8, 0)] + [1.0]
    node.inputs["Base Color"].default_value = rgba
    node.inputs["Metallic"].default_value = metallic
    node.inputs["Roughness"].default_value = roughness
    if glow:
        node.inputs["Emission Color"].default_value = rgba
        node.inputs["Emission Strength"].default_value = glow
    return mat


class Part:
    """Collects geometry per material; turned into one mesh, so the draw call count equals the material count."""

    def __init__(self):
        self.verts, self.faces, self.mats = [], [], []

    def add(self, verts, faces, mat):
        start = len(self.verts)
        self.verts += [Vector((x, -f, h)) for x, f, h in verts]
        self.faces += [[start + i for i in face] for face in faces]
        self.mats.extend([mat] * len(faces) if isinstance(mat, str) else mat)

    def box(self, mat, x, f, h, w, length, height):
        v = [(x + i * w / 2, f + j * length / 2, h + k * height / 2) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
        self.add(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat)

    def rod(self, mat, a, b, radius, seg=14):
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        ring = [u * math.cos(t) * radius + v * math.sin(t) * radius for t in (2 * math.pi * i / seg for i in range(seg))]
        verts = [tuple(a + r) for r in ring] + [tuple(b + r) for r in ring]
        faces = [(i, (i + 1) % seg, (i + 1) % seg + seg, i + seg) for i in range(seg)]
        self.add(verts, faces + [tuple(range(seg)), tuple(range(seg, 2 * seg))], mat)

    def loft(self, mat, a, b, closed=False, caps=False):
        """Quads between two point lists of equal length."""
        n = len(a)
        faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n if closed else n - 1)]
        if caps:
            faces += [tuple(range(n)), tuple(range(n, 2 * n))]
        self.add(list(a) + list(b), faces, mat)

    def side_plate(self, mat, x, outline, thickness):
        """Extrudes a side-view (f, h) outline across x."""
        a = [(x - thickness / 2, f, h) for f, h in outline]
        b = [(x + thickness / 2, f, h) for f, h in outline]
        self.loft(mat, a, b, closed=True, caps=True)

    def to_object(self, name, materials):
        used = sorted(set(self.mats))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        for m in used:
            mesh.materials.append(materials[m])
        for poly, m in zip(mesh.polygons, self.mats):
            poly.material_index = used.index(m)
            poly.use_smooth = True
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        mesh.set_sharp_from_angle(angle=math.radians(38))
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def lathe(part, mat, profile, segments):
    """Revolve a closed axial profile with shared vertices at every seam."""
    angles = [i * math.tau / segments for i in range(segments)]
    vertices = [(x, r * math.cos(t), r * math.sin(t)) for r, x in profile for t in angles]
    faces = []
    for i in range(len(profile)):
        a, b = i * segments, ((i + 1) % len(profile)) * segments
        for j in range(segments):
            k = (j + 1) % segments
            faces.append((a + j, a + k, b + k, b + j))
    part.add(vertices, faces, mat)


def wheel_part(radius=0.54):
    """One super-single wheel around the X axis, outer face towards +x."""
    part = Part()

    tread = []
    for x in (-0.105, -0.035, 0.035, 0.105):
        tread += [(0.54, x - 0.022), (0.54 - 0.018, x - 0.012), (0.54 - 0.018, x + 0.012), (0.54, x + 0.022)]
    lathe(part, "lastik", [(0.29, -0.165), (0.37, -0.19), (0.49, -0.188), (0.525, -0.165)] + tread
          + [(0.525, 0.165), (0.49, 0.188), (0.37, 0.19), (0.29, 0.165)], 36)
    lathe(part, "jant", [(0.06, -0.05), (0.27, -0.06), (0.3, -0.17), (0.3, 0.17), (0.27, 0.15), (0.25, 0.07), (0.16, 0.05), (0.13, 0.11), (0.06, 0.11)], 32)
    part.rod("jant", (-0.05, 0, 0), (0.17, 0, 0), 0.075)
    for i in range(10):
        t = 2 * math.pi * i / 10
        c, s = math.cos(t), math.sin(t)
        part.rod("jant", (0.1, c * 0.11, s * 0.11), (0.14, c * 0.11, s * 0.11), 0.016, 6)
    for i in range(8):
        t = 2 * math.pi * (i + 0.5) / 8
        c, s = math.cos(t), math.sin(t)
        part.rod("lastik", (0.03, c * 0.205, s * 0.205), (0.068, c * 0.205, s * 0.205), 0.034, 10)
    part.verts = [v * (radius / 0.54) for v in part.verts]
    return part


def add_wheels(materials, lay, spare=True):
    mesh = wheel_part(lay.tyre_r).to_object("rim_and_tyre", materials).data
    bpy.data.objects.remove(bpy.data.objects["rim_and_tyre"])
    for i, f in enumerate(lay.axles):
        for side, label in ((-1, "l"), (1, "r")):
            obj = bpy.data.objects.new(f"wheel_{i + 1}{label}", mesh)  # shared mesh: stored once in the GLB
            obj.location = (side * lay.track, -f, lay.tyre_r)
            if side < 0:
                obj.rotation_euler = (0, 0, math.pi)
            bpy.context.collection.objects.link(obj)
    if spare:
        obj = bpy.data.objects.new("spare", mesh)
        obj.location = (0.0, -0.9, 0.78)
        obj.rotation_euler = (0, -math.pi / 2, 0)
        bpy.context.collection.objects.link(obj)


def chassis(p, lay, low_cross, neck_cross):
    for s in (-1, 1):
        x = s * lay.beam_x
        web = [(lay.rear + 0.3, 0.98), (lay.front - 3.55, 0.98), (lay.front - 2.75, 1.22), (lay.front - 0.05, 1.22), (lay.front - 0.05, 1.42), (lay.rear + 0.3, 1.42)]
        p.side_plate("sase", x, web, 0.025)
        for a, b in zip(web[:3], web[1:4]):  # bottom flange follows the neck
            p.loft("sase", [(x - 0.08, a[0], a[1]), (x + 0.08, a[0], a[1]), (x + 0.08, a[0], a[1] - 0.03), (x - 0.08, a[0], a[1] - 0.03)],
                   [(x - 0.08, b[0], b[1]), (x + 0.08, b[0], b[1]), (x + 0.08, b[0], b[1] - 0.03), (x - 0.08, b[0], b[1] - 0.03)],
                   closed=True, caps=True)
        p.box("sase", x, (lay.rear + 0.3 + lay.front - 0.05) / 2, 1.42, 0.16, lay.length - 0.35, 0.035)
    for f in low_cross:
        p.box("sase", 0, f, 1.2, 1.08, 0.09, 0.14)
    for f in neck_cross:
        p.box("sase", 0, f, 1.31, 1.08, 0.09, 0.14)
    p.box("celik", 0, lay.kingpin, 1.195, 1.2, 1.7, 0.02)  # fifth-wheel rubbing plate
    p.rod("krom", (0, lay.kingpin, 1.19), (0, lay.kingpin, 1.06), 0.045)
    p.box("sase", 0, lay.front - 0.025, 1.32, 1.3, 0.05, 0.22)
    for x, mat in ((-0.16, "lamba_kirmizi"), (0, "lamba_beyaz"), (0.16, "lamba_amber")):
        p.rod(mat, (x, lay.front - 0.07, 1.32), (x, lay.front + 0.0, 1.32), 0.03, 10)


def running_gear(p, lay):
    for f in lay.axles:
        p.rod("sase", (-lay.track + 0.1, f, lay.tyre_r), (lay.track - 0.1, f, lay.tyre_r), 0.07)
        for s in (-1, 1):
            x = s * lay.beam_x
            p.box("sase", x, f + 0.6, 0.83, 0.11, 0.24, 0.32)  # hanger
            p.side_plate("sase", x, [(f + 0.66, 0.78), (f + 0.62, 0.66), (f - 0.42, 0.47), (f - 0.42, 0.57)], 0.09)
            p.rod("siyah", (x, f - 0.33, 0.56), (x, f - 0.33, 0.96), 0.145, 16)  # air spring
            p.rod("celik", (x, f - 0.33, 0.955), (x, f - 0.33, 0.99), 0.165, 16)
            p.rod("celik", (s * 0.46, f + 0.34, 0.95), (s * 0.46, f + 0.08, 0.5), 0.028, 8)  # damper
            p.rod("celik", (s * 0.72, f, lay.tyre_r), (s * 0.9, f, lay.tyre_r), 0.2, 18)  # brake drum
            p.rod("sase", (s * 0.3, f - 0.06, lay.tyre_r + 0.03), (s * 0.3, f - 0.3, lay.tyre_r + 0.03), 0.085, 12)  # brake chamber
            mudguard(p, lay, s * lay.track, f, f == lay.axles[0])


def mudguard(p, lay, x, f, flap):
    arc = [math.radians(a) for a in range(22, 159, 8)]
    outline = [(f + r * math.cos(t), lay.tyre_r + r * math.sin(t))
               for r, angles in ((0.62, arc), (0.645, reversed(arc))) for t in angles]
    p.side_plate("siyah", x, outline, 0.42)
    p.rod("sase", (x, f, lay.tyre_r + 0.63), (math.copysign(lay.beam_x, x), f, 1.3), 0.022, 8)
    if flap:
        p.box("siyah", x, f - 0.59, 0.54, 0.4, 0.022, 0.51)


def side_equipment(p, lay):
    z0, z1 = lay.axles[-1] + 0.82, lay.landing - 0.45
    for s in (-1, 1):
        for h in (0.56, 0.86):
            p.box("aluminyum", s * (WIDTH / 2 - 0.05), (z0 + z1) / 2, h, 0.03, z1 - z0, 0.11)
        for k in (0.08, 0.5, 0.92):
            f = z0 + (z1 - z0) * k
            p.box("sase", s * (WIDTH / 2 - 0.09), f, 0.74, 0.045, 0.05, 0.4)
            p.rod("sase", (s * (WIDTH / 2 - 0.09), f, 0.92), (s * lay.beam_x, f, 1.2), 0.022, 8)
        for f in (z0, z1):
            p.box("lamba_amber", s * (WIDTH / 2 - 0.032), f, 0.86, 0.012, 0.09, 0.045)
    for f in (-0.25, 0.1):
        for x in (-0.37, 0.37):
            p.box("sase", x, f, 1.02, 0.06, 0.09, 0.22)
            p.box("sase", x * 1.25, f, 1.13, 0.22, 0.09, 0.06)
        p.rod("aluminyum", (-0.45, f, 0.78), (0.45, f, 0.78), 0.15, 18)  # air tanks
    p.box("sase", -0.75, 2.05, 0.97, 0.45, 0.45, 0.1)
    p.box("siyah", -0.86, 2.05, 0.72, 0.5, 0.62, 0.44)  # toolbox
    p.box("krom", -1.115, 2.05, 0.82, 0.012, 0.14, 0.035)
    p.box("sase", 0, 0.9, 0.96, 1.1, 0.08, 0.06)  # spare carrier
    p.box("sase", 0, 0.9, 0.61, 0.68, 0.08, 0.055)
    p.rod("sase", (0, 0.9, 0.61), (0, 0.9, 0.96), 0.03, 8)


def rear_end(p, lay):
    p.box("celik", 0, lay.rear + 0.06, 0.55, WIDTH - 0.2, 0.12, 0.13)  # underrun bar
    for s in (-1, 1):
        p.side_plate("sase", s * 0.62, [(lay.rear + 0.1, 0.55), (lay.rear + 0.34, 1.05), (lay.rear + 0.5, 1.05), (lay.rear + 0.16, 0.5)], 0.06)
        p.side_plate("sase", s * 0.7, [(lay.rear + 0.28, 0.93), (lay.rear + 0.42, 0.93), (lay.rear + 0.48, 1.42), (lay.rear + 0.33, 1.42)], 0.07)
        p.box("sase", s * 0.62, lay.rear + 0.41, 1.35, 0.23, 0.16, 0.10)
    p.box("sase", 0, lay.rear + 0.33, 0.93, WIDTH - 0.08, 0.06, 0.18)
    face = lay.rear + 0.29
    for s in (-1, 1):
        for x, w, mat in ((1.07, 0.22, "lamba_kirmizi"), (0.9, 0.1, "lamba_amber"), (0.78, 0.1, "lamba_beyaz"), (0.47, 0.4, "bant_kirmizi")):
            p.box(mat, s * x, face, 0.93, w, 0.016, 0.11)
    p.box("lamba_beyaz", 0, face, 0.93, 0.5, 0.012, 0.11)  # blank plate


def landing(materials, lay):
    p = Part()
    for s in (-1, 1):
        x = s * 0.9
        p.box("celik", x, lay.landing, 0.98, 0.14, 0.14, 0.68)
        p.box("aluminyum", x, lay.landing, 0.335, 0.095, 0.095, 0.65)
        p.box("sase", x, lay.landing, 0.0175, 0.32, 0.3, 0.035)
        p.rod("celik", (x, lay.landing, 0.72), (s * lay.beam_x, lay.landing, 1.25), 0.028, 8)
        p.rod("celik", (x, lay.landing, 0.72), (s * lay.beam_x, lay.landing - 0.55, 1.15), 0.028, 8)
        p.box("sase", s * 0.73, lay.landing, 1.18, 0.36, 0.2, 0.2)
    p.rod("celik", (-0.9, lay.landing, 0.85), (0.9, lay.landing, 0.85), 0.03, 8)
    p.rod("krom", (0.97, lay.landing, 1.05), (1.2, lay.landing, 1.05), 0.016, 8)
    p.rod("krom", (1.2, lay.landing, 1.05), (1.2, lay.landing, 0.82), 0.016, 8)
    p.to_object("landing", materials)


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return {name: make_material(name) for name in MATERIALS}


def add_kingpin(lay, height=1.1):
    pin = bpy.data.objects.new("kingpin", None)
    pin.location = (0, -lay.kingpin, height)
    bpy.context.collection.objects.link(pin)


def export(path, draco, uv=False):
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_texcoords=uv,
                              export_draco_mesh_compression_enable=draco)


def studio(scene):
    bpy.ops.mesh.primitive_plane_add(size=2000)
    ground = bpy.data.materials.new("ground")
    ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.22, 0.23, 0.25, 1)
    bpy.context.object.data.materials.append(ground)
    scene.world = bpy.data.worlds.new("sky")
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.55, 0.65, 0.8, 1)
    bg.inputs["Strength"].default_value = 0.75
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 2.0, math.radians(8)
    sun.rotation_euler = (math.radians(48), math.radians(12), math.radians(-55))
    scene.collection.objects.link(sun)
    for name, position, power, size in (("softbox", (-6, 6, 8), 3200, 9), ("rim", (4, -5, 7), 2600, 7)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.shape, light.size = power, "DISK", size
        lamp = bpy.data.objects.new(name, light)
        lamp.location = position
        lamp.rotation_euler = (Vector((0, 0, 1.5)) - lamp.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lamp)


def camera_rig():
    """Studio lights, a camera and Cycles on the GPU when there is one."""
    scene = bpy.context.scene
    studio(scene)
    for obj in scene.objects:
        obj.hide_render = obj.name.startswith("logo_")  # the site draws these
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 48
    scene.collection.objects.link(cam)
    scene.camera = cam
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if "OPTIX" in {key for key, *_ in prefs.get_device_types(bpy.context)}:
        prefs.compute_device_type = "OPTIX"
        prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU" if any(d.use for d in prefs.devices) else "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True  # keeps the scene on the GPU between animation frames
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    return scene, cam


def shoot(scene, cam, position, path):
    cam.location = position
    cam.rotation_euler = (Vector((0, 0.2, 1.6)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def render(path, view):
    scene, cam = camera_rig()
    if view == "side":
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 14.3
    shoot(scene, cam, {"rear-left": (-14.5, 12.5, 5.8), "front-left": (-14.5, -12.5, 5.8), "side": (-19, 0, 2.1)}[view], path)


def orbit(folder, frames):
    """Frames for the showcase video: the camera swings from the front quarter round to the rear quarter."""
    scene, cam = camera_rig()
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.engine = "BLENDER_EEVEE"  # Cycles needs ~13 s a frame here, far too slow for 405 frames
    scene.eevee.taa_render_samples = 32
    for i in range(frames):
        k = i / (frames - 1)
        angle = math.radians(-52 + 104 * (k * k * (3 - 2 * k) * 0.5 + k * 0.5))
        shoot(scene, cam, (-23 * math.cos(angle), 23 * math.sin(angle), 6.8 - 1.8 * k), Path(folder).resolve() / f"{i + 1:04d}.png")


def check(path, lay):
    """Self-check: overall size matches the data sheet and the site's loader finds the named nodes."""
    pts = [o.matrix_world @ v.co for o in bpy.context.scene.objects if o.type == "MESH" for v in o.data.vertices]
    size = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
    assert abs(size[1] - lay.length) < 0.01, f"length {size[1]:.3f} != {lay.length}"
    assert size[0] <= WIDTH + 0.01, f"width {size[0]:.3f} > {WIDTH}"
    assert min(p.z for p in pts) > -0.001, "geometry below ground"
    names = [o.name for o in bpy.context.scene.objects]
    assert sum(n.startswith("wheel_") for n in names) == 2 * len(lay.axles) and {"landing", "kingpin"} <= set(names), names
    tris = sum(len(p.vertices) - 2 for o in bpy.context.scene.objects if o.type == "MESH" for p in o.data.polygons)
    print(f"CHECK ok size={size[0]:.3f}x{size[1]:.3f}x{size[2]:.3f} m triangles={tris} -> {path}")


def run(doc, build, lay, out, uv=False):
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=doc)
    parser.add_argument("--out", type=Path, default=Path(out))
    parser.add_argument("--no-draco", action="store_true")
    parser.add_argument("--render")
    parser.add_argument("--orbit", help="folder for 135 video frames")
    parser.add_argument("--view", choices=("rear-left", "front-left", "side"), default="rear-left")
    options = parser.parse_args(args)
    build()
    bpy.context.view_layer.update()
    check(options.out, lay)
    export(str(options.out.resolve()), not options.no_draco, uv)
    if options.render:
        render(options.render, options.view)
    if options.orbit:
        orbit(options.orbit, 135)
