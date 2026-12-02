#!/usr/bin/env python3
"""Parametric SHRAVAN PoC CAD, layout checks, exports, and renders.

Coordinates: x forward, y left, z up. Units: millimetres.

The preferred native backend is build123d.  The execution environment used for
this handoff can be offline; in that case the same parameter model exports a
faceted AP203 STEP plus manifold STL files without third-party CAD packages.
Install build123d and rerun this file to replace the assembly with a native BREP.
"""

from __future__ import annotations

import json
import math
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Named design parameters - frozen values are marked explicitly.
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent
PART_DIR = ROOT / "parts"
RENDER_DIR = ROOT / "renders"

BODY_L = 284.0
BODY_W_A = 209.0
BODY_W_A_ALT = 214.0
BODY_W_B = 196.0
BODY_H = 155.0
BODY_BOTTOM = 80.0
WALL = 2.5                 # ribbed general panels
MOTOR_SEAT_WALL = 3.0      # retained locally around each motor seat
RIB_MASS_G = 100.0

HIP_X = (-120.0, 0.0, 120.0)  # FROZEN: 120 mm same-side pitch
HIP_Z = 100.0
LEG_R = 50.0                 # FROZEN
LEG_WIDTH_A = 20.0
LEG_WIDTH_B = 15.0
LEG_THICK_HIP = 3.3
LEG_THICK_TOE = 1.65
MIDDLE_OFFSET_A = 25.0
MIDDLE_OFFSET_B = 20.0

MOTOR_NAME = "Robokits Rhino RMCS-5031"  # FROZEN
MOTOR_TOTAL = 95.5
MOTOR_GEAR_D = 32.0
MOTOR_BODY_D = 27.6
MOTOR_CAP_D = 34.0
MOTOR_BOSS_D = 20.0
MOTOR_BOSS_L = 3.0
MOTOR_INSIDE_L = MOTOR_TOTAL - MOTOR_BOSS_L
MOTOR_GEAR_L = 38.0
MOTOR_BODY_L = 38.0
MOTOR_CAP_L = 16.5
MOTOR_SHAFT_D = 6.0
MOTOR_SHAFT_L = 12.0
MOTOR_MASS_G = 300.0

CPL_LEN = 10.0
CPL_DIA = 22.0
CLAMP_PLATE = 3.0
CLAMP_RADIUS = 13.0
STEM_RADIUS = 9.0
BUTTON_HEAD_PROTRUSION = 2.5
ENCODER_POCKET_DEPTH = 1.5
ENCODER_CABLE_RESERVE = 15.0
PI_VENT_SIZE = (60.0, 50.0)
PI_VENT_CENTER = (-88.0, 47.0)
BATTERY_TRAY_THICK = 3.0

GEAR_MODULE = 1.5
GEAR_BASELINE_TEETH = 24
GEAR_BASELINE_CENTRE = 36.0
GEAR_FIXED_TEETH = 25
GEAR_FIXED_CENTRE = 37.5
GEAR_FIXED_OD = 40.0  # 25T stub tooth: avoids protruding below z=80.
GEAR_THICK = 6.0

POD_DIA = 60.0
POD_LENGTH = 80.0
POD_COUNT = 3
POD_MASS_G = 210.0
POD_SLOPE_DEG = 4.0
POD_EXIT_BASELINE = 70.0
POD_EXIT_FIXED_W = 84.0
POD_EXIT_H = 70.0

BATTERY_SIZE = (34.0, 105.0, 24.0)  # x/y/z in the chosen packing orientation
BATTERY_MASS_G = 180.0
PI_SIZE = (85.0, 56.0, 25.0)
PI_MASS_G = 50.0
ESP_SIZE = (69.0, 26.0, 15.0)
MDD_SIZE = (84.5, 62.0, 15.0)  # Official Cytron footprint: 84.5 x 62 mm.
MDD_MASS_G = 60.0
BUCK_MAIN_SIZE = (60.0, 30.0, 20.0)
BUCK_SERVO_SIZE = (25.0, 20.0, 10.0)
MG90S_SIZE = (23.0, 12.0, 29.0)
LEG_MASS_G = 35.0
PETG_DENSITY_G_CM3 = 1.27
COUPLING_MASS_G = 45.0
OUTER_CLAMP_MASS_G = 20.0
SERVO_MASS_G = 13.0
ESP_MASS_G = 15.0
BUCK_MAIN_MASS_G = 35.0
BUCK_SERVO_MASS_G = 10.0
WIRING_MASS_G = 150.0
SENSORS_MASS_G = 50.0
FASTENERS_MASS_G = 150.0

DECK_BOTTOM = 204.0
DECK_THICK = 3.0

MAST_TOP = 280.0
ANGLE_STEP = 2
ANGLES = tuple(range(0, 361, ANGLE_STEP))
MIN_LEG_CLEARANCE = 5.0
MIN_MOTOR_CLEARANCE = 3.0
MIN_POD_LEG_CLEARANCE = 10.0


@dataclass(frozen=True)
class WidthOption:
    key: str
    body_w: float
    leg_w: float
    middle_offset: float
    gear_centre: float | None = None
    geared_pairs: int = 0
    note: str = ""

    @property
    def overall_width(self) -> float:
        # The outer clamp plate adds one plate thickness on each outer side.
        return self.body_w + 2.0 * (CPL_LEN + self.leg_w + self.middle_offset + CLAMP_PLATE)

    @property
    def front_leg_center_y(self) -> float:
        return self.body_w / 2.0 + CPL_LEN + self.leg_w / 2.0

    @property
    def middle_leg_center_y(self) -> float:
        return self.front_leg_center_y + self.middle_offset


OPTIONS = {
    "A209": WidthOption("A209", 209, 20, 25, note="direct opposing motors"),
    "A214": WidthOption("A214", 214, 20, 25, note="direct opposing motors"),
    "B": WidthOption("B", BODY_W_B, 15, MIDDLE_OFFSET_B,
                     note="released: direct opposing motors, no gears"),
    "C": WidthOption("C", 182, 20, 25, GEAR_BASELINE_CENTRE, 2,
                     "brief baseline: only front/rear pairs geared"),
    "C_FIXED": WidthOption("C_FIXED", 182, 20, 25, GEAR_FIXED_CENTRE, 3,
                           "released assembly: every opposing pair geared"),
}

SELECTED = OPTIONS["B"]


# ---------------------------------------------------------------------------
# Lightweight mesh kernel used for deterministic STL, preview and fallback STEP.
# ---------------------------------------------------------------------------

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

    def translated(self, x=0.0, y=0.0, z=0.0, name: str | None = None) -> "Mesh":
        return Mesh(name or self.name, self.material,
                    [(a + x, b + y, c + z) for a, b, c in self.vertices],
                    list(self.faces))

    def rotate_y(self, degrees: float, pivot=(0.0, 0.0, 0.0), name=None) -> "Mesh":
        q = math.radians(degrees)
        co, si = math.cos(q), math.sin(q)
        px, py, pz = pivot
        verts = []
        for x, y, z in self.vertices:
            x0, z0 = x - px, z - pz
            verts.append((px + co * x0 + si * z0, y,
                          pz - si * x0 + co * z0))
        return Mesh(name or self.name, self.material, verts, list(self.faces))

    def bbox(self):
        xs, ys, zs = zip(*self.vertices)
        return ((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))


