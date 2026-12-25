#!/usr/bin/env python3
"""Tests for editor_adapter (SIX Radio Editor station.json six.radio.source/1, stage 1)."""
from __future__ import annotations

import contextlib
import io
import json
import struct
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import editor_adapter as ea  # noqa: E402

STAGING = ea.DEFAULT_STAGING
STAGING_OK = STAGING.is_dir() and (STAGING / ea.MUSIC_RES).is_file()


def make_png(w: int = 768, h: int = 768, color_type: int = 6, bit_depth: int = 8) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    channels = {6: 4, 2: 3}.get(color_type, 1)
    raw = b"".join(b"\x00" + b"\x11" * (w * channels) for _ in range(h))
    ihdr = struct.pack(">IIBBBBB", w, h, bit_depth, color_type, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def track(i: int, title: str, artist: str, ext: str = "mp3", **over) -> dict:
    t = {"id": f"t{i}", "title": title, "artist": artist, "durationMs": 180000 + i,
         "path": f"audio/{i:03d}.{ext}", "source": f"{artist} - {title}.{ext}"}
    t.update(over)
    return t


def write_zip(path: Path, name: str, tracks: list[dict], *, icon: bytes | None = None,
              icon_name: str = "icon.png", extra: dict[str, bytes] | None = None,
              manifest_over: dict | None = None, audio_bytes: dict[str, bytes] | None = None,
              compression: int = zipfile.ZIP_DEFLATED) -> Path:
    manifest = {"schema": "six.radio.source/1", "stationId": "11111111-2222-3333-4444-555555555555",
                "name": name, "mode": "add", "icon": icon_name, "tracks": tracks}
    if manifest_over:
        manifest.update(manifest_over)
    with zipfile.ZipFile(path, "w", compression) as z:
        z.writestr("station.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        if icon_name:
            z.writestr(icon_name, icon if icon is not None else make_png())
        written: set[str] = set()
        for i, t in enumerate(tracks):
            p = t.get("path") if isinstance(t.get("path"), str) else None
            if p and isinstance(t.get("id"), str) and p not in written:
                written.add(p)
                data = (audio_bytes or {}).get(p, b"ID3" + bytes([i + 1]) * 4000)
                z.writestr(p, data)
        for k, v in (extra or {}).items():
            z.writestr(k, v)
    return path


def codes(report: ea.Report) -> set[str]:
    return {i.code for i in report.issues}


def error_codes(report: ea.Report) -> set[str]:
    return {i.code for i in report.errors}


MOBLAND_TRACKS = [
    ("Starburster", "Fontaines D.C."),
    ("The Foggy Dew", "The Young Dubliners"),
    ("Lust for Life (The Prodigy Remix)", "Iggy Pop"),
]


class GoldenIdentityTests(unittest.TestCase):
    """Hash/naming formulas must reproduce the hand-built v0.47.0 MOBLAND objects exactly."""

    def test_mobland_station_golden(self):
        st = ea.resolve_station("mobland")
        self.assertEqual(st["label"], "radio_mobland")
        self.assertEqual(st["hash"], 0x657C50D8)
        self.assertEqual(st["name64"], 0x9854BAFE287ADCC5)
        self.assertEqual(st["tracklist"]["label"], "mobland_music_tracklist")
        self.assertEqual(st["tracklist"]["hash"], 0x45E3F4FD)

    def test_mobland_track_golden(self):
        t = ea.resolve_track("mobland", "starburster", title="Starburster", artist="Fontaines D.C.",
                             trackid=1008, index=1)
        h = t["hashes"]
        self.assertEqual(t["stream"], "mobland_starburster")
        self.assertEqual(h["track"], 0x034A3480)
        self.assertEqual(h["title"], 0xD6B3D465)
        self.assertEqual(h["tag"], 0x3257A260)
        self.assertEqual(h["sound"], 0x1CC30012)
        self.assertEqual(h["leaf"], 0xE7003B03)
        self.assertEqual(h["rtt"], 0x31E8B647)
        self.assertEqual(h["rtb"], 0xD7E1440A)
        self.assertEqual(h["container"], 0xBA0E6C42)
        self.assertEqual(h["wave"], 0xF324B741)
        self.assertEqual(t["table1_name"], "Core.RadioStation.flash_fm\\mobland_starburster")
        self.assertEqual(t["label_keys"], {"s": ea.na.joaat("1008S"), "a": ea.na.joaat("1008A")})
        self.assertEqual(t["labels"]["rtt"], "RTT_1CC30012")
        self.assertEqual(t["labels"]["rtb"], "RTB_1CC30012")

    def test_slugify(self):
        self.assertEqual(ea.slugify("Night Drive FM", 20), "night_drive_fm")
        self.assertEqual(ea.slugify("ПОШЛАЯ МОЛЛИ", 20), "poshlaya_molli")
        self.assertEqual(ea.slugify("Ёж & Ко", 20), "ezh_ko")
        self.assertEqual(ea.slugify("Lust for Life (The Prodigy Remix)", 24), "lust_for_life_the")
        self.assertEqual(ea.slugify("Lust for Life (The Prodigy Remix)", 25), "lust_for_life_the_prodigy")
        self.assertEqual(ea.slugify("Supercalifragilisticexpialidocious", 10), "supercalif")
        self.assertEqual(ea.slugify("!!! ???", 20), "")
        self.assertEqual(ea.slugify("Café Déjà Vu", 20), "cafe_deja_vu")

    def test_assign_track_slugs(self):
        self.assertEqual(ea.assign_track_slugs(["Song", "Song", "Song!"]), ["song", "song_2", "song_3"])
        self.assertEqual(ea.assign_track_slugs(["!!!", "???"]), ["track_01", "track_02"])
        self.assertEqual(ea.assign_track_slugs(["The Foggy Dew"]), ["the_foggy_dew"])

    def test_trackid_allocation(self):
        taken = {1001, 1002, 1004}
        self.assertEqual(ea.allocate_trackids(3, lambda n: n in taken), [1003, 1005, 1006])
        with self.assertRaises(ea.AdapterError):
            ea.allocate_trackids(3, lambda n: True, lo=1001, hi=1003)

    def test_format_identity_hex(self):
        identity = {"station": ea.resolve_station("night_drive_fm"),
                    "tracks": [ea.resolve_track("night_drive_fm", "midnight_runner", title="Midnight Runner",
                                                artist="Neon Riot", trackid=1013, index=1)]}
        out = ea.format_identity(identity)
        self.assertEqual(out["station"]["hash"], "0x3B0E9731")
        self.assertEqual(out["station"]["icon_texture_key"], "0x0B06B48F72A6DB20")
        self.assertEqual(out["tracks"][0]["hashes"]["track"], "0x8B4AED6C")
        self.assertEqual(out["tracks"][0]["label_keys"]["s"], f"0x{ea.na.joaat('1013S'):08X}")


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _ok_zip(self, name="Night Drive FM", tracks=None, **kw) -> Path:
        tracks = tracks if tracks is not None else [
            track(1, "Midnight Runner", "Neon Riot"), track(2, "Dust & Chrome", "Ekko Drift", "opus")]
        return write_zip(self.tmp / "src.zip", name, tracks, **kw)

    def test_valid_zip(self):
        m, rep = ea.validate_source(self._ok_zip(), deep=True)
        self.assertTrue(rep.ok, rep.to_list())
        self.assertIsNotNone(m)
        self.assertEqual(m["name"], "Night Drive FM")
        self.assertEqual(len(m["tracks"]), 2)
        self.assertEqual(m["tracks"][0]["index"], 1)
        self.assertEqual(m["tracks"][1]["path"], "audio/002.opus")
        self.assertEqual(m["tracks"][1]["source"], "Ekko Drift - Dust & Chrome.opus")
        self.assertEqual(m["icon_info"]["width"], 768)
        self.assertEqual(m["icon_info"]["height"], 768)
        self.assertEqual(m["total_audio_bytes"], 8006)
        self.assertEqual(m["schema"], "six.radio.source/1")

    def test_valid_folder(self):
        self._ok_zip()
        folder = self.tmp / "unpacked"
        with zipfile.ZipFile(self.tmp / "src.zip") as z:
            z.extractall(folder)
        m, rep = ea.validate_source(folder, deep=True)
        self.assertTrue(rep.ok, rep.to_list())
        self.assertEqual(m["name"], "Night Drive FM")

    def test_missing_archive(self):
        m, rep = ea.validate_source(self.tmp / "nope.zip")
        self.assertIsNone(m)
        self.assertIn("archive", error_codes(rep))

    def test_not_a_zip(self):
        p = self.tmp / "bad.zip"
        p.write_bytes(b"not a zip at all")
        m, rep = ea.validate_source(p)
        self.assertIsNone(m)
        self.assertIn("archive", error_codes(rep))

    def test_schema_and_mode(self):
        m, rep = ea.validate_source(self._ok_zip(manifest_over={"schema": "six.radio.source/2"}))
        self.assertIsNone(m)
        self.assertIn("schema", error_codes(rep))
        m, rep = ea.validate_source(self._ok_zip(manifest_over={"mode": "replace"}))
        self.assertIsNone(m)
        self.assertIn("mode", error_codes(rep))

    def test_name_limits_and_trim(self):
        m, rep = ea.validate_source(self._ok_zip(name="   "))
        self.assertIsNone(m)
        self.assertIn("name_empty", error_codes(rep))
        m, rep = ea.validate_source(self._ok_zip(name="X" * 37))
        self.assertIsNone(m)
        self.assertIn("name_long", error_codes(rep))
        m, rep = ea.validate_source(self._ok_zip(name="  Night Drive FM  "))
        self.assertTrue(rep.ok, rep.to_list())
        self.assertEqual(m["name"], "Night Drive FM")
        self.assertIn("trimmed", codes(rep))

    def test_station_id_required(self):
        m, rep = ea.validate_source(self._ok_zip(manifest_over={"stationId": ""}))
        self.assertIsNone(m)
        self.assertIn("stationId_empty", error_codes(rep))

    def test_icon_checks(self):
        m, rep = ea.validate_source(self._ok_zip(icon=make_png(512, 512)))
        self.assertIsNone(m)
        self.assertIn("icon_size", error_codes(rep))
        m, rep = ea.validate_source(self._ok_zip(icon=b"GIF89a" + b"\x00" * 100))
        self.assertIsNone(m)
        self.assertIn("icon_png", error_codes(rep))
        m, rep = ea.validate_source(self._ok_zip(manifest_over={"icon": "cover.png"}))
        self.assertIsNone(m)
        self.assertIn("icon_field", error_codes(rep))
        # valid but not 8-bit RGBA/RGB -> warning only
        m, rep = ea.validate_source(self._ok_zip(icon=make_png(color_type=0)))
        self.assertTrue(rep.ok, rep.to_list())
        self.assertIn("icon_format", codes(rep))

    def test_track_errors(self):
        cases = [
            ([], "tracks_empty"),
            ([track(1, "A", "B"), track(1, "C", "D", path="audio/002.mp3")], "track_id_dup"),
            ([track(1, "A", "B"), track(2, "C", "D", path="audio/001.mp3")], "track_path_dup"),
            ([track(1, "A", "B", path="audio/x.mp3")], "track_path"),
            ([track(1, "A", "B", path="../evil.mp3")], "track_path"),
            ([track(1, "A", "B", path="audio/001.exe")], "track_path"),
            ([track(1, "A" * 121, "B")], "track_title_long"),
            ([track(1, "A", "B" * 101)], "track_artist_long"),
            ([track(1, "", "B")], "track_title_empty"),
            ([track(1, "A", "")], "track_artist_empty"),
            ([track(1, "A", "B", durationMs=0)], "track_duration"),
            ([track(1, "A", "B", durationMs="12")], "track_duration"),
            ([track(1, "A", "B", durationMs=True)], "track_duration"),
            ([track(1, "A", "B", source="dir/song.mp3")], "track_source"),
            ([{"id": "t1", "title": "A", "artist": "B", "durationMs": 1000}], "track_path"),
        ]
        for tracks, want in cases:
            with self.subTest(want=want):
                m, rep = ea.validate_source(self._ok_zip(tracks=tracks))
                self.assertIsNone(m)
                self.assertIn(want, error_codes(rep))

    def test_archive_layout_errors(self):
        # unreferenced audio + unexpected entry
        m, rep = ea.validate_source(self._ok_zip(extra={"audio/009.mp3": b"ID3zzz", "notes.txt": b"hi"}))
        self.assertIsNone(m)
        self.assertIn("audio_unreferenced", error_codes(rep))
        self.assertIn("entry_unexpected", error_codes(rep))
        # missing audio entry (no file written for the track)
        with zipfile.ZipFile(self.tmp / "missing.zip", "w") as z:
            z.writestr("station.json", json.dumps({
                "schema": "six.radio.source/1", "stationId": "s", "name": "X", "mode": "add",
                "icon": "icon.png", "tracks": [track(1, "A", "B")]}))
            z.writestr("icon.png", make_png())
        m, rep = ea.validate_source(self.tmp / "missing.zip")
        self.assertIsNone(m)
        self.assertIn("audio_missing", error_codes(rep))

    def test_limits_are_enforced(self):
        cases = [
            ({"manifest_bytes": 10}, "manifest_unreadable"),
            ({"icon_bytes": 10}, "icon_unreadable"),
            ({"tracks": 1}, "tracks_limit"),
            ({"audio_bytes": 10}, "audio_limit"),
        ]
        for patch, want in cases:
            with self.subTest(want=want), mock.patch.dict(ea.LIMITS, patch):
                m, rep = ea.validate_source(self._ok_zip())
                self.assertIsNone(m)
                self.assertIn(want, error_codes(rep))

    def test_duplicate_warnings(self):
        tracks = [track(1, "Same Song", "Same Artist"), track(2, "Same Song", "Same Artist")]
        m, rep = ea.validate_source(self._ok_zip(tracks=tracks))
        self.assertTrue(rep.ok, rep.to_list())
        self.assertIn("dup_title_artist", codes(rep))
        self.assertIn("dup_source_size", codes(rep))

    def test_deep_crc_error(self):
        tracks = [track(1, "Midnight Runner", "Neon Riot")]
        p = write_zip(self.tmp / "crc.zip", "Night Drive FM", tracks, compression=zipfile.ZIP_STORED)
        raw = bytearray(p.read_bytes())
        needle = b"ID3" + bytes([1]) * 4000
        at = raw.find(needle)
        self.assertGreater(at, 0)
        raw[at + 10] ^= 0xFF
        p.write_bytes(bytes(raw))
        m, rep = ea.validate_source(p, deep=False)
        self.assertTrue(rep.ok, rep.to_list())
        m, rep = ea.validate_source(p, deep=True)
        self.assertIsNone(m)
        self.assertIn("crc_error", error_codes(rep))


class CollisionUnitTests(unittest.TestCase):
    """check_collisions against a tiny fake registry (no staging needed)."""

    class FakeRegistry:
        music_hashes = frozenset({0x034A3480})
        music_ext = frozenset()
        sounds_hashes = frozenset()
        sref_hashes = frozenset()
        raw_sounds = b""
        raw_bank = b""
        stations = frozenset({0xEC536D31})
        table1_names = frozenset()
        label_keys = frozenset({"0x6AFEAE2D"})

    def test_detects_each_space(self):
        identity = {"station": ea.resolve_station("test_fm"),
                    "tracks": [ea.resolve_track("test_fm", "song", title="Song", artist="Artist", trackid=1003, index=1)]}
        rep = ea.check_collisions(identity, self.FakeRegistry())
        self.assertFalse(rep.ok)
        ec = error_codes(rep)
        self.assertIn("label_key_taken", ec)  # S key of 1003 = 0x6AFEAE2D
        # station is free in this fake registry
        self.assertNotIn("station_taken", ec)

    def test_plan_dup_hash_inside_plan(self):
        # two tracks with the same title get distinct slugs (same, same_2) but the same title hash
        self.assertEqual(ea.assign_track_slugs(["Same", "Same"]), ["same", "same_2"])
        ident = {"station": ea.resolve_station("x_fm"),
                 "tracks": [ea.resolve_track("x_fm", "same", title="Same", artist="A", trackid=1001, index=1),
                            ea.resolve_track("x_fm", "same_2", title="Same", artist="B", trackid=1001, index=2)]}
        rep = ea.check_collisions(ident, self.FakeRegistry())
        self.assertIn("plan_dup_trackid", error_codes(rep))
        self.assertIn("plan_dup_hash", error_codes(rep))  # title hash repeats
        self.assertIn("plan_dup_key", error_codes(rep))   # title key repeats


@unittest.skipUnless(STAGING_OK, f"staging layer not present: {STAGING}")
class StagingPlanTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.registry = ea.StagingRegistry(STAGING)

    def tearDown(self):
        self._tmp.cleanup()

    def test_registry_v0470(self):
        r = self.registry
        self.assertEqual(r.locales, 13)
        self.assertGreaterEqual(len(r.stations), 143)
        self.assertIn(0xEC536D31, r.stations)
        self.assertIn(0x657C50D8, r.stations)
        self.assertEqual(len(r.trackid_keys), 1715)
        self.assertEqual(len(r.table1_names), 4996)
        self.assertGreaterEqual(len(r.music_hashes), 86751)
        self.assertGreaterEqual(len(r.sounds_hashes), 242011)
        for n in (1003, 1005, 1006, 1008, 1010, 1012):
            self.assertTrue(r.is_trackid_taken(n), n)
        self.assertFalse(r.is_trackid_taken(1013))
        self.assertIn("core.radiostation.flash_fm\\mobland_starburster", r.table1_names)

    def test_fresh_station_plans_clean(self):
        tracks = [track(1, "Midnight Runner", "Neon Riot"), track(2, "Dust & Chrome", "Ekko Drift")]
        p = write_zip(self.tmp / "fresh.zip", "Night Drive FM", tracks)
        m, rep = ea.validate_source(p, deep=True)
        self.assertTrue(rep.ok, rep.to_list())
        ident, coll = ea.plan(m, self.registry)
        self.assertTrue(coll.ok, coll.to_list())
        self.assertEqual(ident["station"]["label"], "radio_night_drive_fm")
        self.assertEqual([t["trackid"] for t in ident["tracks"]], [1013, 1014])
        self.assertEqual([t["track_slug"] for t in ident["tracks"]], ["midnight_runner", "dust_chrome"])

    def test_existing_mobland_is_rejected(self):
        tracks = [track(i + 1, title, artist) for i, (title, artist) in enumerate(MOBLAND_TRACKS)]
        p = write_zip(self.tmp / "mob.zip", "MOBLAND", tracks)
        m, rep = ea.validate_source(p)
        self.assertTrue(rep.ok, rep.to_list())
        ident, coll = ea.plan(m, self.registry)
        self.assertIsNotNone(ident)
        ec = error_codes(coll)
        for want in ("station_taken", "tl_hash_taken", "container_taken", "table1_taken",
                     "title_key_taken", "music_hash_taken", "sound_hash_taken"):
            self.assertIn(want, ec)
        # "The Foggy Dew" -> the_foggy_dew (not the hand-built foggy_dew): only the title collides there
        self.assertEqual(ident["tracks"][1]["track_slug"], "the_foggy_dew")

    def test_cyrillic_name_slug_and_clean_plan(self):
        tracks = [track(1, "Полночный бег", "Неон Райот")]
        p = write_zip(self.tmp / "ru.zip", "Ночной Драйв", tracks)
        m, rep = ea.validate_source(p)
        self.assertTrue(rep.ok, rep.to_list())
        ident, coll = ea.plan(m, self.registry)
        self.assertTrue(coll.ok, coll.to_list())
        self.assertEqual(ident["station"]["label"], "radio_nochnoy_drayv")
        self.assertEqual(ident["tracks"][0]["stream"], "nochnoy_drayv_polnochnyy_beg")


@unittest.skipUnless(STAGING_OK, f"staging layer not present: {STAGING}")
class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _run(self, argv: list[str]) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = ea.main(argv)
        return rc, buf.getvalue()

    def test_validate_json(self):
        p = write_zip(self.tmp / "s.zip", "Night Drive FM", [track(1, "Song", "Artist")])
        out = self.tmp / "report.json"
        rc, text = self._run(["validate", str(p), "--deep", "--json", str(out)])
        self.assertEqual(rc, 0, text)
        data = json.loads(out.read_text(encoding="utf-8"))
        self.assertTrue(data["ok"])
        self.assertEqual(data["manifest"]["name"], "Night Drive FM")
        self.assertIn("validate: OK", text)

    def test_validate_fail_json(self):
        p = write_zip(self.tmp / "s.zip", "", [track(1, "Song", "Artist")])
        out = self.tmp / "report.json"
        rc, text = self._run(["validate", str(p), "--json", str(out)])
        self.assertEqual(rc, 1)
        data = json.loads(out.read_text(encoding="utf-8"))
        self.assertFalse(data["ok"])
        self.assertIn("name_empty", {i["code"] for i in data["issues"]})
        self.assertIn("validate: FAIL", text)

    def test_plan_ok_and_json(self):
        p = write_zip(self.tmp / "s.zip", "Night Drive FM", [track(1, "Midnight Runner", "Neon Riot")])
        out = self.tmp / "plan.json"
        rc, text = self._run(["plan", str(p), "--json", str(out)])
        self.assertEqual(rc, 0, text)
        data = json.loads(out.read_text(encoding="utf-8"))
        self.assertTrue(data["ok"])
        self.assertEqual(data["identity"]["station"]["label"], "radio_night_drive_fm")
        self.assertEqual(data["identity"]["tracks"][0]["trackid"], 1013)
        self.assertEqual(data["registry"]["locales"], 13)
        self.assertIn("plan: OK", text)

    def test_plan_missing_registry(self):
        p = write_zip(self.tmp / "s.zip", "Night Drive FM", [track(1, "Song", "Artist")])
        rc, text = self._run(["plan", str(p), "--staging", str(self.tmp / "no_such_staging")])
        self.assertEqual(rc, 2)
        self.assertIn("registry unavailable", text)


if __name__ == "__main__":
    unittest.main()
