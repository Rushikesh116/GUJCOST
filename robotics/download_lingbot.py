"""Resumable, verified range download of the FP16 tensor-only checkpoint."""
import concurrent.futures
import hashlib
import os
from pathlib import Path
import time
import urllib.request

ROOT = Path(__file__).resolve().parent / "lingbot-checkpoints"
URL = "https://huggingface.co/uqer1244/mlx_lingbot-map/resolve/main/lingbot-map-fp16.safetensors"
EXPECTED_SHA256 = "6d66f50720c578aaf492c3597f364e5621e5c47ac00ce2b4474f01a58daeb850"
CHUNK = 16 * 1024**2


def main():
    import json
    import struct
    # The safetensors header defines the exact file length; use the header already
    # inspected from this same file to avoid assuming its rounded advertised size.
    header = (ROOT / "fp16-header.bin").read_bytes()
    length = struct.unpack("<Q", header[:8])[0]
    metadata = json.loads(header[8:8+length])
    size = length + 8 + max(v["data_offsets"][1] for v in metadata.values() if isinstance(v, dict))
    parts = ROOT / "fp16-parts"
    parts.mkdir(parents=True, exist_ok=True)

    def fetch(index):
        start, end = index * CHUNK, min((index+1)*CHUNK, size)-1
        target = parts / f"{index:04d}.part"
        if target.exists() and target.stat().st_size == end-start+1: return target
        for attempt in range(5):
            try:
                partial = target.with_suffix(".tmp")
                have = partial.stat().st_size if partial.exists() else 0
                if have == end-start+1:
                    os.replace(partial, target)
                    return target
                offset = start + have
                request = urllib.request.Request(URL + f"?download=true&range_part={index}&offset={offset}", headers={"Range": f"bytes={offset}-{end}", "User-Agent": "GUJCOST-local-model-test"})
                with urllib.request.urlopen(request, timeout=90) as response:
                    if response.status != 206 or response.headers.get("Content-Range") != f"bytes {offset}-{end}/{size}":
                        raise RuntimeError(f"Unexpected range response: {response.status}, {response.headers.get('Content-Range')}")
                    with partial.open("ab") as out:
                        while block := response.read(1024**2): out.write(block)
                if target.with_suffix(".tmp").stat().st_size != end-start+1: raise RuntimeError("Truncated chunk")
                os.replace(target.with_suffix(".tmp"), target)
                return target
            except Exception:
                if attempt == 4: raise
                time.sleep(attempt+1)

    count = (size+CHUNK-1)//CHUNK
    print(f"Downloading {size/1024**3:.2f} GiB in {count} verified ranges", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        futures = [pool.submit(fetch, index) for index in range(count)]
        for finished, future in enumerate(concurrent.futures.as_completed(futures), 1):
            future.result()
            print(f"Completed {finished}/{count} chunks", flush=True)
    final = ROOT / "lingbot-map-fp16.safetensors"
    digest = hashlib.sha256()
    with final.with_suffix(".assembling").open("wb") as out:
        for index in range(count):
            with (parts / f"{index:04d}.part").open("rb") as source:
                while block := source.read(1024**2): digest.update(block); out.write(block)
    if digest.hexdigest() != EXPECTED_SHA256: raise RuntimeError("Checkpoint SHA-256 mismatch")
    os.replace(final.with_suffix(".assembling"), final)
    print(f"SHA-256 verified: {final}", flush=True)


if __name__ == "__main__": main()
