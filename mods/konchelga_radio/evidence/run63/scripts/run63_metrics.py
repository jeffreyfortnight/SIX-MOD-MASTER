#!/usr/bin/env python3
"""Run 63 metrics (hooks v0.14.0 with the early-commit fix, probe v0.42.0, layer v0.47.0, 2026-12-25).

Reads work/session123/logs/{hooks.log,probe.log,c208.log,vise.log,launcher.log,vicerpf_mods.log}
and writes a deterministic summary.json (same structure as run 62 plus the new `fix_commits` section):

  - fix_commits: rows of the v0.14.0 early history commit (`fix_commit`, state5_eval entry) with ringT
    before->after, the following seq_pick / stream_setup and the duplicate verdict vs the TL successor;

  - meta: hook header / 26 ok lines / t span / probe version + attach / c208 hook ok / vise loaded;
  - stations: PM 0xec536d31 and MOB 0x657c50d8 audible windows (state_wr 4->5 .. 5->6/kill) with the
    deck object, its track hash/name (TL map), f94/d350/out00/f88 at kill, and the pre-pick that
    followed the window start (seq_pick ring head + next stream_setup track) -> duplicate verdict;
  - sched_fire: all stations that fired 0x807870 (t = 37843.0), list before->after, resched bail;
  - commits: per our station count, first commit, f3ab, f94, ring-head moves;
  - seq_pick: per our station total, ring changes, picks equal to the currently playing track;
  - whitelist control: stock stations whose commits have f3ab=1 (caller 0x126f94).
"""
from __future__ import annotations
import argparse
import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

OURS = {"0xec536d31": "PM", "0x657c50d8": "MOB"}
PM_TRACKS = {
    "2852675a": ("beamer_boy", 180.094),
    "29c9079d": ("budu_tvoim_pesikom", 196.341),
    "8f405242": ("rayskiye_tsvety", 138.513),
}
MOB_TRACKS = {
    "034a3480": ("starburster", 264.824),
    "61c25322": ("the_foggy_dew", 191.913),
    "727bc545": ("lust_for_life", 300.141),
}
PM_TL = ["29c9079d", "8f405242", "2852675a"]
MOB_TL = ["034a3480", "61c25322", "727bc545"]

kv_re = re.compile(r"(\w+)=([^\s]+)")


def parse_fields(rest: str) -> dict:
    out = {}
    for m in kv_re.finditer(rest):
        out[m.group(1)] = m.group(2)
    i = rest.find("streams=[")
    if i >= 0:
        j = rest.find("] ring", i)
        if j < 0:
            j = len(rest)
        out["streams"] = rest[i + 9:j]
    return out


def h8(v: str | None) -> str:
    if not v:
        return "?"
    return v.replace("0x", "").lower()[-8:]


def p8(v: str | None) -> str:
    if not v:
        return "-"
    return v.replace("0x", "").lower()[-8:]


