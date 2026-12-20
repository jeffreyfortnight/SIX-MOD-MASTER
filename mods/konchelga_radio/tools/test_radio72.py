import unittest
from types import SimpleNamespace as NS
import radio72 as r


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r.verify_files()
        cls.a=r.analyze(*[(r.RUN/'slices'/n).read_text(encoding='utf-8-sig').splitlines() for n in ('probe.log','hooks.log')])
        cls.g={g['setup']['line']:g for g in cls.a['generations']}

    def test_row(self):
        self.assertEqual(self.a['audit']['row'],'CUSTOM_ROW')
        self.assertEqual(self.a['music_entries'],{'1':39,'2':44})

    def test_reuse(self):
        self.assertEqual(self.g[68]['end'],['reuse',240])
        self.assertEqual(self.g[240]['select']['line'],239)
        self.assertEqual(self.g[240]['end'],['kill',2686])

    def test_owner(self):
        samples=self.g[240]['samples']
        self.assertEqual((samples[0]['line'],samples[-1]['line']),(781,9997))
        self.assertEqual({(int(d['id_sound'],16),d['f94'],d['prov_ok']) for d in samples},{(0x217fa6,'0','0(empty)')})

    def test_stock(self):
        g=self.g[265]
        self.assertIsNone(g['select'])
        self.assertEqual(g['end'],['kill',6131])
        self.assertTrue(any(d['line']==10156 and d['prov_ok']=='1' for d in g['samples']))

    def test_bank(self):
        w=[v for k,v in self.a['audit']['windows'].items() if k.startswith('ours@')]
        self.assertEqual(len(w),1)
        self.assertEqual((w[0]['count'],w[0]['next_bank']),(292,'0xffffffff'))
        self.assertNotIn('next_wave',w[0])


class Safety(unittest.TestCase):
    def test_non_unique(self):
        gs=[dict(events=[dict(fields=dict(obj='00ac',handle='1'))]) for _ in range(2)]
        r.correlate(gs,[dict(deck='0xac',handle='0x01')])
        self.assertFalse(any(g['samples'] for g in gs))

    def test_invalid_handle(self):
        self.assertIsNone(r.key(dict(handle='0xffff'),'deck'))

    def test_target(self):
        s=NS(cls=8,size=25,off=0x922e6f)
        l=NS(cls=12,size=21,off=s.off+25)
        s.b=bytes(15)+r.na.p32(196341)+bytes(2)+r.na.p32(198193)
        l.b=bytes(2)+r.na.p32(0xcd340973)+r.na.p32(0xd7082b91)+bytes(11)
        m=NS(objects=[s,l],by_hash={r.OLD:0,0x3a80d69f:1},obj_bytes=lambda x:x.b)
        refs={198193:(0x3a80d69f,2)}
        self.assertEqual(len(r.resolve(m,refs)),46)
        l.off+=1
        with self.assertRaises(ValueError): r.resolve(m,refs)
        with self.assertRaises(ValueError): r.resolve(m,{198193:(0x3a80d69f,1)})