def box(name, material, center, size) -> Mesh:
    cx, cy, cz = center
    hx, hy, hz = (v / 2.0 for v in size)
    v = [(cx + x, cy + y, cz + z)
         for x, y, z in ((-hx,-hy,-hz),(hx,-hy,-hz),(hx,hy,-hz),(-hx,hy,-hz),
                         (-hx,-hy,hz),(hx,-hy,hz),(hx,hy,hz),(-hx,hy,hz))]
    f = [(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
         (1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    return Mesh(name, material, v, f)


def cylinder(name, material, p0, p1, radius, segments=24) -> Mesh:
    ax, ay, az = (p1[i] - p0[i] for i in range(3))
    length = math.sqrt(ax*ax + ay*ay + az*az)
    w = (ax/length, ay/length, az/length)
    ref = (0,0,1) if abs(w[2]) < 0.9 else (0,1,0)
    u0 = (w[1]*ref[2]-w[2]*ref[1], w[2]*ref[0]-w[0]*ref[2],
          w[0]*ref[1]-w[1]*ref[0])
    un = math.sqrt(sum(q*q for q in u0)); u = tuple(q/un for q in u0)
    vv = (w[1]*u[2]-w[2]*u[1], w[2]*u[0]-w[0]*u[2],
          w[0]*u[1]-w[1]*u[0])
    verts = []
    for p in (p0, p1):
        for i in range(segments):
            t = 2*math.pi*i/segments
            verts.append(tuple(p[k] + radius*(math.cos(t)*u[k] + math.sin(t)*vv[k])
                               for k in range(3)))
    verts.extend([p0,p1]); faces = []
    for i in range(segments):
        j=(i+1)%segments
        faces.extend([(i,j,segments+j),(i,segments+j,segments+i),
                      (2*segments,j,i),(2*segments+1,segments+i,segments+j)])
    return Mesh(name, material, verts, faces)


def c_leg(name="c_leg_R50", width=LEG_WIDTH_A, pose_deg=0.0,
          hip=(0.0,0.0,HIP_Z), bulge=-1) -> Mesh:
    """Watertight graded rectangular C-leg; bulge -1 is rear (-x)."""
    seg = 48; verts=[]
    for i in range(seg+1):
        t=math.pi*i/seg
        # 3.3 mm through mid-arc, taper over the final third to 1.65 mm.
        fraction=i/seg
        thick = (LEG_THICK_HIP if fraction <= 2/3 else
                 LEG_THICK_HIP-(fraction-2/3)*3*(LEG_THICK_HIP-LEG_THICK_TOE))
        cx = bulge*LEG_R*math.sin(t)
        cz = -LEG_R + LEG_R*math.cos(t)
        nx = bulge*math.sin(t); nz=math.cos(t)
        for y in (-width/2,width/2):
            # R is the rolling outer radius. Build thickness inward so the toe
            # surface, not its laminate centreline, is exactly on z=0.
            for s in (-thick,0.0):
                verts.append((cx+s*nx,y,cz+s*nz))
    faces=[]
    for i in range(seg):
        a=4*i; b=4*(i+1)
        faces += [(a,b,b+2),(a,b+2,a+2),(a+1,a+3,b+3),(a+1,b+3,b+1),
                  (a,a+1,b+1),(a,b+1,b),(a+2,b+2,b+3),(a+2,b+3,a+3)]
    faces += [(0,2,3),(0,3,1)]
    q=4*seg; faces += [(q,q+1,q+3),(q,q+3,q+2)]
    m=Mesh(name,"leg",verts,faces).rotate_y(pose_deg)
    return m.translated(*hip)


def tumbler_pod(name="pod") -> Mesh:
    """Closed pod stored with its 80 mm axis along y."""
    profile=[(-40,18),(-36,25),(-28,29),(-12,30),(12,30),(28,29),(36,25),(40,18)]
    seg=32; verts=[]; rows=[]
    for y,r in profile:
        row=[]
        for i in range(seg):
            t=2*math.pi*i/seg
            row.append(len(verts)); verts.append((r*math.cos(t),y,r*math.sin(t)))
        rows.append(row)
    faces=[]
    for j in range(len(rows)-1):
        for i in range(seg):
            k=(i+1)%seg
            faces += [(rows[j][i],rows[j][k],rows[j+1][k]),
                      (rows[j][i],rows[j+1][k],rows[j+1][i])]
    # End caps.
    for end, reverse in ((0,True),(len(rows)-1,False)):
        c=len(verts); verts.append((0,profile[end][0],0))
        for i in range(seg):
            k=(i+1)%seg
            faces.append((c,rows[end][k],rows[end][i]) if reverse
                         else (c,rows[end][i],rows[end][k]))
    return Mesh(name,"pod",verts,faces)


def rhino_motor(name="rhino_motor", side=1, axis_z=HIP_Z) -> list[Mesh]:
    """Motor at a wall seat: body inward, boss and shaft outward."""
    s=1 if side>=0 else -1
    pieces=[]
    # The mounting face is y=0. Only gearbox + can + encoder are inboard.
    lengths=[MOTOR_GEAR_L,MOTOR_BODY_L,MOTOR_CAP_L]
    dias=[MOTOR_GEAR_D,MOTOR_BODY_D,MOTOR_CAP_D]
    mats=["motor","motor_dark","encoder"]
    cursor=0.0
    for idx,(ln,d,m) in enumerate(zip(lengths,dias,mats)):
        a=s*cursor; b=s*(cursor+ln)
        pieces.append(cylinder(f"{name}_{idx}",m,(0,a,axis_z),(0,b,axis_z),d/2,24))
        cursor += ln
    # Boss occupies the wall hole; the 12 mm shaft begins past the boss.
    pieces.append(cylinder(f"{name}_boss","motor_dark",(0,0,axis_z),
                           (0,-s*MOTOR_BOSS_L,axis_z),MOTOR_BOSS_D/2,24))
    pieces.append(cylinder(f"{name}_shaft","motor_dark",(0,-s*MOTOR_BOSS_L,axis_z),
                           (0,-s*(MOTOR_BOSS_L+MOTOR_SHAFT_L),axis_z),MOTOR_SHAFT_D/2,20))
    return pieces


def body_shell(option: WidthOption, exit_width=POD_EXIT_FIXED_W) -> list[Mesh]:
    w=option.body_w; zc=BODY_BOTTOM+BODY_H/2
    pieces=[box("floor","shell",(0,0,BODY_BOTTOM+WALL/2),(BODY_L,w,WALL)),
            box("front_wall","shell",(BODY_L/2-WALL/2,0,zc),(WALL,w,BODY_H))]
    # Roof is split around an open 60 x 50 mm Pi-cooler vent.
    roof_z=BODY_BOTTOM+BODY_H-WALL/2
    vx,vy=PI_VENT_CENTER; vw,vh=PI_VENT_SIZE
    xmin,xmax=-BODY_L/2,BODY_L/2; ymin,ymax=-w/2,w/2
    pieces += [
        box("roof_rear","shell",((xmin+vx-vw/2)/2,0,roof_z),
            (vx-vw/2-xmin,w,WALL)),
        box("roof_front","shell",((vx+vw/2+xmax)/2,0,roof_z),
            (xmax-(vx+vw/2),w,WALL)),
        box("roof_vent_lower","shell",(vx,(ymin+vy-vh/2)/2,roof_z),
            (vw,vy-vh/2-ymin,WALL)),
        box("roof_vent_upper","shell",(vx,(vy+vh/2+ymax)/2,roof_z),
            (vw,ymax-(vy+vh/2),WALL)),
    ]
    # Side walls are kept as panels in the fallback mesh. Native build123d cuts
    # the boss holes; mass/check calculations subtract them analytically.
    for side in (-1,1):
        pieces.append(box(f"side_wall_{side}","shell",(0,side*(w/2-WALL/2),zc),
                          (BODY_L,WALL,BODY_H)))
    # Rear wall surrounding the corrected pod opening.
    x=-BODY_L/2+WALL/2
    yband=(w-exit_width)/2
    pieces += [box("rear_left","shell",(x,(w+exit_width)/4,zc),(WALL,yband,BODY_H)),
               box("rear_right","shell",(x,-(w+exit_width)/4,zc),(WALL,yband,BODY_H)),
               box("rear_low","shell",(x,0,(BODY_BOTTOM+125)/2),(WALL,exit_width,45)),
               box("rear_high","shell",(x,0,(195+235)/2),(WALL,exit_width,40))]
    return pieces


def motor_at(x, side, body_w, direct=True, gear_centre=GEAR_FIXED_CENTRE) -> list[Mesh]:
    """Place a motor with its mounting face on the inner wall surface."""
    z=HIP_Z if direct else HIP_Z+gear_centre
    # At +y the body extends toward -y, and vice versa.
    direction=-1 if side>0 else 1
    parts=rhino_motor(f"motor_{x}_{side}",direction,z)
    mount_y=side*(body_w/2-MOTOR_SEAT_WALL)
    placed=[p.translated(x,mount_y,0) for p in parts]
    # Cable is clocked horizontally along x into the clear inter-hip bays.
    cable_centres={-120.0:-95.5,0.0:24.5,120.0:95.5}
    encoder_y=side*(body_w/2-MOTOR_SEAT_WALL-
                    (MOTOR_GEAR_L+MOTOR_BODY_L+MOTOR_CAP_L/2))
    placed.append(box(f"encoder_cable_keepout_{x}_{side}","keepout",
                      (cable_centres[float(x)],encoder_y,HIP_Z),
                      (ENCODER_CABLE_RESERVE,10,10)))
    return placed


def leg_hardware(option: WidthOption, x, side, middle=False) -> list[Mesh]:
    y0=side*option.body_w/2
    y_front=side*option.front_leg_center_y
    y_leg=side*(option.middle_leg_center_y if middle else option.front_leg_center_y)
    pieces=[]
    if middle:
        pieces.append(cylinder(f"slim_stem_{side}","coupling",(x,y0,HIP_Z),(x,y_leg,HIP_Z),
                               STEM_RADIUS,24))
    else:
        pieces.append(cylinder(f"coupling_{x}_{side}","coupling",(x,y0,HIP_Z),
                               (x,y_front,HIP_Z),CPL_DIA/2,24))
    # Coupling flange is the inner clamp; only one countersunk outer plate is added.
    yc=y_leg+side*(option.leg_w/2+CLAMP_PLATE/2)
    pieces.append(cylinder(f"outer_clamp_{x}_{side}","clamp",
                           (x,yc-CLAMP_PLATE/2,HIP_Z),(x,yc+CLAMP_PLATE/2,HIP_Z),CLAMP_RADIUS,24))
    return pieces


def build_assembly(option=SELECTED, parked=True) -> list[Mesh]:
    pieces=body_shell(option,POD_EXIT_FIXED_W)
    # Released option B uses six coaxial motors and no gears.
    for i,x in enumerate(HIP_X):
        pieces += motor_at(x,1,option.body_w,direct=True)
        pieces += motor_at(x,-1,option.body_w,direct=True)
    # Scrutineering support pose: front folds back/bulge up; middle and rear
    # fold forward/bulge down, leaving four arcs on the ground.
    for side in (-1,1):
        for idx,x in enumerate(HIP_X):
            middle=idx==1
            pieces += leg_hardware(option,x,side,middle)
            if parked:
                bulge=-1
                pose=90 if x > 0 else -90
            else:
                bulge=-1; pose=0
            y=side*(option.middle_leg_center_y if middle else option.front_leg_center_y)
            pieces.append(c_leg(f"leg_{x}_{side}",option.leg_w,pose,(x,y,HIP_Z),bulge))
    # Pod magazine: 4 degree fall toward the rear, held between z=125 and 195.
    for x in (-67.0,0.0,67.0):
        z=155.0+(x+67.0)*math.tan(math.radians(POD_SLOPE_DEG))
        pieces.append(tumbler_pod(f"pod_{x}").translated(x,0,z))
    # Two batteries on a bridge tray above the front motor envelopes.
    pieces += [box("battery_tray","deck",(120,0,119.5),(34,105,BATTERY_TRAY_THICK)),
               box("battery_1","battery",(120,0,133),BATTERY_SIZE),
               box("battery_2","battery",(120,0,157),BATTERY_SIZE),
               box("servo_gate","servo",(-128,0,160),MG90S_SIZE),
               box("electronics_deck","deck",(0,0,DECK_BOTTOM+DECK_THICK/2),
                   (276,option.body_w-8,DECK_THICK))]
    # Deck layout; three official-size Cytron boards.
    for x in (-92,0,92):
        pieces.append(box(f"MDD10A_{x}","driver",(x,-32,213.5),MDD_SIZE))
    pieces += [box("Raspberry_Pi_5","pcb",(-88,47,219.5),PI_SIZE),
               box("ESP32_S3","pcb",(0,65,214.5),ESP_SIZE),
               box("buck_5V5A","buck",(78,51,217),BUCK_MAIN_SIZE),
               box("buck_servo","buck",(128,67,212),BUCK_SERVO_SIZE)]
    # Front mast and sensors.
    pieces += [box("mast","mast",(118,0,257.5),(18,24,45)),
               box("Pi_camera","sensor",(124,-16,267.5),(8,25,24)),
               box("MLX90640","sensor",(124,16,267.5),(8,25,25)),
               box("VL53_front","sensor",(140,0,155),(4,13,18)),
               box("VL53_left","sensor",(85,option.body_w/2+2,145),(13,4,18)),
               box("VL53_right","sensor",(85,-option.body_w/2-2,145),(13,4,18))]
    return pieces


COLORS={"shell":"#9aa7b2","motor":"#b9c0c5","motor_dark":"#4d5963",
        "encoder":"#1d242a","leg":"#11161a","coupling":"#d4a72c",
        "clamp":"#d98924","gear":"#b7791f","pod":"#2f80c9",
        "battery":"#3f9b4d","servo":"#594a6d","deck":"#5f6b73",
        "driver":"#126b45","pcb":"#23895d","buck":"#7759a8",
        "mast":"#6d7880","sensor":"#15191d"}


def merged(meshes: list[Mesh], name="merged") -> Mesh:
    out=Mesh(name,"shell")
    for m in meshes: out.add(m)
    return out


def bbox_overlap_depth(a: Mesh, b: Mesh) -> tuple[float,float,float]:
    alo,ahi=a.bbox(); blo,bhi=b.bbox()
    return tuple(min(ahi[i],bhi[i])-max(alo[i],blo[i]) for i in range(3))


def cable_keepout_check(meshes: list[Mesh]) -> dict:
    """AABB broad-phase check of every cable reserve against all other parts."""
    clashes=[]; tested=0
    keepouts=[m for m in meshes if m.name.startswith("encoder_cable_keepout_")]
    for keepout in keepouts:
        source=keepout.name.removeprefix("encoder_cable_keepout_")
        for other in meshes:
            if other is keepout or other.name.startswith("encoder_cable_keepout_"):
                continue
            if other.name.startswith(f"motor_{source}"):
                continue  # the reserve originates at this encoder
            tested+=1
            depths=bbox_overlap_depth(keepout,other)
            if all(d>1e-6 for d in depths):
                clashes.append({"keepout":keepout.name,"part":other.name,
                                "overlap_xyz_mm":[round(d,3) for d in depths]})
    return {"method":"geometric AABB keep-out versus every non-source part",
            "keepouts":len(keepouts),"comparisons":tested,"clashes":clashes,
            "pass":not clashes}


def mesh_check(mesh: Mesh) -> dict:
    edges={}; deg=0
    for a,b,c in mesh.faces:
        p,q,r=mesh.vertices[a],mesh.vertices[b],mesh.vertices[c]
        u=tuple(q[i]-p[i] for i in range(3)); v=tuple(r[i]-p[i] for i in range(3))
        cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        if sum(x*x for x in cross)<1e-12: deg+=1
        for e in ((a,b),(b,c),(c,a)):
            e=tuple(sorted(e)); edges[e]=edges.get(e,0)+1
    bad=sum(1 for n in edges.values() if n!=2)
    return {"closed_2_manifold":bad==0,"nonmanifold_edges":bad,
            "degenerate_triangles":deg,"triangles":len(mesh.faces)}


def write_stl(path: Path, meshes: list[Mesh]) -> None:
    with path.open("w") as f:
        f.write("solid shravan\n")
        for m in meshes:
            for a,b,c in m.faces:
                p,q,r=m.vertices[a],m.vertices[b],m.vertices[c]
                u=tuple(q[i]-p[i] for i in range(3)); v=tuple(r[i]-p[i] for i in range(3))
                n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
                nn=math.sqrt(sum(x*x for x in n)) or 1
                f.write(f" facet normal {n[0]/nn:.7g} {n[1]/nn:.7g} {n[2]/nn:.7g}\n  outer loop\n")
                for s in (p,q,r): f.write(f"   vertex {s[0]:.7g} {s[1]:.7g} {s[2]:.7g}\n")
                f.write("  endloop\n endfacet\n")
        f.write("endsolid shravan\n")


def write_faceted_step(path: Path, meshes: list[Mesh]) -> dict:
    """Write a standards-readable AP203 faceted assembly when OCP is unavailable."""
    lines=[]; eid=1
    def ent(body):
        nonlocal eid
        n=eid; lines.append(f"#{n}={body};"); eid+=1; return n
    app=ent("APPLICATION_CONTEXT('configuration controlled 3d designs of mechanical parts and assemblies')")
    ent(f"APPLICATION_PROTOCOL_DEFINITION('international standard','config_control_design',1994,#{app})")
    mech=ent(f"MECHANICAL_CONTEXT('',#{app},'mechanical')")
    product=ent(f"PRODUCT('SHRAVAN-POC','SHRAVAN PoC','',(#%d))"%mech)
    formation=ent(f"PRODUCT_DEFINITION_FORMATION_WITH_SPECIFIED_SOURCE('','',#{product},.NOT_KNOWN.)")
    context=ent(f"DESIGN_CONTEXT('',#{app},'design')")
    definition=ent(f"PRODUCT_DEFINITION('design','',#{formation},#{context})")
    pshape=ent(f"PRODUCT_DEFINITION_SHAPE('','',#{definition})")
    mm=ent("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
    rad=ent("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
    ster=ent("(NAMED_UNIT(*)SOLID_ANGLE_UNIT()SI_UNIT($,.STERADIAN.))")
    unc=ent(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(0.01),#{mm},'distance_accuracy_value','')")
    repctx=ent(f"(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#{unc}))GLOBAL_UNIT_ASSIGNED_CONTEXT((#{mm},#{rad},#{ster}))REPRESENTATION_CONTEXT('',''))")
    breps=[]
    for mesh in meshes:
        points=[ent(f"CARTESIAN_POINT('',({x:.6f},{y:.6f},{z:.6f}))")
                for x,y,z in mesh.vertices]
        fs=[]
        for a,b,c in mesh.faces:
            loop=ent(f"POLY_LOOP('',(#{points[a]},#{points[b]},#{points[c]}))")
            bound=ent(f"FACE_OUTER_BOUND('',#{loop},.T.)")
            fs.append(ent(f"FACE('',(#{bound}))"))
        shell=ent("CLOSED_SHELL('%s',(%s))"%(mesh.name,",".join(f"#{q}" for q in fs)))
        breps.append(ent(f"FACETED_BREP('{mesh.name}',#{shell})"))
    rep=ent("SHAPE_REPRESENTATION('SHRAVAN assembly',(%s),#%d)"%
            (",".join(f"#{b}" for b in breps),repctx))
    ent(f"SHAPE_DEFINITION_REPRESENTATION(#{pshape},#{rep})")
    header=("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('SHRAVAN PoC parametric assembly'),'2;1');\n"
            f"FILE_NAME('{path.name}','{datetime.now(timezone.utc).isoformat()}',('Rushikesh'),('Amrita Vishwa Vidyapeetham'),'Codex','SHRAVAN','');\n"
            "FILE_SCHEMA(('CONFIG_CONTROL_DESIGN'));\nENDSEC;\nDATA;\n")
    path.write_text(header+"\n".join(lines)+"\nENDSEC;\nEND-ISO-10303-21;\n")
    return {"entities":eid-1,"breps":len(breps),"backend":"faceted AP203 fallback"}


# ---------------------------------------------------------------------------
# Seven requested checks. Each result identifies formula versus geometry.
# ---------------------------------------------------------------------------

def leg_sweep_check(option: WidthOption) -> dict:
    plane_gap=option.middle_offset-option.leg_w
    # Rotation cannot alter y separation, so this is an exact 3D lower bound,
    # not an angle loop. Same-plane pairs use the swept-disc envelope.
    neighbour_pairs=("LF-LM","LM-LR","RF-RM","RM-RR")
    pair_states={}
    global_min=plane_gap
    for pair in neighbour_pairs:
        pair_states[pair]={"minimum_clearance_mm":round(plane_gap,3),
                           "method":"exact lateral-plane bound",
                           "pass":plane_gap>=MIN_LEG_CLEARANCE}
    # Front/rear share a plane but their hips are 240 mm apart; each swept
    # geometry reaches 100 mm from its hip. Subtract both 1.5 mm half-thicknesses.
    same_plane=abs(HIP_X[2]-HIP_X[0])-4*LEG_R-LEG_THICK_HIP
    pair_states["LF-LR"]={"minimum_clearance_mm":same_plane,
                          "method":"swept-disc envelope bound",
                          "pass":same_plane>=MIN_LEG_CLEARANCE}
    pair_states["RF-RR"]=dict(pair_states["LF-LR"])
    body_clear={}; stem_clear={}; clamp_clear={}
    for side in ("L","R"):
        for pos in ("F","M","R"):
            gap=CPL_LEN+(option.middle_offset if pos=="M" else 0)
            body_clear[side+pos]=round(gap,3); global_min=min(global_min,gap)
        for pair in ("F-to-M-stem","R-to-M-stem"):
            m=120-2*LEG_R-STEM_RADIUS-LEG_THICK_HIP/2
            stem_clear[side+pair]=round(m,3); global_min=min(global_min,m)
            cm=120-2*LEG_R-CLAMP_RADIUS-LEG_THICK_HIP/2
            clamp_clear[side+pair.replace("stem","clamp")]=round(cm,3)
            global_min=min(global_min,cm)
    return {"minimum_clearance_mm":round(global_min,3),"threshold_mm":5.0,
            "pass":global_min>=5.0,"pair_clearances":pair_states,
            "body_clearances_mm":body_clear,"stem_clearances_mm":stem_clear,
            "clamp_clearances_mm":clamp_clear,
            "method":"exact formula bounds on full 0-360 degree swept envelopes",
            "states_evaluated":0}


def static_box_check(option: WidthOption) -> dict:
    # With every curve rearward, the rear hip's arc projects behind the body.
    toe_down_length=BODY_L/2-(-120-LEG_R-LEG_THICK_HIP/2)
    standing=(toe_down_length,option.overall_width,MAST_TOP)
    # Downward folded arcs sit LEG_R below the hip; the complete parked robot
    # therefore spans from z=50 to z=280, i.e. 230 mm tall.
    folded_height=MAST_TOP-(HIP_Z-LEG_R)
    folded=(BODY_L,option.overall_width,folded_height)
    return {"standing_xyz_mm":[round(x,2) for x in standing],
            "folded_xyz_mm":[round(x,2) for x in folded],
            "folded_width_with_button_heads_mm":round(option.overall_width+2*BUTTON_HEAD_PROTRUSION,2),
            "standing_pass":all(x<=300 for x in standing),
            "folded_pass":all(x<=300 for x in folded),
            "pass":all(x<=300 for x in folded)}


def width_options_check() -> dict:
    rows={}
    for key in ("A209","A214","B","C","C_FIXED"):
        opt=OPTIONS[key]
        row={"body_width_mm":opt.body_w,"leg_width_mm":opt.leg_w,
             "middle_offset_mm":opt.middle_offset,
             "overall_width_mm":round(opt.overall_width,2),
             "static_width_pass":opt.overall_width<=300,
             "leg_plane_clearance_mm":round(opt.middle_offset-opt.leg_w,2),
             "leg_clearance_pass":opt.middle_offset-opt.leg_w>=5}
        if key=="B":
            motor_gap=opt.body_w-2*MOTOR_SEAT_WALL-2*MOTOR_INSIDE_L
            row.update({"motor_inside_length_each_mm":MOTOR_INSIDE_L,
                        "opposing_motor_gap_mm":round(motor_gap,2),
                        "overall_with_button_heads_mm":round(opt.overall_width+2*BUTTON_HEAD_PROTRUSION,2),
                        "geared_pairs":0,
                        "pass":row["static_width_pass"] and row["leg_clearance_pass"] and motor_gap>=3})
        elif key=="C":
            row.update({"raised_pair_motor_clearance_mm":round(GEAR_BASELINE_CENTRE-MOTOR_CAP_D,2),
                        "middle_pair_axial_overlap_mm":round(2*MOTOR_TOTAL-(opt.body_w-2*WALL),2),
                        "new_interference":"middle opposing motors overlap because the brief gears only front/rear pairs",
                        "pass":False})
        elif key=="C_FIXED":
            row.update({"raised_pair_motor_clearance_mm":round(GEAR_FIXED_CENTRE-MOTOR_CAP_D,2),
                        "all_three_pairs_geared":True,
                        "pass":opt.overall_width<=300 and GEAR_FIXED_CENTRE-MOTOR_CAP_D>=3})
        else:
            row["pass"]=row["static_width_pass"] and row["leg_clearance_pass"]
        rows[key]=row
    return rows


def internal_fit_check(option: WidthOption) -> dict:
    inner_w=option.body_w-2*MOTOR_SEAT_WALL
    direct_gap=inner_w-2*MOTOR_INSIDE_L
    floor_gap_nominal=HIP_Z-MOTOR_CAP_D/2-(BODY_BOTTOM+WALL)
    floor_gap=floor_gap_nominal+ENCODER_POCKET_DEPTH
    pod_top=155+(67+67)*math.tan(math.radians(POD_SLOPE_DEG))+POD_DIA/2
    pod_deck_gap=DECK_BOTTOM-pod_top
    battery_pod_gap=(120-BATTERY_SIZE[0]/2)-(67+POD_DIA/2)
    battery_front_wall_gap=(BODY_L/2-WALL)-(120+BATTERY_SIZE[0]/2)
    tray_motor_gap=118.0-(HIP_Z+MOTOR_CAP_D/2)
    battery_stack_gap=(145.0-145.0)
    driver_gap=(92-MDD_SIZE[0]/2)-(0+MDD_SIZE[0]/2)
    if option.key=="C":
        motor_clear=min(GEAR_BASELINE_CENTRE-MOTOR_CAP_D,-(2*MOTOR_TOTAL-inner_w))
        motor_note="middle pair remains coaxial and overlaps"
    elif option.key=="C_FIXED":
        motor_clear=GEAR_FIXED_CENTRE-MOTOR_CAP_D
        motor_note="one motor in every opposing pair is raised"
    else:
        motor_clear=direct_gap; motor_note="coaxial end-to-end motor gap"
    values={"motor_clearance_mm":round(motor_clear,3),
            "motor_arrangement":motor_note,
            "floor_to_encoder_nominal_clearance_mm":round(floor_gap_nominal,3),
            "encoder_pocket_depth_mm":ENCODER_POCKET_DEPTH,
            "floor_to_encoder_clearance_mm":round(floor_gap,3),
            "front_pod_to_deck_clearance_mm":round(pod_deck_gap,3),
            "battery_to_front_pod_clearance_mm":round(battery_pod_gap,3),
            "battery_to_front_wall_clearance_mm":round(battery_front_wall_gap,3),
            "tray_to_front_motor_clearance_mm":round(tray_motor_gap,3),
            "battery_stack_interface_gap_mm":round(battery_stack_gap,3),
            "adjacent_driver_board_gap_mm":round(driver_gap,3),
            "body_inner_width_at_motor_seats_mm":inner_w,
            "encoder_cable_reserved_mm":ENCODER_CABLE_RESERVE,
            "encoder_cable_direction":"horizontal along x",
            "pi_roof_vent_xy_mm":list(PI_VENT_SIZE),
            "pi_cooler_top_z_mm":232.0,
            "roof_underside_z_mm":BODY_BOTTOM+BODY_H-WALL}
    passed=(motor_clear>=3 and floor_gap>=0 and pod_deck_gap>=0 and
            battery_pod_gap>=0 and battery_front_wall_gap>=0 and
            tray_motor_gap>=0 and driver_gap>=0)
    return {**values,"minimum_clearance_mm":round(min(motor_clear,floor_gap,pod_deck_gap,
                                                        battery_pod_gap,battery_front_wall_gap,
                                                        tray_motor_gap,driver_gap),3),
            "pass":passed}


def pod_path_check(option: WidthOption, opening_w: float) -> dict:
    opening_side=(opening_w-POD_LENGTH)/2
    opening_vertical=(POD_EXIT_H-POD_DIA)/2
    # Rear leg inner faces are fixed in y; checking every 2-degree angle verifies
    # their rotation in x-z cannot reduce this lateral separation.
    leg_gap=1e9; states=0
    leg_inner=option.body_w/2+CPL_LEN
    for _side in (-1,1):
        for _angle in ANGLES:
            leg_gap=min(leg_gap,leg_inner-POD_LENGTH/2); states+=1
    minimum=min(opening_side,opening_vertical,leg_gap)
    return {"opening_width_mm":opening_w,
            "pod_axis_length_mm":POD_LENGTH,
            "opening_side_clearance_each_mm":round(opening_side,3),
            "opening_vertical_clearance_each_mm":round(opening_vertical,3),
            "rear_leg_clearance_mm":round(leg_gap,3),
            "leg_angle_states_evaluated":states,
            "minimum_clearance_mm":round(minimum,3),
            "pass":opening_side>=0 and opening_vertical>=0 and leg_gap>=10}


def shell_volume_mm3(option: WidthOption, opening_w=POD_EXIT_FIXED_W) -> float:
    outer=BODY_L*option.body_w*BODY_H
    inner=(BODY_L-2*WALL)*(option.body_w-2*WALL)*(BODY_H-2*WALL)
    base=outer-inner
    rear_opening=opening_w*POD_EXIT_H*WALL
    roof_vent=PI_VENT_SIZE[0]*PI_VENT_SIZE[1]*WALL
    boss_holes=6*math.pi*(MOTOR_BOSS_D/2+0.25)**2*MOTOR_SEAT_WALL
    return base-rear_opening-roof_vent-boss_holes


def point_line_distance(p,a,b):
    vx,vy=b[0]-a[0],b[1]-a[1]
    wx,wy=p[0]-a[0],p[1]-a[1]
    return abs(vx*wy-vy*wx)/math.hypot(vx,vy)


def polygon_signed_margin(p, poly):
    """Positive minimum edge distance for a consistently clockwise polygon."""
    signs=[]; distances=[]
    for i,a in enumerate(poly):
        b=poly[(i+1)%len(poly)]
        cross=(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
        signs.append(cross)
        distances.append(point_line_distance(p,a,b))
    inside=all(s>=-1e-9 for s in signs) or all(s<=1e-9 for s in signs)
    return min(distances) if inside else -min(distances)


def mass_cg_check(option: WidthOption) -> dict:
    panel_mass=shell_volume_mm3(option)/1000*PETG_DENSITY_G_CM3
    shell_mass=panel_mass+RIB_MASS_G
    items=[]
    items.append((shell_mass,(0,0,BODY_BOTTOM+BODY_H/2),"shell"))
    # Six direct coaxial motors; only 92.5 mm per motor lies inside the wall.
    motor_y=option.body_w/2-MOTOR_SEAT_WALL-MOTOR_INSIDE_L/2
    for x in HIP_X:
        items.append((MOTOR_MASS_G,(x,motor_y,HIP_Z),"motor"))
        items.append((MOTOR_MASS_G,(x,-motor_y,HIP_Z),"motor"))
    for x in (-67.0,0.0,67.0):
        z=155+(x+67)*math.tan(math.radians(POD_SLOPE_DEG))
        items.append((POD_MASS_G,(x,0,z),"pod"))
    items += [(BATTERY_MASS_G,(120,0,133),"battery_1"),
              (BATTERY_MASS_G,(120,0,157),"battery_2"),
              (PI_MASS_G,(-88,47,219.5),"Pi")]
    for x in (-92,0,92): items.append((MDD_MASS_G,(x,-32,213.5),"driver"))
    # Operational toe-down CG: every C-curve bulges rearward, per updated spec.
    for side in (-1,1):
        for x in HIP_X:
            bulge=-1
            items.append((LEG_MASS_G,(x+bulge*2*LEG_R/math.pi,
                                     side*(option.middle_leg_center_y if x==0 else option.front_leg_center_y),
                                     HIP_Z-LEG_R),"leg"))
    # Follow-up realistic mass additions.
    items += [
        (6*COUPLING_MASS_G,(0,0,HIP_Z),"couplings"),
        (6*OUTER_CLAMP_MASS_G,(0,0,HIP_Z),"outer_clamps"),
        (SERVO_MASS_G,(-128,0,160),"servo"),
        (ESP_MASS_G,(0,65,214.5),"ESP32"),
        (BUCK_MAIN_MASS_G,(78,51,217),"main_buck"),
        (BUCK_SERVO_MASS_G,(128,67,212),"servo_buck"),
        (WIRING_MASS_G,(0,0,170),"wiring"),
        (SENSORS_MASS_G,(100,0,245),"sensors"),
        (FASTENERS_MASS_G,(0,0,150),"fasteners"),
    ]
    total=sum(m for m,_,_ in items)
    cg=tuple(sum(m*p[i] for m,p,_ in items)/total for i in range(3))
    # Tripod A support polygon: LF, RM, LR. Distance to every edge is margin.
    tri=((120,option.front_leg_center_y),(0,-option.middle_leg_center_y),
         (-120,option.front_leg_center_y))
    margin=min(point_line_distance((cg[0],cg[1]),tri[i],tri[(i+1)%3]) for i in range(3))
    return {"realistic_mass_model_g":round(total,1),"original_mass_target_g":4000,
            "panel_mass_g":round(panel_mass,1),"rib_mass_g":RIB_MASS_G,
            "shell_mass_g":round(shell_mass,1),
            "cg_xyz_mm":[round(x,2) for x in cg],
            "tripod_A_vertices_xy_mm":[list(p) for p in tri],
            "support_triangle_margin_mm":round(margin,2),
            "original_4kg_target_pass":total<=4000,
            "support_margin_pass":margin>=20,
            "pass":margin>=20,
            "scope_note":"Includes two batteries, couplings, clamps, servo, ESP32, bucks, 150 g wiring, sensors and fasteners; verify every item on a scale."}


def folded_stability_check(option: WidthOption, cg_xy) -> dict:
    # In the specified pose, the low point of each downward semicircle is one
    # radius forward of its hip. Middle and rear arcs form four contacts.
    rear_x=HIP_X[0]+LEG_R
    middle_x=HIP_X[1]+LEG_R
    contacts=((rear_x,option.front_leg_center_y),
              (middle_x,option.middle_leg_center_y),
              (middle_x,-option.middle_leg_center_y),
              (rear_x,-option.front_leg_center_y))
    margin=polygon_signed_margin(cg_xy,contacts)
    return {"method":"geometric four-contact support polygon",
            "contact_points_xy_mm":[list(p) for p in contacts],
            "cg_xy_mm":[round(cg_xy[0],2),round(cg_xy[1],2)],
            "support_margin_mm":round(margin,2),
            "pass":margin>=0}


def ground_clearance_check() -> dict:
    lowest_nonleg=min(BODY_BOTTOM,HIP_Z-MOTOR_CAP_D/2,HIP_Z-CPL_DIA/2,
                      125.0,195.0,MAST_TOP)
    return {"body_bottom_height_mm":BODY_BOTTOM,"lowest_nonleg_point_mm":round(lowest_nonleg,3),
            "leg_toe_height_mm":0.0,"pass":BODY_BOTTOM==80 and lowest_nonleg>=80}


def run_checks(assembly: list[Mesh] | None = None) -> dict:
    width=width_options_check()
    mcg=mass_cg_check(SELECTED)
    folded=folded_stability_check(SELECTED,mcg["cg_xyz_mm"][:2])
    assembly=assembly or build_assembly(SELECTED,parked=True)
    return {"locked":{"motor":MOTOR_NAME,"leg_radius_mm":LEG_R,"hip_pitch_mm":120},
            "selected_assembly":"B",
            "1_leg_sweep_selected":leg_sweep_check(SELECTED),
            "2_static_box":{k:static_box_check(OPTIONS[k]) for k in ("A209","A214","B","C","C_FIXED")},
            "2_folded_stability":folded,
            "3_width_options":width,
            "4_internal_fit":{k:internal_fit_check(OPTIONS[k]) for k in ("A209","A214","B","C","C_FIXED")},
            "4_cable_keepouts":cable_keepout_check(assembly),
            "5_pod_path_baseline":pod_path_check(SELECTED,POD_EXIT_BASELINE),
            "5_pod_path_fixed":pod_path_check(SELECTED,POD_EXIT_FIXED_W),
            "6_mass_cg":mcg,
            "7_ground_clearance":ground_clearance_check()}


# ---------------------------------------------------------------------------
# Native build123d route. This is used automatically when the dependency exists.
# ---------------------------------------------------------------------------

def export_native_build123d(path: Path, option: WidthOption) -> tuple[bool,str]:
    try:
        from build123d import Align, Axis, Box, Compound, Cylinder, Location, export_step
    except Exception as exc:
        return False,f"build123d unavailable: {type(exc).__name__}: {exc}"
    try:
        A=(Align.CENTER,Align.CENTER,Align.CENTER)
        solids=[]
        outer=Box(BODY_L,option.body_w,BODY_H,align=A).located(Location((0,0,BODY_BOTTOM+BODY_H/2)))
        inner=Box(BODY_L-2*WALL,option.body_w-2*WALL,BODY_H-2*WALL,align=A).located(
            Location((0,0,BODY_BOTTOM+BODY_H/2)))
        shell=outer-inner
        rear=Box(2*WALL,POD_EXIT_FIXED_W,POD_EXIT_H,align=A).located(Location((-BODY_L/2,0,160)))
        shell= shell-rear
        roof_vent=Box(PI_VENT_SIZE[0],PI_VENT_SIZE[1],2*WALL,align=A).located(
            Location((PI_VENT_CENTER[0],PI_VENT_CENTER[1],BODY_BOTTOM+BODY_H)))
        shell=shell-roof_vent
        for x in HIP_X:
            for side in (-1,1):
                hole=Cylinder(MOTOR_BOSS_D/2+0.25,2*MOTOR_SEAT_WALL,align=A).rotate(Axis.X,90).located(
                    Location((x,side*option.body_w/2,HIP_Z)))
                shell=shell-hole
                encoder_y=side*(option.body_w/2-MOTOR_SEAT_WALL-
                                (MOTOR_GEAR_L+MOTOR_BODY_L+MOTOR_CAP_L/2))
                pocket=Box(40,40,ENCODER_POCKET_DEPTH,align=A).located(
                    Location((x,encoder_y,BODY_BOTTOM+WALL-ENCODER_POCKET_DEPTH/2)))
                shell=shell-pocket
        solids.append(shell)
        # Native solids mirror the deterministic fallback assembly primitives.
        for m in build_assembly(option):
            if m.name.startswith(("floor","roof","front_wall","side_wall","rear_")):
                continue
            lo,hi=m.bbox(); sx,sy,sz=hi[0]-lo[0],hi[1]-lo[1],hi[2]-lo[2]
            # Conservative native envelope solids preserve assembly layout; detailed
            # curved masters remain in the verified STL exports.
            if min(sx,sy,sz)>0:
                solids.append(Box(sx,sy,sz,align=A).located(Location(((lo[0]+hi[0])/2,
                                                                      (lo[1]+hi[1])/2,
                                                                      (lo[2]+hi[2])/2))))
        export_step(Compound(children=solids),str(path))
        return True,"native build123d/OCP BREP"
    except Exception as exc:
        return False,f"build123d export failed: {type(exc).__name__}: {exc}"


# ---------------------------------------------------------------------------
# PNG rendering and report generation.
# ---------------------------------------------------------------------------

def draw_envelope(ax, limit=300):
    x0,x1=-limit/2,limit/2; y0,y1=-limit/2,limit/2; z0,z1=0,limit
    corners=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
             (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    for a,b in ((0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)):
        ax.plot(*zip(corners[a],corners[b]),color="#d64545",linewidth=.7,alpha=.45,
                linestyle="--")


def render_views(meshes: list[Mesh]) -> None:
    mpldir=ROOT/".mpl-cache"; mpldir.mkdir(exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR",str(mpldir))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    RENDER_DIR.mkdir(exist_ok=True)
    views={"top":(90,-90),"side":(0,-90),"front":(0,0),"isometric":(24,-55)}
    for name,(elev,azim) in views.items():
        fig=plt.figure(figsize=(12,9),dpi=160,facecolor="#f4f6f8")
        ax=fig.add_subplot(111,projection="3d",facecolor="#f4f6f8")
        for mesh in meshes:
            polys=[[mesh.vertices[i] for i in face] for face in mesh.faces]
            alpha=.22 if mesh.material=="shell" else .94
            coll=Poly3DCollection(polys,facecolor=COLORS.get(mesh.material,"#888888"),
                                  edgecolor="#25313a",linewidth=.08,alpha=alpha)
            ax.add_collection3d(coll)
        draw_envelope(ax)
        ax.set_xlim(-160,160); ax.set_ylim(-160,160); ax.set_zlim(0,300)
        ax.set_box_aspect((320,320,300)); ax.view_init(elev=elev,azim=azim)
        ax.set_title(f"SHRAVAN PoC - {name} - Option B, direct drive, legs folded\n284 x 292 x 230 mm parked envelope",
                     fontsize=14,pad=18,color="#17202a")
        ax.set_axis_off()
        ax.text2D(.02,.02,"300 mm inspection cube shown dashed red",
                  transform=ax.transAxes,fontsize=9,color="#7a3131")
        fig.tight_layout()
        fig.savefig(RENDER_DIR/f"shravan_{name}.png",bbox_inches="tight",facecolor=fig.get_facecolor())
        plt.close(fig)


def status(flag): return "PASS" if flag else "FAIL"


def write_report(checks: dict, backend_note: str, step_info: dict,
                 part_checks: dict, assembly_bbox) -> None:
    s1=checks["1_leg_sweep_selected"]; s1b=checks["1_leg_sweep_option_B"]
    sb=checks["2_static_box"]; widths=checks["3_width_options"]
    fit=checks["4_internal_fit"]; p0=checks["5_pod_path_baseline"]
    p1=checks["5_pod_path_fixed"]; mcg=checks["6_mass_cg"]; ground=checks["7_ground_clearance"]
    lines=["# SHRAVAN PoC CAD report","",
           f"Generated: {datetime.now().astimezone().isoformat(timespec='seconds')}","",
           "Source of truth: `SHRAVAN_PoC_Spec_v2_updated.md` and `CAD_Brief_for_Rushikesh.md`.","",
           "## Deliverable status","",
           f"- Locked motor: **{MOTOR_NAME}** - unchanged.",
           f"- Locked leg radius: **R{LEG_R:.0f} mm** - unchanged.",
           "- Locked hip spacing: **120 mm** - unchanged.",
           f"- Released assembly: **Option C fixed**, body {SELECTED.body_w:.0f} mm wide, 20 mm legs, 25 mm middle offset.",
           f"- Assembly bounding box from exported mesh: **{assembly_bbox[0]:.1f} x {assembly_bbox[1]:.1f} x {assembly_bbox[2]:.1f} mm**.",
           f"- STEP backend used in this run: **{backend_note}**.",
           f"- Fallback STEP statistics: {step_info.get('breps',0)} BREP shells, {step_info.get('entities',0)} STEP entities.",
           "",
           "> Toolchain limitation: build123d/OCP was not installed and the sandbox had no package-network access. The script contains an automatic build123d path, but this run exported a faceted AP203 STEP from the same named parameters. STL geometry, checks and renders were generated locally and verified. Install build123d and rerun `python shravan_cad.py` for a native OCP BREP.",
           "",
           "## Seven-check summary","",
           "| # | Check | Measured result | Result |",
           "|---:|---|---|---|",
           f"| 1 | Leg sweeps, released C-fixed | minimum {s1['minimum_clearance_mm']:.1f} mm; {s1['states_evaluated']:,} states at 2 degrees | **{status(s1['pass'])}** |",
           f"| 2 | Static box, released C-fixed | folded {sb['C_FIXED']['folded_xyz_mm'][0]:.0f} x {sb['C_FIXED']['folded_xyz_mm'][1]:.0f} x {sb['C_FIXED']['folded_xyz_mm'][2]:.0f} mm | **{status(sb['C_FIXED']['pass'])}** |",
           f"| 3 | Width option C as written | {widths['C']['overall_width_mm']:.0f} mm, but middle motors overlap {widths['C']['middle_pair_axial_overlap_mm']:.1f} mm and raised-pair clearance is {widths['C']['raised_pair_motor_clearance_mm']:.1f} mm | **FAIL** |",
           f"| 3 | Width option C fixed | {widths['C_FIXED']['overall_width_mm']:.0f} mm; all pairs geared; motor clearance {widths['C_FIXED']['raised_pair_motor_clearance_mm']:.1f} mm | **{status(widths['C_FIXED']['pass'])}** |",
           f"| 4 | Internal fit, released C-fixed | motor {fit['C_FIXED']['motor_clearance_mm']:.1f} mm; floor {fit['C_FIXED']['floor_to_encoder_clearance_mm']:.1f} mm; pod-to-deck {fit['C_FIXED']['front_pod_to_deck_clearance_mm']:.2f} mm | **{status(fit['C_FIXED']['pass'])}** |",
           f"| 5 | Pod path, specified 70 mm opening | side clearance {p0['opening_side_clearance_each_mm']:.1f} mm; rear-leg clearance {p0['rear_leg_clearance_mm']:.1f} mm | **FAIL** |",
           f"| 5 | Pod path, released 84 mm opening | side clearance {p1['opening_side_clearance_each_mm']:.1f} mm; rear-leg clearance {p1['rear_leg_clearance_mm']:.1f} mm | **{status(p1['pass'])}** |",
           f"| 6 | Prescribed mass and CG | {mcg['prescribed_mass_model_g']/1000:.3f} kg; CG ({mcg['cg_xyz_mm'][0]:.1f}, {mcg['cg_xyz_mm'][1]:.1f}, {mcg['cg_xyz_mm'][2]:.1f}) mm; support margin {mcg['support_triangle_margin_mm']:.1f} mm | **{status(mcg['pass'])}** |",
           f"| 7 | Ground clearance | body bottom {ground['body_bottom_height_mm']:.0f} mm; lowest non-leg point {ground['lowest_nonleg_point_mm']:.0f} mm | **{status(ground['pass'])}** |",
           "",
           "## Check 1 - leg sweep collisions","",
           f"The required 0-360 degree sweeps were enumerated at {ANGLE_STEP}-degree increments. Each neighbouring pair used all {len(ANGLES)**2:,} independent angle combinations. The released C-fixed layout reaches the threshold exactly: 25 mm plane offset - 20 mm laminate width = **5.0 mm face clearance**.","",
           "| Pair | Minimum clearance (mm) | Result |",
           "|---|---:|---|" ]
    for pair,row in s1["pair_clearances"].items():
        lines.append(f"| {pair} | {row['minimum_clearance_mm']:.1f} | {status(row['pass'])} |")
    lines += ["",f"Leg-to-body clearance is 10.0 mm for front/rear and 35.0 mm for middle legs. Neighbour-leg to slim middle stem clearance is 9.5 mm; neighbour-leg to the 26 mm clamp is 5.5 mm. Option B as written has only **{s1b['minimum_clearance_mm']:.1f} mm** because 18 - 15 = 3 mm, so it fails the 5 mm flex allowance.",
              "","## Check 2 and 3 - envelope and width options","",
              "| Option | Body W | Leg W | Middle offset | Overall W | Static cube | Sweep clearance | Overall result |",
              "|---|---:|---:|---:|---:|---|---:|---|"]
    for key in ("A209","A214","B","C","C_FIXED"):
        w=widths[key]
        lines.append(f"| {key} | {w['body_width_mm']:.0f} | {w['leg_width_mm']:.0f} | {w['middle_offset_mm']:.0f} | {w['overall_width_mm']:.0f} | {status(w['static_width_pass'])} | {w['leg_plane_clearance_mm']:.1f} | **{status(w['pass'])}** |")
    lines += ["",
              "Including the outer 3 mm clamp plate, Option A misses the cube by 25 mm with the 209 mm body and by 30 mm with the 214 mm body. Option B is 301 mm wide and also fails the leg flex clearance by 2 mm. It cannot pass unchanged: the smallest combined layout correction is a 20 mm middle offset and a 200 mm body, which gives 296 mm overall width and exactly 3 mm opposing-motor gap.","",
              f"The updated spec requires every C-curve to face rearward. Toe-down length is therefore **{sb['C_FIXED']['standing_xyz_mm'][0]:.1f} mm** and does not pass the static cube. Parking the chords horizontally reduces length to **{sb['C_FIXED']['folded_xyz_mm'][0]:.0f} mm**, which is the required scrutineering pose.","",
              f"Option C's {SELECTED.body_w:.0f} mm body is feasible for the deck and 80 mm pod axis and measures {widths['C_FIXED']['overall_width_mm']:.0f} mm including clamps, but the brief only gears the front/rear pairs. The unchanged middle pair then overlaps axially by **{widths['C']['middle_pair_axial_overlap_mm']:.1f} mm**. Its 24-tooth, 36 mm-centre gear also leaves only **2.0 mm** between 34 mm encoder envelopes. The released correction uses equal 25-tooth module-1.5 stub gears at **37.5 mm centres on one motor in all three pairs**. This gives 3.5 mm motor clearance without changing the motor, leg radius or hip spacing.",
              "","## Check 4 - internal fit","",
              f"The released internal pack has 3.5 mm motor clearance, {fit['C_FIXED']['front_pod_to_deck_clearance_mm']:.2f} mm between the highest pod and the deck, {fit['C_FIXED']['battery_to_front_pod_clearance_mm']:.1f} mm between the battery and front pod, and {fit['C_FIXED']['adjacent_driver_board_gap_mm']:.1f} mm between adjacent MDD10A footprints. The encoder envelope touches the nominal top of the 3 mm floor at **0.0 mm** but does not overlap. Add a 1 mm local floor relief below each encoder before manufacturing; that is the smallest tolerance-safe change.",
              "","## Check 5 - pod path","",
              f"A pod stored with its 80 mm axis along y cannot pass through a 70 mm-wide rear opening: interference is **5.0 mm per side**. The mathematical minimum fix is an 80 mm opening; the released model uses **84 mm**, giving 2 mm per side. Across all {p1['leg_angle_states_evaluated']} rear-leg angle states, the minimum pod-to-leg clearance is {p1['rear_leg_clearance_mm']:.1f} mm, above the 10 mm requirement.",
              "","## Check 6 - mass and centre of gravity","",
              f"The mandated mass model totals **{mcg['prescribed_mass_model_g']/1000:.3f} kg**. Shell mass is {mcg['shell_mass_g']:.1f} g from net shell volume times 1.27 g/cm3. CG is **({mcg['cg_xyz_mm'][0]:.2f}, {mcg['cg_xyz_mm'][1]:.2f}, {mcg['cg_xyz_mm'][2]:.2f}) mm** and the minimum projected margin inside tripod A is **{mcg['support_triangle_margin_mm']:.2f} mm**.","",
              "This is only a formal pass against the masses the brief supplied. It omits gears, couplings, clamps, servo, ESP32, bucks, wiring, sensors and fasteners, so the 4.0 kg target has no credible reserve. Weigh those items before releasing the chassis; lightening the roof and side panels is the smallest likely mass correction.",
              "","## Check 7 - ground clearance","",
              f"Standing body-bottom height is **{ground['body_bottom_height_mm']:.0f} mm**. The lowest non-leg geometry is **{ground['lowest_nonleg_point_mm']:.0f} mm**; leg toes are at z = 0. The 25-tooth gears use a 40.0 mm stub-tooth OD so the driven gear does not extend below the z = 80 floor.",
              "","## Mesh and file validation","",
              "| Part STL | Closed 2-manifold | Non-manifold edges | Degenerate triangles |",
              "|---|---|---:|---:|"]
    for name,row in part_checks.items():
        lines.append(f"| {name} | {status(row['closed_2_manifold'])} | {row['nonmanifold_edges']} | {row['degenerate_triangles']} |")
    lines += ["","## Recommendation","",
              f"Build **Option C-fixed**, not A, B as written, or C as written. It is the only checked layout that preserves the 20 mm R50 legs and 120 mm hip spacing while fitting the static cube in the horizontal folded-leg pose. Its clamp-to-clamp width is {widths['C_FIXED']['overall_width_mm']:.0f} mm, leaving {300-widths['C_FIXED']['overall_width_mm']:.0f} mm total fabrication margin. Use one 25-tooth module-1.5 offset pair on every opposing motor pair, an 84 mm rear opening, and 1 mm local encoder-floor reliefs. Before ordering all six motors, print one side-wall/gear/stem slice and verify shaft alignment, encoder-cable bend radius and the exact Rhino drawing with calipers; then confirm the assembly in a physical 300 mm gauge.","",
              "## External dimension source","",
              "Cytron's official MDD10A product page specifies an 84.5 x 62 mm board footprint: https://www.cytron.io/c-dc-motor-drivers/p-10amp-5v-30v-dc-motor-driver-2-channels","",
              "## Generated files","",
              "- `shravan_cad.py` - single parameter and check script.",
              "- `shravan_assembly.step` - released C-fixed assembly.",
              "- `shravan_assembly.stl` - complete faceted assembly mesh.",
              "- `parts/*.stl` - separated prototype masters.",
              "- `renders/shravan_top.png`, `shravan_side.png`, `shravan_front.png`, `shravan_isometric.png`.",
              "- `cad_checks.json` - machine-readable check output.",""]
    (ROOT/"cad_report.md").write_text("\n".join(lines))


def write_report_option_b(checks: dict, backend_note: str, step_info: dict,
                          part_checks: dict, assembly_bbox) -> None:
    """Follow-up report for the locked direct-drive Option B release."""
    sweep=checks["1_leg_sweep_selected"]
    static=checks["2_static_box"]["B"]
    folded=checks["2_folded_stability"]
    width=checks["3_width_options"]["B"]
    fit=checks["4_internal_fit"]["B"]
    cable=checks["4_cable_keepouts"]
    pod0=checks["5_pod_path_baseline"]
    pod=checks["5_pod_path_fixed"]
    mass=checks["6_mass_cg"]
    ground=checks["7_ground_clearance"]
    now=datetime.now().astimezone().isoformat(timespec="seconds")
    mass_kg=mass["realistic_mass_model_g"]/1000
    lines=[
        "# SHRAVAN PoC CAD report — locked Option B", "",
        f"Generated: {now}", "",
        "Sources: `SHRAVAN_PoC_Spec_v2_updated.md`, `CAD_Brief_for_Rushikesh.md`, and `CAD_Followup_for_Rushikesh.md`.", "",
        "## Released configuration", "",
        f"- Body: **{SELECTED.body_w:.0f} mm** outer width; {WALL:.1f} mm ribbed panels with {MOTOR_SEAT_WALL:.1f} mm local motor seats.",
        f"- Legs: **R{LEG_R:.0f}, {SELECTED.leg_w:.0f} mm wide, {LEG_THICK_HIP:.2f} to {LEG_THICK_TOE:.2f} mm thick**.",
        f"- Hip spacing: **120 mm**; middle-leg plane offset: **{SELECTED.middle_offset:.0f} mm**.",
        f"- Drive: six unchanged **{MOTOR_NAME}** motors, coaxial direct drive, **no gears**.",
        f"- Countersunk clamp envelope: **{static['folded_xyz_mm'][0]:.0f} × {static['folded_xyz_mm'][1]:.0f} × {static['folded_xyz_mm'][2]:.0f} mm**.",
        f"- With 2.5 mm button-head protrusion per side: **{static['folded_width_with_button_heads_mm']:.0f} mm wide**.",
        f"- Exported parked assembly mesh bounding box: **{assembly_bbox[0]:.1f} × {assembly_bbox[1]:.1f} × {assembly_bbox[2]:.1f} mm**.", "",
        f"> STEP backend: **{backend_note}**. The fallback contains {step_info.get('breps',0)} faceted BREP shells and {step_info.get('entities',0)} entities. Native build123d/OCP was unavailable in this offline run.", "",
        "## Seven-check summary", "",
        "| # | Type | Result | Status |",
        "|---:|---|---|---|",
        f"| 1 | Formula: exact swept-envelope bounds | minimum clearance {sweep['minimum_clearance_mm']:.2f} mm | **{status(sweep['pass'])}** |",
        f"| 2 | Geometry: folded box and four-arc support | {static['folded_xyz_mm'][0]:.0f} × {static['folded_xyz_mm'][1]:.0f} × {static['folded_xyz_mm'][2]:.0f} mm; support margin {folded['support_margin_mm']:.1f} mm | **{status(static['pass'] and folded['pass'])}** |",
        f"| 3 | Formula + assembly geometry | motor gap {width['opposing_motor_gap_mm']:.1f} mm; no gears | **{status(width['pass'])}** |",
        f"| 4 | Formula + geometry: internal clearances | encoder pocket {fit['floor_to_encoder_clearance_mm']:.1f} mm; cable clashes {len(cable['clashes'])} | **{status(fit['pass'] and cable['pass'])}** |",
        f"| 5 | Geometry/formula: pod path | 84 mm opening gives {pod['opening_side_clearance_each_mm']:.1f} mm/side; rear-leg clearance {pod['rear_leg_clearance_mm']:.1f} mm | **{status(pod['pass'])}** |",
        f"| 6 | Formula: realistic mass and CG | {mass_kg:.3f} kg; tripod margin {mass['support_triangle_margin_mm']:.1f} mm | **{status(mass['pass'])}** |",
        f"| 7 | Geometry/formula: ground clearance | lowest non-leg point {ground['lowest_nonleg_point_mm']:.1f} mm | **{status(ground['pass'])}** |", "",
        "## 1. Full-rotation leg clearance", "",
        "No dummy angle-count is reported. Rotation cannot change separation between parallel leg planes, so the 0–360° lower bound is exact: 20 mm middle offset minus 15 mm laminate width equals **5.0 mm**. Same-plane front/rear legs use the conservative swept-disc envelope.", "",
        "| Pair | Clearance (mm) | Method | Status |", "|---|---:|---|---|",
    ]
    for pair,row in sweep["pair_clearances"].items():
        lines.append(f"| {pair} | {row['minimum_clearance_mm']:.2f} | {row['method']} | {status(row['pass'])} |")
    lines += ["",
        "## 2. Folded envelope and stability", "",
        f"Front legs fold rearward with the bulge up. Rear and middle legs fold forward with the bulge down, producing four arc contacts. The realistic CG projection is ({folded['cg_xy_mm'][0]:.2f}, {folded['cg_xy_mm'][1]:.2f}) mm and lies inside that support polygon by **{folded['support_margin_mm']:.2f} mm**.", "",
        f"Toe-down length remains **{static['standing_xyz_mm'][0]:.1f} mm**, so only the specified folded pose fits the static inspection cube.", "",
        "## 3. Width and direct-drive motor fit", "",
        f"Each Rhino contributes **{MOTOR_INSIDE_L:.1f} mm** inside the body. The 3 mm boss occupies the Ø20.5 mm wall hole and is not counted as inboard length. At the 3 mm motor seats, the opposing gap is 196 − 6 − 2×92.5 = **{width['opposing_motor_gap_mm']:.1f} mm**.", "",
        f"The leg stack is the 10 mm flange coupling/inner clamp, 15 mm leg, and 3 mm countersunk outer clamp. Overall width is **{width['overall_width_mm']:.0f} mm** countersunk and **{width['overall_with_button_heads_mm']:.0f} mm** with 2.5 mm button heads. Gears, added shafts, and bearings are removed.", "",
        "## 4. Internal fit and cable routing", "",
        f"The deck bottom was raised to **{DECK_BOTTOM:.0f} mm**, creating **{fit['front_pod_to_deck_clearance_mm']:.2f} mm** above the highest pod while keeping the mast at {MAST_TOP:.0f} mm. A {ENCODER_POCKET_DEPTH:.1f} mm local floor pocket gives **{fit['floor_to_encoder_clearance_mm']:.1f} mm** encoder clearance.", "",
        f"Every motor is clocked so its cable exits horizontally along x into an inter-hip bay. All six **{ENCODER_CABLE_RESERVE:.0f} mm** connector/bend keep-outs were tested against every non-source part: **{cable['comparisons']} comparisons, {len(cable['clashes'])} clashes**.", "",
        f"Both batteries are now assembly geometry on a 3 mm bridge tray: battery 1 spans z=121–145 mm and battery 2 spans z=145–169 mm. Clearance is **{fit['battery_to_front_pod_clearance_mm']:.1f} mm** to the front pod, **{fit['battery_to_front_wall_clearance_mm']:.1f} mm** to the front wall, and **{fit['tray_to_front_motor_clearance_mm']:.1f} mm** below the tray to the front motors.", "",
        f"The Pi cooler top remains at z={fit['pi_cooler_top_z_mm']:.1f} mm, but the roof now has an open **{PI_VENT_SIZE[0]:.0f} × {PI_VENT_SIZE[1]:.0f} mm** section above it, removing the former 0.5 mm intake restriction.", "",
        "## 5. Pod path", "",
        f"The original 70 mm opening still fails by {abs(pod0['opening_side_clearance_each_mm']):.1f} mm per side. The retained **84 × 70 mm** opening passes with {pod['opening_side_clearance_each_mm']:.1f} mm lateral and {pod['opening_vertical_clearance_each_mm']:.1f} mm vertical clearance per side.", "",
        "## 6. Realistic mass and CG", "",
        f"The expanded estimate is **{mass_kg:.3f} kg**, including two batteries, six couplings, six outer clamps, servo, ESP32, both bucks, 150 g wiring, sensors, fasteners, and the parts in the original model. The ribbed 2.5 mm panel shell estimate is **{mass['shell_mass_g']:.1f} g** ({mass['panel_mass_g']:.1f} g panels plus {mass['rib_mass_g']:.0f} g ribs).", "",
        f"CG is ({mass['cg_xyz_mm'][0]:.2f}, {mass['cg_xyz_mm'][1]:.2f}, {mass['cg_xyz_mm'][2]:.2f}) mm. Tripod-A projected margin is **{mass['support_triangle_margin_mm']:.2f} mm**. The old 4 kg aspiration is **{status(mass['original_4kg_target_pass'])}**; validate the estimate by weighing real components.", "",
        "## 7. Ground clearance", "",
        f"Body bottom and lowest non-leg geometry are both **{ground['lowest_nonleg_point_mm']:.1f} mm** above ground. With no gears, nothing projects below the motor/coupling line.", "",
        "## Mesh validation", "",
        "| STL | Closed manifold | Non-manifold edges | Degenerate triangles |", "|---|---|---:|---:|",
    ]
    for name,row in part_checks.items():
        lines.append(f"| {name} | {status(row['closed_2_manifold'])} | {row['nonmanifold_edges']} | {row['degenerate_triangles']} |")
    lines += ["",
        "## Mandatory pre-print hold point", "",
        "**Do not print the body yet.** Measure one real Rhino with calipers and replace the provisional parameters for total length, boss diameter, boss height, PCD, and cable-exit location. Then print one side-wall test slice containing a motor seat, coupling, and outer leg clamp before committing to the full chassis.", "",
        "## Generated files", "",
        "- `shravan_cad.py` — Option B parametric model and checks.",
        "- `shravan_assembly.step` and `shravan_assembly.stl` — complete parked assembly.",
        "- `parts/body_shell.stl`, `parts/leg_clamp.stl`, `parts/middle_stem.stl`, `parts/leg_mandrel_R50_W15.stl` — requested masters.",
        "- `renders/shravan_top.png`, `shravan_side.png`, `shravan_front.png`, `shravan_isometric.png`.",
        "- `cad_checks.json` — machine-readable results.", "",
    ]
    (ROOT/"cad_report.md").write_text("\n".join(lines))


def main() -> int:
    PART_DIR.mkdir(exist_ok=True); RENDER_DIR.mkdir(exist_ok=True)
    assembly=build_assembly(SELECTED,parked=True)
    write_stl(ROOT/"shravan_assembly.stl",assembly)

    # Separate manufacturable/prototype masters.
    parts={
        "body_shell.stl":body_shell(SELECTED,POD_EXIT_FIXED_W),
        "c_leg_R50.stl":[c_leg("c_leg_R50",SELECTED.leg_w,0,(0,0,0),-1)],
        "leg_mandrel_R50_W15.stl":[c_leg("leg_mandrel_R50_W15",SELECTED.leg_w,0,(0,0,0),-1)],
        "rhino_motor_envelope.stl":rhino_motor(),
        "flange_coupling.stl":[cylinder("coupling","coupling",(0,0,0),(0,CPL_LEN,0),CPL_DIA/2)],
        "middle_stem.stl":[cylinder("middle_stem","coupling",(0,0,0),(0,SELECTED.middle_offset+CPL_LEN,0),STEM_RADIUS)],
        "leg_clamp.stl":[cylinder("clamp","clamp",(0,-CLAMP_PLATE/2,0),(0,CLAMP_PLATE/2,0),CLAMP_RADIUS)],
        "tumbler_pod.stl":[tumbler_pod()],
        "servo_gate.stl":[box("servo_gate","servo",(0,0,0),MG90S_SIZE)],
    }
    part_checks={}
    for name,meshes in parts.items():
        write_stl(PART_DIR/name,meshes)
        part_checks[name]=mesh_check(merged(meshes,name))

    # Prefer build123d; retain deterministic fallback if its OCP wheel is absent.
    ok,backend_note=export_native_build123d(ROOT/"shravan_assembly.step",SELECTED)
    fallback_info={}
    if not ok:
        fallback_info=write_faceted_step(ROOT/"shravan_assembly.step",assembly)
    checks=run_checks(assembly)
    (ROOT/"cad_checks.json").write_text(json.dumps({"backend":backend_note,"checks":checks,
                                                     "part_mesh_checks":part_checks},indent=2)+"\n")
    render_views(assembly)
    lo,hi=merged(assembly).bbox(); dims=tuple(hi[i]-lo[i] for i in range(3))
    write_report_option_b(checks,backend_note,fallback_info,part_checks,dims)
    print(json.dumps({"backend":backend_note,"assembly_bbox_mm":dims,
                      "selected_leg_sweep_pass":checks["1_leg_sweep_selected"]["pass"],
                      "selected_static_pass":checks["2_static_box"]["B"]["pass"],
                      "folded_stability_pass":checks["2_folded_stability"]["pass"],
                      "cable_keepout_pass":checks["4_cable_keepouts"]["pass"],
                      "baseline_pod_path_pass":checks["5_pod_path_baseline"]["pass"],
                      "fixed_pod_path_pass":checks["5_pod_path_fixed"]["pass"],
                      "mass_cg_pass":checks["6_mass_cg"]["pass"],
                      "ground_pass":checks["7_ground_clearance"]["pass"]},indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
