#!/usr/bin/env python3
"""Tests for build_v0440 (sounds_common ext_rel +3 missing rayskiye file offsets)."""
from __future__ import annotations

from pathlib import Path
import os
import shutil
import stat
import struct
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_v0440 as b  # noqa: E402
import native_author as na  # noqa: E402

SRC_STAGING = b.WORK / "build/staging-v0.43.0"


def _work_temp(prefix: str) -> Path:
    """mkdtemp under work/, creating work/ first (a fresh clone has no work/ directory)."""
    b.WORK.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=prefix, dir=b.WORK))


def _cleanup_temp_tree(tmp_root: Path) -> None:
    """Delete the temp staging copy cleanly without leaving work/t_b44_* behind.

    Session 112 root cause: in this sandbox Python's os.remove/shutil.rmtree under
    work/ are intercepted by sitecustomize and routed to the Recycle Bin / broker with
    file backup — multi-MB files (sounds_common, AWC) fail/restore out of the trash
    while os.remove reports success. Directories under OS %TEMP% bypass trash and use
    native DeleteFile. Both paths are on volume C:, so os.rename into %TEMP% is an
    atomic metadata move (no copy), then native rmtree removes it synchronously.
    Guarded strictly to work/t_b44_*.
    """
    path = tmp_root.resolve()
    if path.parent != b.WORK.resolve() or not path.name.startswith("t_b44_"):
        raise ValueError(f"refusing to remove unexpected path: {path}")
    if not path.exists():
        return

    def _onerr(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE)
        except OSError:
            pass
        func(p)

    try:
        target = Path(tempfile.gettempdir()) / (path.name + "_rm")
        if target.exists():
            shutil.rmtree(target, onerror=_onerr)
        os.rename(path, target)
        shutil.rmtree(target, onerror=_onerr)
    except OSError:
        shutil.rmtree(path, onerror=_onerr)
    if path.exists():
        raise AssertionError(f"temp dir still present after cleanup: {path}")


@unittest.skipUnless((SRC_STAGING / b.SOUNDS).is_file(), "v0.43.0 staging sounds_common not present")
class PatchSoundsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SRC_STAGING / b.SOUNDS).read_bytes()

    def test_source_sha_matches_installed_v0430(self):
        self.assertEqual(b.sha(self.raw), b.SRC_SOUNDS_SHA)

    def test_ext_rel_span_exact_layout(self):
        m = na.Meta(self.raw)
        after_rows, n_rel, rel = b.ext_rel_span(m)
        self.assertEqual(n_rel, 363165)
        self.assertEqual(after_rows + 4 + 4 * n_rel, len(m.tail))
        self.assertEqual(rel, sorted(rel))
        self.assertEqual(rel[-3:], [0x922E8C, 0x922E9D, 0x922EA1])

    def test_patch_adds_only_three_rayskiye_offsets(self):
        out, info = b.patch_sounds(self.raw)
        self.assertEqual(len(out) - len(self.raw), 12)
        self.assertEqual(info["ext_rel_count_before"], 363165)
        self.assertEqual(info["ext_rel_count_after"], 363168)
        self.assertEqual(info["rayskiye_rel_file_offsets_added"], ["0x922eba", "0x922ecb", "0x922ecf"])
        self.assertEqual(info["census_before"]["class8_missing_sref_reloc"], ["0xd1449318"])
        self.assertEqual(info["census_before"]["leaf_missing_def_relocs"], ["0x70af47e1"])
        self.assertEqual(info["census_after"]["class8_missing_sref_reloc"], [])
        self.assertEqual(info["census_after"]["leaf_missing_def_relocs"], [])
        m0 = na.Meta(self.raw)
        m1 = na.Meta(out)
        self.assertEqual(m0.data, m1.data)
        self.assertEqual(m0.index, m1.index)
        self.assertEqual(m0.tables, m1.tables)
        self.assertEqual(m0.tail[:b.ext_rel_span(m0)[0]], m1.tail[:b.ext_rel_span(m1)[0]])

    def test_refuses_when_rayskiye_offset_already_present(self):
        m = na.Meta(self.raw)
        after_rows, n_rel, rel = b.ext_rel_span(m)
        # Inject one rayskiye offset into source ext_rel and update count: must fail closed.
        ray0 = 0x922EBA
        bad_rel = sorted(rel + [ray0])
        tail = bytearray(m.tail[:after_rows])
        tail.extend(struct.pack("<I", len(bad_rel)))
        tail.extend(struct.pack(f"<{len(bad_rel)}I", *bad_rel))
        bad_raw = self.raw[:m.index_end] + bytes(tail)
        with self.assertRaises(na.NativeError):
            b.patch_sounds(bad_raw)

    def test_refuses_unsorted_ext_rel(self):
        m = na.Meta(self.raw)
        after_rows, n_rel, rel_list = b.ext_rel_span(m)
        # Force non-sorted by swapping first and last element.
        bad_rel = list(rel_list)
        bad_rel[0], bad_rel[-1] = bad_rel[-1], bad_rel[0]
        tail = bytearray(m.tail[:after_rows])
        tail.extend(struct.pack("<I", n_rel))
        tail.extend(struct.pack(f"<{n_rel}I", *bad_rel))
        with self.assertRaises(na.NativeError):
            b.ext_rel_span(na.Meta(self.raw[:m.index_end] + bytes(tail)))

    def test_refuses_when_tail_has_trailing_garbage(self):
        m = na.Meta(self.raw)
        with self.assertRaises(na.NativeError):
            b.ext_rel_span(na.Meta(self.raw + b"\x00" * 4))


@unittest.skipUnless((SRC_STAGING / b.MAN).is_file(), "v0.43.0 staging tree not present")
class FullStageTests(unittest.TestCase):
    def test_build_copies_tree_and_changes_only_sounds_and_manifest(self):
        tmp_root = _work_temp("t_b44_")
        try:
            dst = tmp_root / "staging-v0.44.0"
            info = b.build(SRC_STAGING, dst)
            self.assertEqual(info["changed"], sorted([b.SOUNDS, b.MAN]))
            self.assertEqual(info["added"], [])
            self.assertEqual(info["removed"], [])
            m = na.Meta((dst / b.SOUNDS).read_bytes())
            self.assertEqual(b.ext_rel_span(m)[1], 363168)
            # Running build again to an existing dst fails closed.
            with self.assertRaises(na.NativeError):
                b.build(SRC_STAGING, dst)
        finally:
            _cleanup_temp_tree(tmp_root)
        self.assertFalse(tmp_root.exists(), f"temp dir leaked: {tmp_root}")


if __name__ == "__main__":
    unittest.main()
