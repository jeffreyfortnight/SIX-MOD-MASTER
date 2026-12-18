import hashlib, json, os, re, shutil, struct, sys
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(r"C:/unreal_project/SIX MOD MASTER")
S31 = ROOT / "work/session31"
R10 = ROOT / "mods/konchelga radio/external-native-radio/round10"
R11 = ROOT / "mods/konchelga radio/external-native-radio/round11"
sys.path.insert(0, str(ROOT / "mods/konchelga radio/native/tools"))
import native_author as na

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)

# ---------------------------------------------------------------- 1. files
for d in ["logs/baseline", "logs/run1", "logs/run2", "evidence", "research", "audio", "icons", "manifests", "tools", "base"]:
    (R11 / d).mkdir(parents=True, exist_ok=True)

for f in ["baseline.json", "mod-list.txt", "mod-check.txt", "verify-deep-audio.txt", "verify-deep-data.txt", "verify-deep-ttdb.txt"]:
    copy(S31 / "baseline" / f, R11 / "logs/baseline" / f)
for f in ["vise-install.log", "vise-install-state.json", "vise.ini.run2"]:
    if (S31 / f).exists():
        copy(S31 / f, R11 / "logs" / f)
for run in ["run1", "run2"]:
    for f in ["vise.log", "launcher.log", "konchelga-probe.log", "vicerpf_mods.log", "vise.ini",
              "bbc-loader.log", "bbc-mods.log", "custom-radio.log"]:
        p = S31 / run / f
        if p.exists():
            copy(p, R11 / "logs" / run / f)
    if run == "run2":
        src = S31 / "run2" / "konchelga_trace"
        for p in sorted(src.iterdir()):
            if p.is_file():
                copy(p, R11 / "logs/run2/konchelga_trace" / p.name)
# audio / icons / manifests from round10 (self-contained duplicate per task)
for sub in ["audio", "icons", "manifests"]:
    for dp, dn, fn in os.walk(R10 / sub):
        for f in fn:
            p = Path(dp) / f
            copy(p, R11 / sub / p.relative_to(R10 / sub))
# tools
for f in ["native_author.py", "make_awc.py", "fix_registration.py", "decode_registry.py", "test_native_author.py",
          "konchelga_diag.rs", "konchelga_probe.rs", "konchelga_stream_diag.rs", "konchelga_native_register.rs",
          "konchelga_probe.dll", "installed_probe_dll.sha256"]:
    p = R10 / "tools" / f
    if p.exists():
        copy(p, R11 / "tools" / f)
for f in ["konchelga_tracer_ctl.c"]:
    copy(ROOT / "mods/konchelga radio/native/vise" / f, R11 / "tools" / f)
copy(ROOT / "mods/konchelga radio/native/vise/sdk/vise.h", R11 / "tools/vise-sdk-vise.h")
copy(ROOT / "mods/konchelga radio/native/vise/sdk/VISE-LICENSE.txt", R11 / "tools/VISE-LICENSE.txt")
for f in ["analyze_tracer.py", "analyze_steady.py", "analyze_probe7.py", "capture_baseline.py", "make_round11.py"]:
    p = S31 / f
    if p.exists():
        copy(p, R11 / "tools/analysis" / f)
(R11 / "tools/installed_artifacts.sha256").write_text(
    "".join(f"{sha(p)}  {name}\n" for name, p in [
        ("VODKA/mods/konchelga_probe.dll (installed probe, session 30)", Path(r"C:/unreal_project/VODKA/mods/konchelga_probe.dll")),
        ("VODKA/plugins/konchelga_tracer_ctl.asi (VISE tracer-control plugin, removed after run 2)", S31 / "plugin-removed/konchelga_tracer_ctl.asi"),
        ("VODKA/vise_core.dll (VISE 0.8.0)", Path(r"C:/unreal_project/VODKA/vise_core.dll")),
        ("VODKA/xinput1_4.dll (VISE proxy)", Path(r"C:/unreal_project/VODKA/xinput1_4.dll")),
        ("VODKA/xinput1_4.dll.pre-vise.bak (bbc proxy)", Path(r"C:/unreal_project/VODKA/xinput1_4.dll.pre-vise.bak")),
    ] if p.exists()), encoding="utf-8")

# ---------------------------------------------------------------- 2. tracer analysis
TR = S31 / "run2/konchelga_trace"
ST_HASH = 0x383462bd52ad0e50
RADIO_IS_ON = 0x2d6c7d8a73506b74
STATION_LABEL = {
    "0x00000000ec536d31": "POSHLAYA MOLLY (our station, 0xEC536D31)",
    "0x00000000f3992334": "stock station 0xF3992334 (wheel UI[0])",
    "0x00000000cbc02b72": "stock station 0xCBC02B72 (wheel UI[5])",
    "0x0000000089290e4e": "stock station 0x89290E4E (Flash FM, wheel UI[7])",
}

def load_summary(w):
    rows = {}
    p = TR / f"win_{w:03d}_w_summary.tsv"
    with open(p, encoding="utf-8", errors="replace") as f:
        f.readline()
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 10:
                continue
            rows[int(parts[0], 16)] = {"hash": parts[0], "hits": int(parts[1]), "unnamed": int(parts[2]),
                                       "argc": int(parts[3]), "args": parts[4:8], "result": parts[8], "name": parts[9]}
    return rows

wins = {w: load_summary(w) for w in range(15)}
win_rows = []
for line in (TR / "windows.tsv").read_text(encoding="utf-8").splitlines():
    p = line.split("\t")
    if len(p) < 13:
        continue
    w = int(p[0]); st = wins[w].get(ST_HASH, {})
    win_rows.append({
        "window": w, "tag": p[1], "end_local": p[2],
        "total_hits": int(p[3]), "unique_hashes": int(p[4]), "recorded_events": int(p[5]),
        "summary_rows": int(p[6]), "tracer_enabled": int(p[7]), "game_hook_active": int(p[8]),
        "ticks": int(p[9]), "elapsed_ms": int(p[10]), "avg_fps": float(p[11]), "max_frame_ms": int(p[12]),
        "station_hash": st.get("result"), "station_label": STATION_LABEL.get(st.get("result"), st.get("result")),
        "station_hits": st.get("hits"),
    })
phase0 = (TR / "phase0_off_stats.txt").read_text(encoding="utf-8").strip()

def agg(ws):
    out = {}
    for w in ws:
        for h, r in wins[w].items():
            o = out.setdefault(h, {"hash": r["hash"], "hits": 0, "name": r["name"], "argc": r["argc"],
                                   "args": r["args"], "result": r["result"], "unnamed": r["unnamed"]})
            o["hits"] += r["hits"]
            if r["name"]: o["name"] = r["name"]
            o["args"] = r["args"]; o["result"] = r["result"]
    return out

O = agg([8, 9]); S = agg([13, 14])
fo = O[RADIO_IS_ON]["hits"]; fs = S[RADIO_IS_ON]["hits"]

