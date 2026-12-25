#!/usr/bin/env python3
"""Tests for build_v0430 (music-only class-30/31 program, rayskiye bank move, loudness norm)."""
from __future__ import annotations

from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v0410 as b41  # noqa: E402
import build_v0430 as b  # noqa: E402
import loudness_measure as lm  # noqa: E402
import make_awc as ma  # noqa: E402
import native_author as na  # noqa: E402

SRC_STAGING = b.WORK / "build/staging-v0.42.0"
DST_STAGING = b.WORK / "build/staging-v0.43.0"
REPORT = b.MOD / "evidence/run57/build-v0.43.0.json"

OPUS_SRC = {
    "budu_tvoim_pesikom": (
        b.MOD / "assets/audio/budu_tvoim_pesikom.opus",
        "64f6ab7c8a4a604f3f7eddb1149223831965fd2451db875f5db3512bf3e84c50",
    ),
    "rayskiye_tsvety": (
        b.MOD / "assets/audio/rayskiye_tsvety.opus",
        "bf2157319516f5173ae7a92808bc9b15828940937cc6af772a707b2f385b3743",
    ),
}


def _tools_present() -> bool:
    return lm.FFMPEG.is_file() and b.VICERPF.is_file() and b.GAME_EXE.is_file() and (b.GAME_EXE.parent / "appdata0.rpf").is_file()


def _cleanup_temp_tree(tmp_root: Path) -> None:
    """Remove a temp dir created directly under work/ without leaking through trash shims."""
    path = tmp_root.resolve()
    if path.parent != b.WORK.resolve() or not path.name.startswith("t_b43_"):
        raise ValueError(f"refusing to remove unexpected path: {path}")
    if not path.exists():
        return

    def _onerr(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE)
        except OSError:
            pass
        func(p)

    try:
        target = Path(tempfile.gettempdir()) / (path.name + "_rm")
        if target.exists():
            shutil.rmtree(target, onerror=_onerr)
        os.rename(path, target)
        shutil.rmtree(target, onerror=_onerr)
    except OSError:
        shutil.rmtree(path, onerror=_onerr)
    if path.exists():
        raise AssertionError(f"temp dir still present after cleanup: {path}")


@contextmanager
def _work_tempdir():
    b.WORK.mkdir(parents=True, exist_ok=True)
    tmp_root = Path(tempfile.mkdtemp(prefix="t_b43_", dir=b.WORK))
    try:
        yield tmp_root
    finally:
        _cleanup_temp_tree(tmp_root)
    assert not tmp_root.exists(), f"temp dir leaked: {tmp_root}"


