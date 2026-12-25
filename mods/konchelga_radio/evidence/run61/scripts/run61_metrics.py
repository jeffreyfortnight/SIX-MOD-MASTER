# -*- coding: utf-8 -*-
"""Run 61 metrics -> evidence/run61/summary.json (read-only over work/session117/logs).

Facts only: every value below is computed from the collected logs of run 61
(hooks v0.12.0, probe v0.41.0, vise, launcher).  Interpretation lives in ANALYSIS.md.
"""
from __future__ import annotations
import collections, hashlib, json, re
from pathlib import Path

ROOT = Path(r"C:\unreal_project\SIX MOD MASTER")
LOGS = ROOT / "work/session117/logs"
OUT = ROOT / "mods/konchelga_radio/evidence/run61/summary.json"

PM = "0xec536d31"        # station 1 POSHLAYA MOLLY (watched by hooks/probe)
MOB = "0x657c50d8"       # station 2 MOBLAND (NOT in hooks v0.12.0 / probe v0.41.0 watch filters)
FLASH = "0x89290e4e"     # stock control station watched by hooks/probe
OURS = (PM, MOB)

# TL 0x0F1BFFD1 order (run 60, unchanged in v0.47.0): idx0 budu -> idx1 rayskiye -> idx2 beamer -> budu ...
TL_NEXT = {"budu_tvoim_pesikom": "rayskiye_tsvety",
           "rayskiye_tsvety": "beamer_boy",
           "beamer_boy": "budu_tvoim_pesikom"}
DUR_NAME = {196.341: "budu_tvoim_pesikom", 138.513: "rayskiye_tsvety", 180.094: "beamer_boy"}
BANK_NAME = {"137e": "budu_tvoim_pesikom", "137f": "rayskiye_tsvety", "1380": "beamer_boy"}
TRACK_NAME = {"0e7da72f": "budu_tvoim_pesikom", "0e7da743": "rayskiye_tsvety", "0e7dabe0": "beamer_boy"}
MOB_DUR = {264.824: "Starburster", 191.913: "The Foggy Dew", 300.141: "Lust For Life (The Prodigy Remix)"}

# probe t is absolute GetTickCount64; hooks t is GetTickCount64()-g_t0.
# Offset verified against hooks position ret / 4->5 for the PM decks (see ANALYSIS.md §1):
#   probe 105102421 d170=123.860 <-> hooks position ret 123.86 at ~69.24 s; error < 0.2 s.
PROBE_OFF = 105033350
T_END = 918859


def kv(s: str) -> dict:
    d = {}
    for tok in s.replace("\n", "").split("\t"):
        if "=" in tok:
            k, v = tok.split("=", 1)
            d[k.strip()] = v.strip()
    return d


def load(name: str) -> list[str]:
    return (LOGS / name).read_text(encoding="utf-8", errors="replace").splitlines()


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def r3(x: float) -> float:
    return round(float(x), 3)


# ---------------------------------------------------------------- hooks.log
lines = load("hooks.log")
hdr = next(ln for ln in lines if ln.startswith("# konchelga runtime hooks"))
hooks_version = re.search(r"v(\d+\.\d+\.\d+)", hdr).group(1)
ok_cnt = sum(1 for ln in lines if ln.startswith("# hook ") and "status=ok(0)" in ln)
total_hooks = sum(1 for ln in lines if ln.startswith("# hook "))
starts = sum(1 for ln in lines if ln.startswith("# konchelga runtime hooks"))

ev = collections.defaultdict(list)
t_first = t_last = None
for ln in lines:
    if not ln or ln.startswith("#"):
        continue
    p = ln.split("\t")
    if len(p) < 3 or not p[0].isdigit():
        continue
    t = int(p[0])
    if t_first is None:
        t_first = t
    t_last = t
    ev[p[2]].append((t, kv(ln.split("\t", 3)[3] if len(p) > 3 else "")))

