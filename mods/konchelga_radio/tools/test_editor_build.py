#!/usr/bin/env python3
"""Tests for editor_build (SIX Radio Editor -> Konchelga Radio stage 3 builder / install / rollback).

Fast unit tests run everywhere. The plan tests need the clean stock base staging layer
(work/base-layer-stock). The end-to-end build test needs base staging + ffmpeg + patched vicerpf
and is skipped unless all three exist (set SIX_EDITOR_BUILD_IT=0 to force-skip it, e.g. on a
slow/disk-tight machine). The AWC gate fixture is produced by the builder's own encoder and
skipped when ffmpeg is absent.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import editor_adapter as ea  # noqa: E402
import editor_build as eb  # noqa: E402

from PIL import Image  # noqa: E402

STAGING = ea.DEFAULT_STAGING
STAGING_OK = STAGING.is_dir() and (STAGING / ea.MUSIC_RES).is_file()
FFMPEG = eb.find_ffmpeg()[0]
BUILD_IT_OK = (STAGING_OK and eb.DEFAULT_VICERPF.is_file() and FFMPEG is not None
               and os.environ.get("SIX_EDITOR_BUILD_IT", "1") != "0")


def png_bytes(w: int, h: int, mode: str = "RGBA", color=(200, 32, 96)) -> bytes:
    im = Image.new(mode, (w, h), color if mode == "RGB" else (*color, 255))
    b = io.BytesIO()
    im.save(b, format="PNG")
    return b.getvalue()


def make_tone_wav(path: Path, seconds: float = 3.2, freq: float = 440.0) -> Path:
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


def make_project_zip(tmp: Path, stations: list[dict], *, name: str = "project.zip",
                     project_over: dict | None = None) -> Path:
    """stations: [{"dir", "stationId", "name", "tracks": [(track_id, title, artist, freq), ...], "over": {...}}]"""
    proj = {"schema": "six.radio.project/1", "keepOriginalLoudness": False,
            "stations": [{"dir": s["dir"]} for s in stations]}
    if project_over:
        proj.update(project_over)
    out = tmp / name
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("project.json", json.dumps(proj, ensure_ascii=False))
        for si, s in enumerate(stations):
            tracks = []
            for ti, (tid, title, artist, freq) in enumerate(s["tracks"], start=1):
                wav = make_tone_wav(tmp / f"{s['stationId']}_{tid}.wav", freq=freq)
                rel = f"audio/{ti:03d}.wav"
                z.write(wav, f"{s['dir']}/{rel}")
                tracks.append({"id": tid, "title": title, "artist": artist,
                               "durationMs": 3200, "path": rel, "source": wav.name})
            z.writestr(f"{s['dir']}/icon.png", png_bytes(768, 768))
            man = {"schema": "six.radio.source/1", "stationId": s["stationId"], "name": s["name"],
                   "mode": "add", "icon": "icon.png", "tracks": tracks}
            man.update(s.get("over") or {})
            z.writestr(f"{s['dir']}/station.json", json.dumps(man, ensure_ascii=False))
    return out


class IconNormalizationTests(unittest.TestCase):
    def test_768_rgba_becomes_512_rgba_png(self):
        out, info = eb.normalize_stage_icon(png_bytes(768, 768, "RGBA"))
        self.assertEqual(ea.png_header(out), (512, 512, 8, 6))
        self.assertEqual((info["source_width"], info["source_height"]), (768, 768))
        self.assertEqual((info["staged_width"], info["staged_height"]), (512, 512))
        self.assertEqual(info["sha256"], hashlib.sha256(out).hexdigest())
        self.assertEqual(info["bytes"], len(out))

    def test_rgb_and_non_square_inputs(self):
        out, _ = eb.normalize_stage_icon(png_bytes(768, 768, "RGB"))
        self.assertEqual(ea.png_header(out), (512, 512, 8, 6))
        out, info = eb.normalize_stage_icon(png_bytes(1024, 512, "RGBA"))
        self.assertEqual((info["source_width"], info["source_height"]), (1024, 512))
        self.assertEqual(ea.png_header(out), (512, 512, 8, 6))
        out, _ = eb.normalize_stage_icon(png_bytes(512, 512, "RGBA"))
        self.assertEqual(ea.png_header(out), (512, 512, 8, 6))

    def test_garbage_is_rejected(self):
        with self.assertRaises(eb.BuildFailure):
            eb.normalize_stage_icon(b"definitely not a png")


class CleanTracklistTests(unittest.TestCase):
    def test_stock_shaped_layout(self):
        b, rels = eb.build_clean_direct_tl([501, 502, 503], 178)
        self.assertEqual(len(b), 0x4C + 12)
        self.assertEqual(b[:4], bytes.fromhex("110480aa"))
        self.assertEqual(b[1], 0x04)
        self.assertEqual(struct.unpack_from("<I", b, 0x08)[0], 178)
        self.assertEqual(struct.unpack_from("<I", b, 0x10)[0], 0x0A00)
        self.assertEqual(struct.unpack_from("<I", b, 0x44)[0], 0xFFFFFFFF)
        self.assertEqual(struct.unpack_from("<I", b, 0x48)[0], 3)
        self.assertEqual(list(struct.unpack_from("<3I", b, 0x4C)), [501, 502, 503])
        self.assertEqual(rels, [0x08, 0x4C, 0x50, 0x54])

    def test_single_track_and_empty(self):
        b, rels = eb.build_clean_direct_tl([7], 178)
        self.assertEqual(len(b), 0x50)
        self.assertEqual(rels, [0x08, 0x4C])
        with self.assertRaises(eb.BuildFailure):
            eb.build_clean_direct_tl([], 178)


@unittest.skipUnless(FFMPEG is not None, "ffmpeg required to generate an AWC fixture")
class AwcGateTests(unittest.TestCase):
    """An AWC produced by the builder's encoder (256k/640 B, MK_TRACKID 1003) passes its gates
    and fails closed on a wrong trackid or stream."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        tmp = Path(cls._tmp.name)
        wav = make_tone_wav(tmp / "gate_tone.wav", seconds=2.4)
        cls.raw, cls.enc = eb.encode_track_awc(wav, "gate_fixture", 1003, cache_dir=tmp / "cache",
                                               ffmpeg=FFMPEG, tmp_dir=tmp / "enc_tmp")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_gates_pass_for_matching_stream_and_trackid(self):
        g = eb.check_awc_gates(self.raw, "gate_fixture", 1003)
        self.assertEqual(g["packet_min"], 640)
        self.assertEqual(g["packet_max"], 640)
        self.assertEqual(g["over_gate"], 0)
        self.assertEqual(g["mk_trackid"], 1003)
        self.assertEqual(len(g["cue"]), 7)
        self.assertGreater(g["duration_ms"], 1500)

    def test_gates_fail_closed_on_wrong_trackid_or_stream(self):
        with self.assertRaises(eb.BuildFailure):
            eb.check_awc_gates(self.raw, "gate_fixture", 1004)
        with self.assertRaises(eb.BuildFailure):
            eb.check_awc_gates(self.raw, "other_stream", 1003)
        with self.assertRaises(Exception):
            eb.check_awc_gates(b"\x00" * 64, "x", 1)


class TargetAndPathSafetyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_resolve_target_profiles(self):
        t = eb.resolve_target("vodka")
        self.assertEqual((t["profile"], t["layer"], t["is_real_vodka"]), ("vodka", "vodka", True))
        t = eb.resolve_target("custom", custom_mods_dir=self.tmp / "mods", layer="victory")
        self.assertEqual(t["layer"], "victory")
        self.assertFalse(t["is_real_vodka"])
        self.assertEqual(t["layer"], "victory")
        for kw in ({"profile": "custom"}, {"profile": "evil"},
                   {"profile": "vodka", "layer": "victory"},
                   {"profile": "custom", "custom_mods_dir": str(self.tmp), "layer": "nope"}):
            with self.assertRaises(eb.BuildFailure) as cm:
                eb.resolve_target(**kw)
            self.assertEqual(cm.exception.exit_code, 2)

    def test_validate_target_paths_refusals(self):
        game = self.tmp / "game"
        safe = self.tmp / "safe_mods"
        eb.validate_target_paths(safe, game_dir=game)  # must not raise
        bad_cases = [
            (game, {"game_dir": game}),
            (game / "mods", {"game_dir": game}),
            (eb.REPO, {"game_dir": game}),
            (eb.DEFAULT_BASE_STAGING, {"game_dir": game}),
            (eb.WORK / "probe", {"game_dir": game}),
            (self.tmp / "s", {"game_dir": game, "staging_dir": self.tmp / "s"}),
            (safe, {"game_dir": game, "forbidden_overlaps": [safe / "state"]}),
        ]
        for mods_dir, kw in bad_cases:
            with self.assertRaises(eb.BuildFailure, msg=str(mods_dir)):
                eb.validate_target_paths(mods_dir, **kw)

    def test_install_and_rollback_require_closed_and_never_touch_target(self):
        mods = self.tmp / "mods"
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.install_layer(self.tmp / "st", profile="custom", custom_mods_dir=mods, closed=False,
                             state_dir=self.tmp / "state", backup_root=self.tmp / "bk")
        self.assertEqual(cm.exception.exit_code, 2)
        self.assertEqual((cm.exception.report or {}).get("code"), "closed_required")
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.rollback_target(profile="custom", custom_mods_dir=mods, closed=False,
                               state_dir=self.tmp / "state")
        self.assertEqual((cm.exception.report or {}).get("code"), "closed_required")
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.rollback_target(profile="custom", custom_mods_dir=mods, closed=True,
                               state_dir=self.tmp / "state", process_checker=lambda: {"game_running": False})
        self.assertEqual((cm.exception.report or {}).get("code"), "no_rollback_point")
        self.assertFalse(mods.exists())

    def test_install_refuses_game_overlap_and_missing_staging(self):
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.install_layer(self.tmp / "st", profile="custom", custom_mods_dir=eb.DEFAULT_GAME_DIR / "mods",
                             closed=True, state_dir=self.tmp / "state", backup_root=self.tmp / "bk")
        self.assertEqual(cm.exception.exit_code, 2)
        mods = self.tmp / "mods2"
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.install_layer(self.tmp / "nope", profile="custom", custom_mods_dir=mods, closed=True,
                             state_dir=self.tmp / "state2", backup_root=self.tmp / "bk2",
                             process_checker=lambda: {"game_running": False})
        self.assertIn("staging manifest missing", str(cm.exception))
        self.assertFalse(mods.exists())

    def test_vicerpf_failure_summary_reports_reason_code_and_lock_hint(self):
        locked = {"output_tail": "note: x\nwarning: y\n"
                                 "error: moving C:/m/vicerpf/packages/Konchelga FM native demo aside: "
                                 "Отказано в доступе. (os error 5) (access refused: the file may be open in the game "
                                 "or another program, or read-only)\n"}
        reason, code, hint = eb._vicerpf_failure_summary(locked)
        self.assertEqual(code, "target_locked")
        self.assertTrue(reason.startswith("moving C:/m/vicerpf/packages/Konchelga FM native demo aside"))
        self.assertNotIn("error:", reason.lower())
        self.assertIn("File Explorer", hint)
        reason2, code2, hint2 = eb._vicerpf_failure_summary({"output_tail": "error: mod manifest version mismatch"})
        self.assertEqual((reason2, code2, hint2), ("mod manifest version mismatch", "vicerpf_failed", ""))
        reason3, code3, _ = eb._vicerpf_failure_summary({"output_tail": ""})
        self.assertEqual((reason3, code3), ("", "vicerpf_failed_unknown"))
        long_reason, _, _ = eb._vicerpf_failure_summary({"output_tail": "error: " + "x" * 900})
        self.assertEqual(len(long_reason), 500)
        self.assertTrue(long_reason.endswith("..."))

    def test_deploy_duplicate_fix_hooks_installs_plugin_and_scope(self):
        root = self.tmp / "vodka"
        plugins = root / "plugins"
        (plugins / ".disabled").mkdir(parents=True)
        (root / "xinput1_4.dll").write_bytes(b"proxy")
        stale = plugins / ".disabled" / eb.HOOKS_ASI_NAME
        stale.write_bytes(b"old")
        fake_asi = self.tmp / "hooks.asi"
        fake_asi.write_bytes(b"MZ fake hooks v0.15.0")
        res = eb.deploy_duplicate_fix_hooks(root, [0x14F52D80, 0xABCDEF01, 0x14F52D80], hooks_asi=fake_asi)
        self.assertTrue(res["ok"])
        self.assertEqual(res["status"], "active")
        self.assertEqual(res["stations"], ["0x14f52d80", "0xabcdef01"])
        active = plugins / eb.HOOKS_ASI_NAME
        self.assertEqual(active.read_bytes(), fake_asi.read_bytes())
        self.assertEqual(res["hook_sha256"], eb.sha256_file(fake_asi))
        self.assertFalse(stale.exists())
        self.assertTrue(res["stale_disabled_removed"])
        scope_path = root / eb.HOOKS_SCOPE_NAME
        scope = scope_path.read_text(encoding="utf-8")
        self.assertIn("0x14f52d80", scope)
        self.assertIn("0xabcdef01", scope)
        self.assertEqual(res["scope_path"], str(scope_path.resolve()))
        # reinstall replaces the scope instead of appending; an empty list clears it
        res2 = eb.deploy_duplicate_fix_hooks(root, [0x11112222], hooks_asi=fake_asi)
        self.assertFalse(res2["stale_disabled_removed"])
        scope2 = scope_path.read_text(encoding="utf-8")
        self.assertIn("0x11112222", scope2)
        self.assertNotIn("0x14f52d80", scope2)
        res3 = eb.deploy_duplicate_fix_hooks(root, [], hooks_asi=fake_asi)
        self.assertEqual(res3["stations"], [])
        self.assertNotIn("0x11112222", scope_path.read_text(encoding="utf-8"))

    def test_deploy_duplicate_fix_hooks_fails_closed(self):
        fake_asi = self.tmp / "hooks.asi"
        fake_asi.write_bytes(b"MZ")
        root = self.tmp / "vodka_noplugins"
        root.mkdir()
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.deploy_duplicate_fix_hooks(root, [0x14F52D80], hooks_asi=fake_asi)
        self.assertEqual(cm.exception.report["code"], "hooks_no_plugin_dir")
        root2 = self.tmp / "vodka_novise"
        (root2 / "plugins").mkdir(parents=True)
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.deploy_duplicate_fix_hooks(root2, [0x14F52D80], hooks_asi=fake_asi)
        self.assertEqual(cm.exception.report["code"], "hooks_vise_inactive")
        self.assertIn("VISE", cm.exception.report["hint"])
        (root2 / "xinput1_4.dll.off").write_bytes(b"proxy")
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.deploy_duplicate_fix_hooks(root2, [0x14F52D80], hooks_asi=fake_asi)
        self.assertIn("xinput1_4.dll.off", cm.exception.report["hint"])
        (root2 / "xinput1_4.dll").write_bytes(b"proxy")
        (root2 / "plugins" / eb.HOOKS_ASI_NAME).write_bytes(b"keep me")
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.deploy_duplicate_fix_hooks(root2, [0x14F52D80], hooks_asi=self.tmp / "missing.asi")
        self.assertEqual(cm.exception.report["code"], "hooks_binary_missing")
        # fail-closed: previous active plugin untouched, no scope written
        self.assertEqual((root2 / "plugins" / eb.HOOKS_ASI_NAME).read_bytes(), b"keep me")
        self.assertFalse((root2 / eb.HOOKS_SCOPE_NAME).exists())

    def test_custom_station_hashes_requires_stock_and_staging_music(self):
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.custom_station_hashes(self.tmp / "nostaging", stock_staging=self.tmp / "nostock")
        self.assertEqual(cm.exception.report["code"], "staging_invalid")
        st = self.tmp / "stage"
        (st / eb.MUSIC).parent.mkdir(parents=True)
        (st / eb.MUSIC).write_bytes(b"\x00" * 16)
        with self.assertRaises(eb.BuildFailure) as cm:
            eb.custom_station_hashes(st, stock_staging=self.tmp / "nostock")
        self.assertEqual(cm.exception.report["code"], "stock_base_missing")
        if (eb.DEFAULT_BASE_STAGING / eb.MUSIC).is_file():
            self.assertEqual(eb.custom_station_hashes(eb.DEFAULT_BASE_STAGING), [])

    def test_default_hooks_asi_resolves_bundled_or_dev_binary(self):
        p = eb.default_hooks_asi()
        self.assertEqual(p.name, eb.HOOKS_ASI_NAME)
        self.assertTrue(p.is_absolute())

    def test_cli_install_without_closed_prints_json_exit2(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = eb.main(["install", "--staging", str(self.tmp / "st"), "--profile", "custom",
                          "--custom-mods-dir", str(self.tmp / "mods"), "--state-dir", str(self.tmp / "state")])
        self.assertEqual(rc, 2)
        data = json.loads(buf.getvalue())
        self.assertFalse(data["ok"])
        self.assertEqual(data["code"], "closed_required")

    def test_targets_status_is_read_only_on_empty_custom_target(self):
        mods = self.tmp / "empty_mods"
        st = eb.targets_status(profile="custom", custom_mods_dir=mods, state_dir=self.tmp / "state")
        self.assertTrue(st["ok"])
        self.assertEqual(st["target"]["profile"], "custom")
        self.assertFalse(st["installed_mods_json"]["exists"])
        self.assertFalse(st["rollback_available"])
        self.assertFalse(mods.exists())

    def test_env_overrides_paths_in_fresh_process(self):
        """First-run setup passes user folders via SIX_* env vars; a fresh CLI process must honor them."""
        fake = self.tmp
        (fake / "vodka" / "mods" / "rpf").mkdir(parents=True)
        (fake / "game").mkdir()
        (fake / "game" / "game_scarlett_master.exe").write_bytes(b"")
        env = dict(os.environ)
        env.update({
            "SIX_VODKA_MODS": str(fake / "vodka" / "mods"),
            "SIX_GAME_DIR": str(fake / "game"),
            "SIX_BASE_STAGING": str(fake / "staging"),
            "SIX_VICERPF": str(fake / "vicerpf.exe"),
        })
        r = subprocess.run([sys.executable, str(HERE / "editor_build.py"), "targets", "--profile", "vodka",
                            "--state-dir", str(fake / "state")],
                           capture_output=True, text=True, env=env, cwd=str(HERE), timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        self.assertTrue(d["ok"])
        self.assertEqual(Path(d["target"]["mods_dir"]), (fake / "vodka" / "mods").resolve())
        self.assertTrue(d["target"]["is_real_vodka"])
        self.assertEqual(Path(d["defaults"]["game_dir"]), (fake / "game").resolve())
        self.assertEqual(Path(d["defaults"]["base_staging"]), (fake / "staging").resolve())
        self.assertEqual(Path(d["defaults"]["vicerpf"]), (fake / "vicerpf.exe").resolve())
        self.assertTrue(d["defaults"]["game_exe_exists"])
        self.assertEqual(Path(d["state_dir"]), (fake / "state").resolve())
        # installation safety still refuses the game folder when the VODKA mods dir is pointed at it
        with self.assertRaises(eb.BuildFailure):
            eb.validate_target_paths(fake / "game" / "mods", game_dir=fake / "game")


@unittest.skipUnless(STAGING_OK, f"staging layer not present: {STAGING}")
class PlanLayerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _stations(self):
        return [
            {"dir": "stations/01", "stationId": "st-1", "name": "Night Drive FM",
             "tracks": [("t1", "Midnight Runner", "Neon Riot", 412), ("t2", "Dust & Chrome", "Ekko Drift", 589)],
             "over": {"nameLocales": {"ru": "Ночной Драйв"}}},
            {"dir": "stations/02", "stationId": "st-2", "name": "Test FM Two",
             "tracks": [("t1", "Tone", "Unit", 763)]},
        ]

    def test_plan_layer_multi_station_project(self):
        z = make_project_zip(self.tmp, self._stations())
        rep = eb.plan_layer([z], base_staging=STAGING)
        self.assertTrue(rep["ok"], rep["issues"])
        self.assertEqual((rep["station_count"], rep["track_count"]), (2, 3))
        self.assertEqual(rep["pins"], {"st-1": {"t1": 1003, "t2": 1005}, "st-2": {"t1": 1006}})
        s1, s2 = rep["project"]["stations"]
        self.assertEqual([s1["identity"]["station"]["wheel_pos"], s2["identity"]["station"]["wheel_pos"]],
                         [24000, 25000])
        self.assertEqual(s1["nameLocales"], {"russian": "Ночной Драйв"})
        codes = {i["code"] for i in rep["issues"]}
        # 24 stock + 2 project stations = 26 on the wheel, within the proven 27 (session 126)
        self.assertNotIn("wheel_capacity_unproven", codes)
        self.assertEqual(rep["adapter_version"], ea.STAGE2_ADAPTER_VERSION)

    def test_plan_layer_errors_are_structured(self):
        bad = make_project_zip(self.tmp, self._stations(), name="bad.zip",
                               project_over={"schema": "six.radio.project/9"})
        rep = eb.plan_layer([bad], base_staging=STAGING)
        self.assertFalse(rep["ok"])
        self.assertIn("project_schema", {i["code"] for i in rep["issues"]})
        self.assertEqual(rep["station_count"], 0)
        rep2 = eb.plan_layer([], base_staging=STAGING)
        self.assertFalse(rep2["ok"])
        self.assertIn("project_empty", {i["code"] for i in rep2["issues"]})
        with self.assertRaises(eb.BuildFailure):
            eb.plan_layer([bad], base_staging=self.tmp / "no_such_staging")

    def test_cli_plan_project_json_only_stdout(self):
        z = make_project_zip(self.tmp, self._stations())
        out = self.tmp / "plan.json"
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = eb.main(["plan", "--project", str(z), "--staging", str(STAGING), "--json", str(out)])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertTrue(data["ok"])
        self.assertEqual(data["pins"]["st-1"]["t1"], 1003)
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["pins"], data["pins"])


@unittest.skipUnless(BUILD_IT_OK, "base staging + ffmpeg + patched vicerpf required for the build test")
class BuildIntegrationTests(unittest.TestCase):
    """End-to-end build_layer: 2 stations / 3 tracks, then rebuild with reorder + new track + pins."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.cache = self.tmp / "cache"

    def tearDown(self):
        self._tmp.cleanup()

    def _stations(self, v2: bool = False):
        st = [
            {"dir": "stations/01", "stationId": "st-1", "name": "Night Drive FM",
             "tracks": [("t1", "Midnight Runner", "Neon Riot", 412), ("t2", "Dust & Chrome", "Ekko Drift", 589)],
             "over": {"nameLocales": {"ru": "Ночной Драйв"}}},
            {"dir": "stations/02", "stationId": "st-2", "name": "Test FM Two",
             "tracks": [("t1", "Tone", "Unit", 763)], "over": {}},
        ]
        if v2:
            st[0]["tracks"] = list(reversed(st[0]["tracks"])) + [("t3", "Third Added Later", "Late Artist", 634)]
            st[1]["tracks"] = st[1]["tracks"] + [("t4", "Another Song", "Unit", 512)]
        return st

    def test_build_then_cached_rebuild_keeps_ids(self):
        b1 = make_project_zip(self.tmp, self._stations(), name="b1.zip")
        out1 = self.tmp / "staging1"
        rep1 = eb.build_layer([b1], out1, base_staging=STAGING, cache_dir=self.cache)
        self.assertTrue(rep1["ok"], rep1.get("error"))
        self.assertTrue(rep1["mod_check"]["ok"], rep1["mod_check"])
        self.assertEqual((rep1["audio"]["cache_hits"], rep1["audio"]["cache_misses"]), (0, 3))
        self.assertEqual(rep1["music_common"]["class14"]["count_after"], 143)  # 141 stock + 2
        self.assertEqual(rep1["zmt"]["items_after"], 26)  # 24 stock + 2
        man = json.loads((out1 / eb.MAN).read_text(encoding="utf-8"))
        self.assertEqual(man["version"], rep1["version"])
        self.assertEqual(len(man["files"]), rep1["tree"]["files_count"])
        for t in rep1["audio"]["tracks"]:
            self.assertEqual(t["packet_min"], 640)
            self.assertEqual(t["packet_max"], 640)
            self.assertAlmostEqual(t["output_loudness"]["I"], eb.TARGET_I, delta=eb.I_TOL + 0.01)
            self.assertLessEqual(t["output_loudness"]["TP"], eb.TP_CEIL + 0.05)
        pins = rep1["pins"]
        self.assertEqual(pins, {"st-1": {"t1": 1003, "t2": 1005}, "st-2": {"t1": 1006}})
        self.assertEqual({(t["stationId"], t["track_id"]): t["trackid"] for t in rep1["audio"]["tracks"]},
                         {("st-1", "t1"): 1003, ("st-1", "t2"): 1005, ("st-2", "t1"): 1006})

        b2 = make_project_zip(self.tmp, self._stations(v2=True), name="b2.zip")
        out2 = self.tmp / "staging2"
        rep2 = eb.build_layer([b2], out2, base_staging=STAGING, cache_dir=self.cache, pinned_trackids=pins)
        self.assertTrue(rep2["ok"], rep2.get("error"))
        self.assertEqual((rep2["audio"]["cache_hits"], rep2["audio"]["cache_misses"]), (3, 2))
        by_key = {(t["stationId"], t["track_id"]): t for t in rep2["audio"]["tracks"]}
        for t in rep1["audio"]["tracks"]:
            t2 = by_key[(t["stationId"], t["track_id"])]
            self.assertEqual(t2["trackid"], t["trackid"])
            self.assertEqual(t2["sha256"], t["sha256"])  # unchanged source -> byte-identical AWC
            self.assertEqual(t2["stream"], t["stream"])
        self.assertEqual(by_key[("st-1", "t3")]["trackid"], 1008)
        self.assertEqual(by_key[("st-2", "t4")]["trackid"], 1010)
        # TL rows follow the new playlist order, hashes stay the per-track hashes
        m = ea.na.Meta((out2 / eb.MUSIC).read_bytes(), "check")
        for st in rep2["project"]["stations"]:
            tl_h = int(st["identity"]["station"]["tracklist"]["hash"], 16)
            tb = m.obj_bytes(m.objects[m.by_hash[tl_h]])
            n_t = struct.unpack_from("<I", tb, 0x48)[0]
            rows = [m.ext[struct.unpack_from("<I", tb, 0x4C + 4 * i)[0]][0] for i in range(n_t)]
            self.assertEqual(rows, [int(t["hashes"]["track"], 16) for t in st["identity"]["tracks"]])
        self.assertEqual([t["track_slug"] for t in rep2["project"]["stations"][0]["identity"]["tracks"]],
                         ["dust_chrome", "midnight_runner", "third_added_later"])


if __name__ == "__main__":
    unittest.main()
