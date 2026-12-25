#!/usr/bin/env python3
"""Tests for build_v0450 (D72 section-1 +0x922EC0, D73 silent class-22 pairs, D26 trackids + labels)."""
from __future__ import annotations

import importlib.util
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
import build_v0450 as b  # noqa: E402
import native_author as na  # noqa: E402

SRC_STAGING = b.WORK / "build/staging-v0.44.0"
RE_CACHE = b.WORK / "re" / "trackid_all"


def _work_temp(prefix: str) -> Path:
    """mkdtemp under work/, creating work/ first (a fresh clone has no work/ directory)."""
    b.WORK.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=prefix, dir=b.WORK))


def _cleanup_temp_tree(tmp_root: Path) -> None:
    """Rename t_b45_* tree under work/ into OS %TEMP% then native rmtree (bypasses trash shim)."""
    path = tmp_root.resolve()
    if path.parent != b.WORK.resolve() or not path.name.startswith("t_b45_"):
        raise ValueError(f"refusing to remove unexpected path: {path}")
    if not path.exists():
        return

    def _onerr(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE)
        except OSError:
            pass
        func(p)

    target = Path(tempfile.gettempdir()) / (path.name + "_rm")
    if target.exists():
        shutil.rmtree(target, onerror=_onerr)
    try:
        os.rename(path, target)
    except OSError:
        # Different drive (e.g. CI workspace on D:, %TEMP% on C:): remove in place.
        shutil.rmtree(path, onerror=_onerr)
    else:
        shutil.rmtree(target, onerror=_onerr)
    if path.exists():
        raise AssertionError(f"temp dir still present after cleanup: {path}")


def _prerun_module():
    spec = importlib.util.spec_from_file_location("prerun_verify", HERE / "prerun_verify.py")
    prv = importlib.util.module_from_spec(spec)
    sys.modules["prerun_verify"] = prv
    spec.loader.exec_module(prv)
    return prv


@unittest.skipUnless((SRC_STAGING / b.SOUNDS).is_file(), "v0.44.0 staging sounds_common not present")
class PatchSoundsSection1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SRC_STAGING / b.SOUNDS).read_bytes()

    def test_source_sha_matches_v0440(self):
        self.assertEqual(b.sha(self.raw), b.SRC_SOUNDS_SHA)

    def test_patch_inserts_only_922ec0_at_end_of_section1(self):
        out, info = b.patch_sounds(self.raw)
        self.assertEqual(len(out) - len(self.raw), 4)
        self.assertEqual(info["sec1_count_before"], 51814)
        self.assertEqual(info["sec1_count_after"], 51815)
        self.assertEqual(info["sec1_new_last_offset_hex"], "0x922ec0")
        self.assertEqual(info["rayskiye_bank_id"], 4991)
        self.assertEqual(info["budu_bank_id"], 4990)
        self.assertEqual(info["distinct_bank_ids_before"], 4991)
        self.assertEqual(info["distinct_bank_ids_after"], 4992)

        m0, m1 = na.Meta(self.raw), na.Meta(out)
        self.assertEqual(m0.data, m1.data)
        self.assertEqual(m0.index, m1.index)
        self.assertEqual(m0.tables, m1.tables)
        self.assertEqual(b.b44.ext_rel_span(m0)[2], b.b44.ext_rel_span(m1)[2])
        self.assertEqual(b.na.sound_ref_table(m0)[1], b.na.sound_ref_table(m1)[1])

        # Every original section-1 file offset still points to the exact same u32 value,
        # and the only new entry reads the rayskiye container key at file 0x922EC0.
        _, _, entries0, _ = b.section1_span(self.raw, m0)
        _, _, entries1, _ = b.section1_span(out, m1)
        self.assertEqual(entries1[:-1], entries0)
        self.assertEqual(entries1[-1], 0x922EC0)
        self.assertEqual(struct.unpack_from("<I", out, entries1[-1])[0], b.RAY_CONT_KEY)
        ids0 = b.r78.intern_ids(b.r78.reloc_keys(self.raw))
        ids1 = b.r78.intern_ids(b.r78.reloc_keys(out))
        for k, v in ids0.items():
            self.assertEqual(ids1[k], v)
        self.assertEqual(set(ids1) - set(ids0), {b.RAY_CONT_KEY})

    def test_refuses_when_rayskiye_offset_already_in_section1(self):
        m = na.Meta(self.raw)
        s1_off, c1, entries, end_off = b.section1_span(self.raw, m)
        bad_entries = entries + [b.RAY_CONT_RELOC_FILE]
        bad_raw = (self.raw[:s1_off] + struct.pack("<I", c1 + 1)
                   + struct.pack(f"<{len(bad_entries)}I", *bad_entries)
                   + self.raw[end_off:])
        with self.assertRaises(na.NativeError):
            b.patch_sounds(bad_raw)

    def test_refuses_unsorted_section1(self):
        m = na.Meta(self.raw)
        s1_off, _, entries, end_off = b.section1_span(self.raw, m)
        bad = list(entries)
        bad[-1], bad[-2] = bad[-2], bad[-1]
        bad_raw = (self.raw[:s1_off] + struct.pack("<I", len(bad))
                   + struct.pack(f"<{len(bad)}I", *bad) + self.raw[end_off:])
        with self.assertRaises(na.NativeError):
            b.patch_sounds(bad_raw)

    def test_refuses_trailing_garbage_after_ext_rel(self):
        with self.assertRaises(na.NativeError):
            b.patch_sounds(self.raw + b"\x00\x00\x00\x00")


