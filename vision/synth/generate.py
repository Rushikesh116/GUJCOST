"""Synthetic dataset: colour-coded dummies in rubble, seen from SHRAVAN's mast camera.

We don't know what the Robofest dummies look like, so every scene is randomised over the
things that matter to a colour detector:
  - dummy shape: lying or sitting mannequin, cylinder, box, cone, or a neutral body with a
    coloured vest/band ("colour tag")
  - dummy colour: red, green, blue, yellow, orange, magenta, each with hue/saturation/
    brightness jitter and random gloss (paint highlights)
  - rubble: bricks, concrete, wood, broken blocks on a speckled floor
  - lighting: 1-2 lights, direction, intensity, warm/cool tint, ambient level, shadows
  - camera: height 0.26-0.30 m, tilt 9-15 deg down, OV5647 field of view
  - camera effects: white balance error, noise, blur, vignetting, JPEG compression
  - pods (orange tumblers) and decoys (coloured non-dummy objects: bags, cones, buckets)

Each image comes with exact labels from MuJoCo's segmentation render: a bounding box per
dummy, its colour, type, distance, and how much of it is visible (a second render with the
rubble hidden gives the unoccluded size).

    vision/.venv/bin/python vision/synth/generate.py --n 800 --seed 1 --out vision/synth/data/test
    vision/.venv/bin/python vision/synth/generate.py --n 60 --seed 9001 --out vision/synth/data/calib

Output: images/*.jpg, masks/*.png (instance id per pixel), labels/*.txt (YOLO: class cx cy w h,
class 0 = dummy), meta.jsonl (everything else).
"""
from __future__ import annotations

import argparse
import colorsys
import json
import math
from pathlib import Path

import cv2
import mujoco
import numpy as np

W, H = 640, 480
VFOV = 41.4  # OV5647

# Hue (degrees, HSV 0-360) of each dummy colour family.
PALETTE = {"red": 0, "orange": 25, "yellow": 55, "green": 125, "blue": 220, "magenta": 305}
DUMMY_TYPES = ["lying", "sitting", "cylinder", "box", "cone", "tag_vest"]


def hsv_rgb(h_deg, s, v):
    return colorsys.hsv_to_rgb((h_deg % 360) / 360.0, s, v)


def rgb3(c):
    return f"{c[0]:.3f} {c[1]:.3f} {c[2]:.3f}"


def rgba(c, a=1.0):
    return f"{rgb3(c)} {a}"


