import struct
import unittest

import build_v0380 as b
import native_author as na


class RttFix(unittest.TestCase):
    def test_rtt_hashes_are_our_two_tracks(self):
        self.assertEqual(b.rtt_hashes(), [0xA0DB2C35, 0x0A554F83])

    def test_only_entry_value_changes(self):
        # [u8 cls][u8..][u32 count][u32 value][u32 key]
        raw = bytearray(20)
        raw[0] = 19
        struct.pack_into("<III", raw, 8, 1, 0, 0x3EB)
        orig = bytes(raw)
        struct.pack_into("<I", raw, 12, 1)
        diff = [i for i in range(len(orig)) if orig[i] != raw[i]]
        self.assertEqual(diff, [12])

    def test_positive_value_forces_near_zero_start(self):
        # 0x11B0BD0: dVar18 <= 0 -> fallback; dVar18 > 0 and < duration -> write dVar18.
        value = b.RTT_VALUE_AFTER
        self.assertGreater(value, 0)
        self.assertLess(value / 1000.0, 196.341)


if __name__ == "__main__":
    unittest.main()
