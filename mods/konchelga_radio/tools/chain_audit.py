#!/usr/bin/env python3
"""tools/chain_audit.py — полный аудит звуковой цепочки (сессия 66, офлайн, read-only).

Что делает:
  1. base sounds_common (schema 166): sref-таблица, цензус class-8 стоковой формы (25 Б),
     резолв +0x15 (строка sref, kind 2) -> leaf (class-12 21 Б) -> container/wave + строки 177187/177188.
  2. Сопоставление leaf container/wave с именами банков (joaat('<pack>/<bank>'), joaat('<bank>'))
     по листингу пака Flash FM (flashfm-ls.jsonl) и известному банку 2_phones (core.radiostation.vcrr).
  3. Корреляции: строка sref vs длительность / размер AWC / позиция в листинге / хеш leaf.
  4. Наша цепочка в установленном staging (v0.28.0 и, для сравнения, v0.25.0):
     TL -> class-15 -> class-8 -> +0x15 -> sref -> leaf -> container/wave; title class-12 +0x64 -> artist.
  5. Стоковая цепочка row 9437 (2_PHONES, пак core.radiostation.vcrr) и good_4_u (0x124EE6F9).
  6. Цензус class-12 108 Б: сентинел +0x50..+0x5F (FFx16 у стока), +0x60, +0x64 (ext kind 4 -> artist),
     что такое ext[0] (куда указывали 00x16 в v0.25.0).

  python tools/chain_audit.py --json evidence/chain-audit-v0280.json
"""
from __future__ import annotations
import argparse, collections, json, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO = MOD.parents[1]
sys.path.insert(0, str(HERE))
import native_author as na  # noqa: E402

BASE_SOUNDS = REPO / "work/konchelga-native/base/config/sounds_common.dat166.rel"
BASE_MUSIC = REPO / "work/konchelga-native/base/config/music_common.dat86.rel"
STAGING = REPO / "work/konchelga-native"
FLASH_LS = REPO / "work/konchelga-native/flashfm-ls.jsonl"
ENTRY_MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
ENTRY_SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"

STOCK_GOOD4U = {"class15": 0x1B4E281E, "class8": 0x124EE6F9, "leaf": 0x915CB173, "title": 0x8197888B,
                "rtt": 0x40142A88, "rtb": 0x0D60C6DE}
STOCK_9437 = {"class15": 0x3FDE28E0, "class8": 0x9FDF8718, "leaf": 0xAA1FF558, "title": 0x927DA905,
              "artist": 0x82E27622, "rtt": 0x1992C1CD, "rtb": 0x907BF370}
OURS = {"tl": 0x0F1BFFD1, "class15": 0x29C9079D, "class8": 0x852BF263, "leaf": 0x3A80D69F,
        "title": 0x7D90A808, "title2": 0x3AB8B6E1, "rtt": 0xA0DB2C35, "rtb": 0x6AF066F7}


def u32(b, o): return struct.unpack_from("<I", b, o)[0]


def spearman(xs, ys):
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        for pos, i in enumerate(order):
            r[i] = float(pos)
        return r
    rx, ry = rank(xs), rank(ys)
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return round(num / den, 3) if den else None


def sound_census(ms):
    _, rows = na.sound_ref_table(ms)
    hdr = na.SOUND_CLASS8_HEADER
    chains = []
    for o in ms.objects:
        if o.cls != 8 or o.size != 25:
            continue
        b = ms.obj_bytes(o)
        if b[:15] != hdr:
            continue
        dur = u32(b, 15)
        row = u32(b, 21)
        rh, rk = rows[row] if row < len(rows) else (None, None)
        j = ms.by_hash.get(rh) if rh is not None else None
        leaf = ms.obj_bytes(ms.objects[j]) if j is not None else None
        lcls = ms.objects[j].cls if j is not None else None
        chains.append({"class8": o.hash, "duration_ms": dur, "sref_row": row, "sref_hash": rh,
                       "sref_kind": rk, "leaf_hash": rh, "leaf_cls": lcls,
                       "leaf_size": len(leaf) if leaf is not None else None, "leaf": leaf})
    return rows, chains


def leaf_fields(leaf):
    if not leaf or len(leaf) != 21:
        return None
    return {"container": u32(leaf, 2), "wave": u32(leaf, 6), "mid": leaf[10:13].hex(),
            "container_row": u32(leaf, 13), "wave_row": u32(leaf, 17)}


