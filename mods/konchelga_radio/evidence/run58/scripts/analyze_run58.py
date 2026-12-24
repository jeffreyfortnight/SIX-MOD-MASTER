import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOGS = ROOT / "work/session112/logs"
OUR_ST = "0xec536d31"


def parse_kv(s):
    d = {}
    for tok in s.split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            d[k] = v
    return d


def main():
    events = []
    t_first = None
    t_last = 0
    image_bases = set()
    non_tsv = []
    with (LOGS / "hooks.log").open(encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("#"):
                continue
            parts = line.split("\t", 3)
            if len(parts) < 4 or not parts[0].isdigit():
                non_tsv.append(line[:200])
                continue
            t = int(parts[0])
            hook = parts[2]
            det = parts[3]
            if t_first is None:
                t_first = t
            t_last = max(t_last, t)
            events.append((t, hook, det))
            if hook == "init" or "image_base=" in det:
                m = re.search(r"image_base=(0x[0-9a-fA-F]+)", det)
                if m:
                    image_bases.add(m.group(1))

    print(f"total events={len(events)} t_first={t_first} t_last={t_last} image_bases={image_bases} non_tsv={non_tsv[:5]}")

    # hook counts
    hc = Counter(e[1] for e in events)
    print("hook counts:", dict(hc))

    # launcher log summary
    ltext = (LOGS / "launcher.log").read_text(encoding="utf-8", errors="replace")
    llines = ltext.splitlines()
    print("launcher first ts:", llines[0][:40] if llines else None)
    print("launcher last ts:", llines[-1][:40] if llines else None)
    for pat in ["Play finished", "ending", "TerminateProcess", "crash", "exception"]:
        cnt = sum(1 for l in llines if pat.lower() in l.lower())
        print(f"launcher '{pat}': {cnt}")
        for l in llines:
            if pat.lower() in l.lower():
                print("   ", l[:160])
                break

    # station 208 objects from stream_setup / state_wr
    st_objs = {}
    obj_types = defaultdict(Counter)
    our_events = []
    for t, hook, det in events:
        kv = parse_kv(det)
        if kv.get("station", "").lower() == OUR_ST:
            our_events.append((t, hook, det, kv))
            if "obj" in kv:
                o = kv["obj"]
                st_objs.setdefault(o, None)
                if "type" in kv:
                    obj_types[o][kv["type"]] += 1
                elif "type" not in kv and hook == "state_wr":
                    obj_types[o]["state_wr"] += 1
    print("\nour station objects and setup types:", {k: dict(v) for k, v in obj_types.items()})

    # map stream_setup objects
    setup_by_obj = defaultdict(list)
    state_by_obj = defaultdict(list)
    kill_by_obj = defaultdict(list)
    pos_by_obj = defaultdict(list)
    for t, hook, det, kv in our_events:
        if hook == "stream_setup":
            setup_by_obj[kv.get("obj", "?")].append((t, kv))
            if "type" in kv:
                obj_types[kv["obj"]][f"setup_t{kv['type']}"] += 1
        elif hook == "state_wr":
            state_by_obj[kv["obj"]].append((t, kv))
            obj_types[kv["obj"]][f"s_{kv.get('state','')}"] += 1
        elif hook == "kill":
            kill_by_obj[kv.get("obj", "?")].append((t, kv))
        elif hook == "position":
            pos_by_obj[kv.get("obj", "?")].append((t, kv))

    print("\nwith obj_types from setup+state:")
    for o, c in obj_types.items():
        print(" ", o, dict(c))

    # program music only
    for hook in ["category_select", "program_select", "weighted_list", "track_select", "category_avail"]:
        sub = [(t, kv) for t, h, d, kv in our_events if h == hook]
        print(f"\n{hook} on our station: {len(sub)}")
        if hook == "category_select":
            print("  result:", Counter(kv.get("result") for _, kv in sub))
        elif hook == "program_select":
            print("  out_cat:", Counter(kv.get("out_cat") for _, kv in sub))
        elif hook == "weighted_list":
            print("  list_count:", Counter(kv.get("list_count") for _, kv in sub))
            cats = Counter()
            for _, kv in sub:
                for m in re.finditer(r"cat=(0x[0-9a-fA-F]+)", " ".join(f"{k}={v}" for k, v in kv.items())):
                    cats[m.group(1)] += 1
            # also raw
            raw_cats = Counter()
            for t, h, d, kv in our_events:
                if h == hook:
                    for m in re.finditer(r"cat=(0x[0-9a-fA-F]+)", d):
                        raw_cats[m.group(1)] += 1
            print("  raw cats:", raw_cats)
            print("  sample:", sub[0][1] if sub else None)
        elif hook == "track_select":
            print("  cat:", Counter(kv.get("cat") for _, kv in sub))
            print("  track suffix:", Counter(kv.get("track", "")[-4:] for _, kv in sub))
            print("  sample:", sub[0][1] if sub else None)
        elif hook == "category_avail":
            print("  cat_hash->ret:", Counter((kv.get("cat_hash"), kv.get("ret")) for _, kv in sub))

    # stream_pick on our station
    sp = [(t, kv) for t, h, d, kv in our_events if h == "stream_pick"]
    print("\nstream_pick on our station:", len(sp))
    print("  by (type, ret is 0):", Counter((kv.get("type"), kv.get("ret") == "0000000000000000" or kv.get("ret") == "0x0") for _, kv in sp))

    # per-object detailed timelines for our 208 objects
    for o in sorted(st_objs.keys()):
        s5 = [x for x in setup_by_obj[o] if x[1].get("type") in ("1", "3")]
        if not s5 and not state_by_obj[o]:
            continue
        print(f"\n=== OBJECT {o} ===")
        print("  setups by (type, track[-4:], cat, out20):", Counter(
            (kv.get("type"), kv.get("track", "")[-4:], kv.get("cat"), kv.get("out20", "")[-6:])
            for _, kv in setup_by_obj[o]
        ))
        # state transition summary
        trans = Counter(kv.get("state") for _, kv in state_by_obj[o])
        print("  state transitions:", dict(trans))
        kills = Counter(kv.get("reason") for _, kv in kill_by_obj[o])
        print("  kills by reason:", dict(kills), "callers:", Counter(kv.get("caller") for _, kv in kill_by_obj[o]))
        print("  positions count:", len(pos_by_obj[o]))

    # Identify MAIN, NEXT, THIRD
    main_cands = [o for o in st_objs if any(kv.get("type") == "1" for _, kv in setup_by_obj[o])]
    print("\nobjects with type=1 setups:", main_cands)

    # Detailed sequence of MAIN setups and transitions
    for o in main_cands:
        print(f"\n--- Full state_wr + setup timeline for {o} (compact runs) ---")
        evs = []
        for t, kv in setup_by_obj[o]:
            evs.append((t, f"SETUP type={kv.get('type')} track={kv.get('track','')[-6:]} cat={kv.get('cat','')[-6:]} out00={kv.get('out00')} out20={kv.get('out20','')[-6:]} ret={kv.get('ret','')[-6:]}"))
        for t, kv in state_by_obj[o]:
            evs.append((t, f"STATE {kv.get('state')} h={kv.get('handle')} caller={kv.get('caller')}"))
        for t, kv in kill_by_obj[o]:
            evs.append((t, f"KILL reason={kv.get('reason')} caller={kv.get('caller')} state={kv.get('state','')}"))
        evs.sort(key=lambda x: x[0])
        for t, s in evs[:120]:
            print(f"  {t:8d}  {s}")
        if len(evs) > 120:
            print(f"  ... ({len(evs)-120} more) ...")
            for t, s in evs[-30:]:
                print(f"  {t:8d}  {s}")

    # THIRD (type=3) windows
    third_objs = [o for o in st_objs if any(kv.get("type") == "3" for _, kv in setup_by_obj[o])]
    for o in third_objs:
        print(f"\n=== THIRD {o} type=3 details ===")
        evs = []
        for t, kv in setup_by_obj[o]:
            evs.append((t, f"SETUP type={kv.get('type')} cat={kv.get('cat')} out00={kv.get('out00')} track={kv.get('track')[-6:]} out20={kv.get('out20')[-6:]}"))
        for t, kv in state_by_obj[o]:
            evs.append((t, f"STATE {kv.get('state')} h={kv.get('handle')}"))
        for t, kv in kill_by_obj[o]:
            evs.append((t, f"KILL reason={kv.get('reason')}"))
        evs.sort(key=lambda x: x[0])
        for t, s in evs:
            print(f"  {t:8d}  {s}")

    # probe.log: bankmap, bundle, handle for our objects, store1_full windows
    print("\n=== PROBE ANALYSIS ===")
    ptxt = (LOGS / "probe.log").read_text(encoding="utf-8", errors="replace").splitlines()
    print("probe lines:", len(ptxt))
    print("probe attaches:", sum(1 for l in ptxt if "probe attach" in l))
    for key in ["bankmap_key: ray", "bankmap_key: new", "ray key="]:
        rows = [l for l in ptxt if key in l]
        print(f"probe rows containing '{key}': {len(rows)}, sample: {rows[0][:220] if rows else None}")

    # bundles
    bundles = Counter()
    bundle_samples = {}
    for l in ptxt:
        if "bundle" in l and ("p1c0=" in l):
            m = re.search(r"p1c0=(0x[0-9a-fA-F]+)", l)
            if m:
                bundles[m.group(1)] += 1
                bundle_samples.setdefault(m.group(1), l.strip()[:240])
    print("bundle p1c0 counts:", dict(bundles))
    for k, v in bundle_samples.items():
        print("  sample", k, v)

    # store1_full unique keys
    sf_keys = set()
    sf_samples = []
    for l in ptxt:
        if "store1_full:" in l:
            # extract all label@0x... patterns
            body = l.split("store1_full:", 1)[1]
            for m in re.finditer(r"(\w+)@(0x[0-9a-fA-F]+):[^\s]*=([0-9a-fA-F]+)", body):
                sf_keys.add((m.group(1), m.group(2)))
                if len(sf_samples) < 3 and m.group(2).lower() in ("0x922e9d", "0x922e6f"):
                    sf_samples.append((m.group(1), m.group(2), m.group(3)))
    print("store1_full keys:", sorted(sf_keys))
    print("store1_full sample ours/ray:", sf_samples)

    # handle lines for THIRD and NEXT: track state distribution
    # probe handle lines format? find sample
    for o in third_objs:
        ol = o.lower().replace("0x", "").lstrip("0")
        hrows = [l for l in ptxt if "handle" in l.lower() and ol[-6:] in l.lower().replace("0x", "").lstrip("0")[-6:]]
        # better: search hex address without leading zeros
        addr_short = format(int(o, 16), "x")
        hrows = [l for l in ptxt if addr_short in l.lower()]
        print(f"probe lines mentioning {o} ({addr_short}): {len(hrows)}, sample: {hrows[0][:240] if hrows else None}")


if __name__ == "__main__":
    main()