@unittest.skipUnless((SRC_STAGING / b.MUSIC).is_file(), "v0.44.0 staging music_common not present")
class PatchMusicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SRC_STAGING / b.MUSIC).read_bytes()

    def test_patch_pairs_and_rtt_byte_exact(self):
        out, info = b.patch_music_common(self.raw)
        self.assertEqual(len(out), len(self.raw))
        self.assertEqual(info["pairs_changed"], 10)
        self.assertEqual(info["pairs_after"], [178, 10485])
        self.assertEqual(info["rayskiye_rtt_trackid_file_offset"], 7147899)
        self.assertEqual(len(info["pair_second_offset_file_list"]), 10)
        # Every raw byte diff lies inside the 11 patched u32 fields (and only 11 bytes differ).
        allowed = set()
        for off in info["pair_second_offset_file_list"] + [info["rayskiye_rtt_trackid_file_offset"]]:
            allowed.update(range(off, off + 4))
        diffs = [i for i in range(len(self.raw)) if self.raw[i] != out[i]]
        self.assertEqual(set(diffs), set(info["changed_byte_offsets"]))
        self.assertTrue(set(diffs).issubset(allowed))
        self.assertEqual(len(diffs), 11)

        m0, m1 = na.Meta(self.raw), na.Meta(out)
        self.assertEqual(m0.index, m1.index)
        self.assertEqual(m0.tables, m1.tables)
        self.assertEqual(m0.ext, m1.ext)
        self.assertEqual(m0.ext_rel, m1.ext_rel)
        self.assertEqual(m0.tail, m1.tail)
        # Stock Flash FM station, DJ class-23 wrapper and pool are completely untouched.
        for h in (0x89290E4E, 0x27E7EF58, 0x292FC1F6):
            self.assertEqual(m0.obj_bytes(m0.objects[m0.by_hash[h]]),
                             m1.obj_bytes(m1.objects[m1.by_hash[h]]))
        o16 = m1.objects[m1.by_hash[b.OUR_STATION]]
        bb = m1.obj_bytes(o16)
        for i in range(10):
            self.assertEqual(struct.unpack_from("<II", bb, 0x128 + 8 * i), (178, 10485))
            self.assertIn(8 + o16.off + 0x12C + 8 * i, set(m1.ext_rel))
        rb_r = m1.obj_bytes(m1.objects[m1.by_hash[b.RAY_RTT_HASH]])
        self.assertEqual(struct.unpack_from("<II", rb_r, 12), (1, 1005))
        rb_b = m1.obj_bytes(m1.objects[m1.by_hash[b.BUDU_RTT_HASH]])
        self.assertEqual(struct.unpack_from("<II", rb_b, 12), (1, 1003))

    def test_refuses_when_pair_already_changed_to_10485(self):
        m = na.Meta(self.raw)
        o16 = m.objects[m.by_hash[b.OUR_STATION]]
        bad = bytearray(self.raw)
        struct.pack_into("<I", bad, 8 + o16.off + 0x12C + 8 * 3, b.NEW_R2)
        with self.assertRaises(na.NativeError):
            b.patch_music_common(bytes(bad))

    def test_refuses_when_pair_count_not_ten(self):
        m = na.Meta(self.raw)
        o16 = m.objects[m.by_hash[b.OUR_STATION]]
        bad = bytearray(self.raw)
        struct.pack_into("<I", bad, 8 + o16.off + 0x124, 9)
        with self.assertRaises(na.NativeError):
            b.patch_music_common(bytes(bad))


