import unittest
import radio78 as r

OURS = 'INITIAL store1_full: ours@0x922e6f:in[class=8]=080b000102aaaaaaaaaaa8aaaa0000f5fe02000c01310613000c00ffffffff912b08d700000223b4120024b41200'
GOOD = 'INITIAL store1_full: good4u@0x882c8f:in[class=8]=080b000102aaaaaaaaaaa8aaaa0000769602000c0130b712000c00de090000b96ba34f00000223b4120024b41200'
F1901 = 'INITIAL store1_full: f1901@0x882787:in[class=8]=080b000102aaaaaaaaaaa8aaaa0000f5fe02000c01310613000c00de0900008c21bbbd00000223b4120024b41200'
BM = ['INITIAL bankmap: nbuckets=512 ptr=0x10a000000']
K_GOOD = 'INITIAL bankmap_key: good4u key=0x819ecf49 found handle=0x09de bucket=157 slot=14 probes=0 size=2908736 loaded=2908736 header=2048 group=0x2df83b87 flag=2'
K_OURS = 'INITIAL bankmap_key: ours key=0xcd340973 notfound bucket=436 h2=0x47 empty_seen=true probes=0'
K_NEW = 'INITIAL bankmap_key: new key=0x4309e344 notfound bucket=305 h2=0x78 empty_seen=true probes=0'


class Smoke(unittest.TestCase):
    def test_bankmap_parse(self):
        b = r.parse_bankmap(BM + [K_GOOD, K_OURS, K_NEW])
        self.assertEqual(b['table'], {'nbuckets': 512, 'ptr': '0x10a000000'})
        self.assertTrue(b['keys']['good4u']['found'])
        self.assertEqual(b['keys']['good4u']['handle'], 0x9de)
        self.assertEqual(b['keys']['good4u']['size'], 2908736)
        self.assertFalse(b['keys']['ours']['found'])
        self.assertEqual(b['keys']['new']['h2'], 0x78)
        self.assertTrue(b['keys']['new']['empty_seen'])

    def test_windows_and_cross_check(self):
        lines = [OURS, GOOD, GOOD, F1901]
        w = r.parse_windows(lines)
        self.assertEqual(next(iter(w['ours'].values()))['next_bank'], '0xffffffff')
        self.assertEqual(w['good4u'][next(iter(w['good4u']))]['count'], 2)
        self.assertEqual(w['good4u'][next(iter(w['good4u']))]['next_bank'], '0x000009de')
        b = r.parse_bankmap(BM + [K_GOOD, K_OURS])
        cc = r.cross_check(b, w)
        self.assertTrue(cc['good4u']['matches_handle'])
        self.assertFalse(cc['2phones']['map_found'])
        self.assertEqual(cc['ours']['observed_banks'], ['0xffffffff'])
        self.assertNotIn('matches_handle', cc['ours'])

    def test_analyze_without_hooks_reports_unavailable(self):
        data = r.analyze([OURS, GOOD] + BM + [K_GOOD], ['nothing'])
        self.assertTrue(data['status'].startswith('HOOKS_UNAVAILABLE'))
        self.assertEqual(data['ours_banks'], ['0xffffffff'])

    def test_analyze_rejects_garbage_window(self):
        self.assertEqual(r.parse_windows(['store1_full: ours@0x922e6f:in[class=8]=00' * 1]), {})


if __name__ == '__main__':
    unittest.main()
