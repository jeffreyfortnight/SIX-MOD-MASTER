import unittest
from audit71 import report, window, OWNER, ALIAS
from control71 import marker, candidate


class Radio71(unittest.TestCase):
    def test_window(self):
        b=bytes.fromhex('080b000102aaaaaaaaaaa8aaaa0000769602000c0130b702000c0049cf9e81b96ba34f00000223b4020024b40200')
        self.assertEqual(window(b)['next_defB'],'0x0002b424')
        self.assertEqual(window(b)['next_wave'],'0x4fa36bb9')
        self.assertNotIn('next_wave',window(b[:32]))
        self.assertEqual(window(b[:32])['duration_ms'],169590)
        self.assertEqual(window(b[:32])['sref'],'0x0002b730')
        self.assertIn('error',window(b[:31]))

    def test_mixed(self):
        p=['INITIAL store2_ids: ours@98214:'+x for x in (OWNER,ALIAS)]
        self.assertEqual(report(p,[])['row'],'MIXED_OR_UNKNOWN')
        self.assertEqual(report(p[:1],[])['row'],'CUSTOM_ROW')
        self.assertEqual(report([],[])['row'],'NO_ROW')

    def test_filter(self):
        r=report(['PERIODIC ours deck+0x028 state=5 f94=2 id_sound=0x00217fa6 prov_ok=0(empty)'],
                 ['100\t1\ttrack_select\tstation='+x+' entries=0' for x in ('0x89290e4e','0xec536d31')])
        self.assertEqual(r['counts']['empty_select_station'],1)
        self.assertEqual(r['counts']['0x217fa6 state5_f94_2_prov1'],0)

    def test_marker(self):
        v=[0x882c8f+29,0x893f59+29]
        self.assertEqual(marker({9:v},0x882c8f,0x922e6f),{9:[0x922e8c]})
        for t in [{},{9:v,11:v},{9:v+[0x922e8c]},{9:v[::-1]}]:
            with self.assertRaises(ValueError): marker(t,0x882c8f,0x922e6f)

    def test_wrong_base(self):
        with self.assertRaises(ValueError): candidate(bytes(10))
