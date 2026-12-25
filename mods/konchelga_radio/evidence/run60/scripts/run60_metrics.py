# -*- coding: utf-8 -*-
"""Run 60 metrics -> evidence/run60/summary.json (read-only over work/session116/logs)."""
from __future__ import annotations
import collections, hashlib, io, json, os, re
from pathlib import Path

ROOT = Path(r"C:\unreal_project\SIX MOD MASTER")
LOGS = ROOT / "work/session116/logs"
OUT = ROOT / "mods/konchelga_radio/evidence/run60/summary.json"
OURS = "0xec536d31"
DUR_NAME = {180.094: "beamer_boy", 196.341: "budu_tvoim_pesikom", 138.513: "rayskiye_tsvety"}


def kv(s: str) -> dict:
    d = {}
    for tok in s.split("\t"):
        if "=" in tok:
            k, v = tok.split("=", 1)
            d[k] = v
    return d


def load(name: str) -> list[str]:
    return (LOGS / name).read_text(encoding="utf-8", errors="replace").splitlines()


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


lines = load("hooks.log")
starts = [i for i, ln in enumerate(lines) if ln.startswith("# konchelga runtime hooks")]
ok_cnt = sum(1 for ln in lines if ln.startswith("# hook ") and "status=ok(0)" in ln)
total_hooks = sum(1 for ln in lines if ln.startswith("# hook "))

ev = collections.defaultdict(list)
t_first = t_last = None
for i, ln in enumerate(lines):
    if not ln or ln.startswith("#"):
        continue
    p = ln.split("\t")
    if len(p) < 3 or not p[0].isdigit():
        continue
    t = int(p[0])
    if t_first is None:
        t_first = t
    t_last = t
    if p[2] in ("stream_setup", "state_wr", "kill", "state5_delta", "state5_eval", "position",
                "duration", "track_select", "weighted_list", "tracklist_enum", "wrapper_enum",
                "program_select", "category_select", "stream_pick"):
        ev[p[2]].append((t, kv(ln.split("\t", 3)[3]) if len(p) > 3 else {}))

# deck -> durations seen
deck_durs = collections.defaultdict(set)
for t, d in ev["state5_delta"]:
    if d.get("station") == OURS and "d350" in d:
        deck_durs[d["obj"].lower()].add(round(float(d["d350"]), 3))
for t, d in ev["duration"]:
    if d.get("station") == OURS and "d350" in d:
        deck_durs[d["obj"].lower()].add(round(float(d["d350"]), 3))

# track ptr (d2f8) -> duration via probe leafwatch
probe = load("probe.log")
ptr_dur = collections.defaultdict(collections.Counter)
q1c0_by_dur = collections.defaultdict(collections.Counter)
p1c0_counter = collections.Counter()
for ln in probe:
    if "leafwatch" not in ln or "d2f8=" not in ln:
        continue
    fields = dict(x.split("=", 1) for x in ln.replace("\t", " ").split(" ") if "=" in x)
    try:
        dur = round(float(fields["d350"]), 3)
    except (KeyError, ValueError):
        continue
    ptr_dur[fields["d2f8"].lower()][dur] += 1
    if "q1c0=" in fields:
        q1c0_by_dur[dur][fields["q1c0"][-8:].lower()] += 1
    if "p1c0=" in fields:
        p1c0_counter[fields["p1c0"][-8:].lower()] += 1

ptr_name = {}
for ptr, cnt in ptr_dur.items():
    dur = cnt.most_common(1)[0][0]
    ptr_name[ptr] = DUR_NAME.get(dur, f"dur_{dur}")

# setups on our station
our_setups = [(t, d) for t, d in ev["stream_setup"] if d.get("station") == OURS]
type_hist = collections.Counter(int(d["type"]) for t, d in our_setups)
setups_out = []
for t, d in our_setups:
    obj = d["obj"].lower()
    trk = d.get("track", "").lower()
    durs = sorted(deck_durs.get(obj, []))
    nm = DUR_NAME.get(durs[0], f"durs={durs}") if len(durs) == 1 else (
        ptr_name.get(trk, f"ptr={trk[-8:]}") if int(d["type"]) == 1 else "transition_type3")
    setups_out.append({
        "t_ms": t, "t_s": round(t / 1000.0, 3), "obj": "0x" + obj[-8:], "type": int(d["type"]),
        "track_ptr": "0x" + trk[-8:], "out20": "0x" + d.get("out20", "")[-8:].lower(),
        "out00": float(d.get("out00", 0)), "ret": d.get("ret"), "name": nm,
        "deck_durations": durs,
    })

# kills on our station
kills = []
for t, d in ev["kill"]:
    if d.get("station") == OURS:
        kills.append({"t_ms": t, "t_s": round(t / 1000.0, 3), "obj": "0x" + d["obj"].lower()[-8:],
                      "reason": int(d["reason"]) if "reason" in d else None,
                      "handle": d.get("handle"), "state": d.get("state"), "caller": d.get("caller")})
kill_reasons = collections.Counter(k["reason"] for k in kills)

# state_wr 4->5 and 5->6 on our station
states = []
for t, d in ev["state_wr"]:
    if d.get("station") == OURS:
        states.append({"t_ms": t, "obj": "0x" + d["obj"].lower()[-8:], "state": d["state"],
                       "handle": d["handle"], "caller": d["caller"]})

