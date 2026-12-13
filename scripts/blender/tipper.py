"""Builds public/models/damper.glb: a 12.5 m, three-axle, half-pipe tipper semi-trailer.

blender -b -P scripts/blender/tipper.py -- [--out public/models/damper.glb] [--render shot.png]
"""

import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

from mathutils import Vector

from common import (Layout, Part, add_kingpin, add_wheels, chassis, landing, new_scene, rear_end, run,
                    running_gear, side_equipment)

LAYOUT = Layout(length=12.5, axles=(-4.55, -3.20, -1.85), kingpin=4.95, landing=3.0)
REAR, BEAM_X = LAYOUT.rear, LAYOUT.beam_x

# Body cross-section: flat sides above an elliptical floor.
BODY_RX, BODY_RY, BODY_MID, BODY_TOP = 1.22, 0.95, 2.40, 3.20
BODY_FLOOR = BODY_MID - BODY_RY


def profile(grow=0.0, seg=18):
    """Cross-section from the left rim, down around the floor, to the right rim."""
    rx, ry = BODY_RX + grow, BODY_RY + grow
    arc = [(-rx * math.cos(math.pi * i / seg), BODY_MID - ry * math.sin(math.pi * i / seg)) for i in range(seg + 1)]
    return [(-rx, BODY_TOP)] + arc + [(rx, BODY_TOP)]


def front_f(h):
    return 5.12 + (h - BODY_FLOOR) / (BODY_TOP - BODY_FLOOR) * 0.55


def rear_f(h):
    return REAR + 0.24 - (h - BODY_FLOOR) * 0.04


def tub_shell(p):
    outer, inner = profile(), profile(-0.035)
    section = outer + inner[::-1]
    front = [(x, front_f(h), h) for x, h in section]
    rear = [(x, rear_f(h), h) for x, h in section]
    # Connect the skins at the lips and end rims. The inside faces have their own finish.
    materials = ["govde"] * len(outer) + ["celik_ic"] * (len(inner) - 1)
    p.loft(materials + ["govde"] * 3, rear, front, closed=True, caps=True)
    wall = [(x, front_f(h) - 0.025, h) for x, h in outer]
    p.loft("govde", wall, front[:len(outer)], closed=True, caps=True)


def body(p):
    tub_shell(p)
    for x in (-BODY_RX, BODY_RX):  # top rails
        p.box("aluminyum", x, (rear_f(BODY_TOP) + front_f(BODY_TOP)) / 2, BODY_TOP + 0.04, 0.11, front_f(BODY_TOP) - rear_f(BODY_TOP), 0.1)
    p.box("aluminyum", 0, front_f(BODY_TOP) - 0.02, BODY_TOP + 0.04, 2 * BODY_RX, 0.09, 0.1)
    ribs = (-4.6, -2.9, -1.2, 0.5, 2.2, 3.9)
    stripe_ends = (-5.68, *ribs, 5.05)
    for f in ribs:
        hoop(p, "govde", f, 0.09, 0.05)
    for s in (-1, 1):
        for a, b in zip(stripe_ends, stripe_ends[1:]):
            p.box("sari", s * (BODY_RX + 0.002), (a + b) / 2, 2.52, 0.004, b - a - 0.12, 0.085)
        for f in (-3.87, -1.1, 1.6, 3.6):  # saddles between floor and chassis
            p.box("sase", s * BEAM_X, f, 1.51, 0.14, 0.5, 0.18)
    p.rod("branda", (-BODY_RX + 0.06, rear_f(BODY_TOP) + 0.1, BODY_TOP + 0.172), (-BODY_RX + 0.06, front_f(BODY_TOP) - 0.1, BODY_TOP + 0.172), 0.09, 16)
    for f in (-5.0, -2.0, 1.0, 4.0):
        p.rod("siyah", (-BODY_RX + 0.06, f, BODY_TOP + 0.172), (-BODY_RX + 0.06, f + 0.06, BODY_TOP + 0.172), 0.096, 16)
    for s in (-1, 1):
        p.side_plate("sase", s * BEAM_X, [(-5.88, 1.4), (-5.73, 1.35), (-5.43, 1.46), (-5.43, 1.62), (-5.88, 1.59)], 0.16)
    p.rod("celik", (-0.68, -5.72, 1.42), (0.68, -5.72, 1.42), 0.085)
    rear_door(p)
    front_ladder(p)