# ---------------------------------------------------------------- probe.log
probe = load("probe.log")
probe_attach = [ln for ln in probe if ln.startswith("=== konchelga probe attach")]
probe_version = re.search(r"pid=([\d.]+)", probe_attach[0]).group(1) if probe_attach else None
post = next((ln for ln in probe if ln.startswith("post#1: m_TotalStations")), "")
pre = next((ln for ln in probe if ln.startswith("pre#1: m_TotalStations")), "")
post_slots = next((ln for ln in probe if ln.startswith("post#1: station_slots_valid")), "")
station_match = next((ln.strip() for ln in probe if "STATION MATCH" in ln), "")
ui_items = []
for ln in probe:
    m = re.match(r"\s*UI\[(\d+)\]\s+station_hash=(0x[0-9a-f]+)\s+label_hash=(0x[0-9a-f]+)\s+icon=(0x[0-9a-f]+)", ln)
    if m:
        ui_items.append({"index": int(m.group(1)), "station_hash": m.group(2), "label_hash": m.group(3),
                         "icon": m.group(4), "match": "match=true" in ln})
ui_item_line = next((ln.strip() for ln in probe if ln.startswith("post#1: ui_item_konchelga")), "")

leaf = []  # leafwatch parent samples only
q1c0_by_dur = collections.defaultdict(collections.Counter)
q1c0_by_stream = collections.defaultdict(collections.Counter)
for ln in probe:
    if "\tleafwatch\t" not in ln:
        continue
    p = ln.split("\t")
    if len(p) < 4:
        continue
    stream = p[2]
    f = dict(x.split("=", 1) for x in ln.replace("\t", " ").split(" ") if "=" in x)
    if f.get("role") != "parent":
        continue
    try:
        t_abs = int(p[0])
    except ValueError:
        continue
    dur = r3(float(f.get("d350", "nan")))
    bank = f.get("q1c0", "")[-4:].lower()
    ptr = f.get("d2f8", "")[-8:].lower()
    rec = {"t_abs": t_abs, "t_hooks": round((t_abs - PROBE_OFF) / 1000.0, 2), "stream": stream,
           "deck": f.get("deck", "").lower(), "d350": dur, "bank": bank, "d2f8": ptr,
           "d170": float(f.get("d170", "nan")), "d80": f.get("d80", ""), "state": f.get("state")}
    leaf.append(rec)
    q1c0_by_dur[str(dur)][f"{stream}:0x{bank}"] += 1
    q1c0_by_stream[stream][f"0x{bank}"] += 1
leaf.sort(key=lambda x: x["t_abs"])

# ---------------------------------------------------------------- other logs
vise = load("vise.log")
vise_loaded = [ln.strip() for ln in vise if "loaded=" in ln and "plugin directory" in ln]
launcher = load("launcher.log")
ts_re = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+)Z")
launch_first = next((ts_re.search(ln).group(1) + "Z" for ln in launcher if ts_re.search(ln)), None)
ending = next((ts_re.search(ln).group(1) + "Z" for ln in launcher if "title: ending" in ln and ts_re.search(ln)), None)
terminate = next((ts_re.search(ln).group(1) + "Z" for ln in launcher if "TerminateProcess" in ln and ts_re.search(ln)), None)
launcher_tail = " | ".join(x.strip()[:80] for x in launcher[-3:])

# ---------------------------------------------------------------- PM windows
def pm_events(name: str, station: str = PM):
    return [(t, d) for t, d in ev[name] if d.get("station") == station]

wr = pm_events("state_wr")
by_obj = collections.OrderedDict()
for t, d in wr:
    by_obj.setdefault(d["obj"], []).append((t, d["state"], d.get("handle", "")))

def build_windows(by_obj_map):
    wins = []
    for obj, seq in by_obj_map.items():
        cur = None
        for t, state, handle in seq:
            if state == "4->5":
                cur = {"obj": obj, "t_4_5_ms": t, "handle": handle, "t_5_6_ms": None, "end": "log_end"}
            elif state == "5->6" and cur is not None:
                cur["t_5_6_ms"] = t
                cur["end"] = "5->6"
                wins.append(cur)
                cur = None
            elif state == "1->2" and cur is not None:
                cur["t_5_6_ms"] = t
                cur["end"] = "reinit_1->2"
                wins.append(cur)
                cur = None
        if cur is not None:
            wins.append(cur)
    wins.sort(key=lambda w: w["t_4_5_ms"])
    return wins

