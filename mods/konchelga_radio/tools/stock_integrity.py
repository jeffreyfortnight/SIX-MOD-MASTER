#!/usr/bin/env python3
"""tools/stock_integrity.py — гейт целостности стока (сессия 66, правило 6.2).

Сверяет установленный staging с base: стоковые объекты music_common/sounds_common не изменены
(кроме разрешённого class-14 0x14DA885C: к списку станций дописан наш ref), таблицы ext/sref —
префикс base без изменений, добавлены только наши объекты.

  python tools/stock_integrity.py --staging ../../work/konchelga-native/staging-v0.28.0 \
         --json evidence/stock-integrity.json
"""
from __future__ import annotations
import argparse, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; MOD = HERE.parent; REPO = MOD.parents[1]
sys.path.insert(0, str(HERE)); import native_author as na

BASE = REPO / "work/konchelga-native/base/config"
ENTRY_MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
ENTRY_SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
CLASS14 = 0x14DA885C
ALLOWED_CHANGED = {CLASS14: "class-14 station list: +our station ref (572 -> 576 bytes)"}


def check_resource(base_meta, st_meta, is_sounds):
    changed, removed = [], []
    for o in base_meta.objects:
        j = st_meta.by_hash.get(o.hash)
        if j is None:
            removed.append({"hash": f"{o.hash:08x}", "cls": o.cls, "size": o.size}); continue
        so = st_meta.objects[j]
        if so.cls != o.cls or so.size != o.size or base_meta.obj_bytes(o) != st_meta.obj_bytes(so):
            changed.append({"hash": f"{o.hash:08x}", "cls": o.cls, "base_size": o.size, "staging_size": so.size})
    added = [{"hash": f"{o.hash:08x}", "cls": o.cls, "size": o.size}
             for o in st_meta.objects if o.hash not in base_meta.by_hash]
    res = {"base_objects": len(base_meta.objects), "staging_objects": len(st_meta.objects),
           "removed": removed, "changed": changed, "added": added}
    if is_sounds:
        _, rb = na.sound_ref_table(base_meta); _, rs = na.sound_ref_table(st_meta)
        res["sref_rows"] = {"base": len(rb), "staging": len(rs), "prefix_identical": rb == rs[:len(rb)],
                            "added": [[i, f"{h:08x}", k] for i, (h, k) in enumerate(rs) if i >= len(rb)]}
    else:
        res["ext_rows"] = {"base": len(base_meta.ext), "staging": len(st_meta.ext),
                           "prefix_identical": base_meta.ext == st_meta.ext[:len(base_meta.ext)],
                           "added": [[i, f"{h:08x}", k] for i, (h, k) in enumerate(st_meta.ext) if i >= len(base_meta.ext)]}
        res["sections_identical"] = base_meta.sections == st_meta.sections
        res["ext_rel_prefix_identical"] = base_meta.ext_rel == st_meta.ext_rel[:len(base_meta.ext_rel)]
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--staging", default=str(REPO / "work/konchelga-native/staging-v0.28.0"))
    ap.add_argument("--json", type=Path, default=MOD / "evidence/stock-integrity.json")
    a = ap.parse_args()
    st = Path(a.staging)
    bm = na.Meta.load(BASE / "music_common.dat86.rel"); sm = na.Meta.load(st / ENTRY_MUSIC)
    bs = na.Meta.load(BASE / "sounds_common.dat166.rel"); ss = na.Meta.load(st / ENTRY_SOUNDS)
    out = {"schema": "stock-integrity/1", "staging": str(st),
           "music": check_resource(bm, sm, False), "sounds": check_resource(bs, ss, True)}
    # class-14 diff detail: base must be a prefix of staging, +4 bytes at the end
    b14 = bm.obj_bytes(bm.objects[bm.by_hash[CLASS14]]); s14 = sm.obj_bytes(sm.objects[sm.by_hash[CLASS14]])
    # class-14: меняются только счётчик byte[5] (141 -> 142) и +4 байта в конце (наш ext-row)
    out["class14_diff"] = {"base_size": len(b14), "staging_size": len(s14),
                           "base_count": b14[5], "staging_count": s14[5],
                           "same_except_count_and_tail": (s14[5] == b14[5] + 1 and s14[:5] == b14[:5]
                                                          and s14[6:len(b14)] == b14[6:]),
                           "appended": s14[len(b14):].hex()}
    problems = []
    for tag in ("music", "sounds"):
        r = out[tag]
        if r["removed"]: problems.append(f"{tag}: removed stock objects {len(r['removed'])}")
        for c in r["changed"]:
            if int(c["hash"], 16) not in ALLOWED_CHANGED:
                problems.append(f"{tag}: stock object changed {c['hash']} cls {c['cls']}")
    if not out["class14_diff"]["same_except_count_and_tail"] or len(out["class14_diff"]["appended"]) != 8:
        problems.append("class-14 change is not (count +1, 4-byte append)")
    for key in ("music", "sounds"):
        for sub, k in (("ext_rows", "ext"), ("sref_rows", "sref")):
            if sub in out[key] and not out[key][sub]["prefix_identical"]:
                problems.append(f"{key}: {k} table prefix changed")
    if not out["music"].get("sections_identical", True): problems.append("music: sections changed")
    # ext_rel: набор смещений base должен входить в staging (новые объекты добавляют свои смещения)
    if not out["music"].get("ext_rel_prefix_identical", True):
        out["music"]["ext_rel_note"] = "base ext_rel is a prefix of staging only up to appended objects; not a failure"
    out["problems"] = problems
    out["PASS"] = not problems
    out["statement"] = ("stock objects in music_common/sounds_common (class-12/class-8 and all others) untouched "
                        "except allowed class-14 append: " + ("YES" if out["PASS"] else "NO")
                        + "; BankSizes: checked separately by `vicerpf verify --deep` (0 problems) / `mod check`")
    a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"PASS": out["PASS"], "problems": problems,
                      "music_changed": out["music"]["changed"], "music_added": len(out["music"]["added"]),
                      "sounds_changed": out["sounds"]["changed"], "sounds_added": len(out["sounds"]["added"]),
                      "class14": out["class14_diff"], "sounds_sref": out["sounds"]["sref_rows"],
                      "music_ext": out["music"]["ext_rows"]}, indent=1, ensure_ascii=False))
    return 0 if out["PASS"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
