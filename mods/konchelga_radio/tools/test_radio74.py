import unittest
from types import SimpleNamespace
from radio74 import ROW, chain, compare, hits, layout, lookup


class Audit(unittest.TestCase):
    def setUp(self):
        self.raw = b'abc'+b''.join(ROW.pack(k,n,n,2048,88,2) for k,n in [(7,22),(9,7),(7,33)])
        self.phase, self.rows = layout(self.raw, [3,27])

    def test_phase(self):
        self.assertEqual(self.phase, 3)

    def test_duplicate_different_size(self):
        self.assertEqual(lookup(self.raw,self.rows,7)['candidate_count'], 2)

    def test_non_key_hits(self):
        self.assertEqual(hits(self.raw,7), [3,31,35,51])

    def test_missing(self):
        self.assertEqual(lookup(self.raw,self.rows,5)['candidate_count'], 0)

    def test_stride(self):
        with self.assertRaises(ValueError):
            layout(self.raw,[3,28])

    def test_delta(self):
        self.assertTrue(compare([(51,)],[(27,)],10,9)['same_delta'])
        self.assertFalse(compare([(51,)],[(27,)],11,9)['same_delta'])
        self.assertEqual(compare([],[],1,2), 'AMBIGUOUS_OR_MISSING')

    def test_truncated(self):
        self.assertEqual(len(layout(self.raw[:-1],[3,27])[1][7]),1)

    def test_chain(self):
        obj = SimpleNamespace(cls=12,size=21)
        meta = SimpleNamespace(objects=[obj],by_hash={42:0},obj_bytes=lambda o: b'xx'+ROW.pack(7,8,1,1,1,1)[:19])
        self.assertEqual(chain(meta,[(42,2)],(0,8,10))[1],7)
        with self.assertRaises(ValueError):
            chain(meta,[(42,2)],(0,9,10))
        with self.assertRaises(ValueError):
            chain(meta,[(42,4)],(0,8,10))


if __name__ == '__main__':
    unittest.main()
