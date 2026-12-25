#!/usr/bin/env python3
"""Build v0.44.0: add the 3 missing sounds_common ext_rel entries for rayskiye.

Root cause proven by Run 57 (session 111, layer v0.43.0) logs + RE + stock census:

- ``sounds_common`` (schema 166, ``eea904bacae41bbe``) holds four appended objects past stock
  ``data_len = 0x922e6f``:
    * budu     class-8   0x852BF263 at data +0x922E6F (25 B, +0x15 sref row 198193)
    * budu     leaf      0x3A80D69F at data +0x922E88 (21 B, +13 row 177187, +17 row 177188)
    * rayskiye class-8   0xD1449318 at data +0x922E9D (25 B, +0x15 sref row 198194)
    * rayskiye leaf      0x70AF47E1 at data +0x922EB6 (21 B, +13 row 177187, +17 row 177188)
- At load time the engine's relocation pass patches u32 fields listed in the tail's external
  relocation array (``ext_rel``, u32 file offsets = ``8 + data_off + field_off``) from ``sref``
  row indices into runtime store handles.  Without an ``ext_rel`` entry the field keeps its
  raw ``sref`` row index at runtime.
- ``class-8`` runtime Init ``0x43D3210`` -> ``0x43D3670`` reads ``u32[class8 + 0x15]`` and passes
  it to ``0x528E070`` -> ``0x4DD3330(id)`` (handle lookup: store = (id>>20)&0xf, dense idx =
  id&0x7ffff).  Because rayskiye's ``+0x15`` (file offset ``0x922EBA``) is NOT in ``ext_rel``,
  runtime ``id`` stays raw ``198194`` (store 0, group 0, idx 198194), while Run 57 ``store0``
  group 0 count is ``112077`` -> ``0x4E662D0`` fails -> ``rec.b = -1`` ->
  ``0x4DD3390(store1, -1)`` NULL -> child creation fails -> ``0x43D3210`` fails ->
  provider creation ``0x149E6E0`` returns NULL -> ``0x245BA80`` returns 2 -> kill(reason=2)
  (363 kills on next-deck 0x293117570 in Run 57; provider never appeared on parent deck).
  Its leaf's ``+13``/``+17`` rows (``177187``/``177188``) are likewise un-relocated.
- Budu's three relocations WERE added (file offsets ``0x922E8C``, ``0x922E9D``, ``0x922EA1``;
  stock ``n_rel`` 363162 -> current 363165).  Stock census: all 2835 other 25 B ``0x080B``
  class-8 objects carry reloc at ``+21`` and all 2755 other ``00 00 02`` 21 B leaves carry
  relocs at ``+13`` and ``+17``; rayskiye's pair is the ONLY missing pair.

Fix (ONE variable, data-only, native engine relocation pass, stock untouched):
append the 3 missing u32 file offsets ``0x922EBA``, ``0x922ECB``, ``0x922ECF`` to
``sounds_common`` ``ext_rel`` (sorted; count 363165 -> 363168; +12 bytes at end of tail).
Header, data, tables (incl. patched table1 index 4991), index and sref rows stay byte-identical.

Usage:
  python build_v0440.py --src <local-staging-v0.43.0>
                        [--dst work/build/staging-v0.44.0]
                        [--report work/build/build-v0.44.0-report.json]
Note: historical builder and shared helper module (imported by editor_build.py).
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO = MOD.parents[1]
WORK = REPO / "work"
sys.path.insert(0, str(HERE))
import build_v0410 as b41  # noqa: E402
import native_author as na  # noqa: E402

SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
MAN = "vicerpf-mod.json"
SRC_VERSION = "0.43.0"
DST_VERSION = "0.44.0"
SRC_SOUNDS_SHA = "cb65464b8c466db63c0f0ff08d6f702f05567ba16338d34e8bd016bbfe0a0c93"
STOCK_SOUNDS_DATA_LEN = 0x922E6F
STOCK_SREF_COUNT = 198193
STOCK_N_REL = 363162

BUDU_C8 = 0x852BF263
BUDU_LEAF = 0x3A80D69F
RAY_C8 = 0xD1449318
RAY_LEAF = 0x70AF47E1

CLASS8_SREF_DATA_OFF = 21          # 0x15 from object start
LEAF_CONT_DATA_OFF = 13
LEAF_WAVE_DATA_OFF = 17


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def ext_rel_span(m: na.Meta) -> tuple[int, int, list[int]]:
    """Return (after_rows_offset_in_tail, n_rel, ext_rel_entries) for schema-166 tail.

    Layout verified byte-exact (rest == 0 after ext_rel entries):
      tail[:ref_at] = sections 0..2 (u32 count + u32 entries each)
      sref table    = u32 count + count * (u32 hash, u32 kind) at tail[ref_at:]
      ext_rel       = u32 n_rel + n_rel * u32 file offset (sorted) to end of tail
    """
    if m.schema != na.SCHEMA_SOUNDS:
        raise na.NativeError(f"{m.name}: expected schema 166 sounds_common, got {m.schema}")
    ref_at, rows = na.sound_ref_table(m)
    after_rows = ref_at + 4 + 8 * len(rows)
    tail = m.tail
    if after_rows + 4 > len(tail):
        raise na.NativeError(f"{m.name}: tail too short after sref rows")
    n_rel = na.u32(tail, after_rows)
    end = after_rows + 4 + 4 * n_rel
    if end != len(tail):
        raise na.NativeError(f"{m.name}: ext_rel does not end at tail end (end={end}, tail={len(tail)})")
    rel = list(struct.unpack_from(f"<{n_rel}I", tail, after_rows + 4))
    if rel != sorted(rel):
        raise na.NativeError(f"{m.name}: ext_rel is not sorted ascending")
    return after_rows, n_rel, rel


def expected_rel_offsets(m: na.Meta, obj_hash: int, data_offsets: tuple[int, ...]) -> list[int]:
    o = m.objects[m.by_hash[obj_hash]]
    return sorted(8 + o.off + d for d in data_offsets)


def missing_pair_relocs(m: na.Meta) -> dict[str, list[int]]:
    """Count census of missing stock-shaped relocations across all class-8 / leaf objects."""
    rel_set = set(ext_rel_span(m)[2])
    c8_total = 0
    c8_missing: list[str] = []
    for o in m.objects:
        if o.cls == 8 and o.size == 25 and m.obj_bytes(o)[:2] == b"\x08\x0b":
            c8_total += 1
            if (8 + o.off + CLASS8_SREF_DATA_OFF) not in rel_set:
                c8_missing.append(f"0x{o.hash:08x}")
    leaf_total = 0
    leaf_missing: list[str] = []
    for o in m.objects:
        if o.cls == 12 and o.size == 21 and m.obj_bytes(o)[10:13] == b"\x00\x00\x02":
            leaf_total += 1
            if any((8 + o.off + d) not in rel_set for d in (LEAF_CONT_DATA_OFF, LEAF_WAVE_DATA_OFF)):
                leaf_missing.append(f"0x{o.hash:08x}")
    return {
        "class8_25_080b_total": c8_total,
        "class8_missing_sref_reloc": c8_missing,
        "leaf_21_000002_total": leaf_total,
        "leaf_missing_def_relocs": leaf_missing,
    }


def patch_sounds(raw: bytes) -> tuple[bytes, dict]:
    m = na.Meta(raw, "v0.43.0-sounds")
    if len(m.data) != 0x922ECB:
        raise na.NativeError(f"unexpected sounds data_len {len(m.data):#x}")
    after_rows, n_rel, rel = ext_rel_span(m)
    if n_rel != STOCK_N_REL + 3:
        raise na.NativeError(f"expected source ext_rel count {STOCK_N_REL + 3}, got {n_rel}")

    # Verify object identities and sref row wiring before touching anything.
    _, srows = na.sound_ref_table(m)
    b8_b = m.obj_bytes(m.objects[m.by_hash[BUDU_C8]])
    b8_r = m.obj_bytes(m.objects[m.by_hash[RAY_C8]])
    lf_b = m.obj_bytes(m.objects[m.by_hash[BUDU_LEAF]])
    lf_r = m.obj_bytes(m.objects[m.by_hash[RAY_LEAF]])
    row_b = struct.unpack_from("<I", b8_b, CLASS8_SREF_DATA_OFF)[0]
    row_r = struct.unpack_from("<I", b8_r, CLASS8_SREF_DATA_OFF)[0]
    if (row_b, row_r) != (198193, 198194):
        raise na.NativeError(f"unexpected class-8 sref rows {(row_b, row_r)}")
    if row_r >= len(srows) or srows[row_r] != (RAY_LEAF, 2):
        raise na.NativeError(f"sref row {row_r} is {srows[row_r] if row_r < len(srows) else None}, expected {(RAY_LEAF, 2)}")
    b_cont, b_wave = struct.unpack_from("<II", lf_b, LEAF_CONT_DATA_OFF)
    r_cont, r_wave = struct.unpack_from("<II", lf_r, LEAF_CONT_DATA_OFF)
    if (r_cont, r_wave) != (b_cont, b_wave):
        raise na.NativeError("rayskiye leaf definition rows differ from budu leaf definition rows")
    if srows[r_cont][0] == 0 or srows[r_wave][0] == 0:
        raise na.NativeError("leaf definition sref rows out of range")

    budu_rel = expected_rel_offsets(m, BUDU_C8, (CLASS8_SREF_DATA_OFF,)) + \
        expected_rel_offsets(m, BUDU_LEAF, (LEAF_CONT_DATA_OFF, LEAF_WAVE_DATA_OFF))
    ray_rel = sorted(
        expected_rel_offsets(m, RAY_C8, (CLASS8_SREF_DATA_OFF,))
        + expected_rel_offsets(m, RAY_LEAF, (LEAF_CONT_DATA_OFF, LEAF_WAVE_DATA_OFF))
    )
    rel_set = set(rel)
    missing_budu = [x for x in budu_rel if x not in rel_set]
    already_ray = [x for x in ray_rel if x in rel_set]
    if missing_budu:
        raise na.NativeError(f"budu relocs unexpectedly missing in source: {[hex(x) for x in missing_budu]}")
    if already_ray:
        raise na.NativeError(f"rayskiye relocs already present (refusing duplicate): {[hex(x) for x in already_ray]}")
    if ray_rel != [0x922EBA, 0x922ECB, 0x922ECF]:
        raise na.NativeError(f"rayskiye computed rel offsets {list(map(hex, ray_rel))} != expected constants")

    before_census = missing_pair_relocs(m)
    new_rel = sorted(rel + ray_rel)
    if Counter(new_rel) != Counter(rel) + Counter(ray_rel):
        raise na.NativeError("ext_rel multiset accounting mismatch")

    new_tail = bytearray(m.tail[:after_rows])
    new_tail.extend(struct.pack("<I", len(new_rel)))
    new_tail.extend(struct.pack(f"<{len(new_rel)}I", *new_rel))
    # Everything before after_rows (sections 0..2 + sref rows) must be byte-identical.
    if bytes(new_tail[:after_rows]) != m.tail[:after_rows]:
        raise na.NativeError("tail before ext_rel changed")

    out = raw[:m.index_end] + bytes(new_tail)
    if len(out) - len(raw) != 12:
        raise na.NativeError(f"file size delta {len(out) - len(raw)} != 12")

    after = na.Meta(out, "v0.44.0-sounds")
    _, after_n_rel, after_rel = ext_rel_span(after)
    if after_n_rel != n_rel + 3 or after_rel != new_rel:
        raise na.NativeError("read-back ext_rel mismatch")
    if (after.data != m.data or after.index != m.index or after.tables != m.tables):
        raise na.NativeError("data / index / tables changed (must be byte-identical)")
    if after.tail[:after_rows] != m.tail[:after_rows]:
        raise na.NativeError("sections 0..2 or sref rows changed")

    after_census = missing_pair_relocs(after)
    if after_census["class8_missing_sref_reloc"] or after_census["leaf_missing_def_relocs"]:
        raise na.NativeError(f"census still has missing relocs after patch: {after_census}")

    info = dict(
        sha256_before=sha(raw), sha256_after=sha(out),
        size_before=len(raw), size_after=len(out), size_delta=len(out) - len(raw),
        data_len=len(m.data), index_count=len(m.index), sref_count=len(srows),
        ext_rel_count_before=n_rel, ext_rel_count_after=after_n_rel,
        budu_rel_file_offsets=[hex(x) for x in sorted(budu_rel)],
        rayskiye_rel_file_offsets_added=[hex(x) for x in ray_rel],
        rayskiye_class8_sref_row=row_r,
        leaf_def_rows=dict(container_row=r_cont, wave_row=r_wave),
        census_before=before_census, census_after=after_census,
        data_index_tables_unchanged=True, sref_and_sections_unchanged=True,
    )
    return out, info


def build(src: Path, dst: Path) -> dict:
    src, dst = src.resolve(), dst.resolve()
    if dst.exists():
        raise na.NativeError(f"output already exists: {dst}")
    if WORK not in dst.parents:
        raise na.NativeError("output must be under work/")
    raw_sounds = (src / SOUNDS).read_bytes()
    if sha(raw_sounds) != SRC_SOUNDS_SHA:
        raise na.NativeError("source sounds_common is not the verified v0.43.0 file")
    manifest = json.loads((src / MAN).read_text(encoding="utf-8-sig"))
    if manifest.get("version") != SRC_VERSION:
        raise na.NativeError(f"manifest version {manifest.get('version')} != {SRC_VERSION}")
    before_tree = b41.tree(src)
    if sorted(manifest["files"]) != sorted(k for k in before_tree if k != MAN):
        raise na.NativeError("source manifest files list does not match source staging tree")

    new_sounds, s_info = patch_sounds(raw_sounds)

    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        stage = Path(tmp) / "copy"
        shutil.copytree(src, stage)
        (stage / SOUNDS).write_bytes(new_sounds)
        manifest["version"] = DST_VERSION
        manifest["description"] = (
            "POSHLAYA MOLLY / session 112 / run 58: v0.43.0 + ONE data-only fix: sounds_common "
            "(eea904bacae41bbe) ext_rel gets the 3 missing file offsets for rayskiye's pair "
            "(class-8 0xD1449318 +0x15 at file 0x922EBA -> sref row 198194, leaf 0x70AF47E1 "
            "+13/+17 at file 0x922ECB/0x922ECF -> rows 177187/177188). ext_rel count 363165 -> "
            "363168 (+12 B); data, index, tables (incl. table1[4991]), sref rows byte-identical. "
            "Without them rayskiye class-8 +0x15 stayed raw 198194 at runtime (store 0 group 0 "
            "cnt=112077 out of range) so 0x4DD3330 failed, provider creation returned NULL and "
            "0x245BA80 returned 2 (363 kill reason=2 on next-deck in run 57). Stock untouched; "
            "v0.43.0 program (cls30/cls31), AWC placement and -10.3 LUFS loudness unchanged."
        )
        manifest["files"] = sorted(k for k in b41.tree(stage) if k != MAN)
        (stage / MAN).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        after_tree = b41.tree(stage)
        common = set(before_tree) & set(after_tree)
        changed = sorted(k for k in common if before_tree[k] != after_tree[k])
        added = sorted(set(after_tree) - set(before_tree))
        removed = sorted(set(before_tree) - set(after_tree))
        if changed != sorted([SOUNDS, MAN]) or added != [] or removed != []:
            raise na.NativeError(f"unexpected tree diff: changed={changed} added={added} removed={removed}")
        if after_tree[SOUNDS] != sha(new_sounds):
            raise na.NativeError("staged sounds sha mismatch after write")
        stage.rename(dst)

    return dict(
        status="STAGED_ONLY", src=str(src), dst=str(dst), version=DST_VERSION,
        changed=changed, added=added, removed=removed, files=len(after_tree),
        manifest_files_count=len(manifest["files"]),
        readback="PASS", tree_readback="PASS",
        sounds=s_info,
        one_variable_notes=[
            "sounds_common ext_rel only: +3 u32 file offsets (0x922EBA, 0x922ECB, 0x922ECF) for "
            "rayskiye class-8 +0x15 and leaf +13/+17; count 363165 -> 363168; all other files "
            "byte-identical to v0.43.0 (AWC, music_common, BankSizes, table1, hooks, probe).",
        ],
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, required=True, help="source staging directory (local-only)")
    ap.add_argument("--dst", type=Path, default=WORK / "build" / "staging-v0.44.0")
    ap.add_argument("--report", type=Path, default=WORK / "build" / "build-v0.44.0-report.json")
    a = ap.parse_args()
    info = build(a.src, a.dst)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"STAGED {info['dst']} v{info['version']}")
    print(f"  changed: {info['changed']}")
    print(f"  added:   {info['added']}")
    print(f"  removed: {info['removed']}")
    print(f"report: {a.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