class Scene:
    """Builds one random MJCF scene and remembers which geoms belong to which labelled object."""

    def __init__(self, rng: np.random.Generator):
        self.rng = rng
        self.assets, self.bodies = [], []
        self.objects = []      # dicts: kind (dummy/pod/decoy), colour, type, dist, geoms (names)
        self.n_geom = 0
        self.n_mat = 0

    # ---------------------------------------------------------------- helpers
    def material(self, rgb, gloss=None):
        r = self.rng
        name = f"m{self.n_mat}"
        self.n_mat += 1
        gloss = r.uniform(0, 0.6) if gloss is None else gloss
        self.assets.append(f'<material name="{name}" rgba="{rgba(rgb)}" specular="{gloss:.2f}" shininess="{r.uniform(.1, .8):.2f}"/>')
        return name

    def geom(self, body: list, group: int, **attrs):
        name = f"g{self.n_geom}"
        self.n_geom += 1
        a = " ".join(f'{k}="{v}"' for k, v in attrs.items())
        body.append(f'<geom name="{name}" group="{group}" {a}/>')
        return name

    def open_body(self, x, y, z, yaw, roll=0.0, pitch=0.0):
        return [f'<body pos="{x:.3f} {y:.3f} {z:.3f}" euler="{roll:.3f} {pitch:.3f} {yaw:.3f}">']

    def close_body(self, body):
        body.append("</body>")
        self.bodies.append("\n".join(body))

    def in_view_xy(self, dmin, dmax, margin=1.0):
        """Random ground point at distance dmin..dmax inside the horizontal field of view."""
        hfov = 2 * math.degrees(math.atan(math.tan(math.radians(VFOV / 2)) * W / H))
        for _ in range(100):   # stay inside the arena walls
            d = self.rng.uniform(dmin, dmax)
            a = math.radians(self.rng.uniform(-hfov / 2, hfov / 2) * margin)
            x, y = d * math.cos(a), d * math.sin(a)
            if x < self.fx - 0.15 and abs(y) < self.sy - 0.15:
                break
        return x, y, d

    def dummy_colour(self, family):
        r = self.rng
        h = PALETTE[family] + r.uniform(-8, 8)
        s = r.uniform(0.55, 1.0)
        v = r.uniform(0.45, 1.0)
        return hsv_rgb(h, s, v)

    # ---------------------------------------------------------------- content
    def floor(self):
        r = self.rng
        base = r.uniform(0.25, 0.6)
        tint = r.uniform(-0.04, 0.06, 3)  # greys to dusty browns
        c1 = np.clip(base + tint, 0, 1)
        c2 = np.clip(c1 * r.uniform(0.6, 0.9), 0, 1)
        self.assets.append(f'<texture name="floortex" type="2d" builtin="flat" mark="random" random="{r.uniform(.2, .6):.2f}" '
                           f'rgb1="{rgb3(c1)}" rgb2="{rgb3(c2)}" markrgb="{rgb3(c2 * .7)}" width="512" height="512"/>')
        self.assets.append(f'<material name="floormat" texture="floortex" texrepeat="{r.uniform(4, 12):.1f} {r.uniform(4, 12):.1f}" specular="0.05"/>')
        # Arena boundary walls (>= 4 x 4 m arena, robot somewhere inside it) and a hall behind them.
        wall = np.clip(r.uniform(0.45, 0.9) + r.uniform(-0.04, 0.04, 3), 0, 1)
        self.assets.append(f'<material name="wallmat" rgba="{rgba(wall)}" specular="0.05"/>')
        self.assets.append(f'<texture name="sky" type="skybox" builtin="gradient" rgb1="{rgb3(wall * .8)}" rgb2="{rgb3(wall * .35)}" width="64" height="64"/>')
        fx, sy, wh = r.uniform(2.8, 4.5), r.uniform(1.5, 2.5), r.uniform(0.3, 0.6)
        self.fx, self.sy = fx, sy
        walls = (f'<geom name="wall_f" type="box" pos="{fx:.2f} 0 {wh:.2f}" size=".02 4 {wh:.2f}" material="wallmat" group="1"/>'
                 f'<geom name="wall_l" type="box" pos="0 {sy:.2f} {wh:.2f}" size="5 .02 {wh:.2f}" material="wallmat" group="1"/>'
                 f'<geom name="wall_r" type="box" pos="0 {-sy:.2f} {wh:.2f}" size="5 .02 {wh:.2f}" material="wallmat" group="1"/>')
        return '<geom name="floor" type="plane" size="6 6 .1" material="floormat" group="1"/>' + walls

    def rubble(self):
        r = self.rng
        for _ in range(int(r.integers(12, 45))):
            x, y, _ = self.in_view_xy(0.35, 4.0, margin=1.3)
            kind = r.choice(["brick", "brick", "concrete", "wood", "block"])
            if kind == "brick":
                size = np.array([0.095, 0.045, 0.035]) * r.uniform(0.8, 1.2)
                rgb = hsv_rgb(r.uniform(5, 28), r.uniform(0.3, 0.65), r.uniform(0.3, 0.7))
            elif kind == "concrete":
                size = r.uniform([0.04, 0.04, 0.02], [0.15, 0.12, 0.08])
                g = r.uniform(0.35, 0.75)
                rgb = np.clip(g + r.uniform(-0.03, 0.03, 3), 0, 1)
            elif kind == "wood":
                size = r.uniform([0.10, 0.02, 0.01], [0.30, 0.05, 0.03])
                rgb = hsv_rgb(r.uniform(22, 40), r.uniform(0.3, 0.6), r.uniform(0.35, 0.75))
            else:
                size = r.uniform([0.03, 0.03, 0.03], [0.10, 0.10, 0.10])
                rgb = hsv_rgb(r.uniform(0, 60), r.uniform(0.0, 0.3), r.uniform(0.2, 0.8))
            z = size[2] + (r.uniform(0, 0.06) if r.random() < 0.25 else 0)   # some stacked/propped
            b = self.open_body(x, y, z, r.uniform(0, math.pi), r.uniform(-.3, .3) * (r.random() < .3), r.uniform(-.3, .3) * (r.random() < .3))
            self.geom(b, 1, type="box", size=f"{size[0]:.3f} {size[1]:.3f} {size[2]:.3f}", material=self.material(rgb, gloss=r.uniform(0, .15)))
            self.close_body(b)

    def dummy(self, family, dtype):
        r = self.rng
        x, y, dist = self.in_view_xy(0.45, 3.5)
        col = self.material(self.dummy_colour(family))
        names = []
        s = r.uniform(0.7, 1.4)   # overall scale: dummy ~0.2-0.5 m
        yaw = r.uniform(0, 2 * math.pi)
        if dtype in ("lying", "tag_vest"):
            neutral = self.material(hsv_rgb(r.uniform(15, 35), r.uniform(0.15, 0.45), r.uniform(0.5, 0.9)))  # skin/cloth
            body_mat = neutral if dtype == "tag_vest" else col
            b = self.open_body(x, y, 0.035 * s, yaw)
            names.append(self.geom(b, 2, type="capsule", fromto=f"{-.08*s:.3f} 0 0 {.08*s:.3f} 0 0", size=f"{.035*s:.3f}", material=col))   # torso / vest
            names.append(self.geom(b, 2, type="sphere", pos=f"{.14*s:.3f} 0 {.005*s:.3f}", size=f"{.03*s:.3f}", material=body_mat if dtype == "tag_vest" else col))
            for side in (-1, 1):
                names.append(self.geom(b, 2, type="capsule", fromto=f"{.06*s:.3f} {side*.045*s:.3f} 0 {-.04*s:.3f} {side*.09*s:.3f} 0", size=f"{.013*s:.3f}", material=body_mat))
                names.append(self.geom(b, 2, type="capsule", fromto=f"{-.09*s:.3f} {side*.02*s:.3f} 0 {-.24*s:.3f} {side*.04*s:.3f} 0", size=f"{.018*s:.3f}", material=body_mat))
        elif dtype == "sitting":
            b = self.open_body(x, y, 0.0, yaw)
            names.append(self.geom(b, 2, type="capsule", fromto=f"0 0 {.07*s:.3f} 0 0 {.18*s:.3f}", size=f"{.04*s:.3f}", material=col))
            names.append(self.geom(b, 2, type="sphere", pos=f"0 0 {.25*s:.3f}", size=f"{.032*s:.3f}", material=col))
            for side in (-1, 1):
                names.append(self.geom(b, 2, type="capsule", fromto=f"0 {side*.03*s:.3f} {.04*s:.3f} {.15*s:.3f} {side*.04*s:.3f} {.02*s:.3f}", size=f"{.018*s:.3f}", material=col))
                names.append(self.geom(b, 2, type="capsule", fromto=f"0 {side*.05*s:.3f} {.17*s:.3f} {.08*s:.3f} {side*.06*s:.3f} {.08*s:.3f}", size=f"{.012*s:.3f}", material=col))
        elif dtype == "cylinder":
            hh = .1 * s
            b = self.open_body(x, y, hh, yaw)
            names.append(self.geom(b, 2, type="cylinder", size=f"{.05*s:.3f} {hh:.3f}", material=col))
        elif dtype == "box":
            sz = np.array([.08, .06, .10]) * s
            b = self.open_body(x, y, sz[2], yaw)
            names.append(self.geom(b, 2, type="box", size=f"{sz[0]:.3f} {sz[1]:.3f} {sz[2]:.3f}", material=col))
        else:  # cone-like: stacked shrinking cylinders
            b = self.open_body(x, y, 0, yaw)
            for i in range(4):
                rr = (.07 - .015 * i) * s
                names.append(self.geom(b, 2, type="cylinder", pos=f"0 0 {(.03 + .06*i)*s:.3f}", size=f"{rr:.3f} {.03*s:.3f}", material=col))
        self.close_body(b)
        self.objects.append({"kind": "dummy", "colour": family, "type": dtype, "dist": round(dist, 3), "scale": round(s, 2), "geoms": names})

    def pod(self):
        r = self.rng
        x, y, dist = self.in_view_xy(0.4, 2.5)
        col = self.material(hsv_rgb(25 + r.uniform(-5, 5), r.uniform(.85, 1), r.uniform(.8, 1)), gloss=.3)
        b = self.open_body(x, y, .03, r.uniform(0, math.pi), math.pi / 2 * (r.random() < .5))
        names = [self.geom(b, 2, type="cylinder", size=".03 .04", material=col)]
        self.close_body(b)
        self.objects.append({"kind": "pod", "colour": "orange", "type": "pod", "dist": round(dist, 3), "geoms": names})

    def decoy(self):
        """Coloured things that are NOT victims: a bag, a bucket, a traffic cone, a tarp."""
        r = self.rng
        fam = r.choice(list(PALETTE))
        x, y, dist = self.in_view_xy(0.5, 3.5)
        col = self.material(self.dummy_colour(fam))
        kind = r.choice(["bag", "bucket", "tarp"])
        if kind == "bag":
            sz = r.uniform([.06, .04, .03], [.15, .10, .08])
            b = self.open_body(x, y, sz[2], r.uniform(0, math.pi))
            names = [self.geom(b, 2, type="ellipsoid", size=f"{sz[0]:.3f} {sz[1]:.3f} {sz[2]:.3f}", material=col)]
        elif kind == "bucket":
            b = self.open_body(x, y, .08, 0)
            names = [self.geom(b, 2, type="cylinder", size=".07 .08", material=col)]
        else:
            b = self.open_body(x, y, .003, r.uniform(0, math.pi))
            names = [self.geom(b, 2, type="box", size=f"{r.uniform(.1, .3):.3f} {r.uniform(.1, .25):.3f} .003", material=col)]
        self.close_body(b)
        self.objects.append({"kind": "decoy", "colour": fam, "type": kind, "dist": round(dist, 3), "geoms": names})

    def lights(self):
        r = self.rng
        warm = r.uniform(-1, 1)   # -1 cool (LED/daylight) .. +1 warm (tungsten)
        tint = np.array([1 + .15 * warm, 1, 1 - .25 * warm]) if warm > 0 else np.array([1 + .1 * warm, 1, 1 - .1 * warm])
        out = []
        for i in range(int(r.integers(1, 3))):
            inten = r.uniform(0.55, 1.15) / (1 + i)
            d = np.array([r.uniform(-1, 1), r.uniform(-1, 1), -r.uniform(0.4, 1.0)])
            d /= np.linalg.norm(d)
            out.append(f'<light directional="true" castshadow="true" pos="0 0 4" dir="{d[0]:.2f} {d[1]:.2f} {d[2]:.2f}" diffuse="{rgb3(np.clip(tint * inten, 0, 1))}" specular="0.2 0.2 0.2"/>')
        amb = r.uniform(0.15, 0.45)
        return out, amb, float(warm)

    def build(self, n_dummies, n_pods, n_decoys):
        r = self.rng
        floor = self.floor()
        self.rubble()
        for _ in range(n_dummies):
            self.dummy(r.choice(list(PALETTE)), r.choice(DUMMY_TYPES))
        for _ in range(n_pods):
            self.pod()
        for _ in range(n_decoys):
            self.decoy()
        lights, amb, warm = self.lights()
        cam_h, tilt = r.uniform(0.26, 0.30), math.radians(r.uniform(9, 15))
        up = (math.sin(tilt), 0, math.cos(tilt))
        xml = f"""<mujoco><visual><headlight ambient="{amb:.2f} {amb:.2f} {amb:.2f}" diffuse="0 0 0" specular="0 0 0"/>
<quality shadowsize="4096"/><global offwidth="{W}" offheight="{H}"/></visual>
<asset>{''.join(self.assets)}</asset><worldbody>{floor}{''.join(lights)}
<camera name="cam" pos="0 0 {cam_h:.3f}" xyaxes="0 -1 0 {up[0]:.4f} 0 {up[2]:.4f}" fovy="{VFOV}"/>
{''.join(self.bodies)}</worldbody></mujoco>"""
        info = {"cam_h": round(cam_h, 3), "tilt_deg": round(math.degrees(tilt), 2), "ambient": round(amb, 2), "warm": round(warm, 2), "n_lights": len(lights)}
        return xml, info


