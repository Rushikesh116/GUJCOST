"""Real-footage smoke test before starting the physical live camera."""
import argparse
import json
from pathlib import Path
import time
import cv2
import numpy as np
import mlx.core as mx
from lingbot_common import ROOT, load_model, preprocess, geometry, save_result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=int, default=8)
    args = parser.parse_args()
    model = load_model(ROOT / "lingbot-checkpoints/lingbot-map-fp16.safetensors")
    capture = cv2.VideoCapture(str(ROOT / "lingbot-map-mlx/assets/mlx_original_video.mp4"))
    frames = []
    for index in range(50):
        ok, image = capture.read()
        if not ok: break
        if index % 3 == 0:
            frames.append(preprocess(image))
            if len(frames) >= args.frames: break
    capture.release()
    if len(frames) < 4: raise RuntimeError("Real example video has too few readable frames")
    images = np.stack(frames)
    before = time.monotonic()
    predictions = model.inference_streaming(mx.array(images[None], dtype=mx.float16), num_scale_frames=4)
    mx.eval(predictions)
    elapsed = time.monotonic()-before
    points, confidence, poses, intrinsics = geometry(predictions, images)
    finite = float(np.isfinite(points).all(axis=-1).mean())
    confident = float((confidence > 1.5).mean())
    stats = {"source": "port author's real handheld clip", "frames": len(frames),
             "inference_seconds": elapsed, "peak_mlx_memory_bytes": mx.get_peak_memory(),
             "finite_fraction": finite, "confidence_above_1_5": confident, "scale_validated": False}
    if finite < .99 or confident < .1: raise RuntimeError(f"Invalid reconstruction: {stats}")
    folder = ROOT / "results" / time.strftime("lingbot-real-test-%Y%m%d-%H%M%S")
    save_result(folder, points, images, confidence, poses, intrinsics, stats)
    print(json.dumps(stats, indent=2), flush=True)


if __name__ == "__main__": main()