# state5_delta summary (ret=1 moments, f94 transitions, first st61c=6)
s5 = []
for t, d in ev["state5_delta"]:
    if d.get("station") == OURS:
        s5.append({"t_ms": t, "obj": "0x" + d["obj"].lower()[-8:], "ret": d["ret"],
                   "f94": d["f94"], "st61c": d["st61c"], "state": d["state"],
                   "d350": d.get("d350"), "out00": d.get("out00"), "f88": d.get("f88"),
                   "prov_st": d.get("prov_st"), "prov_id": d.get("prov_id")})
s5_ret1 = [x for x in s5 if x["ret"] != "0x0"]

# track_select for our station and global
ts_ours = [(t, d) for t, d in ev["track_select"] if d.get("station") == OURS]
ts_all_hist = collections.Counter(d.get("station") for t, d in ev["track_select"])

# weighted_list for our station
wl_ours = [d for t, d in ev["weighted_list"] if d.get("station") == OURS]
wl_prog = collections.Counter(f"prog_entries={d.get('prog_entries')},list_count={d.get('list_count')}" for d in wl_ours)

# stock transitions type=3 on other stations (sanity: stock DJ breaks not touched)
others_type3 = [(t, d) for t, d in ev["stream_setup"] if d.get("station") != OURS and d.get("type") == "3"]

# positions for our decks: min/max ret during active playback (f94=2 windows approximated via state_wr 4->5..5->6)
active_windows = collections.defaultdict(list)
open_w = {}
for s in states:
    obj = s["obj"]
    if s["state"] == "4->5":
        open_w[obj] = s["t_ms"]
    elif s["state"] == "5->6" and obj in open_w:
        active_windows[obj].append((open_w.pop(obj), s["t_ms"]))

pos_by_obj = collections.defaultdict(list)
for t, d in ev["position"]:
    if d.get("station") == OURS:
        pos_by_obj["0x" + d["obj"].lower()[-8:]].append((t, round(float(d["ret"]), 4)))

# Probe bank info
att = [ln for ln in probe if ln.startswith("=== konchelga probe attach")]
bank_init = []
for ln in probe:
    if "INITIAL bankmap_key:" in ln:
        bank_init.append(ln.strip())
vise = load("vise.log")
vise_loaded = [ln.strip() for ln in vise if "loaded=" in ln and "plugin directory" in ln]

summary = {
    "run": 60, "session": 116, "version": "0.46.0", "date": "2026-12-24",
    "verdict": "CLOSED VALID (one launch; startup single-track repeat anomaly documented)",
    "audio_sha256": "f5960d59e7e8b655cad58a3458c2168b09ad88267444f0b485455bee44a5cac6",
    "closed_at": "2026-12-25T06:01:10+02:00",
    "archive_unchanged": True,
    "hooks_version": "v0.12.0", "hooks_ok": ok_cnt, "hooks_total": total_hooks,
    "hook_log_t_first_ms": t_first, "hook_log_t_last_ms": t_last,
    "probe_version": "0.41.0", "probe_attach_count": len(att), "probe_attach_first": att[0][:100] if att else None,
    "probe_initial_bank_lines": bank_init,
    "probe_q1c0_low32_by_duration": {str(k): dict(v) for k, v in sorted(q1c0_by_dur.items())},
    "probe_p1c0_low32": dict(p1c0_counter),
    "vise_loaded": vise_loaded,
    "our_setups_by_type": dict(type_hist),
    "our_kill_reasons": dict(kill_reasons),
    "other_stations_type3_setups_count": len(others_type3),
    "track_select_calls_our_station": len(ts_ours),
    "track_select_calls_by_station_top": ts_all_hist.most_common(8),
    "weighted_list_ours_count": len(wl_ours),
    "weighted_list_ours_prog_hist": dict(wl_prog),
    "setups": setups_out,
    "kills": kills,
    "states": states,
    "state5_delta_count": len(s5),
    "state5_delta_ret1": s5_ret1,
    "state5_delta_sample": s5,
    "active_windows_ms": {k: v for k, v in active_windows.items()},
    "position_ticks_per_deck": {k: len(v) for k, v in pos_by_obj.items()},
    "position_ranges": {k: {"first": v[0], "last": v[-1]} for k, v in pos_by_obj.items() if v},
    "track_ptr_to_name": {("0x" + k[-8:]): v for k, v in ptr_name.items()},
    "logs": {
        name: {"bytes": (LOGS / name).stat().st_size, "sha256": sha256(LOGS / name)}
        for name in ("hooks.log", "probe.log", "c208.log", "vise.log", "launcher.log", "vicerpf_mods.log")
    },
}
OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("WROTE", OUT, OUT.stat().st_size)
print("hooks", ok_cnt, "/", total_hooks, "t", t_first, "..", t_last, "span_s", (t_last - t_first) / 1000)
print("setups by type", dict(type_hist), "kills", dict(kill_reasons))
print("track_select our:", len(ts_ours), "track_select all by station:", ts_all_hist.most_common(6))
print("q1c0 by dur:", summary["probe_q1c0_low32_by_duration"])
print("ptr->name:", summary["track_ptr_to_name"])
print("--- type=1 setups ---")
for s in setups_out:
    if s["type"] == 1:
        print(f"  t={s['t_ms']:7d} ({s['t_s']:7.2f}s) obj={s['obj']} name={s['name']:22s} track_ptr={s['track_ptr']} out00={s['out00']:.4f} durs={s['deck_durations']}")
print("--- kills ---")
for k in kills:
    print(" ", k)
print("--- state5_delta ret=1 ---")
for x in s5_ret1:
    print(" ", x)
print("--- state_wr ---")
for s in states:
    print(" ", s)
