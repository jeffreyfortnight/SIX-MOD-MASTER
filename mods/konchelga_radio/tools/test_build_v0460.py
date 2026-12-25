#!/usr/bin/env python3
"""Tests for build_v0460 (3-track pilot: beamer_boy chain, tag split, flags_byte=3, sounds/bank/labels)."""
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
import build_v0460 as b  # noqa: E402
import native_author as na  # noqa: E402

SRC_STAGING = b.WORK / "build/staging-v0.45.0"


def _work_temp(prefix: str) -> Path:
    """mkdtemp under work/, creating work/ first (a fresh clone has no work/ directory)."""
    b.WORK.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=prefix, dir=b.WORK))


def _cleanup_temp_tree(tmp_root: Path) -> None:
    """Rename t_b46_* tree under work/ into OS %TEMP% then native rmtree (bypasses trash shim)."""
    path = tmp_root.resolve()
    if path.parent != b.WORK.resolve() or not path.name.startswith("t_b46_"):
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


@unittest.skipUnless((SRC_STAGING / b.MUSIC).is_file(), "v0.45.0 staging music_common not present")
class PatchMusicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SRC_STAGING / b.MUSIC).read_bytes()

    def test_source_sha_matches_v0450(self):
        self.assertEqual(b.sha(self.raw), b.SRC_MUSIC_SHA)

    def test_patch_music_graph_and_byte_diffs(self):
        out, info = b.patch_music_common(self.raw)
        self.assertEqual(len(out) - len(self.raw), b.MUSIC_FILE_DELTA)
        self.assertEqual(info["data_delta"], 368)
        self.assertEqual(info["tl_count_before"], 2)
        self.assertEqual(info["tl_count_after"], 3)
        self.assertEqual(info["tl_rows_after"], [98219, 98220, 98228])
        self.assertEqual(info["flags_byte_after"], 3)
        self.assertEqual(info["tags"]["rayskiye"], "0xe53e38cb")
        self.assertEqual(info["tags"]["beamer"], "0x95e3b5a7")
        self.assertEqual(info["beamer_rtt"]["trackid"], 1006)
        self.assertEqual(info["beamer_rtb"]["entries"],
                         [[1810, 32], [25938, 80], [56643, 32], [80773, 112],
                          [123748, 16], [136044, 113], [179416, 2]])
        # Old data bytes: only station +0x184 and TL +0x48/+0x54 differ (6 bytes total).
        st_off = 0x6D11BC
        tl_off = 0x6D1043
        exp_changed = sorted([st_off + 0x184] + list(range(tl_off + 0x48, tl_off + 0x49))
                             + list(range(tl_off + 0x54, tl_off + 0x58)))
        self.assertEqual(info["old_data_changed_offsets"], exp_changed)
        self.assertEqual(info["old_data_bytes_changed"], 6)

        m0, m1 = na.Meta(self.raw), na.Meta(out)
        self.assertEqual(m0.tables, m1.tables)
        self.assertEqual(m0.sections, m1.sections)
        self.assertEqual(len(m1.objects), len(m0.objects) + 6)
        self.assertEqual(len(m1.ext), len(m0.ext) + 4)
        self.assertEqual(len(m1.ext_rel), len(m0.ext_rel) + 4)
        # ext row 98213 repointed, all other old ext rows unchanged
        self.assertEqual(m1.ext[98213], (b.RAY_TAG, 4))
        self.assertEqual(m1.ext[98212], (b.BUDU_TAG, 4))
        self.assertEqual(m1.ext[98214:98225], m0.ext[98214:98225])
        self.assertEqual(m1.ext[98225:], [(b.BEAMER_SOUND, 2), (b.BEAMER_TITLE, 4),
                                          (b.BEAMER_TAG, 4), (b.BEAMER_TRACK, 4)])
        # station flags / TL
        st1 = m1.objects[m1.by_hash[b.OUR_STATION]]
        bst1 = m1.obj_bytes(st1)
        self.assertEqual(struct.unpack_from("<I", bst1, 0x184)[0], 3)
        self.assertEqual(struct.unpack_from("<I", bst1, 0x38)[0], 6)
        self.assertEqual([struct.unpack_from("<II", bst1, 0x128 + 8 * i) for i in range(10)],
                         [(178, 10485)] * 10)
        tl1 = m1.objects[m1.by_hash[b.OUR_TL]]
        btl1 = m1.obj_bytes(tl1)
        self.assertEqual(struct.unpack_from("<III", btl1, 0x48), (3, 98219, 98220))
        self.assertEqual(struct.unpack_from("<I", btl1, 0x54)[0], 98228)
        # old objects unchanged except station and TL
        changed = [o.hash for o in m0.objects if m0.obj_bytes(o) != m1.obj_bytes(m1.objects[m1.by_hash[o.hash]])]
        self.assertEqual(sorted(changed), sorted([b.OUR_STATION, b.OUR_TL]))
        # new objects bytes
        self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[b.RAY_TAG]]), b.build_tag_bytes())
        self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[b.BEAMER_TAG]]), b.build_tag_bytes())
        self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[b.BEAMER_TITLE]]),
                         b.build_title_bytes(b.BEAMER_TITLE, b"BEAMER BOY", 98227))
        self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[b.BEAMER_TRACK]]),
                         b.build_track_bytes(b.BEAMER_TRACK, 98225, 98226))
        self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[b.BEAMER_RTT]]), b.build_rtt_bytes(1006))
        self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[b.BEAMER_RTB]]), b.build_rtb_bytes(b.beamer_cue_grid()))
        # relocations of new fields
        for r in (8 + tl1.off + 0x54, 8 + m1.objects[m1.by_hash[b.BEAMER_TITLE]].off + 0x64,
                  8 + m1.objects[m1.by_hash[b.BEAMER_TRACK]].off + 0x0C,
                  8 + m1.objects[m1.by_hash[b.BEAMER_TRACK]].off + 0x10):
            self.assertIn(r, set(m1.ext_rel))
        # old RTT untouched
        self.assertEqual(struct.unpack_from("<II", m1.obj_bytes(m1.objects[m1.by_hash[b.BUDU_RTT]]), 12), (1, 1003))
        self.assertEqual(struct.unpack_from("<II", m1.obj_bytes(m1.objects[m1.by_hash[b.RAY_RTT]]), 12), (1, 1005))

    def test_refuses_wrong_tl_count(self):
        m = na.Meta(self.raw)
        tl = m.objects[m.by_hash[b.OUR_TL]]
        bad = bytearray(self.raw)
        struct.pack_into("<I", bad, 8 + tl.off + 0x48, 3)
        with self.assertRaises(na.NativeError):
            b.patch_music_common(bytes(bad))

    def test_refuses_flags_already_three(self):
        m = na.Meta(self.raw)
        st = m.objects[m.by_hash[b.OUR_STATION]]
        bad = bytearray(self.raw)
        struct.pack_into("<I", bad, 8 + st.off + 0x184, 3)
        with self.assertRaises(na.NativeError):
            b.patch_music_common(bytes(bad))

    def test_refuses_rayskiye_tag_already_split(self):
        m = na.Meta(self.raw)
        # ext table is near EOF; mutate ext[98213] hash in a copy via Meta offsets is awkward ->
        # instead patch title_ray +0x64 row to another existing row (98212) and expect failure.
        tr = m.objects[m.by_hash[b.RAY_TITLE]]
        bad = bytearray(self.raw)
        struct.pack_into("<I", bad, 8 + tr.off + 0x64, 98212)
        with self.assertRaises(na.NativeError):
            b.patch_music_common(bytes(bad))


