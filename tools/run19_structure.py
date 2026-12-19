#!/usr/bin/env python3
"""tools/run19_structure.py - station structure from the hook log: decks, type-2, class-208, windows.
  python tools/run19_structure.py --log <hooks.log> --segment -1 --json <out.json>
"""
import argparse, collections, json
from pathlib import Path
OURS, FLASH = "0xec536d31", "0x89290e4e"

def recs_of(lines):
    out = []
    for l in lines:
        f = l.split("\t")
        if len(f) > 2 and f[0].isdigit():
            r = {"t": int(f[0]), "hook": f[2]}
            for x in f[3:]:
                if "=" in x:
                    k, v = x.split("=", 1); r[k] = v
            out.append(r)
    return out

def lifetimes(rs, want_type):
    setups = [r for r in rs if r["hook"] == "stream_setup" and r.get("type") == want_type]
    kills = collections.defaultdict(list)
    for r in rs:
        if r["hook"] == "kill": kills[r["obj"]].append(r)
    out = []
    for s in setups:
        nxt = next((k for k in kills[s["obj"]] if k["t"] >= s["t"]), None)
        out.append({"obj": s["obj"], "t_setup": s["t"], "track": s.get("track"), "out20": s.get("out20"),
                    "out00": s.get("out00"), "t_kill": nxt["t"] if nxt else None,
                    "reason": nxt.get("reason") if nxt else None,
                    "life_s": round((nxt["t"] - s["t"]) / 1000.0, 2) if nxt else None})
    return out

def windows(rs):
    ev = []
    for r in rs:
        if r["hook"] == "stream_setup" and r.get("type") in ("1", "3"): ev.append((r["t"], +1, r["obj"], r["type"]))
        elif r["hook"] == "kill": ev.append((r["t"], -1, r["obj"], None))
    ev.sort(); alive, kinds, out, start = {}, {}, [], None
    for t, d, o, ty in ev:
        if d > 0: alive[o] = alive.get(o, 0) + 1; kinds[o] = ty
        else: alive.pop(o, None); kinds.pop(o, None)
        ok = sum(1 for x in alive if kinds.get(x) == "1") >= 2 and sum(1 for x in alive if kinds.get(x) == "3") >= 1
        if ok and start is None: start = t
        if not ok and start is not None: out.append({"from_ms": start, "to_ms": t, "len_s": round((t - start) / 1000.0, 2)}); start = None
    if start is not None: out.append({"from_ms": start, "to_ms": ev[-1][0], "len_s": None})
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--log", type=Path, required=True)
    ap.add_argument("--segment", type=int, default=-1); ap.add_argument("--json", type=Path); a = ap.parse_args()
    lines = a.log.read_text(encoding="utf-8", errors="replace").splitlines()
    heads = [i for i, l in enumerate(lines) if l.startswith("# konchelga runtime hooks")] + [len(lines)]
    lo, hi = heads[a.segment - 1], heads[a.segment]
    allr = recs_of(lines[lo:hi]); out = {"segment": [lo, hi]}
    for name, sh in (("ours", OURS), ("flash", FLASH)):
        rs = [r for r in allr if r.get("station") == sh]
        picks = [r for r in rs if r["hook"] == "stream_pick"]
        out[name] = {"setup_by_type": dict(collections.Counter(r.get("type") for r in rs if r["hook"] == "stream_setup")),
            "pick_by_type_w44": {f"{k[0]}|{k[1]}": v for k, v in collections.Counter((r.get("type"), r.get("w44")) for r in picks).items()},
            "type2_picks": [{k: r.get(k) for k in ("t", "out20", "out00", "w46", "ret")} for r in picks if r.get("type") == "2"],
            "type1_life": lifetimes(rs, "1"), "type3_life": lifetimes(rs, "3"), "full_structure_windows": windows(rs),
            "weighted_list_counts": dict(collections.Counter(r.get("list_count") for r in rs if r["hook"] == "weighted_list")),
            "program_select_out_cat": dict(collections.Counter(r.get("out_cat") for r in rs if r["hook"] == "program_select")),
            "kill_reasons": dict(collections.Counter(r.get("reason") for r in rs if r["hook"] == "kill"))}
    if a.json: a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for n in ("ours", "flash"):
        d = out[n]; print(n, d["setup_by_type"], "type2:", len(d["type2_picks"]), "windows:", [(w["from_ms"], w["to_ms"]) for w in d["full_structure_windows"]], d["program_select_out_cat"])

if __name__ == "__main__":
    main()
