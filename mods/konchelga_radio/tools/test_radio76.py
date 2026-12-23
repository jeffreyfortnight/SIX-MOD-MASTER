import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import radio76 as r


def table():
    header = struct.pack('<III', 27,0,5957)
    rows = [r.ROW.pack(i ^ 7,0,0,0,0,0) for i in range(5955)]
    rows += [r.ROW.pack(0x819ecf49,0,0,0,0,0), r.ROW.pack(r.OLD,17,17,2048,r.GROUP,2)]
    return header + b''.join(rows)


class Route(unittest.TestCase):
    # v0.42.0 pinned budu AWC (v0.43.0 normalized live assets have a different SHA);
    # archived in work/session110/backup_audio_v0420/ alongside test_build_v0420.py.
    AUDIO = r.WORK / 'session110/backup_audio_v0420'

    def setUp(self):
        if not (self.AUDIO / r.FIRST.name).is_file():
            self.skipTest('v0.42.0 asset archive not present (live assets are v0.43.0+)')

    def test_hashes(self):
        self.assertEqual((r.NEW,r.GROUP),(0x4309e344,0x2df83b87))
        self.assertEqual(r.na.joaat('core.radiostation.flash_fm/good_4_u'),0x819ecf49)

    def test_real_awc(self):
        data = (self.AUDIO/r.FIRST.name).read_bytes()
        self.assertEqual(r.sha(data),r.DIGEST)
        self.assertEqual(r.na.parse_awc(data,r.BANK)[0].sid,r.WAVE & 0x1fffffff)

    def test_scoped_rewrite(self):
        raw = table()
        at = r.entry(raw,17)
        self.assertEqual(at,len(raw)-24)
        self.assertEqual(r.replace(raw,at),raw[:-24]+r.na.p32(r.NEW)+raw[-20:])

    def test_bad_count(self):
        raw = table()
        with self.assertRaises(ValueError): r.entry(raw[:8]+bytes(4)+raw[12:],17)

    def test_wrong_size(self):
        with self.assertRaises(ValueError): r.entry(table(),18)

    def test_collision(self):
        raw = table()
        for key in [r.OLD,r.NEW]:
            with self.assertRaises(ValueError): r.entry(raw[:12]+r.na.p32(key)+raw[16:],17)

    def test_truncated(self):
        with self.assertRaises(ValueError): r.entry(table()[:-1],17)

    def test_wrong_offset(self):
        with self.assertRaises(ValueError): r.replace(table(),12)

    def test_stock_gate(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d)/'before',Path(d)/'after'
            a.mkdir()
            for i in range(169): (a/str(i)).write_bytes(bytes([i]))
            r.shutil.copytree(a,b)
            r.shutil.copyfile(self.AUDIO/r.ADD.name,b/r.ADD.name)
            r.stock(a,b)
            (b/'1').write_bytes(b'changed')
            with self.assertRaises(ValueError): r.stock(a,b)

    def test_stage_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d, patch.object(r,'WORK',Path(d)), patch.object(r,'plan',return_value=({r.SOUNDS:b'edited'},{})):
            src,dst = Path(d)/'src',Path(d)/'dst'
            (src/r.OWNER).mkdir(parents=True)
            (src/r.SOUNDS).parent.mkdir()
            (src/r.SOUNDS).write_bytes(b'original')
            (src/r.MAN).write_text('{"version":"0.33.0"}',encoding='utf-8')
            r.shutil.copyfile(self.AUDIO/r.FIRST.name,src/r.FIRST)
            before=r.tree(src)
            self.assertEqual(r.build(src,dst)['status'],'STAGED_ONLY')
            self.assertEqual(before,r.tree(src))
            self.assertFalse((dst/r.FIRST).exists())
            self.assertEqual(r.file_sha(dst/r.ADD),r.DIGEST)
            with self.assertRaises(ValueError): r.build(src,dst)


if __name__=='__main__': unittest.main()