@unittest.skipUnless((SRC_STAGING / b.SOUNDS).is_file(), "v0.45.0 staging sounds_common not present")
class PatchSoundsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SRC_STAGING / b.SOUNDS).read_bytes()

    def test_patch_sounds_sections_sref_table1(self):
        out, info = b.patch_sounds(self.raw)
        self.assertEqual(len(out) - len(self.raw), 130)
        self.assertEqual(info["data_len_before"], 0x922ECB)
        self.assertEqual(info["data_len_after"], 0x922EF9)
        self.assertEqual(info["sref_count_after"], 198196)
        self.assertEqual(info["beamer_sref_row"], 198195)
        self.assertEqual(info["sec1_count_after"], 51816)
        self.assertEqual(info["sec1_new_last_hex"], "0x922eee")
        self.assertEqual(info["beamer_bank_id"], 4992)
        self.assertEqual(info["distinct_bank_ids_before"], 4992)
        self.assertEqual(info["distinct_bank_ids_after"], 4993)
        self.assertEqual(info["ext_rel_count_after"], 363171)
        self.assertEqual(info["table1_count_after"], 4993)
        self.assertEqual(info["table1_name4992"], r"Core.RadioStation.flash_fm\beamer_boy")
        self.assertEqual(info["table1_payload_after"], 250888)

        m0, m1 = na.Meta(self.raw), na.Meta(out)
        self.assertEqual(len(m1.objects), len(m0.objects) + 2)
        self.assertEqual(m1.tables[0], m0.tables[0])
        # old objects unchanged
        for o0 in m0.objects:
            o1 = m1.objects[m1.by_hash[o0.hash]]
            self.assertEqual((o1.off, o1.size, o1.cls), (o0.off, o0.size, o0.cls))
            self.assertEqual(m1.obj_bytes(o1), m0.obj_bytes(o0))
        c8 = m1.obj_bytes(m1.objects[m1.by_hash[b.BEAMER_SOUND]])
        lf = m1.obj_bytes(m1.objects[m1.by_hash[b.BEAMER_LEAF]])
        self.assertEqual(len(c8), 25)
        self.assertEqual(len(lf), 21)
        self.assertEqual(c8[:15], na.SOUND_CLASS8_HEADER)
        self.assertEqual(struct.unpack_from("<I", c8, 15)[0], 180094)
        self.assertEqual(c8[19:21], b"\x0c\x01")
        self.assertEqual(struct.unpack_from("<I", c8, 21)[0], 198195)
        self.assertEqual(struct.unpack_from("<II", lf, 2), (b.BEAMER_CONTAINER, b.BEAMER_WAVE))
        self.assertEqual(lf[10:13], b"\x00\x00\x02")
        self.assertEqual(struct.unpack_from("<II", lf, 13), (177187, 177188))
        _, rows = na.sound_ref_table(m1)
        self.assertEqual(rows[198195], (b.BEAMER_LEAF, 2))
        self.assertEqual(rows[:198195], na.sound_ref_table(m0)[1])
        # section1 & ext_rel read-back
        raw_s1 = m1.tail
        n0 = struct.unpack_from("<I", raw_s1, 0)[0]
        s1_at = 4 + 4 * n0
        c1 = struct.unpack_from("<I", raw_s1, s1_at)[0]
        entries = list(struct.unpack_from(f"<{c1}I", raw_s1, s1_at + 4))
        self.assertEqual(c1, 51816)
        self.assertEqual(entries[-1], 0x922EEE)
        self.assertEqual(entries[:-1], list(struct.unpack_from("<51815I", m0.tail, 4 + 4 * struct.unpack_from("<I", m0.tail, 0)[0] + 4)))
        self.assertEqual(struct.unpack_from("<I", out, 0x922EEE)[0], b.BEAMER_CONTAINER)
        ids = b.r78.intern_ids(b.r78.reloc_keys(out))
        self.assertEqual(ids[b.BEAMER_CONTAINER], 4992)
        self.assertEqual(ids[0x4309E344], 4990)
        self.assertEqual(ids[0x5AD782C9], 4991)

    def test_refuses_trailing_garbage_after_ext_rel(self):
        with self.assertRaises(na.NativeError):
            b.patch_sounds(self.raw + b"\x00\x00\x00\x00")

    def test_refuses_when_beamer_container_already_present(self):
        # change an existing budu/rayskiye leaf key to the beamer key -> duplicate guard must fire
        m = na.Meta(self.raw)
        lf = m.objects[m.by_hash[0x70AF47E1]]
        bad = bytearray(self.raw)
        struct.pack_into("<I", bad, 8 + lf.off + 2, b.BEAMER_CONTAINER)
        with self.assertRaises(na.NativeError):
            b.patch_sounds(bytes(bad))

    def test_refuses_unsorted_section1(self):
        m = na.Meta(self.raw)
        tail = m.tail
        n0 = struct.unpack_from("<I", tail, 0)[0]
        s1_at = 4 + 4 * n0
        c1 = struct.unpack_from("<I", tail, s1_at)[0]
        entries = list(struct.unpack_from(f"<{c1}I", tail, s1_at + 4))
        entries[-1], entries[-2] = entries[-2], entries[-1]
        bad_tail = tail[:s1_at] + struct.pack("<I", c1) + struct.pack(f"<{c1}I", *entries) + tail[s1_at + 4 + 4 * c1:]
        bad = self.raw[:m.index_end] + bad_tail
        with self.assertRaises(na.NativeError):
            b.patch_sounds(bad)