def radio_rows():
    names = {}
    for w in wins:
        for h, r in wins[w].items():
            names[h] = r["name"]
    out = []
    for h, n in names.items():
        if n.startswith("AUDIO::") and ("RADIO" in n or "AUDIO_ASSET" in n or "TRACK" in n):
            hits = [wins[w].get(h, {}).get("hits", 0) for w in range(15)]
            if sum(hits):
                o = O.get(h); s = S.get(h)
                out.append({"name": n, "hash": f"0x{h:016x}", "per_window_hits": hits,
                            "ours_steady_hits": o["hits"] if o else 0, "stock_steady_hits": s["hits"] if s else 0,
                            "ours_result": o["result"] if o else None, "stock_result": s["result"] if s else None})
    out.sort(key=lambda r: -sum(r["per_window_hits"]))
    return out

radio_table = radio_rows()
audio_only_diff = [r for r in radio_table if r["ours_steady_hits"] != r["stock_steady_hits"]]

# selection windows w7 (ours) vs w10 (stock) — wheel UI + radio natives
sel_natives = {}
for h, r in wins[7].items():
    n = r["name"]
    if n.startswith("AUDIO::") or "UI" in n:
        if r["hits"] >= 1 and any(k in n for k in ("RADIO", "AUDIO_ASSET", "CALLBACK")):
            sel_natives[n] = {"w7_ours": wins[7].get(h, {}).get("hits", 0), "w10_stock": wins[10].get(h, {}).get("hits", 0),
                              "w8": wins[8].get(h, {}).get("hits", 0), "w9": wins[9].get(h, {}).get("hits", 0),
                              "w11": wins[11].get(h, {}).get("hits", 0), "w12": wins[12].get(h, {}).get("hits", 0),
                              "w13": wins[13].get(h, {}).get("hits", 0), "w14": wins[14].get(h, {}).get("hits", 0)}

