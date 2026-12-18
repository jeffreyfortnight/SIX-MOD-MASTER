import re, json
from pathlib import Path
ROOT = Path(r"C:/unreal_project/SIX MOD MASTER")
LOG = ROOT/"work/session30/capture/logs/konchelga-probe.log"
lines = LOG.read_text(encoding="utf-8", errors="replace").splitlines()

# split launches
launch_idx = [i for i,l in enumerate(lines) if l.startswith("=== konchelga probe attach")]
launches = []
for k,st in enumerate(launch_idx):
    en = launch_idx[k+1] if k+1 < len(launch_idx) else len(lines)
    launches.append(lines[st:en])

META = [
 {"launch":1,"pid":14228,"session":"session 28 run (v0.9.0)","ui_state":"ok"},
 {"launch":2,"pid":14468,"session":"session 29 run (v0.10.0)","ui_state":"broken"},
 {"launch":3,"pid":15472,"session":"session 30 run (v0.9.0 after rollback)","ui_state":"broken"},
]

def parse_launch(seg, meta):
    out = {"launch":meta["launch"],"pid":meta["pid"],"session":meta["session"],"expected_ui_state":meta["ui_state"]}
    # registration/UI facts
    ui = {}
    for l in seg:
        m = re.match(r"post#1: m_TotalStations=(\d+) m_NumWheelStations=(\d+) dirty=\d+ ui_table=(0x[0-9a-f]+) m_UIStations\.m_Count=(\d+) ui_cap=(\d+)", l)
        if m:
            ui["total_stations"]=int(m.group(1)); ui["num_wheel_stations"]=int(m.group(2)); ui["ui_count"]=int(m.group(4)); ui["ui_cap"]=int(m.group(5))
        if l.startswith("post#1: ui_item_konchelga="):
            ui["ui_item_konchelga"]=l.split("=",1)[1]
        if l.startswith("  UI[") and "match=true" in l:
            ui["our_ui_entry"]=l.strip()
        m = re.match(r"post#1: GetRadioStationUiData\(0xEC536D31\) returned_hash=(0x[0-9a-f]+) out=(\S+)", l)
        if m:
            ui["get_ui_data_returned"]=m.group(1); ui["get_ui_data_out"]=m.group(2)
        if "list patch:" in l and "OK" in l:
            ui["list_patch"]="OK"
        if "STATION MATCH" in l:
            ui["station_match"]=True
    out["registration_and_ui"] = ui

    # gather trace maps ptr->(class,hash) globally
    ptr_class = {}
    for l in seg:
        m = re.search(r"ptr \+0x[0-9A-F]+ -> (0x[0-9a-f]+) in_image=\w+ class=(\d+) hash=(0x[0-9a-f]+)", l)
        if m:
            ptr_class[m.group(1)] = (int(m.group(2)), m.group(3))

    # parse blocks per tick: INITIAL and PERIODIC
    blocks = {}  # key (tick,label) -> dict
    cur = None
    for l in seg:
        m = re.match(r"(INITIAL|PERIODIC t=(\d+)s tick=(\d+)) (ours|control) full_object_begin", l)
        if m:
            if m.group(1)=="INITIAL": tick=0
            else: tick=int(m.group(3))
            cur = {"tick":tick,"label":m.group(4),"hex":{},"trace":{},"summary":None,"changed":None}
            blocks[(tick,m.group(4))] = cur
            continue
        m = re.match(r"(?:INITIAL|PERIODIC t=\d+s tick=\d+) (ours|control) \+0x([0-9A-F]{4}): ([0-9a-f]+)", l)
        if m and cur and m.group(1)==cur["label"]:
            cur["hex"][int(m.group(2),16)] = m.group(3)
            continue
        m = re.match(r"(?:INITIAL|PERIODIC t=\d+s tick=\d+) (ours|control) ptr \+0x([0-9A-F]+) -> (0x[0-9a-f]+) .*?class=(\d+) hash=(0x[0-9a-f]+)", l)
        if m and cur and m.group(1)==cur["label"]:
            cur["trace"][int(m.group(2),16)] = {"ptr":m.group(3),"class":int(m.group(4)),"hash":m.group(5)}
            continue
        m = re.match(r"(?:INITIAL|PERIODIC t=\d+s tick=\d+) (ours|control) nonzero_qwords=(\d+)/\d+ settings\(\+0x360\)=(0x[0-9a-f]+).*\+0x600=(0x[0-9a-f]+) \+0x60C=(0x[0-9a-f]+)", l)
        if m and cur and m.group(1)==cur["label"]:
            cur["summary"]={"nonzero_qwords":int(m.group(2)),"settings":m.group(3),"+0x600":m.group(4),"+0x60C":m.group(5)}
            continue
        m = re.match(r"PERIODIC t=\d+s tick=\d+ (ours|control) CHANGED fields (\d+) (.*)", l)
        if m and cur and m.group(1)==cur["label"]:
            cur["changed"]={"count":int(m.group(2)),"fields":m.group(3)}
            continue

    def build_bytes(block):
        b = bytearray(0x660)
        for off,hexs in block["hex"].items():
            raw = bytes.fromhex(hexs)
            b[off:off+len(raw)] = raw[:max(0,0x660-off)]
        return bytes(b)

    ticks = sorted({t for (t,lab) in blocks if t>0})
    stations = {}
    for label in ("ours","control"):
        per_tick = []
        prev_trace = {}
        init_blk = blocks.get((0,label))
        if init_blk:
            for off in (0x030,0x038,0x040,0x190,0x1A8):
                if off in init_blk["trace"]:
                    prev_trace[off] = init_blk["trace"][off]
        for t in ticks:
            blk = blocks.get((t,label))
            if not blk: continue
            b = build_bytes(blk)
            # resolve trace per offset (carry forward previous trace if dump qword same)
            trace = {}
            for off in (0x030,0x038,0x040,0x190,0x1A8):
                q = int.from_bytes(b[off:off+8],'little')
                tr = blk["trace"].get(off)
                if tr is None and off in prev_trace:
                    pt = prev_trace[off]
                    if int(pt["ptr"],16) == q:
                        tr = pt
                if tr is None and hex(q) in ptr_class:
                    c,h = ptr_class[hex(q)]
                    tr = {"ptr":hex(q),"class":c,"hash":h,"from":"global_map"}
                if tr is not None:
                    trace[off] = tr
                    prev_trace[off] = tr
                else:
                    trace[off] = {"ptr":hex(q),"class":None,"hash":None}
            # region 0x040..0x330
            region = b[0x040:0x330]
            nz_bytes = sum(1 for x in region if x)
            nz_qwords = sum(1 for i in range(0,len(region),8) if int.from_bytes(region[i:i+8],'little')!=0)
            nz_offsets = [0x040+i for i in range(0,len(region),8) if int.from_bytes(region[i:i+8],'little')!=0]
            # class-208 offsets anywhere among our tracked offsets
            c208 = [off for off in (0x030,0x038,0x040) if trace[off]["class"]==208]
            per_tick.append({
                "tick":t,"t":t*2,
                "offsets":{f"0x{off:03X}":{"ptr":trace[off]["ptr"],"class":trace[off]["class"],"hash":trace[off]["hash"]} for off in (0x030,0x038,0x040,0x190,0x1A8)},
                "class208_offsets":c208,
                "class13_at_1A8": trace[0x1A8]["class"]==13,
                "region_040_330":{"nonzero_bytes":nz_bytes,"nonzero_qwords":nz_qwords,"nonzero_qword_offsets":[hex(x) for x in nz_offsets]},
                "summary":blk["summary"],
            })
        # summarize
        c208_first = next((x["t"] for x in per_tick if x["class208_offsets"]), None)
        c208_first_by_off = {}
        for off in (0x030,0x038,0x040,0x190):
            key=f"0x{off:03X}"
            c208_first_by_off[key] = next((x["t"] for x in per_tick if x["offsets"][key]["class"]==208), None)
        c13_ticks = [x["t"] for x in per_tick if x["class13_at_1A8"]]
        # ranges of consecutive ticks
        ranges=[]
        for t in c13_ticks:
            if ranges and t == ranges[-1][1]+2: ranges[-1][1]=t
            else: ranges.append([t,t])
        region_counts = [x["region_040_330"]["nonzero_bytes"] for x in per_tick]
        stations[label] = {
            "ticks_captured": len(per_tick),
            "class208_first_t": c208_first,
            "class208_offsets_ever": sorted({o for x in per_tick for o in x["class208_offsets"]}),
            "class208_first_t_by_offset": c208_first_by_off,
            "class13_at_1A8_ticks_t": c13_ticks,
            "class13_at_1A8_ranges_t": ranges,
            "region_040_330_nonzero_bytes_min_max": [min(region_counts),max(region_counts)] if region_counts else None,
            "region_040_330_nonzero_bytes_first_last": [region_counts[0],region_counts[-1]] if region_counts else None,
            "counters_first_last": {
                "first": per_tick[0]["summary"] if per_tick else None,
                "last": per_tick[-1]["summary"] if per_tick else None,
            },
            "per_tick": per_tick,
        }
    out["stations"]=stations
    return out