class PureBuildTests(unittest.TestCase):
    def test_joaat_hashes(self):
        self.assertEqual(na.joaat("konchelga_music_only_program"), b.OUR_C31_HASH)
        self.assertEqual(na.joaat("konchelga_music_only_map"), b.OUR_C30_HASH)
        self.assertEqual(na.joaat("Core.RadioStation.flash_fm/rayskiye_tsvety"), b.NEW_RAY_CONTAINER)
        self.assertEqual(na.joaat("Core.RadioStation.flash_fm/budu_tvoim_pesikom"), b.BUDU_CONTAINER)
        self.assertEqual(b.NEW_RAY_CONTAINER, 0x5AD782C9)
        self.assertNotEqual(b.OLD_RAY_CONTAINER, b.NEW_RAY_CONTAINER)

    def test_class31_layout(self):
        cb = b.build_music_only_class31()
        self.assertEqual(len(cb), 20)
        self.assertEqual(cb[0], 31)  # 0x1F
        self.assertEqual(cb[1:5], b"\xaa" * 4)
        self.assertEqual(cb[5], 1)  # entry count
        self.assertEqual(cb[6:8], b"\x00\x00")
        self.assertEqual(struct.unpack_from("<I", cb, 8)[0], b.MUSIC_CAT_ROW)
        self.assertEqual(cb[12], 1)  # subref count
        self.assertEqual(struct.unpack_from("<I", cb, 16)[0], b.STOCK_WEIGHT_SUBREF_ROW)
        # 0x1CBC20 span walk: entry0 at +8, span = 8+4*1 = 12, aligned end = 8+12 = 20 == len
        self.assertEqual((8 + 12 + 3) & ~3, 20)
        self.assertEqual(b.C31_REL_DATA_OFF, (8, 16))
        for off in b.C31_REL_DATA_OFF:
            self.assertLessEqual(off + 4, len(cb))

    def test_class30_layout(self):
        row = 98223
        cb = b.build_music_only_class30(row)
        self.assertEqual(len(cb), b.C30_SIZE)
        self.assertEqual(cb[0], 30)  # 0x1E
        self.assertEqual(struct.unpack_from("<I", cb, 8)[0], row)  # default
        self.assertEqual(cb[0xC], 10)
        self.assertEqual(struct.unpack_from("<I", cb, 0xC)[0], 10)
        for i in range(10):
            self.assertEqual(struct.unpack_from("<II", cb, 0x10 + 8 * i), (b.MUSIC_CAT_ROW, row))
        self.assertEqual(list(b.C30_REL_DATA_OFF), [8] + list(range(16, 96, 4)))
        self.assertEqual(len(b.C30_REL_DATA_OFF), 21)
        self.assertEqual(len(set(b.C30_REL_DATA_OFF)), 21)

    def test_gate_640_vs_641(self):
        ok = b41.gate_stats([640, 640], [640])
        self.assertEqual(ok["over_gate"], 0)
        bad = b41.gate_stats([640, 641], [640, 641])
        self.assertEqual(bad["over_gate"], 1)
        self.assertEqual(bad["pages_first_over_gate"], 1)

    def test_plan_gain(self):
        p1 = lm.plan_gain(-6.5, 2.7, -10.3, -1.0)
        self.assertEqual(p1["gain_db"], -3.8)
        self.assertFalse(p1["tp_limited"])
        self.assertEqual(p1["predicted_I"], -10.3)
        self.assertEqual(p1["predicted_TP"], -1.1)
        p2 = lm.plan_gain(-6.9, 2.0, -10.3, -1.0)
        self.assertEqual(p2["gain_db"], -3.4)
        self.assertFalse(p2["tp_limited"])
        self.assertEqual(p2["predicted_TP"], -1.4)
        # TP-limiting case: quiet track (-15 LUFS) needing +4.7 dB to reach -10.3 LUFS,
        # but its true peak (-0.5 dBTP) allows at most -0.5 dB gain under a -1.0 dBTP ceiling.
        lim = lm.plan_gain(-15.0, -0.5, -10.3, -1.0)
        self.assertTrue(lim["tp_limited"])
        self.assertEqual(lim["gain_db"], -0.5)
        self.assertEqual(lim["predicted_TP"], -1.0)
        # Normal cut cases satisfy both ceilings (I <= target and TP <= ceiling).
        for p, want_i in ((p1, -10.3), (p2, -10.3)):
            self.assertLessEqual(p["predicted_I"], want_i + 1e-9)
            self.assertLessEqual(p["predicted_TP"], -1.0)

    @unittest.skipUnless(
        all(op.is_file() and op.with_suffix(".awc").is_file() for op, _ in OPUS_SRC.values())
        and all(b.AWC_SRC[rel].is_file() for rel in (b.AWC_BUDU, b.AWC_RAY)),
        "optional v0.42.0 .opus/.awc source assets not present",
    )
    def test_live_awc_and_opus_assets(self):
        for rel in (b.AWC_BUDU, b.AWC_RAY):
            info = b.check_awc(rel)
            self.assertEqual(info["min"], 640)
            self.assertEqual(info["max"], 640)
            self.assertEqual(info["over_gate"], 0)
        for name, (opus_path, want_sha) in OPUS_SRC.items():
            self.assertTrue(opus_path.is_file(), opus_path)
            raw_opus = opus_path.read_bytes()
            self.assertEqual(b.sha(raw_opus), want_sha)
            awc_path = opus_path.with_suffix(".awc")
            awc = awc_path.read_bytes()
            marks = ma.parse_back(awc)["markers"]
            rebuilt_bytes, _ = ma.build_awc(opus_path, name, markers=marks)
            self.assertEqual(rebuilt_bytes, awc, f"{name}: build_awc from .opus does not reproduce .awc")


@unittest.skipUnless(
    _tools_present() and all(b.AWC_SRC[rel].is_file() for rel in (b.AWC_BUDU, b.AWC_RAY)),
    "ffmpeg / vicerpf / game exe or source AWC assets not available",
)
class LoudnessAssetTests(unittest.TestCase):
    def test_final_assets_match_stock_loudness(self):
        with _work_tempdir() as tmp:
            for rel in (b.AWC_BUDU, b.AWC_RAY):
                m = lm.measure_awc_file(b.AWC_SRC[rel], Path(tmp), b.VICERPF, b.GAME_EXE)
                self.assertTrue(m["wrapper_bytes_verified"])
                self.assertAlmostEqual(m["I"], -10.3, delta=0.05)
                self.assertLessEqual(m["TP"], -1.0)


