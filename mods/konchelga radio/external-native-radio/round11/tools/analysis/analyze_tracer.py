import json, re, sys
from pathlib import Path
from collections import defaultdict

D = Path(r"C:/unreal_project/SIX MOD MASTER/work/session31/run2/konchelga_trace")

def load(win):
    p = D / f"win_{win:03d}_w_summary.tsv"
    rows = {}
    with open(p, encoding="utf-8", errors="replace") as f:
        hdr = f.readline()
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 10:
                continue
            h = int(parts[0], 16)
            rows[h] = {
                "hash": parts[0], "hits": int(parts[1]), "unnamed": int(parts[2]), "argc": int(parts[3]),
                "args": parts[4:8], "result": parts[8], "name": parts[9],
            }
    return rows

wins = {w: load(w) for w in range(15)}
print("window sizes:", {w: len(v) for w, v in wins.items()})

# station observed per window via _GET_ENTITY_RADIO_STATION (0x383462bd52ad0e50)
ST = 0x383462bd52ad0e50
for w in range(15):
    r = wins[w].get(ST)
    if r:
        print(f"w{w:02d} station_result={r['result']} hits={r['hits']}")

# classify
ours = [7, 8, 9]
stock = [12, 13, 14]
def agg(ws):
    out = defaultdict(lambda: {"hits": 0, "name": "", "argc": 0, "args": None, "result": None, "unnamed": 0})
    for w in ws:
        for h, r in wins[w].items():
            o = out[h]
            o["hash"] = r["hash"]; o["hits"] += r["hits"]; o["name"] = r["name"] or o["name"]; o["argc"] = r["argc"]
            o["args"] = r["args"]; o["result"] = r["result"]; o["unnamed"] = r["unnamed"]; o.setdefault("hash", r["hash"])
    return out

O = agg(ours); S = agg(stock)
print("\n== hashes only in OURS (w7-9), not in STOCK (w12-14):")
for h in sorted(set(O) - set(S), key=lambda h: -O[h]["hits"]):
    r = O[h]; print(f"  {r['hits']:6d} {r['hash']} {r['name'] or '<unnamed>'} argc={r['argc']} args={r['args']} res={r['result']}")
print("\n== hashes only in STOCK (w12-14), not in OURS (w7-9):")
for h in sorted(set(S) - set(O), key=lambda h: -S[h]["hits"]):
    r = S[h]; print(f"  {r['hits']:6d} {r['hash']} {r['name'] or '<unnamed>'} argc={r['argc']} args={r['args']} res={r['result']}")

print("\n== top 40 by hits in OURS (w7-9):")
for h in sorted(O, key=lambda h: -O[h]["hits"])[:40]:
    r = O[h]; print(f"  {r['hits']:6d} {r['hash']} {r['name'] or '<unnamed>'} argc={r['argc']} args={r['args']} res={r['result']}")
print("\n== top 40 by hits in STOCK (w12-14):")
for h in sorted(S, key=lambda h: -S[h]["hits"])[:40]:
    r = S[h]; print(f"  {r['hits']:6d} {r['hash']} {r['name'] or '<unnamed>'} argc={r['argc']} args={r['args']} res={r['result']}")

# audio-related names in both
pat = re.compile(r"AUDIO|RADIO|STREAM|SOUND|BANK|WAVE|TRACK|MUSIC|PLAY", re.I)
print("\n== AUDIO/RADIO/STREAM/BANK/WAVE/TRACK/PLAY named calls: OURS vs STOCK (hits)")
allh = set(O) | set(S)
sel = [h for h in allh if pat.search((O.get(h) or S.get(h))["name"])]
for h in sorted(sel, key=lambda h: -( (O.get(h) or {}).get("hits",0) + (S.get(h) or {}).get("hits",0))):
    o = O.get(h); s = S.get(h)
    nm = (o or s)["name"]
    print(f"  ours={o['hits'] if o else 0:5d} stock={s['hits'] if s else 0:5d}  {nm}  res_o={o['result'] if o else '-'} res_s={s['result'] if s else '-'}")
