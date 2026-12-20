#!/usr/bin/env python3
"""v0.31.0 = v0.30.0 + ОДИН байт (сессия 68, задача C, кандидат №1 из A1).

Меняется только `class-8 0x852BF263 +0x0F..+0x12` (u32 duration) в `sounds_common` (eea904ba...):
169591 -> 169590 (0x77 -> 0x76 в байте +0x0F). После правки наш class-8 ПОБАЙТНО ИДЕНТИЧЕН
стоковому class-8 good_4_u 0x124EE6F9 (25/25).

Всё остальное байт в байт v0.30.0: sref-строка 177968 -> стоковый leaf 0x915CB173 -> банк good_4_u;
entry 1 = стоковый row 9437; RTT key 0x1B65; FFx16 у обоих class-12; наш банк не трогаем.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO = MOD.parents[1]
sys.path.insert(0, str(HERE))
import native_author as na  # noqa: E402

SOUNDS_ENTRY = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
MUSIC_ENTRY = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
CLASS8 = 0x852BF263
STOCK_GOOD4U = 0x124EE6F9
DURATION_BEFORE = 169591
DURATION_AFTER = 169590
SREF_ROW = 177968


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(REPO / "work/konchelga-native/staging-v0.30.0"))
    ap.add_argument("--dst", default=str(REPO / "work/konchelga-native/staging-v0.31.0"))
    ap.add_argument("--report", default=str(MOD / "evidence/build-v0310.json"))
    a = ap.parse_args()
    src, dst = Path(a.src), Path(a.dst)
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)

    sp = dst / SOUNDS_ENTRY
    raw = bytearray(sp.read_bytes())
    m = na.Meta(bytes(raw), "v0.30.0-sounds")
    o8 = m.objects[m.by_hash[CLASS8]]
    if o8.cls != 8 or o8.size != 25:
        raise na.NativeError(f"class-8 shape {o8.cls}/{o8.size}")
    b8 = m.obj_bytes(o8)
    if struct.unpack_from("<I", b8, 0x0F)[0] != DURATION_BEFORE:
        raise na.NativeError("class-8 duration != 169591 (база не v0.30.0?)")
    if struct.unpack_from("<I", b8, 0x15)[0] != SREF_ROW:
        raise na.NativeError("class-8 sref row != 177968 (база не v0.30.0?)")
    if STOCK_GOOD4U not in m.by_hash:
        raise na.NativeError("стоковый good_4_u 0x124EE6F9 отсутствует в ресурсе")
    gb = m.obj_bytes(m.objects[m.by_hash[STOCK_GOOD4U]])
    diff_before = [i for i in range(25) if b8[i] != gb[i]]
    if diff_before != [0x0F]:
        raise na.NativeError(f"ожидалось единственное отличие +0x0F до правки, есть {diff_before}")

    struct.pack_into("<I", raw, 8 + o8.off + 0x0F, DURATION_AFTER)
    changed = [i for i in range(len(raw)) if raw[i] != m.raw[i]]
    if changed != [8 + o8.off + 0x0F]:
        raise na.NativeError(f"ожидался 1 изменённый байт +0x0F, получено {changed}")

    after = na.Meta(bytes(raw), "v0.31.0-sounds")
    if after.ext != m.ext or after.index != m.index or after.tables != m.tables:
        raise na.NativeError("ext/index/tables изменились")
    _, rows_a = na.sound_ref_table(after)
    _, rows_b = na.sound_ref_table(m)
    if rows_a != rows_b:
        raise na.NativeError("таблица sref изменилась")
    b8a = after.obj_bytes(after.objects[after.by_hash[CLASS8]])
    gba = after.obj_bytes(after.objects[after.by_hash[STOCK_GOOD4U]])
    if b8a != gba:
        raise na.NativeError(f"class-8 не идентичен good_4_u: {[i for i in range(25) if b8a[i] != gba[i]]}")
    if struct.unpack_from("<I", b8a, 0x0F)[0] != DURATION_AFTER:
        raise na.NativeError("read-back duration")
    rh, rk = rows_a[struct.unpack_from("<I", b8a, 0x15)[0]]
    if (rh, rk) != (0x915CB173, 2):
        raise na.NativeError(f"read-back sref -> {rh:#x}/{rk}")
    sp.write_bytes(bytes(raw))

    mp = dst / MUSIC_ENTRY
    if mp.read_bytes() != (src / MUSIC_ENTRY).read_bytes():
        raise na.NativeError("music изменилась (не должна)")

    man_p = dst / "vicerpf-mod.json"
    man = json.loads(man_p.read_text(encoding="utf-8"))
    man["version"] = "0.31.0"
    man["description"] = (
        "POSHLAYA MOLLY v0.31.0 (session 68, run 26; A1 candidate #1): v0.30.0 + ONE byte in sounds_common: "
        "class-8 0x852BF263 +0x0F duration 169591 -> 169590. Our class-8 is now byte-identical (25/25) to stock "
        "good_4_u 0x124EE6F9; sref row 177968, leaf 0x915CB173, bank good_4_u, RTT key 0x1B65, FFx16 kept.")
    man_p.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")

    rep = {
        "schema": "build-v0310/1", "session": 68,
        "status": "v0.31.0 staging built: v0.30.0 + 1 byte (class-8 0x852BF263 duration 169591 -> 169590)",
        "sounds_sha256": sha(bytes(raw)), "sounds_bytes": len(raw),
        "music_sha256": sha(mp.read_bytes()),
        "changed_bytes": len(changed), "changed_data_offset": 8 + o8.off + 0x0F - 8,
        "class8_duration": [DURATION_BEFORE, DURATION_AFTER],
        "class8_hex": b8a.hex(), "stock_good4u_hex": gba.hex(),
        "class8_identical_good4u": b8a == gba,
        "sref_row": SREF_ROW, "dst": str(dst), "installed": False,
    }
    Path(a.report).write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
