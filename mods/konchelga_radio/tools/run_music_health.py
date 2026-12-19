#!/usr/bin/env python3
"""tools/run_music_health.py — здоровье музыки vs перебивок по логу хуков.

Классификация: duration >= 60 с = музыка (блочный стриминг), < 60 с = перебивка/джингл.
Для каждого дека (эпизода жизни объекта) считается, растут ли часы (position), сколько он
живёт и были ли остановки часов.

  python tools/run_music_health.py --log evidence/run22/run/konchelga_runtime_hooks.log \
         --segment -1 --json evidence/run22/music-health.json
  python tools/run_music_health.py --log ... --all-segments --json ... --quiet

Важно (см. run22/ANALYSIS.md, F15): часы `position` тикают и у молчащего дека, поэтому
"advancing" — необходимое, но НЕ достаточное условие слышимого звука. Скрипт даёт
объективную картину: какие деки жили, какой длины, росли ли часы, где были разрывы.

Адреса объектов переиспользуются после освобождения дека, поэтому записи группируются в
эпизоды: разрыв > EPISODE_GAP_MS без записей по тому же адресу начинает новый эпизод.
"""
import argparse
import collections
import json
from pathlib import Path

MUSIC_MIN_S = 60.0
HEADER = "# konchelga runtime hooks"
EPISODE_GAP_MS = 10000
WRAP_JUMP_S = 5.0      # падение позиции больше этого = новый круг/перезапуск, не остановка
STALL_MIN_MS = 1000    # минимальный интервал между пробами для оценки остановки
STALL_FRAC = 0.25      # dp < STALL_FRAC * dt => часы стоят


def split_segments(lines):
    heads = [i for i, l in enumerate(lines) if l.startswith(HEADER)]
    segs = []
    for n, lo in enumerate(heads):
        hi = heads[n + 1] if n + 1 < len(heads) else len(lines)
        segs.append((lo, hi, lines[lo].strip()))
    return segs


def parse(lines):
    out = []
    for l in lines:
        f = l.split("\t")
        if len(f) > 2 and f[0].isdigit():
            r = {"t": int(f[0]), "hook": f[2]}
            for x in f[3:]:
                if "=" in x:
                    k, v = x.split("=", 1)
                    r[k] = v
            out.append(r)
    return out


