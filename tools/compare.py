"""Measure 2x methods on unseen source frames. Output numbers only."""

import argparse
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
from upscale import FILTER, external, neural, read_frames, restore, source_meta, twice

# Three consecutive pictures at each site. No triplet crosses a strip cut.
# Zero-based decoded indices for the transfer where disc picture 1 is frame 2.
STARTS = (615, 1780, 2277, 2422, 2996, 3183, 9484, 11804, 13090, 13262, 16784, 19273)


def images(path, exe, shift):
    select = "+".join(f"between(n\\,{i + shift}\\,{i + shift + 2})" for i in STARTS)
    data = subprocess.run(
        [
            external(exe),
            "-v",
            "error",
            "-nostdin",
            "-threads",
            "3",
            "-protocol_whitelist",
            "file",
            "-i",
            path,
            "-map",
            "0:v:0",
            "-an",
            "-vf",
            "select=" + select + "," + FILTER,
            "-fps_mode",
            "passthrough",
            "-frames:v",
            str(3 * len(STARTS)),
            "-f",
            "rawvideo",
            "pipe:1",
        ],
        stdout=subprocess.PIPE,
        check=True,
        timeout=240,
    ).stdout
    import io

    frames = list(read_frames(io.BytesIO(data)))
    if len(frames) != 3 * len(STARTS):
        raise ValueError("Make sure you have the complete recording.")
    return frames


def audit(frames, ncnn, scratch):
    results = {}
    prev = {}
    for group in range(0, len(frames), 12):
        batch = frames[group : group + 12]
        small = [cv2.resize(f, (352, 240), interpolation=cv2.INTER_AREA) for f in batch]
        guides = neural(small, ncnn, scratch) if ncnn else [None] * len(small)
        for i, (truth, low, net) in enumerate(zip(batch, small, guides, strict=True)):
            gray = cv2.cvtColor(truth, cv2.COLOR_RGB2GRAY)
            edges = np.abs(cv2.Laplacian(gray, cv2.CV_32F, ksize=3)) > 70
            methods = {"lanczos": twice(low), "faithful": restore(low)}
            if net is not None:
                methods.update(anime=net, hybrid=restore(low, net))
            for key, prediction in methods.items():
                error = prediction.astype(np.float32) - truth
                a = results.setdefault(key, {"rgb": [], "edge": [], "change": [], "psnr": []})
                a["rgb"].append(float(np.abs(error).mean()))
                if edges.any():
                    a["edge"].append(float(np.abs(error[edges]).mean()))
                if i % 3:
                    a["change"].append(float(np.abs(error - prev[key]).mean()))
                prev[key] = error
                mse = float(np.square(error).mean())
                a["psnr"].append(float(10 * np.log10(255**2 / max(mse, 1e-6))))
    return {
        m: {k: round(float(np.mean(v)), 4) if v else None for k, v in a.items()}
        for m, a in results.items()
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("video", type=Path)
    cli.add_argument("--first", type=int, default=2)
    cli.add_argument("--ffmpeg", default="ffmpeg")
    cli.add_argument("--ncnn", help="also test the model and hybrid recipes")
    cli.add_argument("--scratch", type=Path)
    args = cli.parse_args()
    source_meta(args.video)
    frames = images(args.video, args.ffmpeg, args.first - 2)
    print(
        json.dumps(
            {"pictures": len(frames), "results": audit(frames, args.ncnn, args.scratch)}, indent=2
        )
    )
