"""Builds public/models/tenteli.glb: a 13.6 m, three-axle curtain-sided semi-trailer.

blender -b -P scripts/blender/curtain.py -- [--out public/models/tenteli.glb] [--render shot.png]

The logo planes are placeholders: the site swaps in the brand name from content/site.ts (lib/three/override.js).
"""

import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

import bpy

from common import (Layout, Part, add_kingpin, add_wheels, chassis, landing, new_scene, rear_end, run,
                    running_gear, side_equipment)

LAYOUT = Layout(length=13.6, axles=(-5.1, -3.75, -2.4), kingpin=5.8, landing=4.2)
REAR, FRONT = LAYOUT.rear, LAYOUT.front
FLOOR, TOP = 1.52, 4.0
BACK, NOSE = REAR + 0.06, FRONT - 0.1


def platform(p):
    p.box("ahsap", 0, (BACK + NOSE) / 2, FLOOR - 0.04, 2.46, NOSE - BACK, 0.06)
    for s in (-1, 1):
        p.box("aluminyum", s * 1.228, (BACK + NOSE) / 2, FLOOR - 0.06, 0.07, NOSE - BACK, 0.16)
        p.box("sari", s * 1.265, (BACK + NOSE) / 2, FLOOR - 0.06, 0.005, NOSE - BACK - 0.6, 0.05)


def shell(p):
    """Roof, headboard, top rails and corner posts."""
    middle, length, height = (BACK + NOSE) / 2, NOSE - BACK, TOP - FLOOR
    p.box("cati", 0, middle, TOP - 0.035, 2.5, length, 0.07)
    p.box("kasa_beyaz", 0, NOSE - 0.04, FLOOR + height / 2, 2.5, 0.08, height)
    for x in (-0.8, -0.4, 0, 0.4, 0.8):
        p.box("aluminyum", x, NOSE + 0.01, FLOOR + height / 2, 0.05, 0.02, height - 0.2)
    for s in (-1, 1):
        p.box("aluminyum", s * 1.228, middle, TOP - 0.09, 0.07, length, 0.14)
        for f in (NOSE - 0.04, BACK + 0.05):
            p.box("aluminyum", s * 1.22, f, FLOOR + height / 2, 0.1, 0.1, height)


def curtain(p, side):
    """A tarp with vertical folds: one column of points every few centimetres."""
    start, end = BACK + 0.11, NOSE - 0.1
    steps = 220
    outer, inner = [], []
    for i in range(steps + 1):
        f = start + (end - start) * i / steps
        x = side * (1.222 + 0.016 * abs(math.sin((f - start) * math.pi / 0.62)))
        outer.append((x, f))
        inner.append((x - side * 0.008, f))
    ring = outer + inner[::-1]  # one connected skin, so every face normal points outwards
    p.loft("govde_branda", [(x, f, FLOOR + 0.02) for x, f in ring], [(x, f, TOP - 0.15) for x, f in ring], closed=True)


def straps(p, side):
    count = int((NOSE - BACK - 0.6) / 0.62)
    for i in range(count + 1):
        f = BACK + 0.11 + i * 0.62
        p.box("siyah", side * 1.232, f, FLOOR + 0.22, 0.012, 0.055, 0.44)
        p.box("krom", side * 1.243, f, FLOOR + 0.08, 0.016, 0.07, 0.1)
        p.box("celik", side * 1.236, f, TOP - 0.2, 0.014, 0.08, 0.06)


def rear_doors(p):
    height = TOP - FLOOR - 0.16
    middle = FLOOR + height / 2
    for h in (FLOOR + 0.05, TOP - 0.16):
        p.box("celik", 0, BACK + 0.04, h, 2.36, 0.09, 0.1)
    for s in (-1, 1):
        p.box("kasa_beyaz", s * 0.59, BACK + 0.05, middle, 1.15, 0.04, height - 0.14)
        for x in (0.3, 0.85):
            p.rod("krom", (s * x, BACK, FLOOR + 0.08), (s * x, BACK, TOP - 0.18), 0.018, 10)
            for h in (FLOOR + 0.14, TOP - 0.24):
                p.box("celik", s * x, BACK + 0.01, h, 0.08, 0.06, 0.05)
            p.box("krom", s * (x + 0.1), BACK - 0.012, FLOOR + 0.95, 0.26, 0.022, 0.03)
        for i in range(4):
            p.box("celik", s * 1.15, BACK + 0.02, FLOOR + 0.3 + i * (height - 0.6) / 3, 0.07, 0.05, 0.13)


def logo_plane(name, side, materials):
    """A UV-mapped quad read left to right from outside; v runs downwards to suit the site's canvas texture."""
    x, left, right = side * 1.262, side * 2.5, -side * 2.5
    corners = [(left, 2.45), (right, 2.45), (right, 3.43), (left, 3.43)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, -f, h) for f, h in corners], [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new()
    for loop, value in zip(uv.data, ((0, 1), (1, 1), (1, 0), (0, 0))):
        loop.uv = value
    mesh.materials.append(materials["govde_branda"])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)


def build():
    materials = new_scene()
    frame, body = Part(), Part()
    chassis(frame, LAYOUT, (-6.2, -5.5, -4.42, -3.07, -1.7, -0.3, 1.2, 2.8), (4.3, 5.0, 5.8, 6.5))
    for step in (running_gear, side_equipment, rear_end):
        step(frame, LAYOUT)
    for step in (platform, shell, rear_doors):
        step(body)
    for side in (-1, 1):
        curtain(body, side)
        straps(body, side)
    frame.to_object("chassis", materials)
    body.to_object("body", materials)
    add_wheels(materials, LAYOUT)
    landing(materials, LAYOUT)
    add_kingpin(LAYOUT)
    logo_plane("logo_l", -1, materials)
    logo_plane("logo_r", 1, materials)


run(__doc__, build, LAYOUT, "public/models/tenteli.glb", uv=True)
