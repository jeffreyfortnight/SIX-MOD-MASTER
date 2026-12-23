import hashlib
import struct
import unittest

import build_v0410 as b
import make_awc as ma

MOD = b.MOD
AUDIO = MOD / "assets/audio"


class Gate(unittest.TestCase):
    def test_boundary_640_passes_641_fails(self):
        self.assertEqual(b.GATE_LIMIT, 640)
        self.assertEqual(b.GATE_LIMIT, 0x280)
        ok = b.gate_stats([320] * 10 + [640], [320, 640])
        self.assertEqual((ok["max"], ok["over_gate"], ok["pages_first_over_gate"]), (640, 0, 0))
        bad = b.gate_stats([320, 641, 640, 796], [641, 320])
        self.assertEqual((bad["max"], bad["over_gate"], bad["pages_first_over_gate"]), (796, 2, 1))

    def test_empty_rejected(self):
        with self.assertRaises(Exception):
            b.gate_stats([], [])

    def test_vbr_sized_packets_would_fail_gate(self):
        # v0.40.0 distribution had 310/9818 (>640, max 796) and 12/6926 (max 776): AWC_DEFECT.md §2.
        old = b.gate_stats([320] * 100 + [796, 762, 363], [796, 320])
        self.assertEqual((old["over_gate"], old["max"], old["pages_first_over_gate"]), (2, 796, 1))


class Assets(unittest.TestCase):
    """v0.41.0 pinned assets (320 B CBR 128k).

    Live assets in mods/konchelga_radio/assets/audio moved to v0.42.0 (Opus CBR 256k, 640 B);
    the v0.41.0 files are archived in work/session110/backup_audio_v0410/ on the owner's
    machine. These checks read that archive when present and are skipped on a clean clone
    (v0.41.0 bytes stay pinned by build_v0410.py constants and evidence/run55/).
    """
    ARCHIVE = b.MOD.parents[1] / "work/session110/backup_audio_v0410"
    FILES = {b.AWC_BUDU: "budu_tvoim_pesikom.awc", b.AWC_RAY: "rayskiye_tsvety.awc"}
    OPUS = {b.AWC_BUDU: "budu_tvoim_pesikom.opus", b.AWC_RAY: "rayskiye_tsvety.opus"}

    def setUp(self):
        if not all((self.ARCHIVE / n).is_file() for n in self.FILES.values()):
            self.skipTest("v0.41.0 asset archive not present (live assets are v0.42.0+)")

    def test_awc_bytes_and_gate(self):
        for rel, name in self.FILES.items():
            raw = (self.ARCHIVE / name).read_bytes()
            self.assertEqual(len(raw), b.AWC_BYTES[rel])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), b.AWC_SHA[rel])
            info = b.scan_packets(raw)
            self.assertEqual(info["max"], 320)
            self.assertEqual(info["over_gate"], 0)
            self.assertEqual(info["unique"], 1)
            self.assertEqual(info["pages_first_over_gate"], 0)
            self.assertEqual(len(info["markers"]), 21)
            self.assertEqual(info["blocks"], 7 if rel == b.AWC_BUDU else 5)
            self.assertEqual(info["ns"], 18848696 if rel == b.AWC_BUDU else 13297216)
            self.assertEqual(info["packets"], 9818 if rel == b.AWC_BUDU else 6926)

    def test_opus_sources_are_cbr_with_pre_skip_312(self):
        rows = [(b.AWC_BUDU, 9818, 9424348), (b.AWC_RAY, 6926, 6648608)]
        for rel, n, samples in rows:
            ch, pre, pkts, gran = ma.parse_ogg((self.ARCHIVE / self.OPUS[rel]).read_bytes())
            lens = [len(p) for p in pkts]
            self.assertEqual((ch, pre), (2, 312))
            self.assertEqual(len(pkts), n)
            self.assertEqual((min(lens), max(lens)), (320, 320))
            self.assertEqual(gran - pre, samples)
            total = sum(ma.units(p) for p in pkts)
            self.assertTrue(0 <= total - samples * 2 <= ma.units(pkts[-1]))

    def test_awc_headers_match_v0400_keys(self):
        # cid / ns / markers of the pinned v0.40.0 AWCs (must not change with the data fix).
        expect = {
            b.AWC_BUDU: (0x17082B91, 18848696, 196341),
            b.AWC_RAY: (0x08DE8DA2, 13297216, 138513),
        }
        for rel, name in self.FILES.items():
            raw = (self.ARCHIVE / name).read_bytes()
            p = ma.parse_back(raw)
            cid, ns, ms = expect[rel]
            self.assertEqual((p["cid"], p["ns"]), (cid, ns))
            self.assertEqual(round(p["ns"] / 2 * 1000 / 48000), ms)
            self.assertEqual((p["codec"], p["rate"], p["channels"]), (11, 48000, 2))
            self.assertEqual(p["markers"], ma.default_markers(ns // 2, ma.DEFAULT_TITLE_ID))
            self.assertEqual(p["extra"], (0, 0, 0))


class BankPatch(unittest.TestCase):
    def test_find_rows(self):
        raw = struct.pack("<6I", b.KEY, b.OLD_SIZE, b.OLD_SIZE, 2048, 0x2DF83B87, 2)
        raw = b"\0" * 16 + raw + b"\0" * 16
        rows = b.find_rows(raw, b.KEY)
        self.assertEqual(rows, [(16, b.ROW_BEFORE)])
        self.assertEqual(b.find_rows(raw, b.RAYSKIYE_KEY), [])

    def test_row_constants(self):
        self.assertEqual(b.ROW_BEFORE[0], 0x4309E344)
        self.assertEqual(b.ROW_AFTER[1:3], (b.NEW_SIZE, b.NEW_SIZE))
        self.assertEqual(b.NEW_SIZE, b.AWC_BYTES[b.AWC_BUDU])
        self.assertEqual(b.OLD_SIZE, 4325856)
        self.assertEqual([i for i in range(6) if b.ROW_BEFORE[i] != b.ROW_AFTER[i]], [1, 2])


if __name__ == "__main__":
    unittest.main()
