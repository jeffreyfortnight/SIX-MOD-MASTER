import unittest
import radio73 as r


class Smoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r.base.verify_files()
        cls.p,cls.h=[(r.base.RUN/'slices'/n).read_text(encoding='utf-8-sig').splitlines() for n in ('probe.log','hooks.log')]
        # Synthetic tail, not game evidence
        cls.line='INITIAL store1_full: ours@0x922e6f:in[class=8]=080b000102aaaaaaaaaaa8aaaa0000f5fe02000c01310613000c00ffffffff912b08d70000000100000002000000'

    def test_run28(self):
        a=r.inspect(self.p,self.h)
        self.assertEqual(a['status'],'INCOMPLETE_46')
        self.assertEqual(a['all_slots']['0x217fa6 samples'],174)
        self.assertEqual(a['all_slots']['0x217b3a state5_f94_2_prov1'],207)
        self.assertEqual(a['candidates'][0]['matched'],60)
        self.assertEqual(a['candidates'][0]['joint_valid'],0)

    def test_full(self):
        groups,bad=r.windows([self.line]*2,None)
        self.assertFalse(bad)
        x=groups['ours'][0]
        self.assertEqual((x['count'],x['next_wave'],x['next_defA'],x['next_defB']),(2,'0xd7082b91','0x00000001','0x00000002'))
        self.assertEqual(r.windows([self.line],dict(x,sref='0x0'))[0]['ours'][0]['changed_vs_disk'],['sref'])

    def test_reject(self):
        self.assertEqual(r.windows([self.line[:-2],self.line.replace('922e','922f'),self.line.replace('0c00ff','0d00ff')],None)[1],[1,2,3])

    def test_mixed(self):
        for p,h in ((self.p*2,self.h),(self.p,self.h*2),([],self.h)):
            with self.assertRaises(ValueError):
                r.inspect(p,h)

    def test_transitions(self):
        self.assertEqual(len(r.windows([self.line,self.line[:-2]+'11'],None)[0]['ours']),2)