res = {"schema":"station-dumps-analysis/1","session":30,"date":"2026-12-18",
       "status":"verified by running (probe log, read-only dumps); parsing verified offline",
       "source_log":{"path":"work/session30/capture/logs/konchelga-probe.log","sha256":None,"note":"first 6239 lines are byte-identical to round9/logs/konchelga-probe.log (sha256 1d22a767b1fed50d78b94975d74af5d1bdfe599ac3f5aa225526441bbd5acccb); lines 6240+ are the session-30 run appended by the same DLL"},
       "launches":[]}
import hashlib
res["source_log"]["sha256"]=hashlib.sha256(LOG.read_bytes()).hexdigest()
for seg,meta in zip(launches,META):
    res["launches"].append(parse_launch(seg,meta))

# compact summary print
for L in res["launches"]:
    print("== launch",L["launch"],L["pid"],L["session"],L["registration_and_ui"])
    for lab in ("ours","control"):
        s=L["stations"][lab]
        print("  ",lab,"ticks",s["ticks_captured"],"c208_first_t",s["class208_first_t"],"c208_offsets",s["class208_offsets_ever"],
              "c13_ranges",s["class13_at_1A8_ranges_t"],"region_nz",s["region_040_330_nonzero_bytes_min_max"],
              "counters",s["counters_first_last"]["first"],s["counters_first_last"]["last"])
outp = ROOT/"mods/konchelga radio/native/evidence/station-dumps-analysis.json"
outp.write_text(json.dumps(res, indent=2)+"\n", encoding="utf-8")
print("written",outp, outp.stat().st_size)