def hoop(p, mat, f, width, depth):
    """External reinforcement rib following the cross-section."""
    ring = profile(depth) + profile(-0.004)[::-1]
    p.loft(mat, [(x, f - width / 2, h) for x, h in ring],
           [(x, f + width / 2, h) for x, h in ring], closed=True, caps=True)


def rear_door(p):
    shape = profile(0.045)
    front = [(x, rear_f(h) - 0.005, h) for x, h in shape]
    back = [(x, rear_f(h) - 0.075, h) for x, h in shape]
    p.loft("govde", front, back, closed=True, caps=True)
    for h, half in ((1.95, 0.98), (2.55, 1.2), (3.05, 1.2)):
        p.box("celik", 0, rear_f(h) - 0.095, h, 2 * half, 0.05, 0.09)
    fold = [(-0.09, 0.07), (-0.055, 0.13), (0.055, 0.13), (0.09, 0.07)]
    for x in (-0.65, 0.65):
        ends = [[(x + dx, rear_f(h) - depth, h) for dx, depth in fold] for h in (1.90, 3.13)]
        p.loft("govde", *ends, closed=True, caps=True)
    top = rear_f(BODY_TOP)
    for s in (-1, 1):
        x = s * (BODY_RX + 0.025)
        p.box("govde", s * 1.215, top - 0.06, 2.92, 0.095, 0.10, 0.16)
        p.side_plate("sase", x, [(top + 0.5, BODY_TOP + 0.02), (top - 0.11, BODY_TOP + 0.14), (top - 0.11, 2.85), (top - 0.03, 2.85), (top - 0.03, BODY_TOP + 0.02)], 0.05)
        p.rod("krom", (x - s * 0.08, top + 0.45, BODY_TOP + 0.07), (x + s * 0.03, top + 0.45, BODY_TOP + 0.07), 0.035, 12)
        p.box("celik", s * 0.9, rear_f(1.87) - 0.075, 1.84, 0.12, 0.12, 0.20)
        p.rod("celik", (s * 0.9, rear_f(1.75) - 0.09, 1.75), (s * 0.9, rear_f(1.75) - 0.09, 1.64), 0.035, 10)  # latch


def front_ladder(p):
    # The front ladder follows the inclined bulkhead alongside the hydraulic ram.
    for x in (-1.14, -0.77):
        ends = [(x, front_f(h) + 0.135, h) for h in (1.05, 3.38)]
        p.rod("aluminyum", *ends, 0.025)
        for h in (2.15, 3.10):
            p.rod("celik", (x, front_f(h) - 0.025, h), (x, front_f(h) + 0.135, h), 0.025)
    for h in (1.12, 1.43, 1.74, 2.05, 2.36, 2.67, 2.98, 3.29):
        p.rod("aluminyum", (-1.14, front_f(h) + 0.135, h), (-0.77, front_f(h) + 0.135, h), 0.018)


def hydraulic(p):
    base, tip = Vector((0, 5.62, 1.42)), Vector((0, 5.93, 3.02))
    at = lambda k: tuple(base.lerp(tip, k))
    for k0, k1, radius, mat in ((0.0, 0.46, 0.125, "sase"), (0.44, 0.73, 0.095, "krom"), (0.71, 1.0, 0.07, "krom")):
        p.rod(mat, at(k0), at(k1), radius, 20)
        p.rod("celik", at(k1 - 0.03), at(k1), radius + 0.018, 20)
    p.box("sase", 0, 5.6, 1.4, 1.16, 0.3, 0.12)
    p.box("celik", 0, (front_f(3.0) + 5.93) / 2, 3.02, 0.36, 0.42, 0.14)
    p.rod("krom", (-0.24, 5.93, 3.02), (0.24, 5.93, 3.02), 0.05, 12)
    p.rod("siyah", (0.1, 5.66, 1.5), (0.5, 6.05, 1.3), 0.025, 8)  # hose


def build():
    materials = new_scene()
    frame, tub = Part(), Part()
    chassis(frame, LAYOUT, (-5.7, -5.0, -3.87, -2.52, -1.1, 0.2, 1.6, 2.6), (3.9, 4.6, 5.45, 6.1))
    for step in (running_gear, side_equipment, rear_end):
        step(frame, LAYOUT)
    hydraulic(frame)
    body(tub)
    frame.to_object("chassis", materials)
    tub.to_object("body", materials)
    add_wheels(materials, LAYOUT)
    landing(materials, LAYOUT)
    add_kingpin(LAYOUT)


run(__doc__, build, LAYOUT, "public/models/damper.glb")
