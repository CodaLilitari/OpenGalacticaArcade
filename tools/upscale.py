"""Optional local video processing. Preserve picture order, frame rate and audio."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import av
import cv2
import numpy as np

cv2.setNumThreads(2)
SOURCE_ROOT = Path(__file__).resolve().parents[1]
# Keep dim stars above black in the YUV to RGB conversion. Apply once, before
# the 2x filters. compare.py uses this same path to prepare its references.
FILTER = "scale=704:480:flags=lanczos+accurate_rnd+full_chroma_int,format=rgb24"
FORMAT = "30000/1001"
MODEL = "realesr-animevideov3"


def twice(a, mode=cv2.INTER_LANCZOS4):
    return cv2.resize(a, (2 * a.shape[1], 2 * a.shape[0]), interpolation=mode)


def restore(frame, model=None):
    """2x in RGB. One back projection keeps the observed low frequencies."""
    smooth = twice(frame)
    candidate = smooth.astype(np.float32)
    if model is not None:
        if model.shape != smooth.shape:
            raise ValueError("The selected model did not return a 2x picture.")
        # Limit the model to edges. Leave flat space, faint stars and the
        # recorded black level alone. Large disagreements reduce its vote.
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        activity = cv2.dilate(gray, None) - cv2.erode(gray, None)
        activity = twice(activity, cv2.INTER_LINEAR).astype(np.float32)
        residual = cv2.cvtColor(cv2.absdiff(smooth, model), cv2.COLOR_RGB2GRAY)
        error = cv2.blur(residual.astype(np.float32), (5, 5))
        weight = 0.40 * np.minimum(1, activity / 65) / (1 + error / 30)
        candidate += (model.astype(np.float32) - candidate) * weight[..., None]
    reduced = cv2.resize(candidate, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_AREA)
    candidate += twice(frame.astype(np.float32) - reduced, cv2.INTER_CUBIC)
    # Reuse the working surface instead of allocating two more full RGB
    # float buffers for every picture.
    np.rint(candidate, out=candidate)
    np.clip(candidate, 0, 255, out=candidate)
    return candidate.astype(np.uint8)


def external(path: str) -> Path:
    found = shutil.which(path)
    if not found:
        raise ValueError(f"Program not found: {path}")
    return Path(found).resolve()


def outside(path):
    p = Path(path).resolve()
    if p == SOURCE_ROOT or SOURCE_ROOT in p.parents:
        raise ValueError("Keep media and scratch directories outside the project.")
    return p


def neural(frames, executable, scratch=None):
    """Small, isolated batches. Never scan a source directory for pictures."""
    exe = external(str(executable))
    models = exe.parent / "models"
    if not all((models / (MODEL + "-x2." + suffix)).is_file() for suffix in ("bin", "param")):
        raise ValueError(
            "Put the animevideov3 x2 model pair in models next to the NCNN executable."
        )
    if scratch:
        scratch = outside(scratch)
    with TemporaryDirectory(prefix="oga-batch-", dir=scratch) as tmp:
        directory = outside(tmp)
        src, dst = directory / "src", directory / "dst"
        src.mkdir()
        dst.mkdir()
        for i, frame in enumerate(frames):
            encoded = cv2.imencode(
                ".png", cv2.cvtColor(frame, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_PNG_COMPRESSION, 1]
            )
            if not encoded[0]:
                raise RuntimeError("Cannot prepare an input frame.")
            (src / f"{i:03d}.png").write_bytes(encoded[1].tobytes())
        subprocess.run(
            [exe, "-i", src, "-o", dst, "-m", models, "-n", MODEL, "-s", "2", "-f", "png"],
            cwd=exe.parent,
            check=True,
            stdout=subprocess.DEVNULL,
            timeout=1800,
        )
        for i, frame in enumerate(frames):
            raw = (dst / f"{i:03d}.png").read_bytes()
            bgr = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
            if bgr is None or bgr.shape[:2] != (2 * frame.shape[0], 2 * frame.shape[1]):
                raise ValueError(f"Unexpected model output for picture {i}.")
            yield cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def read_frames(pipe):
    count = 704 * 480 * 3
    while True:
        raw = pipe.read(count)
        if not raw:
            return
        if len(raw) != count:
            raise ValueError("Short video frame from FFmpeg.")
        yield np.frombuffer(raw, np.uint8).reshape(480, 704, 3)


def run_batch(batch, mode, ncnn, scratch):
    if mode == "faithful":
        for f in batch:
            yield restore(f)
    elif mode == "lanczos":
        for f in batch:
            yield twice(f)
    else:
        for f, m in zip(batch, neural(batch, ncnn, scratch), strict=True):
            yield restore(f, m) if mode == "hybrid" else m


def source_meta(path):
    if not path.is_file() or path.suffix.lower() not in (".mp4", ".mov", ".mkv", ".m4v"):
        raise ValueError("Provide a local MP4, MOV, MKV or M4V recording.")
    with av.open(str(path), options={"protocol_whitelist": "file"}) as video:
        if not video.streams.video:
            raise ValueError("The selected file has no video track.")
        v = video.streams.video[0]
        if not v.average_rate or abs(float(v.average_rate) - 30000 / 1001) > 0.006:
            raise ValueError("Expected a progressive 30000/1001 recording.")
        origin = (v.start_time or 0) * v.time_base
        # Some partial remuxes report 29.97 yet omit a late B-frame. Check
        # the actual display order before committing to an expensive export.
        stamps = sorted(p.pts for p in video.demux(v) if p.pts is not None)
        if not stamps:
            raise ValueError("No timestamped video pictures found.")
        for i, stamp in enumerate(stamps):
            if abs((stamp * v.time_base - origin) * Fraction(30000, 1001) - i) > 0.12:
                raise ValueError(
                    f"Nonuniform source timestamps near frame {i}. Use an uncut transfer."
                )
        return float(origin), bool(video.streams.audio)


def stop(proc):
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def process(args):
    ff = external(args.ffmpeg)
    src = args.video.resolve()
    dst = outside(args.output)
    if dst.exists() or dst.suffix.lower() not in (".mkv", ".mp4"):
        raise ValueError("Choose a new MP4 or MKV output path. Existing files are never replaced.")
    if args.start < 0 or args.count < 0 or (args.start and not args.count):
        raise ValueError("For a silent preview, give a nonnegative --start and a positive --count.")
    if not 1 <= args.batch <= 64 or not 0 <= args.crf <= 28:
        raise ValueError("Choose 1 to 64 batch frames and CRF from 0 to 28.")
    if args.reserve_mib < 192:
        raise ValueError("Keep at least 192 MiB in reserve.")

    def check_space():
        if shutil.disk_usage(dst.parent).free < args.reserve_mib * 1024 * 1024:
            raise OSError(f"Under {args.reserve_mib} MiB free on the output drive.")

    check_space()
    first, audio = source_meta(src)
    # A preview is for comparison, never for use in a cabinet.
    flags = [ff, "-v", "error", "-nostdin", "-threads", "3"]
    selection = (
        f"trim=start_frame={args.start}:end_frame={args.start + args.count}," if args.count else ""
    )
    incoming = flags + [
        "-protocol_whitelist",
        "file",
        "-i",
        src,
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        selection + FILTER,
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    with TemporaryDirectory(prefix="oga-export-", dir=dst.parent) as tmp:
        stage = Path(tmp) / dst.name
        outgoing = flags + [
            "-n",
            "-copyts",
            "-itsoffset",
            str(0 if args.count else first),
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            "1408x960",
            "-framerate",
            FORMAT,
            "-i",
            "pipe:0",
        ]
        if audio and not args.count:
            outgoing += [
                "-protocol_whitelist",
                "file",
                "-i",
                src,
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:a",
                "copy",
            ]
        else:
            outgoing += ["-map", "0:v:0", "-an"]
        outgoing += [
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-threads",
            "4",
            "-g",
            "60",
            "-crf",
            str(args.crf),
            "-fps_mode",
            "passthrough",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=10/11",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
        ]
        if dst.suffix.lower() == ".mp4":
            outgoing += ["-movie_timescale", "30000", "-video_track_timescale", "30000"]
        outgoing += [stage]
        dec = enc = None
        total = 0
        try:
            dec = subprocess.Popen(incoming, stdout=subprocess.PIPE)
            enc = subprocess.Popen(outgoing, stdin=subprocess.PIPE)
            batch = []

            def emit():
                for picture in run_batch(batch, args.mode, args.ncnn, args.scratch):
                    enc.stdin.write(memoryview(picture).cast("B"))
                batch.clear()

            for image in read_frames(dec.stdout):
                if total % 60 == 0:
                    check_space()
                batch.append(image)
                total += 1
                if len(batch) >= args.batch:
                    emit()
                if total % 300 == 0:
                    print(f"Read {total} pictures", flush=True)
            if batch:
                emit()
            dec.stdout.close()
            enc.stdin.close()
            if dec.wait(timeout=60) or enc.wait(timeout=120) or total == 0:
                raise RuntimeError("FFmpeg failed or the requested interval was empty.")
        finally:
            stop(dec)
            stop(enc)
        if args.count and total != args.count:
            raise ValueError("Preview extends past the end of the recording.")
        with av.open(str(stage)) as video:
            v = video.streams.video[0]
            pts = sorted(p.pts for p in video.demux(v) if p.pts is not None)
            count = len(pts)
            if count != total or (v.width, v.height) != (1408, 960):
                raise RuntimeError("Encoded picture count or dimensions changed.")
            origin = 0 if args.count else first
            if any(
                abs((float(p * v.time_base) - origin) * 30000 / 1001 - i) > 0.12
                for i, p in enumerate(pts)
            ):
                raise RuntimeError(
                    "Encoded timestamps changed. Check the recording's starting time."
                )
            if (audio and not args.count) != bool(video.streams.audio):
                raise RuntimeError("Unexpected audio stream count.")
        # Atomically publish a complete file without overwriting a race winner.
        if sys.platform == "win32":
            stage.rename(dst)
        else:
            os.link(stage, dst)
    print(f"Saved {total} frames, 1408 by 960. {dst}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("video", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument(
        "--mode", choices=("faithful", "hybrid", "anime", "lanczos"), default="faithful"
    )
    cli.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg executable with libx264")
    cli.add_argument("--ncnn", default="realesrgan-ncnn-vulkan")
    cli.add_argument("--scratch", type=Path, help="external temporary storage for model batches")
    cli.add_argument("--batch", type=int, default=24)
    cli.add_argument(
        "--reserve-mib",
        type=int,
        default=192,
        help="stop if output drive free space falls below this",
    )
    cli.add_argument("--crf", type=int, default=15)
    cli.add_argument(
        "--start", type=int, default=0, help="first zero-based frame of a silent preview"
    )
    cli.add_argument(
        "--count", type=int, default=0, help="preview length in pictures (0 for the whole film)"
    )
    try:
        process(cli.parse_args())
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        cli.exit(1, f"Export stopped. {exc}\n")


if __name__ == "__main__":
    main()
