"""Local FP16 loader and geometry helpers for the unofficial LingBot MLX port."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "lingbot-map-mlx"))
import numpy as np
import mlx.core as mx
from mlx.utils import tree_flatten
from lingbot_map_mlx.models.gct_stream import GCTStream
from lingbot_map_mlx.load_weights import _map_key
from lingbot_map_mlx.utils.pose_enc import pose_encoding_to_extri_intri


def load_model(weights):
    mx.set_cache_limit(512 * 1024**2)
    model = GCTStream(
        img_size=518, patch_size=14, embed_dim=1024,
        enable_camera=True, enable_depth=True, enable_point=False,
        enable_local_point=False, kv_cache_sliding_window=20,
        kv_cache_scale_frames=4, camera_num_iterations=1,
        enable_3d_rope=True, enable_camera_3d_rope=True, max_frame_num=1024,
    )
    model.eval()
    tensors = mx.load(str(weights))
    expected = dict(tree_flatten(model.parameters()))
    mapped = {_map_key(k): v for k, v in tensors.items() if _map_key(k) in expected}
    missing = sorted(set(expected) - set(mapped))
    wrong = [(k, tuple(v.shape), tuple(expected[k].shape)) for k, v in mapped.items() if v.shape != expected[k].shape]
    if missing or wrong:
        raise RuntimeError(f"Incompatible checkpoint: missing={missing[:12]}, wrong_shapes={wrong[:12]}")
    model.load_weights(list(mapped.items()), strict=True)
    mx.eval(model.parameters())
    print(f"Loaded and checked {len(mapped)} tensors; Metal GPU={mx.metal.is_available()}", flush=True)
    return model


def preprocess(bgr, image_size=518):
    import cv2
    h, w = bgr.shape[:2]
    scale = image_size / max(h, w)
    target = (max(14, int(w * scale) // 14 * 14), max(14, int(h * scale) // 14 * 14))
    rgb = cv2.cvtColor(cv2.resize(bgr, target, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
    return rgb.astype(np.float16) / np.float16(255)


def geometry(predictions, images):
    """Match the upstream demo's pose inversion followed by viewer unprojection."""
    h, w = images.shape[1:3]
    raw_poses, intrinsics = pose_encoding_to_extri_intri(predictions["pose_enc"], image_size_hw=(h, w))
    poses = np.array(raw_poses[0], dtype=np.float32)
    intrinsics = np.array(intrinsics[0], dtype=np.float32)
    depths = np.array(predictions["depth"][0], dtype=np.float32).reshape(-1, h, w)
    confidence = np.array(predictions["depth_conf"][0], dtype=np.float32).reshape(-1, h, w)
    u, v = np.meshgrid(np.arange(w), np.arange(h))
    points = []
    for depth, pose, intrinsic in zip(depths, poses, intrinsics):
        camera = np.stack(((u-intrinsic[0,2])*depth/intrinsic[0,0],
                           (v-intrinsic[1,2])*depth/intrinsic[1,1], depth), axis=-1)
        points.append(camera @ pose[:3,:3].T + pose[:3,3])
    return np.asarray(points, dtype=np.float32), confidence, poses, intrinsics


def save_result(folder, points, colors, confidence, poses, intrinsics, stats):
    import json
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(folder / "reconstruction.npz", points=points, colors=colors,
                        confidence=confidence, poses=poses, intrinsics=intrinsics)
    (folder / "metrics.json").write_text(json.dumps(stats, indent=2))
    selected = np.isfinite(points).all(axis=-1) & np.isfinite(confidence) & (confidence > 1.5)
    xyz, rgb = points[selected], (np.clip(colors[selected], 0, 1)*255).astype(np.uint8)
    packed = np.empty(len(xyz), dtype=[("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("r", "u1"), ("g", "u1"), ("b", "u1")])
    for index, name in enumerate(("x", "y", "z")): packed[name] = xyz[:, index]
    for index, name in enumerate(("r", "g", "b")): packed[name] = rgb[:, index]
    with (folder / "dense-map.ply").open("wb") as out:
        out.write((f"ply\nformat binary_little_endian 1.0\ncomment Learned geometry; scale not validated\nelement vertex {len(xyz)}\n"
                   "property float x\nproperty float y\nproperty float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n").encode())
        packed.tofile(out)
    print(f"Saved {len(xyz):,} coloured points to {folder}", flush=True)
