#!/usr/bin/env python3
"""Generate the SHRAVAN Option-B finished leg and forming-tool package."""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from shravan_cad import (  # noqa: E402
    LEG_R, LEG_THICK_HIP, LEG_THICK_TOE, Mesh, c_leg, mesh_check,
    write_faceted_step, write_stl,
)

LEG_WIDTH = 15.0
ARC_DEG = 180.0
TAPER_START_DEG = 120.0
MANDREL_WIDTH = 25.0
MANDREL_RADIAL_WALL = 10.0
COMPOSITE_DENSITY_G_CM3 = 1.80


def thickness_at(t: float) -> float:
    """Laminate thickness for normalized arc position t=0 hip, t=1 toe."""
    if t <= TAPER_START_DEG / ARC_DEG:
        return LEG_THICK_HIP
    u = (t - TAPER_START_DEG / ARC_DEG) / (1 - TAPER_START_DEG / ARC_DEG)
    return LEG_THICK_HIP + u * (LEG_THICK_TOE - LEG_THICK_HIP)


def forming_mandrel(segments: int = 96) -> Mesh:
    """Male tool whose forming face matches the finished leg's inner surface."""
    verts = []
    for i in range(segments + 1):
        t = i / segments
        a = math.pi * t
        forming_r = LEG_R - thickness_at(t)
        backing_r = forming_r - MANDREL_RADIAL_WALL
        for y in (-MANDREL_WIDTH / 2, MANDREL_WIDTH / 2):
            for radius in (backing_r, forming_r):
                verts.append((-radius * math.sin(a), y,
                              -LEG_R + radius * math.cos(a)))
    faces = []
    for i in range(segments):
        a = 4 * i
        b = 4 * (i + 1)
        faces += [
            (a, b + 2, b), (a, a + 2, b + 2),
            (a + 1, b + 1, b + 3), (a + 1, b + 3, a + 3),
            (a, b, b + 1), (a, b + 1, a + 1),
            (a + 2, b + 3, b + 2), (a + 2, a + 3, b + 3),
        ]
    faces += [(0, 1, 3), (0, 3, 2)]
    q = 4 * segments
    faces += [(q, q + 3, q + 1), (q, q + 2, q + 3)]
    return Mesh("leg_forming_mandrel_R50_W25", "tool", verts, faces)


def mesh_volume_mm3(mesh: Mesh) -> float:
    volume = 0.0
    for ia, ib, ic in mesh.faces:
        a, b, c = mesh.vertices[ia], mesh.vertices[ib], mesh.vertices[ic]
        cross = (b[1] * c[2] - b[2] * c[1],
                 b[2] * c[0] - b[0] * c[2],
                 b[0] * c[1] - b[1] * c[0])
        volume += a[0] * cross[0] + a[1] * cross[1] + a[2] * cross[2]
    return abs(volume) / 6.0


def write_profile_dxf(path: Path, samples: int = 180) -> None:
    outer = []
    inner = []
    for i in range(samples + 1):
        t = i / samples
        a = math.pi * t
        outer.append((-LEG_R * math.sin(a), -LEG_R + LEG_R * math.cos(a)))
        r = LEG_R - thickness_at(t)
        inner.append((-r * math.sin(a), -LEG_R + r * math.cos(a)))
    points = outer + list(reversed(inner))
    lines = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4",
             "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES",
             "0", "LWPOLYLINE", "8", "LEG_PROFILE", "90", str(len(points)),
             "70", "1"]
    for x, z in points:
        lines += ["10", f"{x:.6f}", "20", f"{z:.6f}"]
    lines += ["0", "LINE", "8", "CENTERLINE", "10", "0", "20", "0",
              "11", "0", "21", "-100", "0", "ENDSEC", "0", "EOF"]
    path.write_text("\n".join(lines) + "\n")