def camera_effects(img, rng):
    """Approximate a cheap CMOS camera: white balance error, vignetting, blur, noise, JPEG."""
    f = img.astype(np.float32)
    f *= rng.uniform(0.9, 1.1, 3)                         # white balance error
    f *= rng.uniform(0.8, 1.2)                            # exposure error
    yy, xx = np.mgrid[0:H, 0:W]
    rr = ((xx - W / 2) ** 2 + (yy - H / 2) ** 2) / ((W / 2) ** 2 + (H / 2) ** 2)
    f *= (1 - rng.uniform(0.1, 0.35) * rr)[..., None]     # vignetting
    if rng.random() < 0.3:                                # motion blur (robot walking)
        k = int(rng.integers(3, 9))
        kern = np.zeros((k, k), np.float32)
        kern[k // 2, :] = 1 / k
        f = cv2.filter2D(f, -1, cv2.warpAffine(kern, cv2.getRotationMatrix2D((k / 2, k / 2), rng.uniform(0, 180), 1), (k, k)))
    elif rng.random() < 0.4:
        f = cv2.GaussianBlur(f, (0, 0), rng.uniform(0.5, 1.2))
    f += rng.normal(0, rng.uniform(2, 8), f.shape)        # sensor noise
    out = np.clip(f, 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, int(rng.integers(60, 95))])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def render_one(idx, rng, out: Path):
    scene = Scene(rng)
    n_d = int(rng.choice([0, 1, 1, 2, 2, 3]))          # ~1/6 of images have no dummy (false-alarm test)
    xml, info = scene.build(n_d, int(rng.choice([0, 0, 1, 2])), int(rng.choice([0, 0, 0, 1])))
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    with mujoco.Renderer(model, H, W) as r:
        r.update_scene(data, "cam")
        rgb = r.render()
        r.enable_segmentation_rendering()
        r.update_scene(data, "cam")
        seg = r.render()[..., 0]
        opt = mujoco.MjvOption()
        opt.geomgroup[1] = 0                             # hide floor + rubble: unoccluded silhouettes
        r.update_scene(data, "cam", scene_option=opt)
        seg_free = r.render()[..., 0]

    gid = {mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, g): None for o in scene.objects for g in o["geoms"]}
    inst = np.zeros((H, W), np.uint8)                    # 0 = background, k = object k (1-based)
    labels, metas = [], []
    for k, o in enumerate(scene.objects, start=1):
        ids = [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, g) for g in o["geoms"]]
        vis = np.isin(seg, ids)
        full = int(np.isin(seg_free, ids).sum())
        inst[vis] = k
        n = int(vis.sum())
        entry = {k2: v for k2, v in o.items() if k2 != "geoms"} | {"id": k, "px": n, "visible_frac": round(n / full, 3) if full else 0.0}
        if n:
            ys, xs = np.nonzero(vis)
            x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
            entry["bbox"] = [x0, y0, x1 - x0, y1 - y0]
            if o["kind"] == "dummy":
                labels.append(f"0 {(x0 + x1) / 2 / W:.5f} {(y0 + y1) / 2 / H:.5f} {(x1 - x0) / W:.5f} {(y1 - y0) / H:.5f}")
        metas.append(entry)
    del gid

    img = camera_effects(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), rng)
    name = f"{idx:05d}"
    cv2.imwrite(str(out / "images" / f"{name}.jpg"), img)
    cv2.imwrite(str(out / "masks" / f"{name}.png"), inst)
    (out / "labels" / f"{name}.txt").write_text("\n".join(labels) + ("\n" if labels else ""))
    return {"image": name, **info, "objects": metas}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=str(Path(__file__).with_name("data") / "test"))
    args = ap.parse_args()
    out = Path(args.out)
    for sub in ("images", "masks", "labels"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)
    with open(out / "meta.jsonl", "w") as f:
        for i in range(args.n):
            f.write(json.dumps(render_one(i, rng, out)) + "\n")
            if (i + 1) % 50 == 0:
                print(f"{i + 1}/{args.n}", flush=True)
    print(f"Wrote {args.n} images to {out}")


if __name__ == "__main__":
    main()
