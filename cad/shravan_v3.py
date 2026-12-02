#!/usr/bin/env python3
"""Dependency-free parametric concept CAD for SHRAVAN v3.

Outputs STL/OBJ geometry, an SVG preview and a machine-readable design report.
Units are millimetres.  The model is deliberately dependency-free so it can be
regenerated on any lab computer with Python 3.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
PARTS = OUT / "parts"


@dataclass
class Mesh:
    name: str
    material: str
    vertices: list[tuple[float, float, float]] = field(default_factory=list)
    faces: list[tuple[int, int, int]] = field(default_factory=list)

    def add(self, other: "Mesh") -> None:
        n = len(self.vertices)
        self.vertices.extend(other.vertices)
        self.faces.extend((a + n, b + n, c + n) for a, b, c in other.faces)

    def moved(self, dx=0.0, dy=0.0, dz=0.0, name=None) -> "Mesh":
        return Mesh(name or self.name, self.material,
                    [(x + dx, y + dy, z + dz) for x, y, z in self.vertices],
                    list(self.faces))

    def bbox(self):
        xs, ys, zs = zip(*self.vertices)
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def box(name, material, center, size, bevel=0.0):
    """Box; bevel is represented by clipped corners in plan for impact safety."""
    cx, cy, cz = center
    sx, sy, sz = (v / 2 for v in size)
    b = min(bevel, sx * .45, sy * .45)
    ring = [(-sx + b, -sy), (sx - b, -sy), (sx, -sy + b),
            (sx, sy - b), (sx - b, sy), (-sx + b, sy),
            (-sx, sy - b), (-sx, -sy + b)]
    v = [(cx + x, cy + y, cz - sz) for x, y in ring]
    v += [(cx + x, cy + y, cz + sz) for x, y in ring]
    f = []
    for i in range(1, 7):
        f.append((0, i + 1, i))
        f.append((8, 8 + i, 8 + i + 1))
    for i in range(8):
        j = (i + 1) % 8
        f += [(i, j, 8 + j), (i, 8 + j, 8 + i)]
    return Mesh(name, material, v, f)


def cylinder(name, material, p0, p1, radius, segments=24):
    ax, ay, az = (p1[i] - p0[i] for i in range(3))
    length = math.sqrt(ax * ax + ay * ay + az * az)
    w = (ax / length, ay / length, az / length)
    ref = (0, 0, 1) if abs(w[2]) < .9 else (0, 1, 0)
    ux = w[1] * ref[2] - w[2] * ref[1]
    uy = w[2] * ref[0] - w[0] * ref[2]
    uz = w[0] * ref[1] - w[1] * ref[0]
    un = math.sqrt(ux * ux + uy * uy + uz * uz)
    u = (ux / un, uy / un, uz / un)
    vv = (w[1] * u[2] - w[2] * u[1], w[2] * u[0] - w[0] * u[2],
          w[0] * u[1] - w[1] * u[0])
    verts = []
    for p in (p0, p1):
        for i in range(segments):
            t = 2 * math.pi * i / segments
            q = tuple(p[k] + radius * (math.cos(t) * u[k] + math.sin(t) * vv[k])
                      for k in range(3))
            verts.append(q)
    verts += [p0, p1]
    faces = []
    for i in range(segments):
        j = (i + 1) % segments
        faces += [(i, j, segments + j), (i, segments + j, segments + i),
                  (2 * segments, j, i),
                  (2 * segments + 1, segments + i, segments + j)]
    return Mesh(name, material, verts, faces)


def lathe(name, material, profile, segments=36):
    """Solid of revolution around Z. profile is [(radius,z), ...]."""
    verts = []
    rows = []
    for r, z in profile:
        if abs(r) < 1e-9:
            rows.append([len(verts)])
            verts.append((0, 0, z))
        else:
            row = []
            for i in range(segments):
                t = 2 * math.pi * i / segments
                row.append(len(verts))
                verts.append((r * math.cos(t), r * math.sin(t), z))
            rows.append(row)
    faces = []
    for j in range(len(rows) - 1):
        arow, brow = rows[j], rows[j + 1]
        if len(arow) == 1:
            for i in range(segments):
                faces.append((arow[0], brow[(i + 1) % segments], brow[i]))
        elif len(brow) == 1:
            for i in range(segments):
                faces.append((arow[i], arow[(i + 1) % segments], brow[0]))
        else:
            for i in range(segments):
                k = (i + 1) % segments
                faces += [(arow[i], arow[k], brow[k]), (arow[i], brow[k], brow[i])]
    return Mesh(name, material, verts, faces)


def leg(name="leg_R65"):
    """Semicircular graded C-leg master, hip at (0,0,130), toe at (0,0,0)."""
    seg = 40
    width = 20.0
    verts = []
    # Radial laminate thickness peaks at mid arc, matching the design schedule.
    for i in range(seg + 1):
        t = math.pi / 2 + math.pi * i / seg
        thick = 1.6 + 1.2 * math.sin(math.pi * i / seg) ** 2
        for y in (-width / 2, width / 2):
            for rr in (65 - thick / 2, 65 + thick / 2):
                verts.append((rr * math.cos(t), y, 65 + rr * math.sin(t)))
    faces = []
    for i in range(seg):
        a, b = 4 * i, 4 * (i + 1)
        # inner, outer and the two side skins
        faces += [(a, b, b + 2), (a, b + 2, a + 2),
                  (a + 1, a + 3, b + 3), (a + 1, b + 3, b + 1),
                  (a, a + 1, b + 1), (a, b + 1, b),
                  (a + 2, b + 2, b + 3), (a + 2, b + 3, a + 3)]
    faces += [(0, 2, 3), (0, 3, 1)]
    q = 4 * seg
    faces += [(q, q + 1, q + 3), (q, q + 3, q + 2)]
    m = Mesh(name, "composite", verts, faces)
    m.add(box(name + "_hip_clamp", "composite", (0, 0, 126), (18, 20, 12), 2))
    # Replaceable high-friction toe shoe.
    m.add(box(name + "_toe", "tpu", (0, 0, 3), (25, 24, 7), 3))
    return m


def pod(name="daruma_pod"):
    # R35 hemisphere-like belly; flattened 44 mm base resists rolling on slopes.
    profile = [(0, 0), (22, 0), (30, 3), (34, 10), (35, 18),
               (34, 30), (32, 43), (28, 57), (20, 68), (0, 74)]
    p = lathe(name, "pod", profile, 40)
    p.add(cylinder(name + "_fluoro_band", "fluoro", (-35, 0, 27), (35, 0, 27), 2.0, 20))
    return p


def chute(deployed=False):
    m = Mesh("deploy_chute" if deployed else "stowed_chute", "tpu")
    if deployed:
        # Two soft rails guide the pod base-first outside the R65 leg sweep.
        for x in (-14, 14):
            m.add(cylinder("chute_rail", "tpu", (x, 69, 143), (x, 160, 42), 4, 16))
        m.add(cylinder("chute_crossbar", "tpu", (-14, 156, 44), (14, 156, 44), 4, 16))
        m.add(box("chute_flap", "tpu", (0, 163, 39), (42, 18, 6), 5))
    else:
        for x in (-8, 8):
            m.add(cylinder("folded_rail", "tpu", (x, 72, 145), (x, 72, 68), 3.5, 16))
        m.add(box("retaining_flap", "tpu", (0, 74, 64), (36, 8, 8), 3))
    return m


def build(deployed=False):
    pieces = []
    # Lower stressed tray, replaceable bumper and upper equipment deck.
    pieces += [box("lower_tray", "frame", (0, 0, 119), (240, 146, 18), 12),
               box("electronics_deck", "frame", (5, 0, 177), (220, 132, 8), 10),
               box("top_lid", "shell", (0, 0, 231), (230, 142, 12), 14),
               box("front_bumper", "tpu", (122, 0, 123), (10, 138, 34), 5)]
    # Six side ribs keep motor reaction loads out of the printed skin.
    for x in (-100, 0, 100):
        pieces.append(box(f"crossmember_{x}", "aluminium", (x, 0, 132), (14, 148, 20), 2))
    # Low central battery and protected compute stack.
    pieces += [box("battery_3S", "battery", (15, 0, 139), (110, 38, 28), 5),
               box("motor_driver_bank", "electronics", (-48, -38, 160), (96, 28, 20), 2),
               box("pi5", "electronics", (42, 32, 194), (92, 62, 18), 3),
               box("gait_controller", "electronics", (-58, 32, 193), (60, 34, 14), 3)]
    # Magazine: longitudinal cassette; separators isolate each pod and stop rattle.
    for x in (-72, 0, 72):
        pieces.append(pod(f"pod_{x}").moved(x, 0, 146))
        pieces.append(box(f"pod_cradle_{x}", "tpu", (x, 0, 147), (4, 76, 76), 2))
    pieces.append(box("magazine_spine", "aluminium", (0, -43, 181), (226, 8, 76), 2))
    pieces.append(box("escapement", "servo", (-103, 47, 154), (28, 24, 32), 4))

    # Head is wedge-like in packaging: protected, forward and above the bumper.
    pieces += [box("sensor_head", "shell", (91, 0, 211), (50, 112, 34), 8),
               box("camera", "sensor", (117, -25, 214), (6, 28, 18), 2),
               box("thermal", "sensor", (117, 6, 214), (6, 24, 20), 2),
               box("tof_8x8", "sensor", (117, 35, 205), (6, 24, 18), 2)]

    # Motors, bearings and static parked legs. Front/rear C bulges face inward.
    for side in (-1, 1):
        y_leg = side * 87
        for x in (-100, 0, 100):
            pieces.append(cylinder(f"motor_{side}_{x}", "motor",
                                   (x, side * 68, 130), (x, side * 84, 130), 18, 24))
            lg = leg(f"leg_{side}_{x}")
            # The front and rear arcs bulge toward the body centre while parked.
            # This is the scrutineering pose used by the approved 265 mm envelope.
            sign = -1 if x < 0 else 1
            # Mirror the arc in X when required, then translate to the hip.
            if sign < 0:
                lg.vertices = [(-vx, vy, vz) for vx, vy, vz in lg.vertices]
                lg.faces = [(a, c, b) for a, b, c in lg.faces]
            pieces.append(lg.moved(x, y_leg, 0))
    ch = chute(deployed).moved(-70, 0, 0)
    pieces.append(ch)
    return pieces


COLORS = {
    "frame": (0.15, 0.20, 0.24), "shell": (0.82, 0.86, 0.88),
    "aluminium": (0.45, 0.50, 0.54), "composite": (0.12, 0.15, 0.16),
    "tpu": (0.95, 0.42, 0.08), "pod": (0.10, 0.52, 0.85),
    "fluoro": (0.75, 0.95, 0.08), "battery": (0.18, 0.55, 0.24),
    "electronics": (0.05, 0.40, 0.22), "servo": (0.25, 0.25, 0.30),
    "sensor": (0.08, 0.10, 0.12), "motor": (0.48, 0.50, 0.52),
}


def write_stl(path, meshes):
    with path.open("w") as f:
        f.write("solid shravan\n")
        for m in meshes:
            for a, b, c in m.faces:
                p, q, r = m.vertices[a], m.vertices[b], m.vertices[c]
                ux, uy, uz = (q[i] - p[i] for i in range(3))
                vx, vy, vz = (r[i] - p[i] for i in range(3))
                nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
                nn = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
                f.write(f" facet normal {nx/nn:.6g} {ny/nn:.6g} {nz/nn:.6g}\n  outer loop\n")
                for s in (p, q, r):
                    f.write(f"   vertex {s[0]:.6g} {s[1]:.6g} {s[2]:.6g}\n")
                f.write("  endloop\n endfacet\n")
        f.write("endsolid shravan\n")


def write_obj(path, meshes):
    mtl = path.with_suffix(".mtl")
    with mtl.open("w") as f:
        for name, rgb in COLORS.items():
            f.write(f"newmtl {name}\nKd {rgb[0]} {rgb[1]} {rgb[2]}\nKs 0.15 0.15 0.15\nNs 30\n\n")
    with path.open("w") as f:
        f.write(f"mtllib {mtl.name}\n")
        base = 1
        for m in meshes:
            f.write(f"o {m.name}\nusemtl {m.material}\n")
            for x, y, z in m.vertices:
                f.write(f"v {x:.5f} {y:.5f} {z:.5f}\n")
            for a, b, c in m.faces:
                f.write(f"f {a+base} {b+base} {c+base}\n")
            base += len(m.vertices)


def write_preview(path, meshes):
    tris = []
    for m in meshes:
        color = COLORS.get(m.material, (.5, .5, .5))
        fill = "#%02x%02x%02x" % tuple(round(c * 255) for c in color)
        for face in m.faces:
            pts = [m.vertices[i] for i in face]
            depth = sum(x - y + .65 * z for x, y, z in pts) / 3
            proj = [(0.86 * (x + y), 0.34 * (x - y) - z) for x, y, z in pts]
            tris.append((depth, proj, fill))
    xs = [x for _, ps, _ in tris for x, _ in ps]
    ys = [y for _, ps, _ in tris for _, y in ps]
    scale = min(1040 / (max(xs) - min(xs)), 720 / (max(ys) - min(ys)))
    ox, oy = 600 - scale * (min(xs) + max(xs)) / 2, 410 - scale * (min(ys) + max(ys)) / 2
    with path.open("w") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="820" viewBox="0 0 1200 820">')
        f.write('<rect width="1200" height="820" fill="#f5f7fa"/><text x="55" y="62" font-family="Arial" font-size="32" font-weight="700" fill="#17202a">SHRAVAN v3 - stowed competition envelope</text>')
        for _, ps, fill in sorted(tris):
            points = " ".join(f"{ox+scale*x:.1f},{oy+scale*y:.1f}" for x, y in ps)
            f.write(f'<polygon points="{points}" fill="{fill}" stroke="#202830" stroke-width="0.35"/>')
        f.write('<text x="55" y="785" font-family="Arial" font-size="20" fill="#334">240 mm body | R65 compliant legs | 3 x 70 mm self-righting pods | deploy-only outboard chute</text></svg>')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    PARTS.mkdir(parents=True, exist_ok=True)
    stowed, deployed = build(False), build(True)
    write_obj(OUT / "shravan_v3_stowed.obj", stowed)
    write_obj(OUT / "shravan_v3_deployed.obj", deployed)
    write_stl(OUT / "shravan_v3_stowed.stl", stowed)
    write_stl(OUT / "shravan_v3_deployed.stl", deployed)
    write_preview(OUT / "shravan_v3_preview.svg", stowed)

    masters = {"leg_R65_master.stl": [leg()], "daruma_pod_master.stl": [pod()],
               "chute_deployed_master.stl": [chute(True)],
               "chute_stowed_master.stl": [chute(False)]}
    for filename, meshes in masters.items():
        write_stl(PARTS / filename, meshes)

    def mesh_check(meshes):
        open_edges = degenerate = 0
        for mesh in meshes:
            edges = {}
            for a, b, c in mesh.faces:
                p, q, r = mesh.vertices[a], mesh.vertices[b], mesh.vertices[c]
                cross = ((q[1]-p[1])*(r[2]-p[2])-(q[2]-p[2])*(r[1]-p[1]),
                         (q[2]-p[2])*(r[0]-p[0])-(q[0]-p[0])*(r[2]-p[2]),
                         (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]))
                if sum(v*v for v in cross) < 1e-12:
                    degenerate += 1
                for e in ((a,b), (b,c), (c,a)):
                    e = tuple(sorted(e)); edges[e] = edges.get(e, 0) + 1
            open_edges += sum(1 for count in edges.values() if count != 2)
        return {"closed_2_manifold": open_edges == 0, "nonmanifold_edges": open_edges,
                "degenerate_triangles": degenerate}

    lo, hi = Mesh("all", "frame") , None
    for m in stowed:
        lo.add(m)
    bb0, bb1 = lo.bbox()
    dims = [round(bb1[i] - bb0[i], 2) for i in range(3)]
    dlo = Mesh("all", "frame")
    for m in deployed:
        dlo.add(m)
    db0, db1 = dlo.bbox()
    report = {
        "units": "mm", "revision": "SHRAVAN v3 concept CAD",
        "static_bbox_xyz": [list(map(lambda x: round(x, 2), bb0)), list(map(lambda x: round(x, 2), bb1))],
        "static_dimensions_xyz": dims,
        "deployed_dimensions_xyz": [round(db1[i] - db0[i], 2) for i in range(3)],
        "static_300mm_cube_pass": all(d <= 300 for d in dims),
        "body_xyz": [240, 150, 130], "leg_radius": 65, "hip_pitch": 100,
        "leg_plane_offset": 87, "pod_nominal_diameter": 70,
        "pod_count": 3, "chute_exit_centerline_offset": 160,
        "model_triangles_stowed": sum(len(m.faces) for m in stowed),
        "master_mesh_checks": {name: mesh_check(meshes) for name, meshes in masters.items()},
        "engineering_status": "concept/detail layout; physical gates required before manufacture"
    }
    (OUT / "design_checks.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
