#!/usr/bin/env python3
"""Tests for mods/konchelga_radio/editor_library.json (SIX Radio Editor clean-stock reference list).

The manifest is the single structured source the editor reads (through the Electron bridge
`library()`) to show the 24 STOCK GTA VI wheel stations of the clean stock base layer
(`work/base-layer-stock`, package `Konchelga FM native demo` 1.0.2, 141 class-14 refs). Stock
stations have no project tracks (`tracks == []`) and are displayed with the game's own 256x256
icon PNGs (`work/stock-icons/` locally, `<runtime>/assets/stock-icons/` when packaged). Nothing
custom (POSHLAYA MOLLY, MOBLAND, KONCHELGA) may appear in the stock base.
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
FORBIDDEN = {0xEC536D31, 0x657C50D8, ea.resolve_station("konchelga")["hash"]}


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


class EditorLibraryManifest(unittest.TestCase):
    def test_schema_and_stock_stations(self) -> None:
        data = load_manifest()
        self.assertEqual(data["schema"], "six.radio.library/1")
        self.assertNotIn("updated", data)
        base = data["base_layer"]
        self.assertEqual(base["name"], "Konchelga FM native demo")
        self.assertEqual(base["version"], "1.0.2")
        self.assertEqual(base["staging"], "work/base-layer-stock")
        self.assertEqual(base["wheel_total"], 24)
        self.assertEqual(base["wheel_proven_total"], 27)
        stations = base["stations"]
        self.assertEqual(len(stations), 24)
        self.assertEqual(len({s["id"] for s in stations}), 24)
        self.assertEqual(len({s["hash"] for s in stations}), 24)
        self.assertEqual(len({s["icon"] for s in stations}), 24)
        wheels = [s["wheel_pos"] for s in stations]
        self.assertEqual(wheels, sorted(set(wheels)))
        self.assertEqual((wheels[0], wheels[-1], len(set(wheels))), (1000, 23000, 24))
        self.assertTrue(all(0 < w < ea.RADIO_OFF_WHEEL_POS for w in wheels))
        for st in stations:
            h = int(st["hash"], 16)
            self.assertNotIn(h, FORBIDDEN, st["name"])
            self.assertEqual(st["id"], f"stock-{h:08x}")
            self.assertEqual(st["hash"], ea.hx(h))
            self.assertEqual(st["label"], st["hash"])  # stock stations are keyed by hash label
            self.assertTrue(st["name"].strip())
            self.assertTrue(st["name_ru"].strip())
            self.assertEqual(st["tracks"], [])  # stock stations are game reference only
            self.assertRegex(st["icon"], r"^assets/stock-icons/[0-9a-f]{16}\.png$")

    def test_names_match_stock_locale_labels(self) -> None:
        base = load_manifest()["base_layer"]
        staging = REPO / base["staging"]
        if not (staging / "vicerpf-mod.json").is_file() or not (staging / ea.MUSIC_RES).is_file():
            self.skipTest(f"stock staging not available: {staging}")
        g_en = json.loads((staging / "data.rpf/data/lang/american_final.rpf/global.zldbmt.json")
                          .read_text(encoding="utf-8"))
        g_ru = json.loads((staging / "data.rpf/data/lang/russian_final.rpf/global.zldbmt.json")
                          .read_text(encoding="utf-8"))
        for st in base["stations"]:
            self.assertEqual(g_en.get(st["hash"]), st["name"], st["hash"])
            self.assertEqual(g_ru.get(st["hash"]), st["name_ru"], st["hash"])

    def test_stock_icons_when_extracted(self) -> None:
        base = load_manifest()["base_layer"]
        icons_dir = REPO / "work" / "stock-icons"
        if not icons_dir.is_dir():
            self.skipTest(f"stock icons not extracted: {icons_dir}")
        for st in base["stations"]:
            raw = (icons_dir / Path(st["icon"]).name).read_bytes()
            self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n", st["icon"])
            w, h = struct.unpack_from(">II", raw, 16)
            self.assertEqual((w, h), (256, 256), st["icon"])

    def test_matches_stock_base_layer_when_present(self) -> None:
        base = load_manifest()["base_layer"]
        staging = REPO / base["staging"]
        if not (staging / "vicerpf-mod.json").is_file() or not (staging / ea.MUSIC_RES).is_file():
            self.skipTest(f"stock staging not available: {staging}")
        man = json.loads((staging / "vicerpf-mod.json").read_text(encoding="utf-8-sig"))
        self.assertEqual(man["version"], base["version"])
        self.assertEqual(man["name"], base["name"])
        self.assertEqual(len(man["files"]), 30)
        for f in man["files"]:
            self.assertFalse(f.lower().endswith((".awc", ".png", ".zldbmt")), f)
        reg = ea.StagingRegistry(staging)
        self.assertEqual(reg.locales, 13)
        lib_hashes = {int(s["hash"], 16) for s in base["stations"]}
        self.assertTrue(lib_hashes <= reg.stations)
        self.assertEqual(len(reg.stations), 141)  # class-14 refs: 24 wheel stations + hidden stock refs
        self.assertEqual(reg.class14_count, 141)
        for h in FORBIDDEN:
            self.assertNotIn(h, reg.stations)
        music = na.Meta((staging / ea.MUSIC_RES).read_bytes(), "test-editor-library")
        for st in base["stations"]:
            h = int(st["hash"], 16)
            self.assertIn(h, reg.music_hashes)
            obj = music.objects[music.by_hash[h]]
            self.assertEqual(obj.cls, 16)
            self.assertGreaterEqual(obj.size, 92)
            wheel = struct.unpack_from("<I", music.data, obj.off + 0x0C)[0]
            self.assertEqual(wheel, st["wheel_pos"], st["name"])
            self.assertIn(wheel, reg.wheel_positions)
        self.assertEqual(reg.max_wheel_below_radio_off, 23000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
