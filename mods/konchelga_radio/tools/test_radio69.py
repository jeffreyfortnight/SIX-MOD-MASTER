import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import audit_run26 as a
import build_control as b


def pack(*xs):
    return struct.pack('<' + 'I' * len(xs), *xs)


def fixture(shared=False):
    track = bytes.fromhex('0faaaaaaaa0000009d07c929a67f0100a77f0100')
    data = pack(b.na.MAGIC) + track + pack(b.ROW)
    ext = bytearray(8 * (b.ROW + 1))
    for row, h in [(b.ROW, b.OLD), (b.REF, b.STOCK)]:
        ext[row*8:row*8+8] = pack(h, 2)
    rel = [24, 32] if shared else [24]
    return (pack(86, len(data)) + data + pack(4, 0, 4, 0, 2, 0x29C9079D, 4, 0x11111111, 24, 0, 0, 0, b.ROW + 1)
            + ext + pack(len(rel), *rel))


class Patch(unittest.TestCase):
    def test_alias(self):
        raw = fixture()
        out, r = b.change(raw, 'alias')
        self.assertEqual(b.na.Meta(raw).data, b.na.Meta(out).data)
        self.assertEqual(r['changed_bytes'], 4)
        self.assertEqual(r['expected_id'], '0x217fa6')

    def test_direct(self):
        raw = fixture()
        out, r = b.change(raw, 'direct')
        self.assertEqual(raw[28:], out[28:])
        self.assertEqual(r['expected_id'], '0x217037')
        self.assertEqual(r['changed_bytes'], 2)

    def test_shared(self):
        with self.assertRaisesRegex(ValueError, 'shared'):
            b.change(fixture(True), 'alias')

    def test_wrong_base(self):
        with TemporaryDirectory() as d:
            src, dst = Path(d) / 'src', Path(d) / 'dst'
            (src / b.ROOT).mkdir(parents=True)
            (src / b.MUSIC).write_bytes(fixture())
            with self.assertRaisesRegex(ValueError, 'Not v31'):
                b.build(src, dst, 'direct')
            self.assertFalse(dst.exists())


class Audit(unittest.TestCase):
    def sample(self, n=a.OFF+92, base=4096, value=None):
        good = 'in[class=8]=' + a.EXPECTED + 'ab'*7
        return (f'store1_offsets: groups=3 g0cnt={n} g0flag=1 g0base={base:#x} ours@0x922e6f:{value or good} '
                f'good4u@0x882c8f:{good} 2phones@0x893f59:{good}').lower()

    def test_null(self):
        self.assertEqual(a.store1(self.sample(base=0, value='OUT(off>=cnt)')), 'UNREADY')

    def test_boundary(self):
        self.assertEqual(a.store1(self.sample(a.OFF, value='OUT(off>=cnt)')), 'START_OUT')
        self.assertEqual(a.store1(self.sample(a.OFF+24)), 'PARTIAL')
        self.assertEqual(a.store1(self.sample(a.OFF+25)), 'MATCH25')

    def test_bytes(self):
        self.assertEqual(a.store1(self.sample().replace('76960200','77960200',1)), 'DIFFERENT')
        self.assertEqual(a.store1(self.sample(value='in-unreadable')), 'UNREADABLE')

    def test_mixed(self):
        self.assertEqual(a.audit([self.sample(), self.sample(a.OFF,value='OUT(off>=cnt)')])['coverage_only'], 'MIXED')
        self.assertEqual(a.audit([])['coverage_only'], 'UNKNOWN')

    def test_records(self):
        r = a.audit(['store2_ids: ours@98214:63f22b856f2e92000100'], ['1\t2\tkill\tstation=0xec536d31\treason=2'])
        self.assertIn('98214:hash=0x852bf263 offset=0x00922e6f flags=1', r['store2'])
        self.assertEqual(r['hooks_by_station']['0xec536d31 kill reason=2'], 1)


if __name__ == '__main__':
    unittest.main()
