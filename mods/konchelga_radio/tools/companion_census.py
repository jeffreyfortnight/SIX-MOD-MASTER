#!/usr/bin/env python3
"""tools/companion_census.py — какие объекты/строки существуют для каждого хеша звука (сессия 68, A2).

Для каждого class-8-хеша (нашего и стокового) проверяет:
  * объекты `joaat("<PREFIX>_<HASH>")` в music_common (schema 86) и sounds_common (schema 166):
    класс/размер/hex; для четырёх хешей сразу видно, каких «спутников» у нас нет;
  * ext-строки music_common и sref-строки sounds_common, ссылающиеся на сам хеш (любой kind);
  * сравнение base (сток) vs staging (наш слой): что добавлено нами, что есть у стока и нет у нас.

Префиксы: RTT, RTB, RTDJ, RTA, RTMCI, RTS, RTW, RTM, RTC, RTP (список ТЗ) — имя строится как
`"<PREFIX>_%08X" % hash`, хеш имени = joaat(имя) (native_author.joaat, case-insensitive ASCII).

  python tools/companion_census.py \
      --music ../../work/konchelga-native/base/config/music_common.dat86.rel \
      --sounds ../../work/konchelga-native/base/config/sounds_common.dat166.rel \
      --staging-music ../../work/konchelga-native/staging-v0.30.0/audio.rpf/core.metadata.rpf/721304c4e3b39fd6 \
      --staging-sounds ../../work/konchelga-native/staging-v0.30.0/audio.rpf/core.metadata.rpf/eea904bacae41bbe \
      --hashes 0x852BF263 0xD1449318 0x124EE6F9 0x9FDF8718 \
      --md ../evidence/SESSION68_COMPANIONS.md --json ../evidence/companions.json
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
import native_author as na  # noqa: E402

PREFIXES = ["RTT", "RTB", "RTDJ", "RTA", "RTMCI", "RTS", "RTW", "RTM", "RTC", "RTP"]


def load_names(p: Path) -> list[str]:
    txt = p.read_text(encoding="utf-8", errors="replace")
    out: list[str] = []
    try:
        d = json.loads(txt)
    except json.JSONDecodeError:
        return [ln.strip() for ln in txt.splitlines() if ln.strip()]

    def walk(o):
        if isinstance(o, str):
            out.append(o)
        elif isinstance(o, dict):
            for k, v in o.items():
                out.append(str(k))
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(d)
    return out


def sound_ref_rows(m):
    if m.schema == na.SCHEMA_MUSIC:
        return list(m.ext)
    if m.schema == na.SCHEMA_SOUNDS:
        return list(na.sound_ref_table(m)[1])
    return []


def describe_obj(m, h):
    if h not in m.by_hash:
        return None
    o = m.objects[m.by_hash[h]]
    b = m.obj_bytes(o)
    return {"cls": o.cls, "size": o.size, "off": o.off, "hex": b[:64].hex()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--music", type=Path, required=True, help="стоковый music_common (schema 86)")
    ap.add_argument("--sounds", type=Path, required=True, help="стоковый sounds_common (schema 166)")
    ap.add_argument("--staging-music", type=Path)
    ap.add_argument("--staging-sounds", type=Path)
    ap.add_argument("--hashes", nargs="+", required=True)
    ap.add_argument("--names", type=Path, help="опционально: список имён реестра (txt/json)")
    ap.add_argument("--md", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()

    bm = na.Meta.load(a.music)
    bs = na.Meta.load(a.sounds)
    sm = na.Meta.load(a.staging_music) if a.staging_music else None
    ss = na.Meta.load(a.staging_sounds) if a.staging_sounds else None
    names = [n.lower() for n in load_names(a.names)] if a.names else []

    rep: dict = {"schema": "companions/1", "session": 68,
                 "sources": {"music": str(a.music), "sounds": str(a.sounds),
                             "staging_music": str(a.staging_music) if a.staging_music else None,
                             "staging_sounds": str(a.staging_sounds) if a.staging_sounds else None},
                 "prefixes": PREFIXES, "hashes": {}}

    for hstr in a.hashes:
        hv = int(hstr, 16)
        suffix = f"{hv:08X}"
        entry: dict = {"hash": f"0x{hv:08x}", "suffix": suffix, "prefixes": {}, "direct_rows": {}}
        print(f"\n=== {hstr} (суффикс {suffix}) ===")
        for p in PREFIXES:
            name = f"{p}_{suffix}"
            ph = na.joaat(name)
            d = {"name": name, "joaat": f"0x{ph:08x}",
                 "base_music": describe_obj(bm, ph), "base_sounds": describe_obj(bs, ph),
                 "staging_music": describe_obj(sm, ph) if sm else None,
                 "staging_sounds": describe_obj(ss, ph) if ss else None,
                 "in_names": any(name.lower() in n for n in names) if names else None}
            # ext/sref rows, ссылающиеся на hash имени
            d["base_music_rows"] = [i for i, (hh, k) in enumerate(bm.ext) if hh == ph]
            d["base_sounds_rows"] = [i for i, (hh, k) in enumerate(na.sound_ref_table(bs)[1]) if hh == ph]
            if sm:
                d["staging_music_rows"] = [i for i, (hh, k) in enumerate(sm.ext) if hh == ph]
            if ss:
                d["staging_sounds_rows"] = [i for i, (hh, k) in enumerate(na.sound_ref_table(ss)[1]) if hh == ph]
            entry["prefixes"][p] = d
            present_base = bool(d["base_music"] or d["base_sounds"])
            present_stg = bool(d["staging_music"] or d["staging_sounds"])
            tag = []
            if d["base_music"]:
                tag.append(f"music cls{d['base_music']['cls']}/{d['base_music']['size']}B")
            if d["base_sounds"]:
                tag.append(f"sounds cls{d['base_sounds']['cls']}/{d['base_sounds']['size']}B")
            if sm and d["staging_music"]:
                tag.append(f"stg-music cls{d['staging_music']['cls']}/{d['staging_music']['size']}B")
            if ss and d["staging_sounds"]:
                tag.append(f"stg-sounds cls{d['staging_sounds']['cls']}/{d['staging_sounds']['size']}B")
            print(f"  {p:<6} {name} -> 0x{ph:08x}: base={'YES' if present_base else 'no ':<3} "
                  f"staging={'YES' if present_stg else 'no ':<3} rows(m/s) base={d['base_music_rows'][:3]}/{d['base_sounds_rows'][:3]} "
                  f"{'; '.join(tag)}")
        # строки, ссылающиеся на сам class-8-хеш
        dr = {
            "base_music_rows": [(i, k) for i, (hh, k) in enumerate(bm.ext) if hh == hv],
            "base_sounds_rows": [(i, k) for i, (hh, k) in enumerate(na.sound_ref_table(bs)[1]) if hh == hv],
        }
        if sm:
            dr["staging_music_rows"] = [(i, k) for i, (hh, k) in enumerate(sm.ext) if hh == hv]
        if ss:
            dr["staging_sounds_rows"] = [(i, k) for i, (hh, k) in enumerate(na.sound_ref_table(ss)[1]) if hh == hv]
        entry["direct_rows"] = dr
        print(f"  строки на сам хеш: music base {dr['base_music_rows'][:6]}; sounds base {dr['base_sounds_rows'][:6]}")
        if sm:
            print(f"    staging: music {dr['staging_music_rows'][:6]}; sounds {dr['staging_sounds_rows'][:6]}")
        rep["hashes"][hstr] = entry

    # сводка: префиксы, которые есть у стоковых эталонов (good_4_u / 2_PHONES), но отсутствуют у наших хешей
    def present(entry, key):
        return {p for p, d in entry["prefixes"].items() if d.get(key)}

    missing = []
    if sm or ss:
        stock_p = set()
        for hstr in a.hashes:
            if hstr.lower() in ("0x124ee6f9", "0x9fdf8718"):
                stock_p |= present(rep["hashes"][hstr], "base_music") | present(rep["hashes"][hstr], "base_sounds")
        our_p = set()
        for hstr in a.hashes:
            if hstr.lower() in ("0x852bf263", "0xd1449318"):
                our_p |= present(rep["hashes"][hstr], "staging_music") | present(rep["hashes"][hstr], "staging_sounds")
        for p in sorted(stock_p - our_p):
            missing.append({"prefix": p, "stock_has": True, "ours_has": False})
        rep["stock_prefixes"] = sorted(stock_p)
        rep["our_prefixes"] = sorted(our_p)
    rep["missing_in_staging"] = missing
    print("\nПРЕФИКСЫ: у стока", rep.get("stock_prefixes"), "; у нас", rep.get("our_prefixes"))
    print("ОТСУТСТВУЮТ у наших хешей (есть у стока):", [m["prefix"] for m in missing] if missing else "нет")

    # насколько RTT/RTB/RTDJ обязательны: статистика по всем стоковым музыкальным class-8 (class-15 kind-2 -> class-8 25 Б)
    ids = set()
    for o in bm.objects:
        if o.cls == 15 and o.size == 20:
            ids.add(struct.unpack_from("<I", bm.obj_bytes(o), 0x0C)[0])
    cnt = {p: 0 for p in ("RTT", "RTB", "RTDJ")}
    tot = 0
    for i in ids:
        if i >= len(bm.ext):
            continue
        h, k = bm.ext[i]
        if k != 2 or h not in bs.by_hash:
            continue
        ob = bs.objects[bs.by_hash[h]]
        if ob.cls != 8 or ob.size != 25:
            continue
        tot += 1
        for p in cnt:
            if na.joaat(f"{p}_{h:08X}") in bm.by_hash:
                cnt[p] += 1
    rep["stock_music_class8_companion_stats"] = {"total": tot, **cnt}
    print(f"стоковых музыкальных class-8 (class-15 kind-2 -> class-8 25Б): {tot}; "
          f"с RTT {cnt['RTT']}, с RTB {cnt['RTB']}, с RTDJ {cnt['RTDJ']}")

    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if a.md:
        md = ["# Цензус «спутников» звука (сессия 68, A2)", "",
              "Объекты `joaat(\"<PREFIX>_<HASH>\")` для четырёх class-8-хешей: наши `0x852BF263` (entry 0),",
              "`0xD1449318` (entry 1, rayskiye) и стоковые `0x124EE6F9` (good_4_u), `0x9FDF8718` (2_PHONES).",
              "", "| хеш | префикс | имя | joaat | сток (music/sounds) | staging v0.30.0 (music/sounds) |",
              "|---|---|---|---|---|---|"]
        for hstr in a.hashes:
            for p, d in rep["hashes"][hstr]["prefixes"].items():
                def fmt(x):
                    return f"cls{x['cls']}/{x['size']}Б" if x else "—"
                md.append(f"| {hstr} | {p} | `{d['name']}` | `{d['joaat']}` | "
                          f"{fmt(d['base_music'])} / {fmt(d['base_sounds'])} | "
                          f"{fmt(d['staging_music'])} / {fmt(d['staging_sounds'])} |")
        md += ["", "## Отсутствуют у наших хешей (есть у стоковых эталонов)", ""]
        if missing:
            md += [f"- префикс `{m['prefix']}`: у стока есть (`{m['prefix']}_124EE6F9` / `{m['prefix']}_9FDF8718`), у наших `0x852BF263`/`0xD1449318` — нет" for m in missing]
        else:
            md += ["Нет: по всем 10 префиксам наборы у стока и у нас совпадают."]
        md += ["", "## Строки, ссылающиеся на сам class-8-хеш", ""]
        for hstr in a.hashes:
            dr = rep["hashes"][hstr]["direct_rows"]
            md.append(f"- **{hstr}**: music base {dr['base_music_rows'][:8]}; sounds base {dr['base_sounds_rows'][:8]}"
                      + (f"; staging music {dr.get('staging_music_rows', [])[:8]}; staging sounds {dr.get('staging_sounds_rows', [])[:8]}" if sm or ss else ""))
        a.md.parent.mkdir(parents=True, exist_ok=True)
        a.md.write_text("\n".join(md) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
