"""Command line entry point. Cabinet-only play needs the standard library."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import assets


def parser():
    app = argparse.ArgumentParser(
        description="OpenGalacticaArcade | Flight Test", allow_abbrev=False
    )
    engine = app.add_mutually_exclusive_group(required=True)
    engine.add_argument("--video", type=Path, help="complete local laserdisc transfer")
    engine.add_argument("--cabinet", type=Path, help="directory containing prototypes.exe and roms")
    app.add_argument(
        "--roms", type=Path, help="folder with bsgalac.zip and firefox.zip (direct play)"
    )
    app.add_argument(
        "--first", type=int, help="zero-based frame of disc picture 1 (auto by default)"
    )
    app.add_argument(
        "--audio-ms",
        type=float,
        default=64.3,
        help="advance a late soundtrack by this many ms in direct play",
    )
    app.add_argument("--check", action="store_true", help="check local files then exit")
    app.add_argument("--quiet", action="store_true", help="disable sound")
    app.add_argument("--mouse", action="store_true", help="capture mouse for steering")
    app.add_argument("--fullscreen", action="store_true")
    return app


def main(argv=None):
    cli = parser()
    args = cli.parse_args(argv)
    if args.cabinet:
        if args.roms or args.first is not None:
            cli.error("Cabinet play uses the roms subfolder and the timing of the rebuilt disc.")
        args.cabinet = args.cabinet.resolve()
        args.roms = args.cabinet / "roms"
    elif not args.roms:
        cli.error("Select the folder with the game chips using --roms.")
    if not -500 <= args.audio_ms <= 500:
        cli.error("--audio-ms must be between -500 and 500.")
    assets.modules()
    chips = assets.read_chips(args.roms.resolve())
    print(f"Verified {len(chips)} chips from the July cabinet set.", flush=True)
    if args.cabinet:
        print(assets.check_cabinet(args.cabinet), flush=True)
        if args.check:
            return 0
        return assets.run_cabinet(args.cabinet, args.mouse, args.quiet, args.fullscreen)

    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    from deck import inspect
    from player import play

    video = inspect(args.video.resolve(), args.first)
    print(video.description, flush=True)
    if args.check:
        from engine import Flight, controls

        flight = Flight(chips)
        flight.tick(controls())
        if not flight.signs["A"].count("2") or flight.game.mode != "menu":
            raise assets.SetupError("Could not prepare the character data.")
        print("Display and flight rules ready.")
        return 0
    return play(video, chips, args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ImportError as exc:
        sys.exit(f"Install the direct player dependencies from requirements.txt. {exc}")
    except (assets.SetupError, OSError, ValueError) as exc:
        sys.exit(str(exc))
