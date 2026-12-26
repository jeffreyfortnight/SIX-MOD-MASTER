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

    def test_registry_stock(self):
        """Clean stock base: 141 class-14 refs (24 wheel stations), 13 locales, zero custom stations."""
        r = self.registry
        self.assertEqual(r.locales, 13)
        self.assertEqual(len(r.stations), 141)
        self.assertEqual(len(r.stations), r.class14_count)
        self.assertNotIn(0xEC536D31, r.stations)  # POSHLAYA MOLLY is NOT in clean stock
        self.assertNotIn(0x657C50D8, r.stations)  # MOBLAND is NOT in clean stock
        self.assertEqual(len(r.trackid_keys), 1703)
        self.assertEqual(len(r.table1_names), 4990)
        self.assertEqual(len(r.music_hashes), 86715)
        self.assertEqual(len(r.sounds_hashes), 241999)
        # 1003/1005 are free on clean stock (the old v0.47.0 layer took them for PM);
        # 1703 is the last stock custom-trackid-style key.
        self.assertFalse(r.is_trackid_taken(1003))
        self.assertFalse(r.is_trackid_taken(1005))
        self.assertTrue(r.is_trackid_taken(1703))
        self.assertEqual(r.max_wheel_below_radio_off, 23000)
        self.assertEqual(len(r.wheel_positions), 25)  # 24 stock stations + Radio Off (99000)
        for gone in ("budu_tvoim_pesikom", "mobland_starburster", "rayskiye_tsvety", "beamer_boy"):
            self.assertFalse(any(gone in n for n in r.table1_names), gone)

    def test_fresh_station_plans_clean(self):
        tracks = [track(1, "Midnight Runner", "Neon Riot"), track(2, "Dust & Chrome", "Ekko Drift")]
        p = write_zip(self.tmp / "fresh.zip", "Night Drive FM", tracks)
        m, rep = ea.validate_source(p, deep=True)
        self.assertTrue(rep.ok, rep.to_list())
        ident, coll = ea.plan(m, self.registry)
        self.assertTrue(coll.ok, coll.to_list())
        self.assertEqual(ident["station"]["label"], "radio_night_drive_fm")
        self.assertEqual([t["trackid"] for t in ident["tracks"]], [1003, 1005])
        self.assertEqual([t["track_slug"] for t in ident["tracks"]], ["midnight_runner", "dust_chrome"])

    def test_mobland_and_konchelga_are_free_on_clean_stock(self):
        """Stage 3: on clean stock PM/MOBLAND/KONCHELGA are ordinary project stations (no collisions)."""
        for name, tracks in (
            ("MOBLAND", [track(i + 1, title, artist) for i, (title, artist) in enumerate(MOBLAND_TRACKS)]),
            ("POSHLAYA MOLLY", [track(1, "Буду твоим пёсиком", "POSHLAYA MOLLY")]),
            ("KONCHELGA", [track(1, "Song", "Artist")]),
        ):
            p = write_zip(self.tmp / f"{name[:3].lower()}.zip", name, tracks)
            m, rep = ea.validate_source(p)
            self.assertTrue(rep.ok, rep.to_list())
            ident, coll = ea.plan(m, self.registry)
            self.assertTrue(coll.ok, coll.to_list())
            self.assertEqual(ident["station"]["label"], ea.resolve_station(ea.slugify(name, 20))["label"])
        # a stock station that HAS a named label (Flash FM -> radio_flash_fm = 0x89290E4E) is rejected
        p = write_zip(self.tmp / "ff.zip", "Flash FM", [track(1, "Song", "Artist")])
        m, _ = ea.validate_source(p)
        ident, coll = ea.plan(m, self.registry)
        self.assertEqual(ident["station"]["hash"], 0x89290E4E)
        self.assertIn("station_taken", error_codes(coll))
        self.assertIn("station_key_taken", error_codes(coll))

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
        self.assertEqual(data["identity"]["tracks"][0]["trackid"], 1003)
        self.assertEqual(data["registry"]["locales"], 13)
        self.assertIn("plan: OK", text)

    def test_plan_missing_registry(self):
        p = write_zip(self.tmp / "s.zip", "Night Drive FM", [track(1, "Song", "Artist")])
        rc, text = self._run(["plan", str(p), "--staging", str(self.tmp / "no_such_staging")])
        self.assertEqual(rc, 2)
        self.assertIn("registry unavailable", text)


