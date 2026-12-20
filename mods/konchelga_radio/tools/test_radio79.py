import unittest
import radio79 as r

LINES = [
    'INITIAL regstore: idx=0 store=0x108772de0 groups=3 g0[flag=1 cnt=112077 arr=0x10ddda640] g1[flag=1 cnt=115 arr=0x12a8d32d0] g2[flag=1 cnt=7166 arr=0x12bbdcf50]',
    'INITIAL regstore: idx=1 store=0x10876fca0 groups=11 g0[flag=1 cnt=198195 arr=0x10b4e13f0]',
    'INITIAL store0: store=0x108772de0 groups=3 g0flag=1 g0cnt=112077 g0arr=0x10ddda640',
    'INITIAL store0_row: 0 a0da88ee0d3899000000',
    'INITIAL store0_row: 112076 cccdb372f8bcbb000000',
    'INITIAL store0_key: good4u key=0x819ecf49 absent scanned=112077',
    'INITIAL store0_key: new key=0x4309e344 row=4990 e51964325c6299010000',
]


class Smoke(unittest.TestCase):
    def test_parse_regstore_and_store0(self):
        d = r.parse(LINES)
        self.assertEqual(d['stores'][0]['groups'], 3)
        self.assertEqual(d['stores'][0]['head'][0], dict(index=0, flag=1, count=112077, arr='0x10ddda640'))
        self.assertEqual(d['stores'][1]['head'][0]['count'], 198195)
        self.assertEqual(d['store0']['count'], 112077)
        self.assertEqual(d['rows'][0], 'a0da88ee0d3899000000')
        self.assertEqual(d['rows'][112076], 'cccdb372f8bcbb000000')
        self.assertFalse(d['keys']['good4u']['found'])
        self.assertEqual(d['keys']['good4u']['scanned'], 112077)
        self.assertTrue(d['keys']['new']['found'])
        self.assertEqual(d['keys']['new']['row'], 4990)
        self.assertEqual(d['keys']['new']['record'], 'e51964325c6299010000')

    def test_verdict(self):
        self.assertEqual(r.verdict(r.parse(LINES)), 'KEYS_IN_STORE0:new')
        absent = r.parse(LINES[:6])
        self.assertEqual(r.verdict(absent), 'KEYS_ABSENT_STORE0_NOT_CONTAINER_TABLE')
        self.assertEqual(r.verdict(r.parse([])), 'NO_STORE0')

    def test_count_matches_container_size_but_keys_absent(self):
        lines = [
            'INITIAL store0: store=0x1 groups=1 g0flag=1 g0cnt=4990 g0arr=0x2',
            'INITIAL store0_key: new key=0x4309e344 absent scanned=4990',
        ]
        self.assertEqual(r.verdict(r.parse(lines)), 'COUNT_MATCHES_CONTAINERS_BUT_KEYS_ABSENT')


if __name__ == '__main__':
    unittest.main()
