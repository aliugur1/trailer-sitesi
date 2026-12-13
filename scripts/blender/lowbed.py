"""Builds public/models/lowbed.glb: a 13.6 m, four-axle lowbed with a gooseneck and two hydraulic ramps.

blender -b -P scripts/blender/lowbed.py -- [--out public/models/lowbed.glb] [--render shot.png]
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

from common import Layout, Part, add_kingpin, add_wheels, landing, new_scene, run

LAYOUT = Layout(length=13.6, axles=(-4.25, -3.15, -2.05, -0.95), kingpin=5.6, landing=3.9, tyre_r=0.40, beam_x=0.7)
REAR, FRONT, BEAM_X = LAYOUT.rear, LAYOUT.front, LAYOUT.beam_x
DECK = 0.95
RAMP_HINGE = -4.85

# Side view of the two main beams: low bed between the bogie and the neck, then up over the fifth wheel.
BEAM = [(RAMP_HINGE, 0.81), (-0.45, 0.81), (-0.1, 0.56), (3.0, 0.56), (4.25, 1.18), (6.7, 1.18),
        (6.7, 1.44), (4.05, 1.44), (3.25, 0.91), (RAMP_HINGE, 0.91)]


def beams(p):
    for s in (-1, 1):
        x = s * BEAM_X
        p.side_plate("sase", x, BEAM, 0.06)
        for (f0, h0), (f1, h1) in zip(BEAM[:5], BEAM[1:6]):  # bottom flange
            p.side_plate("sase", x, [(f0, h0), (f1, h1), (f1, h1 - 0.03), (f0, h0 - 0.03)], 0.2)
    for f in (-4.7, -3.7, -2.6, -1.5, -0.5, 0.6, 1.8, 2.9):
        p.box("sase", 0, f, 0.86, 2.4, 0.1, 0.1)
    for f in (4.5, 5.2, 6.0):
        p.box("sase", 0, f, 1.31, 1.4, 0.1, 0.16)


def deck(p):
    length, middle = 3.25 - RAMP_HINGE, (3.25 + RAMP_HINGE) / 2
    for i in range(8):  # separate planks, so the gaps read at a distance
        p.box("ahsap", -1.05 + i * 0.3, middle, DECK - 0.02, 0.285, length, 0.04)
    for s in (-1, 1):
        x = s * 1.228
        p.box("govde", x, middle, 0.89, 0.06, length, 0.13)
        p.box("sari", s * 1.261, middle, 0.91, 0.006, length - 0.5, 0.045)
        for k in range(6):
            f = RAMP_HINGE + 0.55 + k * 1.4
            p.box("celik", s * 1.262, f, 0.85, 0.014, 0.16, 0.06)  # lashing eyes
            p.rod("krom", (s * 1.266, f - 0.06, 0.82), (s * 1.266, f + 0.06, 0.82), 0.008, 8)
        for f in (RAMP_HINGE + 0.15, -0.5, 3.1):
            p.box("lamba_amber", s * 1.262, f, 0.91, 0.008, 0.09, 0.04)


def gooseneck(p):
    p.box("celik", 0, 5.4, 1.465, 1.9, 2.6, 0.05)  # top plate
    for s in (-1, 1):
        p.box("govde", s * 0.98, 5.4, 1.43, 0.07, 2.6, 0.13)
        p.box("sari", s * 1.018, 5.4, 1.44, 0.006, 2.2, 0.045)
    p.box("govde", 0, 4.12, 1.68, 1.9, 0.08, 0.38)  # load stop
    for x in (-0.75, -0.25, 0.25, 0.75):
        p.box("celik", x, 4.17, 1.66, 0.08, 0.03, 0.34)
    p.box("siyah", 0.45, 6.0, 1.66, 0.8, 0.5, 0.34)  # toolbox
    p.box("celik", 0, LAYOUT.kingpin, 1.165, 1.2, 1.6, 0.02)
    p.rod("krom", (0, LAYOUT.kingpin, 1.16), (0, LAYOUT.kingpin, 1.03), 0.045)
    p.box("sase", 0, FRONT - 0.075, 1.31, 1.5, 0.05, 0.24)
    for x, mat in ((-0.16, "lamba_kirmizi"), (0, "lamba_beyaz"), (0.16, "lamba_amber")):
        p.rod(mat, (x, FRONT - 0.1, 1.31), (x, FRONT, 1.31), 0.03, 10)


def bogie(p):
    r, track = LAYOUT.tyre_r, LAYOUT.track
    for f in LAYOUT.axles:
        p.rod("sase", (-track + 0.1, f, r), (track - 0.1, f, r), 0.065)
        for s in (-1, 1):
            x = s * BEAM_X
            p.side_plate("sase", x, [(f + 0.42, 0.82), (f + 0.34, 0.82), (f + 0.3, 0.46), (f + 0.42, 0.46)], 0.1)  # hanger
            p.side_plate("sase", x, [(f + 0.4, 0.52), (f + 0.4, 0.44), (f - 0.32, 0.33), (f - 0.32, 0.42)], 0.09)
            p.rod("siyah", (x, f - 0.26, 0.4), (x, f - 0.26, 0.81), 0.12, 16)  # air spring
            p.rod("celik", (s * 0.76, f, r), (s * 0.9, f, r), 0.16, 18)


def ramps(p):
    slope = lambda f: 0.95 - (RAMP_HINGE - f) / (RAMP_HINGE - REAR) * 0.89
    for s in (-1, 1):
        x = s * 0.75
        p.side_plate("celik", x, [(RAMP_HINGE, 0.95), (REAR, 0.06), (REAR, 0.0), (REAR + 0.25, 0.0), (RAMP_HINGE, 0.82)], 0.74)
        for i in range(1, 9):
            f = RAMP_HINGE - i * 0.21
            p.side_plate("aluminyum", x, [(f, slope(f)), (f - 0.05, slope(f - 0.05)), (f - 0.05, slope(f - 0.05) + 0.028), (f, slope(f) + 0.028)], 0.7)
        p.rod("celik", (x - 0.36, RAMP_HINGE, 0.89), (x + 0.36, RAMP_HINGE, 0.89), 0.06, 12)  # hinge
        p.rod("sase", (s * 0.5, -4.6, 0.52), (s * 0.5, -5.15, 0.49), 0.07, 14)  # ram barrel
        p.rod("krom", (s * 0.5, -5.1, 0.49), (s * 0.5, -5.55, 0.47), 0.045, 14)


def lights(p):
    f = RAMP_HINGE + 0.08
    p.box("sase", 0, f, 0.66, 2.5, 0.07, 0.17)
    for x in (-0.62, 0.62):
        p.box("sase", x, f + 0.02, 0.77, 0.08, 0.08, 0.1)
    for s in (-1, 1):
        p.box("lamba_kirmizi", s * 1.18, f - 0.042, 0.66, 0.11, 0.015, 0.11)
        p.box("lamba_amber", s * 1.06, f - 0.042, 0.66, 0.1, 0.015, 0.11)
        p.box("siyah", s * LAYOUT.track, f - 0.02, 0.33, 0.34, 0.02, 0.5)  # mud flap
    p.box("lamba_beyaz", 0, f - 0.042, 0.66, 0.5, 0.012, 0.11)


def build():
    materials = new_scene()
    frame = Part()
    for step in (beams, deck, gooseneck, bogie, ramps, lights):
        step(frame)
    frame.to_object("chassis", materials)
    add_wheels(materials, LAYOUT, spare=False)
    landing(materials, LAYOUT)
    add_kingpin(LAYOUT, 1.08)


run(__doc__, build, LAYOUT, "public/models/lowbed.glb")
