# LingBot-Map MLX live-camera experiment

This is a work in progress, not a verified live mapper yet. The unofficial
LingBot-Map v1 MLX port is at `lingbot-map-mlx/` (commit
`c2e0cf04072afa1c817755f1d665e71349d0a32d`). It is separate from LingBot-Map 2.0.

The local Python 3.14 environment reuses the Mac's Homebrew MLX installation;
the model checkpoint is a third-party FP16 conversion. The model downloader
resumes saved chunks in `lingbot-checkpoints/fp16-parts/`, then verifies the
SHA-256 published for that checkpoint before installing it. Both the checksum
and model source are in `download_lingbot.py`. A matching hash verifies the
download, not the correctness of the third-party model conversion.

To resume an interrupted download from the project directory:

```bash
python3 robotics/download_lingbot.py
```

If dependencies did not finish installing, retry:

```bash
UV_CACHE_DIR="$PWD/robotics/.uv-cache" UV_HTTP_TIMEOUT=180 uv pip install \
  --python robotics/lingbot-env314/bin/python 'viser>=0.2.23' einops tqdm
```

After download and dependencies finish, validate on the port author's example
video before using the camera:

```bash
robotics/lingbot-env314/bin/python robotics/test_lingbot.py
```

The numerical smoke test checks finite geometry and confidence; its output is
not ground-truth accuracy validation. To try the experimental live frontend:

```bash
./robotics/run-lingbot-live.command
```

The live frontend needs macOS camera permission. When the preview says ready,
press Space and slowly move the camera through a static, well-lit scene. It
captures a maximum of 20 processed frames and serves the viewer on
`http://127.0.0.1:8081`. It stores local frames and the resulting point cloud
under `results/`. Press Q to stop capture and Ctrl+C in Terminal to close the
viewer. This experimental frontend has not yet been tested end-to-end, and
performance and map scale are unverified.
