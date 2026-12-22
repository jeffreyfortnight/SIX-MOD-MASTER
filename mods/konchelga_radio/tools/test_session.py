"""Tests for session.py on a throwaway fake VODKA tree (no game, no real installs)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import session


def make_tree(base: Path, loader_disabled: bool = True):
    vodka = base / "VODKA"
    game = base / "game"
    work = base / "work"
    (vodka / "mods" / "rpf").mkdir(parents=True)
    (vodka / "plugins" / ".disabled").mkdir(parents=True)
    (vodka / "logs").mkdir(parents=True)
    (game).mkdir()
    (game / "game_scarlett_master.exe").write_bytes(b"exe")
    (work).mkdir()
    (vodka / "mods" / "rpf" / "audio.rpf").write_bytes(b"layer-v1")
    if loader_disabled:
        (vodka / "mods" / "vicerpf_mods.dll.disabled").write_bytes(b"loader")
    else:
        (vodka / "mods" / "vicerpf_mods.dll").write_bytes(b"loader")
    (vodka / "plugins" / ".disabled" / "konchelga_runtime_hooks.asi").write_bytes(b"hooks")
    (vodka / "plugins" / ".disabled" / "konchelga_c208_hook.asi").write_bytes(b"c208")
    (vodka / "mods" / "konchelga_probe.dll.disabled").write_bytes(b"old-probe")
    (vodka / "logs" / "konchelga-probe.log").write_text("old probe log", encoding="utf-8")
    (vodka / "konchelga_runtime_hooks.log").write_text("old hooks log", encoding="utf-8")
    (vodka / "xinput1_4.dll.off").write_bytes(b"vise-proxy")
    (vodka / "vise.log").write_text("old vise log", encoding="utf-8")
    (vodka / "mods" / "vicerpf_mods.log").write_text("old loader log", encoding="utf-8")
    probe_src = base / "new_probe.dll"
    probe_src.write_bytes(b"new-probe-v022")
    staging = base / "staging"
    staging.mkdir()
    (staging / "vicerpf-mod.json").write_text(json.dumps({"version": "0.35.0"}), encoding="utf-8")
    return vodka, game, work, staging, probe_src


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.vodka, self.game, self.work, self.staging, self.probe = make_tree(self.base)
        self.patch = mock.patch.object(session, "WORK", self.work)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def fake_install(self, marker):
        def run(cmd):
            marker.append(cmd)
            (self.vodka / "mods" / "rpf" / "audio.rpf").write_bytes(b"layer-v2")
            return subprocess.CompletedProcess(cmd, 0, stdout="installed")
        return run

    def test_ensure_loader_restores_disabled_loader(self):
        self.assertEqual(session.ensure_loader(self.vodka), "restored-from-disabled")
        self.assertTrue((self.vodka / "mods" / "vicerpf_mods.dll").is_file())

    def test_ensure_loader_missing_raises(self):
        (self.vodka / "mods" / "vicerpf_mods.dll.disabled").unlink()
        with self.assertRaises(FileNotFoundError):
            session.ensure_loader(self.vodka)

    def test_prepare_requires_closed_flag(self):
        self.assertEqual(session.prepare(self.vodka, self.game, Path("x"), 78, self.staging, self.probe, True, False, ""), 2)
        self.assertFalse((self.work / "session78").exists())

    def test_prepare_and_finish_roundtrip(self):
        calls = []
        with mock.patch.object(session, "mod_version", return_value="0.35.0"):
            rc = session.prepare(self.vodka, self.game, Path("vicerpf.exe"), 78, self.staging, self.probe, True, True,
                                 "test", install=self.fake_install(calls))
        self.assertEqual(rc, 0)
        self.assertEqual(len(calls), 1)
        self.assertIn("mod", calls[0][1])
        self.assertTrue((self.vodka / "mods" / "vicerpf_mods.dll").is_file())
        self.assertEqual((self.vodka / "mods" / "konchelga_probe.dll").read_bytes(), b"new-probe-v022")
        self.assertTrue((self.vodka / "plugins" / "konchelga_runtime_hooks.asi").is_file())
        self.assertTrue((self.vodka / "plugins" / "konchelga_c208_hook.asi").is_file())
        folder = self.work / "session78"
        self.assertTrue((folder / "prior" / "probe.log").is_file())
        self.assertTrue((folder / "backup" / "SHA256SUMS.txt").is_file())
        data = json.loads((folder / "session.json").read_text(encoding="utf-8"))
        self.assertEqual(data["state"], "READY")
        self.assertEqual(data["version"], "0.35.0")
        self.assertEqual(data["audio_sha256"], session.sha256(self.vodka / "mods" / "rpf" / "audio.rpf"))
        # simulate a new run log
        (self.vodka / "logs" / "konchelga-probe.log").write_text("run 31 probe", encoding="utf-8")
        (self.vodka / "konchelga_runtime_hooks.log").write_text("run 31 hooks", encoding="utf-8")
        self.assertEqual(session.finish(self.vodka, 78, False, ""), 2)
        self.assertEqual(session.finish(self.vodka, 78, True, "ok"), 0)
        self.assertFalse((self.vodka / "mods" / "konchelga_probe.dll").exists())
        self.assertTrue((self.vodka / "mods" / "konchelga_probe.dll.disabled").is_file())
        self.assertFalse((self.vodka / "plugins" / "konchelga_runtime_hooks.asi").exists())
        self.assertTrue((self.vodka / "plugins" / ".disabled" / "konchelga_runtime_hooks.asi").is_file())
        self.assertTrue((self.vodka / "mods" / "vicerpf_mods.dll").is_file())
        done = json.loads((folder / "session.json").read_text(encoding="utf-8"))
        self.assertEqual(done["state"], "CLOSED")
        self.assertTrue(done["archive_unchanged"])
        self.assertFalse(done["diagnostics_active"]["probe"])
        self.assertEqual(done["diagnostics_active"]["hooks"], [])
        self.assertTrue((folder / "logs" / "probe.log").read_text(encoding="utf-8") == "run 31 probe")
        self.assertTrue((folder / "logs" / "SHA256SUMS.txt").is_file())

    def test_prepare_detects_archive_change(self):
        with mock.patch.object(session, "mod_version", return_value="0.35.0"):
            session.prepare(self.vodka, self.game, Path("v"), 79, self.staging, self.probe, True, True, "",
                            install=self.fake_install([]))
        (self.vodka / "mods" / "rpf" / "audio.rpf").write_bytes(b"changed")
        session.finish(self.vodka, 79, True, "")
        done = json.loads((self.work / "session79" / "session.json").read_text(encoding="utf-8"))
        self.assertFalse(done["archive_unchanged"])

    def test_prepare_leaves_no_active_plus_disabled_duplicates(self):
        # VODKA 0.9 launcher lists an active file and its .disabled twin as two entries with a
        # "file conflict" badge; prepare must move, not copy, so only one copy stays.
        with mock.patch.object(session, "mod_version", return_value="0.35.0"):
            rc = session.prepare(self.vodka, self.game, Path("v"), 80, self.staging, self.probe, True, True, "",
                                 install=self.fake_install([]))
        self.assertEqual(rc, 0)
        self.assertTrue((self.vodka / "mods" / "vicerpf_mods.dll").is_file())
        self.assertFalse((self.vodka / "mods" / "vicerpf_mods.dll.disabled").exists())
        self.assertTrue((self.vodka / "mods" / "konchelga_probe.dll").is_file())
        self.assertFalse((self.vodka / "mods" / "konchelga_probe.dll.disabled").exists())
        for name in session.HOOKS:
            self.assertTrue((self.vodka / "plugins" / name).is_file())
            self.assertFalse((self.vodka / "plugins" / ".disabled" / name).exists())
        # backup still holds the binaries that were moved
        backup = self.work / "session80" / "backup"
        self.assertTrue((backup / "vicerpf_mods.dll.disabled").is_file())
        self.assertTrue((backup / "disabled_konchelga_runtime_hooks.asi").is_file())

    def test_prepare_without_probe_disables_probe_and_no_hooks(self):
        (self.vodka / "mods" / "konchelga_probe.dll").write_bytes(b"active")
        (self.vodka / "plugins" / "konchelga_runtime_hooks.asi").write_bytes(b"hooks")
        with mock.patch.object(session, "mod_version", return_value="0.33.0"):
            rc = session.prepare(self.vodka, self.game, Path("v"), 80, None, None, False, True, "", install=self.fake_install([]))
        self.assertEqual(rc, 0)
        self.assertFalse((self.vodka / "mods" / "konchelga_probe.dll").exists())
        self.assertFalse((self.vodka / "plugins" / "konchelga_runtime_hooks.asi").exists())
        self.assertEqual(json.loads((self.work / "session80" / "session.json").read_text(encoding="utf-8"))["probe"], "disabled")

    def test_check_reports_ok_after_loader_restore(self):
        self.assertEqual(session.check(self.vodka, self.game, Path("missing-vicerpf")), 1)
        session.ensure_loader(self.vodka)
        with mock.patch.object(session, "mod_list", return_value="1  Konchelga FM native demo  0.35.0"):
            self.assertEqual(session.check(self.vodka, self.game, Path("missing-vicerpf")), 0)

    def test_next_session_id(self):
        (self.work / "session77").mkdir()
        (self.work / "session78").mkdir()
        (self.work / "other").mkdir()
        self.assertEqual(session.next_session_id(self.work), 79)

    def test_ensure_vise_active_and_restored_from_off(self):
        self.assertEqual(session.ensure_vise(self.vodka), "restored-from-off")
        self.assertTrue((self.vodka / "xinput1_4.dll").is_file())
        self.assertFalse((self.vodka / "xinput1_4.dll.off").exists())
        self.assertEqual((self.vodka / "xinput1_4.dll").read_bytes(), b"vise-proxy")
        self.assertEqual(session.ensure_vise(self.vodka), "active")

    def test_ensure_vise_missing_raises(self):
        (self.vodka / "xinput1_4.dll.off").unlink()
        with self.assertRaises(FileNotFoundError):
            session.ensure_vise(self.vodka)

    def test_check_not_ready_when_hooks_active_but_vise_off(self):
        # Exactly the run 48 failure mode: hooks active, proxy renamed to .off -> NOT READY.
        session.ensure_loader(self.vodka)
        session.enable_hooks(self.vodka, True, self.work / "backup")
        with mock.patch.object(session, "mod_list", return_value="1  Konchelga FM native demo  0.40.0"):
            self.assertEqual(session.check(self.vodka, self.game, Path("missing-vicerpf")), 1)
        session.ensure_vise(self.vodka)
        with mock.patch.object(session, "mod_list", return_value="1  Konchelga FM native demo  0.40.0"):
            self.assertEqual(session.check(self.vodka, self.game, Path("missing-vicerpf")), 0)

    def test_prepare_restores_vise_and_records_sha_and_moves_vise_log(self):
        with mock.patch.object(session, "mod_version", return_value="0.40.0"):
            rc = session.prepare(self.vodka, self.game, Path("v"), 81, None, self.probe, True, True, "vise guard")
        self.assertEqual(rc, 0)
        data = json.loads((self.work / "session81" / "session.json").read_text(encoding="utf-8"))
        self.assertEqual(data["vise"]["state"], "restored-from-off")
        self.assertTrue(data["vise"]["active"])
        self.assertFalse(data["vise"]["off"])
        self.assertEqual(data["vise"]["sha256"], session.sha256(self.vodka / "xinput1_4.dll"))
        self.assertTrue((self.work / "session81" / "prior" / "vise.log").is_file())
        self.assertTrue((self.work / "session81" / "backup" / "xinput1_4.dll.off").is_file())
        # finish collects fresh vise.log and leaves the proxy active
        (self.vodka / "vise.log").write_text("fresh vise log", encoding="utf-8")
        self.assertEqual(session.finish(self.vodka, 81, True, "ok"), 0)
        self.assertTrue((self.work / "session81" / "logs" / "vise.log").is_file())
        self.assertEqual((self.work / "session81" / "logs" / "vise.log").read_text(encoding="utf-8"), "fresh vise log")
        self.assertTrue((self.vodka / "xinput1_4.dll").is_file())
        self.assertFalse((self.vodka / "xinput1_4.dll.off").exists())


if __name__ == "__main__":
    unittest.main()
