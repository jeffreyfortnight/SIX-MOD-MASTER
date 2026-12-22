#!/usr/bin/env python3
"""Run 48 analysis (session 99): leafwatch dynamics, state_set author, A2 deck, cadence.

Offline only. Reads probe.log (and hooks.log if present) from one or more launches, splits by
attach markers, and reconstructs per-launch timelines without ever inferring audibility. Hook
signals (state_set, bundle_dtor, kill) are reported only when hooks.log exists; a missing
hooks.log is stated explicitly (VISE not loaded), never guessed.

Our track is identified by parent q1c0 low 16 bits == 0x137e (our class-8 container key
ordinal, see evidence/run46/RE/BUNDLE_ANATOMY.md); stock 2 PHONES is 0x0fdf.
"""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

PROBE_LAUNCH = '=== konchelga probe attach'
HOOKS_LAUNCH = '# konchelga runtime hooks'
OUR_Q1C0_KEY = 0x137e
TWO_PHONES_Q1C0_KEY = 0x0fdf
MAX_CADENCE_GAP_MS = 400
# The four FUN_140017050 leaf-return-0 conditions (read in code, RELEASE_CHAIN.md §3).
LEAF_ZERO_CONDITIONS = ('h21c=0xffff', 'slot16=unreadable', 'slot16+8=-1', 'slot_flag=0')


def split_by_marker(lines, marker):
    """Return a list of launch line-lists, split on lines starting with `marker`."""
    out, cur = [], []
    for line in lines:
        if line.startswith(marker):
            if cur:
                out.append(cur)
            cur = [line]
        elif cur:
            cur.append(line)
    if cur:
        out.append(cur)
    return out


def kv_fields(fields):
    """Parse tab-separated k=v fields after the fixed prefix; last value wins."""
    d = {}
    for f in fields:
        if '=' in f:
            k, v = f.split('=', 1)
            d[k] = v
    return d


def parse_leafwatch(lines):
    """Parse `leafwatch` rows into dicts with typed t_abs and fields."""
    rows = []
    for line in lines:
        parts = line.split('\t')
        if len(parts) < 11 or parts[1] != 'leafwatch':
            continue
        d = kv_fields(parts[3:])
        d['t_abs'] = int(parts[0])
        d['label'] = parts[2]
        rows.append(d)
    return rows


def cadence(rows):
    """Max/mean gap between consecutive leafwatch rows (absolute ms)."""
    ts = [r['t_abs'] for r in rows]
    gaps = [b - a for a, b in zip(ts, ts[1:])]
    if not gaps:
        return {'rows': len(rows), 'max_gap_ms': None, 'mean_gap_ms': None, 'gaps_over_400': 0}
    return {
        'rows': len(rows),
        'max_gap_ms': max(gaps),
        'mean_gap_ms': round(sum(gaps) / len(gaps), 1),
        'gaps_over_400': sum(1 for g in gaps if g > MAX_CADENCE_GAP_MS),
    }


def q1c0_key(d):
    """Low 16 bits of parent q1c0 = container key ordinal; 0 when absent/unparseable."""
    try:
        return int(d['q1c0'], 16) & 0xffff
    except (KeyError, ValueError):
        return 0


def freeze_point(cont_rows, field='u120'):
    """First row index from which `field` no longer changes until the end (None if always moving)."""
    vals = [r.get(field, '') for r in cont_rows]
    if len(vals) < 2:
        return None
    last = vals[-1]
    for i in range(len(vals) - 2, -1, -1):
        if vals[i] != last:
            fp = i + 1
            return fp if fp < len(vals) - 1 else None  # need >=1 trailing row to confirm freeze
    return None


def slot16_plus8_is_minus1(slot16):
    """slot16 is 32 hex chars = two u32 dwords; +8 is the second dword (chars 16..24)."""
    if not re.fullmatch(r'[0-9a-f]{32}', slot16 or ''):
        return None
    return int(slot16[16:24], 16) == 0xffffffff


