#!/usr/bin/env python3
"""
Generates verified, watertight binary STL files and ready-to-run G-code presets
for the CR-10 V1 + Ender 3 Pro Motorized Camera Slider (SCORP-Mini 2 + ZV-E10).
"""

import math
import os
import struct
from collections import Counter

OUT_BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "out"))
STL_DIR = os.path.join(OUT_BASE, "stl")
GCODE_DIR = os.path.join(OUT_BASE, "gcode")
os.makedirs(STL_DIR, exist_ok=True)
os.makedirs(GCODE_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Exact 2D Polygon + Holes Ear-Clipping & Multi-Layer Watertight STL Builder
# ---------------------------------------------------------------------------

EPS = 1e-9

def poly_area(pts):
    a = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return 0.5 * a

def ensure_ccw(pts):
    return pts if poly_area(pts) > 0 else list(reversed(pts))

def ensure_cw(pts):
    return pts if poly_area(pts) < 0 else list(reversed(pts))

def cross2(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

def pt_in_tri(p, a, b, c):
    c1 = cross2(a, b, p)
    c2 = cross2(b, c, p)
    c3 = cross2(c, a, p)
    return c1 >= -EPS and c2 >= -EPS and c3 >= -EPS

def seg_intersects_strict(a, b, c, d):
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    o1 = orient(a, b, c)
    o2 = orient(a, b, d)
    o3 = orient(c, d, a)
    o4 = orient(c, d, b)
    return (o1 * o2 < -EPS) and (o3 * o4 < -EPS)

def merge_holes_into_outer(outer, holes):
    """
    Standard David Eberly bridge-merging of CW holes into a CCW outer polygon,
    keeping exact vertex coordinates (zero T-junctions!).
    Returns a single simple CCW polygon (with zero-width bridges) ready for ear clipping.
    """
    poly = ensure_ccw(list(outer))
    cw_holes = [ensure_cw(list(h)) for h in holes]
    # Process holes in descending order of their rightmost vertex X
    hole_order = sorted(
        cw_holes,
        key=lambda h: max(p[0] for p in h),
        reverse=True,
    )

    for hole in hole_order:
        # Rightmost vertex of this hole
        m_idx = max(range(len(hole)), key=lambda i: (hole[i][0], hole[i][1]))
        M = hole[m_idx]

        # Find closest intersection of ray M -> (+inf, M.y) with edges of poly
        best_x = float("inf")
        best_edge_idx = -1
        n = len(poly)
        for i in range(n):
            a = poly[i]
            b = poly[(i + 1) % n]
            # Check if edge crosses y = M[1] with poly interior to the left
            if (a[1] <= M[1] < b[1]) or (b[1] <= M[1] < a[1]):
                t = (M[1] - a[1]) / (b[1] - a[1])
                ix = a[0] + t * (b[0] - a[0])
                if ix >= M[0] - EPS and ix < best_x:
                    best_x = ix
                    best_edge_idx = i

        if best_edge_idx == -1:
            # Fallback: pick nearest visible vertex of poly
            candidates = list(range(n))
        else:
            a = poly[best_edge_idx]
            b = poly[(best_edge_idx + 1) % n]
            I = (best_x, M[1])
            # Pick endpoint with larger x
            P_idx = best_edge_idx if a[0] >= b[0] else (best_edge_idx + 1) % n
            P = poly[P_idx]

            # Check if any reflex vertex of poly lies inside triangle (M, I, P)
            # Ensure triangle orientation for test
            if cross2(M, I, P) < 0:
                tri = (M, P, I)
            else:
                tri = (M, I, P)

            best_v = P_idx
            best_score = None
            for i in range(n):
                v = poly[i]
                if v == P or v == M:
                    continue
                if v[0] < M[0] - EPS:
                    continue
                if pt_in_tri(v, tri[0], tri[1], tri[2]):
                    ang = abs(math.atan2(v[1] - M[1], v[0] - M[0]))
                    dist2 = (v[0] - M[0]) ** 2 + (v[1] - M[1]) ** 2
                    score = (ang, dist2)
                    if best_score is None or score < best_score:
                        best_score = score
                        best_v = i
            candidates = [best_v] + [i for i in range(n) if i != best_v]

        # Pick first candidate vertex V where segment M-V doesn't cross poly or hole edges
        chosen_idx = None
        for idx in candidates:
            V = poly[idx]
            blocked = False
            for i in range(n):
                e1, e2 = poly[i], poly[(i + 1) % n]
                if e1 == V or e2 == V:
                    continue
                if seg_intersects_strict(M, V, e1, e2):
                    blocked = True
                    break
            if not blocked:
                for i in range(len(hole)):
                    e1, e2 = hole[i], hole[(i + 1) % len(hole)]
                    if e1 == M or e2 == M:
                        continue
                    if seg_intersects_strict(M, V, e1, e2):
                        blocked = True
                        break
            if not blocked:
                chosen_idx = idx
                break

        if chosen_idx is None:
            raise RuntimeError(f"Could not find visible bridge vertex for hole at {M}")

        # Splice hole into poly: ... -> V -> M -> hole... -> M -> V -> ...
        hole_rot = hole[m_idx:] + hole[:m_idx]
        poly = (
            poly[: chosen_idx + 1]
            + hole_rot
            + [M, poly[chosen_idx]]
            + poly[chosen_idx + 1 :]
        )
    return poly

def ear_clip(poly_pts):
    """Ear-clipping triangulation of a CCW simple (or bridged) polygon."""
    pts = list(poly_pts)
    idxs = list(range(len(pts)))
    tris = []
    guard = 0
    max_guard = len(pts) * len(pts) + 100

    while len(idxs) > 3 and guard < max_guard:
        guard += 1
        ear_found = False
        m = len(idxs)
        for i in range(m):
            i_prev = idxs[(i - 1) % m]
            i_curr = idxs[i]
            i_next = idxs[(i + 1) % m]
            a, b, c = pts[i_prev], pts[i_curr], pts[i_next]
            area2 = cross2(a, b, c)
            if area2 <= EPS:
                continue
            # Check no other distinct vertex lies inside triangle (a, b, c)
            contains = False
            for j in idxs:
                if j in (i_prev, i_curr, i_next):
                    continue
                p = pts[j]
                if (
                    (abs(p[0] - a[0]) < EPS and abs(p[1] - a[1]) < EPS)
                    or (abs(p[0] - b[0]) < EPS and abs(p[1] - b[1]) < EPS)
                    or (abs(p[0] - c[0]) < EPS and abs(p[1] - c[1]) < EPS)
                ):
                    continue
                if pt_in_tri(p, a, b, c):
                    contains = True
                    break
            if not contains:
                tris.append((a, b, c))
                idxs.pop(i)
                ear_found = True
                break
        if not ear_found:
            # Remove collinear/degenerate vertex if any
            removed = False
            for i in range(len(idxs)):
                a = pts[idxs[(i - 1) % len(idxs)]]
                b = pts[idxs[i]]
                c = pts[idxs[(i + 1) % len(idxs)]]
                if abs(cross2(a, b, c)) <= 1e-7:
                    idxs.pop(i)
                    removed = True
                    break
            if not removed:
                raise RuntimeError(f"Ear clipping stalled with {len(idxs)} vertices left")

    if len(idxs) == 3:
        a, b, c = pts[idxs[0]], pts[idxs[1]], pts[idxs[2]]
        if cross2(a, b, c) > EPS:
            tris.append((a, b, c))
    return tris

def triangulate_region(outer, holes=None):
    holes = holes or []
    merged = merge_holes_into_outer(outer, holes)
    return ear_clip(merged)

def round_pt(p):
    return (round(p[0], 6), round(p[1], 6), round(p[2], 6))

class MeshBuilder:
    def __init__(self):
        self.tris = []  # list of (v0, v1, v2) with 3D tuples

    def add_tri(self, v0, v1, v2):
        v0, v1, v2 = round_pt(v0), round_pt(v1), round_pt(v2)
        if v0 == v1 or v1 == v2 or v2 == v0:
            return
        self.tris.append((v0, v1, v2))

    def add_quad(self, v0, v1, v2, v3):
        self.add_tri(v0, v1, v2)
        self.add_tri(v0, v2, v3)

    def add_horizontal_face(self, outer, holes, z, up=True):
        tris_2d = triangulate_region(outer, holes)
        for a, b, c in tris_2d:
            va = (a[0], a[1], z)
            vb = (b[0], b[1], z)
            vc = (c[0], c[1], z)
            if up:
                self.add_tri(va, vb, vc)
            else:
                self.add_tri(va, vc, vb)

    def add_wall(self, loop_2d, z0, z1, is_hole=False):
        """
        Adds vertical side wall for a 2D loop between z0 and z1 (z1 > z0).
        If outer (is_hole=False), loop is made CCW -> outward normals point away from interior.
        If hole (is_hole=True), loop is made CW -> outward normals point into the hole.
        """
        pts = ensure_cw(list(loop_2d)) if is_hole else ensure_ccw(list(loop_2d))
        n = len(pts)
        for i in range(n):
            p0 = pts[i]
            p1 = pts[(i + 1) % n]
            b0 = (p0[0], p0[1], z0)
            b1 = (p1[0], p1[1], z0)
            t1 = (p1[0], p1[1], z1)
            t0 = (p0[0], p0[1], z1)
            self.add_quad(b0, b1, t1, t0)

    def verify_and_write_stl(self, path):
        # 1. Verify manifoldness: every directed edge (a,b) must appear exactly once,
        #    and its opposite (b,a) must appear exactly once.
        directed = Counter()
        for v0, v1, v2 in self.tris:
            directed[(v0, v1)] += 1
            directed[(v1, v2)] += 1
            directed[(v2, v0)] += 1

        bad_dup = [e for e, c in directed.items() if c != 1]
        naked = [e for e in directed if (e[1], e[0]) not in directed]
        if bad_dup or naked:
            raise RuntimeError(
                f"Mesh {os.path.basename(path)} failed manifold check! "
                f"dup_edges={len(bad_dup)}, naked_edges={len(naked)}"
            )

        # 2. Signed volume & bounding box
        vol = 0.0
        xs, ys, zs = [], [], []
        for v0, v1, v2 in self.tris:
            vol += (
                v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
                + v0[1] * (v1[2] * v2[0] - v1[0] * v2[2])
                + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
            ) / 6.0
            for v in (v0, v1, v2):
                xs.append(v[0])
                ys.append(v[1])
                zs.append(v[2])

        if vol <= 0:
            raise RuntimeError(f"Mesh {os.path.basename(path)} has non-positive volume: {vol}")

        # 3. Write binary STL
        with open(path, "wb") as f:
            header = f"CameraSlider STL: {os.path.basename(path)}".encode("ascii")
            header = header[:80].ljust(80, b"\x00")
            f.write(header)
            f.write(struct.pack("<I", len(self.tris)))
            for v0, v1, v2 in self.tris:
                ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
                vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
                nx = uy * vz - uz * vy
                ny = uz * vx - ux * vz
                nz = ux * vy - uy * vx
                mag = math.sqrt(nx * nx + ny * ny + nz * nz)
                if mag > 0:
                    nx, ny, nz = nx / mag, ny / mag, nz / mag
                f.write(
                    struct.pack(
                        "<12fH",
                        nx, ny, nz,
                        v0[0], v0[1], v0[2],
                        v1[0], v1[1], v1[2],
                        v2[0], v2[1], v2[2],
                        0,
                    )
                )

        dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
        print(
            f"[OK] {os.path.basename(path):35s} | tris={len(self.tris):5d} | "
            f"vol={vol/1000.0:6.2f} cm^3 | size={dx:.1f} x {dy:.1f} x {dz:.1f} mm | WATERTIGHT"
        )

# ---------------------------------------------------------------------------
# 2D Shape Helpers (all returned CCW)
# ---------------------------------------------------------------------------

def circle_poly(cx, cy, r, n=64):
    return [
        (round(cx + r * math.cos(2 * math.pi * i / n), 6),
         round(cy + r * math.sin(2 * math.pi * i / n), 6))
        for i in range(n)
    ]

def rect_poly(x0, y0, x1, y1):
    return [
        (round(x0, 6), round(y0, 6)),
        (round(x1, 6), round(y0, 6)),
        (round(x1, 6), round(y1, 6)),
        (round(x0, 6), round(y1, 6)),
    ]

def hex_poly(cx, cy, flat_to_flat):
    # Vertical flats at x = cx +/- flat_to_flat/2 -> vertices at 30, 90, 150, 210, 270, 330 deg
    R = flat_to_flat / math.sqrt(3.0)
    return [
        (round(cx + R * math.cos(math.radians(30 + 60 * i)), 6),
         round(cy + R * math.sin(math.radians(30 + 60 * i)), 6))
        for i in range(6)
    ]

def stadium_poly(x_left, x_right, cy, r, n_arc=24):
    """Horizontal stadium (rounded rectangle) with semicircle centers at (x_left, cy) and (x_right, cy)."""
    pts = []
    # Right semicircle: -90 deg to +90 deg
    for i in range(n_arc + 1):
        ang = -math.pi / 2 + math.pi * i / n_arc
        pts.append((round(x_right + r * math.cos(ang), 6), round(cy + r * math.sin(ang), 6)))
    # Left semicircle: +90 deg to +270 deg
    for i in range(n_arc + 1):
        ang = math.pi / 2 + math.pi * i / n_arc
        pts.append((round(x_left + r * math.cos(ang), 6), round(cy + r * math.sin(ang), 6)))
    return pts

def disk_with_wings_poly(r_disk, wing_x_center, wing_r, n_disk=72, n_wing=24):
    """
    Exact union of a center circle (r_disk) + left/right horizontal wings
    (y in [-wing_r, +wing_r], semicircle ends at x = +/- wing_x_center).
    """
    assert wing_r < r_disk
    theta = math.asin(wing_r / r_disk)
    pts = []
    # Right wing arc: -90 deg to +90 deg
    for i in range(n_wing + 1):
        ang = -math.pi / 2 + math.pi * i / n_wing
        pts.append((round(wing_x_center + wing_r * math.cos(ang), 6), round(wing_r * math.sin(ang), 6)))
    # Top disk arc: +theta to pi - theta
    n_top = n_disk // 2
    for i in range(n_top + 1):
        ang = theta + (math.pi - 2 * theta) * i / n_top
        pts.append((round(r_disk * math.cos(ang), 6), round(r_disk * math.sin(ang), 6)))
    # Left wing arc: +90 deg to +270 deg
    for i in range(n_wing + 1):
        ang = math.pi / 2 + math.pi * i / n_wing
        pts.append((round(-wing_x_center + wing_r * math.cos(ang), 6), round(wing_r * math.sin(ang), 6)))
    # Bottom disk arc: pi + theta to 2*pi - theta
    for i in range(n_top + 1):
        ang = (math.pi + theta) + (math.pi - 2 * theta) * i / n_top
        pts.append((round(r_disk * math.cos(ang), 6), round(r_disk * math.sin(ang), 6)))
    return pts

def outer_foot_poly(side, x_inner, wing_x_center, wing_r, n_wing=24):
    """
    Foot under one wing end, flush with outer semicircle of wing!
    side = +1 (right) or -1 (left).
    """
    pts = []
    if side == +1:
        for i in range(n_wing + 1):
            ang = -math.pi / 2 + math.pi * i / n_wing
            pts.append((round(wing_x_center + wing_r * math.cos(ang), 6), round(wing_r * math.sin(ang), 6)))
        pts.append((round(x_inner, 6), round(wing_r, 6)))
        pts.append((round(x_inner, 6), round(-wing_r, 6)))
    else:
        for i in range(n_wing + 1):
            ang = math.pi / 2 + math.pi * i / n_wing
            pts.append((round(-wing_x_center + wing_r * math.cos(ang), 6), round(wing_r * math.sin(ang), 6)))
        pts.append((round(-x_inner, 6), round(-wing_r, 6)))
        pts.append((round(-x_inner, 6), round(wing_r, 6)))
    return pts

# ---------------------------------------------------------------------------
# STL 1: bolt_spacer_6mm.stl
# ---------------------------------------------------------------------------
def build_bolt_spacer():
    m = MeshBuilder()
    outer = circle_poly(0, 0, 13.0, 64)
    hole = circle_poly(0, 0, 3.5, 48)
    z0, z1 = 0.0, 6.35
    m.add_horizontal_face(outer, [hole], z0, up=False)
    m.add_horizontal_face(outer, [hole], z1, up=True)
    m.add_wall(outer, z0, z1, is_hole=False)
    m.add_wall(hole, z0, z1, is_hole=True)
    m.verify_and_write_stl(os.path.join(STL_DIR, "bolt_spacer_6mm.stl"))

# ---------------------------------------------------------------------------
# STL 2: gimbal_puck_drill_mount.stl  (Method A - 1 piece, zero supports!)
# ---------------------------------------------------------------------------
def build_drill_puck():
    """
    Stepped pedestal puck for CR-10 V1 Y-carriage + FeiyuTech SCORP-Mini 2:
    - Center pillar (r=20mm, z=0..7.5mm) clears wheel bolts at x=+/-30mm.
    - Left & Right outer feet (x=+/-43..68mm, z=0..12.5mm) have M4 bolt holes at x=+/-55mm.
    - Bridge wings (z=7.5..12.5mm) arch 7.5mm over the wheel bolts cleanly!
    - Center circular gimbal platform (r=38mm / 76mm dia, z=7.5..17.5mm) lifts gimbal above M4 heads.
    - Zero-support sequential-bridge 1/4"-20 hex pocket (flat-to-flat 11.82mm, depth 4.8mm).
      1/4"-20 x 3/4" bolt sticks out exact 6.35mm on top!
    """
    m = MeshBuilder()

    # Center holes (strictly nested with tiny step margin -> 0 T-junctions & 0 supports!)
    h_hex = hex_poly(0, 0, 11.86)                  # z = 0.00 .. 4.80 (flats at x=+/-5.93)
    h_rect = rect_poly(-5.65, -3.50, 5.65, 3.50)   # z = 4.80 .. 5.05 (strictly inside hex)
    h_sq = rect_poly(-3.46, -3.46, 3.46, 3.46)     # z = 5.05 .. 5.30 (strictly inside rect)
    h_rnd = circle_poly(0, 0, 3.40, 48)            # z = 5.30 .. 17.50 (strictly inside sq)

    # Side M4 mounting holes at x = +/-55mm
    m4_L = circle_poly(-55.0, 0.0, 2.25, 32)
    m4_R = circle_poly(+55.0, 0.0, 2.25, 32)

    # Precompute every shared arc ONCE so touching faces share bit-exact vertices!
    theta = math.asin(12.0 / 38.0)
    n_top = 36
    n_arc_side = 12
    n_wing = 24

    arc_wing_R = [
        (round(56.0 + 12.0 * math.cos(-math.pi / 2 + math.pi * i / n_wing), 6),
         round(12.0 * math.sin(-math.pi / 2 + math.pi * i / n_wing), 6))
        for i in range(n_wing + 1)
    ]
    arc_wing_L = [
        (round(-56.0 + 12.0 * math.cos(math.pi / 2 + math.pi * i / n_wing), 6),
         round(12.0 * math.sin(math.pi / 2 + math.pi * i / n_wing), 6))
        for i in range(n_wing + 1)
    ]
    arc_disk_top = [
        (round(38.0 * math.cos(theta + (math.pi - 2 * theta) * i / n_top), 6),
         round(38.0 * math.sin(theta + (math.pi - 2 * theta) * i / n_top), 6))
        for i in range(n_top + 1)
    ]
    arc_disk_bot = [
        (round(38.0 * math.cos((math.pi + theta) + (math.pi - 2 * theta) * i / n_top), 6),
         round(38.0 * math.sin((math.pi + theta) + (math.pi - 2 * theta) * i / n_top), 6))
        for i in range(n_top + 1)
    ]
    arc_disk_R = [
        (round(38.0 * math.cos(-theta + (2 * theta) * i / n_arc_side), 6),
         round(38.0 * math.sin(-theta + (2 * theta) * i / n_arc_side), 6))
        for i in range(n_arc_side + 1)
    ]
    # Ensure exact endpoints match arc_disk_top and arc_disk_bot
    arc_disk_R[0] = arc_disk_bot[-1]
    arc_disk_R[-1] = arc_disk_top[0]

    arc_disk_L = [
        (round(38.0 * math.cos((math.pi - theta) + (2 * theta) * i / n_arc_side), 6),
         round(38.0 * math.sin((math.pi - theta) + (2 * theta) * i / n_arc_side), 6))
        for i in range(n_arc_side + 1)
    ]
    arc_disk_L[0] = arc_disk_top[-1]
    arc_disk_L[-1] = arc_disk_bot[0]

    # Exact outer profiles sharing these exact arc points
    pillar = circle_poly(0, 0, 20.0, 64)
    foot_L = arc_wing_L + [(-43.0, -12.0), (-43.0, 12.0)]
    foot_R = arc_wing_R + [(43.0, 12.0), (43.0, -12.0)]

    # --- Layer 0..4.80 (Center pillar with hex hole) ---
    m.add_horizontal_face(pillar, [h_hex], 0.0, up=False)
    m.add_wall(pillar, 0.0, 4.80, is_hole=False)
    m.add_wall(h_hex, 0.0, 4.80, is_hole=True)

    # --- Step at z = 4.80: h_hex -> h_rect (downward-facing ceiling ring!) ---
    m.add_horizontal_face(h_hex, [h_rect], 4.80, up=False)
    m.add_wall(pillar, 4.80, 5.05, is_hole=False)
    m.add_wall(h_rect, 4.80, 5.05, is_hole=True)

    # --- Step at z = 5.05: h_rect -> h_sq ---
    m.add_horizontal_face(h_rect, [h_sq], 5.05, up=False)
    m.add_wall(pillar, 5.05, 5.30, is_hole=False)
    m.add_wall(h_sq, 5.05, 5.30, is_hole=True)

    # --- Step at z = 5.30: h_sq -> h_rnd ---
    m.add_horizontal_face(h_sq, [h_rnd], 5.30, up=False)
    m.add_wall(pillar, 5.30, 7.50, is_hole=False)
    m.add_wall(h_rnd, 5.30, 7.50, is_hole=True)

    # --- Left & Right outer feet from z = 0.0 to 7.50 ---
    m.add_horizontal_face(foot_L, [m4_L], 0.0, up=False)
    m.add_wall(foot_L, 0.0, 7.50, is_hole=False)
    m.add_wall(m4_L, 0.0, 7.50, is_hole=True)

    m.add_horizontal_face(foot_R, [m4_R], 0.0, up=False)
    m.add_wall(foot_R, 0.0, 7.50, is_hole=False)
    m.add_wall(m4_R, 0.0, 7.50, is_hole=True)

    # --- Merge at z = 7.50: downward-facing bridge ceiling minus pillar ---
    bridge_ceiling_outer = (
        [(43.0, -12.0), (43.0, 12.0)]
        + arc_disk_top
        + [(-43.0, 12.0), (-43.0, -12.0)]
        + arc_disk_bot
    )
    m.add_horizontal_face(bridge_ceiling_outer, [pillar], 7.50, up=False)

    full_wing_with_splits = (
        arc_wing_R
        + [(43.0, 12.0)]
        + arc_disk_top
        + [(-43.0, 12.0)]
        + arc_wing_L
        + [(-43.0, -12.0)]
        + arc_disk_bot
        + [(43.0, -12.0)]
    )

    # --- Layer 7.50 .. 12.50 (Full body with wings + center disk) ---
    m.add_wall(full_wing_with_splits, 7.50, 12.50, is_hole=False)
    m.add_wall(h_rnd, 7.50, 12.50, is_hole=True)
    m.add_wall(m4_L, 7.50, 12.50, is_hole=True)
    m.add_wall(m4_R, 7.50, 12.50, is_hole=True)

    # --- Step at z = 12.50: wings end, center disk continues up to z = 17.50! ---
    right_wing_top = arc_wing_R + [(43.0, 12.0)] + list(reversed(arc_disk_R)) + [(43.0, -12.0)]
    left_wing_top = arc_wing_L + [(-43.0, -12.0)] + list(reversed(arc_disk_L)) + [(-43.0, 12.0)]

    m.add_horizontal_face(right_wing_top, [m4_R], 12.50, up=True)
    m.add_horizontal_face(left_wing_top, [m4_L], 12.50, up=True)

    top_disk_exact = arc_disk_R[:-1] + arc_disk_top[:-1] + arc_disk_L[:-1] + arc_disk_bot[:-1]

    # --- Layer 12.50 .. 17.50 (Top gimbal pad disk) ---
    m.add_wall(top_disk_exact, 12.50, 17.50, is_hole=False)
    m.add_wall(h_rnd, 12.50, 17.50, is_hole=True)
    m.add_horizontal_face(top_disk_exact, [h_rnd], 17.50, up=True)

    m.verify_and_write_stl(os.path.join(STL_DIR, "gimbal_puck_drill_mount.stl"))

# ---------------------------------------------------------------------------
# STL 3: gimbal_puck_nodrill_center.stl (Method B - Center Hub)
# ---------------------------------------------------------------------------
def build_nodrill_center():
    """
    78mm diameter x 17.5mm tall flat disk:
    - Zero-support sequential-bridge 1/4"-20 hex pocket in center.
    - 4x counterbored M4 holes at r=30mm (45, 135, 225, 315 deg).
    """
    m = MeshBuilder()
    outer = circle_poly(0, 0, 39.0, 72)

    h_hex = hex_poly(0, 0, 11.86)
    h_rect = rect_poly(-5.65, -3.50, 5.65, 3.50)
    h_sq = rect_poly(-3.46, -3.46, 3.46, 3.46)
    h_rnd = circle_poly(0, 0, 3.40, 48)

    angles = [45, 135, 225, 315]
    m4_holes = [
        circle_poly(30.0 * math.cos(math.radians(a)), 30.0 * math.sin(math.radians(a)), 2.25, 32)
        for a in angles
    ]
    m4_cbore = [
        circle_poly(30.0 * math.cos(math.radians(a)), 30.0 * math.sin(math.radians(a)), 4.60, 32)
        for a in angles
    ]

    # Bottom face at z = 0
    m.add_horizontal_face(outer, [h_hex] + m4_holes, 0.0, up=False)

    # z = 0.00 -> 4.80
    m.add_wall(outer, 0.0, 4.80, is_hole=False)
    m.add_wall(h_hex, 0.0, 4.80, is_hole=True)
    for h in m4_holes:
        m.add_wall(h, 0.0, 4.80, is_hole=True)

    # Step z = 4.80: hex -> rect
    m.add_horizontal_face(h_hex, [h_rect], 4.80, up=False)
    m.add_wall(outer, 4.80, 5.05, is_hole=False)
    m.add_wall(h_rect, 4.80, 5.05, is_hole=True)
    for h in m4_holes:
        m.add_wall(h, 4.80, 5.05, is_hole=True)

    # Step z = 5.05: rect -> sq
    m.add_horizontal_face(h_rect, [h_sq], 5.05, up=False)
    m.add_wall(outer, 5.05, 5.30, is_hole=False)
    m.add_wall(h_sq, 5.05, 5.30, is_hole=True)
    for h in m4_holes:
        m.add_wall(h, 5.05, 5.30, is_hole=True)

    # Step z = 5.30: sq -> rnd
    m.add_horizontal_face(h_sq, [h_rnd], 5.30, up=False)
    m.add_wall(outer, 5.30, 11.50, is_hole=False)
    m.add_wall(h_rnd, 5.30, 11.50, is_hole=True)
    for h in m4_holes:
        m.add_wall(h, 5.30, 11.50, is_hole=True)

    # Step z = 11.50: M4 through-holes expand to 9.2mm counterbores! (upward-facing ledge)
    for h_in, h_out in zip(m4_holes, m4_cbore):
        m.add_horizontal_face(h_out, [h_in], 11.50, up=True)

    # z = 11.50 -> 17.50
    m.add_wall(outer, 11.50, 17.50, is_hole=False)
    m.add_wall(h_rnd, 11.50, 17.50, is_hole=True)
    for h in m4_cbore:
        m.add_wall(h, 11.50, 17.50, is_hole=True)

    # Top face at z = 17.50
    m.add_horizontal_face(outer, [h_rnd] + m4_cbore, 17.50, up=True)

    m.verify_and_write_stl(os.path.join(STL_DIR, "gimbal_puck_nodrill_center.stl"))

# ---------------------------------------------------------------------------
# STL 4: gimbal_nodrill_arm_print4x.stl (Method B - Print 4 copies!)
# ---------------------------------------------------------------------------
def build_nodrill_arm():
    """
    Printed upside-down (zero supports!). Total length 168mm (fits ANY printer >= 180mm).
    - Full beam: x = 18..186mm (stadium with r=11mm -> centers at x=29 and x=175), z=0..6mm.
    - Outer foot boss: x = 148..186mm, z=6..13mm (lifts beam 7mm above wheel bolts when flipped!).
    - Inner M4 hole at x = 30.0mm, y = 0 (r=2.25mm).
    - Outer M4 adjustment slot spanning x = 158..180mm (slot r=2.3mm -> width 4.6mm).
    """
    m = MeshBuilder()

    # Exact outer beam with split points at x=148.0, y=+/-11.0
    beam_outer = []
    # Right semicircle centered at (175, 0), r=11: -90..+90
    for i in range(25):
        ang = -math.pi / 2 + math.pi * i / 24
        beam_outer.append((round(179.0 + 11.0 * math.cos(ang), 6), round(11.0 * math.sin(ang), 6)))
    beam_outer.append((125.0, 11.0))
    # Left semicircle centered at (29, 0), r=11: +90..+270
    for i in range(25):
        ang = math.pi / 2 + math.pi * i / 24
        beam_outer.append((round(29.0 + 11.0 * math.cos(ang), 6), round(11.0 * math.sin(ang), 6)))
    beam_outer.append((125.0, -11.0))

    # Left flat top at z=6.0 (x = 18..148)
    left_top = []
    left_top.append((125.0, -11.0))
    left_top.append((125.0, 11.0))
    for i in range(25):
        ang = math.pi / 2 + math.pi * i / 24
        left_top.append((round(29.0 + 11.0 * math.cos(ang), 6), round(11.0 * math.sin(ang), 6)))

    # Right boss (x = 148..186)
    foot_boss = []
    for i in range(25):
        ang = -math.pi / 2 + math.pi * i / 24
        foot_boss.append((round(179.0 + 11.0 * math.cos(ang), 6), round(11.0 * math.sin(ang), 6)))
    foot_boss.append((125.0, 11.0))
    foot_boss.append((125.0, -11.0))

    inner_hole = circle_poly(30.0, 0.0, 2.25, 32)
    outer_slot = stadium_poly(137.3, 177.7, 0.0, 2.30, 16)  # total slot x = 135.0..180.0 (covers 195-255mm hole spacing)

    # z = 0..6
    m.add_horizontal_face(beam_outer, [inner_hole, outer_slot], 0.0, up=False)
    m.add_wall(beam_outer, 0.0, 6.0, is_hole=False)
    m.add_wall(inner_hole, 0.0, 6.0, is_hole=True)
    m.add_wall(outer_slot, 0.0, 6.0, is_hole=True)

    # Top of beam portion (left side) at z = 6.0
    m.add_horizontal_face(left_top, [inner_hole], 6.0, up=True)

    # Foot boss rises z = 6..13
    m.add_wall(foot_boss, 6.0, 13.0, is_hole=False)
    m.add_wall(outer_slot, 6.0, 13.0, is_hole=True)
    m.add_horizontal_face(foot_boss, [outer_slot], 13.0, up=True)

    m.verify_and_write_stl(os.path.join(STL_DIR, "gimbal_nodrill_arm_print4x.stl"))

# ---------------------------------------------------------------------------
# STL 5: cable_clip_2040_print2x.stl (Bolt-on M5 T-nut cable retainer clip!)
# ---------------------------------------------------------------------------
def build_cable_clip():
    """
    Simple, sturdy bolt-on cable clip (bolts to any 2040/2020 slot using a spare M5 bolt + T-nut).
    Prints flat on its side (z = 0..12mm), zero supports!
    """
    m = MeshBuilder()
    # C-shaped clip with mounting tab on left (x=0..16) and open hook on right (x=16..34)
    outer = [
        (0.0, 0.0),
        (34.0, 0.0),
        (34.0, 16.0),
        (25.0, 16.0),
        (25.0, 12.5),
        (30.0, 12.5),
        (30.0, 4.0),
        (18.0, 4.0),
        (18.0, 12.5),
        (21.0, 12.5),
        (21.0, 16.0),
        (14.0, 16.0),
        (14.0, 6.0),
        (0.0, 6.0),
    ]
    # Wait: let's put an M5 bolt hole vertically through the mounting tab (flat print = hole in XY?
    # Better: print with the mounting tab flat on Z=0 and the C-hook rising cleanly, OR just
    # put the M5 hole through the 6mm tab in XY? If M5 bolt goes perpendicular to the extrusion,
    # printing flat means the C-hook gap is in XY and the M5 bolt hole goes through the side tab!)
    # Even cleaner: flat L-tab on XY with M5 hole at (7, 7), hook loop extending right with snap gap!
    # Wait: let's trace the 2D shape in XY (all extruded z=0..10mm, zero supports):
    # - Mounting block: x=0..14, y=0..14 (with M5 hole at x=7, y=7, r=2.7mm? Wait: if bolt goes along Z,
    #   then the clip lies flat against the extrusion face, and the cables run parallel to Z through the C-hook!)
    # YES!! That's literally how a P-clip works! Bolt goes through Z into the T-nut on the side of the 2040,
    # and the cables snap into the C-hook right next to the extrusion!
    outer_pclip = [
        (0.0, 0.0),
        (32.0, 0.0),
        (32.0, 14.0),
        (24.5, 14.0),
        (24.5, 10.5),
        (28.5, 10.5),
        (28.5, 3.5),
        (16.5, 3.5),
        (16.5, 10.5),
        (20.0, 10.5),
        (20.0, 14.0),
        (0.0, 14.0),
    ]
    m5_hole = circle_poly(7.0, 7.0, 2.75, 32)
    z0, z1 = 0.0, 10.0
    m.add_horizontal_face(outer_pclip, [m5_hole], z0, up=False)
    m.add_horizontal_face(outer_pclip, [m5_hole], z1, up=True)
    m.add_wall(outer_pclip, z0, z1, is_hole=False)
    m.add_wall(m5_hole, z0, z1, is_hole=True)
    m.verify_and_write_stl(os.path.join(STL_DIR, "cable_clip_2040_print2x.stl"))

# ---------------------------------------------------------------------------
# G-Code Presets (Cinema Soft-Start / Soft-Stop for SCORP-Mini 2 + ZV-E10)
# ---------------------------------------------------------------------------
HEADER = """\
; ============================================================================
; CR-10 V1 + Ender 3 Pro Motorized Camera Slider Preset
; Tuned for FeiyuTech SCORP-Mini 2 + Sony ZV-E10 (Ultra-Smooth Soft-Start)
; TIP: Turn the LCD knob while running to change speed live (FR 100%)!
; ============================================================================
M201 Y50       ; Soft maximum acceleration (50 mm/s^2 - no gimbal wobble!)
M204 P50 T50   ; Apply 50 mm/s^2 acceleration to all moves
M203 Y25       ; Safety speed cap (25 mm/s max)
M205 Y1.0      ; Ultra-low jerk (1 mm/s) for buttery starts & stops
G90            ; Use absolute millimeters
"""

PRESETS = {
    "0_FIRST_TEST_Gentle_100mm.gcode": HEADER + """\
; SAFE FIRST TEST: Homes to switch, slides 100mm slowly, then stops.
; Keep one hand near the power switch on your very first run!
G28 Y          ; Home Y-axis to the limit switch (0mm)
M211 S0        ; Allow travel past Ender 3's 235mm default limit
G4 S1          ; Pause 1 second
G1 Y100 F300   ; Gently slide 100mm (~4 inches) at 5 mm/sec (20 seconds)
G4 S2          ; Pause 2 seconds
G1 Y5 F300     ; Gently return near start
M84            ; Relax motor (silent)
""",

    "1_Slow_Cinematic_Slide.gcode": HEADER + """\
; CINEMATIC ONE-WAY SLIDE: ~58 seconds across 290mm (5 mm/sec)
G28 Y          ; Home to start
M211 S0        ; Unlock full CR-10 travel
G1 Y5 F600     ; Move slightly off switch
G4 S3          ; 3-second countdown before shot starts!
G1 Y295 F300   ; Smooth ~1-minute glide across 290mm (safe CR-10 travel)
M84            ; Turn off motor (silent)
""",

    "2_UltraSlow_TalkingHead_Slide.gcode": HEADER + """\
; SOLO TALKING-HEAD DRIFT: ~2.5 minutes across 290mm (2 mm/sec)
; Pairs amazingly with SCORP-Mini 2 AI Tracking!
G28 Y
M211 S0
G1 Y5 F600
G4 S5          ; 5-second countdown so you can get in front of camera
G1 Y295 F120   ; Ultra-subtle ~2.5-minute drift (2 mm/sec)
M84
""",

    "3_Solo_PingPong_Loop_10min.gcode": HEADER + """\
; HANDS-FREE PING-PONG LOOP (~10 minutes total, slow 3 mm/sec back & forth)
; Set SCORP-Mini 2 AI Tracking ON, start this file, and film freely!
G28 Y
M211 S0
G1 Y5 F600
G4 S5          ; 5-second countdown to get into position
""" + "".join(
        f"; --- Pass {i} ---\nG1 Y295 F180\nG4 S3\nG1 Y5 F180\nG4 S3\n"
        for i in range(1, 4)
    ) + "M84\n",

    "4_Fast_BRoll_Reveal.gcode": HEADER + """\
; FAST B-ROLL REVEAL: ~15 seconds across 290mm (20 mm/sec)
G28 Y
M211 S0
G1 Y5 F600
G4 S3          ; 3-second countdown
G1 Y295 F1200  ; Smooth 15-second reveal glide
M84
""",

    "5_Timelapse_30min_Slide.gcode": HEADER + """\
; STEPPED MOTION TIME-LAPSE: ~29 minutes across 290mm
; Moves 0.5mm, then holds still ~2.9s, repeated 580 times (shoot-move-shoot style).
; Set the ZV-E10 to Interval Shooting at 3 seconds per frame.
; (Continuous ultra-slow G1 moves are avoided: very slow feedrates can be
;  clamped faster by the firmware's minimum step rate.)
G28 Y
M211 S0
G1 Y5 F600
G4 S5          ; 5-second countdown
""" + "".join(
        f"G1 Y{5 + 0.5 * i:.1f} F300\nG4 P2900\n" for i in range(1, 581)
    ) + "M84\n",

    "0B_TRAVEL_CHECK.gcode": HEADER + """\
; TRAVEL CHECK (run with NO camera on it!). Steps out in 50mm increments, pausing 4s each.
; Watch the carriage. Press the LCD knob > Stop Print, or flip the power switch,
; the moment it nears the end of the rail, and note the last SAFE number.
G28 Y
M211 S0
G1 Y50 F300
G4 S4
G1 Y100 F300
G4 S4
G1 Y150 F300
G4 S4
G1 Y200 F300
G4 S4
G1 Y250 F300
G4 S4
G1 Y295 F300
G4 S4
G1 Y5 F600
M84
""",

    "9_Return_Home_Slow.gcode": HEADER + """\
; RETURN TO START: re-homes (position is re-learned, so it is always safe), then parks at Y=5.
G28 Y
M211 S0
G1 Y5 F600
M84
""",
}

if __name__ == "__main__":
    print("=== Building & Verifying STL Meshes ===")
    build_bolt_spacer()
    build_drill_puck()
    build_nodrill_center()
    build_nodrill_arm()

    print("\n=== Writing G-Code Presets ===")
    for name, content in PRESETS.items():
        path = os.path.join(GCODE_DIR, name)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        print(f"[OK] {name}")
