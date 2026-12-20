import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import radio77 as a


def row(key):
    return (key, 5000, 5000, 2048, a.r.GROUP, 2)


def table(owner):
    return [row(i) for i in range(5953)] + [row(x) for x in (a.GOOD,a.PHONES,owner,a.SECOND)]


def meta(rows):
    data = bytearray(0x2a878)
    struct.pack_into('<I',data,0,a.r.na.MAGIC)
    data.extend(struct.pack('<III',27,0,len(rows)))
    data.extend(b''.join(a.ROW.pack(*r) for r in rows))
    return struct.pack('<II',26,len(data)) + data + struct.pack('<7I',4,0,4,0,1,a.OBJ,0x2a878)


def refs(owner):
    return {a.GOOD:[a.OBS['good4u'][1]], a.PHONES:[a.OBS['2phones'][1]],
            a.SECOND:[0x08de8da2],owner:[a.r.WAVE]}


class Audit(unittest.TestCase):
    def setUp(self):
        self.old, self.new = table(a.r.OLD), table(a.r.NEW)

    def test_parser(self):
        self.assertEqual(a.parse(meta(self.old),5957)[0],self.old)
        self.assertEqual(a.verify_delta(self.old,self.new),5955)

    def test_wrong_count(self):
        with self.assertRaises(ValueError):
            a.parse(meta(self.new),5955)

    def test_duplicate(self):
        self.old[1] = self.new[1] = row(a.r.NEW)
        with self.assertRaises(ValueError):
            a.verify_delta(self.old,self.new)

    def test_reorder(self):
        self.new.reverse()
        with self.assertRaises(ValueError):
            a.verify_delta(self.old,self.new)

    def test_other_fields(self):
        self.new[-2] = self.new[-2][:-1]+(12,)
        with self.assertRaises(ValueError):
            a.verify_delta(self.old,self.new)

    def test_missing_wave(self):
        with self.assertRaises(ValueError):
            a.compare(self.new,refs(a.r.OLD),a.r.NEW,{})

    def test_ranges(self):
        self.assertEqual(a.ranges([9,6,4,5,10]),[[4,6],[9,10]])

    def test_flash(self):
        flash = {a.GOOD:('good_4_u.awc',5001,0x4fa36bb9), 7001:('missing.awc',1,2)}
        d = a.compare(self.new,refs(a.r.NEW),a.r.NEW,flash)
        self.assertEqual(d['nearest_flash_distance'],2)
        self.assertEqual(len(d['unresolved']),1)
        self.assertFalse(d['differences'][0]['size_equal'])
        self.assertEqual(d['focus']['budu']['offset'],'0x4d6d4')

    def test_real_owner_files(self):
        data = a.r.base.check(a.r.MOD)
        self.assertEqual(data[a.r.BANK]['bytes'],4325680)
        self.assertEqual(data['rayskiye_tsvety']['bytes'],2879776)

    def test_audit_modes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src, exp, flash = root/'src', root/'exp', root/'flash'
            bank = Path('bank')
            for path, rows in [(src,self.old),(exp,self.new)]:
                path.mkdir()
                (path/bank).write_bytes(meta(rows))
                (path/a.r.SOUNDS).parent.mkdir(parents=True,exist_ok=True)
                (path/a.r.SOUNDS).write_bytes(a.r.na.p32(rows[-2][0]))
            stock = root/'stock'
            stock.write_bytes(meta(self.old[:-2]))
            flash.mkdir()
            for i in range(168):
                (flash/(str(i)+'.awc')).touch()
            (flash/'good_4_u.awc').write_bytes(bytes(5000))
            expected = ({bank:b''},a.r.tree(exp),dict(bank_offset=0x4d6d4))
            with patch.object(a.r,'expected',return_value=expected), patch.object(a,'leaves',side_effect=lambda raw:refs(int.from_bytes(raw,'little'))):
                self.assertEqual(a.audit(src,exp,None,None)['status'],'CONTROLS_ONLY')
                data = a.audit(src,exp,flash,stock)
                self.assertEqual(data['status'],'STATIC_COMPARISON')
                self.assertTrue(data['stock_order_verified'])
                self.assertEqual(data['versions']['035']['unique_matches'],1)
                stock.write_bytes(meta(self.old[:-2][::-1]))
                with self.assertRaises(ValueError):
                    a.audit(src,exp,flash,stock)


if __name__ == '__main__':
    unittest.main()