def open_text(p: Path):
    if p.suffix == ".gz":
        return gzip.open(p, "rt", encoding="utf-8", errors="replace")
    return open(p, "r", encoding="utf-8", errors="replace")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", default="work/session123/logs")
    ap.add_argument("--out", default="mods/konchelga_radio/evidence/run63/summary.json")
    a = ap.parse_args()
    logs = Path(a.logs)

    # ---------- hooks.log ----------
    hook_hdr = {}
    hook_status = {}
    columns = []
    t_first = t_last = None
    row_kinds = Counter()
    wr = []            # (t, station, obj, state, caller, handle)
    kills = []         # (t, station, obj, reason, caller, handle)
    setups = []        # (t, station, obj, type, track_ptr, out00, ret)
    picks = []         # (t, station, type, track_ptr, out00, w44, ret)
    seq = []           # (t, station, obj, st61c, ringT, ringS, trk_h, out0, ret, caller)
    resched = []       # (t, station, stream, s90, s54, list, newobj, ringT, ringS, caller)
    fires = []         # (t, station, t_param, list0, list1, streams, ringT, ringS)
    commits = []       # (t, stationT, obj, trk_h, cat_h, f94, st61cT, d9c, ringT_b, ringT_a, p310, caller)
    s5d = []           # (t, station, obj, ret, f94_b, f94_a, st61c, state, d350, out00, f88, prov_b, prov_a)
    fixes = []         # (t, station, obj, trk_h, cat_h, ringT, p310, f94, d9c, st61c, out00, f88, d350)

    with open_text(logs / "hooks.log") as f:
        for line in f:
            if line.startswith("#"):
                m = re.match(r"# konchelga runtime hooks v(\S+) session (\d+)", line)
                if m:
                    hook_hdr = {"version": m.group(1), "session": int(m.group(2)), "line": line.strip()[:400]}
                m = re.match(r"# hook (\d+) (\S+) rva=(\S+) status=(\S+)", line)
                if m:
                    hook_status[m.group(2)] = m.group(4)
                if line.startswith("# columns:"):
                    columns = line.strip().split("\t")[1:]
                continue
            p = line.rstrip("\n").split("\t", 3)
            if len(p) < 4:
                continue
            try:
                t = int(p[0])
            except ValueError:
                continue
            kind = p[2]
            row_kinds[kind] += 1
            if t_first is None:
                t_first = t
            t_last = t
            if kind not in ("state_wr", "kill", "stream_setup", "stream_pick", "seq_pick", "resched",
                            "sched_fire", "commit", "state5_delta", "fix_commit"):
                continue
            fl = parse_fields(p[3])
            st = fl.get("station", "")
            if kind == "state_wr":
                if st in OURS and fl.get("state") in ("4->5", "5->6"):
                    wr.append((t, st, p8(fl.get("obj")), fl.get("state"), fl.get("caller"), fl.get("handle")))
            elif kind == "kill":
                if st in OURS:
                    kills.append((t, st, p8(fl.get("obj")), fl.get("reason"), fl.get("caller"), fl.get("handle")))
            elif kind == "stream_setup":
                if st in OURS:
                    setups.append((t, st, p8(fl.get("obj")), fl.get("type"), p8(fl.get("track")),
                                   float(fl.get("out00", "nan")), fl.get("ret")))
            elif kind == "stream_pick":
                if st in OURS:
                    picks.append((t, st, fl.get("type"), p8(fl.get("track")), float(fl.get("out00", "nan")),
                                  fl.get("w44"), p8(fl.get("ret"))))
            elif kind == "seq_pick":
                if st in OURS:
                    seq.append((t, st, p8(fl.get("obj")), fl.get("st61c"), fl.get("ringT"), fl.get("ringS"),
                                h8(fl.get("trk_h")), p8(fl.get("out0")), fl.get("ret"), fl.get("caller")))
            elif kind == "resched":
                if st in OURS:
                    resched.append((t, st, p8(fl.get("stream")), fl.get("s90"), fl.get("s54"), fl.get("list"),
                                    p8(fl.get("newobj")), fl.get("ringT"), fl.get("ringS"), fl.get("caller")))
            elif kind == "sched_fire":
                fires.append((t, st, fl.get("t"), fl.get("list"), p8(fl.get("obj")), fl.get("streams"), fl.get("st3ab")))
            elif kind == "commit":
                commits.append((t, p8(fl.get("stationT")), p8(fl.get("obj")), h8(fl.get("trk_h")),
                                h8(fl.get("cat_h")), fl.get("f94"), fl.get("st61cT"), fl.get("d9c"),
                                fl.get("ringT"), fl.get("p310"), fl.get("caller")))
            elif kind == "fix_commit":
                if st in OURS:
                    try:
                        fixes.append((t, st, p8(fl.get("obj")), h8(fl.get("trk_h")), h8(fl.get("cat_h")),
                                      fl.get("ringT"), fl.get("p310"), fl.get("f94"), fl.get("d9c"),
                                      fl.get("st61c"), float(fl.get("out00", "nan")),
                                      float(fl.get("f88", "nan")), float(fl.get("d350", "nan"))))
                    except ValueError:
                        pass
            elif kind == "state5_delta":
                if st in OURS:
                    f94 = fl.get("f94", "0->0").split("->")
                    prov = fl.get("prov_st", "0->0").split("->")
                    s5d.append((t, st, p8(fl.get("obj")), fl.get("ret"), f94[0], f94[1] if len(f94) > 1 else "?",
                                fl.get("st61c"), fl.get("state"), float(fl.get("d350", "nan")),
                                float(fl.get("out00", "nan")), float(fl.get("f88", "nan")),
                                prov[0], prov[1] if len(prov) > 1 else "?"))

    total_rows = sum(row_kinds.values())

    # ptr -> trk hash maps from seq_pick out0 + commit trk ptr/hash
    ptr_hash = {"PM": {}, "MOB": {}}
    for t, st, obj, st61c, rT, rS, th, out0, ret, caller in seq:
        if out0 != "-" and th != "?":
            ptr_hash[OURS[st]][out0] = th
    # from commits: trk ptr not logged with hash; skip

    def trk_name(station: str, th: str) -> str:
        table = PM_TRACKS if station == "PM" else MOB_TRACKS
        return table.get(th, ("?", 0.0))[0]

    def tl_index(station: str, th: str) -> int:
        tl = PM_TL if station == "PM" else MOB_TL
        return tl.index(th) if th in tl else -1

    # ---------- audible windows per station ----------
    stations_out = {}
    for sh, name in OURS.items():
        evs = []
        for row in wr:
            if row[1] == sh:
                evs.append((row[0], "wr", row[2], row[3], row[5]))
        evs.sort()
        # deck -> list of setups (t, track_ptr, out00, type)
        deck_setups = defaultdict(list)
        for row in setups:
            if row[1] == sh and row[3] == "1":
                deck_setups[row[2]].append((row[0], row[4], row[5]))
        windows = []
        cur = {}  # obj -> window dict
        for t, _, obj, state, handle in evs:
            if state == "4->5":
                # close any other open window on this obj
                if obj in cur:
                    cur[obj]["end"] = t
                    cur[obj]["end_handle"] = handle
                    windows.append(cur.pop(obj))
                # last type-1 setup on this obj before t
                stp = [s for s in deck_setups.get(obj, []) if s[0] <= t]
                trk_ptr, out00_s = (stp[-1][1], stp[-1][2]) if stp else ("-", float("nan"))
                th = ptr_hash[name].get(trk_ptr, "?")
                cur[obj] = {"obj": obj, "start": t, "handle": handle, "trk_ptr": trk_ptr,
                            "trk_h": th, "trk": trk_name(name, th), "tl_index": tl_index(name, th),
                            "out00_setup": out00_s}
            elif state == "5->6":
                if obj in cur:
                    cur[obj]["end"] = t
                    cur[obj]["end_handle"] = handle
                    windows.append(cur.pop(obj))
        for obj, w in cur.items():
            w["end"] = t_last
            w["end_handle"] = None
            windows.append(w)
        windows.sort(key=lambda w: w["start"])
        # fill kill/duration info from state5_delta and kill rows
        for w in windows:
            d = [x for x in s5d if x[2] == w["obj"] and w["start"] <= x[0] <= (w["end"] or t_last) + 300]
            ret1 = [x for x in d if x[3] == "0x1"]
            w["d350"] = next((x[8] for x in reversed(d) if x[8] == x[8]), None)
            w["f94_at_start"] = d[0][4] if d else None
            w["f94_at_end"] = d[-1][5] if d else None
            w["st61c_at_end"] = d[-1][6] if d else None
            w["out00_at_end"] = d[-1][9] if d else None
            w["f88_at_end"] = d[-1][10] if d else None
            w["ret1_seen"] = bool(ret1)
            k = [x for x in kills if x[2] == w["obj"] and w["start"] <= x[0] <= (w["end"] or t_last) + 300
                 and x[3] == "7"]
            w["kill7_ms"] = k[0][0] if k else None
        # pre-pick after window start: first seq_pick within +800 ms and its setup
        for w in windows:
            sq = [x for x in seq if x[1] == sh and w["start"] <= x[0] <= w["start"] + 800]
            w["prepick"] = None
            if sq:
                q = sq[0]
                stp = [x for x in setups if x[1] == sh and x[3] == "1" and q[0] <= x[0] <= q[0] + 200]
                chosen = stp[0][4] if stp else "-"
                cth = ptr_hash[name].get(chosen, "?")
                w["prepick"] = {
                    "t_ms": q[0], "dt_ms": q[0] - w["start"], "ringT": q[4], "st61c": q[3],
                    "seq_trk_h": q[6], "setup_obj": stp[0][2] if stp else None,
                    "setup_out00": stp[0][5] if stp else None,
                    "chosen_trk_h": cth, "chosen_trk": trk_name(name, cth),
                    "duplicate_of_window": cth == w["trk_h"],
                    "seq_ring_changed": (q[4] or "").split("->")[0] != (q[4] or "").split("->")[-1],
                }
            w["kind"] = "music" if w["trk_h"] != "?" else "companion"
            w["audible_s"] = round((w["end"] - w["start"]) / 1000.0, 3)
        stations_out[name] = {
            "station": sh,
            "tl_order": [trk_name(name, x) for x in (PM_TL if name == "PM" else MOB_TL)],
            "tl_hashes": (PM_TL if name == "PM" else MOB_TL),
            "windows": windows,
        }

    # ---------- sched_fire ----------
    fire_t = Counter(f[2] for f in fires)
    fire_stations = sorted({f[1] for f in fires})
    our_fires = [{"t_ms": f[0], "station": f[1], "t_param": f[2], "list": f[3], "obj": f[4],
                  "streams": (f[5] or "")[:400], "st3ab": f[6]} for f in fires if f[1] in OURS]
    res_summary = {
        "rows_our": len(resched),
        "newobj_nonzero": sum(1 for r in resched if r[6] != "00000000"),
        "list_changes": Counter(r[5] for r in resched).most_common(),
        "streams": sorted({r[2] for r in resched}),
    }

    # ---------- commits ----------
    # commit row fields: stationT / stationS are "0x........" (p8 strips 0x for objects), so the
    # per-station filter must re-add the prefix (fixed in session 123; session 122 draft counted 0).
    def is_pending(v):
        return bool(v) and v not in ("0x0", "0x0000000000000000", "0")

    commits_out = {}
    for sh, name in OURS.items():
        rows = [c for c in commits if ("0x" + c[1]) == sh]
        ring_moves = [{"t_ms": c[0], "obj": c[2], "trk_h": c[3], "trk": trk_name(name, c[3]),
                       "ringT": c[8], "p310": c[9], "caller": c[10], "f94": c[5],
                       "st61cT": c[6], "d9c": c[7]} for c in rows
                      if (c[8] or "").split("->")[0] != (c[8] or "").split("->")[-1]]
        commits_out[name] = {
            "calls": len(rows),
            "calls_with_pending": sum(1 for c in rows if is_pending(c[9])),
            "first_t_ms": rows[0][0] if rows else None,
            "first_ring_move": ring_moves[0] if ring_moves else None,
            "ring_moves": ring_moves,
            "f94_values": dict(Counter(c[5] for c in rows)),
            "callers": dict(Counter(c[10] for c in rows)),
        }
    # whitelist control: commit callers by category hash across ALL stations:
    #   caller 0x126f94 = immediate state5_eval top (stream+0x3ab==1, 15-hash whitelist)
    #   caller 0x1270e6 = late branch inside state5_eval (f94==2 && st61c==stream+0x9c && provider)
    # "all" counts every logged commit call; "effective" only calls that had a pending node.
    wl = defaultdict(Counter)
    wl_eff = defaultdict(Counter)
    for c in commits:
        wl[c[4]][c[10]] += 1
        if is_pending(c[9]):
            wl_eff[c[4]][c[10]] += 1
    whitelist_ctrl = {
        "all_calls": {k: dict(v) for k, v in sorted(wl.items(), key=lambda kv: -sum(kv[1].values()))[:8]},
        "effective": {k: dict(v) for k, v in sorted(wl_eff.items(), key=lambda kv: -sum(kv[1].values()))[:8]},
    }

    # ---------- fix replay (session 123, hooks v0.14.0 prediction from run 62 logs) ----------
    # For every type-1 music window of our stations: what the running v0.13.0 pre-pick chose
    # (duplicate?) vs what a fresh commit of the STARTED track at 4->5 (our fix, executed at
    # state5_eval entry synchronously before the pre-pick) makes 0x245e880 pick: the TL successor
    # list[(i+1)%N] of the started track.
    fix_replay = {}
    for sh, name in OURS.items():
        tl = PM_TL if name == "PM" else MOB_TL
        items = []
        dup_before = 0
        dup_after = 0
        for w in stations_out[name]["windows"]:
            if w["kind"] != "music":
                continue
            i = w["tl_index"]
            exp = tl[(i + 1) % len(tl)] if i >= 0 else "?"
            pp = w.get("prepick") or {}
            dup_b = bool(pp.get("duplicate_of_window"))
            dup_a = exp == w["trk_h"]
            dup_before += int(dup_b)
            dup_after += int(dup_a)
            cm_before = [c for c in commits if ("0x" + c[1]) == sh and w["start"] <= c[0] <= (pp.get("t_ms") or w["start"])
                         and (c[8] or "").split("->")[0] != (c[8] or "").split("->")[-1]]
            items.append({
                "t_ms": w["start"], "obj": w["obj"], "started": w["trk"],
                "started_tl_index": i, "prepick_dt_ms": pp.get("dt_ms"),
                "prepick_ringT": pp.get("ringT"), "prepick_chosen": pp.get("chosen_trk"),
                "duplicate_run62": dup_b, "ring_move_before_prepick_run62": bool(cm_before),
                "fix_commit_track": w["trk"], "fix_ringT": w["trk_h"],
                "fix_predicts": trk_name(name, exp), "duplicate_with_fix": dup_a,
            })
        fix_replay[name] = {"music_windows": len(items), "duplicates_run62": dup_before,
                            "duplicates_predicted_with_fix": dup_after, "items": items}

    # ---------- fix_commits (v0.14.0 early history commit on state5_eval entry) ----------
    fix_out = {}
    for sh, name in OURS.items():
        tl = PM_TL if name == "PM" else MOB_TL
        rows = [f for f in fixes if f[1] == sh]
        items = []
        for f in rows:
            i = tl.index(f[3]) if f[3] in tl else -1
            exp = tl[(i + 1) % len(tl)] if i >= 0 else "?"
            sq = [x for x in seq if x[1] == sh and f[0] <= x[0] <= f[0] + 500]
            chosen = "-"
            setup_obj = None
            dt = None
            ringT_pick = None
            if sq:
                q = sq[0]
                dt = q[0] - f[0]
                ringT_pick = q[4]
                stp = [x for x in setups if x[1] == sh and x[3] == "1" and q[0] <= x[0] <= q[0] + 200]
                chosen = ptr_hash[name].get(stp[0][4], "?") if stp else "-"
                setup_obj = stp[0][2] if stp else None
            moved = (f[5] or "").split("->")[0] != (f[5] or "").split("->")[-1]
            items.append({
                "t_ms": f[0], "obj": f[2], "started_trk_h": f[3], "started": trk_name(name, f[3]),
                "tl_index": i, "ringT": f[5], "ring_moved": moved, "p310": f[6], "f94": f[7],
                "d9c": f[8], "st61c": f[9], "d350": f[12],
                "next_prepick_dt_ms": dt, "next_prepick_ringT": ringT_pick, "next_prepick_chosen_h": chosen,
                "next_prepick_chosen": trk_name(name, chosen), "next_setup_obj": setup_obj,
                "expected_successor": trk_name(name, exp),
                "successor_ok": chosen == exp, "duplicate": chosen == f[3],
            })
        fix_out[name] = {"count": len(rows), "ring_moves": sum(1 for x in items if x["ring_moved"]),
                         "successor_ok": sum(1 for x in items if x["successor_ok"]),
                         "duplicates": sum(1 for x in items if x["duplicate"]), "items": items}

    # ---------- seq_pick ----------
    seq_out = {}
    for sh, name in OURS.items():
        rows = [s for s in seq if s[1] == sh]
        changed = [s for s in rows if (s[4] or "").split("->")[0] != (s[4] or "").split("->")[-1]]
        seq_out[name] = {
            "calls": len(rows),
            "ring_changes": len(changed),
            "ring_changes_detail": [{"t_ms": s[0], "ringT": s[4], "trk_h": s[6], "trk": trk_name(name, s[6]),
                                     "st61c": s[3]} for s in changed],
            "first": {"t_ms": rows[0][0], "ringT": rows[0][4], "trk_h": rows[0][6],
                      "trk": trk_name(name, rows[0][6]), "st61c": rows[0][3]} if rows else None,
            "last": {"t_ms": rows[-1][0], "ringT": rows[-1][4], "trk_h": rows[-1][6],
                     "trk": trk_name(name, rows[-1][6]), "st61c": rows[-1][3]} if rows else None,
        }

    # first failed pick at InitStations
    init_picks = {}
    for sh, name in OURS.items():
        ps = [p for p in picks if p[1] == sh and p[0] < 37000]
        init_picks[name] = [{"t_ms": p[0], "type": p[2], "trk_ptr": p[3], "trk_h": ptr_hash[name].get(p[3], "?"),
                             "trk": trk_name(name, ptr_hash[name].get(p[3], "?")), "out00": p[4],
                             "w44": p[5], "ret": p[6]} for p in ps]

    # ---------- probe / c208 / vise / launcher ----------
    meta = {"hooks": hook_hdr, "hooks_ok": sum(1 for v in hook_status.values() if v == "ok(0)"),
            "hooks_total": len(hook_status), "hook_status": hook_status, "columns": columns,
            "t_first_ms": t_first, "t_last_ms": t_last, "span_s": round((t_last - t_first) / 1000.0, 3) if t_first else None,
            "rows": total_rows, "row_kinds": dict(sorted(row_kinds.items()))}
    probe = {}
    pp = logs / "probe.log"
    if pp.is_file():
        with open_text(pp) as f:
            for i, line in enumerate(f):
                if i < 3 and line.startswith("==="):
                    m = re.search(r"konchelga probe attach pid=(\S+) tid=(\d+)", line)
                    if m:
                        probe["attach_pid"] = m.group(1)
                        probe["attach_tid"] = int(m.group(2))
                if "InitStations call #" in line:
                    probe.setdefault("init_calls", []).append(line.strip()[:160])
                if "title image mapped" in line:
                    probe["title_mapped"] = line.strip()[:120]
                if i > 60:
                    break
        probe["size"] = pp.stat().st_size
    c208 = {}
    cp = logs / "c208.log"
    if cp.is_file():
        with open_text(cp) as f:
            ok = 0
            for line in f:
                if line.startswith("# hook") and "status=ok(0)" in line:
                    ok += 1
            c208["hooks_ok"] = ok
        c208["size"] = cp.stat().st_size
    vise = {}
    vp = logs / "vise.log"
    if vp.is_file():
        with open_text(vp) as f:
            txt = f.read()
        m = re.findall(r"loaded=(\d+)[^\n]*failed=(\d+)", txt)
        if m:
            vise["loaded_failed"] = m[-1]
        vise["tail"] = txt.strip().splitlines()[-6:]
    launcher = {}
    lp = logs / "launcher.log"
    if lp.is_file():
        with gzip.open(lp, "rt", encoding="utf-8", errors="replace") if lp.suffix == ".gz" else open(lp, "r", encoding="utf-8", errors="replace") as f:
            lines = []
            for line in f:
                lines.append(line.rstrip("\n"))
                if len(lines) > 400000:
                    lines = lines[-200000:]
        launcher["lines"] = len(lines)
        launcher["tail"] = lines[-3:]

    summary = {
        "run": 63,
        "session": 123,
        "version": "0.47.0",
        "date": "2026-12-25",
        "probe_version": "0.42.0",
        "hooks_version": hook_hdr.get("version"),
        "meta": meta,
        "probe": probe,
        "c208": c208,
        "vise": vise,
        "launcher": launcher,
        "stations": stations_out,
        "init_picks": init_picks,
        "sched_fire": {"count": len(fires), "t_params": dict(fire_t), "stations": len(fire_stations),
                       "our": our_fires, "resched_our": res_summary},
        "commits": commits_out,
        "commit_caller_by_cat": whitelist_ctrl,
        "fix_replay": fix_replay,
        "fix_commits": fix_out,
        "seq_pick": seq_out,
    }
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
