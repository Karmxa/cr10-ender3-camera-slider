#!/usr/bin/env python3
"""
Generates a 100% enclosed, 2-piece, support-free matte-black enclosure specifically for
the Creality V4.2.2 mainboard (70.25 x 100.75 mm), sized at 111.0 x 144.0 mm so it
drops straight into the 113.0 mm upper deck of console_psu_cradle_print2x.stl!

Cutouts (all open-top notches capped cleanly by the vented lid -> ZERO supports &
you don't even have to unplug the LCD ribbon or unscrew the XT60 power wires!):
  - Front-Left  (X = -34..-4 mm):  Rainbow LCD ribbon cable exit
  - Front-Right (X = +2..+36 mm):  MicroSD card slot (H8) + Micro-USB access
  - Rear-Left   (X = -38..-12 mm): Yellow XT60 Power cable exit
  - Rear-Right  (X = +12..+38 mm): Y-Motor + Y-STOP slider cables exit
  - Rear Chamber (34mm deep):      Spacious pocket for the 2 coiled taped thermistors!
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_slider_assets import MeshBuilder, circle_poly, rect_poly

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "stl", "compact_upgrade_and_console"))
os.makedirs(OUT_DIR, exist_ok=True)


def add_solid_box(m, x0, y0, x1, y1, z0, z1):
    """Adds a self-contained closed rectangular prism (guaranteed manifold)."""
    p = rect_poly(x0, y0, x1, y1)
    m.add_horizontal_face(p, [], z0, up=False)
    m.add_horizontal_face(p, [], z1, up=True)
    m.add_wall(p, z0, z1, is_hole=False)


# To guarantee 100% strict 2-manifold topology (ZERO coplanar touching faces!),
# we build each STL as a clean multi-layer extruded mesh with exact shared vertices.

def build_mainboard_case_base():
    """
    Outer dimensions: 111.0 mm (X: -55.5..+55.5) x 144.0 mm (Y: 0..144) x 34.0 mm tall.
    Inner cavity:     103.0 mm (X: -51.5..+51.5) x 136.0 mm (Y: 4..140).
    PCB cradle:       Drops 70.25 x 100.75 mm V4.2.2 board onto Z=7.0mm rails,
                      centered X in [-35.8, +35.8] (71.6mm pocket), Y in [4.0, 105.8] (101.8mm pocket),
                      with 15.7mm side wire channels on BOTH left and right + 34.2mm rear chamber!
    4 Corner M3 screw posts (10x10mm) in inner corners with 2.8mm pilot holes for the lid!
    """
    m = MeshBuilder()

    # Exact outer ring with split vertices matching ALL front/rear cutout x-coordinates:
    # Front (Y=0):  -34, -4, +2, +36
    # Rear (Y=144): -38, -12, +12, +38
    outer = [
        (-55.5, 0.0), (-34.0, 0.0), (-4.0, 0.0), (2.0, 0.0), (36.0, 0.0), (55.5, 0.0),
        (55.5, 4.0), (55.5, 140.0), (55.5, 144.0),
        (38.0, 144.0), (12.0, 144.0), (-12.0, 144.0), (-38.0, 144.0), (-55.5, 144.0),
        (-55.5, 140.0), (-55.5, 4.0),
    ]

    # Inner perimeter wall outline at Z=3..8 (with 4 integrated 10x10mm corner posts!)
    # Corner posts occupy:
    #   FL: X[-51.5..-41.5], Y[4..14]     -> hole center (-46.5, 9.0)
    #   FR: X[+41.5..+51.5], Y[4..14]     -> hole center (+46.5, 9.0)
    #   RR: X[+41.5..+51.5], Y[130..140]  -> hole center (+46.5, 135.0)
    #   RL: X[-51.5..-41.5], Y[130..140]  -> hole center (-46.5, 135.0)
    inner_cavity_3_8 = [
        (-41.5, 4.0), (-34.0, 4.0), (-4.0, 4.0), (2.0, 4.0), (36.0, 4.0), (41.5, 4.0),
        (41.5, 14.0), (51.5, 14.0),
        (51.5, 130.0), (41.5, 130.0),
        (41.5, 140.0), (38.0, 140.0), (12.0, 140.0), (-12.0, 140.0), (-38.0, 140.0), (-41.5, 140.0),
        (-41.5, 130.0), (-51.5, 130.0),
        (-51.5, 14.0), (-41.5, 14.0),
    ]

    # Separate internal PCB cradle islands rising from the Z=3.0mm floor!
    # Left & right PCB shelf bars: X[-38.5..-33.5] and X[+33.5..+38.5], Y[8.0..108.0]
    # Wait: leave a clean 4mm gap from Y=4.0 front wall (starting at Y=8.0) so they are
    # completely disjoint islands sitting on the Z=3.0 floor (zero shared-edge complexity!),
    # supporting the PCB cleanly at Y=8..105.5mm AND blocking rearward slip at Y=105.5..109.0!
    # Even better: ONE clean U-shaped PCB cradle island sitting on Z=3.0mm floor:
    #   Outer U: X in [-38.5, +38.5], Y in [8.0, 109.0]
    #   Inner open under-PCB void: X in [-33.5, +33.5], Y in [8.0, 104.0] -> keeps underside pins 4mm clear!
    #   So U-cradle shelf polygon (Z=3.0..7.0mm):
    pcb_shelf_u = [
        (-38.5, 8.0), (-33.5, 8.0), (-33.5, 104.0), (33.5, 104.0), (33.5, 8.0), (38.5, 8.0),
        (38.5, 109.0), (-38.5, 109.0),
    ]
    # Raised outer lip on the U-cradle (Z=7.0..11.5mm) to hug the 70.25 x 100.75mm PCB snugly!
    # Inner lip walls at X = +/-35.9 (71.8mm inner width!) and Y = 106.0 (102.0mm from front wall Y=4.0!)
    pcb_lip_u = [
        (-38.5, 8.0), (-35.9, 8.0), (-35.9, 106.0), (35.9, 106.0), (35.9, 8.0), (38.5, 8.0),
        (38.5, 109.0), (-38.5, 109.0),
    ]
    # Exact upward shelf ledge at Z=7.0 (pcb_shelf_u minus pcb_lip_u):
    pcb_shelf_ledge_7 = [
        (-35.9, 8.0), (-33.5, 8.0), (-33.5, 104.0), (33.5, 104.0), (33.5, 8.0), (35.9, 8.0),
        (35.9, 106.0), (-35.9, 106.0),
    ]
    # Ensure pcb_shelf_u includes the exact split vertices (-35.9, 8.0) and (35.9, 8.0)!
    pcb_shelf_u_exact = [
        (-38.5, 8.0), (-35.9, 8.0), (-33.5, 8.0), (-33.5, 104.0), (33.5, 104.0), (33.5, 8.0), (35.9, 8.0), (38.5, 8.0),
        (38.5, 109.0), (-38.5, 109.0),
    ]

    # --- Layer Z = 0.0 .. 3.0 (Solid flat base) ---
    m.add_horizontal_face(outer, [], 0.0, up=False)
    m.add_wall(outer, 0.0, 3.0, is_hole=False)

    # Interior floor at Z = 3.0 (inner_cavity_3_8 minus pcb_shelf_u_exact!)
    m.add_horizontal_face(inner_cavity_3_8, [pcb_shelf_u_exact], 3.0, up=True)

    # --- PCB Cradle Island: Z = 3.0 .. 7.0 (shelf) + Z = 7.0 .. 11.5 (retention lip) ---
    m.add_wall(pcb_shelf_u_exact, 3.0, 7.0, is_hole=False)
    m.add_horizontal_face(pcb_shelf_ledge_7, [], 7.0, up=True)
    m.add_wall(pcb_lip_u, 7.0, 11.5, is_hole=False)
    m.add_horizontal_face(pcb_lip_u, [], 11.5, up=True)

    # --- Outer Perimeter Wall Solid Band: Z = 3.0 .. 8.0 ---
    m.add_wall(outer, 3.0, 8.0, is_hole=False)
    m.add_wall(inner_cavity_3_8, 3.0, 8.0, is_hole=True)

    # --- At Z = 8.0: 4 Open-Top Cutouts Begin! ---
    # The solid perimeter wall splits cleanly into 4 separate standing wall sections (C-segments + pillars):
    # 1. Left Wall + Front-Left Corner + Rear-Left Corner:
    wall_L = [
        (-55.5, 0.0), (-34.0, 0.0), (-34.0, 4.0), (-41.5, 4.0), (-41.5, 14.0), (-51.5, 14.0),
        (-51.5, 130.0), (-41.5, 130.0), (-41.5, 140.0), (-38.0, 140.0), (-38.0, 144.0),
        (-55.5, 144.0), (-55.5, 140.0), (-55.5, 4.0),
    ]
    # 2. Right Wall + Front-Right Corner + Rear-Right Corner:
    wall_R = [
        (36.0, 0.0), (55.5, 0.0), (55.5, 4.0), (55.5, 140.0), (55.5, 144.0), (38.0, 144.0),
        (38.0, 140.0), (41.5, 140.0), (41.5, 130.0), (51.5, 130.0),
        (51.5, 14.0), (41.5, 14.0), (41.5, 4.0), (36.0, 4.0),
    ]
    # 3. Front Center Divider Pillar (between LCD ribbon notch and MicroSD/USB notch):
    pillar_front = rect_poly(-4.0, 0.0, 2.0, 4.0)
    # 4. Rear Center Divider Pillar (between XT60 power notch and Y-cables notch):
    pillar_rear = rect_poly(-12.0, 140.0, 12.0, 144.0)

    # 4 Horizontal Sill Faces at Z = 8.0 (bottom edges of the 4 open-top cable/port notches!)
    sill_FL = rect_poly(-34.0, 0.0, -4.0, 4.0)       # Rainbow LCD ribbon sill
    sill_FR = rect_poly(2.0, 0.0, 36.0, 4.0)         # MicroSD + USB sill
    sill_RL = rect_poly(-38.0, 140.0, -12.0, 144.0)  # XT60 Power sill
    sill_RR = rect_poly(12.0, 140.0, 38.0, 144.0)    # Y Motor + Y-STOP sill

    for sill in (sill_FL, sill_FR, sill_RL, sill_RR):
        m.add_horizontal_face(sill, [], 8.0, up=True)

    # --- Layer Z = 8.0 .. 18.0 (Walls & posts solid before M3 screw pilot holes begin) ---
    for seg in (wall_L, wall_R, pillar_front, pillar_rear):
        m.add_wall(seg, 8.0, 18.0, is_hole=False)

    # 4 M3 self-tapping pilot holes (2.85mm dia, r=1.425mm) in the 4 corner posts from Z=18..34mm!
    m3_FL = circle_poly(-46.5, 9.0, 1.425, 24)
    m3_RL = circle_poly(-46.5, 135.0, 1.425, 24)
    m3_FR = circle_poly(46.5, 9.0, 1.425, 24)
    m3_RR = circle_poly(46.5, 135.0, 1.425, 24)

    # Bottom caps of the 4 blind M3 pilot holes at Z = 18.0 (facing UP into each hole!)
    for h in (m3_FL, m3_RL, m3_FR, m3_RR):
        m.add_horizontal_face(h, [], 18.0, up=True)
        m.add_wall(h, 18.0, 34.0, is_hole=True)

    # --- Layer Z = 18.0 .. 34.0 (Walls up to lid rim) ---
    for seg in (wall_L, wall_R, pillar_front, pillar_rear):
        m.add_wall(seg, 18.0, 34.0, is_hole=False)

    # Top rim faces at Z = 34.0
    m.add_horizontal_face(wall_L, [m3_FL, m3_RL], 34.0, up=True)
    m.add_horizontal_face(wall_R, [m3_FR, m3_RR], 34.0, up=True)
    m.add_horizontal_face(pillar_front, [], 34.0, up=True)
    m.add_horizontal_face(pillar_rear, [], 34.0, up=True)

    m.verify_and_write_stl(os.path.join(OUT_DIR, "mainboard_case_base.stl"))


def build_mainboard_case_lid():
    """
    Matching flat vented lid for mainboard_case_base.stl!
    Prints UPSIDE-DOWN (flat outer top at Z=0, alignment tabs rising Z=3.5..6.5mm) -> ZERO supports!
    - Outer size: 111.0 x 144.0 mm, thickness 3.5 mm.
    - 4 corner M3 clearance holes (3.4mm dia) matching (-/+46.5, 9.0/135.0).
    - 6 sleek slotted passive cooling vents over the V4.2.2 stepper heatsinks!
    - 2 inner alignment rails (Z=3.5..6.5mm) that drop inside the left/right walls to center the lid!
    """
    m = MeshBuilder()

    # Exact outer ring with split vertices at X = +/-38.0 and Y = 20.0, 124.0 so every tile has <= 1 hole!
    outer = [
        (-55.5, 0.0), (-38.0, 0.0), (38.0, 0.0), (55.5, 0.0),
        (55.5, 20.0), (55.5, 124.0), (55.5, 144.0),
        (38.0, 144.0), (-38.0, 144.0), (-55.5, 144.0),
        (-55.5, 124.0), (-55.5, 20.0),
    ]

    # 4 corner M3 through-holes (r = 1.7mm -> 3.4mm dia)
    m3_FL = circle_poly(-46.5, 9.0, 1.7, 24)
    m3_RL = circle_poly(-46.5, 135.0, 1.7, 24)
    m3_FR = circle_poly(46.5, 9.0, 1.7, 24)
    m3_RR = circle_poly(46.5, 135.0, 1.7, 24)

    # 6 passive cooling vent slots over V4.2.2 heatsinks (each inside its own Y-band!)
    band_ys = [0.0, 20.0, 33.0, 46.0, 59.0, 72.0, 85.0, 98.0, 124.0, 144.0]
    vents = [rect_poly(-30.0, 23.5 + i * 13.0, 30.0, 29.0 + i * 13.0) for i in range(6)]

    # Inner alignment tabs (inside Y=20..124 tile, completely separate from corner M3 holes!)
    tab_L = rect_poly(-50.8, 24.0, -47.8, 120.0)
    tab_R = rect_poly(47.8, 24.0, 50.8, 120.0)

    # Middle tiles along X = +/-38.0 share exact vertices with center strip bands!
    mid_ys = [20.0, 33.0, 46.0, 59.0, 72.0, 85.0, 98.0, 124.0]
    left_mid = [(-55.5, 20.0)] + [(-38.0, y) for y in mid_ys] + [(-55.5, 124.0)]
    right_mid = [(38.0, 20.0), (55.5, 20.0), (55.5, 124.0)] + [(38.0, y) for y in reversed(mid_ys[1:])]

    def add_tiled_face(z, up, include_tabs=False):
        # Left column (3 simple single-hole tiles!)
        m.add_horizontal_face(rect_poly(-55.5, 0.0, -38.0, 20.0), [m3_FL], z, up=up)
        m.add_horizontal_face(left_mid, [tab_L] if include_tabs else [], z, up=up)
        m.add_horizontal_face(rect_poly(-55.5, 124.0, -38.0, 144.0), [m3_RL], z, up=up)
        # Right column (3 simple single-hole tiles!)
        m.add_horizontal_face(rect_poly(38.0, 0.0, 55.5, 20.0), [m3_FR], z, up=up)
        m.add_horizontal_face(right_mid, [tab_R] if include_tabs else [], z, up=up)
        m.add_horizontal_face(rect_poly(38.0, 124.0, 55.5, 144.0), [m3_RR], z, up=up)
        # Center column (front solid, 6 vented bands, rear solid)
        m.add_horizontal_face(rect_poly(-38.0, 0.0, 38.0, 20.0), [], z, up=up)
        for i in range(6):
            m.add_horizontal_face(rect_poly(-38.0, band_ys[i + 1], 38.0, band_ys[i + 2]), [vents[i]], z, up=up)
        m.add_horizontal_face(rect_poly(-38.0, 98.0, 38.0, 124.0), [], z, up=up)
        m.add_horizontal_face(rect_poly(-38.0, 124.0, 38.0, 144.0), [], z, up=up)

    # z = 0.0 .. 3.5 (Main lid plate)
    add_tiled_face(0.0, up=False, include_tabs=False)
    add_tiled_face(3.5, up=True, include_tabs=True)
    m.add_wall(outer, 0.0, 3.5, is_hole=False)
    for h in [m3_FL, m3_RL, m3_FR, m3_RR] + vents:
        m.add_wall(h, 0.0, 3.5, is_hole=True)

    # Raised alignment tabs: Z = 3.5 .. 6.5 (when flipped onto base, drop 3mm inside the side walls!)
    for tab in (tab_L, tab_R):
        m.add_wall(tab, 3.5, 6.5, is_hole=False)
        m.add_horizontal_face(tab, [], 6.5, up=True)

    m.verify_and_write_stl(os.path.join(OUT_DIR, "mainboard_case_lid.stl"))


if __name__ == "__main__":
    print("=== Building & Verifying Enclosed V4.2.2 Mainboard Case STLs ===")
    build_mainboard_case_base()
    build_mainboard_case_lid()
