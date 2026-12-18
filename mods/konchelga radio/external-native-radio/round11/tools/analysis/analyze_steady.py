import re
from pathlib import Path
from collections import defaultdict

D = Path(r"C:/unreal_project/SIX MOD MASTER/work/session31/run2/konchelga_trace")

def load(win):
    p = D / f"win_{win:03d}_w_summary.tsv"
    rows = {}
    with open(p, encoding="utf-8", errors="replace") as f:
        f.readline()
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 10: continue
            rows[int(parts[0], 16)] = {"hash": parts[0], "hits": int(parts[1]), "unnamed": int(parts[2]),
                "argc": int(parts[3]), "args": parts[4:8], "result": parts[8], "name": parts[9]}
    return rows

wins = {w: load(w) for w in range(15)}
def agg(ws):
    out = {}
    for w in ws:
        for h, r in wins[w].items():
            o = out.setdefault(h, {"hash": r["hash"], "hits": 0, "name": r["name"], "argc": r["argc"],
                                   "args": r["args"], "result": r["result"], "unnamed": r["unnamed"], "per": {}})
            o["hits"] += r["hits"]; o["per"][w] = r["hits"]
            if r["name"]: o["name"] = r["name"]
            o["args"] = r["args"]; o["result"] = r["result"]
    return out

O = agg([8, 9]); S = agg([13, 14])
# frame counts from stats: GET_ENTITY_RADIO_IS_ON per frame
fo = O[0x2d6c7d8a73506b74]["hits"]; fs = S[0x2d6c7d8a73506b74]["hits"]
print(f"frames-ish ours={fo} stock={fs}")

print("\n=== steady OURS (w8,w9) vs steady STOCK (w13,w14), normalized per 100 frames ===")
allh = set(O) | set(S)
rows = []
for h in allh:
    o = O.get(h); s = S.get(h)
    oh = (o["hits"] * 100.0 / fo) if o else 0.0
    sh = (s["hits"] * 100.0 / fs) if s else 0.0
    nm = (o or s)["name"]
    if abs(oh - sh) >= 1.0 or (o and not s) or (s and not o):
        rows.append((abs(oh - sh), oh, sh, nm, o, s, h))
rows.sort(reverse=True, key=lambda x: x[0])
for d, oh, sh, nm, o, s, h in rows[:60]:
    oa = o["args"] if o else "-"; sa = s["args"] if s else "-"
    print(f"  ours/100f={oh:6.1f} stock/100f={sh:6.1f}  {nm or hex(h)}")
    if o: print(f"      ours  hits={o['hits']} args={oa} res={o['result']}")
    if s: print(f"      stock hits={s['hits']} args={sa} res={s['result']}")

print("\n=== AUDIO:: named calls, steady windows ===")
pat = re.compile(r"^AUDIO::", re.I)
for h in sorted(allh, key=lambda h: -(((O.get(h) or {}).get("hits", 0)) + ((S.get(h) or {}).get("hits", 0)))):
    nm = (O.get(h) or S.get(h))["name"]
    if not pat.match(nm): continue
    o = O.get(h); s = S.get(h)
    print(f"  ours={o['hits'] if o else 0:4d} stock={s['hits'] if s else 0:4d}  {nm}  res_o={o['result'] if o else '-'} res_s={s['result'] if s else '-'}")
