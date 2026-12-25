#!/usr/bin/env python3
"""Synthetic, game-data-free tests for native_author.py."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("native_author", HERE / "native_author.py")
assert SPEC and SPEC.loader
nr = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = nr
SPEC.loader.exec_module(nr)


def empty_meta(schema: int, category: bool = False, stock_station: bool = False,
               definitions: bool = True) -> bytes:
    data = bytearray(nr.p32(nr.MAGIC))
    index = [(0, 0)]
    if category:
        off = len(data)
        data.extend(bytes([28, 0, 0, 0, 0, 0, 0, 0]))
        index.append((nr.joaat("radio_track_category_music"), off))
    if stock_station:
        off = len(data)
        station = bytearray(0x54)
        station[0] = 16
        station[1:5] = nr.p32(0xAAAAA000)  # visible stock flags
        struct.pack_into("<i", station, 0x0C, 23000)
        data.extend(station)
        index.append((nr.joaat("radio_stock_test"), off))
    if schema == nr.SCHEMA_MUSIC:
        # Stub objects for the shared visible-stock descriptor targets (classes only).
        for h, cls in ((nr.SHARED_CLASS21, 21), (nr.SHARED_CLASS30, 30),
                       (nr.SHARED_DESC_CLASS23_A, 23), (nr.SHARED_DESC_CLASS28_B, 28),
                       (nr.SHARED_DESC_CLASS23_B, 23)):
            off = len(data)
            data.extend(bytes([cls, 0, 0, 0, 0, 0, 0, 0]))
            index.append((h, off))
    out = bytearray(nr.p32(schema) + nr.p32(len(data)) + data)
    out.extend(nr.p32(4) + nr.p32(0))
    out.extend(nr.p32(4) + nr.p32(0))
    out.extend(nr.p32(len(index)))
    for h, off in index:
        out.extend(nr.p32(h) + nr.p32(off))
    if schema == nr.SCHEMA_MUSIC:
        index.sort(key=lambda pair: (pair[0] & 0xFF, pair[0]))
        out = bytearray(nr.p32(schema) + nr.p32(len(data)) + data)
        out.extend(nr.p32(4) + nr.p32(0))
        out.extend(nr.p32(4) + nr.p32(0))
        out.extend(nr.p32(len(index)))
        for h, off in index:
            out.extend(nr.p32(h) + nr.p32(off))
        shared_rows = [(h, kind) for _, h, kind, _ in nr.SHARED_DESC_REFS]
        out.extend(nr.p32(0) * 3)  # Sec0, Sec1, Sec2
        out.extend(nr.p32(len(shared_rows)))
        for h, kind in shared_rows:
            out.extend(nr.p32(h) + nr.p32(kind))
        out.extend(nr.p32(0))      # external relocations
    elif schema == nr.SCHEMA_SOUNDS:
        if definitions:
            for h, form in nr.SHARED_RADIO_DEFS.items():
                off = len(data)
                data.extend(form)
                index.append((h, off))
        rebuild = bytearray(nr.p32(schema) + nr.p32(len(data)) + data)
        rebuild.extend(nr.p32(4) + nr.p32(0))
        rebuild.extend(nr.p32(4) + nr.p32(0))
        rebuild.extend(nr.p32(len(index)))
        # The index is sorted by low byte and then numerically, as in the real resource.
        index.sort(key=lambda pair: (pair[0] & 0xFF, pair[0]))
        for h, off in index:
            rebuild.extend(nr.p32(h) + nr.p32(off))
        rows = [(0xDEADBEEF, 2)]
        if definitions:
            rows += [(nr.SHARED_RADIO_CONTAINER_DEF, 2), (nr.SHARED_RADIO_WAVE_DEF, 2)]
        rebuild.extend(nr.p32(0))
        rebuild.extend(nr.p32(0))
        rebuild.extend(nr.p32(len(rows)))
        for h, kind in rows:
            rebuild.extend(nr.p32(h) + nr.p32(kind))
        return bytes(rebuild)
    return bytes(out)


def awc(stream_name: str, frames: int = 1920) -> bytes:
    sid = nr.joaat(stream_name) & nr.MASK_29
    header_len = 16 + 4 + 16
    fmt_off = header_len
    data_off = fmt_off + 32
    out = bytearray(b"ADAT")
    out.extend(nr.p32(0xFF000001))
    out.extend(nr.p32(1))
    out.extend(nr.p32(header_len))
    out.extend(nr.p32((2 << 29) | sid))

    def tag(kind: int, size: int, off: int) -> bytes:
        return struct.pack("<Q", (kind << 56) | (size << 28) | off)

    out.extend(tag(0x76, 32, fmt_off))
    out.extend(tag(0x55, 2048, data_off))
    fmt = bytearray(32)
    fmt[0:4] = nr.p32(frames * 2)  # stereo units
    fmt[8:10] = struct.pack("<H", 48000)
    fmt[0x1C] = 11
    fmt[0x1D] = 2
    out.extend(fmt)
    data = bytearray(2048)
    # Two synthetic 20 ms CELT TOC packets; the test parses metadata, not audio.
    data[0:4] = bytes([2, 0, 0xF8, 0])
    data[4:8] = bytes([2, 0, 0xF8, 0])
    out.extend(data)
    return bytes(out)


class NativeRoundTrip(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.music_path = self.root / "music.rel"
        self.sounds_path = self.root / "sounds.rel"
        self.music_path.write_bytes(empty_meta(nr.SCHEMA_MUSIC, True, True))
        self.sounds_path.write_bytes(empty_meta(nr.SCHEMA_SOUNDS))
        self.awc_path = self.root / "original.awc"
        self.awc_path.write_bytes(awc("konchelga_wave_test"))
        self.manifest = self.root / "station.json"
        self.manifest.write_text(json.dumps({
            "station": {
                "slug": "konchelga_fm",
                "label": "radio_konchelga_fm",
                "display_name": "KONCHELGA FM",
                "pack": "core.radiostation.konchelga_fm",
            },
            "category": "radio_track_category_music",
            "tracks": [{
                "id": "test", "stream": "konchelga_wave_test", "awc": "original.awc",
                "title_key": "KONCHELGA_TEST_TITLE", "artist_key": "KONCHELGA_TEST_ARTIST",
            }],
        }), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def build(self):
        out = self.root / "out"
        rc = nr.main([
            "build", "--manifest", str(self.manifest), "--music", str(self.music_path),
            "--sounds", str(self.sounds_path), "--out", str(out),
        ])
        self.assertEqual(rc, 0)
        return out

    def test_hash_mask(self):
        full = nr.joaat("konchelga_wave_test")
        self.assertEqual(full & ~nr.MASK_29, full - (full & nr.MASK_29))
        self.assertLessEqual(full & nr.MASK_29, nr.MASK_29)
        self.assertEqual(nr.joaat("Radio_Konchelga_FM"), nr.joaat("radio_konchelga_fm"))

    def test_full_graph_readback_and_original_preservation(self):
        out = self.build()
        old_music = nr.Meta.load(self.music_path)
        old_sounds = nr.Meta.load(self.sounds_path)
        _, old_sref = nr.sound_ref_table(old_sounds)
        music_raw = (out / "config/music_common.dat86.rel").read_bytes()
        sounds_raw = (out / "config/sounds_common.dat166.rel").read_bytes()
        nr.prove_original_objects_unchanged(old_music, music_raw)
        nr.prove_original_objects_unchanged(old_sounds, sounds_raw)
        music = nr.Meta(music_raw)
        sounds = nr.Meta(sounds_raw)
        self.assertEqual(len(music.objects), len(old_music.objects) + 5)  # artist, title, track, direct tracklist, station (no class-2 set)
        self.assertEqual(len(sounds.objects), len(old_sounds.objects) + 2)

        def ext_at(meta, data_off):
            value = nr.u32(meta.data, data_off)
            self.assertIn(data_off + 8, meta.ext_rel)
            return meta.ext[value]

        st_hash = nr.joaat("radio_konchelga_fm")
        st = music.objects[music.by_hash[st_hash]]
        self.assertEqual(st.cls, 16)
        # Root registration: stock class-16 stations all have a type-4 external row;
        # without it the object index contains the station but the game cannot enumerate it.
        self.assertIn((st_hash, 4), music.ext)
        self.assertEqual(st.size, 0x64)
        self.assertEqual(nr.u32(music.data, st.off + 0x0C), 24000)
        self.assertEqual(nr.u32(music.data, st.off + 0x3C), 1)
        self.assertEqual(struct.unpack_from("<f", music.data, st.off + 0x10)[0], 0.0)
        for field in (0x1C, 0x20, 0x24, 0x28, 0x2C):
            self.assertEqual(nr.u32(music.data, st.off + field), 0xFFFFFFFF)
        for field, expected in ((0x34, 0), (0x38, 0), (0x44, 0xFFFFFFFF), (0x48, 0), (0x4C, 2), (0x60, 0)):
            self.assertEqual(nr.u32(music.data, st.off + field), expected)
        self.assertNotIn(st.off + 0x4C + 8, music.ext_rel)
        for field, expected_hash, kind, _ in nr.SHARED_DESC_REFS:
            ref = ext_at(music, st.off + field)
            self.assertEqual(ref, (expected_hash, kind))
            row = nr.u32(music.data, st.off + field)
            self.assertLess(row, len(old_music.ext))
            category_hash = nr.joaat("radio_track_category_music")
            if expected_hash == category_hash:
                # the tracklist's category reference adds its own new row (v0.9 behaviour)
                self.assertEqual(
                    sum(1 for h, k in music.ext if h == expected_hash and k == kind),
                    sum(1 for h, k in old_music.ext if h == expected_hash and k == kind) + 1,
                )
            else:
                self.assertEqual(
                    sum(1 for h, k in music.ext if h == expected_hash and k == kind),
                    sum(1 for h, k in old_music.ext if h == expected_hash and k == kind),
                )
        tl_hash, kind = ext_at(music, st.off + 0x40)
        self.assertEqual(kind, 4)
        tl = music.objects[music.by_hash[tl_hash]]
        self.assertEqual(tl.cls, 17)
        self.assertEqual(tl.size, 0x4C + 4 * 1)  # direct array, no class-2 set
        self.assertIn(music.data[tl.off + 1], (4, 5))
        self.assertEqual(nr.u32(music.data, tl.off + 0x10), 0x0A00)
        self.assertEqual(nr.u32(music.data, tl.off + 0x44), 0xFFFFFFFF)
        self.assertEqual(nr.u32(music.data, tl.off + 0x48), 1)
        self.assertNotIn(tl.off + 0x44 + 8, music.ext_rel)
        tr_hash, _ = ext_at(music, tl.off + 0x4C)
        tr = music.objects[music.by_hash[tr_hash]]
        self.assertEqual(tr.cls, 15)
        snd_hash, kind = ext_at(music, tr.off + 0x0C)
        self.assertEqual(kind, 2)
        snd = sounds.objects[sounds.by_hash[snd_hash]]
        self.assertEqual(snd.cls, 8)
        self.assertEqual(snd.size, 25)
        self.assertEqual(bytes(sounds.data[snd.off:snd.off + 15]), nr.SOUND_CLASS8_HEADER)
        self.assertEqual(nr.u32(sounds.data, snd.off + 0x0F), 40)
        self.assertEqual(bytes(sounds.data[snd.off + 0x13:snd.off + 0x15]), b"\x0c\x01")
        _, sref = nr.sound_ref_table(sounds)
        # Only the class-12 leaf row is new; both definition rows are reused from the base.
        self.assertEqual(len(sref), len(old_sref) + 1)
        child_index = nr.u32(sounds.data, snd.off + 0x15)
        leaf_hash, kind = sref[child_index]
        self.assertEqual(kind, 2)
        self.assertEqual(leaf_hash, nr.joaat("konchelga_fm_sound_test__wave"))
        leaf = sounds.objects[sounds.by_hash[leaf_hash]]
        self.assertEqual(leaf.cls, 12)
        self.assertEqual(leaf.size, 21)
        body = sounds.obj_bytes(leaf)
        self.assertEqual(bytes(body[10:13]), b"\x00\x00\x02")
        container = nr.u32(body, 2)
        wave = nr.u32(body, 6)
        self.assertEqual(container, nr.joaat("core.radiostation.konchelga_fm/original"))
        self.assertEqual(wave, nr.joaat("konchelga_wave_test"))
        self.assertEqual(sref[nr.u32(body, 0x0D)], (nr.SHARED_RADIO_CONTAINER_DEF, 2))
        self.assertEqual(sref[nr.u32(body, 0x11)], (nr.SHARED_RADIO_WAVE_DEF, 2))
        for field, def_hash in ((0x0D, nr.SHARED_RADIO_CONTAINER_DEF),
                                (0x11, nr.SHARED_RADIO_WAVE_DEF)):
            d = sounds.objects[sounds.by_hash[sref[nr.u32(body, field)][0]]]
            self.assertEqual(d.cls, 17)
            self.assertEqual(d.size, 18)
            self.assertEqual(sounds.obj_bytes(d), nr.SHARED_RADIO_DEFS[def_hash])
        self.assertEqual(wave & nr.MASK_29, nr.parse_awc(self.awc_path.read_bytes(), "awc")[0].sid)

        report = json.loads((out / "readback.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "object-graph-built; mount-not-proven")
        self.assertEqual(report["tracks"][0]["duration_ms"], 40)
        self.assertTrue((out / "pack/core.radiostation.konchelga_fm/original.awc").exists())

    def test_missing_class17_definitions_fail_closed(self):
        self.sounds_path.write_bytes(empty_meta(nr.SCHEMA_SOUNDS, definitions=False))
        rc = nr.main([
            "build", "--manifest", str(self.manifest), "--music", str(self.music_path),
            "--sounds", str(self.sounds_path), "--out", str(self.root / "no-definitions"),
        ])
        self.assertEqual(rc, 2)
        self.assertFalse((self.root / "no-definitions/readback.json").exists())

    def test_missing_stream_fails_closed(self):
        self.awc_path.write_bytes(awc("some_other_wave"))
        rc = nr.main([
            "build", "--manifest", str(self.manifest), "--music", str(self.music_path),
            "--sounds", str(self.sounds_path), "--out", str(self.root / "bad"),
        ])
        self.assertEqual(rc, 2)
        self.assertFalse((self.root / "bad/readback.json").exists())

    def test_no_visible_stock_wheel_position_fails_closed(self):
        self.music_path.write_bytes(empty_meta(nr.SCHEMA_MUSIC, True, False))
        rc = nr.main([
            "build", "--manifest", str(self.manifest), "--music", str(self.music_path),
            "--sounds", str(self.sounds_path), "--out", str(self.root / "no-position"),
        ])
        self.assertEqual(rc, 2)
        self.assertFalse((self.root / "no-position/readback.json").exists())

    def test_shared_artist_is_one_object_and_duplicate_title_fails(self):
        second = self.root / "second.awc"
        second.write_bytes(awc("konchelga_wave_second"))
        doc = json.loads(self.manifest.read_text(encoding="utf-8"))
        doc["tracks"].append({
            "id": "second", "stream": "konchelga_wave_second", "awc": "second.awc",
            "title_key": "KONCHELGA_SECOND_TITLE", "artist_key": "KONCHELGA_TEST_ARTIST",
        })
        self.manifest.write_text(json.dumps(doc), encoding="utf-8")
        out = self.build()
        music = nr.Meta.load(out / "config/music_common.dat86.rel")
        artists = [o for o in music.objects if o.hash == nr.joaat("KONCHELGA_TEST_ARTIST")]
        self.assertEqual(len(artists), 1)
        doc["tracks"][1]["title_key"] = doc["tracks"][0]["title_key"]
        self.manifest.write_text(json.dumps(doc), encoding="utf-8")
        rc = nr.main([
            "build", "--manifest", str(self.manifest), "--music", str(self.music_path),
            "--sounds", str(self.sounds_path), "--out", str(self.root / "duplicate-title"),
        ])
        self.assertEqual(rc, 2)

    def test_declared_duration_mismatch_fails_closed(self):
        doc = json.loads(self.manifest.read_text(encoding="utf-8"))
        doc["tracks"][0]["duration_ms"] = 9999
        self.manifest.write_text(json.dumps(doc), encoding="utf-8")
        rc = nr.main([
            "build", "--manifest", str(self.manifest), "--music", str(self.music_path),
            "--sounds", str(self.sounds_path), "--out", str(self.root / "bad-duration"),
        ])
        self.assertEqual(rc, 2)


class InternIdsTests(unittest.TestCase):
    def test_first_appearance_order(self):
        self.assertEqual(nr.intern_ids([0xAA, 0xBB, 0xAA, 0xCC, 0xBB]), {0xAA: 0, 0xBB: 1, 0xCC: 2})
        self.assertEqual(nr.intern_ids([]), {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
