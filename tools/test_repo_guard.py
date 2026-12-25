"""Unit tests for repo_guard.py pure checks (synthetic inputs, no git or game needed)."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import repo_guard as rg


class PathGuardTests(unittest.TestCase):
    def test_clean_project_paths_pass(self):
        ok = [
            "README.md", "AI_CONTEXT.md", "docs/TOOLS.md",
            "mods/konchelga_radio/tools/editor_build.py",
            "mods/konchelga_radio/tools/test_editor_build.py",
            "mods/konchelga_radio/assets/icons/icon-mobland.png",
            "mods/konchelga_radio/assets/data/radiostationmetadata.zmt",
            "ui/six-radio-editor/public/icon.png",
        ]
        self.assertEqual(rg.check_paths(ok), [])

    def test_music_logs_and_rpfs_rejected(self):
        bad = [
            "mods/konchelga_radio/assets/audio/budu_tvoim_pesikom.awc",
            "mods/konchelga_radio/evidence/run10/run/hooks.log.gz",
            "mods/konchelga_radio/evidence/run10/run/hooks.log",
            "work/stock-base/music_common.dat86.rel",
            "out/audio.rpf",
            "ui/six-radio-editor/release-dist/SIX-Radio-Editor.zip",
        ]
        fails = rg.check_paths(bad)
        for b in bad:
            self.assertTrue(any(b in f for f in fails), f"{b} not caught in {fails}")

    def test_space_path_and_dead_scripts_rejected(self):
        bad = [
            "mods/konchelga radio/tools/native_author.py",
            "mods/konchelga_radio/tools/radio78.py",
            "mods/konchelga_radio/tools/test_radio81.py",
            "mods/konchelga_radio/tools/build_v0420.py",
            "mods/konchelga_radio/evidence/run58/scripts/analyze.py",
            "mods/konchelga_radio/evidence/build-v0330.json",
            "ui/six-radio-editor/src/utils/cn.ts",
        ]
        fails = rg.check_paths(bad)
        for b in bad:
            self.assertTrue(any(b in f for f in fails), f"{b} not caught in {fails}")


class DocGuardTests(unittest.TestCase):
    def test_size_limits_enforced(self):
        sizes = {k: 100 for k in rg.SIZE_LIMITS_KB}
        sizes.update({f"docs/{n}": 100 for n in rg.DOCS_FILES})
        self.assertEqual(rg.check_doc_sizes(sizes), [])
        sizes["AI_CONTEXT.md"] = 16 * 1024
        self.assertTrue(rg.check_doc_sizes(sizes))
        sizes["AI_CONTEXT.md"] = 100
        sizes["docs/TOOLS.md"] = 46 * 1024
        self.assertTrue(rg.check_doc_sizes(sizes))
        sizes["docs/TOOLS.md"] = 100
        del sizes["PROJECT_STATE.md"]
        self.assertTrue(rg.check_doc_sizes(sizes))
        # Per-file override for the D1-D81 registry only
        sizes2 = {k: 100 for k in rg.SIZE_LIMITS_KB}
        sizes2["docs/KONCHELGA_ROADMAP.md"] = 100 * 1024
        self.assertEqual(rg.check_doc_sizes(sizes2), [])
        sizes2["docs/KONCHELGA_ROADMAP.md"] = 121 * 1024
        self.assertTrue(rg.check_doc_sizes(sizes2))

    def test_dead_references_caught_but_placeholders_pass(self):
        self.assertEqual(rg.check_doc_text("README.md", "Run work/session<NN> and see docs/TOOLS.md"), [])
        bad_texts = [
            "Staging is at work/session117/staging-v0.47.0",
            "See tools/radio81.py for parsing",
            "Restore work/konchelga-native/base/config",
            "Uses evidence/build-v0330.json",
            "20 Python-файлов внутри runtime",
            "Edit mods/konchelga_radio/konchelga.json",
        ]
        for t in bad_texts:
            with self.subTest(t=t):
                self.assertTrue(rg.check_doc_text("README.md", t), t)
        # vicerpf-mod.json must NOT match konchelga.json rule
        self.assertEqual(rg.check_doc_text("README.md", "Manifest vicerpf-mod.json"), [])


class ImportAndUiTests(unittest.TestCase):
    def test_deleted_import_caught_in_temp_tree(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "editor_build.py").write_text("import native_author\nimport radio78\n", encoding="utf-8")
            (p / "native_author.py").write_text("import build_v0420\n", encoding="utf-8")
            (p / "build_v0420.py").write_text("x = 1\n", encoding="utf-8")
            seen, bad = rg.ast_local_closure(p, ["editor_build"])
            self.assertIn("editor_build", seen)
            self.assertIn("native_author", seen)
            self.assertTrue(any("radio78" in b for b in bad))
            self.assertTrue(any("build_v0420" in b for b in bad))

    def test_doc_links_checked_on_tracked_paths(self):
        known = {"docs/TOOLS.md", "README.md", "mods/konchelga_radio/tools/session.py"}
        self.assertEqual(rg.check_doc_links("README.md", "[a](docs/TOOLS.md) [s](mods/konchelga_radio/tools/session.py)", known.__contains__), [])
        self.assertEqual(rg.check_doc_links("README.md", "[ext](https://x.y) [ph](work/session<NN>/x) [loc](work/local.dll)", known.__contains__), [])
        bad = rg.check_doc_links("docs/TOOLS.md", "[gone](../README-dead.md) [also](MODDING_NOTES.md)", known.__contains__)
        self.assertEqual(len(bad), 2, bad)

    def test_package_json_bans(self):
        self.assertEqual(rg.check_package_json({"name": "six-radio-editor", "dependencies": {}}), [])
        self.assertTrue(rg.check_package_json({"name": "six-radio-editor", "dependencies": {"clsx": "1"}}))
        self.assertTrue(rg.check_package_json({"name": "arcane", "dependencies": {}}))

    def test_i18n_parity(self):
        good = "const ru = {\n a: 'x',\n b: 'y',\n};\nconst en = {\n a: 'x',\n b: 'z',\n};\n"
        bad = good.replace(" b: 'z',", "")
        self.assertEqual(rg.check_i18n_tsx(good), [])
        self.assertTrue(rg.check_i18n_tsx(bad))
        multiline = (
            "const ru = {\n // don't break on comment\n \"a.b\": 'текст\\nAdded: не ключ',\n 'c': \"{x: 1} внутри строки\",\n};\n"
            "const en: Record<Key, string> = {\n \"a.b\": 'line1\\nAdded: also not a key',\n 'c': \"{y: 2}\",\n};\n"
        )
        self.assertEqual(rg.check_i18n_tsx(multiline), [])


if __name__ == "__main__":
    unittest.main()
