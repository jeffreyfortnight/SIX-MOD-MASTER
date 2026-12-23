import hashlib
import json
import struct
import unittest
from pathlib import Path

import build_v0420 as b
import make_awc as ma
import native_author as na

MOD = b.MOD
AUDIO = MOD / "assets/audio"
SRC = b.WORK / "session108/staging-v0.41.0"
DST = b.WORK / "session110/staging-v0.42.0"


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


class Gate(unittest.TestCase):
    def test_640_passes_641_fails(self):
        # FUN_144e64710: cmp rcx, 0x281 with rcx = bytes-2 = payload length -> payload <= 640.
        self.assertEqual(b.GATE_LIMIT, 640)
        ok = b.b41.gate_stats([640] * 10, [640])
        self.assertEqual((ok["max"], ok["over_gate"], ok["pages_first_over_gate"]), (640, 0, 0))
        bad = b.b41.gate_stats([640, 641], [641])
        self.assertEqual((bad["max"], bad["over_gate"], bad["pages_first_over_gate"]), (641, 1, 1))


class Assets(unittest.TestCase):
    """v0.42.0 pinned assets (640 B CBR 256k, v0.41.0-gain loudness).

    Live assets in mods/konchelga_radio/assets/audio moved to v0.43.0 (loudness-normalized
    Opus CBR 256k, 640 B); the v0.42.0 files are archived in work/session110/backup_audio_v0420/
    on the owner's machine. These checks read that archive when present and are skipped on a
    clean clone (v0.42.0 bytes stay pinned by build_v0420.py constants and evidence/run56/).
    """
    ARCHIVE = b.WORK / "session110/backup_audio_v0420"
    FILES = {b.AWC_BUDU: "budu_tvoim_pesikom.awc", b.AWC_RAY: "rayskiye_tsvety.awc"}
    OPUS = {b.AWC_BUDU: "budu_tvoim_pesikom.opus", b.AWC_RAY: "rayskiye_tsvety.opus"}

    def setUp(self):
        if not all((self.ARCHIVE / n).is_file() for n in (*self.FILES.values(), *self.OPUS.values())):
            self.skipTest("v0.42.0 asset archive not present (live assets are v0.43.0+)")

    def test_awc_256k_and_gate(self):
        for rel in b.NEW_AWC_SHA:
            raw = (self.ARCHIVE / self.FILES[rel]).read_bytes()
            self.assertEqual(len(raw), b.NEW_AWC_BYTES[rel])
            self.assertEqual(sha(raw), b.NEW_AWC_SHA[rel])
            info = b.b41.scan_packets(raw)
            self.assertEqual((info["min"], info["max"], info["unique"]), (640, 640, 1))
            self.assertEqual((info["over_gate"], info["pages_first_over_gate"]), (0, 0))
            self.assertEqual(info["pages_first_max"], 640)
            self.assertEqual(len(info["markers"]), 21)
            if rel == b.AWC_BUDU:
                self.assertEqual((info["blocks"], info["ns"], info["packets"], info["cid"]),
                                 (13, 18848696, 9818, 0x17082B91))
            else:
                self.assertEqual((info["blocks"], info["ns"], info["packets"], info["cid"]),
                                 (10, 13297216, 6926, 0x08DE8DA2))

    def test_opus_256k_cbr_pre_skip_312(self):
        rows = [("budu_tvoim_pesikom.opus", 9818, 9424348),
                ("rayskiye_tsvety.opus", 6926, 6648608)]
        for name, n, samples in rows:
            ch, pre, pkts, gran = ma.parse_ogg((self.ARCHIVE / name).read_bytes())
            lens = [len(p) for p in pkts]
            self.assertEqual((ch, pre), (2, 312))
            self.assertEqual(len(pkts), n)
            self.assertEqual((min(lens), max(lens)), (640, 640))
            self.assertEqual(gran - pre, samples)