def resolve(ms, rows, h):
    j = ms.by_hash.get(h)
    if j is None:
        return None
    o = ms.objects[j]
    return {"cls": o.cls, "size": o.size, "hex": ms.obj_bytes(o).hex()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, default=MOD / "evidence/chain-audit-v0280.json")
    ap.add_argument("--md", type=Path, default=MOD / "evidence/SESSION66_CHAIN_FULL.md")
    a = ap.parse_args()

    out = {"schema": "chain-audit/1", "session": 66}

    # ---------- base sounds ----------
    ms = na.Meta.load(BASE_SOUNDS)
    mm = na.Meta.load(BASE_MUSIC)
    rows, chains = sound_census(ms)
    out["base_sounds"] = {"objects": len(ms.objects), "sref_rows": len(rows)}
    out["stock_class8"] = {
        "count": len(chains),
        "row_min": min(c["sref_row"] for c in chains),
        "row_max": max(c["sref_row"] for c in chains),
        "rows_unique": len({c["sref_row"] for c in chains}),
        "sref_kind_hist": dict(collections.Counter(str(c["sref_kind"]) for c in chains)),
        "leaf_cls_size_hist": {f"{k[0]}x{k[1]}": v for k, v in
                               collections.Counter((c["leaf_cls"], c["leaf_size"]) for c in chains).items()},
    }
    leaves21 = [c for c in chains if c["leaf_cls"] == 12 and c["leaf_size"] == 21]
    lf = [leaf_fields(c["leaf"]) for c in leaves21]
    out["leaves_21b"] = {
        "count": len(leaves21),
        "distinct_container_wave_pairs": len({(x["container"], x["wave"]) for x in lf}),
        "row_pairs": {f"{k[0]},{k[1]}": v for k, v in collections.Counter((x["container_row"], x["wave_row"]) for x in lf).items()},
        "row_177187": resolve(ms, rows, rows[177187][0]),
        "row_177188": resolve(ms, rows, rows[177188][0]),
    }

    # ---------- name resolution ----------
    name_of_container, name_of_wave = {}, {}
    awc_size = {}
    listing = []
    if FLASH_LS.exists():
        for line in FLASH_LS.read_text(encoding="utf-8").splitlines():
            d = json.loads(line)
            n = d.get("name") or ""
            if not n.endswith(".awc"):
                continue
            stem = n[:-4]
            listing.append((stem, d.get("size")))
            name_of_wave[na.joaat(stem)] = f"{stem} (core.radiostation.flash_fm)"
            name_of_container[na.joaat("core.radiostation.flash_fm/" + stem)] = f"{stem} (core.radiostation.flash_fm)"
            awc_size[na.joaat(stem)] = d.get("size")
    # known non-flash bank: 2_phones in core.radiostation.vcrr
    name_of_wave[na.joaat("2_phones")] = "2_phones (core.radiostation.vcrr)"
    name_of_container[na.joaat("core.radiostation.vcrr/2_phones")] = "2_phones (core.radiostation.vcrr)"
    pos_in_listing = {stem: i for i, (stem, _) in enumerate(listing)}

    # имя банка засчитывается только если совпали ОБА хеша: container = joaat('<pack>/<bank>') и
    # wave = joaat('<bank>') (один wave-хеш не уникален между паками: 'candy' есть и в другом паке)
    resolved, unresolved, wave_only = [], 0, []
    for c, x in zip(leaves21, lf):
        cont_name = name_of_container.get(x["container"])
        wave_name = name_of_wave.get(x["wave"])
        if cont_name and wave_name and cont_name.split(" ")[0] == wave_name.split(" ")[0]:
            bank = cont_name.split(" ")[0]
            resolved.append({"bank": bank, "class8": f"{c['class8']:08x}", "duration_ms": c["duration_ms"],
                             "sref_row": c["sref_row"], "leaf": f"{c['leaf_hash']:08x}",
                             "container": f"{x['container']:08x}", "wave": f"{x['wave']:08x}",
                             "awc_size": awc_size.get(x["wave"]),
                             "listing_index": pos_in_listing.get(bank)})
        else:
            unresolved += 1
            if wave_name or cont_name:
                wave_only.append({"sref_row": c["sref_row"], "leaf": f"{c['leaf_hash']:08x}",
                                  "container": f"{x['container']:08x}", "wave": f"{x['wave']:08x}",
                                  "wave_name": wave_name, "container_name": cont_name})
    out["name_resolution"] = {"resolved": len(resolved), "unresolved": unresolved,
                              "ambiguous_partial": len(wave_only), "partial_examples": wave_only[:5],
                              "known_banks_in_flash_pack": len(listing)}
    # корреляции — только по музыке (>= 60 с): джинглы/иденты сидят отдельным блоком строк и тянут
    # смешанную корреляцию вниз (проверено: mixed -0.72, music -0.07)
    r_all = [x for x in resolved if x["awc_size"] and x["listing_index"] is not None]
    r = [x for x in r_all if x["duration_ms"] >= 60000]
    jing = [x for x in r_all if x["duration_ms"] < 60000]
    out["flash_pack"] = {
        "resolved_music": len(r), "resolved_jingle": len(jing),
        "music_rows": [min(x["sref_row"] for x in r), max(x["sref_row"] for x in r)] if r else None,
        "music_rows_contiguous": (max(x["sref_row"] for x in r) - min(x["sref_row"] for x in r) + 1 == len(r)) if r else None,
        "jingle_rows": [min(x["sref_row"] for x in jing), max(x["sref_row"] for x in jing)] if jing else None,
        "music_alphabetical_adjacent": sum(1 for a, b in zip(r, r[1:]) if a["bank"] <= b["bank"]),
    }
    if len(r) >= 3:
        out["correlations"] = {
            "n_music": len(r),
            "spearman_row_vs_duration": spearman([x["sref_row"] for x in r], [x["duration_ms"] for x in r]),
            "spearman_row_vs_awc_size": spearman([x["sref_row"] for x in r], [x["awc_size"] for x in r]),
            "spearman_row_vs_listing_index": spearman([x["sref_row"] for x in r], [x["listing_index"] for x in r]),
            "spearman_row_vs_leaf_hash": spearman([x["sref_row"] for x in r], [int(x["leaf"], 16) for x in r]),
            "spearman_duration_vs_awc_size": spearman([x["duration_ms"] for x in r], [x["awc_size"] for x in r]),
            "note": "только музыка Flash FM (duration >= 60 s); строка sref — индекс регистрации leaf в таблице, не номер банка/размер/длительность",
        }
    out["resolved_sample"] = sorted(resolved, key=lambda x: x["sref_row"])[:60]

    # ---------- stock chains ----------
    def stock_chain(spec):
        c8 = next((c for c in chains if c["class8"] == spec["class8"]), None)
        res = {"class8": f"{spec['class8']:08x}", "class8_hex": ms.obj_bytes(ms.objects[ms.by_hash[spec["class8"]]]).hex()}
        if c8:
            res.update({"duration_ms": c8["duration_ms"], "sref_row": c8["sref_row"],
                        "sref_hash": f"{c8['sref_hash']:08x}", "sref_kind": c8["sref_kind"],
                        "leaf": f"{c8['leaf_hash']:08x}", "leaf_fields": leaf_fields(c8["leaf"]),
                        "leaf_hex": c8["leaf"].hex()})
            x = leaf_fields(c8["leaf"])
            res["container_name"] = name_of_container.get(x["container"])
            res["wave_name"] = name_of_wave.get(x["wave"])
        # music_common objects
        for k, h in (("class15", spec["class15"]), ("title", spec["title"]), ("rtt", spec["rtt"]), ("rtb", spec["rtb"])):
            j = mm.by_hash.get(h)
            if j is not None:
                o = mm.objects[j]
                res[k] = {"hash": f"{h:08x}", "cls": o.cls, "size": o.size, "hex": mm.obj_bytes(o).hex()}
        if "class15" in res:
            b = bytes.fromhex(res["class15"]["hex"])
            a1, a2 = u32(b, 12), u32(b, 16)
            res["class15_refs"] = {"ext_sound": a1, "ext_sound_value": [f"{mm.ext[a1][0]:08x}", mm.ext[a1][1]],
                                   "ext_title": a2, "ext_title_value": [f"{mm.ext[a2][0]:08x}", mm.ext[a2][1]]}
        if "title" in res:
            tb = bytes.fromhex(res["title"]["hex"])
            res["title_fields"] = {"title_str": tb[12:0x4C].split(b"\0")[0].decode("latin1"),
                                   "u4c": u32(tb, 0x4C), "slots_50": tb[0x50:0x60].hex(),
                                   "u60": u32(tb, 0x60), "ext_64": u32(tb, 0x64), "u68": u32(tb, 0x68)}
            row64 = u32(tb, 0x64)
            if row64 < len(mm.ext):
                res["title_fields"]["ext_64_value"] = [f"{mm.ext[row64][0]:08x}", mm.ext[row64][1]]
                res["title_fields"]["ext_64_object"] = resolve(mm, None, mm.ext[row64][0])
        return res

    out["stock_good_4_u"] = stock_chain(STOCK_GOOD4U)
    out["stock_row_9437"] = stock_chain(STOCK_9437)

    # ---------- class-12 108B census in base music ----------
    c12 = [o for o in mm.objects if o.cls == 12 and o.size == 108]
    sent = collections.Counter(mm.obj_bytes(o)[0x50:0x60].hex() for o in c12)
    u60 = collections.Counter(u32(mm.obj_bytes(o), 0x60) for o in c12)
    u4c = collections.Counter(u32(mm.obj_bytes(o), 0x4C) for o in c12)
    u68 = collections.Counter(u32(mm.obj_bytes(o), 0x68) for o in c12)
    kind64 = collections.Counter()
    for o in c12:
        b = mm.obj_bytes(o)
        r64 = u32(b, 0x64)
        if r64 < len(mm.ext):
            h, k = mm.ext[r64]
            j = mm.by_hash.get(h)
            kind64[(k, mm.objects[j].cls if j is not None else None)] += 1
        else:
            kind64[("oob", None)] += 1
    out["class12_108b_base"] = {
        "count": len(c12), "slots_50_5f_hist": dict(sent), "u4c_hist": dict(u4c),
        "u60_hist": dict(u60), "u68_hist": dict(u68),
        "ext_64_target": {f"kind{k}_cls{c}": v for (k, c), v in kind64.items()},
        "ext0": {"row": 0, "value": [f"{mm.ext[0][0]:08x}", mm.ext[0][1]], "object": resolve(mm, None, mm.ext[0][0])},
    }

    # ---------- our chains in staging ----------
    out["staging"] = {}
    for ver in ("v0.29.0", "v0.28.0", "v0.27.0", "v0.25.0"):
        d = STAGING / f"staging-{ver}"
        if not d.exists():
            continue
        sm = na.Meta.load(d / ENTRY_SOUNDS)
        mmu = na.Meta.load(d / ENTRY_MUSIC)
        _, rws = na.sound_ref_table(sm)
        o8 = sm.objects[sm.by_hash[OURS["class8"]]]
        b8 = sm.obj_bytes(o8)
        row = u32(b8, 21)
        rh, rk = rws[row]
        leaf = sm.obj_bytes(sm.objects[sm.by_hash[OURS["leaf"]]])
        x = leaf_fields(leaf)
        tl = mmu.objects[mmu.by_hash[OURS["tl"]]]
        tlb = mmu.obj_bytes(tl)
        tl_rows = [u32(tlb, 0x4C + 4 * i) for i in range(2)]
        c15 = mmu.objects[mmu.by_hash[OURS["class15"]]]
        b15 = mmu.obj_bytes(c15)
        e1, e2 = u32(b15, 12), u32(b15, 16)
        title = mmu.obj_bytes(mmu.objects[mmu.by_hash[OURS["title"]]])
        artist_row = u32(title, 0x64)
        out["staging"][ver] = {
            "tl_rows": tl_rows, "tl_row0_ext": [f"{mmu.ext[tl_rows[0]][0]:08x}", mmu.ext[tl_rows[0]][1]],
            "class15": {"hash": f"{OURS['class15']:08x}", "hex": b15.hex(),
                        "ext_sound": e1, "ext_sound_value": [f"{mmu.ext[e1][0]:08x}", mmu.ext[e1][1]],
                        "ext_title": e2, "ext_title_value": [f"{mmu.ext[e2][0]:08x}", mmu.ext[e2][1]]},
            "class8": {"hash": f"{OURS['class8']:08x}", "hex": b8.hex(), "duration_ms": u32(b8, 15),
                       "sref_row": row, "sref_value": [f"{rh:08x}", rk],
                       "sref_target_is_our_leaf": rh == OURS["leaf"] and rk == 2,
                       "sref_rows_total": len(rws)},
            "leaf": {"hash": f"{OURS['leaf']:08x}", "hex": leaf.hex(), **{k: (f"{v:08x}" if isinstance(v, int) else v) for k, v in x.items()},
                     "container_row_value": resolve(sm, rws, rws[x["container_row"]][0]),
                     "wave_row_value": resolve(sm, rws, rws[x["wave_row"]][0]),
                     "equals_stock_good4u_leaf_bytes": leaf.hex() == out["stock_good_4_u"].get("leaf_hex")},
            "title": {"hash": f"{OURS['title']:08x}", "title_str": title[12:0x4C].split(b"\0")[0].decode("latin1"),
                      "slots_50": title[0x50:0x60].hex(), "u60": u32(title, 0x60), "ext_64": artist_row,
                      "ext_64_value": [f"{mmu.ext[artist_row][0]:08x}", mmu.ext[artist_row][1]] if artist_row < len(mmu.ext) else None},
            "title2": {"slots_50": mmu.obj_bytes(mmu.objects[mmu.by_hash[OURS["title2"]]])[0x50:0x60].hex()},
            "rtt_key": f"{u32(mmu.obj_bytes(mmu.objects[mmu.by_hash[OURS['rtt']]]), 16):04x}",
            "rtb_equals_stock_good4u_rtb": mmu.obj_bytes(mmu.objects[mmu.by_hash[OURS["rtb"]]]) ==
                                           mmu.obj_bytes(mmu.objects[mmu.by_hash[STOCK_GOOD4U["rtb"]]]),
            "sref_tail_rows": [[i, f"{rws[i][0]:08x}", rws[i][1]] for i in range(len(rws) - 2, len(rws))],
        }

    # ---------- chain JSONs for chain_diff.py ----------
    def chain_objects(msrc, msnd, spec, extra_artist=None):
        objs = {}
        def add(name, m, h):
            j = m.by_hash.get(h)
            if j is None:
                return
            o = m.objects[j]
            objs[name] = {"hash": f"0x{h:08x}", "size": o.size, "cls": o.cls, "hex": m.obj_bytes(o).hex()}
        add("class15", msrc, spec["class15"])
        add("class8", msnd, spec["class8"])
        add("leaf", msnd, spec["leaf"])
        add("RTT", msrc, spec["rtt"])
        add("RTB", msrc, spec["rtb"])
        add("class12", msrc, spec["title"])
        if "artist" in spec:
            add("artist", msrc, spec["artist"])
        elif extra_artist is not None:
            add("artist", msrc, extra_artist)
        return {"objects": objs}

    chains_dir = MOD / "evidence"
    v28 = STAGING / "staging-v0.28.0"
    sm28 = na.Meta.load(v28 / ENTRY_SOUNDS)
    mm28 = na.Meta.load(v28 / ENTRY_MUSIC)
    artist_row = u32(mm28.obj_bytes(mm28.objects[mm28.by_hash[OURS["title"]]]), 0x64)
    ours_artist = mm28.ext[artist_row][0]
    g4t = mm.obj_bytes(mm.objects[mm.by_hash[STOCK_GOOD4U["title"]]])
    g4_artist = mm.ext[u32(g4t, 0x64)][0]
    (chains_dir / "ours-chain.json").write_text(json.dumps(chain_objects(mm28, sm28, OURS, ours_artist), indent=1), encoding="utf-8")
    (chains_dir / "stock-chain-9437.json").write_text(json.dumps(chain_objects(mm, ms, STOCK_9437), indent=1), encoding="utf-8")
    (chains_dir / "stock-chain-good4u.json").write_text(json.dumps(chain_objects(mm, ms, STOCK_GOOD4U, g4_artist), indent=1), encoding="utf-8")

    a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("resolved_sample", "stock_good_4_u", "stock_row_9437", "staging")}, indent=1, ensure_ascii=False))
    print("staging v0.28.0:", json.dumps(out["staging"].get("v0.28.0"), indent=1, ensure_ascii=False)[:2500])


if __name__ == "__main__":
    main()
