"""Frame sources: Pi camera (picamera2) on the robot, webcam / video / image on a laptop."""
from pathlib import Path

import cv2


def open_source(spec: str, width: int = 640, height: int = 480):
    """spec: 'pi' for the Pi camera, a digit for a webcam index, or a video/image path.
    Returns a callable that gives the next BGR frame, or None at the end."""
    if spec == "pi":
        from picamera2 import Picamera2  # only on the Raspberry Pi
        cam = Picamera2()
        cam.configure(cam.create_video_configuration(main={"size": (width, height), "format": "RGB888"}))
        cam.start()
        return cam.capture_array  # RGB888 in picamera2 is BGR byte order, which OpenCV expects

    path = Path(spec)
    if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}:
        img = cv2.imread(str(path))
        if img is None:
            raise SystemExit(f"Cannot read image {spec}")
        return lambda: img.copy()

    cap = cv2.VideoCapture(int(spec) if spec.isdigit() else str(path))
    if not cap.isOpened():
        raise SystemExit(f"Cannot open camera/video {spec}")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    def read():
        ok, frame = cap.read()
        return frame if ok else None
    return read
