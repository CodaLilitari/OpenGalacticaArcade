"""Compare the two cabinets' type references without exporting any graphics."""

from __future__ import annotations

import argparse
from pathlib import Path
from zipfile import BadZipFile, ZipFile


def read(path: Path, chip: str, size: int) -> bytes:
    with ZipFile(path) as game:
        item = game.getinfo(chip)
        if item.file_size != size:
            raise ValueError(f"Unexpected size of {chip}.")
        return game.read(item)


def message(chip: bytes, at: int) -> str:
    """An address here refers to the first letter, after any positioning bytes."""
    out = []
    for b in chip[at : at + 40]:
        if not 32 <= (b & 127) <= 126:
            raise ValueError(f"Unexpected character in the label at {at:#06x}.")
        out.append(chr(b & 127))
        if b & 128:
            return "".join(out)
    raise ValueError(f"Unterminated label at {at:#06x}.")


def compare(july: bytes, reference: bytes) -> bool:
    ok = True
    for name, a, b in (
        ("Mission select", 0x030A, 0x0B99),
        ("Trigger prompt", 0x05CE, 0x0E07),
        ("Initials, line 1", 0x0637, 0x0E66),
        ("Initials, line 2", 0x0643, 0x0E70),
    ):
        left, right = message(july, a), message(reference, b)
        print(
            f"{name:18} {a:#06x} / {b:#06x}  {left!r}  {'match' if left == right else 'different'}"
        )
        ok &= left == right
    length = 6 * (ord("Z") - ord("0") + 1)
    pairs = zip(july[0x12D9 : 0x12D9 + length], reference[0x1C8F : 0x1C8F + length], strict=True)
    same = sum(x == y for x, y in pairs)
    print(f"Tile references    0x12d9 / 0x1c8f  {same}/{length} bytes match")
    return ok and same == length


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roms", type=Path, help="folder holding bsgalac.zip and firefox.zip")
    args = parser.parse_args()
    try:
        july = read(args.roms / "bsgalac.zip", "bsg_6b.bin", 16384)
        reference = read(args.roms / "firefox.zip", "136026.211", 16384)
        return 0 if compare(july, reference) else 1
    except (BadZipFile, KeyError, OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"Cannot compare sets. {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