class Constants(unittest.TestCase):
    def test_rayskiye_name_and_rows(self):
        self.assertEqual(len(b.T1_NEW_NAME), 46)
        self.assertEqual(na.joaat(b.T1_NEW_NAME.replace("\\", "/")), 0x7CA79C8F)
        self.assertEqual(na.joaat("core.radiostation.konchelga_fm/rayskiye_tsvety"), 0x7CA79C8F)
        self.assertEqual(na.joaat("core.radiostation.konchelga_fm/rayskiye_tsvety") & 0xFFFFFFFF, b.T1_NEW_HASH)
        # sizes used in BankSizes / AWC
        self.assertEqual((b.NEW_AWC_BYTES[b.AWC_BUDU], b.NEW_AWC_BYTES[b.AWC_RAY]), (6754800, 4768224))
        self.assertEqual((b.BANK_ROWS_AFTER[0x4309E344][1], b.BANK_ROWS_AFTER[0x7CA79C8F][1]), (6754800, 4768224))
        # table1 arithmetic: payload grows by 4 (offset) + 47 (name) + 1 (pad) = 52
        self.assertEqual(b.T1_STRINGS_OLD + 48, 230880)
        self.assertEqual(b.T1_PAYLOAD_OLD + b.T1_DELTA, 250848)
        self.assertEqual((b.T1_PAYLOAD_OLD + b.T1_DELTA) % 4, 0)

    def test_60_gate_math_for_other_bitrates(self):
        # Opus CBR, 20 ms, 48 kHz stereo: bytes/packet = bitrate/8*0.02 -> 128k=320, 192k=480, 256k=640.
        for kbps, size in ((128, 320), (192, 480), (256, 640)):
            self.assertEqual(kbps * 1000 // 8 * 20 // 1000, size)
        self.assertTrue(640 < 0x281)
        self.assertFalse(641 < 0x281)


@unittest.skipUnless((SRC / b.MUSIC).is_file(), "v0.41.0 staging not present (work/ cleaned)")
class MusicPatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SRC / b.MUSIC).read_bytes()
        cls.out, cls.info = b.patch_music(cls.raw)

    def test_only_expected_u32_edits(self):
        self.assertEqual(self.info["u32_edits"], 31)
        self.assertEqual(self.info["slots_stock_to_music"], 12)
        self.assertEqual(self.info["pairs_to_music"], 9)
        self.assertEqual(self.info["tl_rows_before"], [98219, 9437])
        self.assertEqual(self.info["tl_rows_after"], [98219, 98220])
        self.assertLessEqual(self.info["diff_bytes"], 31 * 4)

    def test_stock_objects_and_tables_unchanged(self):
        m0, m1 = na.Meta(self.raw, "a"), na.Meta(self.out, "b")
        self.assertEqual((m0.ext, m0.ext_rel, m0.index, m0.tail), (m1.ext, m1.ext_rel, m1.index, m1.tail))
        st0, st1 = m0.objects[m0.by_hash[b.OUR_STATION]], m1.objects[m1.by_hash[b.OUR_STATION]]
        self.assertEqual((st0.off, st0.size), (st1.off, st1.size))

    def test_semantic_readback(self):
        m1 = na.Meta(self.out, "b")
        tl = m1.objects[m1.by_hash[b.OUR_TL]]
        self.assertEqual(na.u32(m1.data, tl.off + 0x48), 2)
        self.assertEqual((na.u32(m1.data, tl.off + 0x4C), na.u32(m1.data, tl.off + 0x50)), (98219, 98220))
        st = m1.objects[m1.by_hash[b.OUR_STATION]]
        for i in range(19):
            self.assertEqual(na.u32(m1.data, st.off + 0x40 + 12 * i), 98221)
        for i in range(10):
            self.assertEqual(struct.unpack_from("<II", m1.data, st.off + 0x128 + 8 * i), (178, 10361))
        self.assertEqual(m1.ext[98221], (0x0F1BFFD1, 4))
        self.assertEqual(m1.ext[178], (0x2BE42A81, 4))
        self.assertEqual(m1.ext[10361], (0x27E7EF58, 4))

    def test_rejects_wrong_source(self):
        with self.assertRaises(Exception):
            b.patch_music(self.raw[:0x6D11C4] + b"\x00" + self.raw[0x6D11C5:])


@unittest.skipUnless((SRC / b.SOUNDS).is_file(), "v0.41.0 staging not present (work/ cleaned)")
class Table1Patch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SRC / b.SOUNDS).read_bytes()
        cls.out, cls.info = b.patch_table1(cls.raw)

    def test_shape(self):
        self.assertEqual((self.info["count_before"], self.info["count_after"]), (4991, 4992))
        self.assertEqual((self.info["strings_before"], self.info["strings_after"]), (230832, 230880))
        self.assertEqual((self.info["payload_before"], self.info["payload_after"]), (250796, 250848))
        self.assertEqual(self.info["byte_delta"], 52)
        self.assertEqual(len(self.out), len(self.raw) + 52)
        self.assertTrue(self.info["roundtrip"])

    def test_only_table1_grew(self):
        m0, m1 = na.Meta(self.raw, "a"), na.Meta(self.out, "b")
        self.assertEqual(m0.tables[0], m1.tables[0])
        self.assertEqual(m0.index, m1.index)
        self.assertEqual(m0.tail, m1.tail)
        self.assertEqual(m1.index_at - m0.index_at, 52)

    def test_rejects_tampered_block(self):
        bad = bytearray(self.raw)
        bad[9588100] ^= 1
        with self.assertRaises(Exception):
            b.patch_table1(bytes(bad))


@unittest.skipUnless((SRC / b.BANK).is_file(), "v0.41.0 staging not present (work/ cleaned)")
class BankPatch(unittest.TestCase):
    def test_two_rows_updated(self):
        raw = (SRC / b.BANK).read_bytes()
        out, info = b.patch_bank(raw)
        self.assertEqual(info["rows"], 5957)
        self.assertEqual(info["rows_changed"]["0x4309e344"]["after"][1:3], ["0x6711f0", "0x6711f0"])
        self.assertEqual(info["rows_changed"]["0x7ca79c8f"]["after"][1:3], ["0x48c1e0", "0x48c1e0"])
        self.assertEqual(len(out), len(raw))
        self.assertEqual(info["diff_bytes"], 12)


@unittest.skipUnless(DST.is_dir() and SRC.is_dir(), "v0.42.0 staging not built here")
class StagedTree(unittest.TestCase):
    def test_staged_bytes_match_patch_functions(self):
        self.assertEqual(sha((DST / b.MUSIC).read_bytes()), sha(b.patch_music((SRC / b.MUSIC).read_bytes())[0]))
        self.assertEqual(sha((DST / b.SOUNDS).read_bytes()), sha(b.patch_table1((SRC / b.SOUNDS).read_bytes())[0]))
        self.assertEqual(sha((DST / b.BANK).read_bytes()), sha(b.patch_bank((SRC / b.BANK).read_bytes())[0]))

    def test_manifest_and_changed_set(self):
        man = json.loads((DST / b.MAN).read_text(encoding="utf-8"))
        self.assertEqual(man["version"], "0.42.0")
        t0, t1 = b.b41.tree(SRC), b.b41.tree(DST)
        changed = sorted(k for k in t1 if t0.get(k) != t1[k])
        self.assertEqual(changed, sorted([b.BANK, b.SOUNDS, b.MUSIC, b.AWC_BUDU, b.AWC_RAY, b.MAN]))


if __name__ == "__main__":
    unittest.main()
