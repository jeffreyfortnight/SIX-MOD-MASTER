#!/usr/bin/env python3
"""Stage 3 tests: clean stock base layer, PM-free synthesized class-16, local layer import,
AWC retarget (zero re-encoding), Ogg Opus preview and local import-candidate discovery.

Fast tests (canon label keys, synthesized class-16 layout, import refusals, candidates) run
everywhere. Tests that need the real clean stock base layer (`work/base-layer-stock`) skip when
it is absent; encoder/import integration tests also need ffmpeg + patched vicerpf + names list.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import editor_adapter as ea  # noqa: E402
import editor_build as eb  # noqa: E402
import stock_base_layer as sbl  # noqa: E402
import build_v0430 as b43  # noqa: E402
import make_awc as ma  # noqa: E402

STAGING = ea.DEFAULT_STAGING
STAGING_OK = STAGING.is_dir() and (STAGING / ea.MUSIC_RES).is_file() and (STAGING / eb.MAN).is_file()
LIBRARY = HERE.parent / "editor_library.json"
FFMPEG = eb.find_ffmpeg()[0]
TOOLS_OK = (STAGING_OK and FFMPEG is not None and eb.DEFAULT_VICERPF.is_file()
            and os.environ.get("SIX_STAGE3_IT", "1") != "0")
IMPORTED_PROJECT_DIR = None  # set by helper


def tone_wav(path: Path, seconds: float = 2.4, freq: float = 440.0) -> Path:
    import math
    import wave
    n = int(48000 * seconds)
    buf = bytearray(4 * n)
    for i in range(n):
        v = int(0.35 * 32767 * math.sin(2 * math.pi * freq * i / 48000.0))
        struct.pack_into("<hh", buf, 4 * i, v, v)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes(bytes(buf))
    return path


def solid_png(w: int = 768, h: int = 768) -> bytes:
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGBA", (w, h), (30, 120, 220, 255)).save(b, format="PNG")
    return b.getvalue()


def one_station_project(tmp: Path, name: str = "Test FM", title: str = "Tone One") -> Path:
    out = tmp / "project.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("project.json", json.dumps({"schema": "six.radio.project/1", "keepOriginalLoudness": False,
                                               "stations": [{"dir": "stations/01"}]}))
        wav = tone_wav(tmp / "tone.wav")
        z.write(wav, "stations/01/audio/001.wav")
        z.writestr("stations/01/icon.png", solid_png())
        z.writestr("stations/01/station.json", json.dumps({
            "schema": "six.radio.source/1", "stationId": "st-imp-1", "name": name, "mode": "add",
            "icon": "icon.png",
            "tracks": [{"id": "t1", "title": title, "artist": "Unit Artist", "durationMs": 2400,
                        "path": "audio/001.wav", "source": "tone.wav"}],
        }))
    return out


def project_from_import(report: dict, out: Path) -> Path:
    """Turn an import-layer report into a six.radio.project/1 bundle (awcRef tracks, no audio files)."""
    proj = {"schema": "six.radio.project/1", "keepOriginalLoudness": False,
            "stations": [{"dir": f"stations/{i + 1:02d}"} for i in range(len(report["stations"]))]}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("project.json", json.dumps(proj, ensure_ascii=False))
        for i, st in enumerate(report["stations"]):
            d = f"stations/{i + 1:02d}"
            z.writestr(f"{d}/icon.png", base64.b64decode(st["iconPngBase64"]))
            tracks = []
            for j, t in enumerate(st["tracks"], 1):
                tracks.append({"id": f"tr{j}", "title": t["title"], "artist": t["artist"],
                               "durationMs": t["durationMs"], "path": f"audio/{j:03d}.awc",
                               "awcRef": t["awcRef"], "source": t["originalStream"]})
            z.writestr(f"{d}/station.json", json.dumps({
                "schema": "six.radio.source/1", "stationId": f"imp-{i + 1}", "name": st["name"],
                "nameLocales": st["nameLocales"], "mode": "add", "icon": "icon.png", "tracks": tracks,
            }, ensure_ascii=False))
    return out


@unittest.skipUnless(STAGING_OK, f"clean stock base layer not present: {STAGING}")
class StockBaseLayerTests(unittest.TestCase):
    def test_verify_clean_stock_passes_with_repo_library(self) -> None:
        icons = eb.REPO / "work" / "stock-icons"
        rep = sbl.verify_stock_layer(STAGING, icons_dir=icons if icons.is_dir() else None,
                                     library_path=LIBRARY)
        self.assertTrue(rep["ok"])
        self.assertEqual(rep["files_count"], 30)
        self.assertEqual(rep["class14_count"], 141)
        self.assertEqual(rep["library_stations"], 24)
        self.assertEqual(rep["max_wheel_below_radio_off"], 23000)
        self.assertEqual(rep["manifest"], {"name": "Konchelga FM native demo", "version": "1.0.2", "files": 30})
        if icons.is_dir():
            self.assertEqual(rep["stock_icons_png"], 24)

    def test_verify_rejects_modified_binary_and_stray_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cp = Path(td) / "stock"
            shutil.copytree(STAGING, cp)
            p = cp / ea.MUSIC_RES
            raw = bytearray(p.read_bytes())
            raw[4096] ^= 0xFF
            p.write_bytes(bytes(raw))
            with self.assertRaises(eb.BuildFailure) as cm:
                sbl.verify_stock_layer(cp)
            self.assertIn("not pure stock", str(cm.exception))
        with tempfile.TemporaryDirectory() as td:
            cp = Path(td) / "stock"
            shutil.copytree(STAGING, cp)
            (cp / eb.AWC_DIR_REL).mkdir(parents=True)
            (cp / eb.AWC_DIR_REL / "stray.awc").write_bytes(b"\x00" * 16)
            with self.assertRaises(eb.BuildFailure):
                sbl.verify_stock_layer(cp)
        with tempfile.TemporaryDirectory() as td:
            cp = Path(td) / "stock"
            shutil.copytree(STAGING, cp)
            (cp / "data.rpf/data/lang/american_final.rpf/global.zldbmt").write_bytes(b"\x00" * 8)
            with self.assertRaises(eb.BuildFailure):
                sbl.verify_stock_layer(cp)

    def test_verify_rejects_library_with_the_old_custom_stations(self) -> None:
        old = json.loads(LIBRARY.read_text(encoding="utf-8"))
        st = old["base_layer"]["stations"][0]
        st["hash"], st["label"], st["id"] = "0xEC536D31", "0xEC536D31", "stock-ec536d31"
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "lib.json"
            p.write_text(json.dumps(old), encoding="utf-8")
            with self.assertRaises(eb.BuildFailure) as cm:
                sbl.verify_stock_layer(STAGING, library_path=p)
            self.assertIn("custom hash found in stock library", str(cm.exception))


class SynthesizedClass16Tests(unittest.TestCase):
    def test_layout_is_the_proven_music_only_recipe(self) -> None:
        b = eb.build_station_class16(0x11223344, 24000, 0x1234, 178, 0x5678)
        self.assertEqual(len(b), eb.STATION_SIZE)
        self.assertEqual(b[:8], bytes.fromhex("1000a0aaaa000000"))

        def u(off: int) -> int:
            return struct.unpack_from("<I", b, off)[0]

        self.assertEqual((u(0x08), u(0x0C), u(0x18)), (0x11223344, 24000, 0x5678))
        self.assertEqual((u(0x38), u(0x3C)), (6, 19))
        for slot in range(19):
            self.assertEqual(struct.unpack_from("<III", b, 0x40 + 12 * slot), (0x1234, 0xFFFFFFFF, 0))
        self.assertEqual(u(0x124), 10)
        for i in range(10):
            self.assertEqual(struct.unpack_from("<II", b, 0x128 + 8 * i), (178, eb.SILENT_PAIR_ROW))
        self.assertEqual((u(0x178), u(0x17C), u(0x180), u(0x184)), (1, 178, 64, 3))
        self.assertEqual(len(eb.EXPECTED_ST_REL), 47)
        self.assertEqual(eb.EXPECTED_ST_REL[0], 0x14)
        self.assertEqual(eb.EXPECTED_ST_REL[-1], 0x17C)

    def test_no_custom_hash_is_embedded(self) -> None:
        b = eb.build_station_class16(0x11223344, 24000, 0x1234, 178, 0x5678)
        for h in (0xEC536D31, 0x0F1BFFD1, 0x657C50D8, 0x45E3F4FD, b43.OUR_C30_HASH, b43.OUR_C31_HASH):
            self.assertNotIn(struct.pack("<I", h), b)


@unittest.skipUnless(STAGING_OK, f"clean stock base layer not present: {STAGING}")
class StockAnchorTests(unittest.TestCase):
    def test_class16_header_anchors_and_program_absence_on_stock(self) -> None:
        m = ea.na.Meta((STAGING / ea.MUSIC_RES).read_bytes(), "anchors")
        for row, h, k in eb.STATION_HEADER_EXT:
            self.assertEqual(m.ext[row], (h, k), f"anchor row {row}")
        self.assertEqual(m.ext[eb.SILENT_PAIR_ROW], (eb.SILENT_PAIR_HASH, 4))
        self.assertEqual(m.ext[eb.SHARED_CAT_ROW], (eb.MUSIC_CAT_HASH, 4))
        self.assertEqual(b43.MUSIC_CAT_ROW, eb.SHARED_CAT_ROW)
        self.assertEqual(m.ext[b43.STOCK_WEIGHT_SUBREF_ROW], (b43.STOCK_WEIGHT_SUBREF_HASH, 4))
        w = m.objects[m.by_hash[b43.STOCK_WEIGHT_SUBREF_HASH]]
        self.assertEqual((w.cls, w.size), (33, 12))
        self.assertEqual(struct.unpack_from("<f", m.obj_bytes(w), 8)[0], 1.0)
        self.assertNotIn(b43.OUR_C30_HASH, m.by_hash)
        self.assertNotIn(b43.OUR_C31_HASH, m.by_hash)
        self.assertFalse(any(h in (b43.OUR_C30_HASH, b43.OUR_C31_HASH) for h, _ in m.ext))


class CanonLabelTests(unittest.TestCase):
    def test_canon_label_key(self) -> None:
        self.assertEqual(ea.canon_label_key("0xec536d31"), "0xEC536D31")
        self.assertEqual(ea.canon_label_key("0X0001"), "0x00000001")
        self.assertEqual(ea.canon_label_key("radio_flash_fm"), ea.hx(ea.na.joaat("radio_flash_fm")))
        self.assertEqual(ea.canon_label_key("1234S"), ea.hx(ea.na.joaat("1234S")))
        self.assertEqual(ea.canon_label_key(na_hex := ea.hx(0xEC536D31)), na_hex)

    def test_canon_label_map_normalizes_keys(self) -> None:
        out = eb._canon_label_map({"radio_flash_fm": "Flash FM", "0x1": "One", "1234S": "Title"})
        self.assertEqual(out["0x00000001"], "One")
        self.assertEqual(out[ea.hx(ea.na.joaat("radio_flash_fm"))], "Flash FM")
        self.assertEqual(out[ea.hx(ea.na.joaat("1234S"))], "Title")
        self.assertTrue(all(k.startswith("0x") and len(k) == 10 for k in out))


class ImportRefusalTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_missing_layer_folder(self) -> None:
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.import_layer_stations(self.tmp / "nope", STAGING if STAGING_OK else self.tmp,
                                     store_dir=self.tmp / "store")
        self.assertEqual(cm.exception.exit_code, 2)

    def test_layer_without_music_common(self) -> None:
        layer = self.tmp / "layer"
        layer.mkdir()
        (layer / eb.MAN).write_text("{}", encoding="utf-8")
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.import_layer_stations(layer, STAGING if STAGING_OK else self.tmp, store_dir=self.tmp / "store")
        self.assertEqual(cm.exception.exit_code, 2)
        self.assertIn("music_common is missing", str(cm.exception))

    def test_store_overlapping_layer_is_refused(self) -> None:
        layer = self.tmp / "layer"
        layer.mkdir()
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.import_layer_stations(layer, STAGING if STAGING_OK else self.tmp, store_dir=layer / "store")
        self.assertIn("overlaps", str(cm.exception))
        self.assertFalse((layer / "store").exists())


class ListImportCandidatesTests(unittest.TestCase):
    def test_only_valid_local_folders_are_listed_and_nothing_is_written(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            vm = root / "vodka" / "mods"
            home = root / "home"
            for name, man in (("Konchelga FM native demo", {"name": "Konchelga FM native demo", "version": "0.48.1"}),
                              ("Other Package", {"name": "Other", "version": "2.0.0"})):
                d = vm / "vicerpf" / "packages" / name
                d.mkdir(parents=True)
                (d / eb.MAN).write_text(json.dumps(man), encoding="utf-8")
            (vm / "vicerpf" / "packages" / "Empty Folder").mkdir(parents=True)  # no manifest, no music -> skipped
            b1 = home / "staging-builds" / "build-001"
            b1.mkdir(parents=True)
            (b1 / ea.MUSIC_RES).parent.mkdir(parents=True, exist_ok=True)
            (b1 / ea.MUSIC_RES).write_bytes(b"stub")
            (b1 / "not-a-build").mkdir()  # ignored (prefix)
            bk = home / "backups" / "abc123" / "20261225_120000_1" / "package"
            bk.mkdir(parents=True)
            (bk / eb.MAN).write_text(json.dumps({"name": "Backup Mod", "version": "1.0.0"}), encoding="utf-8")
            bk2 = home / "backups" / "def456" / "20261224_120000_1"
            bk2.mkdir(parents=True)
            (bk2 / ea.MUSIC_RES).parent.mkdir(parents=True, exist_ok=True)
            (bk2 / ea.MUSIC_RES).write_bytes(b"stub")

            def snapshot() -> list[tuple[str, int]]:
                return sorted((p.relative_to(root).as_posix(), p.stat().st_size)
                              for p in root.rglob("*") if p.is_file())

            before = snapshot()
            rep = eb.list_import_candidates(vodka_mods=vm, editor_home=home,
                                            stock_staging=STAGING if STAGING_OK else root / "st")
            self.assertEqual(snapshot(), before)  # strictly read-only
            self.assertTrue(rep["ok"])
            by_kind: dict[str, list[dict]] = {}
            for c in rep["candidates"]:
                by_kind.setdefault(c["kind"], []).append(c)
            self.assertEqual(sorted(c["name"] for c in by_kind["vodka_package"]), ["Konchelga FM native demo", "Other"])
            self.assertEqual([c["layer_dir"] for c in by_kind["staging_build"]], [str(b1.resolve())])
            self.assertEqual(sorted(c["name"] for c in by_kind["backup"]), sorted(["Backup Mod", bk2.name]))
            for c in rep["candidates"]:
                self.assertTrue(Path(c["layer_dir"]).is_absolute())
            lim = eb.list_import_candidates(vodka_mods=vm, editor_home=home, limit=2)
            self.assertEqual(len(lim["candidates"]), 2)


@unittest.skipUnless(FFMPEG is not None, "ffmpeg required to generate an AWC fixture")
class RetargetAndPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls._tmp.name)
        cls.raw, cls.info = eb.encode_track_awc(tone_wav(cls.tmp / "tone.wav"), "orig_stream", 1003,
                                                cache_dir=cls.tmp / "enc_cache", ffmpeg=FFMPEG,
                                                tmp_dir=cls.tmp / "enc_tmp")
        cls.ref = eb.sha256_bytes(cls.raw)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def test_retarget_rebinds_stream_and_trackid_without_touching_audio(self) -> None:
        new, gate = eb.retarget_awc(self.raw, "new_stream_name", 4321)
        self.assertEqual(gate["mk_trackid"], 4321)
        self.assertEqual(gate["duration_ms"], self.info["duration_ms"])
        self.assertEqual((gate["packet_min"], gate["packet_max"]), (640, 640))
        self.assertEqual(len(gate["cue"]), 7)
        back = ma.parse_back(self.raw)
        orig_audio_sha = hashlib.sha256(self.raw[back["data_off"]:back["data_off"] + back["data_size"]]).hexdigest()
        self.assertEqual(gate["opus_audio_sha256"], orig_audio_sha)
        self.assertNotEqual(eb.sha256_bytes(new), self.ref)
        self.assertEqual(gate["retargeted_from_sha256"], self.ref)
        with self.assertRaises(eb.BuildFailure):
            eb.check_awc_gates(new, "orig_stream", 4321)
        with self.assertRaises(eb.BuildFailure):
            eb.check_awc_gates(new, "new_stream_name", 1003)

    def test_retarget_validation(self) -> None:
        with self.assertRaises(eb.BuildFailure):
            eb.retarget_awc(self.raw, "Bad Stream", 1003)
        with self.assertRaises(eb.BuildFailure):
            eb.retarget_awc(self.raw, "ok_name", 0)
        with self.assertRaises(eb.BuildFailure):
            eb.retarget_awc(self.raw, "ok_name", True)
        with self.assertRaises(eb.BuildFailure):
            eb.retarget_awc(b"\x00" * 256, "ok_name", 1003)

    def test_awc_to_ogg_opus_roundtrips_pages_and_packets(self) -> None:
        new, gate = eb.retarget_awc(self.raw, "preview_stream", 1003)
        ogg = eb.awc_to_ogg_opus(new)
        self.assertEqual(ogg[:4], b"OggS")
        eb._ogg_verify_pages(ogg)
        ch, preskip, packets, granule = ma.parse_ogg(ogg)
        self.assertEqual(ch, 2)
        self.assertGreater(len(packets), 10)
        dur_ms = int(round(max(0, granule - preskip) * 1000.0 / 48000.0))
        self.assertAlmostEqual(dur_ms, gate["duration_ms"], delta=25)
        with self.assertRaises(eb.BuildFailure):
            eb.awc_to_ogg_opus(b"\x00" * 200)

    def test_preview_imported_awc_caches_and_fails_closed(self) -> None:
        store = self.tmp / "store"
        store.mkdir(exist_ok=True)
        (store / f"{self.ref}.awc").write_bytes(self.raw)
        pdir = self.tmp / "preview"
        r1 = eb.preview_imported_awc(self.ref, store_dir=store, preview_dir=pdir)
        self.assertTrue(r1["ok"])
        self.assertFalse(r1["cache_hit"])
        out = Path(r1["path"])
        self.assertEqual(out.name, f"{self.ref}.opus")
        self.assertEqual(out.parent.resolve(), pdir.resolve())
        ogg = out.read_bytes()
        self.assertEqual(ogg[:4], b"OggS")
        self.assertEqual(r1["sha256"], hashlib.sha256(ogg).hexdigest())
        self.assertAlmostEqual(r1["duration_ms"], self.info["duration_ms"], delta=25)
        r2 = eb.preview_imported_awc(self.ref, store_dir=store, preview_dir=pdir)
        self.assertTrue(r2["cache_hit"])
        self.assertEqual(r2["sha256"], r1["sha256"])
        with self.assertRaises(eb.BuildFailure):
            eb.preview_imported_awc("0" * 64, store_dir=store, preview_dir=pdir)
        with self.assertRaises(eb.BuildFailure):
            eb.preview_imported_awc("../" + "0" * 62, store_dir=store, preview_dir=pdir)
        (store / f"{'1' * 64}.awc").write_bytes(self.raw)  # content does not match its name
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.preview_imported_awc("1" * 64, store_dir=store, preview_dir=pdir)
        self.assertIn("does not match", str(cm.exception))


@unittest.skipUnless(TOOLS_OK, "clean stock base + ffmpeg + vicerpf + names required for import integration")
class ImportRoundTripTests(unittest.TestCase):
    """Build a 1-station layer from scratch, import it back from the layer folder, then rebuild
    the project from imported ready AWCs (no audio files, zero re-encoding)."""

    def test_build_import_rebuild(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            work = tmp / "work"
            work.mkdir()
            store = tmp / "imported-awc"
            src = one_station_project(tmp)
            out1 = tmp / "layer1"
            rep1 = eb.build_layer([src], out1, base_staging=STAGING, cache_dir=tmp / "cache",
                                  imported_awc_dir=store, work_parent=work, run_external_check=False)
            self.assertTrue(rep1["ok"], rep1.get("error"))
            self.assertEqual(rep1["audio"]["cache_misses"], 1)
            # Crash fix (sessions 39, 129): class-16 must be 4-byte aligned in music_common data; clean stock
            # data_len % 4 == 3, so the appended region starts with a zero pad byte.
            stock_mc = eb.na.Meta((STAGING / ea.MUSIC_RES).read_bytes(), "stock-music")
            mc = eb.na.Meta((out1 / ea.MUSIC_RES).read_bytes(), "rebuilt-music")
            align = rep1["music_common"]["class16_align"]
            self.assertEqual(align["pad_head"], (-len(stock_mc.data)) % 4)
            self.assertEqual(len(mc.data) % 4, 0)
            c16 = [o for o in mc.objects if o.cls == 16]
            self.assertTrue(all(o.off % 4 == 0 for o in c16), [hex(o.off) for o in c16 if o.off % 4])
            st_row = rep1["music_common"]["stations"][0]
            st_o = next(o for o in c16 if o.hash == int(st_row["hash"], 16))
            self.assertEqual((st_o.off % 4, st_row["data_off"]), (0, "0x%x" % st_o.off))
            self.assertEqual(struct.unpack_from("<I", mc.data, st_o.off + 0x178)[0], 1)
            self.assertEqual(rep1["music_common"]["class16_align"]["all_class16_aligned"], True)
            # Duplicate-fix scope (session 130): the only non-stock class-16 station is the one built.
            self.assertEqual(eb.custom_station_hashes(out1, stock_staging=STAGING),
                             [int(st_row["hash"], 16)])

            imp = eb.import_layer_stations(out1, STAGING, store_dir=store)
            self.assertTrue(imp["ok"])
            self.assertEqual((imp["custom_candidates"], imp["stations_found"]), (1, 1))
            st = imp["stations"][0]
            self.assertEqual(st["name"], "Test FM")
            self.assertEqual(len(st["tracks"]), 1)
            tr = st["tracks"][0]
            self.assertRegex(tr["awcRef"], r"^[0-9a-f]{64}$")
            self.assertEqual((tr["title"], tr["artist"]), ("Tone One", "Unit Artist"))
            self.assertGreater(tr["durationMs"], 2000)
            self.assertEqual(tr["originalStream"], "test_fm_tone_one")
            self.assertTrue(base64.b64decode(st["iconPngBase64"]).startswith(b"\x89PNG"))
            stored = store / f"{tr['awcRef']}.awc"
            self.assertTrue(stored.is_file())
            self.assertEqual(eb.sha256_bytes(stored.read_bytes()), tr["awcRef"])

            # rebuild a project purely from imported AWCs: no source audio files in the bundle
            out2 = tmp / "layer2"
            proj2 = project_from_import(imp, tmp / "project2.zip")
            rep2 = eb.build_layer([proj2], out2, base_staging=STAGING, cache_dir=tmp / "cache",
                                  imported_awc_dir=store, work_parent=work, run_external_check=False,
                                  ffmpeg=None)
            self.assertTrue(rep2["ok"], rep2.get("error"))
            row = rep2["audio"]["tracks"][0]
            self.assertTrue(row["imported_reuse"])
            self.assertFalse(row["cache_hit"])
            self.assertEqual(row["source_sha256"], tr["awcRef"])
            self.assertEqual(row["duration_ms"], tr["durationMs"])
            self.assertEqual(rep2["music_common"]["class14"]["count_after"], 142)
            self.assertEqual(rep2["zmt"]["items_after"], 25)
            self.assertEqual(rep2["pins"], {"imp-1": {"tr1": 1003}})
            # the rebuilt layer carries the retargeted stream name, not the original one
            awc_out = sorted((out2 / eb.AWC_DIR_REL).glob("*.awc"))
            self.assertEqual([p.name for p in awc_out], ["test_fm_tone_one.awc"])
            self.assertEqual(eb.sha256_bytes(awc_out[0].read_bytes()), row["sha256"])
            # a second rebuild of the imported project hits the retarget cache: byte-identical, no work
            out3 = tmp / "layer3"
            rep3 = eb.build_layer([proj2], out3, base_staging=STAGING, cache_dir=tmp / "cache",
                                  imported_awc_dir=store, work_parent=work, run_external_check=False,
                                  ffmpeg=None)
            self.assertTrue(rep3["ok"], rep3.get("error"))
            self.assertEqual(rep3["audio"]["cache_hits"], 1)
            self.assertEqual(rep3["audio"]["cache_misses"], 0)
            self.assertEqual(rep3["audio"]["tracks"][0]["sha256"], row["sha256"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
