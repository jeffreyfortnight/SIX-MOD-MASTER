#!/usr/bin/env python3
"""tools/run19_forensics.py - hook-log forensics for run 19 (offline, read-only).

  python tools/run19_forensics.py --log mods/konchelga_radio/evidence/run19/run/konchelga_runtime_hooks.log \
      --segment -1 --station 0xEC536D31 --json mods/konchelga_radio/evidence/run19/forensics.json
"""
import argparse, collections, json
from pathlib import Path

def parse(line):
    f = line.rstrip("\n").split("\t")
    if len(f) < 3 or not f[0].isdigit(): return None
    r = {"t": int(f[0]), "tid": int(f[1]), "hook": f[2]}
    for x in f[3:]:
        if "=" in x:
            k, v = x.split("=", 1); r[k] = v
    return r

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", type=Path, required=True)
    ap.add_argument("--segment", type=int, default=-1)
    ap.add_argument("--station", type=lambda s: int(s, 0), default=0xEC536D31)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    lines = a.log.read_text(encoding="utf-8", errors="replace").splitlines()
    heads = [i for i, l in enumerate(lines) if l.startswith("# konchelga runtime hooks")] + [len(lines)]
    segs = [(heads[i], heads[i + 1]) for i in range(len(heads) - 1)]
    lo, hi = segs[a.segment]
    recs = [r for r in (parse(l) for l in lines[lo:hi]) if r]
    sh = f"0x{a.station:08x}"
    out = {"segment": [lo, hi], "lines": hi - lo, "t_max_ms": recs[-1]["t"] if recs else 0,
           "hook_counts": dict(collections.Counter(r["hook"] for r in recs))}
    ours = [r for r in recs if r.get("station") == sh]
    out["our_hook_counts"] = dict(collections.Counter(r["hook"] for r in ours))
    out["kills_by_obj_reason"] = {f'{o}|{k}': v for (o, k), v in collections.Counter(
        (r.get("obj"), r.get("reason")) for r in ours if r["hook"] == "kill").items()}
    out["kills_by_caller"] = dict(collections.Counter(r.get("caller") for r in ours if r["hook"] == "kill"))
    out["eval_by_obj_ret"] = {f'{o}|{k}': v for (o, k), v in collections.Counter(
        (r.get("obj"), r.get("ret")) for r in ours if r["hook"] == "state5_eval").items()}
    out["tracks"] = dict(collections.Counter(r.get("track", "?") for r in ours if r["hook"] == "stream_setup"))
    out["dur_ret_by_obj"] = {f'{o}|{k}': v for (o, k), v in collections.Counter(
        (r.get("obj"), r.get("ret")) for r in ours if r["hook"] == "duration").items()}
    buckets = collections.Counter(r["t"] // 60000 for r in ours if r["hook"] == "stream_setup")
    out["setup_per_minute"] = {str(k): v for k, v in sorted(buckets.items())}
    freezes, bykey = [], collections.defaultdict(list)
    for r in ours:
        if r["hook"] == "position":
            bykey[(r.get("obj"), r.get("out00"), r.get("f88"))].append(r)
    for key, rs in bykey.items():
        rs.sort(key=lambda r: r["t"]); start = None
        for i in range(1, len(rs)):
            same = abs(float(rs[i]["ret"]) - float(rs[i - 1]["ret"])) < 1e-6
            if same and start is None: start = i - 1
            if (not same or i == len(rs) - 1) and start is not None:
                j = i
                if rs[j]["t"] - rs[start]["t"] >= 5000:
                    freezes.append({"obj": key[0], "out00": key[1], "f88": key[2],
                                    "position": rs[start]["ret"], "t_from": rs[start]["t"],
                                    "t_to": rs[j]["t"], "duration_ms": rs[j]["t"] - rs[start]["t"]})
                start = None
    out["clock_freezes"] = freezes[:40]
    out["clock_freezes_total"] = len(freezes)
    # per-object timeline summary (first/last, counts, max f88, duration values)
    objs = collections.defaultdict(lambda: {"first_t": None, "last_t": 0, "kills": collections.Counter(),
                                             "eval": collections.Counter(), "dur": collections.Counter(),
                                             "f88": set(), "tracks": collections.Counter()})
    for r in ours:
        o = r.get("obj")
        if not o: continue
        d = objs[o]
        d["first_t"] = r["t"] if d["first_t"] is None else min(d["first_t"], r["t"])
        d["last_t"] = max(d["last_t"], r["t"])
        if r["hook"] == "kill": d["kills"][r.get("reason")] += 1
        if r["hook"] == "state5_eval": d["eval"][r.get("ret")] += 1
        if r["hook"] == "duration": d["dur"][r.get("ret")] += 1
        if r["hook"] == "stream_setup":
            d["tracks"][r.get("track")] += 1
            if "f88" in r: d["f88"].add(r["f88"])
    out["objects"] = {o: {"first_t": d["first_t"], "last_t": d["last_t"], "kills": dict(d["kills"]),
                          "eval_ret": dict(d["eval"]), "duration_ret": dict(d["dur"]),
                          "tracks": dict(d["tracks"]), "f88": sorted(d["f88"])[:8]} for o, d in objs.items()}
    text = json.dumps(out, indent=1, ensure_ascii=False)
    if a.json: a.json.write_text(text, encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("lines", "t_max_ms", "our_hook_counts", "kills_by_obj_reason",
          "kills_by_caller", "eval_by_obj_ret", "dur_ret_by_obj", "clock_freezes_total", "objects")}, indent=1, ensure_ascii=False)[:6000])

if __name__ == "__main__":
    main()