@unittest.skipUnless(SRC_STAGING.is_dir(), "v0.42.0 source staging not present")
class PatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw_music = (SRC_STAGING / b.MUSIC).read_bytes()
        cls.raw_sounds = (SRC_STAGING / b.SOUNDS).read_bytes()
        cls.raw_bank = (SRC_STAGING / b.BANK).read_bytes()

    def test_patch_music_program_and_no_stock_edits(self):
        out, info = b.patch_music(self.raw_music)
        m0 = na.Meta(self.raw_music, "m0")
        m1 = na.Meta(out, "m1")
        self.assertEqual(len(out) - len(self.raw_music), 240)
        self.assertEqual(m1.data_len - m0.data_len, 116)
        self.assertEqual(len(m1.ext) - len(m0.ext), 2)
        self.assertEqual(len(m1.ext_rel) - len(m0.ext_rel), 23)
        self.assertEqual(m1.ext_rel, sorted(m1.ext_rel))
        c31_row = info["cls31_row"]
        c30_row = info["cls30_row"]
        self.assertEqual((c31_row, c30_row), (98223, 98224))
        self.assertEqual(m1.ext[c31_row], (b.OUR_C31_HASH, 4))
        self.assertEqual(m1.ext[c30_row], (b.OUR_C30_HASH, 4))
        self.assertEqual(m1.ext[b.MUSIC_CAT_ROW], (b.MUSIC_CAT_HASH, 4))

        # Every pre-existing object byte-identical except station +0x18.
        by1 = {o.hash: o for o in m1.objects}
        for o0 in m0.objects:
            o1 = by1[o0.hash]
            b0, b1 = m0.obj_bytes(o0), m1.obj_bytes(o1)
            if o0.hash == b.OUR_STATION:
                self.assertEqual(b1[:0x18], b0[:0x18])
                self.assertEqual(b1[0x1C:], b0[0x1C:])
            else:
                self.assertEqual(b1, b0, f"stock object 0x{o0.hash:08x} changed")

        # category_select simulation for None + every stock pair category + news -> music only.
        cats = [None, b.MUSIC_CAT_ROW, b.NEWS_CAT_ROW, 9049, 10272, 10270, 9276, 10362, 10363, 9766, 9768]
        for cat_r in cats:
            sim = b.station_program_entries(m1, b.OUR_STATION, cat_r)
            self.assertEqual(sim["cls30_hash"], f"0x{b.OUR_C30_HASH:08x}")
            self.assertEqual(sim["c31_hash"], f"0x{b.OUR_C31_HASH:08x}")
            self.assertEqual(sim["c31_cls"], 31)
            self.assertEqual(len(sim["entries"]), 1)
            ent = sim["entries"][0]
            self.assertEqual(ent["cat_row"], b.MUSIC_CAT_ROW)
            self.assertEqual(ent["cat_hash"], f"0x{b.MUSIC_CAT_HASH:08x}")
            self.assertNotEqual(ent["cat_row"], b.NEWS_CAT_ROW)
            self.assertEqual(ent["subref_rows"], [b.STOCK_WEIGHT_SUBREF_ROW])

        # Hash collisions against sibling sounds resource (objects and sref hashes).
        sm = na.Meta(self.raw_sounds, "s0")
        _, srows = na.sound_ref_table(sm)
        sref_hashes = {h for h, _ in srows}
        for nh in (b.OUR_C31_HASH, b.OUR_C30_HASH, b.NEW_RAY_CONTAINER):
            self.assertNotIn(nh, sm.by_hash)
            self.assertNotIn(nh, sref_hashes)

    def test_patch_music_tamper_rejected(self):
        m0 = na.Meta(self.raw_music, "m0")
        st = m0.objects[m0.by_hash[b.OUR_STATION]]
        bad = bytearray(self.raw_music)
        struct.pack_into("<I", bad, 8 + st.off + 0x18, 99999)
        with self.assertRaises(na.NativeError):
            b.patch_music(bytes(bad))
        bad2 = bytearray(self.raw_music)
        struct.pack_into("<I", bad2, 8 + st.off + 0x40, 123)  # slot 0 != our TL row
        with self.assertRaises(na.NativeError):
            b.patch_music(bytes(bad2))

    def test_patch_sounds_offsets_and_names(self):
        out, info = b.patch_sounds(self.raw_sounds)
        self.assertEqual(len(out), len(self.raw_sounds) - 4)
        self.assertEqual(out.count(struct.pack("<I", b.OLD_RAY_CONTAINER)), 0)
        m0 = na.Meta(self.raw_sounds, "s0")
        m1 = na.Meta(out, "s1")
        self.assertEqual(m1.index, m0.index)
        self.assertEqual(m1.tail, m0.tail)
        self.assertEqual(m1.tables[0], m0.tables[0])
        dec0 = b._decode_t1(m0.tables[1][8:])
        dec1 = b._decode_t1(m1.tables[1][8:])
        offs0 = struct.unpack_from("<%dI" % b.T1_COUNT_OLD, dec0, 0)
        offs1 = struct.unpack_from("<%dI" % b.T1_COUNT_OLD, dec1, 0)
        self.assertEqual(offs1, offs0)
        str0 = dec0[b.T1_COUNT_OLD * 4:]
        str1 = dec1[b.T1_COUNT_OLD * 4:]
        self.assertEqual(str1[:offs1[4991]], str0[:offs0[4991]])
        self.assertEqual(str1[offs1[4991]:].split(b"\x00", 1)[0], b.T1_NEW_RAY_NAME)
        self.assertEqual(info["name_4991_index_hex"], "0x137f")

    def test_patch_sounds_tamper_rejected(self):
        bad = bytearray(self.raw_sounds)
        struct.pack_into("<I", bad, 8 + 9580214 + 2, 0x12345678)
        with self.assertRaises(na.NativeError):
            b.patch_sounds(bytes(bad))

    def test_patch_bank_and_tamper(self):
        out, info = b.patch_bank(self.raw_bank)
        self.assertEqual(b.b41.find_rows(out, b.OLD_RAY_CONTAINER), [])
        self.assertEqual(b.b41.find_rows(out, b.NEW_RAY_CONTAINER), [(317164, b.RAY_BANK_ROW_NEW)])
        self.assertEqual(b.b41.find_rows(out, b.BUDU_CONTAINER), [(317140, b.BUDU_BANK_ROW)])
        self.assertEqual(info["diff_range"], [317164, 317168])
        bad = bytearray(self.raw_bank)
        bad[317164] ^= 1
        with self.assertRaises(na.NativeError):
            b.patch_bank(bytes(bad))

    def test_build_source_gate_rejects_non_v0420(self):
        with _work_tempdir() as tmp:
            fake_src = Path(tmp) / "src"
            fake_dst = Path(tmp) / "dst"
            fake_src.mkdir()
            for rel in (b.BANK, b.SOUNDS, b.MUSIC):
                p = fake_src / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"not the real file")
            with self.assertRaises(na.NativeError):
                b.build(fake_src, fake_dst, run_loudness=False)

    def test_full_build_tree_and_manifest(self):
        with _work_tempdir() as tmp:
            dst = Path(tmp) / "staging-v0.43.0-test"
            info = b.build(SRC_STAGING, dst, run_loudness=False)
            self.assertEqual(info["status"], "STAGED_ONLY")
            self.assertEqual(info["added"], [b.AWC_RAY])
            self.assertEqual(info["removed"], sorted([b.OLD_AWC_RAY, b.PACKLIST_REL]))
            self.assertEqual(info["changed"], sorted([b.BANK, b.SOUNDS, b.MUSIC, b.AWC_BUDU, b.MAN]))
            self.assertFalse((dst / b.OLD_AWC_RAY).exists())
            self.assertFalse((dst / b.PACKLIST_REL).exists())
            self.assertTrue((dst / b.AWC_RAY).is_file())
            self.assertFalse((dst / "audio.rpf/sfx/core.radiostation.konchelga_fm.rpf").exists())
            man = json.loads((dst / b.MAN).read_text(encoding="utf-8"))
            self.assertEqual(man["version"], "0.43.0")
            self.assertEqual(man["files"], sorted(k for k in b41.tree(dst) if k != b.MAN))
            self.assertNotIn(b.PACKLIST_REL, man["files"])
            self.assertNotIn(b.OLD_AWC_RAY, man["files"])
            self.assertIn(b.AWC_RAY, man["files"])
            # Refuses to overwrite an existing dst.
            with self.assertRaises(na.NativeError):
                b.build(SRC_STAGING, dst, run_loudness=False)


@unittest.skipUnless(DST_STAGING.is_dir() and REPORT.is_file(), "built v0.43.0 staging/report not present")
class BuiltArtifactTests(unittest.TestCase):
    def test_report_and_staging_consistent(self):
        rep = json.loads(REPORT.read_text(encoding="utf-8"))
        self.assertEqual(rep["version"], "0.43.0")
        self.assertIsNotNone(rep["loudness"])
        for rel in (b.AWC_BUDU, b.AWC_RAY):
            self.assertAlmostEqual(rep["loudness"]["after_v0430"][rel]["I"], -10.3, delta=0.05)
        tree = b41.tree(DST_STAGING)
        for rel, sha_hex in b.NEW_AWC_SHA.items():
            self.assertEqual(tree[rel], sha_hex)


if __name__ == "__main__":
    unittest.main()