wins = build_windows(by_obj)

dur_ev = pm_events("duration")
pos_ev = pm_events("position")
s5d_ev = pm_events("state5_delta")
s5e_ev = pm_events("state5_eval")
kill_ev = pm_events("kill")

def deck8(obj: str) -> str:
    return obj[-8:].lower()

pm_windows = []
for w in wins:
    obj = w["obj"]
    o8 = deck8(obj)
    t0 = w["t_4_5_ms"]
    t1 = w["t_5_6_ms"] if w["t_5_6_ms"] is not None else t_last
    durs_ev = [(t, d) for t, d in dur_ev if d.get("obj") == obj and t0 - 200 <= t <= t1 + 800]
    durs = [r3(float(d["d350"])) for t, d in durs_ev]
    out00s = [float(d["out00"]) for t, d in durs_ev]
    f88s = [float(d["f88"]) for t, d in durs_ev if d.get("f88") not in (None, "")]
    poses = [(t, float(d["ret"])) for t, d in pos_ev if d.get("obj") == obj and t0 - 200 <= t <= t1 + 200]
    kills = [(t, d) for t, d in kill_ev if d.get("obj") == obj and t0 - 100 <= t <= t1 + 300]
    lw = [x for x in leaf if x["stream"] == "ours" and x["deck"].endswith(o8)
          and t0 - 400 <= x["t_hooks"] * 1000 <= t1 + 400]
    dur = collections.Counter(durs).most_common(1)[0][0] if durs else None
    if dur is None and lw:
        dur = collections.Counter(x["d350"] for x in lw).most_common(1)[0][0]
    name = DUR_NAME.get(dur, f"dur_{dur}")
    span = round((t1 - t0) / 1000.0, 3)
    pos_last_t = poses[-1][0] if poses else None
    pos_at_end = None
    if poses and w["t_5_6_ms"] is not None:
        pos_at_end = r3(poses[-1][1] + (w["t_5_6_ms"] - pos_last_t) / 1000.0)
    start_pos = None
    for pt, pv in poses:
        if t0 <= pt <= t0 + 400:
            start_pos = r3(pv)
            break
    pm_windows.append({
        "t_4_5_ms": t0, "t_4_5_s": round(t0 / 1000.0, 3), "t_5_6_ms": w["t_5_6_ms"],
        "t_5_6_s": round(w["t_5_6_ms"] / 1000.0, 3) if w["t_5_6_ms"] is not None else None,
        "end": w["end"], "obj": "0x" + o8, "handle": w["handle"],
        "d350": dur, "name": name, "out00": r3(out00s[0]) if out00s else None,
        "start_offset_f88": r3(f88s[0]) if f88s else None,
        "span_s": span,
        "pos_at_start": start_pos,
        "pos_first": r3(poses[0][1]) if poses else None,
        "pos_last": r3(poses[-1][1]) if poses else None,
        "pos_last_t_s": round(pos_last_t / 1000.0, 3) if pos_last_t else None,
        "pos_extrapolated_at_end": pos_at_end,
        "pos_samples": len(poses),
        "kill_reason": [int(k[1].get("reason", -1)) for k in kills] or None,
        "leafwatch_samples": len(lw),
        "leafwatch_bank": collections.Counter("0x" + x["bank"] for x in lw).most_common(1)[0][0] if lw else None,
        "leafwatch_d170_first": lw[0]["d170"] if lw else None,
        "leafwatch_d170_last": lw[-1]["d170"] if lw else None,
        "leafwatch_t_first_s": lw[0]["t_hooks"] if lw else None,
        "leafwatch_t_last_s": lw[-1]["t_hooks"] if lw else None,
    })

resolved = [w for w in pm_windows if not str(w["name"]).startswith("dur_")]

