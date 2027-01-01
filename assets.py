"""Local cabinet inputs. Never unpack an archive or modify the installation."""

from __future__ import annotations

import hashlib
import os
import re
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

from chips import CHIPS

HERE = Path(__file__).resolve().parent
LUA = HERE / "flight"
PARTS = ("bsg", "cabinet", "film", "glass", "hud", "letters", "pilot", "reel", "sortie", "tracks")
FIRST = 2  # zero-based frame containing disc picture 1
LAST = 20820  # last used picture in the planetary flight


class SetupError(Exception):
    """A problem the player can fix by choosing different inputs."""


def profile() -> Path:
    if os.environ.get("OGA_HOME"):
        return Path(os.environ["OGA_HOME"]).resolve()
    if sys.platform == "win32":
        home = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        home = Path.home() / "Library" / "Application Support"
    else:
        home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return home / "OpenGalacticaArcade"


def modules() -> None:
    for name in PARTS:
        if not (LUA / (name + ".lua")).is_file():
            raise SetupError(f"Missing flight/{name}.lua. Extract the entire release first.")


def read_chips(folder: Path) -> dict[str, bytes]:
    """Use the local split set or a self-contained bsgalac.zip."""
    found = {}
    for archive in ("bsgalac.zip", "firefox.zip"):
        file = folder / archive
        if not file.is_file():
            if not found:
                raise SetupError(f"Choose the roms folder containing {archive}.")
            break
        try:
            with zipfile.ZipFile(file) as z:
                for info in z.infolist():
                    name = info.filename
                    if name not in CHIPS or name in found:
                        continue
                    size, digest = CHIPS[name]
                    if info.file_size != size:
                        raise SetupError(f"{archive} contains the wrong size of {name}.")
                    data = z.read(info)
                    if hashlib.sha1(data, usedforsecurity=False).hexdigest() != digest:
                        raise SetupError(f"{name} in {archive} does not match the July set.")
                    found[name] = data
        except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
            raise SetupError(f"Cannot read {archive}. {exc}") from exc
        if len(found) == len(CHIPS):
            break
    missing = sorted(CHIPS.keys() - found.keys())
    if missing:
        raise SetupError(
            "Check bsgalac.zip and the shared Fire Fox chips in firefox.zip. "
            "Missing " + ", ".join(missing) + "."
        )
    return found


def check_disc(file: Path) -> str:
    """Check the v5 disc layout. A full content audit requires CHD tools."""
    if not file.is_file():
        raise SetupError("Build roms/bsgalac/bsgalac.chd from your own recording first.")
    size = file.stat().st_size
    bad = SetupError("Use a complete bsgalac.chd made by makedisc with 45,000 pictures.")
    with file.open("rb") as f:
        header = f.read(124)
        if len(header) != 124 or header[:8] != b"MComprHD":
            raise bad
        length, version, codec, logical, mapping, link, hunk, unit = struct.unpack_from(
            ">II16sQQQII", header, 8
        )
        if (length, version, codec[:4]) != (124, 5, b"avhu"):
            raise bad
        if not 124 <= mapping < size or not hunk or hunk != unit or logical != 90000 * unit:
            raise bad
        desc = None
        frames = None
        visited = set()
        while link:
            if link in visited or len(visited) >= 16 or not 124 <= link <= size - 16:
                raise bad
            visited.add(link)
            f.seek(link)
            tag, flags, link = struct.unpack(">4sIQ", f.read(16))
            count = flags & 0xFFFFFF
            if f.tell() + count > size:
                raise bad
            if tag == b"AVAV" and count < 512:
                desc = f.read(count).rstrip(b"\0")
            if tag == b"AVLD":
                frames = count
        if frames != 90000 * 16 or desc is None:
            raise bad
        m = re.fullmatch(
            rb"FPS:59\.9400\d\d WIDTH:(\d+) HEIGHT:(\d+) INTERLACED:1 "
            rb"CHANNELS:2 SAMPLERATE:48000",
            desc,
        )
        if not m or m.groups() not in ((b"720", b"262"), (b"1440", b"502")):
            raise bad
    return f"{m[1].decode()} by {m[2].decode()} fields, 45,000 picture layout"


def check_cabinet(folder: Path) -> str:
    exe = folder / "prototypes.exe"
    if not exe.is_file():
        raise SetupError("Choose the folder containing Red's prototypes.exe.")
    if ";" in str(folder):
        raise SetupError("The cabinet path cannot contain a semicolon.")
    return check_disc(folder / "roms" / "bsgalac" / "bsgalac.chd")


def run_cabinet(folder: Path, mouse: bool, quiet: bool, fullscreen: bool) -> int:
    """Do not load the installation's cfg, input scripts or NVRAM."""
    user = profile() / "cabinet"
    user.mkdir(parents=True, exist_ok=True)
    args = [
        folder / "prototypes.exe",
        "bsgalac",
        "-rompath",
        folder / "roms",
        "-pluginspath",
        folder / "plugins",
        "-noreadconfig",
        "-nowriteconfig",
        "-nonvram_save",
        "-skip_gameinfo",
        "-joystick",
        "-keyboardprovider",
        "win32",
        "-mouse" if mouse else "-nomouse",
        "-nofilter",
        "-autoboot_delay",
        "0",
        "-autoboot_script",
        LUA / "bsg.lua",
    ]
    for option, name in (
        ("cfg", "cfg"),
        ("nvram", "nvram"),
        ("state", "state"),
        ("snapshot", "captures"),
        ("input", "input"),
    ):
        args.extend([f"-{option}_directory", user / name])
    args.extend(
        ["-nowindow"] if fullscreen else ["-window", "-nomaximize", "-resolution", "960x720"]
    )
    if quiet:
        args.extend(["-sound", "none"])
    env = dict(os.environ, BS_BASE=LUA.as_posix(), FLIGHT_MOUSE=str(int(mouse)))
    env.pop("FLIGHT_CHECK", None)
    return subprocess.run(args, cwd=user, env=env, check=False).returncode
