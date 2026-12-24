import sys, struct, time
from pathlib import Path
from collections import Counter, defaultdict

t0 = time.time()
sys.path.insert(0, "mods/konchelga_radio/tools")
import native_author as na, radio78

SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
raw = Path("work/session112/gates/installed_extract/eea904bacae41bbe").read_bytes()
print("loaded raw", time.time() - t0, flush=True)

m = na.Meta(raw, "v044")
tail = m.tail
ref, _ = na.sound_ref_table(m)
n1 = struct.unpack_from("<I", tail, 4)[0]
s1 = list(struct.unpack_from(f"<{n1}I", tail, 8))
new_s1 = sorted(s1 + [0x922EC0])
rk_new = [struct.unpack_from("<I", raw, v)[0] for v in new_s1]
ids = radio78.intern_ids(rk_new)
print("section1 count after:", len(new_s1), "distinct:", len(ids), flush=True)
print("id of 0x4309e344 (budu):", ids[0x4309E344], "id of 0x5ad782c9 (ray):", ids[0x5AD782C9], flush=True)
print("max s1:", hex(new_s1[-1]), flush=True)
rk_old = [struct.unpack_from("<I", raw, v)[0] for v in s1]
ids_old = radio78.intern_ids(rk_old)
diff_old = {k: (ids_old[k], ids[k]) for k in ids_old if ids_old[k] != ids[k]}
print("existing container ids changed:", len(diff_old), flush=True)

s2_n = struct.unpack_from("<I", tail, 207264)[0]
s2_set = set(struct.unpack_from(f"<{s2_n}I", tail, 207264 + 4))
c8_s2 = 0
lf_s2 = 0
for o in m.objects:
    if o.cls == 8 and o.size == 25:
        for f in range(22):
            if (8 + o.off + f) in s2_set:
                c8_s2 += 1
    elif o.cls == 12 and o.size == 21:
        for f in range(18):
            if (8 + o.off + f) in s2_set:
                lf_s2 += 1
print("class-8/leaf fields present in section2:", c8_s2, lf_s2, "t=", time.time() - t0, flush=True)


def parse_kv(s):
    d = {}
    for tok in s.split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            d[k] = v
    return d


D1, D2 = "00000002930F83E0", "00000002931166F0"
ours_st = "0xec536d31"
evs = []
pos_by_obj = defaultdict(list)
dur_by_obj = defaultdict(Counter)
with Path("work/session112/logs/hooks.log").open(encoding="utf-8", errors="replace") as f:
    for line in f:
        if "0xec536d31" not in line:
            continue
        p = line.rstrip("\n").split("\t", 3)
        if len(p) < 4 or not p[0].isdigit():
            continue
        t = int(p[0])
        h = p[2]
        kv = parse_kv(p[3])
        o = kv.get("obj")
        if o not in (D1, D2):
            continue
        if h in ("stream_setup", "state_wr", "kill"):
            evs.append((t, o, h, kv))
        elif h == "position":
            pos_by_obj[o].append((t, kv))
        elif h == "duration":
            dur_by_obj[o][tuple(sorted(kv.items()))] += 1

print("hooks parsed t=", time.time() - t0, "evs:", len(evs), flush=True)
for o in (D1, D2):
    print("dur", o, dur_by_obj[o].most_common(4), flush=True)

comb = []
for t, o, h, kv in evs:
    if h == "stream_setup":
        comb.append((t, o, f"SETUP tr={kv.get('track','')[-4:]} out00={kv.get('out00')}"))
    elif h == "state_wr":
        comb.append((t, o, f"{kv.get('state')} h={kv.get('handle')}"))
comb.sort(key=lambda x: x[0])

lines = []
i = 0
while i < len(comb):
    t, o, s = comb[i]
    is_burst_item = s.startswith("1->2") or s.startswith("2->6")
    if is_burst_item:
        j = i
        while j < len(comb) and comb[j][1] == o and (comb[j][2].startswith("1->2") or comb[j][2].startswith("2->6")):
            j += 1
        if j - i >= 6:
            lines.append(f"{t:7d}..{comb[j-1][0]:7d} {o[-4:]} BURST ({j-i} transitions) first={s} last={comb[j-1][2]}")
            i = j
            continue
    extra = ""
    if s.startswith("4->5"):
        end = 10**9
        for t2, o2, s2 in comb:
            if t2 > t and o2 == o and (s2.startswith("5->6") or s2.startswith("SETUP")):
                end = t2
                break
        rows = [(tt, kv) for tt, kv in pos_by_obj[o] if t <= tt <= end]
        if rows:
            def fmt(r):
                kv = r[1]
                return f"{r[0]}:" + ",".join(f"{k}={kv[k]}" for k in ("ret", "f88", "out00") if k in kv)
            extra = f" | pos[{len(rows)}] {fmt(rows[0])} .. {fmt(rows[-1])}"
    lines.append(f"{t:7d} {o[-4:]} {s}{extra}")
    i += 1

Path("work/session112/run58_d1d2_compact.txt").write_text("\n".join(lines), encoding="utf-8")
print("wrote compact lines:", len(lines), flush=True)
print("\n".join(lines), flush=True)