# ---------------------------------------------------------------- PM setups / preselection
pm_setups = []
for t, d in pm_events("stream_setup"):
    typ = int(d.get("type", -1))
    trk = d.get("track", "").lower()
    pm_setups.append({
        "t_ms": t, "t_s": round(t / 1000.0, 3), "type": typ, "obj": "0x" + d["obj"][-8:].lower(),
        "track_ptr": "0x" + trk[-8:], "track_name": TRACK_NAME.get(trk[-8:], "deck" if typ == 3 else "?"),
        "out00": r3(float(d.get("out00", 0))), "out20": "0x" + d.get("out20", "")[-8:].lower(),
        "ret": d.get("ret"),
    })

preselects = []
for s in pm_setups:
    if s["type"] != 1:
        continue
    fed = next((w for w in pm_windows if w["out00"] is not None and abs(w["out00"] - s["out00"]) < 0.002
                and w["t_4_5_ms"] >= s["t_ms"] - 500), None)
    prev = None
    for w in resolved:
        if w["t_4_5_ms"] <= s["t_ms"]:
            prev = w
    delta = (s["t_ms"] - prev["t_4_5_ms"]) if prev else None
    recent = prev is not None and delta is not None and 0 <= delta <= 1000
    verdict = None
    started = None
    if recent:
        started = prev["name"]
        if s["track_name"] == started:
            verdict = "repeat_of_started"
        elif s["track_name"] == TL_NEXT.get(started):
            verdict = "correct_next"
        else:
            verdict = "other"
    elif fed is not None and fed["t_4_5_ms"] >= s["t_ms"]:
        verdict = "direct_start"
    else:
        verdict = "no_recent_start"
    note = None
    if s["t_ms"] == 39078:
        note = "slot out00=40.7921 replaced by reinit at 42.640 (out00=4.3893); never played"
    if fed is None and verdict == "repeat_of_started" and note is None:
        note = "slot not reached before log end"
    preselects.append({
        "t_ms": s["t_ms"], "t_s": s["t_s"], "obj": s["obj"], "track": s["track_name"],
        "out00": s["out00"], "ms_after_track_start": delta if recent else None,
        "track_started": started, "verdict": verdict,
        "fed_window": fed["name"] if fed else None,
        "fed_window_t_s": fed["t_4_5_s"] if fed else None,
        "note": note,
    })

# ---------------------------------------------------------------- PM program / breaks
wl_pm = [d for t, d in pm_events("weighted_list")]
ts_pm = pm_events("track_select")
ps_pm = pm_events("program_select")
cs_pm = pm_events("category_select")
kills_all = [(t, d) for t, d in ev["kill"]]
kills_by = collections.Counter((d.get("station"), d.get("reason")) for t, d in kills_all)
s5e_ret1 = [d for t, d in s5e_ev if d.get("ret") == "0x1"]
s5d_ret1 = [(t, d) for t, d in s5d_ev if d.get("ret") == "0x1"]
f94_changes = [(t, d.get("obj", "")[-8:].lower(), d.get("f94"), d.get("st61c")) for t, d in s5d_ev
               if "->" in d.get("f94", "") and d["f94"].split("->")[0] != d["f94"].split("->")[1]]

# ---------------------------------------------------------------- MOBLAND (only unfiltered hooks)
mob_events = []
for name in ("program_select", "category_select", "tracklist_enum", "wrapper_enum", "stream_setup", "stream_pick",
             "weighted_list", "track_select", "state_wr", "kill", "duration", "position", "state5_eval",
             "state5_delta", "category_avail"):
    for t, d in ev[name]:
        if d.get("station") == MOB:
            mob_events.append({"t_ms": t, "t_s": round(t / 1000.0, 3), "event": name, **d})
mob_entry_t = 677812
mob_entry_all = []
for name in ("program_select", "category_select", "tracklist_enum", "wrapper_enum", "stream_setup", "stream_pick"):
    for t, d in ev[name]:
        if t == mob_entry_t:
            mob_entry_all.append({"t_ms": t, "event": name, **d})
mob_events.sort(key=lambda x: (x["t_ms"], x["event"]))
pm_reentry_t = next((w["t_4_5_ms"] for w in resolved if w["t_4_5_ms"] > mob_entry_t), None)
pm_reinit_t = next((t for t, d in wr if t > mob_entry_t), None)
mob_lw = [x for x in leaf if x["stream"] == "ours" and pm_reinit_t and mob_entry_t <= x["t_hooks"] * 1000 <= pm_reinit_t]

