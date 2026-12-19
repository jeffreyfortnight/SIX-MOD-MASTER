#!/usr/bin/env python3
"""tools/chain_diff.py - field-by-field diff of two sound-track chains (JSON inputs)."""
import argparse, json
from pathlib import Path
def bytes_of(o):
    try: return bytes.fromhex((o or {}).get("hex", ""))
    except ValueError: return b""
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ours", type=Path, required=True); ap.add_argument("--stock", type=Path, required=True); ap.add_argument("--md", type=Path); a = ap.parse_args()
    A = json.loads(a.ours.read_text(encoding="utf-8"))["objects"]; B = json.loads(a.stock.read_text(encoding="utf-8"))["objects"]
    rows, diffs = [], []
    for name in sorted(set(A) | set(B)):
        oa, ob = A.get(name), B.get(name); ba, bb = bytes_of(oa), bytes_of(ob)
        if oa is None or ob is None:
            rows.append((name, len(ba) if oa else "-", len(bb) if ob else "-", "-", "только " + ("наш" if ob is None else "сток"))); continue
        n = max(len(ba), len(bb)); bad = [i for i in range(n) if (ba[i] if i < len(ba) else None) != (bb[i] if i < len(bb) else None)]
        for i in bad:
            diffs.append(f"| {name} | +0x{i:02X} | {ba[i]:02x} | {bb[i]:02x} |" if i < len(ba) and i < len(bb) else f"| {name} | +0x{i:02X} | {'--' if i>=len(ba) else format(ba[i],'02x')} | {'--' if i>=len(bb) else format(bb[i],'02x')} |")
        rows.append((name, len(ba), len(bb), len(bad), "MATCH" if not bad else "DIFF"))
    out = [f"# Диф цепочки: {a.ours.name} vs {a.stock.name} (перегенерировано, сессия 66)", "", "| объект | наш, Б | сток, Б | различающихся байт | итог |", "|---|---|---|---|---|"]
    out += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |" for r in rows]
    out += ["", "## Побайтовые различия", "", "| объект | смещение | наш | сток |", "|---|---|---|---|"] + (diffs or ["| — | — | — | — |"])
    text = "\n".join(out) + "\n"; print(text)
    if a.md: a.md.write_text(text, encoding="utf-8")
if __name__ == "__main__": main()