def _f(v, default=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def build_episodes(recs):
    """Эпизоды по адресам объектов: разрыв > EPISODE_GAP_MS или kill начинает новый эпизод."""
    by_obj = collections.defaultdict(list)
    for r in recs:
        o = r.get("obj")
        if o and r["hook"] in ("position", "duration", "state5_eval", "stream_setup", "kill", "stream_ready"):
            by_obj[o].append(r)

    episodes = []
    for o, rs in by_obj.items():
        rs.sort(key=lambda r: r["t"])
        cur, last_t, after_kill = None, None, False
        for r in rs:
            if cur is None or r["t"] - last_t > EPISODE_GAP_MS or after_kill:
                cur = {"obj": o, "recs": []}
                episodes.append(cur)
            cur["recs"].append(r)
            last_t = r["t"]
            after_kill = (r["hook"] == "kill")
    # эпизоды без единой пробы часов/длительности — не деки (одиночные kill/setup/ready), отбрасываем
    episodes = [e for e in episodes if any(r["hook"] in ("position", "duration") for r in e["recs"])]
    episodes.sort(key=lambda e: e["recs"][0]["t"])
    return episodes


def summarize_episode(e, dur_hint=None):
    rs = e["recs"]
    o = e["obj"]
    dur = dur_hint
    station = None
    pos = []
    kills = collections.Counter()
    setup_types = collections.Counter()
    eval_ret = collections.Counter()
    for r in rs:
        if r.get("station") and station is None:
            station = r["station"]
        if r["hook"] == "duration":
            d = _f(r.get("ret"))
            if d and d > 0:
                dur = d
        elif r["hook"] == "position":
            p = _f(r.get("ret"))
            if p is not None:
                pos.append((r["t"], p))
        elif r["hook"] == "kill":
            kills[r.get("reason", "?")] += 1
        elif r["hook"] == "stream_setup":
            setup_types[r.get("type", "?")] += 1
        elif r["hook"] == "state5_eval":
            eval_ret[r.get("ret", "?")] += 1
    kind = "unknown" if dur is None else ("music" if dur >= MUSIC_MIN_S else "jingle")

    # рост часов: сумма положительных приростов, число оборотов (сброс > WRAP_JUMP_S), остановки
    adv_total = 0.0
    wraps = 0
    stalls = []
    pos_up = pos_down = 0
    for (t0, p0), (t1, p1) in zip(pos, pos[1:]):
        dp, dt = p1 - p0, t1 - t0
        if dp < -WRAP_JUMP_S:
            wraps += 1
            pos_down += 1
            continue
        if dp > 0:
            adv_total += dp
            pos_up += 1
        elif dp < 0:
            pos_down += 1
        if dt >= STALL_MIN_MS and dp < STALL_FRAC * (dt / 1000.0):
            stalls.append({"t_s": round(t1 / 1000.0, 1), "dt_s": round(dt / 1000.0, 1), "dp": round(dp, 3)})
    if not pos:
        clock = "no_samples"
    elif len(pos) < 2:
        clock = "insufficient"
    elif not stalls and adv_total > 0.5:
        clock = "advancing"
    elif adv_total > 0.5:
        clock = "stalling"
    else:
        clock = "stalled"
    return {
        "obj": o,
        "station": station or "?",
        "kind": kind,
        "duration": round(dur, 4) if dur else None,
        "t_first_s": round(rs[0]["t"] / 1000.0, 2),
        "t_last_s": round(rs[-1]["t"] / 1000.0, 2),
        "life_s": round((rs[-1]["t"] - rs[0]["t"]) / 1000.0, 2),
        "setup_types": dict(setup_types),
        "kills": dict(kills),
        "eval_ret": dict(eval_ret),
        "pos_samples": len(pos),
        "pos_first": round(pos[0][1], 3) if pos else None,
        "pos_last": round(pos[-1][1], 3) if pos else None,
        "pos_advance_total": round(adv_total, 2),
        "pos_wraps": wraps,
        "pos_steps_up_down": [pos_up, pos_down],
        "clock": clock,
        "stalls_n": len(stalls),
        "stalls_head": stalls[:5],
    }


def analyze(recs):
    episodes = build_episodes(recs)
    # подсказка о длительности: последняя duration-запись того же адреса до начала эпизода
    dur_hist_by_obj = collections.defaultdict(list)
    for r in recs:
        if r["hook"] == "duration" and r.get("obj"):
            d = _f(r.get("ret"))
            if d and d > 0:
                dur_hist_by_obj[r["obj"]].append((r["t"], d))
    eps = []
    for e in episodes:
        t0 = e["recs"][0]["t"]
        hint = None
        for t, d in dur_hist_by_obj.get(e["obj"], []):
            if t <= t0:
                hint = d
        eps.append(summarize_episode(e, hint))

    type1 = collections.Counter()
    for r in recs:
        if r["hook"] == "stream_setup" and r.get("type") == "1":
            type1["all"] += 1

    # сводка по видам
    by_kind = {}
    for k in ("music", "jingle", "unknown"):
        sub = [e for e in eps if e["kind"] == k]
        by_kind[k] = {
            "episodes": len(sub),
            "with_position": sum(1 for e in sub if e["pos_samples"]),
            "clock_advancing": sum(1 for e in sub if e["clock"] == "advancing"),
            "clock_stalling": sum(1 for e in sub if e["clock"] == "stalling"),
            "clock_stalled": sum(1 for e in sub if e["clock"] == "stalled"),
            "clock_no_samples": sum(1 for e in sub if e["clock"] == "no_samples"),
            "clock_insufficient": sum(1 for e in sub if e["clock"] == "insufficient"),
        }

    # часы по 30-секундным бакетам: для каждого эпизода с позицией — растут ли часы в бакете
    buckets = collections.defaultdict(lambda: collections.defaultdict(list))
    ep_pos = {}
    for e, s in zip(episodes, eps):
        key = (s["obj"], s["t_first_s"])
        ps = [(r["t"], _f(r.get("ret"))) for r in e["recs"] if r["hook"] == "position"]
        ps = [(t, p) for t, p in ps if p is not None]
        ep_pos[key] = (s, ps)
    for key, (s, ps) in ep_pos.items():
        per_bucket = collections.defaultdict(list)
        for t, p in ps:
            per_bucket[t // 30000].append(p)
        for b, vals in per_bucket.items():
            if len(vals) < 2:
                continue
            adv_s = sum((b2 - a2) for a2, b2 in zip(vals, vals[1:]) if -WRAP_JUMP_S < b2 - a2)
            buckets[b][s["kind"]].append(adv_s > 0.5)
    health = []
    for k in sorted(buckets):
        row = {"t_from_s": k * 30}
        for kk, flags in buckets[k].items():
            row[kk] = {"episodes": len(flags), "advancing": sum(1 for f in flags if f)}
        health.append(row)

    return {
        "type1_setup_records": type1["all"],
        "duration_hist": dict(collections.Counter(
            round(_f(r.get("ret"), 0.0), 3) for r in recs if r["hook"] == "duration" and (_f(r.get("ret"), 0.0) or 0) > 0)),
        "by_kind": by_kind,
        "episodes": eps,
        "clock_health_per_30s": health,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", type=Path, required=True)
    ap.add_argument("--segment", type=int, default=-1, help="индекс сегмента (по умолчанию последний)")
    ap.add_argument("--all-segments", action="store_true", help="разобрать все сегменты (для сводки)")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    lines = a.log.read_text(encoding="utf-8", errors="replace").splitlines()
    segs = split_segments(lines)
    if not segs:
        raise SystemExit("no segments in log")

    if a.all_segments:
        out = {"log": str(a.log), "segments": []}
        for n, (lo, hi, hdr) in enumerate(segs):
            recs = parse(lines[lo:hi])
            if not recs:
                continue
            res = analyze(recs)
            res["segment"] = n
            res["lines"] = [lo, hi]
            res["header"] = hdr
            res["t_max_s"] = round(max(r["t"] for r in recs) / 1000.0, 2)
            out["segments"].append(res)
    else:
        lo, hi, hdr = segs[a.segment]
        recs = parse(lines[lo:hi])
        out = {"segment": [lo, hi], "header": hdr, "t_max_s": round(max(r["t"] for r in recs) / 1000.0, 2)}
        out.update(analyze(recs))

    text = json.dumps(out, indent=1, ensure_ascii=False)
    if not a.quiet:
        print(text[:6000])
    if a.json:
        a.json.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