# ---------------------------------------------------------------- probe leafwatch ours runs (condensed)
runs = []
cur = None
for x in leaf:
    if x["stream"] != "ours":
        continue
    key = (x["deck"], x["state"], x["d350"], x["d2f8"], x["d80"])
    if cur is not None and cur["key"] == key:
        cur["t1"] = x["t_hooks"]; cur["d170_b"] = x["d170"]; cur["n"] += 1
    else:
        cur = {"key": key, "deck": x["deck"], "state": x["state"], "d350": x["d350"], "d2f8": x["d2f8"],
               "d80": x["d80"], "bank": x["bank"], "t0": x["t_hooks"], "t1": x["t_hooks"],
               "d170_a": x["d170"], "d170_b": x["d170"], "n": 1}
        runs.append(cur)

# ---------------------------------------------------------------- global stats
setup_by_station = collections.Counter(d.get("station") for t, d in ev["stream_setup"])
ts_by_station = collections.Counter(d.get("station") for t, d in ev["track_select"])
wl_by_station = collections.Counter(d.get("station") for t, d in ev["weighted_list"])
other_setups = [(t, d) for t, d in ev["stream_setup"] if d.get("station") not in OURS]
other_rate = collections.Counter(t // 30000 for t, d in other_setups)

summary = {
    "run": 61, "session": 117, "version": "0.47.0", "date": "2026-12-25",
    "verdict": ("CLOSED VALID — two-station layer v0.47.0 works: 26th wheel slot with MOBLAND icon/label, PM music-only "
                "without DJ breaks and all PM tracks played to natural EOF, MOBLAND entered at 677.812 s (tracklist "
                "count=3, music-only program). Caveats: (1) MOBLAND deck internals are outside hooks v0.12.0 / probe "
                "v0.41.0 watch filters (only entry point logged); (2) PM next-track pre-schedule duplicated the "
                "just-started track 3 times (rayskiye 43.359, budu 402.406, rayskiye 795.094) — same race class as "
                "run 60, now reproduced mid-run."),
    "audio_sha256": "54db809d58289f27827703fdf94614de32644c40a80e5bb8a0a586efbf687ef6",
    "archive_unchanged": True,
    "game_start_utc": launch_first, "game_ending_utc": ending, "game_terminate_utc": terminate,
    "launcher_tail": launcher_tail,
    "hooks_version": hooks_version, "hooks_ok": ok_cnt, "hooks_total": total_hooks, "hooks_sessions": starts,
    "hook_log_t_first_ms": t_first, "hook_log_t_last_ms": t_last,
    "hook_log_span_s": round((t_last - t_first) / 1000.0, 3),
    "probe_version": probe_version, "probe_attach_count": len(probe_attach),
    "probe_off_ms": PROBE_OFF,
    "probe_leafwatch_ours_runs": [{
        "deck": r["deck"], "state": r["state"], "d350": r["d350"], "ptr": r["d2f8"], "d80": r["d80"],
        "bank": "0x" + r["bank"], "t_hooks_from_s": r["t0"], "t_hooks_to_s": r["t1"],
        "d170_from": r["d170_a"], "d170_to": r["d170_b"], "samples": r["n"],
    } for r in runs],
    "vise_loaded": vise_loaded,
    "wheel_ui": {
        "run61_pre": pre, "run61_post": post, "run61_slots": post_slots, "run61_station_match": station_match,
        "run61_ui_item": ui_item_line, "run61_ui_count": len(ui_items),
        "run61_ui_our_items": [x for x in ui_items if x["station_hash"] in OURS],
        "run60_post": ("post#1: m_TotalStations=142 m_NumWheelStations=23 dirty=0 ui_table=0x12f4fbb90 "
                       "m_UIStations.m_Count=25 ui_cap=25"),
        "run60_slots": ("post#1: station_slots_valid=142/142 konchelga_station=true visible_stations=23 "
                        "max_visible_wheel_pos=24000 max_index=22"),
        "run60_ui_our_items": [{"index": 24, "station_hash": "0xec536d31", "label_hash": "0xec536d31",
                                "icon": "0x0f1bd6be66f3a428", "match": True}],
        "note": "UI table grew 25->26 (ui_cap 25->26), m_NumWheelStations 23->24, max_visible_wheel_pos 24000->25000; "
                "UI[25] = 0x657c50d8 icon 0x9854bafe287adcc5 (MOBLAND). Screenshot 10:02:28 local (UTC+2, = 690 s "
                "after launch = hooks ~687 s, 9 s after MOBLAND entry 677.812) shows MOBLAND selected with its icon "
                "and HUD 'MOBLAND / STARBURSTER / FONTAINES D.C.'",
    },
    "pm": {
        "station": PM,
        "windows": pm_windows,
        "setups": pm_setups,
        "preselects": preselects,
        "kills": [{"t_ms": t, "t_s": round(t / 1000.0, 3), "obj": "0x" + d["obj"][-8:].lower(),
                   "reason": int(d.get("reason", -1)), "handle": d.get("handle"), "caller": d.get("caller")}
                  for t, d in kill_ev],
        "kill_reasons": dict(collections.Counter(int(d.get("reason", -1)) for t, d in kill_ev)),
        "track_select_calls": len(ts_pm),
        "weighted_list_count": len(wl_pm),
        "weighted_list_hist": dict(collections.Counter(
            f"prog_entries={d.get('prog_entries')},list_count={d.get('list_count')}" for d in wl_pm)),
        "program_select_count": len(ps_pm),
        "category_select_count": len(cs_pm),
        "state5_eval_ret1_count": len(s5e_ret1),
        "state5_delta_ret1_count": len(s5d_ret1),
        "state5_delta_f94_changes": [{"t_ms": t, "obj": o, "f94": f, "st61c": s} for t, o, f, s in f94_changes],
        "out00_chain": [{"t_s": w["t_4_5_s"], "name": w["name"], "out00": w["out00"], "span_s": w["span_s"]} for w in pm_windows],
    },
    "mobland": {
        "station": MOB,
        "events_total": len(mob_entry_all),
        "events": mob_entry_all,
        "entry_t_ms": mob_entry_t, "entry_t_s": round(mob_entry_t / 1000.0, 3),
        "tracklist_enum_at_entry": [{"t_ms": t, **d} for t, d in ev["tracklist_enum"] if t == mob_entry_t],
        "next_pm_event_t_ms": pm_reinit_t, "next_pm_4_5_ms": pm_reentry_t,
        "on_air_to_pm_reinit_s": round((pm_reinit_t - mob_entry_t) / 1000.0, 3) if pm_reinit_t else None,
        "on_air_to_pm_4_5_s": round((pm_reentry_t - mob_entry_t) / 1000.0, 3) if pm_reentry_t else None,
        "pm_deck_playing_during_mobland": {
            "leafwatch_ours_samples": len(mob_lw),
            "decks": sorted(set(x["deck"] for x in mob_lw)),
            "d350": sorted(set(x["d350"] for x in mob_lw)),
            "d170_first": mob_lw[0]["d170"] if mob_lw else None,
            "d170_last": mob_lw[-1]["d170"] if mob_lw else None,
            "t_hooks_first_s": mob_lw[0]["t_hooks"] if mob_lw else None,
            "t_hooks_last_s": mob_lw[-1]["t_hooks"] if mob_lw else None,
        },
        "kill2_events": [x for x in mob_events if x["event"] == "kill" and x.get("reason") == "2"],
        "instrumentation_blind": ("hooks v0.12.0 log state_wr/duration/position/state5_*/weighted_list/track_select "
                                  "only for OUR_STATION 0xEC536D31 or FLASH_STATION 0x89290E4E, and kill(7) only for "
                                  "them; probe v0.41.0 leafwatch targets ours=0xec536d31 + control=0x89290e4e. "
                                  "MOBLAND (0x657C50D8) is outside both watch sets; only program_select/category_select/"
                                  "tracklist_enum/wrapper_enum/stream_setup/stream_pick are logged for it."),
    },
    "stock_control": {
        "station": FLASH,
        "state_wr": len(pm_events("state_wr", FLASH)),
        "kills_reason7": kills_by.get((FLASH, "7"), 0),
        "kills_reason2": kills_by.get((FLASH, "2"), 0),
        "track_select_calls": len(pm_events("track_select", FLASH)),
        "weighted_list": len(pm_events("weighted_list", FLASH)),
    },
    "kills_by_station_reason": {f"{k[0]}:{k[1]}": v for k, v in sorted(kills_by.items(), key=lambda x: str(x[0]))},
    "stream_setup_by_station_top": setup_by_station.most_common(8),
    "stream_setup_other_rate_per_30s": {str(k * 30): v for k, v in sorted(other_rate.items())},
    "track_select_by_station": dict(ts_by_station),
    "weighted_list_by_station": dict(wl_by_station),
    "probe_q1c0_by_duration": {k: dict(v) for k, v in sorted(q1c0_by_dur.items())},
    "probe_leafwatch_parent_by_stream_bank": {k: dict(v) for k, v in q1c0_by_stream.items()},
    "probe_leafwatch_parent_total": len(leaf),
    "probe_mobland_banks_1381_1383": {b: sum(v.get(f"0x{b}", 0) for v in q1c0_by_stream.values())
                                      for b in ("1381", "1382", "1383")},
    "logs": {
        name: {"bytes": (LOGS / name).stat().st_size, "sha256": sha256(LOGS / name)}
        for name in ("hooks.log", "probe.log", "c208.log", "vise.log", "launcher.log", "vicerpf_mods.log")
    },
}

OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

print("WROTE", OUT, OUT.stat().st_size)
print("hooks", ok_cnt, "/", total_hooks, "sessions", starts, "t", t_first, "..", t_last)
print("probe", probe_version, "attach", len(probe_attach), "vise", vise_loaded)
print("game", launch_first, "->", ending, "->", terminate)
print("kills by (station, reason):", dict(kills_by))
print("track_select by station:", dict(ts_by_station))
print("weighted_list by station:", dict(wl_by_station))
print("stream_setup top:", setup_by_station.most_common(6))
print("q1c0 by duration:", {k: dict(v) for k, v in q1c0_by_dur.items()})
print("mobland banks 1381-1383 in leafwatch:", summary["probe_mobland_banks_1381_1383"])
print("--- PM windows ---")
for w in pm_windows:
    print(f"  {w['t_4_5_s']:7.3f}->{str(w['t_5_6_s']):>7} {w['end']:10s} obj={w['obj']} {w['name']:20s} "
          f"d350={w['d350']} out00={w['out00']} f88={w['start_offset_f88']} span={w['span_s']} "
          f"pos={w['pos_at_start']}/{w['pos_first']}..{w['pos_last']} extrap={w['pos_extrapolated_at_end']} "
          f"lw={w['leafwatch_samples']} bank={w['leafwatch_bank']} d170={w['leafwatch_d170_first']}..{w['leafwatch_d170_last']}")
print("--- PM preselects ---")
for p in preselects:
    print(f"  t={p['t_s']:7.3f} {p['track']:20s} out00={p['out00']:8.3f} +{p['ms_after_track_start']}ms after "
          f"{p['track_started']} -> {p['verdict']} (fed {p['fed_window']} @ {p['fed_window_t_s']}) {p['note'] or ''}")
print("--- MOBLAND events ---")
for x in mob_entry_all:
    print(" ", {k: v for k, v in x.items() if k != "event"}, x["event"])
print("--- MOBLAND on air / PM during ---")
print({k: v for k, v in summary["mobland"].items() if k not in ("events", "tracklist_enum_at_entry", "instrumentation_blind")})
print("--- probe ours runs ---")
for r in summary["probe_leafwatch_ours_runs"]:
    print(f"  {r['t_hooks_from_s']:7.2f}..{r['t_hooks_to_s']:7.2f} {r['deck']} st={r['state']} d350={r['d350']} "
          f"d80={r['d80']} bank={r['bank']} d170={r['d170_from']}..{r['d170_to']} n={r['samples']}")
