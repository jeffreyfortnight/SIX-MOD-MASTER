#!/usr/bin/env python3
"""Tests for mods/konchelga_radio/editor_library.json (SIX Radio Editor base-layer library).

The manifest is the single structured source the editor reads (through the Electron bridge
`library()`) to show the stations that are already part of the base layer v0.47.0:
POSHLAYA MOLLY (0xEC536D31) and MOBLAND (0x657C50D8). It must stay consistent with the
identities derived by editor_adapter.resolve_station and with the staged layer itself.
"""
from __future__ import annotations

import json
import struct
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import editor_adapter as ea  # noqa: E402

na = ea.na
MOD = HERE.parent
MANIFEST = MOD / "editor_library.json"
REPO = MOD.parents[1]


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


class EditorLibraryManifest(unittest.TestCase):
    def test_schema_and_icons(self) -> None:
        data = load_manifest()
        self.assertEqual(data["schema"], "six.radio.library/1")
        base = data["base_layer"]
        self.assertTrue(base["name"])
        self.assertRegex(base["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(base["wheel_total"], base["wheel_proven_total"])
        stations = base["stations"]
        self.assertEqual([s["name"] for s in stations], ["POSHLAYA MOLLY", "MOBLAND"])
        self.assertEqual(len({s["id"] for s in stations}), len(stations))
        self.assertEqual(len({s["hash"] for s in stations}), len(stations))
        self.assertEqual(len({s["label"] for s in stations}), len(stations))
        self.assertEqual(len({s["wheel_pos"] for s in stations}), len(stations))
        all_tids: list[int] = []
        for st in stations:
            icon = (MOD / st["icon"]).resolve()
            self.assertTrue(str(icon).startswith(str(MOD.resolve())), st["icon"])
            raw = icon.read_bytes()
            self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n", st["icon"])
            w, h = struct.unpack_from(">II", raw, 16)
            self.assertEqual((w, h), (512, 512), st["icon"])  # same 512x512 PNG staged into ttdb_ui.ttpf
            self.assertTrue(st["tracks"])
            for tr in st["tracks"]:
                self.assertIsInstance(tr["title"], str)
                self.assertTrue(tr["title"].strip())
                self.assertIsInstance(tr["artist"], str)
                self.assertTrue(tr["artist"].strip())
                self.assertIsInstance(tr["duration_ms"], int)
                self.assertGreater(tr["duration_ms"], 0)
                self.assertIsInstance(tr["trackid"], int)
                self.assertIsInstance(tr["stream"], str)
                self.assertRegex(tr["stream"], r"^[a-z0-9_]+$")
                all_tids.append(tr["trackid"])
        self.assertEqual(len(all_tids), len(set(all_tids)))

    def test_identity_matches_adapter(self) -> None:
        base = load_manifest()["base_layer"]
        for st in base["stations"]:
            # PM keeps its historical label radio_konchelga_fm (the display name is POSHLAYA MOLLY);
            # MOBLAND's label is exactly what slugify(name) derives. Both hashes come from the label.
            slug = st["label"][len("radio_"):]
            self.assertTrue(st["label"].startswith("radio_"))
            self.assertRegex(slug, r"^[a-z0-9_]+$")
            ident = ea.resolve_station(slug)
            self.assertEqual(st["label"], ident["label"])
            self.assertEqual(int(st["hash"], 16), ident["hash"])
            self.assertEqual(st["hash"], ea.hx(ident["hash"]))

    def test_matches_staged_base_layer_when_present(self) -> None:
        base = load_manifest()["base_layer"]
        staging = REPO / base["staging"]
        if not (staging / "vicerpf-mod.json").is_file() or not (staging / ea.MUSIC_RES).is_file():
            self.skipTest(f"staging not available: {staging}")
        man = json.loads((staging / "vicerpf-mod.json").read_text(encoding="utf-8-sig"))
        self.assertEqual(man["version"], base["version"])
        self.assertEqual(man["name"], base["name"])
        reg = ea.StagingRegistry(staging)
        self.assertEqual(reg.locales, 13)
        music = na.Meta((staging / ea.MUSIC_RES).read_bytes(), "test-editor-library")
        loc_dir = staging / "data.rpf/data/lang"
        globals_by_loc = {
            d.name: json.loads((d / "global.zldbmt.json").read_text(encoding="utf-8"))
            for d in sorted(p for p in loc_dir.iterdir() if p.is_dir())
        }
        for st in base["stations"]:
            h = int(st["hash"], 16)
            ident = ea.resolve_station(st["label"][len("radio_"):])
            self.assertIn(h, reg.stations, "station hash must be referenced by class-14")
            self.assertIn(h, reg.music_hashes)
            self.assertIn(ident["tracklist"]["hash"], reg.music_hashes)
            obj = music.objects[music.by_hash[h]]
            self.assertEqual(obj.cls, 16)
            self.assertEqual(obj.size, 0x198)
            wheel = struct.unpack_from("<I", music.data, obj.off + 0x0C)[0]
            self.assertEqual(wheel, st["wheel_pos"], st["name"])
            tl = music.objects[music.by_hash[ident["tracklist"]["hash"]]]
            self.assertEqual(tl.cls, 17)
            for tr in st["tracks"]:
                self.assertTrue(reg.is_trackid_taken(tr["trackid"]), tr["trackid"])
                ks = ea.hx(na.joaat(f"{tr['trackid']}S"))
                ka = ea.hx(na.joaat(f"{tr['trackid']}A"))
                self.assertIn(ks, reg.label_keys, f"{tr['trackid']}S label missing")
                self.assertIn(ka, reg.label_keys, f"{tr['trackid']}A label missing")
                for loc, g in globals_by_loc.items():
                    self.assertEqual(g.get(ks), tr["title"], f"{loc}: {tr['trackid']}S")
                    self.assertEqual(g.get(ka), tr["artist"], f"{loc}: {tr['trackid']}A")


if __name__ == "__main__":
    unittest.main(verbosity=2)