def render_drawings(leg: Mesh, mandrel: Mesh) -> None:
    os.environ.setdefault("MPLCONFIGDIR", str(HERE / ".mpl-cache"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    fig, ax = plt.subplots(figsize=(11, 8.5), dpi=180)
    ts = [i / 240 for i in range(241)]
    outer = [(-LEG_R * math.sin(math.pi*t), -LEG_R + LEG_R*math.cos(math.pi*t)) for t in ts]
    inner = []
    for t in ts:
        r = LEG_R - thickness_at(t)
        inner.append((-r*math.sin(math.pi*t), -LEG_R + r*math.cos(math.pi*t)))
    ax.plot(*zip(*outer), color="#101820", lw=3, label="R50 rolling surface")
    ax.plot(*zip(*inner), color="#d97706", lw=2, label="inner laminate surface")
    ax.fill([p[0] for p in outer + list(reversed(inner))],
            [p[1] for p in outer + list(reversed(inner))],
            color="#4b5563", alpha=.28)
    ax.annotate("HIP / CLAMP DATUM", (0, 0), xytext=(12, 8),
                arrowprops={"arrowstyle":"->"}, fontsize=10)
    ax.annotate("TOE", (0, -100), xytext=(12, -96),
                arrowprops={"arrowstyle":"->"}, fontsize=10)
    ax.annotate("3.30 mm constant through 120°", (-45, -28), xytext=(-105, -15),
                arrowprops={"arrowstyle":"->"}, fontsize=10)
    ax.annotate("linear taper 3.30 → 1.65 mm\nover final 60°", (-43, -75),
                xytext=(-112, -92), arrowprops={"arrowstyle":"->"}, fontsize=10)
    ax.annotate("100.0 mm chord", xy=(5, -100), xytext=(5, 0),
                arrowprops={"arrowstyle":"<->"}, va="center", fontsize=10)
    ax.text(-112, -112,
            "Width: 15.0 mm   Outer arc: 157.08 mm   Same part for all six legs\n"
            "Tread zone: final 60° / 52.36 mm of outer arc near toe",
            fontsize=10, bbox={"facecolor":"white", "edgecolor":"#9ca3af"})
    ax.set_aspect("equal"); ax.set_xlim(-125, 30); ax.set_ylim(-125, 20)
    ax.set_title("SHRAVAN OPTION B — FINISHED C-LEG FABRICATION DRAWING", weight="bold")
    ax.set_xlabel("x, rearward from hip (mm)"); ax.set_ylabel("z from hip (mm)")
    ax.grid(True, alpha=.25); ax.legend(loc="upper left")
    fig.tight_layout(); fig.savefig(HERE / "leg_fabrication_drawing.png")
    plt.close(fig)

    fig = plt.figure(figsize=(12, 6), dpi=180)
    for index, (mesh, title, color) in enumerate(((leg, "Finished laminate", "#1f2937"),
                                                   (mandrel, "Male forming mandrel", "#d97706")), 1):
        ax = fig.add_subplot(1, 2, index, projection="3d")
        polys = [[mesh.vertices[i] for i in face] for face in mesh.faces]
        ax.add_collection3d(Poly3DCollection(polys, facecolor=color,
                                             edgecolor="#111827", linewidth=.08, alpha=.94))
        lo, hi = mesh.bbox()
        ax.set_xlim(lo[0]-5, hi[0]+5); ax.set_ylim(lo[1]-5, hi[1]+5); ax.set_zlim(lo[2]-5, hi[2]+5)
        ax.set_box_aspect((max(1, hi[0]-lo[0]), max(1, hi[1]-lo[1]), max(1, hi[2]-lo[2])))
        ax.view_init(25, -55); ax.set_axis_off(); ax.set_title(title)
    fig.suptitle("SHRAVAN R50 LEG AND FORMING TOOL", weight="bold")
    fig.tight_layout(); fig.savefig(HERE / "leg_and_mandrel_isometric.png")
    plt.close(fig)


def main() -> int:
    HERE.mkdir(exist_ok=True)
    leg = c_leg("leg_finished_R50_W15", LEG_WIDTH, 0, (0, 0, 0), -1)
    mandrel = forming_mandrel()
    write_stl(HERE / "leg_finished_R50_W15.stl", [leg])
    write_stl(HERE / "leg_forming_mandrel_R50_W25.stl", [mandrel])
    write_faceted_step(HERE / "leg_finished_R50_W15.step", [leg])
    write_faceted_step(HERE / "leg_forming_mandrel_R50_W25.step", [mandrel])
    write_profile_dxf(HERE / "leg_profile_R50.dxf")
    render_drawings(leg, mandrel)
    leg_volume = mesh_volume_mm3(leg)
    results = {
        "locked_geometry": {
            "outer_radius_mm": LEG_R,
            "arc_angle_deg": ARC_DEG,
            "chord_mm": 2 * LEG_R,
            "outer_arc_length_mm": round(math.pi * LEG_R, 3),
            "width_mm": LEG_WIDTH,
            "hip_thickness_mm": LEG_THICK_HIP,
            "toe_thickness_mm": LEG_THICK_TOE,
            "taper_start_deg": TAPER_START_DEG,
        },
        "leg_mesh": mesh_check(leg),
        "mandrel_mesh": mesh_check(mandrel),
        "leg_volume_mm3": round(leg_volume, 1),
        "estimated_bare_laminate_mass_g": round(leg_volume / 1000 * COMPOSITE_DENSITY_G_CM3, 1),
        "mandrel_width_mm": MANDREL_WIDTH,
        "note": "Mounting holes remain deliberately undefined until the real coupling and clamp are measured.",
    }
    (HERE / "leg_checks.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