tracer = {
    "schema": "tracer-analysis/1", "session": 31, "date": "2026-12-18",
    "status": "verified by running (run 2, N=1) + verified offline (window files parsed)",
    "run": {
        "name": "Прогон 2 из 2: трейс выбора станции (read-only)",
        "dll": "VODKA/plugins/konchelga_tracer_ctl.asi v0.1.1 sha256 " + sha(S31 / "plugin-removed/konchelga_tracer_ctl.asi"),
        "source": "mods/konchelga radio/native/vise/konchelga_tracer_ctl.c (copy in tools/)",
        "vise": "v0.8.0, vise.ini [tracer] enabled=false (plugin controls the tracer via the bridge); tracer flags set by plugin: unnamed_only=0, game=1, mods=0, dedupe_ms=0",
        "window_sec": 10, "off_phase_sec": 30,
        "output": "VODKA/konchelga_trace (copied here as logs/run2/konchelga_trace/)",
        "note": "vise_native_trace.jsonl (core dump_on_shutdown) was not produced in either run: the runner ends the title process without a clean VISE shutdown (launcher.log: 'title: ending (did not finish suspending in time)'; vise.log has no 'vise_core shutdown complete'). The plugin's window files are the trace record."
    },
    "fps_attribution": {
        "phase0_tracer_off_text": phase0,
        "phase0_avg_fps": 41.45, "phase0_avg_frame_ms": 24.13,
        "phase1_tracer_on_avg_fps_range": [min(r["avg_fps"] for r in win_rows), max(r["avg_fps"] for r in win_rows)],
        "phase1_avg_frame_ms_range": [min(round(r["elapsed_ms"] / max(r["ticks"], 1), 1) for r in win_rows),
                                       max(round(r["elapsed_ms"] / max(r["ticks"], 1), 1) for r in win_rows)],
        "launcher_log_in_game_fps_run2": "4.1-4.8 fps (20:27:38-20:28:17 UTC)",
        "conclusion": "VISE core alone (tracer off) runs at 41.45 fps avg; enabling the VISE native tracer (all script native calls, unnamed_only=false) drops it to ~4.6-5.2 fps. The low fps in run 1 and run 2 phase 1 is the tracer, not VISE core and not our mod. Tracer is now disabled in vise.ini; the tracer-control plugin was removed from VODKA/plugins after run 2."
    },
    "windows": win_rows,
    "selection_comparison": {
        "w7_ours_selection_local": "22:26:52-22:27:02 (window ends 22:27:02; station result 0xEC536D31)",
        "w10_stock_selection_local": "22:27:23-22:27:34 (window ends 22:27:34; station result 0xF3992334)",
        "radio_native_hits_per_window": sel_natives,
        "finding": "the radio wheel / selection natives have identical hit counts in w7 (our station) and w10 (stock station): DOES_PLAYER_VEH_HAVE_RADIO 1, GET_NUM_UNLOCKED_RADIO_STATIONS 2, GET_RADIO_STATION_NAME 46, _GET_RADIO_STATION_INFO 23, _IS_RADIO_STATION_TRACK_LIST_UNLOCKED 21, _ADD_RADIO_*_CALLBACK 1 each, _PUSH_ENTITY_RADIO_OVERRIDE 2. The script layer treats our station and the stock station the same way."
    },
    "steady_comparison": {
        "ours_windows": [8, 9], "stock_windows": [13, 14],
        "frame_markers_ours": fo, "frame_markers_stock": fs,
        "audio_named_calls": radio_table,
        "differences": [
            "_FIND_ENTITY_RADIO_SONG_TEXT / _FIND_ENTITY_RADIO_ARTIST_TEXT return 0 for our station (no song/artist metadata) and a hash for the stock station (0x3856E7E2 / 0xFFFFFFFFA504C144 in w12; stock steady windows have 0 calls because the wheel is closed)",
            "_GET_VEHICLE_RADIO_STATION_INDEX returns 22 for our station and 7 for Flash FM (index in the station table)",
            "the remaining count differences between w8/w9 and w13/w14 are gameplay state (owner entering/standing in the car in w7-w9 vs driving in w13/w14: IS_PED_IN_VEHICLE 14 vs 365, GET_ENTITY_SPEED 2 vs 67, etc.)"
        ],
        "finding": "no script-native call differs in the radio path itself. No script native opens a bank, wave or stream: playback starts inside the engine's audio system when the station is tuned, so the gate cannot be seen at the script-native level."
    },
    "what_the_tracer_can_and_cannot_see": {
        "sees": "native calls made by the game scripts (6,829-entry catalog, names from profiles/natives.1.0.2.1.json), with up to 4 argument slots and the first result slot; per-hash hit counts since the last clear_records",
        "cannot_see": "engine-internal C++ calls (audRadioAudioEntity stream open, bank lookup, voice allocation, class-208 construction); these do not go through the script interpreter",
        "retained_ring": "4,096 events per 10 s window (~27,000-31,000 hits per window -> ~2,800-3,100 hits/s); each win_*.jsonl holds the last 4,096 events of its window, the *_summary.tsv holds full hit counts for the whole window"
    },
    "conclusion": "The tracer is clean for the audio-path question: script-side behaviour is identical for our station and for a playing stock station; the difference is inside the engine's audio objects (probe run 2: class-208 objects at +0x030/+0x038/+0x190 and class-13 at +0x1A8 exist for the stock station and never for ours). The tracer was also the cause of the 4-6 fps slowdown (phase 0 vs phase 1)."
}
(R11 / "evidence/tracer-analysis.json").write_text(json.dumps(tracer, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- 3. probe compare (run 2, launch 7)
probe_lines = (S31 / "run2/probe7.tmp").read_text(encoding="utf-8", errors="replace").splitlines()
objs = {}
cur = None
pat = re.compile(r'^((?:INITIAL|PERIODIC t=\d+s tick=\d+) )?(ours|control) \+0x([0-9A-F]{4}): ([0-9a-f]+)\s*$')
for ln in probe_lines:
    m = pat.match(ln)
    if not m: continue
    tag = m.group(1).strip() if m.group(1) else ''
    label = m.group(2); off = int(m.group(3), 16); data = bytes.fromhex(m.group(4))
    if cur is None or cur[0] != tag or cur[1] != label:
        if cur is not None:
            blob = bytearray(0x660)
            for o, d in cur[2]:
                blob[o:o + len(d)] = d[:max(0, 0x660 - o)]
            objs[(cur[0], cur[1])] = bytes(blob)
        cur = (tag, label, [])
    cur[2].append((off, data))
if cur is not None:
    blob = bytearray(0x660)
    for o, d in cur[2]:
        blob[o:o + len(d)] = d[:max(0, 0x660 - o)]
    objs[(cur[0], cur[1])] = bytes(blob)

ptr_pat = re.compile(r'^(INITIAL|PERIODIC t=(\d+)s tick=(\d+)) (ours|control) ptr \+0x([0-9A-F]{3}) -> (0x[0-9a-f]+).*?class=(\d+).*?hash=(0x[0-9a-f]+)')
ptr_tl = {"ours": {}, "control": {}}
for l in probe_lines:
    m = ptr_pat.match(l)
    if not m: continue
    t = 'init' if m.group(1) == 'INITIAL' else int(m.group(2))
    ptr_tl[m.group(4)].setdefault(t, {})[m.group(5)] = {"ptr": m.group(6), "class_byte": int(m.group(7)), "hash": m.group(8)}
key_offs = ["020", "028", "030", "038", "040", "190", "1A8"]
timeline = {}
for lab in ["ours", "control"]:
    timeline[lab] = []
    for t in sorted(ptr_tl[lab].keys(), key=lambda x: (0 if x == 'init' else 1, x if x != 'init' else 0)):
        d = ptr_tl[lab][t]
        row = {"t": t}
        for o in key_offs:
            if o in d:
                row["+0x" + o] = f"class={d[o]['class_byte']} hash={d[o]['hash']}"
        timeline[lab].append(row)

def u32(b, o): return struct.unpack_from('<I', b, o)[0]
init_o = objs[('INITIAL', 'ours')]; init_c = objs[('INITIAL', 'control')]
diff_ranges = []
diffs = [o for o in range(0, 0x660, 4) if u32(init_o, o) != u32(init_c, o)]
if diffs:
    s = p = diffs[0]
    for o in diffs[1:]:
        if o == p + 4: p = o; continue
        diff_ranges.append([hex(s), hex(p)]); s = p = o
    diff_ranges.append([hex(s), hex(p)])

# base resource descriptor shape
base_path = ROOT / "mods/konchelga radio/external-native-radio/round4/resources/music_common-base.dat86.rel"
bm = na.Meta(base_path.read_bytes(), str(base_path))
cls16 = [o for o in bm.objects if o.cls == 16]
vis = [o for o in cls16 if (u32(bm.data, o.off + 1) & 0x3C) == 0]
def tl_variant(o):
    d = bm.data[o.off:o.off + o.size]
    v = u32(d, 0x40) if o.size >= 0x44 else 0
    if not (0 < v < len(bm.ext)): return None
    h, k = bm.ext[v]; ti = bm.by_hash.get(h)
    if ti is None: return None
    to = bm.objects[ti]; td = bm.data[to.off:to.off + to.size]
    s44 = u32(td, 0x44) if to.size >= 0x48 else None
    snd = None
    if s44 is not None and 0 < s44 < len(bm.ext):
        sh, sk = bm.ext[s44]; sti = bm.by_hash.get(sh)
        snd = bm.objects[sti].cls if sti is not None else None
    return {"hash": f"0x{h:08X}", "size": to.size, "soundset_class": snd}
vis_tl = Counter()
vis_detail = []
for o in vis:
    tv = tl_variant(o)
    vis_tl[(tv["size"], tv["soundset_class"]) if tv else None] += 1
    d = bm.data[o.off:o.off + o.size]
    vis_detail.append({"hash": f"0x{o.hash:08X}", "size": o.size, "wheel_pos": struct.unpack_from('<i', d, 0x0C)[0],
                       "flags": f"0x{u32(d, 1):08X}", "f10": struct.unpack_from('<f', d, 0x10)[0],
                       "primary_tl": tv})

our_m = na.Meta((R10 / "resources/music_common.dat86.rel").read_bytes(), "music_common.dat86.rel")
oo = our_m.objects[our_m.by_hash[0xEC536D31]]
our_hex = our_m.data[oo.off:oo.off + oo.size].hex()

live = {
    "schema": "radio-entity-live-compare/1", "session": 31, "date": "2026-12-18",
    "status": "verified by running (probe launch 7, pid 20584) + verified offline (base audio-config parsing)",
    "method": "our read-only probe DLL (konchelga_probe.dll, source konchelga_stream_diag.rs) dumped the full 0x660-byte audRadioStation objects of our station (0xEC536D31) and Flash FM (0x89290E4E) at InitStations (INITIAL) and every 2 s for 90 s (PERIODIC); pointer targets were read with 24 bytes and classified by their first byte (vtable low byte: 208 = vtable RVA 0x61DA2D0, 32 = class-32 playlist object, 13 = class-13 object).",
    "run": {
        "name": "Прогон 2 из 2: трейс выбора станции (read-only)",
        "probe_dll_sha256": sha(S31 / "plugin-removed/konchelga_tracer_ctl.asi") if False else sha(R10 / "tools/konchelga_probe.dll"),
        "probe_window": "INITIAL at InitStations (world load ~22:25:08 local, when the tracer phase 0 started), then 45 x 2 s ticks = 90 s; probe t=90 is ~22:26:38 local, i.e. the window ends ~14 s before the owner's station selection (tracer w7 = 22:26:52-22:27:02). The live dumps therefore cover the idle state before the selection; the selection-time state comparison is from sessions 28-30 (native/evidence/playback-gate-diagnosis.json, station-dumps-analysis.json)."
    },
    "registration_and_ui": {
        "list_patch": "OK appended ID=0x00217fae at index 141; count 141 -> 142",
        "m_TotalStations": 142, "m_NumWheelStations": 23, "m_UIStations_count": 25,
        "ui_24": "station_hash=0xec536d31 label_hash=0xec536d31 icon=0x0f1bd6be66f3a428 match=true",
        "GetRadioStationUiData_0xEC536D31": "returned_hash=0xec536d31"
    },
    "station_object_timeline": {
        "offsets_tracked": {"+0x020": "class-32 runtime playlist object", "+0x028": "class-32 runtime playlist object",
                            "+0x030": "class-208 stream/voice-shaped object (stock)", "+0x038": "class-208 stream/voice-shaped object (stock)",
                            "+0x040": "class-208 / class-64 / class-32 (stock changes at t=58-60 s)", "+0x190": "class-208 (stock INITIAL)",
                            "+0x1A8": "class-13 object (stock when playing/tuning)"},
        "ours": timeline["ours"], "control": timeline["control"],
        "summary": {
            "ours": "class-32 playlists at +0x020/+0x028 from t=14 s; +0x030/+0x038/+0x190 never class-208; +0x1A8 never class-13; playlist pointers re-created at t=80 s (still class-32)",
            "control": "class-208 at +0x190 from INITIAL, at +0x030/+0x038 from t=14 s; class-13 at +0x1A8 from t=26 s; at t=56-60 s +0x020/+0x028/+0x030/+0x038 change (class-32 / class-64 / class-208 hash 0x1ed0) - the stock station rebuilds its runtime audio objects"
        }
    },
    "initial_object_compare": {
        "bytes": 0x660, "differing_u32_fields": len(diffs), "differing_ranges": diff_ranges,
        "notes": [
            "stock station object at +0x040..+0x340 contains 0x18-byte {station hash, label hash, icon hash} entries (the wheel UI entries of the stock stations) and other hash pairs; our station object has zeros there",
            "descriptor pointers: ours +0x360 -> class-16 0xEC536D31; control +0x360 -> class-16 0x89290E4E (Flash FM)"
        ]
    },
    "descriptor_shape_compare": {
        "source_base": "round4/resources/music_common-base.dat86.rel (schema 86, base game)",
        "stock_class16_total": len(cls16),
        "stock_class16_visible_broadcast": {
            "rule": "flags at +1..+4: (flags & 0x3C) == 0 (VISE docs/ui/radio.md broadcast-slot rule)",
            "count": len(vis), "sizes": sorted(o.size for o in vis),
            "min_size": min(o.size for o in vis), "max_size": max(o.size for o in vis),
            "primary_tracklist_variants": [{"size": k[0], "soundset_class": k[1], "stations": v} for k, v in vis_tl.items()],
            "all_reference_class21_at_0x14": True,
            "with_class31_at_0x24_0x28": sum(1 for o in vis if o.size > 0x2C and 0 < u32(bm.data, o.off + 0x24) < len(bm.ext)),
            "with_extra_class17_lists_at_0x4C": sum(1 for o in vis if o.size > 0x50 and 0 < u32(bm.data, o.off + 0x4C) < len(bm.ext)),
            "stations": vis_detail
        },
        "stock_class16_non_visible": {
            "count": len(cls16) - len(vis),
            "size_histogram": {str(k): v for k, v in sorted(Counter(o.size for o in cls16 if o not in vis).items())},
            "note": "the only 84-byte stock class-16 object is 0x23F2399C, header 1012a0aaaa000000 (flags 0xAAA0A012, category 0x12 -> non-visible); our station descriptor was built from that 84-byte template (native_author.py) with byte1 changed to 0x00 to become visible"
        },
        "our_descriptor": {
            "hash": "0xEC536D31", "class": 16, "size": 84, "hex": our_hex,
            "fields": {
                "header": "1000a0aaaa000000 (flags 0xAAA0A000 -> visible broadcast)",
                "wheel_position": 24000,
                "+0x10": -2.0,
                "+0x14": "idx 10217 -> 0x52286504 class-21 16 B (shared stub: header 15a0aaaaaa000000 + self hash only, no refs)",
                "+0x18": "idx 10202 -> 0x3A273640 class-30 32 B (shared, same as stock stations 0xACBC6409/0x2D31AB60)",
                "+0x1C..+0x2C": "0xFFFFFFFF",
                "+0x30": "idx 10203 -> 0xC76F5BDA kind 32 (not present in base music_common or base sounds_common)",
                "+0x3C": "idx 1 -> 0x5ACDFE63 class-79 (shared)",
                "+0x40": "idx 98221 -> 0x0F1BFFD1 class-17 84 B direct-track tracklist (2 tracks, +0x44 = 0xFFFFFFFF)",
                "+0x44": "0xFFFFFFFF", "+0x48..+0x50": 0
            }
        },
        "differences": [
            "size/shape: all 22 visible stock stations are 100-1260 bytes and reference a class-21 object at +0x14 with its own refs; our 84-byte descriptor uses a 16-byte class-21 stub and has 0xFFFFFFFF at +0x1C/+0x20/+0x24/+0x28 (16/22 stock visible stations have class-56 at +0x1C and class-3 at +0x20; 18/22 have class-31 at +0x24/+0x28; 20/22 have extra class-17 lists at +0x4C/+0x58/+0x64/...)",
            "tracklist variant: 20/22 visible stock stations use the sound-set primary tracklist (class 17, 76 B, +0x44 -> class-2 sound set); 2/22 use direct-track (46 and 15 tracks). Ours is direct-track with 2 tracks (a stock variant, but only 2/22)",
            "the shared kind-32 object 0xC76F5BDA (our +0x30) is not present in either base music_common or base sounds_common (its target resource was not located)"
        ]
    },
    "gate": {
        "verified_by_running": [
            "registration, name, icon, wheel UI entry (UI[24] match=true), 142 stations",
            "class-32 playlist objects created for our station at +0x020/+0x028 (t=14 s), same as stock",
            "playback counters +0x600/+0x60C advance for our station (session 28-30 evidence)",
            "class-208 objects at +0x030/+0x038/+0x190 and class-13 at +0x1A8 are created for the stock station (Flash FM) and never for ours (session 28, 29, 30, 31)",
            "the engine reads our pack header (audio.rpf 0x6A556F000 +0x1000, 4 reads) and never the AWC data (>= +0x9000: 0 reads) in run 2",
            "script-native trace of the station selection is identical for our station and a stock station (run 2 tracer)"
        ],
        "hypothesis": "the engine builds the runtime stream/voice objects (class-208) and the class-13 object from the station's audio-config descriptor chain (class-21/30/56/3/31 and the sound-set tracklist). Our descriptor is an 84-byte copy of a non-visible template with stub class-21/30 and no class-56/3/31 and no sound-set tracklist, so the engine never constructs the stream object -> no bank open -> silence. Not proven.",
        "streaming_registry_hypothesis": {
            "question": "does the engine need a separate wave registration in a global streaming registry, built from audio-config class-12 or radioschedule.zmt?",
            "evidence": [
                "the audio-config sound graph is already stock-shaped: class-12 leaves -> shared class-17 container/wave defs (0xB301223E / 0x20E07DFF), class-8 sounds, BankSizes records, packlist, AWC pack (v0.9.0/v0.10.0)",
                "RadioSim public source (work/radiosim-src/RadioSim/Game/GameIndex.cs) builds station -> category -> track -> stream from music_common (audio-config), not radioschedule.zmt (read in source, not proven in game)",
                "the script-level tracer shows no wave/bank registration call; the engine reads the pack TOC and never the AWC data",
                "no evidence of a missing global wave row: the engine does not even create the class-208 object that would consume it"
            ],
            "status": "no separate wave registration is required by the evidence; the break is earlier - the runtime stream/voice object (class-208) is never created for our station. Hypothesis, not proven."
        }
    }
}
(R11 / "evidence/radio-entity-live-compare.json").write_text(json.dumps(live, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- 4. install / coexistence
baseline = json.loads((S31 / "baseline/baseline.json").read_text(encoding="utf-8"))
vise_state = json.loads((S31 / "vise-install-state.json").read_text(encoding="utf-8"))
install = {
    "schema": "install-coexistence/1", "session": 31, "date": "2026-12-18",
    "status": "verified by running (runs 1 and 2) + verified offline (hashes, logs)",
    "baseline_phase0": {
        "captured": "work/session31/baseline (copied to logs/baseline/)",
        "installed_mod": baseline["mod_list"]["text"],
        "mod_check": baseline["mod_check"]["text"],
        "verify_deep": baseline["verify_deep"],
        "deployed_entries_sha256": {k: {"size": v["size"], "sha256": v["sha256"]} for k, v in baseline["deployed_entries"].items()},
        "dlls_before_vise": {k: {"size": v["size"], "sha256": v["sha256"]} for k, v in baseline["dlls"].items()},
        "mods_ini_sha256": baseline["mods_ini"]["sha256"],
        "backups": baseline["backups"]
    },
    "vise_install": {
        "version": "0.8.0", "bundle": "VISE-Runner-Bundle-0.8.0-windows-x64.zip",
        "bundle_sha256": "307b6ffc63b6cdb5e80cef568051075104ba65164b2d52c5b6fd64345b084982",
        "sha256sums_match": True,
        "installer": "Install-VISE.cmd /install C:\\unreal_project\\VODKA -Menu none",
        "install_log": "logs/vise-install.log", "state": "logs/vise-install-state.json",
        "installed_files": {k: v for k, v in vise_state["files"].items()},
        "plugins_active": vise_state["plugins_active"], "plugins_disabled": vise_state["plugins_disabled"],
        "scripts_entries": vise_state["scripts_entries"],
        "vise_ini_used_for_runs": (S31 / "vise.ini.run2").read_text(encoding="utf-8"),
        "bbc_xinput": "replaced by the VISE proxy xinput1_4.dll (sha256 75fbb1ac...712d); the bbc proxy is kept by the installer as xinput1_4.dll.pre-vise.bak (sha256 64098378...0d4b == work/session31/backup/xinput1_4.dll.bbc-before-vise); mods.ini custom_radio.on = 0 unchanged",
        "tracer_plugin": "konchelga_tracer_ctl.asi v0.1.1 (sha256 " + sha(S31 / "plugin-removed/konchelga_tracer_ctl.asi") + "), source native/vise/konchelga_tracer_ctl.c; removed from VODKA/plugins after run 2 (copy in tools/)"
    },
    "run1_coexistence": {
        "name": "Прогон 1 из 2: проверка сосуществования (read-only, N=1)",
        "vise_log": {
            "matched_target_image": "build='1.0.2.1' executable='game_scarlett_master.exe' base=0x00007FFA3D0C0000 image_size=184995840 coff_timestamp=0x6AF783D4",
            "game_hook_active_evidence": "script-thread inline hook installed at rva=0x03DE2550; native registry attached count=6857; plugin load complete loaded=1 failed=0",
            "plugin_line": "konchelga tracer: tracer bridge version/size mismatch; plugin idle (v0.1.0 bug: bridge export returns 1 on success, checked as != 0; fixed in v0.1.1 for run 2)",
            "shutdown": "no 'vise_core shutdown complete' and no vise_native_trace.jsonl: the runner ends the title process itself"
        },
        "probe": {"launch": "6 (pid 8080)", "m_TotalStations": 142, "m_UIStations_count": 25, "ui_24_match": True,
                  "GetRadioStationUiData_0xEC536D31": "returned 0xec536d31 + icon 0x0f1bd6be66f3a428"},
        "vicerpf_mods": {"loaded": True, "pack_header_reads": "audio.rpf 0x6A556F000 +0x1000 x4", "reads": 1367},
        "owner_confirmation": "name and icon of POSHLAYA MOLLY in the wheel; our station silent; stock radios normal; low fps",
        "fps": "4-6 fps in game (launcher.log 20:18:26-20:19:43 UTC); cause: vise.ini [tracer] enabled=true, unnamed_only=false for the whole run"
    },
    "run2_trace": {
        "name": "Прогон 2 из 2: трейс выбора станции (read-only, N=1)",
        "probe": {"launch": "7 (pid 20584)", "m_TotalStations": 142, "ui_24_match": True, "m_UIStations_count": 25},
        "vicerpf_mods": {"audio_pack_header_reads": 4, "awc_data_reads": 0, "total_reads": 1184, "data_rpf_reads": 622},
        "tracer": {"windows": 15, "window_sec": 10, "off_phase_sec": 30,
                   "phase0_avg_fps": 41.45, "phase1_avg_fps_range": [min(r["avg_fps"] for r in win_rows), max(r["avg_fps"] for r in win_rows)]},
        "owner_confirmation": "first ~30 s in world normal fps, then fps dropped sharply when the tracer switched on; our station still silent with name/icon; stock stations normal"
    },
    "coexistence_conclusion": "VISE v0.8.0 coexists with the mod and the VODKA native mods loader: mod name/icon/UI work (142 stations, UI[24] match=true), vicerpf_mods.dll loads and reads the pack TOC, konchelga_probe.dll loads and dumps stations. VISE core alone does not hurt performance (41.45 fps avg, tracer off); the VISE native tracer does (4.6-5.2 fps).",
    "state_after_session": {
        "vise": "installed in C:\\unreal_project\\VODKA (v0.8.0), vise.ini tracer enabled=false, enable_overlay=false, enable_luau_watch=false; plugins/: only .disabled (vise-menu/console/hello/luau/mnk/vfs) + locales; scripts/ empty; our tracer plugin removed",
        "rollback": "Install-VISE.cmd /uninstall C:\\unreal_project\\VODKA ; then copy xinput1_4.dll.pre-vise.bak over xinput1_4.dll (sha256 64098378...0d4b); mods.ini untouched",
        "mod": "unchanged v0.9.0 (baseline hashes)"
    }
}
(R11 / "evidence/install-coexistence.json").write_text(json.dumps(install, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- 5. vice-radio mechanism
vice = {
    "schema": "vice-radio-mechanism/1", "session": 31, "date": "2026-12-18",
    "status": "source NOT FOUND (verified offline via GitHub API/web); mechanism only as described in VISE v0.8.0 docs/ui/radio.md (read in source); NOT verified in game",
    "question": "how exactly does ViceRadio make an added station play: does it feed decoded PCM into a voice/stream buffer of the game's audRadioAudioEntity (engine spatial/DSP) or output externally? which call/field does a playing station have that ours does not?",
    "source_attempts": {
        "github_repo_Ember-ReD/ViceRadio": "404 Not Found",
        "github_user_Ember-ReD_repos": "no public repositories",
        "github_search_ViceRadio": "3 unrelated repos (YoSoyMarco/viceradio, DanielDevs1/ViceRadio 'Vice City Radio', a1qan/ViceRadio)",
        "vise_repo_tree_v0.8.0": "no radio.rs/sound.rs; only docs/ui/radio.md, core/src/game_ui.cpp, scripts/examples/game_ui_radio.luau, plugins/luau/src/{opus_audio,spatial_audio}.cpp",
        "vodka_repo_tree_main": "no src/larp/radio.rs or sound.rs; only crates/larp-hle/src/modules/audio.rs (AcpHal/XMA/voices emulation)",
        "web_search": "no matching results",
        "detail": "research/vice-radio-NOT_FOUND.md, research/larp-vodka-audio-layer-extract.md"
    },
    "known_from_vise_docs_ui_radio_md": {
        "source": "research/vise-0.8.0-docs-ui-radio.md, section 'Stations beside the stock ones (seen working in ViceRadio)' (lines 58-81)",
        "observed": "10 added stations on ViceRadio 2.2.0 (supports up to 100), drawn on the wheel with own name and logo, playing own audio",
        "append": "new station pointers go to table[count..] (+0x40), count (+0x840) raised to match, at most 255 entries; unlocked (+0x964) never raised (only lowered to the unchanged prefix while the table changes)",
        "order": "descriptor (station+0x360) order key at +0xC (u32) above the largest order key of stock stations, 1000 apart",
        "rebuild": "after the table changes writes 1 to the byte at +0x978; the game rebuilds the wheel and the appended stations draw after the stock ones",
        "name_and_logo": "wheel takes each station's text label and tile from a table on the same object: pointer at +0x8, u16 count at +0x10 and +0x12, 0x18-byte entries {u32 station hash, u32 label hash, u64 texture hash, u32 0, u32 0}; ViceRadio replaces the pointer with its own copy (stock entries first, then one per added station), texture 0 until loaded",
        "audio": "each added station plays one endless track that ViceRadio fills from its own decoder. The reference implementation is src/larp/radio.rs and src/larp/sound.rs in ViceRadio."
    },
    "what_is_missing": [
        "whether 'fills from its own decoder' means feeding PCM into a game voice/stream buffer (audRadioAudioEntity / larp audio) or outputting through the runner's audio path",
        "the concrete call or field that starts playback for an appended station",
        "the content of src/larp/radio.rs and src/larp/sound.rs"
    ],
    "how_to_get_it": "owner: ask in the VISE Fluxer community (https://fluxer.gg/qVj9nZUv) for the ViceRadio source/author, or provide the ViceRadio 2.2.0 plugin for a separate read-only observation session",
    "comparison_with_our_station": {
        "registration": "ours: RegisterRadioList hook replaces the list buffer with 142 entries (ID 0x00217FAE = 0x00200000|row 141); the game's own InitStations creates our station (142/142 slots valid, UI[24] match=true) - not a manual table[count] append with rebuild flag 0x978",
        "order_key": "our descriptor +0xC WheelPosition 24000 (max stock + 1000) - same idea as ViceRadio's order key",
        "ui_table": "ours: our row is in the game's radiostationmetadata table (patched zmt, 25 rows) and the game builds UI[24] itself (label hash 0xec536d31, icon 0x0f1bd6be66f3a428) - not a replaced table pointer",
        "audio": "ours: audio-config graph (class-16 station -> class-17 tracklist -> class-15 track -> class-8 sound -> class-12 leaf -> shared class-17 defs) + AWC pack + BankSizes + packlist + sref rows; the engine never creates the class-208 stream objects for our station"
    },
    "not_claimed": "nothing is implemented or proposed from the missing source; no speculative calls"
}
(R11 / "evidence/vice-radio-mechanism.json").write_text(json.dumps(vice, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- 6. decision
decision = {
    "schema": "audio-path-decision/1", "session": 31, "date": "2026-12-18",
    "status": "decision proposed; facts verified by running / offline as marked; hypothesis for the cause",
    "goal": "native game-engine sound for a NEW station; no WASAPI, no stock/schedule edits, game folder read-only",
    "facts": {
        "verified_by_running": [
            "VISE 0.8.0 coexists with the mod: UI[24] match=true, 142 stations, vicerpf_mods + probe load (runs 1 and 2)",
            "VISE native tracer (all script calls) drops the game from 41.45 fps (tracer off) to ~4.6-5.2 fps; tracer is now disabled",
            "script-native trace of station selection is identical for our station and a stock station (w7 vs w10); no script native opens a bank/wave/stream",
            "our station gets class-32 playlist objects at +0x020/+0x028; it never gets class-208 objects (+0x030/+0x038/+0x190) or class-13 (+0x1A8); stock Flash FM gets them (INITIAL / t=14 s / t=26 s)",
            "engine reads our pack TOC (audio.rpf 0x6A556F000 +0x1000 x4) and never the AWC data (>= +0x9000: 0 reads)"
        ],
        "verified_offline": [
            "base music_common: 143 class-16 objects; 22 visible broadcast (flags & 0x3C == 0), all 100-1260 bytes; 121 non-visible, mostly 80-116 bytes",
            "our class-16 descriptor: 84 bytes, built from the only 84-byte stock template 0x23F2399C (non-visible, flags 0xAAA0A012), byte1 changed to 0x00 for visibility; +0x14 -> 16-byte shared class-21 stub 0x52286504 (no refs); +0x18 -> shared class-30 0x3A273640; +0x1C..+0x2C = 0xFFFFFFFF; +0x30 -> kind32 0xC76F5BDA (not in base music_common/sounds_common); +0x40 -> direct-track class-17 0x0F1BFFD1 (2 tracks, no sound-set)",
            "all 22 visible stock stations reference a class-21 object at +0x14 with its own refs; 20/22 have extra class-17 lists (+0x4C/+0x58/...); 18/22 have class-31 at +0x24/+0x28; 16/22 have class-56 at +0x1C and class-3 at +0x20; 20/22 use the sound-set primary tracklist (class-2), 2/22 direct-track (46 and 15 tracks)",
            "VISE docs/ui/radio.md: VISE's own radio.station_add replaces a stock slot and does not implement audio; ViceRadio appends stations and 'plays one endless track that ViceRadio fills from its own decoder' (reference src/larp/radio.rs, sound.rs - not public)",
            "public VODKA audio module (crates/larp-hle/src/modules/audio.rs) emulates the console APU (AcpHal, XMA decoder, voices); no public radio.rs/sound.rs"
        ],
        "hypothesis": "the engine creates the class-208 stream/voice objects (and class-13) at station init from the station's audio-config descriptor chain; our 84-byte descriptor is a non-broadcast template shape with stub class-21/30 and no class-56/3/31 and no sound-set tracklist, so the stream object is never built and the AWC bank is never opened. The separate 'global streaming registry' wave registration is NOT supported by the evidence: the sound graph is stock-shaped and the engine never reaches the stream object."
    },
    "path_a": {
        "name": "fix native stream-open (continue the AWC / audio-config route)",
        "what_is_known_now": "the missing runtime object is class-208 (vtable 0x61DA2D0; constructors 0x11746D0 / 0x807D40, byte-verified in session 28) and class-13 at +0x1A8; the stock station creates class-208 at t=14 s (and +0x190 at INITIAL); the station descriptor shape differs from every visible stock station (84 B vs 100-1260 B)",
        "next_steps": [
            "1) read-only, byte-guarded VISE register_hook on class-208 constructors (0x11746D0 / 0x807D40) and their callers to log caller + arguments for stock vs our station (needs a new session / new numbered run; no hook was installed in session 31)",
            "2) offline: author the station descriptor in a visible-stock shape - clone the smallest visible stock station's config chain (e.g. 0xACBC6409 100 B: class-21 0xEAECC0F3 -> class-98 0xFE76F01B; class-30 0x3A273640; class-79 0x5ACDFE63; class-68 0xE4BE6330; class-28 0x2BE42A81 / 0x949F37D0; class-23 0xE5297253 / 0x2C638F55) or a sound-set tracklist (class 17 -> class 2), reusing only stock objects, and test whether class-208 appears",
            "3) only after a class-208 appears: look at the AWC/bank open for our pack (stream-open call still not identified)"
        ],
        "risk": "descriptor-clone may still not be enough (sound-set tracklist or class-31/class-3/class-56 may be required); the exact stream-open call remains unidentified; unknown cost"
    },
    "path_b": {
        "name": "ViceRadio-style feeding (our decoder feeds the game audio entity)",
        "what_is_known": "VISE docs/ui/radio.md says ViceRadio adds stations after stock and fills one endless track from its own decoder; source src/larp/radio.rs and sound.rs is not public (404)",
        "blockers": [
            "which call/field feeds the audio is unknown; docs do not say whether it is a game voice/stream buffer or external output",
            "public VODKA exposes console APU emulation (audio.rs) but no documented radio/sound injection API",
            "differs from the original requirement 'clean AWC streaming' -> needs the owner's explicit consent"
        ],
        "next_step_if_chosen": "obtain ViceRadio 2.2.0 binary or source (Fluxer community / owner) and observe it read-only in a separate session; do not guess calls"
    },
    "recommendation": {
        "primary": "Path A",
        "why": "the AWC/audio-config route is already 90% working (registration, name, icon, playlists, counters, pack TOC read); the remaining gap is concrete and local (class-208 stream/voice objects never created; descriptor shape differs from all visible stock stations). Path B has no available reference (ViceRadio source closed) and changes the original requirement.",
        "fallback": "Path B only if the Path A descriptor test does not produce class-208, and only with the owner's explicit approval",
        "needed_from_owner": [
            "approval for the next session: one numbered run with a byte-guarded read-only hook on the class-208 ctor (VISE register_hook) + a new mod build with the visible-shape descriptor",
            "decision whether Path B is acceptable as a fallback (it is not the original 'clean AWC streaming')",
            "optional: ask the VISE Fluxer community for the ViceRadio source/author (research/vice-radio-NOT_FOUND.md)"
        ]
    },
    "not_done": ["no mod changes", "no stock/schedule edits", "no WASAPI", "no hooks installed on game functions", "no speculative calls"]
}
(R11 / "evidence/audio-path-decision.json").write_text(json.dumps(decision, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
(ROOT / "mods/konchelga radio/native/evidence/audio-path-decision.json").write_text(json.dumps(decision, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- 7. experiment plans
plan1 = f"""# План эксперимента — сессия 31, Прогон 1 из 2 (N=1)

Дата: 18.12.2026. Конвенция: проверено запуском / проверено офлайн / гипотеза.

## Прогон 1 из 2 — «проверка сосуществования» (read-only, N=1)

**Что меняем:** только установка VISE v0.8.0 в `C:\\unreal_project\\VODKA` (бэкап `xinput1_4.dll` делает
установщик: `xinput1_4.dll.pre-vise.bak`), `vise.ini` с включённым трейсером, опциональные плагины
VISE отключены (`plugins\\.disabled`), `scripts\\` пуст, наш `konchelga_tracer_ctl.asi` v0.1.0.
Мод v0.9.0, сток, расписание — без изменений.

**Критерии (что проверяем):**
1. `vise.log`: `matched target image: build='1.0.2.1'`, `game_hook_active` (script-thread hook
   установлен, native registry 6857), плагин загружен (`loaded=1, failed=0`).
2. Наш мод: имя/иконка POSHLAYA MOLLY на месте; probe: `m_TotalStations=142`, `UI[24] match=true`,
   `GetRadioStationUiData(0xEC536D31)=0xec536d31`.
3. `vicerpf_mods.dll` грузится и читает TOC пака; `konchelga_probe.dll` грузится.
4. Сток играет, наша станция молчит (статус не изменился).

**Откат:** `Install-VISE.cmd /uninstall C:\\unreal_project\\VODKA`, затем вернуть
`xinput1_4.dll.pre-vise.bak` → `xinput1_4.dll` (sha256 `64098378…0d4b`).

**Результат (проверено запуском):** все критерии выполнены (см. `evidence/install-coexistence.json`).
Побочный эффект: трейсер, включённый в `vise.ini` на всю сессию, дал 4–6 fps (вместо ~37–41);
наш плагин-контроллер не подключился из-за ошибки в проверке кода возврата моста (v0.1.0 → v0.1.1).
"""
plan2 = f"""# План эксперимента — сессия 31, Прогон 2 из 2 (N=1)

Дата: 18.12.2026. Конвенция: проверено запуском / проверено офлайн / гипотеза.

## Прогон 2 из 2 — «трейс выбора станции» (read-only, N=1)

**Что меняем:** только `vise.ini` (`[tracer] enabled=false` — трейсером управляет наш плагин
`konchelga_tracer_ctl.asi` v0.1.1 через мост VISE) и сам плагин v0.1.1. Мод v0.9.0 — без изменений.

**Логика плагина:** первые 30 с игровых тиков (после загрузки в мир) трейсер выключен — плагин
измеряет fps (атрибуция «VISE core vs трейсер»); затем включает трейсер
(`unnamed_only=0, game=1, mods=0, dedupe=0`) и каждые 10 с пишет в `VODKA\\konchelga_trace\\`:
`win_NNN_stats.txt` (время, hits, fps), `win_NNN_summary.tsv` (все хеши окна: hits, последние
аргументы, результат, имя), `win_NNN_w.jsonl` (последние 4096 событий окна), `windows.tsv`; затем
`clear_records`.

**Сценарий владельца:** загрузиться в мир → ничего не нажимать ~50 с → сесть в машину → выбрать
POSHLAYA MOLLY → подождать 30 с → выбрать играющую стоковую (Flash FM) → подождать 30 с → выйти.

**Критерии:**
1. `phase0_off_stats.txt` есть; fps фазы 0 (трейсер выкл) сопоставим с нормой (~37–41).
2. 15 окон `win_000..win_014`; в окнах видно смену станции: `AUDIO::_GET_ENTITY_RADIO_STATION`
   возвращает 0xEC536D31 (наша, ~30 с), затем стоковые (0xF3992334, 0xCBC02B72, 0x89290E4E).
3. `game_hook_active=1`, `tracer_enabled=1` во всех окнах.

**Откат:** удалить `VODKA\\plugins\\konchelga_tracer_ctl.asi` и `VODKA\\konchelga_trace`, оставить
`vise.ini` с `[tracer] enabled=false`.

**Результат (проверено запуском):** критерии выполнены; фаза 0 = 41.45 fps (24.13 мс), фаза 1 =
4.6–5.2 fps (~200 мс) — низкий fps даёт именно трейсер VISE. Скриптовый трейс выбора нашей станции
и стоковой идентичен; разница — во внутренних объектах движка (class-208), см.
`evidence/tracer-analysis.json`, `evidence/radio-entity-live-compare.json`.
"""
(R11 / "evidence/EXPERIMENT_PLAN_run1.md").write_text(plan1, encoding="utf-8")
(R11 / "evidence/EXPERIMENT_PLAN_run2.md").write_text(plan2, encoding="utf-8")

base_readme = """# base/ — not duplicated (session 31)

Per the task, base artefacts are NOT duplicated into round11. They remain tracked in git:

| Path (relative to `mods/konchelga radio/external-native-radio/`) | sha256 |
|---|---|
| `round4/resources/music_common-base.dat86.rel` | 2400fd0e19b1638d4762c53d0869b1c071c1356586077810979b19f81862ae08 |
| `round4/resources/sounds_common-base.dat166.rel` | 6ee6638ac7f5b1ad308a6f697150043b1f03272a02cf14daa3efe2ebd236a7d |
| `round4/resources/banksizes-85428c98e5b4a8a6-original.bin` | bacbfd62d30ee136e0ce3d3bffeb14cc68379eaeb399da38c3716ab8c510c5e4 |
| `round4/metadata/audio-toc-original.jsonl` | (see round4/MANIFEST.sha256.tsv) |
| `round4/metadata/radioschedule.zmt.xml` | (see round4/MANIFEST.sha256.tsv) |
| `round4/metadata/global.zldbmt-full.json` | (see round4/MANIFEST.sha256.tsv) |
| `round4/metadata/registry-decode.json` | (see round4/MANIFEST.sha256.tsv) |
| `round5/locale/global.zldbmt-american-patched.json` / `russian-patched.json` | (see round5/MANIFEST.sha256.tsv) |
| `round10/resources/music_common.dat86.rel` (current installed music resource) | see round10/MANIFEST.sha256.tsv |
| `round10/resources/sounds_common.dat166.rel` (current installed sounds resource) | see round10/MANIFEST.sha256.tsv |

The session-31 scripts read these files directly from the repository (`work/session31/*.py`,
`tools/analysis/`); no copy was made in round11.
"""
(R11 / "base/README.md").write_text(base_readme, encoding="utf-8")

not_found = """round11 bundle — items requested by the session-31 task that are NOT in this folder, and why
===========================================================================================

1. ViceRadio source `src/larp/radio.rs` / `src/larp/sound.rs` — NOT FOUND (public).
   github.com/Ember-ReD/ViceRadio -> 404; no public repos for Ember-ReD; GitHub/web search finds
   only unrelated repos. See research/vice-radio-NOT_FOUND.md and evidence/vice-radio-mechanism.json.

2. `vise_native_trace.jsonl` (VISE core dump_on_shutdown) — NOT produced by the game runs.
   The runner ends the title process without a clean VISE shutdown (launcher.log: 'title: ending
   (did not finish suspending in time)'; vise.log ends with 'script ticks', no shutdown lines).
   The trace record of run 2 is the plugin's windowed output: logs/run2/konchelga_trace/
   (win_000..win_014: stats, summary.tsv, w.jsonl + windows.tsv + phase0_off_stats.txt).

3. VISE binaries — NOT committed (rule: third-party binaries are not vendored). The VISE source
   extracts in research/ are text; the SHA-256 of the official bundle is recorded in
   evidence/install-coexistence.json.

4. base/ — NOT duplicated: see base/README.md (round4/round5/round10 paths, still tracked).

5. Stream-open hook — NOT installed (no confirmed byte signature; session 31 installed no hooks
   on game functions; only VISE's own tracer and the read-only probe).
"""
(R11 / "NOT_FOUND.txt").write_text(not_found, encoding="utf-8")

# ---------------------------------------------------------------- 8. manifest
man_lines = ["path\tsize\tsha256"]
for p in sorted(R11.rglob("*")):
    if p.is_file() and p.name != "MANIFEST.sha256.tsv":
        rel = str(p.relative_to(R11)).replace("\\", "/")
        man_lines.append(f"{rel}\t{p.stat().st_size}\t{sha(p)}")
(R11 / "MANIFEST.sha256.tsv").write_text("\n".join(man_lines) + "\n", encoding="utf-8")
print("round11 files:", len(man_lines) - 1)
print("tracer windows:", len(win_rows), "fps range:", min(r["avg_fps"] for r in win_rows), max(r["avg_fps"] for r in win_rows))
print("probe objects:", len(objs), "diff fields:", len(diffs))
print("visible stock class16:", len(vis), "sizes:", min(o.size for o in vis), max(o.size for o in vis))
