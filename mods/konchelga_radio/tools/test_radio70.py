import unittest
import struct
from radio70 import census, arrays, rewrite
from timeline70 import analyze


class TestRadio70(unittest.TestCase):
    def setUp(self):
        self.s=list(range(100,10100,100)); self.l=[x+25 for x in self.s]
        self.t={0:[x+29 for x in self.s],404:[x+10 for x in self.l]}

    def plan(self):return census(self.t,self.s,self.l,11000,11025)

    def test_file_offsets(self):
        r=self.plan(); self.assertEqual(r['blockers'],[]); self.assertEqual(r['append'],{0:[11029],404:[11035]})

    def test_data_offsets(self):
        self.t[0]=[x+21 for x in self.s]; self.assertEqual(self.plan()['append'][0],[11021])

    def test_partial(self):
        self.t[0].pop(); self.assertTrue(self.plan()['blockers'])

    def test_absent(self):
        del self.t[404]; self.assertTrue(self.plan()['blockers'])

    def test_ambiguous(self):
        self.t[808]=self.t[0]; self.assertTrue(self.plan()['blockers'])

    def test_duplicate(self):
        self.t[0].append(self.t[0][-1]); self.assertTrue(self.plan()['blockers'])

    def test_short_tail(self):
        with self.assertRaises(ValueError):arrays(b'\1\0\0\0',0,1)

    def test_preserve_refs(self):
        b=struct.pack('<7I',1,7,1,1234,2,1,9); t=arrays(b,8,1)
        out=rewrite(b,t,{0:[8],20:[10]}); self.assertEqual(out,struct.pack('<9I',2,7,8,1,1234,2,2,9,10))
        self.assertEqual(arrays(out,12,1),{0:[7,8],24:[9,10]})

    def test_mixed(self):
        a='INITIAL store2_ids: ours@98214:f9e64e128f2c88000100'; b='INITIAL store2_ids: ours@98214:63f22b856f2e92000100'
        self.assertTrue(analyze([a],[])['alias_only']); self.assertFalse(analyze([a,b],[])['alias_only'])
        self.assertFalse(analyze([],[])['alias_only'])

    def test_deck(self):
        r=analyze(['PERIODIC t=34s ours deck+0x028 id_sound=0x00217fa6 prov_ok=0(empty)'],['40000\t1\tkill\tstation=0xec536d31\treason=7'])
        self.assertEqual(r['events'][0]['sec'],40); self.assertEqual(r['decks'][0]['prov_ok'],'0(empty)')


if __name__=='__main__':unittest.main()
