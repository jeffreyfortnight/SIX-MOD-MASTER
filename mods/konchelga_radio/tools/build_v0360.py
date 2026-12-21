#!/usr/bin/env python3
"""Build the v0.36.0 experiment on top of the v0.35.0 staging (session 82, run 35).

Single variable: the pre-index table 1 count of sounds_common (schema 166).

Run 34 (probe v0.25.0 memory scan) found the runtime container table: a dense u32 array
`keys[4990]` (id -> container key) plus a (key, id) hash map.  The array holds exactly the
first 4990 distinct keys of the sounds_common relocation list (tail+4) in first-appearance
order; our key 0x4309e344 is the 4991st distinct key and is absent (keys[4990] = 0), which
is why leaf.bank relocation writes 0xffffffff.  4990 is also the count field of the
resource's pre-index table 1 (`[u32 len][u32 count][payload 250744 B]`), which the authoring
tool copies from the stock file unchanged.

v0.36.0 changes only that u32: 4990 -> 4991.  Nothing else in any file changes.  If the
loader bounds its container enumeration by the count, our key enters the table as id
4990 = 0x137e; if the encrypted-looking payload is the real lookup, leaf.bank stays
0xffffffff and scan_sig_tail shows what sits at keys[4990].

WARNING (session 83): v0.36.0 CRASHES THE GAME AT STARTUP (6/6, 0xC0000005 in joaat):
the loader (0x1b4b3d0) loops `count` times over the decoded block
[count][offsets][strings] of pre-index table 1 and hashes each container NAME with joaat;
entry #4990 reads "core" as an offset.  Do not install v0.36.0.  See
evidence/run35/CRASH.md and D45 in docs/KONCHELGA_ROADMAP.md.

Usage:
  python build_v0360.py [--src work/session76/staging-v0.35.0]
                        [--dst work/session82/staging-v0.36.0]
                        [--report evidence/build-v0360.json]
"""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, struct, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO = MOD.parents[1]
sys.path.insert(0, str(HERE))
import native_author as na

WORK = REPO / "work"
SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
BANKSIZES = "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"
MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
MAN = "vicerpf-mod.json"
SRC_VERSION = "0.35.0"
SRC_SOUNDS_SHA = "19feab6cba7fd643a72b76183f197dc49f1e30d92b6917ba9600c3a4677eaa7e"
EXPECT_LEN0, EXPECT_COUNT0 = 7772, 592
EXPECT_LEN1, EXPECT_COUNT1 = 250748, 4990
EXPECT_INDEX_AT = 9838771


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def table1(raw: bytes) -> dict:
    """Locate the pre-index tables and return the table-1 count field and layout."""
    schema, dlen = struct.unpack_from("<II", raw, 0)
    if schema != na.SCHEMA_SOUNDS or na.u32(raw, 8) != na.MAGIC:
        raise na.NativeError(f"not a schema-166 audMetadata (schema={schema})")
    q = 8 + dlen
    len0, count0 = struct.unpack_from("<II", raw, q)
    q2 = q + 4 + len0
    len1, count1 = struct.unpack_from("<II", raw, q2)
    index_at = q2 + 4 + len1
    if (len0, count0) != (EXPECT_LEN0, EXPECT_COUNT0):
        raise na.NativeError(f"table0 shape {len0}/{count0} differs from v0.35.0")
    if (len1, count1) != (EXPECT_LEN1, EXPECT_COUNT1):
        raise na.NativeError(f"table1 shape {len1}/{count1} differs from v0.35.0")
    if index_at != EXPECT_INDEX_AT:
        raise na.NativeError(f"object index at {index_at}, expected {EXPECT_INDEX_AT}")
    return dict(table0_at=q, table1_at=q2, count_off=q2 + 4, length_off=q2, count=count1,
                length=len1, index_at=index_at)