@unittest.skipUnless((SRC_STAGING / b.BANK_SIZES).is_file(), "v0.45.0 staging BankSizes not present")
class PatchBankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SRC_STAGING / b.BANK_SIZES).read_bytes()

    def test_patch_bank_appends_row_and_shifts_following(self):
        out, info = b.patch_bank(self.raw)
        self.assertEqual(len(out) - len(self.raw), 24)
        self.assertEqual(info["rows_before"], 5957)
        self.assertEqual(info["rows_after"], 5958)
        self.assertEqual(info["new_row"]["key"], "0xb1fa7d86")
        self.assertEqual(info["new_row"]["size"], 6195696)
        self.assertEqual(info["objects_shifted_after_insert"], 2)
        m0, m1 = na.Meta(self.raw), na.Meta(out)
        self.assertEqual(m0.tables, m1.tables)
        self.assertEqual(m0.tail, m1.tail)
        self.assertEqual(len(m1.objects), len(m0.objects))
        ins = info["insert_at"]
        for o0 in m0.objects:
            o1 = m1.objects[m1.by_hash[o0.hash]]
            self.assertEqual(o1.off, o0.off + (24 if o0.off >= ins else 0))
            if o0.hash == b.BANK_OBJ:
                self.assertEqual(o1.size, o0.size + 24)
                b0, b1 = m0.obj_bytes(o0), m1.obj_bytes(o1)
                self.assertEqual(struct.unpack_from("<I", b1, 8)[0], 5958)
                self.assertEqual(b1[:8], b0[:8])
                self.assertEqual(b1[12:12 + o0.size - 12], b0[12:])
                self.assertEqual(struct.unpack_from("<6I", b1, 12 + 24 * 5957), b.BANK_ROW_BEAMER)
            else:
                self.assertEqual(o1.size, o0.size)
                self.assertEqual(m1.obj_bytes(o1), m0.obj_bytes(o0))
        self.assertEqual(struct.unpack_from("<6I", out, info["budu_row_file_offset"]), b.BANK_ROW_BUDU)
        self.assertEqual(struct.unpack_from("<6I", out, info["rayskiye_row_file_offset"]), b.BANK_ROW_RAY)
        self.assertEqual(struct.unpack_from("<6I", out, info["beamer_row_file_offset"]), b.BANK_ROW_BEAMER)

    def test_refuses_when_beamer_row_already_present(self):
        m = na.Meta(self.raw)
        o = m.objects[m.by_hash[b.BANK_OBJ]]
        bad = bytearray(self.raw)
        struct.pack_into("<I", bad, 8 + o.off + 12 + 24 * 5956, b.BEAMER_CONTAINER)
        with self.assertRaises(na.NativeError):
            b.patch_bank(bytes(bad))


