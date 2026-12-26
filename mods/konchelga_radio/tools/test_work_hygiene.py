#!/usr/bin/env python3
"""Synthetic tests for tools/work_hygiene.py (temp dirs only, never touches real work/)."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location("work_hygiene", REPO / "tools" / "work_hygiene.py")
assert SPEC and SPEC.loader
wh = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = wh
SPEC.loader.exec_module(wh)


class WorkHygieneTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="wh_test_")
        self.addCleanup(self._tmp.cleanup)
        self.work = Path(self._tmp.name) / "work"
        self.work.mkdir()

    def _mk(self, rel: str, content: bytes = b"x") -> Path:
        p = self.work / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
        return p

    def test_base_layer_cache_vicerpf_and_build_always_protected(self):
        self._mk("base-layer-v0.47.0/vicerpf-mod.json", b"{}")
        self._mk("cache/vicerpf/vicerpf.zip", b"zip")
        self._mk("stock-base/music_common.dat86.rel", b"rel")
        self._mk("stock-icons/a9f0c7e3951a62e2.png", b"png")
        self._mk("base-layer-stock/vicerpf-mod.json", b"{}")
        self._mk("vicerpf-src/target/release/vicerpf.exe", b"exe")
        self._mk("build/hooks/konchelga_runtime_hooks.asi", b"asi")
        self._mk("session117/staging-old/vicerpf-mod.json", b"{}")
        self._mk("session118/prior/a.rpf", b"rpf")

        _keeps, plan = wh.build_plan(self.work.resolve(), [], None, keep_re=False)
        names = {p.relative_to(self.work.resolve()).parts[0] for p in plan}
        self.assertIn("session117", names)
        self.assertIn("session118", names)
        self.assertNotIn("base-layer-v0.47.0", names)
        self.assertNotIn("cache", names)
        self.assertNotIn("stock-base", names)
        self.assertNotIn("stock-icons", names)
        self.assertNotIn("base-layer-stock", names)
        self.assertNotIn("vicerpf-src", names)
        self.assertNotIn("build", names)

    def test_re_kept_only_with_flag_and_apply_removes_plan(self):
        self._mk("re/ghidra_projects/x/db.gbf", b"db")
        self._mk("session900/tmp.bin", b"data")

        _k1, plan1 = wh.build_plan(self.work.resolve(), [], None, keep_re=True)
        self.assertTrue(all("re" not in p.relative_to(self.work.resolve()).parts[:1] for p in plan1))

        keeps, plan2 = wh.build_plan(self.work.resolve(), [], None, keep_re=False)
        self.assertTrue(any(p == self.work.resolve() / "re" for p in plan2))

        errs = wh.remove_tree_files(self.work.resolve() / "session900")
        self.assertEqual(errs, [])
        self.assertFalse((self.work / "session900").exists())
        # Base layer still present and protected on a subsequent plan
        self._mk("base-layer-v0.47.0/vicerpf-mod.json", b"{}")
        keeps3, plan3 = wh.build_plan(self.work.resolve(), [], None, keep_re=True)
        self.assertIn(self.work.resolve() / "base-layer-v0.47.0", keeps3)
        self.assertTrue(all(p.name != "base-layer-v0.47.0" for p in plan3))

    def test_latest_session_ignores_non_numeric_names(self):
        self._mk("session12/session.json", b"{}")
        self._mk("session113x/session.json", b"{}")
        ls = wh.latest_session(self.work.resolve())
        self.assertIsNotNone(ls)
        self.assertEqual(ls[0], 12)


if __name__ == "__main__":
    unittest.main()
