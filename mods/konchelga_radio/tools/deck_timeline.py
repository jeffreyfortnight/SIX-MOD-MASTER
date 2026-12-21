#!/usr/bin/env python3
"""Build a deck lifecycle timeline from hooks.log for one object: position / state5_eval /
stream_setup / kill, with the provider-sustain fields (f94, st61c, p340, f88, ret). READ-ONLY.

Usage:
  python deck_timeline.py --hooks evidence/run41/logs/hooks.log --obj 0x2930F83E0 --out work/session93/ours_timeline.json
"""
from __future__ import annotations
import argparse, json, re
from pathlib import Path

def field(l, k):
    m = re.search(rf'\b{k}=([^\t ]+)', l)
    return m.group(1) if m else None

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hooks", required=True); ap.add_argument("--obj", required=True)
    ap.add_argument("--out", required=True); a = ap.parse_args()
    obj = a.obj.lower().replace("0x", "").lstrip("0") or "0"
    rows = []
    for l in Path(a.hooks).read_text(errors="replace").splitlines():
        mobj = re.search(r'\bobj=([0-9A-Fa-f]+)', l)
        if not mobj: continue
        if (mobj.group(1).lower().lstrip("0") or "0") != obj: continue
        p = l.split("\t")
        if len(p) < 3: continue
        ev = p[2]
        if ev not in ("position", "state5_eval", "stream_setup", "kill", "duration"): continue
        rows.append({"t_ms": p[0], "event": ev, "ret": field(l, "ret"), "f88": field(l, "f88"),
                     "f94": field(l, "f94"), "st61c": field(l, "st61c"), "p340": field(l, "p340"),
                     "state": field(l, "state"), "reason": field(l, "reason"), "out00": field(l, "out00")})
    evals = [r for r in rows if r["event"] == "state5_eval"]
    summary = {"obj": a.obj, "events": len(rows), "state5_eval_count": len(evals),
               "f94_values": sorted({r["f94"] for r in evals if r["f94"]}),
               "st61c_values": sorted({r["st61c"] for r in evals if r["st61c"]}),
               "p340_values": sorted({r["p340"] for r in evals if r["p340"]}),
               "f88_values": sorted({r["f88"] for r in rows if r["f88"]}),
               "kills": [r for r in rows if r["event"] == "kill"]}
    rep = {"schema": "deck-timeline/1", "summary": summary, "timeline": rows}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("obj", a.obj, "| events", len(rows), "| state5_eval", len(evals))
    print("  f94:", summary["f94_values"], "| st61c:", summary["st61c_values"], "| p340:", summary["p340_values"])
    print("  f88:", summary["f88_values"], "| kills:", [(k["reason"], k["state"]) for k in summary["kills"]])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
