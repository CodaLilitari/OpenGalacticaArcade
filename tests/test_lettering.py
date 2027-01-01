"""Exercise the comparison with invented labels and tile numbers only."""

import io
import unittest
from contextlib import redirect_stdout

from tools.lettering import compare, table


def fixture(entry, start, labels):
    chip = bytearray(16384)
    for i, operand in ((3, 32), (7, 91), (11, 32), (13, 32), (18, 6)):
        chip[entry + i] = operand
    chip[entry + 15 : entry + 17] = (start + 0xC000).to_bytes(2, "big")
    for i, pos in enumerate(labels):
        chip[pos] = (ord("A") + i) | 128
    for code in range(32, 91):
        pos = start + 6 * (code - 32)
        chip[pos : pos + 6] = bytes([48 if code == 79 else code] * 6)
    return chip


class LetteringTest(unittest.TestCase):
    def setUp(self):
        # Deliberately relocate both tables. The routine must supply the address.
        self.first = fixture(0x0F33, 0x2400, [0x030A, 0x05CE, 0x0637, 0x0643])
        self.second = fixture(0x172F, 0x2600, [0x0B99, 0x0E07, 0x0E66, 0x0E70])

    def matches(self):
        with redirect_stdout(io.StringIO()):
            return compare(bytes(self.first), bytes(self.second))

    def test_both_ends_and_punctuation(self):
        self.assertTrue(self.matches())
        for offset in (0, 95, 353):
            with self.subTest(offset=offset):
                self.first[0x2400 + offset] ^= 1
                self.assertFalse(self.matches())
                self.first[0x2400 + offset] ^= 1
        self.first[0x2400 + 354] ^= 1
        self.assertTrue(self.matches())

    def test_identical_tables_still_need_matching_zero_and_o(self):
        for start, chip in ((0x2400, self.first), (0x2600, self.second)):
            chip[start + 6 * (ord("O") - 32)] ^= 1
        self.assertFalse(self.matches())

    def test_message_mismatch(self):
        self.first[0x030A] ^= 1
        self.assertFalse(self.matches())

    def test_filled_table_is_not_a_match(self):
        for start, chip in ((0x2400, self.first), (0x2600, self.second)):
            chip[start : start + 354] = bytes(354)
        self.assertFalse(self.matches())

    def test_bad_bounds_and_stride(self):
        with self.assertRaises(ValueError):
            table(bytes(self.first[:0x2400 + 353]), 0x0F33)
        for i in (3, 7, 11, 13, 18):
            with self.subTest(operand=i):
                self.first[0x0F33 + i] ^= 1
                with self.assertRaises(ValueError):
                    table(bytes(self.first), 0x0F33)
                self.first[0x0F33 + i] ^= 1
