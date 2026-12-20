#!/usr/bin/env python3
"""v0.30.0 = v0.28.0 with ONE 4-byte change (сессия 67, задача B — тест H-ID2/H-R1).

Меняется только поле `class-8 0x852BF263 +0x15..+0x18` (u32-строка таблицы sound-reference)
в `sounds_common` (eea904ba...): 198193 (наш дописанный leaf 0x3A80D69F) -> 177968
(sref-строка стокового class-8 good_4_u 0x124EE6F9, leaf 0x915CB173).

Всё остальное байт в байт v0.28.0:
  entry 1 = стоковый class-15 row 9437 (контроль), RTT key 0x1B65, leaf container 0x819ECF49 /
  wave 0x4FA36BB9 (good_4_u), сентинел FFx16 у обоих наших class-12, наш банк НЕ трогаем.

Смысл: после этой правки вся нижняя часть цепочки (class-8 -> sref -> leaf -> container/wave)
становится стоковой по номерам; нашими остаются только ext-строки class-15/class-8/class-12.
Один шаг, одна переменная.

  python tools/build_v0300.py [--src .../staging-v0.28.0] [--dst .../staging-v0.30.0]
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
CLASS8 = 0x852BF263          # наш class-8 (entry 0)
CLASS8_OTHER = 0xD1449318    # наш второй class-8 (не трогаем)
LEAF_OURS = 0x3A80D69F
STOCK_ROW = 177968           # sref-строка стокового good_4_u
STOCK_LEAF = 0x915CB173
STOCK_CONTAINER = 0x819ECF49
STOCK_WAVE = 0x4FA36BB9
OUR_ROW_BEFORE = 198193
DURATION_MS = 169591


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(REPO / "work/konchelga-native/staging-v0.28.0"))
    ap.add_argument("--dst", default=str(REPO / "work/konchelga-native/staging-v0.30.0"))
    ap.add_argument("--report", default=str(MOD / "evidence/build-v0300.json"))
    a = ap.parse_args()
    src, dst = Path(a.src), Path(a.dst)
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)

    sp = dst / SOUNDS_ENTRY
    raw = bytearray(sp.read_bytes())
    m = na.Meta(bytes(raw), "v0.28.0-sounds")
    _, rows = na.sound_ref_table(m)
    o8 = m.objects[m.by_hash[CLASS8]]
    ol = m.objects[m.by_hash[LEAF_OURS]]
    if o8.cls != 8 or o8.size != 25:
        raise na.NativeError(f"class-8 shape {o8.cls}/{o8.size}")
    b8 = m.obj_bytes(o8)
    if struct.unpack_from("<I", b8, 0x15)[0] != OUR_ROW_BEFORE:
        raise na.NativeError("class-8 +0x15 != 198193 (база не v0.28.0?)")
    if struct.unpack_from("<I", b8, 0x0F)[0] != DURATION_MS:
        raise na.NativeError("class-8 duration != 169591")
    # стоковая строка 177968 должна вести на стоковый leaf good_4_u с теми же байтами, что наш
    if rows[STOCK_ROW] != (STOCK_LEAF, 2):
        raise na.NativeError(f"sref[{STOCK_ROW}] = {rows[STOCK_ROW]}")
    sl = m.objects[m.by_hash[STOCK_LEAF]]
    slb = m.obj_bytes(sl)
    olb = m.obj_bytes(ol)
    if sl.cls != 12 or sl.size != 21 or slb != olb:
        raise na.NativeError(f"стоковый leaf {STOCK_LEAF:#x} не побайтно равен нашему {LEAF_OURS:#x}")
    if struct.unpack_from("<II", slb, 2) != (STOCK_CONTAINER, STOCK_WAVE):
        raise na.NativeError("стоковый leaf container/wave не good_4_u")
    if struct.unpack_from("<II", slb, 13) != (177187, 177188):
        raise na.NativeError("стоковый leaf rows != 177187/177188")

    # --- правка: поле 4 байта +0x15..+0x18 (198193=0x00030631 -> 177968=0x0002B730: меняются 3 байта, ст. байт 0x00 общий)
    struct.pack_into("<I", raw, 8 + o8.off + 0x15, STOCK_ROW)
    changed = [i for i in range(len(raw)) if raw[i] != m.raw[i]]
    field = list(range(8 + o8.off + 0x15, 8 + o8.off + 0x19))
    if not changed or not set(changed) <= set(field):
        raise na.NativeError(f"изменения вне поля +0x15..+0x18: {changed}")

    after = na.Meta(bytes(raw), "v0.30.0-sounds")
    if after.ext != m.ext or after.index != m.index or after.tables != m.tables:
        raise na.NativeError("ext/index/tables изменились")
    _, rows2 = na.sound_ref_table(after)
    if len(rows2) != len(rows) or rows2 != rows:
        raise na.NativeError("таблица sref изменилась (не должна: правка только в class-8)")
    b8a = after.obj_bytes(after.objects[after.by_hash[CLASS8]])
    row = struct.unpack_from("<I", b8a, 0x15)[0]
    rh, rk = rows2[row]
    lfa = after.obj_bytes(after.objects[after.by_hash[rh]])
    cont, wave = struct.unpack_from("<II", lfa, 2)
    if (row, rh, rk) != (STOCK_ROW, STOCK_LEAF, 2):
        raise na.NativeError(f"read-back: row {row} -> {rh:#x}/{rk}")
    if (cont, wave) != (STOCK_CONTAINER, STOCK_WAVE):
        raise na.NativeError(f"read-back leaf {cont:#x}/{wave:#x}")
    if struct.unpack_from("<I", b8a, 0x0F)[0] != DURATION_MS:
        raise na.NativeError("read-back duration")
    b8o = after.obj_bytes(after.objects[after.by_hash[CLASS8_OTHER]])
    if struct.unpack_from("<I", b8o, 0x15)[0] != 198194:
        raise na.NativeError("второй наш class-8 0xD1449318 изменён (не должен)")
    sp.write_bytes(bytes(raw))

    # --- music не меняется
    mp = dst / "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
    msrc = src / "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
    if mp.read_bytes() != msrc.read_bytes():
        raise na.NativeError("music изменилась (не должна)")

    man_p = dst / "vicerpf-mod.json"
    man = json.loads(man_p.read_text(encoding="utf-8"))
    man["version"] = "0.30.0"
    man["description"] = (
        "POSHLAYA MOLLY v0.30.0 (session 67, run 25; H-ID2/H-R1 test): v0.28.0 with ONE 4-byte change in "
        "sounds_common: class-8 0x852BF263 +0x15..+0x18 = 177968 (stock good_4_u sref row -> stock leaf "
        "0x915CB173 -> container 0x819ECF49 / wave 0x4FA36BB9). Everything else byte-identical to v0.28.0: "
        "entry1 = stock row 9437 (control), RTT key 0x1B65, class-12 FFx16 sentinel, our bank untouched.")
    man_p.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")

    rep = {
        "schema": "build-v0300/1", "session": 67,
        "status": "v0.30.0 staging built: v0.28.0 + 4 bytes (class-8 0x852BF263 sref row 198193 -> 177968)",
        "sounds_sha256": sha(bytes(raw)), "sounds_bytes": len(raw),
        "music_sha256": sha(mp.read_bytes()),
        "changed_bytes": len(changed), "changed_offsets_in_data": [8 + o8.off + 0x15 - 8],
        "class8_sref_row": [OUR_ROW_BEFORE, STOCK_ROW],
        "sref_target": {"row": row, "leaf": f"0x{rh:08x}", "kind": rk,
                        "leaf_container": f"0x{cont:08x}", "leaf_wave": f"0x{wave:08x}",
                        "leaf_hex": lfa.hex()},
        "class8_duration_ms": DURATION_MS,
        "sref_table_count": len(rows2),
        "other_class8_0xd1449318_row": 198194,
        "dst": str(dst), "installed": False,
    }
    Path(a.report).write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