def write_project_zip(path: Path, stations: list[tuple[str, str, list[dict], dict | None]], *,
                      project_over: dict | None = None,
                      extra_entries: dict[str, bytes] | None = None) -> Path:
    """Project bundle six.radio.project/1: project.json + <dir>/station.json|icon.png|audio/*."""
    proj = {"schema": "six.radio.project/1", "keepOriginalLoudness": False,
            "stations": [{"dir": d} for d, _, _, _ in stations]}
    if project_over:
        proj.update(project_over)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("project.json", json.dumps(proj, ensure_ascii=False, indent=2))
        for si, (d, name, tracks, over) in enumerate(stations):
            manifest = {"schema": "six.radio.source/1", "stationId": f"st-{si + 1}", "name": name,
                        "mode": "add", "icon": "icon.png", "tracks": tracks}
            if over:
                manifest.update(over)
            z.writestr(f"{d}/station.json", json.dumps(manifest, ensure_ascii=False, indent=2))
            z.writestr(f"{d}/icon.png", make_png())
            written: set[str] = set()
            for i, t in enumerate(tracks):
                p = t.get("path") if isinstance(t.get("path"), str) else None
                if p and isinstance(t.get("id"), str) and p not in written:
                    written.add(p)
                    z.writestr(f"{d}/{p}", b"ID3" + bytes([i + 1]) * 4000)
        for k, v in (extra_entries or {}).items():
            z.writestr(k, v)
    return path


class NameLocalesAndInlineTests(unittest.TestCase):
    """Stage-2 manifest extensions: 13-locale station names, keepOriginalLoudness, ASCII inline text."""

    def test_name_locales_aliases_and_trim(self):
        rep = ea.Report()
        out = ea.validate_name_locales({"ru": " Тест FM ", "en-US": "Test FM", "zh-TW": "測試電台",
                                        "ja-JP": "テスト", "de": "Test FM DE"}, rep)
        self.assertTrue(rep.ok, rep.to_list())
        self.assertEqual(out, {"russian": "Тест FM", "american": "Test FM", "chinesetrad": "測試電台",
                               "japanese": "テスト", "german": "Test FM DE"})
        self.assertIn("trimmed", codes(rep))
        self.assertEqual(ea.canonical_locale("EN_us"), "american")
        self.assertEqual(ea.canonical_locale("pt-BR"), "brazilian")
        self.assertEqual(ea.canonical_locale("zh-Hans"), "chinesesimp")
        self.assertIsNone(ea.canonical_locale("klingon"))

    def test_name_locales_errors(self):
        rep = ea.Report()
        ea.validate_name_locales(["x"], rep)
        self.assertIn("nameLocales_type", error_codes(rep))
        rep = ea.Report()
        ea.validate_name_locales({"klingon": "X", "ru": "A", "russian": "B", "de": "x" * 37, "fr": ""}, rep)
        ec = error_codes(rep)
        for want in ("nameLocales_unknown", "nameLocales_dup", "nameLocales_long", "nameLocales_empty"):
            self.assertIn(want, ec)

    def test_manifest_carries_locales_and_keep_original(self):
        with tempfile.TemporaryDirectory() as td:
            p = write_zip(Path(td) / "s.zip", "Night Drive FM", [track(1, "Song", "Artist")],
                          manifest_over={"nameLocales": {"ru": "Ночной Драйв", "en": "Night Drive"},
                                         "keepOriginalLoudness": True})
            m, rep = ea.validate_source(p)
            self.assertTrue(rep.ok, rep.to_list())
            self.assertEqual(m["nameLocales"], {"russian": "Ночной Драйв", "american": "Night Drive"})
            self.assertTrue(m["keepOriginalLoudness"])
            p2 = write_zip(Path(td) / "bad.zip", "Night Drive FM", [track(1, "Song", "Artist")],
                           manifest_over={"keepOriginalLoudness": "yes"})
            m2, rep2 = ea.validate_source(p2)
            self.assertIsNone(m2)
            self.assertIn("keepOriginalLoudness_type", error_codes(rep2))

    def test_stable_track_slugs_ignore_playlist_order(self):
        tracks = [{"id": "b", "title": "Same Song"}, {"id": "a", "title": "Same Song"},
                  {"id": "c", "title": "Другая песня"}]
        slugs = ea.assign_track_slugs_stable(tracks)
        self.assertEqual(slugs, ["same_song_2", "same_song", "drugaya_pesnya"])
        rev = list(reversed(tracks))
        self.assertEqual(ea.assign_track_slugs_stable(rev), list(reversed(slugs)))
        # a different track id set keeps the same base for the first duplicate
        self.assertEqual(ea.assign_track_slugs_stable([{"id": "z", "title": "Same Song"}]), ["same_song"])

    def test_stable_track_slugs_unicode_fallback(self):
        titles = ["日本語のタイトル 🎵", "!!! ???"]
        slugs = ea.assign_track_slugs_stable([{"id": "1", "title": titles[0]}, {"id": "2", "title": titles[1]}])
        for t, s in zip(titles, slugs):
            self.assertEqual(s, f"trk_{ea.na.joaat(t) & 0xFFFFFFFF:08x}")
            self.assertLessEqual(len(s), 24)
        self.assertEqual(len(set(slugs)), 2)

    def test_ascii_inline_for_fixed_buffers(self):
        self.assertEqual(ea.ascii_inline("Пёсик и я", 63, "TRACK"), "PESIK I YA")
        self.assertEqual(ea.ascii_inline("日本語", 63, "TRACK"), "TRACK")
        self.assertEqual(ea.ascii_inline("Café Déjà Vu", 60, "ARTIST"), "CAFE DEJA VU")
        long = ea.ascii_inline("A" * 200, 63, "X")
        self.assertLessEqual(len(long.encode("ascii")), 63)
        self.assertNotIn("\x00", ea.ascii_inline("a\x00b", 60, "X"))


