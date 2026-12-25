"""Synthetic unit tests for stock_integrity.py (no game, staging or .rel files needed)."""
from __future__ import annotations

import unittest
from types import SimpleNamespace

import stock_integrity as si


def make_c14(count: int, extra_refs: int, pad: int = 572) -> bytes:
    buf = bytearray(pad + 4 * extra_refs)
    buf[0] = 0x0E
    buf[5] = count
    for i in range(6, pad):
        buf[i] = (i * 7) & 0xFF
    for i in range(extra_refs):
        val = 98222 + i
        buf[pad + 4 * i: pad + 4 * (i + 1)] = val.to_bytes(4, "little")
    return bytes(buf)


class Class14DiffTests(unittest.TestCase):
    def test_one_two_three_stations_pass(self):
        for n in (1, 2, 3):
            with self.subTest(n=n):
                r = si.validate_class14_diff(make_c14(141, 0), make_c14(141 + n, n), min_added=1)
                self.assertTrue(r["ok"], r)
                self.assertEqual(r["added_count"], n)

    def test_zero_added_allowed_only_when_min_added_zero(self):
        b14 = make_c14(141, 0)
        self.assertFalse(si.validate_class14_diff(b14, b14, min_added=1)["ok"])
        self.assertTrue(si.validate_class14_diff(b14, b14, min_added=0)["ok"])

    def test_wrong_tail_length_rejected(self):
        r = si.validate_class14_diff(make_c14(141, 0), make_c14(143, 1), min_added=1)
        self.assertFalse(r["ok"])
        self.assertIn("4 * count delta", r["reason"])

    def test_middle_byte_change_rejected(self):
        b14 = bytearray(make_c14(141, 0))
        s14 = bytearray(make_c14(142, 1))
        s14[10] ^= 0x01
        self.assertFalse(si.validate_class14_diff(bytes(b14), bytes(s14))["ok"])

    def test_byte5_only_change_with_prefix_change_rejected(self):
        b14 = bytearray(make_c14(141, 0))
        s14 = bytearray(make_c14(142, 1))
        s14[0] = 0x0F
        self.assertFalse(si.validate_class14_diff(bytes(b14), bytes(s14))["ok"])

    def test_count_wrap_or_decrease_rejected(self):
        r = si.validate_class14_diff(make_c14(255, 0), make_c14(2, 4), min_added=1)
        self.assertFalse(r["ok"])

    def test_short_object_rejected(self):
        self.assertFalse(si.validate_class14_diff(b"\x00" * 5, b"\x00" * 20)["ok"])


class ResourceCheckTests(unittest.TestCase):
    @staticmethod
    def fake_meta(objs, ext, sections=(b"s0",)):
        by_hash = {o.hash: i for i, o in enumerate(objs)}
        raw = {o.hash: o.data for o in objs}
        return SimpleNamespace(
            objects=objs, by_hash=by_hash, obj_bytes=lambda o: raw[o.hash],
            ext=ext, ext_rel=[], sections=list(sections),
        )

    def test_untouched_stock_with_class14_and_append_passes(self):
        b14, s14 = make_c14(141, 0), make_c14(142, 1)
        b_objs = [
            SimpleNamespace(hash=0x14DA885C, cls=14, size=len(b14), data=b14),
            SimpleNamespace(hash=0x11111111, cls=8, size=25, data=b"S" * 25),
        ]
        s_objs = [
            SimpleNamespace(hash=0x14DA885C, cls=14, size=len(s14), data=s14),
            SimpleNamespace(hash=0x11111111, cls=8, size=25, data=b"S" * 25),
            SimpleNamespace(hash=0x22222222, cls=15, size=20, data=b"N" * 20),
        ]
        bm = self.fake_meta(b_objs, [1, 2, 3])
        sm = self.fake_meta(s_objs, [1, 2, 3, 4])
        r = si.check_resource(bm, sm, is_sounds=False)
        out = {"music": r, "sounds": {**r, "sref_rows": {"prefix_identical": True}},
               "class14_diff": si.validate_class14_diff(b14, s14)}
        self.assertEqual(si.collect_problems(out), [])

    def test_modified_stock_object_and_ext_change_fail(self):
        b_objs = [SimpleNamespace(hash=0x11111111, cls=8, size=4, data=b"STOK")]
        s_objs = [SimpleNamespace(hash=0x11111111, cls=8, size=4, data=b"HACK")]
        bm = self.fake_meta(b_objs, [1, 2])
        sm = self.fake_meta(s_objs, [9, 2])
        r = si.check_resource(bm, sm, is_sounds=False)
        out = {"music": r, "sounds": {**r, "sref_rows": {"prefix_identical": True}},
               "class14_diff": {"ok": True, "reason": ""}}
        problems = si.collect_problems(out)
        self.assertTrue(any("stock object changed" in p for p in problems), problems)
        self.assertTrue(any("ext_rows prefix changed" in p for p in problems), problems)

    def test_removed_stock_object_and_section_change_fail(self):
        b_objs = [SimpleNamespace(hash=0x11111111, cls=8, size=4, data=b"STOK")]
        bm = self.fake_meta(b_objs, [], sections=(b"a",))
        sm = self.fake_meta([], [], sections=(b"b",))
        r = si.check_resource(bm, sm, is_sounds=False)
        out = {"music": r, "sounds": {**r, "sref_rows": {"prefix_identical": True}},
               "class14_diff": {"ok": True, "reason": ""}}
        problems = si.collect_problems(out)
        self.assertTrue(any("removed stock objects" in p for p in problems))
        self.assertTrue(any("sections changed" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