def bump(raw: bytes, delta: int = 1) -> bytes:
    """Return raw with only the pre-index table-1 count field increased by delta."""
    t = table1(raw)
    before = na.Meta(raw, "before")
    out = bytearray(raw)
    new_count = t["count"] + delta
    struct.pack_into("<I", out, t["count_off"], new_count)
    out = bytes(out)
    after = na.Meta(out, "after")
    # ---- fail-closed read-back ------------------------------------------------
    if len(out) != len(raw):
        raise na.NativeError("read-back: file size changed")
    diff = [i for i in range(len(raw)) if raw[i] != out[i]]
    if not diff or any(not (t["count_off"] <= i < t["count_off"] + 4) for i in diff):
        raise na.NativeError(f"read-back: unexpected byte diff {diff[:8]}")
    if after.index != before.index or after.ext != before.ext or after.tables[0] != before.tables[0]:
        raise na.NativeError("read-back: index/ext/table0 changed")
    if after.tables[1][:4] != before.tables[1][:4] or after.tables[1][8:] != before.tables[1][8:]:
        raise na.NativeError("read-back: table1 changed outside the count field")
    if struct.unpack_from("<I", out, t["count_off"])[0] != new_count:
        raise na.NativeError("read-back: count not written")
    if [o.hash for o in after.objects] != [o.hash for o in before.objects]:
        raise na.NativeError("read-back: object list changed")
    return out


def tree(root: Path) -> dict:
    if not root.is_dir():
        raise na.NativeError("missing directory: " + str(root))
    files = {}
    for d, dirs, names in os.walk(root, onerror=lambda e: (_ for _ in ()).throw(e)):
        for n in dirs + names:
            p = Path(d) / n
            if p.is_symlink():
                raise na.NativeError("link/reparse point: " + str(p))
        for n in names:
            p = Path(d) / n
            if not p.is_file():
                raise na.NativeError("not a regular file: " + str(p))
            files[p.relative_to(root).as_posix()] = sha(p.read_bytes())
    return files


def plan(src: Path) -> tuple[bytes, dict]:
    raw = (src / SOUNDS).read_bytes()
    if sha(raw) != SRC_SOUNDS_SHA:
        raise na.NativeError("sounds_common is not the v0.35.0 file")
    manifest = json.loads((src / MAN).read_text(encoding="utf-8-sig"))
    if manifest.get("version") != SRC_VERSION:
        raise na.NativeError(f"manifest version {manifest.get('version')} is not {SRC_VERSION}")
    t = table1(raw)
    out = bump(raw)
    info = dict(count_before=t["count"], count_after=t["count"] + 1, count_offset=t["count_off"],
                table1_offset=t["table1_at"], table1_length=t["length"], index_at=t["index_at"],
                sounds_sha256_before=sha(raw), sounds_sha256_after=sha(out))
    return out, info


def build(src: Path, dst: Path) -> dict:
    src, dst = src.resolve(), dst.resolve()
    if dst.exists():
        raise na.NativeError(f"output already exists: {dst}")
    if WORK not in dst.parents:
        raise na.NativeError("output must be under work/")
    out, info = plan(src)
    before = tree(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        stage = Path(tmp) / "copy"
        shutil.copytree(src, stage)
        (stage / SOUNDS).write_bytes(out)
        manifest = json.loads((stage / MAN).read_text(encoding="utf-8-sig"))
        manifest["version"] = "0.36.0"
        manifest["description"] = (
            "POSHLAYA MOLLY / session 82 / run 35: single-variable experiment - sounds_common "
            "pre-index table 1 count 4990 -> 4991 (container table capacity). Everything else "
            "byte-identical to v0.35.0. Not a release.")
        (stage / MAN).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        after = tree(stage)
        changed = sorted(k for k in after if before.get(k) != after[k])
        if changed != sorted([SOUNDS, MAN]):
            raise na.NativeError(f"read-back: unexpected changed set {changed}")
        if any(k not in after for k in before):
            raise na.NativeError("read-back: a source file is missing")
        stage.rename(dst)
    info.update(status="STAGED_ONLY", src=str(src), dst=str(dst), changed=changed,
                files=len(after), readback="PASS")
    return info


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=WORK / "session76/staging-v0.35.0")
    ap.add_argument("--dst", type=Path, default=WORK / "session82/staging-v0.36.0")
    ap.add_argument("--report", type=Path, default=MOD / "evidence/build-v0360.json")
    a = ap.parse_args()
    info = build(a.src, a.dst)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: info[k] for k in ("status", "readback", "count_before", "count_after",
                                           "count_offset", "sounds_sha256_after")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
