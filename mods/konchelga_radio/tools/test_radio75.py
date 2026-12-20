import io
import tempfile
import unittest
from pathlib import Path
import radio75 as r


class Audit(unittest.TestCase):
    def parse(self, text):
        return r.events(io.StringIO(','.join(r.FIELDS) + '\n' + text), 10)

    def check(self, text):
        return r.assess(self.parse(text), r.KEYS[0])

    def test_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'sample'
            song = bytes(range(128))
            p.write_bytes(b'X'*13 + song*2)
            for chunk in [32, 128, 151, 512]:
                self.assertEqual(r.locate(p, song, chunk)[1], [13, 141])

    def test_reads(self):
        lines = [f'read C:\\private\\audio.rpf 0x{x:X} +0x10' for x in (0, 1, 16, 32)]
        stats = r.scan(lines, (16, 32))
        self.assertEqual(stats['first_read_lines'], [2, 3])
        self.assertNotIn('private', str(stats))

    def test_no_inference(self):
        self.assertIsNone(r.scan(['loader notification: registered'])['intersects'])
        self.assertEqual(self.check(''), 'UNKNOWN')

    def test_separate(self):
        self.assertEqual(self.check('1,register,0xb28a65e1,ok,0xfdf\n2,leaf,0xcd340973,unknown,'), 'UNKNOWN')

    def test_late(self):
        self.assertTrue(self.check('1,leaf,0xcd340973,unknown,\n2,register,0xcd340973,ok,0x1').startswith('REGISTER_ONLY_AFTER'))

    def test_failure(self):
        self.assertEqual(self.check('1,register,0xcd340973,fail,\n2,leaf,0xcd340973,fail,'), 'REPORTED_FAILURE_BEFORE_LEAF')

    def test_before(self):
        self.assertEqual(self.check('1,register,0xcd340973,ok,0x01\n2,leaf,0xcd340973,ok,0x1'), 'REPORTED_ID_BEFORE_LEAF')

    def test_id_difference(self):
        self.assertEqual(self.check('1,register,0xcd340973,ok,0x1\n2,leaf,0xcd340973,ok,0x2'), 'REVIEW_ID_DIFFERENCE')

    def test_bad_rows(self):
        for row in ['11,leaf,0xcd340973,ok,', '1,register,0xcd340973,ok,0xffffffff', '1,leaf,0xcd340973,fail,0x1', '1,leaf,0xcd340973,ok,\n1,leaf,0xcd340973,ok,']:
            with self.assertRaises(ValueError):
                self.parse(row)

    def test_multiple(self):
        self.assertEqual(self.check('1,register,0xcd340973,ok,0x1\n2,register,0xcd340973,ok,0x2\n3,leaf,0xcd340973,ok,'), 'REVIEW_MULTIPLE_REGISTRATIONS')