@unittest.skipUnless((SRC_STAGING / b.RAY_AWC).is_file(), "v0.44.0 staging rayskiye AWC not present")
class PatchAwcTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SRC_STAGING / b.RAY_AWC).read_bytes()

    def test_patch_only_mk_trackid_float(self):
        out, info = b.patch_rayskiye_awc(self.raw)
        self.assertEqual(len(out), len(self.raw))
        self.assertEqual(info["mk_trackid_key_file_offset"], 140)
        self.assertEqual(info["mk_trackid_float_file_offset"], 144)
        self.assertEqual(struct.unpack_from("<f", out, 144)[0], 1005.0)
        diffs = [i for i in range(len(self.raw)) if self.raw[i] != out[i]]
        self.assertTrue(diffs and all(144 <= i < 148 for i in diffs))

    def test_refuses_missing_mk_trackid_key(self):
        bad = bytearray(self.raw)
        bad[140:144] = b"\x00\x00\x00\x00"
        with self.assertRaises(na.NativeError):
            b.patch_rayskiye_awc(bytes(bad))


class StockTrackidsAndLabelsTests(unittest.TestCase):
    @unittest.skipUnless((RE_CACHE / "russian_final.rpf").is_dir(), "RE trackid cache not present")
    def test_stock_trackids_13_locales_shape(self):
        stock, src = b.load_stock_trackids(b.DEFAULT_GAME, b.DEFAULT_VICERPF, cache_dir=RE_CACHE)
        self.assertEqual(len(stock), 13)
        for loc, d in stock.items():
            self.assertEqual(len(d), 1703)
            self.assertIn("0xDE689594", d)
            self.assertIn("Good 4 U", d["0xDE689594"])

    @unittest.skipUnless(b.DEFAULT_VICERPF.is_file() and (b.DEFAULT_GAME / "game_scarlett_master.exe").is_file(),
                         "game / vicerpf not present")
    def test_self_contained_extract_matches_re_cache(self):
        stock, src = b.load_stock_trackids(b.DEFAULT_GAME, b.DEFAULT_VICERPF)
        self.assertIn("vicerpf convert", src)
        self.assertEqual(len(stock), 13)
        if (RE_CACHE / "russian_final.rpf").is_dir():
            for loc in b.LOCALES:
                self.assertEqual(stock[loc], b._read_trackid_from_cache(RE_CACHE, loc))

    def test_patch_labels_preserves_stock_and_writes_4_keys(self):
        tmp_root = _work_temp("t_b45_lbl_")
        try:
            stock = {loc: {f"0x{0x1000 + i:08X}": f"stock-{loc}-{i}" for i in range(1702)} | {"0xDE689594": "Good 4 U"}
                     for loc in b.LOCALES}
            for loc in b.LOCALES:
                gp = tmp_root / b.trackid_rel(loc, "global.zldbmt.json")
                gp.parent.mkdir(parents=True, exist_ok=True)
                g = {"0x7D90A808": "Буду твоим пёсиком", "0x3AB8B6E1": "Райские цветы",
                     "0x2EEBD017": "POSHLAYA MOLLY", "0x00000001": "keep me"}
                gp.write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")
            info = b.patch_labels(tmp_root, stock)
            self.assertEqual(info["trackid_key_counts"], [1707])
            for loc in b.LOCALES:
                t = json.loads((tmp_root / b.trackid_rel(loc, "trackid.zldbmt.json")).read_text(encoding="utf-8"))
                g = json.loads((tmp_root / b.trackid_rel(loc, "global.zldbmt.json")).read_text(encoding="utf-8"))
                self.assertEqual(len(t), 1707)
                self.assertEqual(t["0x6AFEAE2D"], "Буду твоим пёсиком")
                self.assertEqual(t["0xF0FBBA4D"], "POSHLAYA MOLLY")
                self.assertEqual(t["0x6EA6EDA0"], "Райские цветы")
                self.assertEqual(t["0xAEAAED9F"], "POSHLAYA MOLLY")
                self.assertEqual(g["0x00000001"], "keep me")
                for k, v in stock[loc].items():
                    self.assertEqual(t[k], v)
            # Second call refuses to overwrite already-added keys.
            with self.assertRaises(na.NativeError):
                b.patch_labels(tmp_root, stock)
        finally:
            _cleanup_temp_tree(tmp_root)
        self.assertFalse(tmp_root.exists())