class CheckAwcTests(unittest.TestCase):
    @unittest.skipUnless(b.BEAMER_ASSET.is_file(), "beamer_boy.awc asset not present")
    def test_beamer_awc_gate(self):
        raw = b.BEAMER_ASSET.read_bytes()
        info = b.check_beamer_awc(raw)
        self.assertEqual(info["sha256"], b.BEAMER_AWC_SHA)
        self.assertEqual(info["size"], 6195696)
        self.assertEqual(info["cid"], "0x1c520ddd")
        self.assertEqual(info["ns"], 17289022)
        self.assertEqual(info["duration_ms"], 180094)
        self.assertEqual(info["packets"], 9006)
        self.assertEqual(info["packet_size"], 640)
        self.assertEqual(info["blocks"], 12)
        self.assertEqual(info["markers"], 21)
        self.assertEqual(info["mk_trackid"], 1006.0)

    @unittest.skipUnless(b.BEAMER_ASSET.is_file(), "beamer_boy.awc asset not present")
    def test_refuses_wrong_trackid_marker(self):
        raw = bytearray(b.BEAMER_ASSET.read_bytes())
        key = struct.pack("<I", 0xA6D93246)
        pos = raw.find(key)
        self.assertNotEqual(pos, -1)
        struct.pack_into("<f", raw, pos + 4, 1005.0)
        with self.assertRaises(na.NativeError):
            b.check_beamer_awc(bytes(raw))


