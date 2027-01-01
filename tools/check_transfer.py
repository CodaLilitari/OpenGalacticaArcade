"""Compare a full interleaved transfer and a local 2x export. Output numbers only."""

import argparse
import hashlib
import json
from fractions import Fraction
from itertools import zip_longest
from pathlib import Path

import av
import cv2
import numpy as np

from upscale import source_meta


def samples(path, audio, *, enlarged=False):
    """Yield pictures in presentation order. Hash the first sound track as we go."""
    with av.open(str(path), options={"protocol_whitelist": "file"}) as film:
        video = film.streams.video[0]
        if enlarged and video.sample_aspect_ratio != Fraction(10, 11):
            raise ValueError("Expected 10:11 samples in the 4:3 export.")
        video.thread_count = 2
        video.thread_type = "AUTO"
        streams = [video]
        if film.streams.audio:
            streams.append(film.streams.audio[0])
        for packet in film.demux(*streams):
            if packet.stream.index != video.index:
                if packet.size:
                    if packet.pts is None:
                        raise ValueError("Audio packet without a presentation time.")
                    digest = hashlib.sha256(bytes(packet)).digest()
                    audio.append((packet.pts * packet.time_base, packet.size, digest))
                continue
            # Decode the empty flush packet too, including the final B-frames.
            for frame in packet.decode():
                if frame.is_corrupt or frame.pts is None:
                    raise ValueError("Corrupt or untimed picture.")
                if frame.format.name != "yuv420p" or frame.color_range != 1 or frame.colorspace != 1:
                    raise ValueError("This luma comparison requires limited-range BT.709 yuv420p.")
                plane = frame.planes[0]
                pixels = np.ndarray(
                    (frame.height, frame.width), np.uint8, buffer=plane, strides=(plane.line_size, 1)
                )
                grid = cv2.resize(pixels, (64, 48), interpolation=cv2.INTER_AREA)
                yield frame.pts * video.time_base, grid.astype(np.int16), (frame.width, frame.height)


def compare(original, export):
    if original.samefile(export):
        raise ValueError("Choose two different files.")
    for path in (original, export):
        source_meta(path)
    a, b, errors = [], [], []
    maximum_drift = Fraction(0)
    left, right = samples(original, a), samples(export, b, enlarged=True)
    try:
        for i, (source, result) in enumerate(zip_longest(left, right)):
            if source is None or result is None:
                raise ValueError(f"Picture counts differ at zero-based frame {i}.")
            if result[2] != (1408, 960):
                raise ValueError("Expected a 1408 by 960 export.")
            maximum_drift = max(maximum_drift, abs(source[0] - result[0]))
            errors.append(float(np.abs(source[1] - result[1]).mean()))
    finally:
        left.close()
        right.close()
    if not errors:
        raise ValueError("No pictures decoded.")
    return {
        "picture_pairs": len(errors),
        "picture_times_identical": maximum_drift == 0,
        "maximum_picture_drift_ms": round(float(1000 * maximum_drift), 6),
        "audio_packets": [len(a), len(b)],
        "audio_times_identical": len(a) == len(b) and all(x[0] == y[0] for x, y in zip(a, b)),
        "audio_payloads_identical": len(a) == len(b) and all(x[1:] == y[1:] for x, y in zip(a, b)),
        "mean_absolute_luma_error": round(float(np.mean(errors)), 6),
        "worst_frame_index": int(np.argmax(errors)),
        "worst_mean_luma_error": round(max(errors), 6),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original", type=Path)
    cli.add_argument("export", type=Path)
    args = cli.parse_args()
    try:
        report = compare(args.original, args.export)
    except (OSError, ValueError, av.error.FFmpegError) as exc:
        cli.exit(1, f"Comparison stopped. {exc}\n")
    print(json.dumps(report, indent=2))
    if not all(report[k] for k in report if k.endswith("_identical")):
        cli.exit(2, "Check the differences in the report before using this copy.\n")