@unittest.skipUnless((SRC_STAGING / b.MAN).is_file(), "v0.44.0 staging tree not present")
class FullStageTests(unittest.TestCase):
    def test_build_tree_and_prerun_v45_pass_and_v44_fails(self):
        tmp_root = _work_temp("t_b45_full_")
        try:
            dst = tmp_root / "staging-v0.45.0"
            info = b.build(SRC_STAGING, dst)  # default self-contained vicerpf extract path
            self.assertEqual(info["version"], "0.45.0")
            self.assertEqual(len(info["changed"]), 17)
            self.assertEqual(len(info["added"]), 13)
            self.assertEqual(info["removed"], [])
            self.assertEqual(info["files"], 34)
            self.assertEqual(info["manifest_files_count"], 33)
            self.assertFalse((dst.parent / "staging-v0.44.0").exists())

            # Budu AWC, BankSizes, metadata table and icon byte-identical to v0.44.0 source.
            for rel in (b.BUDU_AWC, b.BANK_SIZES, "data.rpf/data/audio/radiostationmetadata.zmt",
                        "data/ttdb/ui/ttdb_ui.ttpf/radio_konchelga_fm.png"):
                self.assertEqual((SRC_STAGING / rel).read_bytes(), (dst / rel).read_bytes())

            prv = _prerun_module()
            rep45 = {"hooks": [], "arity_errors": [], "music": {}}
            ok45 = prv.check_music(dst / b.MUSIC, rep45, "v45")
            self.assertTrue(ok45, f"v45 gate failed on built staging: {rep45['music']}")
            rep44 = {"hooks": [], "arity_errors": [], "music": {}}
            ok44 = prv.check_music(dst / b.MUSIC, rep44, "v44")
            self.assertFalse(ok44, "v44 profile must reject v0.45.0 pair/RTT changes")

            # Refuses existing destination.
            with self.assertRaises(na.NativeError):
                b.build(SRC_STAGING, dst)
        finally:
            _cleanup_temp_tree(tmp_root)
        self.assertFalse(tmp_root.exists(), f"temp dir leaked: {tmp_root}")

    def test_refuses_wrong_source_manifest_version(self):
        tmp_root = _work_temp("t_b45_ver_")
        try:
            src = tmp_root / "src_badver"
            shutil.copytree(SRC_STAGING, src)
            man = json.loads((src / b.MAN).read_text(encoding="utf-8"))
            man["version"] = "0.43.0"
            (src / b.MAN).write_text(json.dumps(man, indent=2), encoding="utf-8")
            dst = tmp_root / "staging-should-not-exist"
            with self.assertRaises(na.NativeError):
                b.build(src, dst)
            self.assertFalse(dst.exists())
        finally:
            _cleanup_temp_tree(tmp_root)
        self.assertFalse(tmp_root.exists())


if __name__ == "__main__":
    unittest.main()