class ProjectBundleTests(unittest.TestCase):
    """validate_project_sources: project bundle six.radio.project/1 and multi-source mode."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _bundle(self, name="project.zip", **kw) -> Path:
        return write_project_zip(self.tmp / name, [
            ("stations/01", "Night Drive FM",
             [track(1, "Midnight Runner", "Neon Riot"), track(2, "Dust & Chrome", "Ekko Drift")],
             {"stationId": "st-1", "nameLocales": {"ru": "Ночной Драйв"}}),
            ("stations/02", "Test FM Two", [track(1, "Tone", "Unit")], {"stationId": "st-2"}),
        ], **kw)

    def test_bundle_two_stations(self):
        items, rep = ea.validate_project_sources([self._bundle()], deep=True)
        try:
            self.assertTrue(rep.ok, rep.to_list())
            self.assertEqual([it[0]["stationId"] for it in items], ["st-1", "st-2"])
            self.assertEqual([it[2] for it in items], ["stations/01", "stations/02"])
            self.assertEqual([len(it[0]["tracks"]) for it in items], [2, 1])
            self.assertEqual(items[0][0]["nameLocales"], {"russian": "Ночной Драйв"})
            self.assertEqual(items[1][0]["nameLocales"], {})
        finally:
            ea.close_sources(items)

    def test_project_keep_original_flag_propagates(self):
        items, rep = ea.validate_project_sources([self._bundle(project_over={"keepOriginalLoudness": True})])
        try:
            self.assertTrue(rep.ok, rep.to_list())
            self.assertTrue(all(it[0]["keepOriginalLoudness"] for it in items))
        finally:
            ea.close_sources(items)

    def test_multi_source_mode(self):
        z1 = write_zip(self.tmp / "a.zip", "Night Drive FM", [track(1, "Song A", "Artist")])
        z2 = write_zip(self.tmp / "b.zip", "Test FM Two", [track(1, "Song B", "Artist")])
        items, rep = ea.validate_project_sources([z1, z2])
        try:
            self.assertTrue(rep.ok, rep.to_list())
            self.assertEqual([it[0]["name"] for it in items], ["Night Drive FM", "Test FM Two"])
            self.assertEqual([it[2] for it in items], [None, None])
        finally:
            ea.close_sources(items)

    def test_bundle_schema_and_stray_file(self):
        items, rep = ea.validate_project_sources([self._bundle("bad_schema.zip", project_over={"schema": "six.radio.project/9"})])
        self.assertEqual(items, [])
        self.assertIn("project_schema", error_codes(rep))
        items, rep = ea.validate_project_sources([self._bundle("stray.zip", extra_entries={"notes.txt": b"hi"})])
        self.assertEqual(items, [])
        self.assertIn("project_entry_unexpected", error_codes(rep))

    def test_bundle_unsafe_or_missing_dirs(self):
        p = write_project_zip(self.tmp / "evil.zip", [("../evil", "Evil FM", [track(1, "S", "A")], None)])
        items, rep = ea.validate_project_sources([p])
        self.assertEqual(items, [])
        self.assertIn("project_station_dir", error_codes(rep))
        # declared station folder absent from the archive
        with zipfile.ZipFile(self.tmp / "missing.zip", "w") as z:
            z.writestr("project.json", json.dumps({"schema": "six.radio.project/1",
                                                   "stations": [{"dir": "stations/01"}, {"dir": "stations/02"}]}))
            z.writestr("stations/01/station.json", json.dumps(
                {"schema": "six.radio.source/1", "stationId": "s1", "name": "One FM", "mode": "add",
                 "icon": "icon.png", "tracks": [track(1, "Song", "Artist")]}))
            z.writestr("stations/01/icon.png", make_png())
            z.writestr("stations/01/audio/001.mp3", b"ID3" + b"\x01" * 4000)
        items, rep = ea.validate_project_sources([self.tmp / "missing.zip"])
        self.assertEqual(items, [])
        self.assertIn("project_station_missing", error_codes(rep))

    def test_empty_sources(self):
        items, rep = ea.validate_project_sources([])
        self.assertEqual(items, [])
        self.assertIn("project_empty", error_codes(rep))


@unittest.skipUnless(STAGING_OK, f"staging layer not present: {STAGING}")
class ProjectPlanTests(unittest.TestCase):
    """plan_project on the real clean-stock registry (24 stock wheel stations, zero custom)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.registry = ea.StagingRegistry(STAGING)

    def tearDown(self):
        self._tmp.cleanup()

    def _manifests(self, bundle: Path) -> list[dict]:
        items, rep = ea.validate_project_sources([bundle])
        self.assertTrue(rep.ok, rep.to_list())
        out = [it[0] for it in items]
        ea.close_sources(items)
        return out

    def _bundle(self, name="project.zip", stations=None) -> Path:
        stations = stations or [
            ("stations/01", "Night Drive FM",
             [track(1, "Midnight Runner", "Neon Riot"), track(2, "Dust & Chrome", "Ekko Drift")],
             {"stationId": "st-1"}),
            ("stations/02", "Test FM Two", [track(1, "Tone", "Unit"), track(2, "Second Song", "Unit")],
             {"stationId": "st-2"}),
        ]
        return write_project_zip(self.tmp / name, stations)

    def test_two_station_plan_ids_and_wheel_positions(self):
        pp, rep = ea.plan_project(self._manifests(self._bundle()), self.registry)
        self.assertTrue(rep.ok, rep.to_list())
        s1, s2 = pp["stations"]
        self.assertEqual(s1["identity"]["station"]["label"], "radio_night_drive_fm")
        self.assertEqual(s2["identity"]["station"]["label"], "radio_test_fm_two")
        self.assertEqual([t["trackid"] for t in s1["identity"]["tracks"]], [1003, 1005])
        self.assertEqual([t["trackid"] for t in s2["identity"]["tracks"]], [1006, 1008])
        self.assertEqual([s1["identity"]["station"]["wheel_pos"], s2["identity"]["station"]["wheel_pos"]],
                         [24000, 25000])
        # 24 stock + 2 custom = 26 on the wheel: within the proven 27-station live wheel -> no warning
        self.assertNotIn("wheel_capacity_unproven", codes(rep))
        self.assertTrue(rep.ok)
        # title object hashes are station-unique even for identical titles across stations
        self.assertEqual([t["track_slug"] for t in s1["identity"]["tracks"]], ["midnight_runner", "dust_chrome"])
        fmt = ea.format_project_plan(pp)
        self.assertEqual(fmt["schema"], "six.radio.project/1")
        self.assertEqual(fmt["stations"][0]["identity"]["station"]["wheel_pos"], 24000)
        self.assertEqual(fmt["stations"][0]["identity"]["tracks"][0]["track_id"], "t1")

    def test_identical_titles_across_stations_do_not_collide(self):
        stations = [
            ("stations/01", "Night Drive FM", [track(1, "Песня раз", "Артист")], {"stationId": "st-1"}),
            ("stations/02", "Test FM Two", [track(1, "Песня раз", "Артист")], {"stationId": "st-2"}),
        ]
        pp, rep = ea.plan_project(self._manifests(self._bundle("dup_titles.zip", stations)), self.registry)
        self.assertTrue(rep.ok, rep.to_list())
        h = [s["identity"]["tracks"][0]["hashes"] for s in pp["stations"]]
        self.assertNotEqual(h[0]["title"], h[1]["title"])
        self.assertNotEqual(h[0]["track"], h[1]["track"])
        self.assertNotEqual(h[0]["sound"], h[1]["sound"])
        self.assertEqual(pp["stations"][0]["identity"]["tracks"][0]["trackid"], 1003)
        self.assertEqual(pp["stations"][1]["identity"]["tracks"][0]["trackid"], 1005)

    def test_pins_keep_trackids_across_reorder_and_add(self):
        base = self._manifests(self._bundle())
        pp1, rep1 = ea.plan_project(base, self.registry)
        self.assertTrue(rep1.ok, rep1.to_list())
        pins = ea.pins_from_report({"project": ea.format_project_plan(pp1)})
        self.assertEqual(pins, {"st-1": {"t1": 1003, "t2": 1005}, "st-2": {"t1": 1006, "t2": 1008}})
        # reorder tracks and add a new first station: pinned tracks keep their trackid, new ones get fresh ids
        stations = [
            ("stations/00", "Brand New FM", [track(1, "Fresh", "New")], {"stationId": "st-0"}),
            ("stations/01", "Night Drive FM",
             [track(2, "Dust & Chrome", "Ekko Drift"), track(1, "Midnight Runner", "Neon Riot")],
             {"stationId": "st-1"}),
            ("stations/02", "Test FM Two", [track(1, "Tone", "Unit"), track(2, "Second Song", "Unit"),
                                            track(3, "Third", "Unit")],
             {"stationId": "st-2"}),
        ]
        pp2, rep2 = ea.plan_project(self._manifests(self._bundle("v2.zip", stations)), self.registry,
                                    pinned_trackids=pins)
        self.assertTrue(rep2.ok, rep2.to_list())
        got = {s["stationId"]: {t["track_id"]: t["trackid"] for t in s["identity"]["tracks"]} for s in pp2["stations"]}
        self.assertEqual(got["st-1"], {"t2": 1005, "t1": 1003})
        self.assertEqual(got["st-2"], {"t1": 1006, "t2": 1008, "t3": 1012})
        self.assertEqual(got["st-0"]["t1"], 1010)  # first free trackid not used by pins
        # reordered playlist keeps track slugs (streams/AWC names) of pinned tracks
        self.assertEqual([t["track_slug"] for t in pp2["stations"][1]["identity"]["tracks"]],
                         ["dust_chrome", "midnight_runner"])

    def test_pin_validation_errors(self):
        base = self._manifests(self._bundle())
        cases = [
            ({"st-1": {"t1": 1703}}, "trackid_pin_taken"),
            ({"st-1": {"t1": 1003}, "st-2": {"t1": 1003}}, "trackid_pin_dup"),
            ({"st-1": {"t1": 99}}, "trackid_pin_invalid"),
            ({"st-1": {"t1": True}}, "trackid_pin_invalid"),
            ({"st-1": {"nope": 1003}}, None),  # pin for a removed track is ignored
        ]
        for pins, want in cases:
            pp, rep = ea.plan_project(base, self.registry, pinned_trackids=pins)
            if want is None:
                self.assertTrue(rep.ok, rep.to_list())
                self.assertEqual(pp["stations"][0]["identity"]["tracks"][0]["trackid"], 1003)
            else:
                self.assertIn(want, error_codes(rep), (pins, rep.to_list()))
                self.assertFalse(rep.ok)

    def test_duplicate_station_id_and_slug_dedup(self):
        stations = [
            ("stations/01", "Night Drive FM", [track(1, "A", "B")], {"stationId": "same"}),
            ("stations/02", "Other FM", [track(1, "C", "D")], {"stationId": "same"}),
        ]
        _, rep = ea.plan_project(self._manifests(self._bundle("dupid.zip", stations)), self.registry)
        self.assertIn("project_dup_station_id", error_codes(rep))
        stations = [
            ("stations/01", "Test FM", [track(1, "A", "B")], {"stationId": "a"}),
            ("stations/02", "Test-FM!", [track(1, "C", "D")], {"stationId": "b"}),
        ]
        pp, rep = ea.plan_project(self._manifests(self._bundle("slugdup.zip", stations)), self.registry)
        self.assertTrue(rep.ok, rep.to_list())
        self.assertEqual([s["identity"]["station"]["slug"] for s in pp["stations"]], ["test_fm", "test_fm_2"])
        self.assertIn("station_slug_dedup", codes(rep))
        self.assertNotEqual(pp["stations"][0]["identity"]["station"]["hash"],
                            pp["stations"][1]["identity"]["station"]["hash"])

    def test_stock_names_are_free_and_three_custom_trips_the_wheel_warning(self):
        """Stage 3: MOBLAND/PM/KONCHELGA are normal stations on clean stock; > 27 on the wheel only warns."""
        stations = [("stations/01", "MOBLAND", [track(1, "Starburster", "Fontaines D.C.")], {"stationId": "m"})]
        pp, rep = ea.plan_project(self._manifests(self._bundle("mob.zip", stations)), self.registry)
        self.assertTrue(rep.ok, rep.to_list())
        self.assertEqual(pp["stations"][0]["identity"]["station"]["label"], "radio_mobland")
        self.assertEqual(pp["stations"][0]["identity"]["tracks"][0]["trackid"], 1003)
        # 24 stock + 4 custom = 28 > 27 proven -> warning, build still allowed
        four = [(f"stations/{i:02d}", f"Extra {i} FM", [track(1, "Song", "Artist")], {"stationId": f"e{i}"})
                for i in range(1, 5)]
        pp4, rep4 = ea.plan_project(self._manifests(self._bundle("four.zip", four)), self.registry)
        self.assertTrue(rep4.ok, rep4.to_list())
        self.assertIn("wheel_capacity_unproven", codes(rep4))
        self.assertEqual([s["identity"]["station"]["wheel_pos"] for s in pp4["stations"]],
                         [24000, 25000, 26000, 27000])

    def test_keep_original_loudness_warning(self):
        stations = [("stations/01", "Night Drive FM", [track(1, "A", "B")], {"stationId": "a"})]
        pp, rep = ea.plan_project(self._manifests(self._bundle("orig.zip", stations)), self.registry,
                                  keep_original_loudness=True)
        self.assertTrue(rep.ok, rep.to_list())
        self.assertTrue(pp["stations"][0]["keep_original_loudness"])
        self.assertIn("original_loudness", codes(rep))

    def test_class14_limit(self):
        stations = [("stations/01", "Night Drive FM", [track(1, "A", "B")], {"stationId": "a"})]
        base = self._manifests(self._bundle("lim.zip", stations))
        with mock.patch.object(self.registry, "class14_count", 255):
            _, rep = ea.plan_project(base, self.registry)
        self.assertIn("class14_limit", error_codes(rep))

    def test_cli_validate_and_plan_project_with_pins_report(self):
        bundle = self._bundle("cli.zip")
        out1 = self.tmp / "plan1.json"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = ea.main(["validate-project", "--project", str(bundle), "--deep"])
        self.assertEqual(rc, 0, buf.getvalue())
        self.assertIn("validate-project: OK", buf.getvalue())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = ea.main(["plan-project", "--project", str(bundle), "--json", str(out1)])
        self.assertEqual(rc, 0, buf.getvalue())
        data = json.loads(out1.read_text(encoding="utf-8"))
        self.assertTrue(data["ok"])
        self.assertEqual(data["adapter"], ea.STAGE2_ADAPTER_VERSION)
        self.assertEqual([s["identity"]["tracks"][0]["trackid"] for s in data["identity"]["stations"]], [1003, 1006])
        # --pins accepts the previous plan-project report JSON (identity tree, not the summary list)
        self.assertEqual(ea.pins_from_report(data),
                         {"st-1": {"t1": 1003, "t2": 1005}, "st-2": {"t1": 1006, "t2": 1008}})
        out2 = self.tmp / "plan2.json"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = ea.main(["plan-project", "--project", str(bundle), "--pins", str(out1), "--json", str(out2)])
        self.assertEqual(rc, 0, buf.getvalue())
        data2 = json.loads(out2.read_text(encoding="utf-8"))
        self.assertEqual([[t["trackid"] for t in s["identity"]["tracks"]] for s in data2["identity"]["stations"]],
                         [[1003, 1005], [1006, 1008]])
        # broken project -> exit 1 with issues, never a traceback
        bad = write_project_zip(self.tmp / "bad.zip", [("stations/01", "", [track(1, "A", "B")], None)])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = ea.main(["plan-project", "--project", str(bad)])
        self.assertEqual(rc, 1)
        self.assertIn("plan-project: FAIL", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
