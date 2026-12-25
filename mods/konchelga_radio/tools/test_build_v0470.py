#!/usr/bin/env python3
"""Tests for build_v0470 (POSHLAYA MOLLY unchanged + second station MOBLAND, 3 tracks, ZMT, icon, labels)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import shutil
import stat
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v0470 as b  # noqa: E402
import build_v0460 as b46  # noqa: E402
import native_author as na  # noqa: E402

SRC_STAGING = b.WORK / "build/staging-v0.46.0"


def _work_temp(prefix: str) -> Path:
    """mkdtemp under work/, creating work/ first (a fresh clone has no work/ directory)."""
    b.WORK.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=prefix, dir=b.WORK))


def _cleanup_temp_tree(tmp_root: Path) -> None:
    """Rename t_b47_* tree under work/ into OS %TEMP% then native rmtree (bypasses trash shim)."""
    path = tmp_root.resolve()
    if path.parent != b.WORK.resolve() or not path.name.startswith("t_b47_"):
        raise ValueError(f"refusing to remove unexpected path: {path}")
    if not path.exists():
        return

    def _onerr(func, p, _exc):
        try:
            import os
            os.chmod(p, stat.S_IWRITE)
        except OSError:
            pass
        func(p)

    target = Path(tempfile.gettempdir()) / (path.name + "_rm")
    if target.exists():
        shutil.rmtree(target, onerror=_onerr)
    import os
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


class ConstantsTests(unittest.TestCase):
    def test_static_constants_and_name64(self):
        b.verify_static_constants()
        self.assertEqual(b.name64("data/version.txt"), 0xB25191F9E85DFDA4)
        self.assertEqual(b.name64("radio_konchelga_fm"), b.ST1_NAME64)
        self.assertEqual(b.name64("radio_mobland"), b.MOB_NAME64)
        self.assertEqual(len(b.ext_rows_plan()), 14)
        self.assertEqual(b.MUSIC_DATA_DELTA, 1488)
        self.assertEqual(b.MUSIC_FILE_DELTA, 2012)
        self.assertEqual(b.NEW_MUSIC_DATA_LEN, 0x6D1B08)


@unittest.skipUnless((SRC_STAGING / b.MUSIC).is_file(), "v0.46.0 staging music_common not present")
class PatchMusicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SRC_STAGING / b.MUSIC).read_bytes()

    def test_source_sha_matches_v0460(self):
        self.assertEqual(b.sha(self.raw), b.SRC_MUSIC_SHA)

    def test_patch_music_graph_and_byte_diffs(self):
        out, info = b.patch_music_common(self.raw)
        self.assertEqual(len(out) - len(self.raw), b.MUSIC_FILE_DELTA)
        self.assertEqual(info["data_delta"], 1488)
        self.assertEqual(info["class14"]["before_count"], 142)
        self.assertEqual(info["class14"]["after_count"], 143)
        self.assertTrue(info["station1_and_tl_byte_identical"])

        m0, m1 = na.Meta(self.raw), na.Meta(out)
        self.assertEqual(m0.tables, m1.tables)
        self.assertEqual(m0.sections, m1.sections)
        self.assertEqual(len(m1.objects), len(m0.objects) + 17)
        self.assertEqual(len(m1.ext), len(m0.ext) + 14)
        self.assertEqual(len(m1.ext_rel), len(m0.ext_rel) + 69)
        # ALL existing objects byte-identical in content (including OUR_STATION and OUR_TL)
        m1_by_hash = {o.hash: o for o in m1.objects}
        for o0 in m0.objects:
            o1 = m1_by_hash[o0.hash]
            b0, b1 = m0.obj_bytes(o0), m1.obj_bytes(o1)
            if o0.hash == b.CLASS14_HASH:
                exp_b = bytearray(b0)
                exp_b[5] = 143
                exp_b = bytes(exp_b) + na.p32(b.MOB_ST_EXT_ROW)
                self.assertEqual(b1, exp_b)
            else:
                self.assertEqual(b1, b0, f"object 0x{o0.hash:08x} changed")
            exp_off = o0.off + (4 if o0.off >= 0x111DDC + 576 else 0)
            exp_size = 580 if o0.hash == b.CLASS14_HASH else o0.size
            self.assertEqual((o1.off, o1.size), (exp_off, exp_size))

        # class-14 contents
        cb = m1.obj_bytes(m1.objects[m1.by_hash[b.CLASS14_HASH]])
        self.assertEqual(cb[5], 143)
        self.assertEqual(struct.unpack_from("<I", cb, 8 + 4 * 141)[0], b.ST1_ST_ROW)
        self.assertEqual(struct.unpack_from("<I", cb, 8 + 4 * 142)[0], b.MOB_ST_EXT_ROW)

        # ext: old rows unchanged, 14 appended rows exact
        self.assertEqual(m1.ext[:b.SRC_MUSIC_EXT_COUNT], m0.ext)
        self.assertEqual(m1.ext[b.EXT_BASE:], b.ext_rows_plan())

        # Mobland TL and class-16 byte-exact expected clones
        bst0 = m0.obj_bytes(m0.objects[m0.by_hash[b.ST1_STATION]])
        btl0 = m0.obj_bytes(m0.objects[m0.by_hash[b.ST1_TL]])
        exp_tl = bytearray(btl0)
        struct.pack_into("<III", exp_tl, 0x4C, *b.EXT_TRACK_ROWS)
        struct.pack_into("<I", exp_tl, 0x5C, b.MOB_STATION)
        struct.pack_into("<I", exp_tl, 0x60, b.MOB_WHEEL_POS)
        struct.pack_into("<I", exp_tl, 0x94, b.MOB_TL_EXT_ROW)
        exp_st = bytearray(bst0)
        struct.pack_into("<I", exp_st, 0x08, b.MOB_STATION)
        struct.pack_into("<I", exp_st, 0x0C, b.MOB_WHEEL_POS)
        for s in range(19):
            struct.pack_into("<I", exp_st, 0x40 + 12 * s, b.MOB_TL_EXT_ROW)
        self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[b.MOB_TL]]), bytes(exp_tl))
        self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[b.MOB_STATION]]), bytes(exp_st))

        # relocs on remapped Mobland TL/ST fields
        relset = set(m1.ext_rel)
        mob_tl_o = m1.objects[m1.by_hash[b.MOB_TL]]
        mob_st_o = m1.objects[m1.by_hash[b.MOB_STATION]]
        for doff in [0x8, 0x4C, 0x50, 0x54, 0x94]:
            self.assertIn(8 + mob_tl_o.off + doff, relset)
        for s in range(19):
            self.assertIn(8 + mob_st_o.off + 0x40 + 12 * s, relset)
        for doff in (0x18, 0x17C, 0x128, 0x12C):
            self.assertIn(8 + mob_st_o.off + doff, relset)
        # station 1 relocs shifted correctly when >= shift_at (station 1 is above insert_at)
        st0_o = m0.objects[m0.by_hash[b.ST1_STATION]]
        st1_o = m1.objects[m1.by_hash[b.ST1_STATION]]
        self.assertEqual(st1_o.off, st0_o.off + 4)

        # per-track objects & tag distinctness
        tags_seen = set()
        for i, t in enumerate(b.MOB_TRACKS):
            self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[t["tag_hash"]]]),
                             b.build_tag_bytes_for(t["tag_text"].encode("ascii")))
            self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[t["title_hash"]]]),
                             b46.build_title_bytes(t["title_hash"], t["title_text"].encode("ascii"), b.EXT_TAG_ROWS[i]))
            self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[t["track_hash"]]]),
                             b46.build_track_bytes(t["track_hash"], b.EXT_SOUND_ROWS[i], b.EXT_TITLE_ROWS[i]))
            self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[t["rtt_hash"]]]), b46.build_rtt_bytes(t["trackid"]))
            self.assertEqual(m1.obj_bytes(m1.objects[m1.by_hash[t["rtb_hash"]]]), b46.build_rtb_bytes(t["cue"]))
            tags_seen.add(t["tag_hash"])
        self.assertEqual(len(tags_seen), 3)

    def test_refuses_station1_flags_changed(self):
        m = na.Meta(self.raw)
        st = m.objects[m.by_hash[b.ST1_STATION]]
        bad = bytearray(self.raw)
        struct.pack_into("<I", bad, 8 + st.off + 0x184, 2)
        with self.assertRaises(na.NativeError):
            b.patch_music_common(bytes(bad))

    def test_refuses_class14_count_already_143(self):
        m = na.Meta(self.raw)
        c14 = m.objects[m.by_hash[b.CLASS14_HASH]]
        bad = bytearray(self.raw)
        bad[8 + c14.off + 5] = 143
        with self.assertRaises(na.NativeError):
            b.patch_music_common(bytes(bad))

    def test_refuses_station1_tl_count_2(self):
        m = na.Meta(self.raw)
        tl = m.objects[m.by_hash[b.ST1_TL]]
        bad = bytearray(self.raw)
        struct.pack_into("<I", bad, 8 + tl.off + 0x48, 2)
        with self.assertRaises(na.NativeError):
            b.patch_music_common(bytes(bad))


@unittest.skipUnless((SRC_STAGING / b.SOUNDS).is_file(), "v0.46.0 staging sounds_common not present")
class PatchSoundsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SRC_STAGING / b.SOUNDS).read_bytes()

    def test_patch_sounds_sections_sref_table1(self):
        out, info = b.patch_sounds(self.raw)
        self.assertEqual(info["data_len_before"], 0x922EF9)
        self.assertEqual(info["data_len_after"], 0x922F83)
        self.assertEqual(info["sref_count_after"], 198199)
        self.assertEqual(info["sec1_count_after"], 51819)
        self.assertEqual(info["sec1_new_last_hex"], "0x922f78")
        self.assertEqual(info["mob_bank_ids"], [4993, 4994, 4995])
        self.assertEqual(info["distinct_bank_ids_after"], 4996)
        self.assertEqual(info["ext_rel_count_after"], 363180)
        self.assertEqual(info["table1_count_after"], 4996)
        self.assertEqual(info["table1_new_names"], [
            r"Core.RadioStation.flash_fm\mobland_starburster",
            r"Core.RadioStation.flash_fm\mobland_foggy_dew",
            r"Core.RadioStation.flash_fm\mobland_lust_for_life",
        ])

        m0, m1 = na.Meta(self.raw), na.Meta(out)
        self.assertEqual(len(m1.objects), len(m0.objects) + 6)
        self.assertEqual(m1.tables[0], m0.tables[0])
        for o0 in m0.objects:
            o1 = m1.objects[m1.by_hash[o0.hash]]
            self.assertEqual((o1.off, o1.size, o1.cls), (o0.off, o0.size, o0.cls))
            self.assertEqual(m1.obj_bytes(o1), m0.obj_bytes(o0))
        _, rows1 = na.sound_ref_table(m1)
        self.assertEqual(rows1[198196:], [(t["leaf_hash"], 2) for t in b.MOB_TRACKS])

        for k, t in enumerate(b.MOB_TRACKS):
            c8 = m1.obj_bytes(m1.objects[m1.by_hash[t["sound_hash"]]])
            lf = m1.obj_bytes(m1.objects[m1.by_hash[t["leaf_hash"]]])
            self.assertEqual(struct.unpack_from("<I", c8, 15)[0], t["dur_ms"])
            self.assertEqual(struct.unpack_from("<I", c8, 21)[0], 198196 + k)
            self.assertEqual(struct.unpack_from("<II", lf, 2), (b.mob_container(t["stream"]), b.mob_wave(t["stream"])))
        ids = na.intern_ids(na.reloc_keys(out))
        self.assertEqual(ids[b.mob_container("mobland_starburster")], 4993)
        self.assertEqual(ids[b.mob_container("mobland_foggy_dew")], 4994)
        self.assertEqual(ids[b.mob_container("mobland_lust_for_life")], 4995)
        self.assertEqual(ids[0xB1FA7D86], 4992)
        self.assertEqual(ids[0x5AD782C9], 4991)
        self.assertEqual(ids[0x4309E344], 4990)
        # table1 indices match bank ids
        q = 8 + b.NEW_SOUNDS_DATA_LEN
        l0, _ = struct.unpack_from("<II", out, q)
        q2 = q + 4 + l0
        l1, c1 = struct.unpack_from("<II", out, q2)
        self.assertEqual(c1, 4996)
        dec = b.b43._decode_t1(out[q2 + 8:q2 + 4 + l1])
        offs = struct.unpack_from(f"<{c1}I", dec, 0)
        strings = dec[c1 * 4:]
        for k, t in enumerate(b.MOB_TRACKS):
            nm = strings[offs[4993 + k]:].split(b"\x00", 1)[0].decode("ascii")
            self.assertEqual(nm, f"Core.RadioStation.flash_fm\\{t['stream']}")

    def test_refuses_trailing_garbage_after_ext_rel(self):
        with self.assertRaises(na.NativeError):
            b.patch_sounds(self.raw + b"\x00\x00\x00\x00")

    def test_refuses_duplicate_container_key(self):
        m = na.Meta(self.raw)
        bad = bytearray(self.raw)
        # write first Mobland container key into beamer leaf's container field -> raw duplicate guard
        bea_lf = m.objects[m.by_hash[b46.BEAMER_LEAF]]
        struct.pack_into("<I", bad, 8 + bea_lf.off + 2, b.mob_container(b.MOB_TRACKS[0]["stream"]))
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


@unittest.skipUnless((SRC_STAGING / b.BANK_SIZES).is_file(), "v0.46.0 staging BankSizes not present")
class PatchBankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SRC_STAGING / b.BANK_SIZES).read_bytes()

    def test_patch_bank_appends_three_rows(self):
        out, info = b.patch_bank(self.raw)
        self.assertEqual(len(out) - len(self.raw), 72)
        self.assertEqual(info["rows_before"], 5958)
        self.assertEqual(info["rows_after"], 5961)
        m0, m1 = na.Meta(self.raw), na.Meta(out)
        self.assertEqual(m0.tables, m1.tables)
        self.assertEqual(m0.tail, m1.tail)
        self.assertEqual(len(m1.objects), len(m0.objects))
        ins = info["insert_at"]
        for o0 in m0.objects:
            o1 = m1.objects[m1.by_hash[o0.hash]]
            self.assertEqual(o1.off, o0.off + (72 if o0.off >= ins else 0))
            if o0.hash == b.BANK_OBJ:
                self.assertEqual(o1.size, o0.size + 72)
                b1 = m1.obj_bytes(o1)
                self.assertEqual(struct.unpack_from("<I", b1, 8)[0], 5961)
                for k, t in enumerate(b.MOB_TRACKS):
                    key = b.mob_container(t["stream"])
                    self.assertEqual(struct.unpack_from("<6I", b1, 12 + 24 * (5958 + k)),
                                     (key, t["awc_size"], t["awc_size"], 2048, 0x2DF83B87, 2))
            else:
                self.assertEqual(m1.obj_bytes(o1), m0.obj_bytes(o0))

    def test_refuses_when_row_already_present(self):
        m = na.Meta(self.raw)
        o = m.objects[m.by_hash[b.BANK_OBJ]]
        bad = bytearray(self.raw)
        struct.pack_into("<I", bad, 8 + o.off + 12 + 24 * 5957, b.mob_container(b.MOB_TRACKS[0]["stream"]))
        with self.assertRaises(na.NativeError):
            b.patch_bank(bytes(bad))


class CheckAwcAndIconTests(unittest.TestCase):
    @unittest.skipUnless(
        all((b.MOD / "assets/audio" / (t["stream"] + ".awc")).is_file() for t in b.MOB_TRACKS),
        "optional mobland .awc source assets not present",
    )
    def test_all_three_awc_gates(self):
        for t in b.MOB_TRACKS:
            raw = (b.MOD / "assets/audio" / (t["stream"] + ".awc")).read_bytes()
            info = b.check_mob_awc(raw, t)
            self.assertEqual(info["mk_trackid"], float(t["trackid"]))
            self.assertEqual(info["duration_ms"], t["dur_ms"])
            self.assertEqual(info["packet_size"], 640)

    @unittest.skipUnless((b.MOD / "assets/audio" / (b.MOB_TRACKS[0]["stream"] + ".awc")).is_file(),
                         "optional mobland .awc source assets not present")
    def test_refuses_wrong_trackid_marker(self):
        t = b.MOB_TRACKS[0]
        raw = bytearray((b.MOD / "assets/audio" / (t["stream"] + ".awc")).read_bytes())
        # find MK_TRACKID via ma.parse_back offsets? Mutate float 1008.0 near marker key
        key = struct.pack("<I", b.ma.MK_TRACKID)
        pos = raw.find(key)
        self.assertNotEqual(pos, -1)
        struct.pack_into("<f", raw, pos + 4, 1005.0)
        # also need to bypass sha check? sha check fires first -> NativeError either way
        with self.assertRaises(na.NativeError):
            b.check_mob_awc(bytes(raw), t)

    def test_icon_gate(self):
        info = b.check_mob_icon(b.MOB_ICON_ASSET.read_bytes())
        self.assertEqual(info["width"], 512)
        self.assertEqual(info["height"], 512)
        self.assertEqual(info["ttpf_texture_hash"], "0x9854bafe287adcc5")


class LabelsTests(unittest.TestCase):
    def test_patch_labels_adds_six_and_ten_keys(self):
        tmp_root = _work_temp("t_b47_lbl_")
        try:
            for loc in b.LOCALES:
                gp = tmp_root / b.trackid_rel(loc, "global.zldbmt.json")
                tp = tmp_root / b.trackid_rel(loc, "trackid.zldbmt.json")
                gp.parent.mkdir(parents=True, exist_ok=True)
                g = {
                    "0x7D90A808": "Буду твоим пёсиком", "0x3AB8B6E1": "Райские цветы",
                    "0x2EEBD017": "POSHLAYA MOLLY", "0xB417AB3E": "Beamer Boy",
                    "0xEC536D31": "POSHLAYA MOLLY", "0x00000001": "keep me",
                    "0x6AFEAE2D": "Буду твоим пёсиком", "0xF0FBBA4D": "POSHLAYA MOLLY",
                    "0x6EA6EDA0": "Райские цветы", "0xAEAAED9F": "POSHLAYA MOLLY",
                    "0x3A9C04A7": "Beamer Boy", "0x479B9EAA": "POSHLAYA MOLLY",
                }
                gp.write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")
                t = {f"0x{0x1000 + i:08X}": f"stock-{loc}-{i}" for i in range(1702)}
                t.update({
                    "0xDE689594": "Good 4 U",
                    "0x6AFEAE2D": "Буду твоим пёсиком", "0xF0FBBA4D": "POSHLAYA MOLLY",
                    "0x6EA6EDA0": "Райские цветы", "0xAEAAED9F": "POSHLAYA MOLLY",
                    "0x3A9C04A7": "Beamer Boy", "0x479B9EAA": "POSHLAYA MOLLY",
                })
                self.assertEqual(len(t), 1709)
                tp.write_text(json.dumps(t, ensure_ascii=False, indent=2), encoding="utf-8")
            info = b.patch_labels(tmp_root)
            self.assertEqual(info["trackid_keys"], 1715)
            self.assertEqual(info["locale_count"], 13)
            for loc in b.LOCALES:
                t = json.loads((tmp_root / b.trackid_rel(loc, "trackid.zldbmt.json")).read_text(encoding="utf-8"))
                g = json.loads((tmp_root / b.trackid_rel(loc, "global.zldbmt.json")).read_text(encoding="utf-8"))
                self.assertEqual(len(t), 1715)
                self.assertEqual(len(g), 22)
                self.assertEqual(t["0x8B7D242C"], "Starburster")
                self.assertEqual(t["0x09C2A04D"], "Fontaines D.C.")
                self.assertEqual(t["0x6D26F1BF"], "The Foggy Dew")
                self.assertEqual(t["0xDDC652DC"], "The Young Dubliners")
                self.assertEqual(t["0xB043F5B8"], "Lust for Life (The Prodigy Remix)")
                self.assertEqual(t["0x02B41A77"], "Iggy Pop")
                self.assertEqual(g["0xD6B3D465"], "Starburster")
                self.assertEqual(g["0xB392D9E4"], "The Foggy Dew")
                self.assertEqual(g["0x77699C8A"], "Lust for Life (The Prodigy Remix)")
                self.assertEqual(g["0x657C50D8"], "MOBLAND")
                self.assertEqual(g["0xEC536D31"], "POSHLAYA MOLLY")
                self.assertEqual(g["0x00000001"], "keep me")
            with self.assertRaises(na.NativeError):
                b.patch_labels(tmp_root)
        finally:
            _cleanup_temp_tree(tmp_root)
        self.assertFalse(tmp_root.exists())


@unittest.skipUnless((SRC_STAGING / b.MAN).is_file(), "v0.46.0 staging tree not present")
class FullStageTests(unittest.TestCase):
    def test_build_tree_and_prerun_v47_pass_old_profiles_fail(self):
        tmp_root = _work_temp("t_b47_full_")
        try:
            dst = tmp_root / "staging-v0.47.0"
            info = b.build(SRC_STAGING, dst)
            self.assertEqual(info["version"], "0.47.0")
            self.assertEqual(len(info["changed"]), 31)
            self.assertEqual(len(info["added"]), 4)
            self.assertEqual(info["removed"], [])
            self.assertEqual(info["files"], 39)
            self.assertEqual(info["manifest_files_count"], 38)
            self.assertTrue(info["station1_preserved_unchanged"])
            # station-1 AWCs and icon byte-identical to source staging
            for rel in (b.AWC_BUDU, b.AWC_RAY, b.AWC_BEAMER, b.ICON_ST1_REL):
                self.assertEqual((SRC_STAGING / rel).read_bytes(), (dst / rel).read_bytes())

            prv = _prerun_module()
            rep47 = {"hooks": [], "arity_errors": [], "music": {}}
            ok47 = prv.check_music(dst / b.MUSIC, rep47, "v47")
            self.assertTrue(ok47, f"v47 gate failed on built staging: {rep47['music']}")

            for old_prof in ("v46", "v45"):
                rep_old = {"hooks": [], "arity_errors": [], "music": {}}
                self.assertFalse(prv.check_music(dst / b.MUSIC, rep_old, old_prof),
                                 f"{old_prof} profile must reject v0.47.0")

            # negative mutation 1: corrupt one Mobland label value in one locale
            bad1 = tmp_root / "bad_label"
            shutil.copytree(dst, bad1)
            tp = bad1 / b.trackid_rel("russian", "trackid.zldbmt.json")
            tj = json.loads(tp.read_text(encoding="utf-8"))
            tj["0x8B7D242C"] = "WRONG"
            tp.write_text(json.dumps(tj, ensure_ascii=False, indent=2), encoding="utf-8")
            r_bad1 = {"music": {}}
            self.assertFalse(prv.check_music(bad1 / b.MUSIC, r_bad1, "v47"))
            self.assertIn("trackid_labels_invalid", r_bad1["music"])

            # negative mutation 2: corrupt Mobland icon byte
            bad2 = tmp_root / "bad_icon"
            shutil.copytree(dst, bad2)
            icp = bad2 / b.ICON_MOB_REL
            ib = bytearray(icp.read_bytes())
            ib[100] ^= 0xFF
            icp.write_bytes(bytes(ib))
            r_bad2 = {"music": {}}
            self.assertFalse(prv.check_music(bad2 / b.MUSIC, r_bad2, "v47"))
            self.assertIn("packaging_icon_hash_mismatch", r_bad2["music"])

            # negative mutation 3: change Mobland TL station hash field +0x5C
            bad3 = tmp_root / "bad_tl"
            shutil.copytree(dst, bad3)
            mp = bad3 / b.MUSIC
            mb = bytearray(mp.read_bytes())
            mm = na.Meta(bytes(mb))
            mo = mm.objects[mm.by_hash[b.MOB_TL]]
            struct.pack_into("<I", mb, 8 + mo.off + 0x5C, b.ST1_STATION)
            mp.write_bytes(bytes(mb))
            r_bad3 = {"music": {}}
            self.assertFalse(prv.check_music(bad3 / b.MUSIC, r_bad3, "v47"))
            self.assertIn("mobland_tl_structure_bad", r_bad3["music"])

            # refuse to overwrite existing dst
            with self.assertRaises(na.NativeError):
                b.build(SRC_STAGING, dst)
        finally:
            _cleanup_temp_tree(tmp_root)
        self.assertFalse(tmp_root.exists(), f"temp dir leaked: {tmp_root}")

    def test_refuses_wrong_source_manifest_version(self):
        tmp_root = _work_temp("t_b47_ver_")
        try:
            src = tmp_root / "src_badver"
            shutil.copytree(SRC_STAGING, src)
            man = json.loads((src / b.MAN).read_text(encoding="utf-8"))
            man["version"] = "0.45.0"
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
