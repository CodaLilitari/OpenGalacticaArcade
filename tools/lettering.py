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


def table(chip: bytes, entry: int) -> tuple[int, bytes]:
    """Read the operands of the known 6809 large-character routine."""
    code = chip[entry : entry + 19]
    if len(code) != 19:
        raise ValueError(f"Missing character routine at {entry:#06x}.")
    low, stop = code[3], code[7]  # Two CMPA instructions, upper bound excluded.
    fallback, base = code[11], code[13]  # LDA and SUBA
    address = int.from_bytes(code[15:17], "big")  # LDX
    stride = code[18]  # LDB before MUL
    if not (low == fallback == base == ord(" ") and stop == ord("Z") + 1 and stride == 6):
        raise ValueError(f"Unexpected character range or stride at {entry:#06x}.")
    start = address - 0xC000
    end = start + (stop - low) * stride
    if not 0 <= start < end <= len(chip):
        raise ValueError(f"Character table at {address:#06x} falls outside the chip.")
    return start, chip[start:end]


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
    a, first = table(july, 0x0F33)
    b, second = table(reference, 0x172F)
    same = sum(x == y for x, y in zip(first, second, strict=True))
    print(f"Space through Z    {a:#06x} / {b:#06x}  {same}/{len(first)} bytes match")
    for name, data in (("July", first), ("Fire Fox", second)):
        rows = {chr(32 + i // 6): data[i : i + 6] for i in range(0, len(data), 6)}
        shared = rows["0"] == rows["O"] != rows[" "]
        distinct = rows["1"] != rows["I"]
        print(f"{name:18} 0 and O share a nonblank entry: {shared}. 1 and I differ: {distinct}.")
        ok &= shared and distinct
    return ok and same == len(first)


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