class LabelsTests(unittest.TestCase):
    def test_patch_labels_preserves_and_adds_three_keys(self):
        tmp_root = _work_temp("t_b46_lbl_")
        try:
            for loc in b.LOCALES:
                gp = tmp_root / b.trackid_rel(loc, "global.zldbmt.json")
                tp = tmp_root / b.trackid_rel(loc, "trackid.zldbmt.json")
                gp.parent.mkdir(parents=True, exist_ok=True)
                g = {
                    "0x7D90A808": "Буду твоим пёсиком",
                    "0x3AB8B6E1": "Райские цветы",
                    "0x2EEBD017": "POSHLAYA MOLLY",
                    "0x6AFEAE2D": "Буду твоим пёсиком",
                    "0xF0FBBA4D": "POSHLAYA MOLLY",
                    "0x6EA6EDA0": "Райские цветы",
                    "0xAEAAED9F": "POSHLAYA MOLLY",
                    "0x00000001": "keep me",
                }
                gp.write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")
                t = {f"0x{0x1000 + i:08X}": f"stock-{loc}-{i}" for i in range(1702)}
                t.update({
                    "0xDE689594": "Good 4 U",
                    "0x6AFEAE2D": "Буду твоим пёсиком",
                    "0xF0FBBA4D": "POSHLAYA MOLLY",
                    "0x6EA6EDA0": "Райские цветы",
                    "0xAEAAED9F": "POSHLAYA MOLLY",
                })
                tp.write_text(json.dumps(t, ensure_ascii=False, indent=2), encoding="utf-8")
            info = b.patch_labels(tmp_root)
            self.assertEqual(info["trackid_keys"], 1709)
            self.assertEqual(info["locale_count"], 13)
            for loc in b.LOCALES:
                t = json.loads((tmp_root / b.trackid_rel(loc, "trackid.zldbmt.json")).read_text(encoding="utf-8"))
                g = json.loads((tmp_root / b.trackid_rel(loc, "global.zldbmt.json")).read_text(encoding="utf-8"))
                self.assertEqual(len(t), 1709)
                self.assertEqual(t["0x3A9C04A7"], "Beamer Boy")
                self.assertEqual(t["0x479B9EAA"], "POSHLAYA MOLLY")
                self.assertEqual(g["0xB417AB3E"], "Beamer Boy")
                self.assertEqual(g["0x3A9C04A7"], "Beamer Boy")
                self.assertEqual(g["0x479B9EAA"], "POSHLAYA MOLLY")
                self.assertEqual(g["0x00000001"], "keep me")
                self.assertEqual(len(g), 11)
            with self.assertRaises(na.NativeError):
                b.patch_labels(tmp_root)
        finally:
            _cleanup_temp_tree(tmp_root)
        self.assertFalse(tmp_root.exists())


@unittest.skipUnless((SRC_STAGING / b.MAN).is_file(), "v0.45.0 staging tree not present")
class FullStageTests(unittest.TestCase):
    def test_build_tree_and_prerun_v46_pass_v45_fail(self):
        tmp_root = _work_temp("t_b46_full_")
        try:
            dst = tmp_root / "staging-v0.46.0"
            info = b.build(SRC_STAGING, dst)
            self.assertEqual(info["version"], "0.46.0")
            self.assertEqual(len(info["changed"]), 30)
            self.assertEqual(info["added"], [b.AWC_BEAMER])
            self.assertEqual(info["removed"], [])
            self.assertEqual(info["files"], 35)
            self.assertEqual(info["manifest_files_count"], 34)
            # Budu / rayskiye AWC, zmt and icon byte-identical to v0.45.0 source.
            for rel in (b.AWC_BUDU, b.AWC_RAY, "data.rpf/data/audio/radiostationmetadata.zmt",
                        "data/ttdb/ui/ttdb_ui.ttpf/radio_konchelga_fm.png"):
                self.assertEqual((SRC_STAGING / rel).read_bytes(), (dst / rel).read_bytes())
            self.assertEqual((dst / b.AWC_BEAMER).read_bytes(), b.BEAMER_ASSET.read_bytes())

            prv = _prerun_module()
            rep46 = {"hooks": [], "arity_errors": [], "music": {}}
            ok46 = prv.check_music(dst / b.MUSIC, rep46, "v46")
            self.assertTrue(ok46, f"v46 gate failed on built staging: {rep46['music']}")
            rep45 = {"hooks": [], "arity_errors": [], "music": {}}
            ok45 = prv.check_music(dst / b.MUSIC, rep45, "v45")
            self.assertFalse(ok45, "v45 profile must reject v0.46.0 (3 tracks / flags 3 / beamer labels)")

            with self.assertRaises(na.NativeError):
                b.build(SRC_STAGING, dst)
        finally:
            _cleanup_temp_tree(tmp_root)
        self.assertFalse(tmp_root.exists(), f"temp dir leaked: {tmp_root}")

    def test_refuses_wrong_source_manifest_version(self):
        tmp_root = _work_temp("t_b46_ver_")
        try:
            src = tmp_root / "src_badver"
            shutil.copytree(SRC_STAGING, src)
            man = json.loads((src / b.MAN).read_text(encoding="utf-8"))
            man["version"] = "0.44.0"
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
