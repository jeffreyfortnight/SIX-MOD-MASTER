#!/usr/bin/env python3
"""tools/sref_range_check.py — принадлежат ли наши sref-строки стоковому блоку (сессия 67, A1).

Что делает
----------
1. Собирает значения `class-8 +0x15..+0x18` (u32-строка таблицы sound-reference) по ВСЕМ
   стоковым class-8 (25 Б) ресурса `sounds_common` (schema 166) — либо берёт готовый список
   чисел из JSON/текста (`--rows`).
2. Строит непрерывные блоки строк, печатает min/max/число уникальных, размер sref-таблицы.
3. Проверяет наши строки (`--ours`, `--ours2 auto`): внутри ли они стокового блока,
   внутри ли таблицы, на сколько выходят за стоковый максимум.
4. `--staging <ресурс>` дополнительно: находит в установленном слое class-8, чья строка
   >= стокового размера таблицы (это и есть наши добавленные строки), и печатает их цель.

Только чтение файлов; игру не запускает. Формат JSON-выхода — `sref-range-check/1`.

Примеры
-------
  python tools/sref_range_check.py \
      --sounds ../../../work/konchelga-native/base/config/sounds_common.dat166.rel \
      --staging ../../../work/konchelga-native/staging-v0.28.0/audio.rpf/core.metadata.rpf/eea904bacae41bbe \
      --ours 198193 --ours2 auto --json ../evidence/sref-range-check.json

  python tools/sref_range_check.py --rows stock_sref_rows.json --ours 198193
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


def load_rows_file(p: Path) -> list[int]:
    """Стоковые строки из JSON (список/словарь) или текста (одно число в строке)."""
    txt = p.read_text(encoding="utf-8")
    try:
        d = json.loads(txt)
    except json.JSONDecodeError:
        return [int(x, 0) for x in txt.split() if x.strip()]
    out: list[int] = []

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, (int, str)) and ("sref" in str(k).lower() or "0x15" in str(k).lower()):
                    try:
                        out.append(int(v, 0) if isinstance(v, str) else int(v))
                    except (ValueError, TypeError):
                        pass
                else:
                    walk(v)
        elif isinstance(o, list):
            for v in o:
                if isinstance(v, int):
                    out.append(v)
                elif isinstance(v, str):
                    try:
                        out.append(int(v, 0))
                    except ValueError:
                        pass
                else:
                    walk(v)

    walk(d)
    return out


def blocks(vals) -> list[list[int]]:
    s = sorted(set(vals))
    out: list[list[int]] = []
    for v in s:
        if out and v == out[-1][1] + 1:
            out[-1][1] = v
        else:
            out.append([v, v])
    return out


def scan_resource(path: Path) -> dict:
    """Стоковые/наши class-8 (25 Б) и таблица sref из ресурса schema 166."""
    import native_author as na

    m = na.Meta.load(path)
    if m.schema != na.SCHEMA_SOUNDS:
        raise SystemExit(f"{path}: schema {m.schema}, ожидалась {na.SCHEMA_SOUNDS} (sounds_common)")
    ref_at, rows = na.sound_ref_table(m)
    class8 = []
    for o in m.objects:
        if o.cls == 8 and o.size == 25:
            b = m.obj_bytes(o)
            class8.append(
                {
                    "hash": f"0x{o.hash:08x}",
                    "duration_ms": struct.unpack_from("<I", b, 0x0F)[0],
                    "sref_row": struct.unpack_from("<I", b, 0x15)[0],
                    "form": b[:0x15].hex(),
                }
            )
    return {"path": str(path), "objects": len(m.objects), "sref_table_count": len(rows),
            "sref_table_offset": ref_at, "class8_25b": class8}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--sounds", type=Path, help="стоковый sounds_common (schema 166)")
    src.add_argument("--rows", type=Path, help="JSON/текст со стоковыми значениями class-8 +0x15")
    ap.add_argument("--staging", type=Path, help="установленный/собранный sounds_common (наш слой)")
    ap.add_argument("--ours", type=lambda s: int(s, 0), action="append", default=[],
                    help="наша sref-строка (можно несколько раз)")
    ap.add_argument("--ours2", choices=["auto"], help="auto: взять наши строки из --staging")
    ap.add_argument("--json", type=Path, help="куда записать JSON-отчёт")
    a = ap.parse_args()

    rep: dict = {"schema": "sref-range-check/1", "session": 67}
    staging_info = None
    if a.sounds:
        st = scan_resource(a.sounds)
        rows = [c["sref_row"] for c in st["class8_25b"]]
        table_count = st["sref_table_count"]
        rep["sounds"] = st["path"]
        rep["objects"] = st["objects"]
        rep["sref_table_count"] = table_count
    else:
        rows = load_rows_file(a.rows)
        table_count = None
        rep["rows_file"] = str(a.rows)

    if not rows:
        print("не удалось извлечь стоковые строки — передать текстовый список (--rows)")
        return 2
    bs = blocks(rows)
    rep["stock"] = {
        "values": len(rows),
        "unique": len(set(rows)),
        "min": min(rows),
        "max": max(rows),
        "blocks": [{"lo": lo, "hi": hi, "len": hi - lo + 1} for lo, hi in bs],
    }
    print(f"стоковых значений: {len(rows)}, уникальных: {len(set(rows))}, "
          f"min={min(rows)} max={max(rows)}, непрерывных блоков: {len(bs)}")
    if table_count is not None:
        print(f"размер sref-таблицы (сток): {table_count} строк (индексы 0..{table_count - 1})")
    for lo, hi in bs[:20]:
        print(f"  блок {lo}..{hi}  ({hi - lo + 1} строк)")
    if len(bs) > 20:
        print(f"  ... ещё {len(bs) - 20} блоков (все — в JSON)")

    # --- наши строки из staging
    ours_auto: list[dict] = []
    if a.staging:
        staging_info = scan_resource(a.staging)
        sc = staging_info["sref_table_count"]
        stock_set = set(rows)
        for c in staging_info["class8_25b"]:
            r = c["sref_row"]
            if r >= (table_count if table_count is not None else max(rows) + 1) or r not in stock_set:
                ours_auto.append(c)
        rep["staging"] = {
            "path": staging_info["path"],
            "objects": staging_info["objects"],
            "sref_table_count": sc,
            "ours_class8": ours_auto,
        }
        print(f"\nstaging: {staging_info['path']}")
        print(f"  объектов: {staging_info['objects']}, sref-таблица: {sc} строк")
        for c in ours_auto:
            print(f"  наш class-8 {c['hash']} dur={c['duration_ms']} sref_row={c['sref_row']} form={c['form']}")

    ours: list[int] = list(a.ours)
    if a.ours2 == "auto":
        if not a.staging:
            raise SystemExit("--ours2 auto требует --staging")
        for c in ours_auto:
            if c["sref_row"] not in ours:
                ours.append(c["sref_row"])

    stock_max = max(rows)
    stock_min = min(rows)
    verdicts = []
    print()
    for v in ours:
        inside_block = any(lo <= v <= hi for lo, hi in bs)
        inside_table = (v < table_count) if table_count is not None else None
        d = {
            "row": v,
            "inside_stock_block": inside_block,
            "inside_stock_table": inside_table,
            "beyond_stock_max": v - stock_max,
            "verdict": ("ВНУТРИ стокового блока" if inside_block else "ВНЕ стокового блока"),
        }
        if staging_info is not None:
            d["inside_staging_table"] = v < staging_info["sref_table_count"]
            d["staging_table_count"] = staging_info["sref_table_count"]
        verdicts.append(d)
        tail = ""
        if not inside_block:
            tail = f"; за стоковым максимумом {stock_max} на {v - stock_max}"
            if table_count is not None:
                tail += f"; {'ВНУТРИ' if v < table_count else 'ВНЕ'} стоковой таблицы (0..{table_count - 1})"
        print(f"НАША строка {v}: {d['verdict']}{tail}")
    rep["ours"] = verdicts
    rep["note"] = ("Блок 177186..180166 — диапазон, ИСПОЛЬЗУЕМЫЙ стоковыми class-8, а не доказанный "
                   "размер таблицы. Стоковая таблица sref — 198193 строки (0..198192). Наши строки "
                   "198193/198194 дописаны ПОСЛЕ стока (автор увеличивает счётчик таблицы до 198195), "
                   "т.е. вне стокового блока и вне стоковой таблицы.")

    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\nJSON: {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
