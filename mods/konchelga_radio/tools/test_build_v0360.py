import struct
import unittest
from unittest.mock import patch
from pathlib import Path
import build_v0360 as b
import native_author as na

PAYLOAD = b'\xAA\xBB\xCC\xDD\x11\x22\x33\x44'


def synthetic(count=2):
    data = struct.pack('<I', na.MAGIC) + b'\x00' * 12
    t0 = struct.pack('<II', 4, 0)
    t1 = struct.pack('<II', 4 + len(PAYLOAD), count) + PAYLOAD
    index = struct.pack('<I', 1) + struct.pack('<II', 0x1234, 0)
    raw = struct.pack('<II', 166, len(data)) + data + t0 + t1 + index
    index_at = len(raw) - 12
    return raw, index_at


class Bump(unittest.TestCase):
    def test_bump_changes_only_count(self):
        raw, index_at = synthetic(2)
        with patch.multiple(b, EXPECT_LEN0=4, EXPECT_COUNT0=0, EXPECT_LEN1=4 + len(PAYLOAD),
                            EXPECT_COUNT1=2, EXPECT_INDEX_AT=index_at):
            t = b.table1(raw)
            self.assertEqual(t['count'], 2)
            self.assertEqual(t['index_at'], index_at)
            out = b.bump(raw)
        self.assertEqual(len(out), len(raw))
        diff = [i for i in range(len(raw)) if raw[i] != out[i]]
        self.assertEqual(diff, [t['count_off']])
        self.assertEqual(struct.unpack_from('<I', out, t['count_off'])[0], 3)
        self.assertEqual(out[t['count_off'] + 4:], raw[t['count_off'] + 4:])

    def test_wrong_shape_refused(self):
        raw, index_at = synthetic(2)
        with patch.multiple(b, EXPECT_LEN0=4, EXPECT_COUNT0=0, EXPECT_LEN1=4 + len(PAYLOAD),
                            EXPECT_COUNT1=7, EXPECT_INDEX_AT=index_at):
            with self.assertRaises(na.NativeError):
                b.table1(raw)

    def test_wrong_index_at_refused(self):
        raw, index_at = synthetic(2)
        with patch.multiple(b, EXPECT_LEN0=4, EXPECT_COUNT0=0, EXPECT_LEN1=4 + len(PAYLOAD),
                            EXPECT_COUNT1=2, EXPECT_INDEX_AT=index_at + 4):
            with self.assertRaises(na.NativeError):
                b.table1(raw)


class RealStaging(unittest.TestCase):
    def test_v035_staging_count(self):
        p = Path(__file__).resolve().parents[3] / 'work/session76/staging-v0.35.0/audio.rpf/core.metadata.rpf/eea904bacae41bbe'
        if not p.is_file():
            self.skipTest('v0.35.0 staging not built')
        raw = p.read_bytes()
        t = b.table1(raw)
        self.assertEqual(t['count'], 4990)
        self.assertEqual(t['count_off'], 9588023)
        out = b.bump(raw)
        self.assertEqual(struct.unpack_from('<I', out, 9588023)[0], 4991)


if __name__ == '__main__':
    unittest.main()
