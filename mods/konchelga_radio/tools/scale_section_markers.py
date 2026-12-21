#!/usr/bin/env python3
"""Scale a stock AWC's SECTION markers to a target duration (first-approximation template).

The engine builds the deck section table (deck+0xA8 cap / +0xAC count / +0xB0 ptr; 12-byte
{start,end,kind} entries) from AWC section markers 0x3a423fe8 / 0x74e06fac / 0x08dba0f8, which
our tracks lack (run39: ours sect_count=0 vs control 10). This extracts those markers from a
stock AWC and scales their positions to our duration, preserving keys/values, as a template to
inject via make_awc.py. The marker->kind mapping and value semantics MUST be confirmed against
the marker parser (RVA 0x18718e0) before trusting; this is a starting point, not a final recipe.
READ-ONLY.

Usage:
  python scale_section_markers.py --stock work/session89/stock_awc/2_phones.awc --target-ms 196341 --out work/session89/budu_sections.json
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_awc as M
SEC_KEYS = {0x3a423fe8, 0x74e06fac, 0x08dba0f8}

def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--stock", required=True); ap.add_argument("--target-ms", type=float, required=True)
    ap.add_argument("--out", required=True); a = ap.parse_args()
    b = M.parse_back(Path(a.stock).read_bytes())
    stock_dur = b["ns"] / 2 * 1000 / b["rate"]; ratio = a.target_ms / stock_dur
    out = []
    for key, val, pos in b["markers"]:
        if key not in SEC_KEYS: continue
        ms = pos * 1000 / b["rate"]; new_ms = ms * ratio; new_pos = int(round(new_ms * b["rate"] / 1000))
        out.append({"key": "0x%08x" % key, "value": "0x%08x" % val, "stock_ms": round(ms, 1),
                    "target_ms": round(new_ms, 1), "target_pos_samples": new_pos})
    rep = {"schema": "scale-section-markers/1", "stock": str(a.stock), "stock_duration_ms": round(stock_dur, 1),
           "target_ms": a.target_ms, "ratio": round(ratio, 5), "section_markers": out,
           "note": "template only; confirm marker->kind mapping and value semantics via RVA 0x18718e0"}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("stock_dur=%.1f target=%.1f ratio=%.4f section_markers=%d" % (stock_dur, a.target_ms, ratio, len(out)))
    for m in out: print("  %s val=%s  %.1f -> %.1f ms" % (m["key"], m["value"], m["stock_ms"], m["target_ms"]))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