def provider_windows(rows, label):
    """Group leafwatch rows by provider pointer into lifetime windows."""
    by_prov = defaultdict(list)
    for r in rows:
        if r['label'] != label or r['prov'] == '0x0' or r['role'] == 'none':
            continue
        by_prov[r['prov']].append(r)
    out = []
    for prov, rs in by_prov.items():
        parents = [r for r in rs if r['role'] == 'parent']
        conts = [r for r in rs if r['role'] == 'cont']
        leaves = [r for r in rs if r['role'] == 'leaf']
        key = q1c0_key(parents[0]) if parents else 0
        f94s = sorted({r['f94'] for r in parents})
        states = sorted({r['state'] for r in parents})
        # cont u120 freeze
        fp = freeze_point(conts, 'u120')
        u120_freeze = None
        if fp is not None and fp > 0:
            u120_freeze = {
                'at_ms': conts[fp]['t_abs'] - rs[0]['t_abs'],
                'u120': conts[fp].get('u120'),
                'rows_after': len(conts) - fp,
            }
        # leaf health flags
        h21c_bad = sum(1 for r in leaves if r.get('h21c') == '0xffff')
        slot16_bad = sum(1 for r in leaves if r.get('slot16') in ('none', 'unreadable'))
        slot16_m8 = sum(1 for r in leaves if slot16_plus8_is_minus1(r.get('slot16')))
        out.append({
            'prov': prov,
            'q1c0_key': key,
            'track': 'ours' if key == OUR_Q1C0_KEY else ('2phones' if key == TWO_PHONES_Q1C0_KEY else 'other'),
            't_first': rs[0]['t_abs'], 't_last': rs[-1]['t_abs'],
            'dur_s': round((rs[-1]['t_abs'] - rs[0]['t_abs']) / 1000, 2),
            'states': states, 'f94': f94s,
            'rows': {'parent': len(parents), 'cont': len(conts), 'leaf': len(leaves)},
            'cont_u120_first': conts[0].get('u120') if conts else None,
            'cont_u120_last': conts[-1].get('u120') if conts else None,
            'cont_u120_freeze': u120_freeze,
            'leaf_conditions': {
                'h21c_ffff': h21c_bad, 'slot16_bad': slot16_bad, 'slot16_plus8_minus1': slot16_m8,
                'f94_2_leaves': len(leaves),
            },
        })
    out.sort(key=lambda x: x['t_first'])
    return out


def parse_state_set(lines):
    """Parse `state_set` hook lines and summarize state==3 callers."""
    events = []
    for line in lines:
        if '\tstate_set\t' not in line:
            continue
        d = kv_fields(line.split('\t')[3:])
        events.append(d)
    to3 = [e for e in events if e.get('state', '').endswith('->3')]
    return {
        'count': len(events),
        'to3': len(to3),
        'to3_callers': dict(Counter(e.get('caller', '?') for e in to3)),
        'to3_ours': sum(1 for e in to3 if e.get('pool') == '5'),
    }


def parse_hook_status(lines):
    return [l for l in lines if l.startswith('# hook ') and 'status=' in l]


def analyze(probe_lines, hooks_lines=None):
    """Analyze one launch (probe + optional hooks); returns a compact report dict."""
    rows = parse_leafwatch(probe_lines)
    cad = cadence(rows)
    res = {
        'leafwatch_total': len(rows),
        'cadence': cad,
        'cadence_ok': cad['gaps_over_400'] == 0,
        'ours': provider_windows(rows, 'ours'),
        'control': provider_windows(rows, 'control'),
    }
    if hooks_lines is not None:
        res['hooks'] = {
            'status_lines': parse_hook_status(hooks_lines),
            'state_set': parse_state_set(hooks_lines),
        }
        res['hooks_loaded'] = bool(parse_hook_status(hooks_lines))
    else:
        res['hooks_loaded'] = False
        res['hooks_note'] = 'hooks.log absent (VISE plugins not loaded); state_set unavailable'
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('logs', type=Path, help='folder with probe.log (and optional hooks.log)')
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    probe = (a.logs / 'probe.log').read_text(encoding='utf-8-sig', errors='replace').splitlines()
    hooks_path = a.logs / 'hooks.log'
    hooks = hooks_path.read_text(encoding='utf-8-sig', errors='replace').splitlines() if hooks_path.is_file() else None
    pl = split_by_marker(probe, PROBE_LAUNCH)
    hl = split_by_marker(hooks, HOOKS_LAUNCH) if hooks else [None] * len(pl)
    launches = []
    for i, p in enumerate(pl):
        h = hl[i] if i < len(hl) else None
        d = analyze(p, h)
        d['launch'] = i + 1
        launches.append(d)
    out = {
        'schema': 'run48-radio81/1',
        'launches': len(launches),
        'by_launch': launches,
        'hooks_loaded': any(x['hooks_loaded'] for x in launches),
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('w', encoding='utf-8') as f:
        json.dump(out, f, indent=2)
    print(f"launches={len(launches)} hooks_loaded={out['hooks_loaded']} -> {a.out}")


if __name__ == '__main__':
    main()
