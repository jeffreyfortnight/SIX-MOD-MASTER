#!/usr/bin/env python3
"""Survey AWC marker keys across banks to infer the role of markers our tracks lack.

Parses every *.awc in the given paths/dirs with make_awc.parse_back and tabulates, per marker
key (joaat name): how many banks use it, count per bank, position spacing (ms), value pattern.
Stock banks use 0x08dba0f8 / 0x3a423fe8 / 0x74e06fac which our AWCs lack; this shows whether
they are periodic section/loop/cue markers and how to generate them. READ-ONLY.

Usage:
  python awc_marker_survey.py work/session89/stock_awc mods/konchelga_radio/assets/audio --out work/session89/marker_survey.json
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_awc as M

def collect(paths):
    files = []
    for p in paths:
        q = Path(p)
        if q.is_dir(): files += sorted(q.glob("*.awc"))
        elif q.suffix.lower() == ".awc": files.append(q)
    return files

def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("paths", nargs="+"); ap.add_argument("--out", required=True)
    a = ap.parse_args(); files = collect(a.paths)
    banks = {}; keys = {}
    for f in files:
        try: b = M.parse_back(f.read_bytes())
        except Exception as e: print("skip", f, e); continue
        dur = b["ns"] / 2 * 1000 / b["rate"]
        banks[f.name] = {"bytes": f.stat().st_size, "duration_ms": round(dur, 1), "blocks": b["blocks"],
                         "data_off": b["data_off"], "markers": len(b["markers"])}
        for key, val, pos in b["markers"]:
            k = "0x%08x" % key; ms = pos * 1000 / b["rate"]
            keys.setdefault(k, {})[f.name] = {"count": 0, "ms": [], "values": []}
            keys[k][f.name]["count"] += 1; keys[k][f.name]["ms"].append(round(ms, 1)); keys[k][f.name]["values"].append("0x%08x" % val)
    summary = {}
    for k, per in keys.items():
        spacing = []
        for name, d in per.items():
            ms = d["ms"]; spacing += [round(ms[i+1]-ms[i], 1) for i in range(len(ms)-1)]
        summary[k] = {"banks_using": len(per), "total_occurrences": sum(d["count"] for d in per.values()),
                      "median_spacing_ms": sorted(spacing)[len(spacing)//2] if spacing else None, "per_bank": per}
    rep = {"schema": "awc-marker-survey/1", "banks": banks, "marker_keys": summary}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("banks:", len(banks), "| marker keys:", len(summary))
    for k, s in sorted(summary.items()): print(f"  {k}: banks={s['banks_using']} occ={s['total_occurrences']} spacing~{s['median_spacing_ms']}ms")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
