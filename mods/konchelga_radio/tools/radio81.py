#!/usr/bin/env python3
"""Run 48/49 analysis: leafwatch dynamics, state_set author, A2 deck, cadence, timeline.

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
# Session 101 (run 50) ERRATA: caller -> branch, corrected after disassembly of FUN_144ddab50.
# Run 49 had 0x4ddafd9/0x4ddafc8 swapped by one call-site; the stop bit is provider+0xF8 & 0x10
# (NOT +0x1F; Ghidra printed param_1 + 0x1f for longlong* = +0xF8), writer FUN_144de2a30.
# See evidence/run50/RE/BIT1F_WRITERS.md and evidence/run50/PROTOCOL.md §1.
# Other callers: 0x4dda828 -> FUN_140017720 via FUN_144dda430; 0x4de26c6 / 0x20d7de9 ->
# FUN_144de2690 via vtable+0x78; 0x4ddafbb -> FUN_140017720 via vtable+0x78.
STATE3_BRANCH = {
    '0x4ddb0a2': 'steal-check FUN_1425a8640',
    '0x4ddafc8': 'bit +0xF8 & 0x10 (no live child / timeout 0xea61)',
    '0x4ddafd9': 'vtable+0x70 == 0 (normal tick said done)',
    '0x4dda828': 'FUN_144dda430 -> FUN_140017720 (tick case 3)',
    '0x4ddafbb': 'vtable+0x78 -> FUN_140017720',
    '0x4de26c6': 'FUN_144de2690 via FUN_144de26e0',
    '0x20d7de9': 'parent vtable+0x78 -> FUN_144de2690',
    '0x4de26d8': 'tail jmp FUN_144de2690 (caller unknown)',
    '0x17739': 'tail jmp FUN_140017720 (caller unknown)',
}
WAVE_FIELDS = ('w+0x00', 'w+0x840', 'w+0xd0', 'd0+0x08', 'd0+0x10', 'd0+0x16', 'd0+0x19', 'w+0x120',
               'w+0xc0', 'c0+4', 'c0+0xc')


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
        # v0.35.0: ungated pf8/p7f and A2 R1 station/deck discriminator fields.
        pf8_vals = sorted({r.get('pf8', '?') for r in rs if 'pf8' in r})
        p7f_vals = sorted({r.get('p7f', '?') for r in rs if 'p7f' in r})
        out.append({
            'prov': prov,
            'deck': parents[0].get('deck') if parents else None,
            'slot': parents[0].get('slot') if parents else None,
            'pool': parents[0].get('pool') if parents else None,
            'prov_ptr': parents[0].get('prov_ptr') if parents else None,
            'pf8': pf8_vals, 'p7f': p7f_vals,
            'st20': parents[0].get('st20') if parents else None,
            'st28': parents[0].get('st28') if parents else None,
            'd60': parents[0].get('d60') if parents else None,
            'd61': parents[0].get('d61') if parents else None,
            'd62': parents[0].get('d62') if parents else None,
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


def norm_ptr(s):
    """Normalize a pointer string (hex with/without 0x, leading zeros) to lowercase hex digits."""
    if not s:
        return ''
    s = s.lower()
    if s.startswith('0x'):
        s = s[2:]
    return s.lstrip('0')


def vtbl_class(s):
    """Low 16 bits of a vtable RVA / (base_lo + RVA) — invariant to ASLR base_lo.

    detour19 logs `vtbl` = low32 of *(u64*)provider = base_lo + RVA; leafwatch logs
    `vtbl=0x65f9580(parent)` = RVA. Low 16 bits match for the same vtable across launches
    (e.g. PARENT_VT 0x65f9580 -> 0x9580, seen as 0x7a4a9580 / 0xb6cc9580 in hooks.log).
    """
    try:
        return int(s, 16) & 0xffff
    except (ValueError, TypeError):
        return None


def join_by_pointer(probe_lines, hooks_lines):
    """Join state_set <-> leafwatch by (provider pointer, vtable class), NOT by pool/slot.

    Session 102 (run 50 errata check): pool slots are reused, so matching on pool/slot — or
    even on pointer alone — mixes events from different objects that occupied the same address
    at different times. Bind by (norm_ptr, vtbl_class) and report, for each ours parent pointer:
      - its state_set 2->3 events (caller + pf8), i.e. how our frozen provider actually died;
      - bit-branch (caller=0x4ddafc8) events on the SAME pointer but a DIFFERENT vtbl class
        (these belong to another object that reused the address, not to our provider).
    """
    lw = parse_leafwatch(probe_lines)
    parents = {}
    for r in lw:
        if r.get('label') != 'ours' or r.get('role') != 'parent':
            continue
        ptr = norm_ptr(r.get('ptr'))
        vt = r.get('vtbl', '')
        m = re.search(r'0x([0-9a-f]+)', vt)
        vc = vtbl_class('0x' + m.group(1)) if m else None
        if not ptr or vc is None:
            continue
        key = (ptr, vc)
        if key not in parents:
            parents[key] = {'ptr': '0x' + ptr, 'vtbl': vt, 'vtbl_class': vc,
                            'prov': r.get('prov'), 'deck': r.get('deck'),
                            'slot': r.get('slot'), 'pool': r.get('pool'),
                            't_first': r['t_abs'], 't_last': r['t_abs'], 'rows': 0}
        parents[key]['t_last'] = r['t_abs']
        parents[key]['rows'] += 1
    our_ptrs = {k[0] for k in parents}
    our_classes = {k[1] for k in parents}
    to3 = defaultdict(list)
    bit_branch = defaultdict(list)
    for line in hooks_lines or []:
        if '\tstate_set\t' not in line or line.startswith('#'):
            continue
        d = kv_fields(line.split('\t')[3:])
        ptr = norm_ptr(d.get('prov'))
        vc = vtbl_class(d.get('vtbl'))
        if ptr not in our_ptrs or vc is None:
            continue
        rec = {'caller': d.get('caller'), 'pf8': d.get('pf8'), 'state': d.get('state'),
               'vtbl': d.get('vtbl'), 'vtbl_class': vc, 'slot': d.get('slot'), 'pool': d.get('pool'),
               'hooks_t': int(line.split('\t')[0])}
        if d.get('state', '').endswith('->3'):
            to3[(ptr, vc)].append(rec)
        if d.get('caller') == '0x4ddafc8' and rec['pf8'] and (int(rec['pf8'], 16) & 0x10):
            bit_branch[ptr].append(rec)
    out = []
    for key, p in sorted(parents.items(), key=lambda x: x[1]['t_first']):
        ptr = key[0]
        p['state_to3'] = to3.get(key, [])
        p['state_to3_callers'] = dict(Counter(e['caller'] for e in p['state_to3']))
        # bit-branch events on same pointer, split by whether vtbl class matches ours
        bb = bit_branch.get(ptr, [])
        p['bit_branch_same_ptr'] = {
            'total': len(bb),
            'matching_vtbl_class': sum(1 for e in bb if e['vtbl_class'] in our_classes),
            'other_vtbl_class': sum(1 for e in bb if e['vtbl_class'] not in our_classes),
            'other_vtbl_classes': dict(Counter(hex(e['vtbl_class']) for e in bb
                                              if e['vtbl_class'] not in our_classes)),
        }
        out.append(p)
    return out


def freeze_field(rows, field):
    """First row from which `field` stops changing to end of window (None if always moving)."""
    vals = [r.get(field, '') for r in rows]
    if len(vals) < 3:
        return None
    last = vals[-1]
    for i in range(len(vals) - 2, -1, -1):
        if vals[i] != last:
            fp = i + 1
            return {'at_ms': rows[fp]['t_abs'] - rows[0]['t_abs'], 'value': last,
                    'rows_after': len(rows) - fp} if fp < len(rows) - 1 else None
    return None


def wave_summary(rows):
    """Distinct read-only wave-field values for one provider window (v0.33.0 rows)."""
    waves = [r for r in rows if r.get('role') == 'wave']
    if not waves:
        return {'rows': 0, 'note': 'no wave rows (probe < v0.33.0?)'}
    out = {'rows': len(waves), 'distinct': {}}
    for f in WAVE_FIELDS:
        vals = sorted({r.get(f, '?') for r in waves})
        out['distinct'][f] = vals if len(vals) <= 3 else vals[:3] + [f'+{len(vals)-3} more']
    return out


def parse_bitflip(lines):
    """Parse v0.34.0 `bitflip` rows: flag-transition events with stop-bit / position context.

    Emitted once per tick where f7/f8/f9/f1f changed for an observed provider role
    (parent/cont/leaf). `bit10` is the stop-bit (+0xF8 & 0x10) 0->1/1->0 transition;
    `t48` (provider+0x48 wait timestamp) and `nowtbl` are the wait timer inputs.
    """
    out = []
    for line in lines:
        parts = line.split('\t')
        if len(parts) < 5 or parts[1] != 'bitflip':
            continue
        d = kv_fields(parts[3:])
        d['t_abs'] = int(parts[0])
        d['label'] = parts[2]
        out.append(d)
    return out


def bitflip_summary(rows):
    """Aggregate bitflip rows: counts, stop-bit transitions, t48/nowtbl evidence."""
    if not rows:
        return {'rows': 0, 'bit10_0to1': 0, 'bit10_1to0': 0, 't48_nonzero': 0,
                'notes': 'no bitflip rows (probe < v0.34.0?)'}
    up = sum(1 for r in rows if r.get('bit10') == '0->1')
    down = sum(1 for r in rows if r.get('bit10') == '1->0')
    t48_nz = sum(1 for r in rows if r.get('t48') not in (None, '0x00000000', '0'))
    return {
        'rows': len(rows),
        'ours': sum(1 for r in rows if r.get('label') == 'ours'),
        'control': sum(1 for r in rows if r.get('label') == 'control'),
        'bit10_0to1': up, 'bit10_1to0': down,
        't48_nonzero': t48_nz,
        'f8_transitions': dict(Counter(r.get('f8', '?') for r in rows)),
        'expired_1': sum(1 for r in rows if r.get('expired') == '1'),
        'by_role': dict(Counter(r.get('role', '?') for r in rows)),
    }


def parse_wavevt(lines):
    """Parse one-shot v0.34.0 `role=wavevt` rows (wave-object vtable RVA dump)."""
    out = []
    for line in lines:
        parts = line.split('\t')
        if len(parts) < 6 or parts[1] != 'leafwatch' or 'role=wavevt' not in line:
            continue
        d = kv_fields(parts[3:])
        d['t_abs'] = int(parts[0])
        d['label'] = parts[2]
        d['vt'] = [d.get(f'vt{i}') for i in range(8)]
        out.append(d)
    return out


def parse_s4_gate(lines):
    """Parse `s4_gate` lines: gate inputs for decks stuck in state 4 (A2)."""
    out = []
    for line in lines:
        if ' s4_gate ' not in line:
            continue
        d = kv_fields(line.split())
        out.append({
            'deck': d.get('deck'), 'state': d.get('state'), 'handle': d.get('handle'),
            'f94': d.get('f94'), 'st61c': d.get('st61c'), 'prov': d.get('prov'),
            'gate_limit': d.get('gate_limit'), 'gate_v': d.get('gate_v'),
            'gate_w': d.get('gate_w'), 'gate_b': d.get('gate_b'),
            'gate_r1': d.get('gate_r1'), 'gate_r2': d.get('gate_r2'), 'gate_ep': d.get('gate_ep'),
            'g1': d.get('g1'),
            'g2': d.get('g2'), 'p340': d.get('p340'),
        })
    return out


def parse_voice(lines):
    """Parse one-shot `voice` rows (hooks v0.11.0 detour20 voice_start -> bridge -> probe v0.36.0)."""
    out = []
    for line in lines:
        parts = line.split('\t')
        if len(parts) < 3 or parts[1] != 'voice':
            continue
        d = kv_fields(parts[2:])
        try:
            d['t_abs'] = int(parts[0])
        except ValueError:
            continue
        out.append(d)
    return out


def parse_ring(lines):
    """Parse periodic `ring` rows (probe v0.36.0): decoder+0x100 ring, voice pos, song."""
    out = []
    for line in lines:
        parts = line.split('\t')
        if len(parts) < 3 or parts[1] != 'ring':
            continue
        d = kv_fields(parts[2:])
        try:
            d['t_abs'] = int(parts[0])
        except ValueError:
            continue
        out.append(d)
    return out


def parse_tagged_rows(lines, tag):
    """Parse periodic rows of the shape `<t_abs>\\t<tag>\\t<k=v>...` (probe v0.38.0)."""
    out = []
    for line in lines:
        parts = line.split('\t')
        if len(parts) < 3 or parts[1] != tag:
            continue
        d = kv_fields(parts[2:])
        # handle rows carry a bare label token (ours/control) before the k=v fields
        if '=' not in parts[2]:
            d['label'] = parts[2]
        try:
            d['t_abs'] = int(parts[0])
        except ValueError:
            continue
        out.append(d)
    return out


def cache_summary(rows):
    """Summary of our per-wave cache snapshots (song=4990)."""
    ours = [r for r in rows if r.get('song') == '4990']
    def _rng(key, src):
        vals = [x for x in (_num(r.get(key)) for r in src) if x is not None]
        return (min(vals), max(vals)) if vals else (None, None)
    return {
        'rows': len(rows), 'ours': len(ours),
        'own_min': _rng('owns', ours), 'loaded_min': _rng('loaded', ours),
        'evicted_max': _rng('evicted', ours), 'free_min': _rng('free', ours),
        'last': ours[-1] if ours else (rows[-1] if rows else None),
    }


def decseek_summary(rows):
    """Summary of pump gate / active block / seek counters per decoder.

    Schema run54-radio81/6 (probe v0.40.0, A1_TRANSFER): adds `stop_branches` (histogram of the
    derived pump return-0 branch: gate_b8 / gate_c0 / consume / blk_st / eof / skip_page /
    space / vta8_custom / vta8_len / pass / seek_unknown), `last_stop_branch`, `len_ok`,
    `ring_free` (cap-fill min/max), `free_xapu` (min/max), `blkq` (last `q0/q1`), `blk_st_values`.
    """
    groups = defaultdict(list)
    for r in rows:
        groups[(r.get('dec'), r.get('sid'))].append(r)
    out = []
    for (dec, sid), rs in groups.items():
        branches = Counter(r.get('stop_branch') for r in rs if r.get('stop_branch') is not None)
        ring_free = [x for x in (_num(r.get('ring_free')) for r in rs) if x is not None]
        free_xapu = [x for x in (_num(r.get('free_xapu')) for r in rs) if x is not None]
        out.append({
            'dec': dec, 'sid': sid, 'rows': len(rs), 'song': rs[0].get('song'),
            'gate_b8': rs[0].get('gate_b8'), 'gate_c0': rs[0].get('gate_c0'),
            'vta8_ok': rs[0].get('vta8_ok'),
            'blk_cnt': (rs[0].get('blk_cnt'), rs[-1].get('blk_cnt')),
            'blk_lim': rs[0].get('blk_lim'), 'blk_st': rs[0].get('blk_st'),
            'blk_st_values': sorted({r.get('blk_st') for r in rs if r.get('blk_st') is not None}),
            'seek0': rs[0].get('seek0'), 'gate': rs[0].get('gate'),
            'act': rs[0].get('act'), 'f9': rs[0].get('f9'),
            'stop_branches': dict(branches),
            'last_stop_branch': rs[-1].get('stop_branch'),
            'len_ok': rs[0].get('len_ok'),
            'ring_free': (min(ring_free), max(ring_free)) if ring_free else (None, None),
            'free_xapu': (min(free_xapu), max(free_xapu)) if free_xapu else (None, None),
            'blkq': rs[-1].get('blkq'),
            'last': rs[-1],
        })
    return out


HANDLE_VW_KEYS = ('vw_total', 'vw_hits', 'vw_p3', 'vw_p4', 'vw_r1b', 'vw_r1a', 'vw_v', 'vw_w',
                  'vw_caller', 'vw_age_ms')


def handle_summary(rows):
    """Time-series of voice handle gate v/w/b + refcounts + epoch for our deck.

    Schema run54-radio81/6 (probe v0.40.0): adds `gate_ok_values` and the v-writer bridge fields
    `vw_total_max`, `vw_hits_max`, `vw_last` (last row's h/v/w/r1/r2/gate_ok + vw_*; D63 fix
    means v/w/r1/r2 come from the dereferenced voice manager now).
    """
    ours = [r for r in rows if r.get('label') == 'ours']
    hits = [x for x in (_num(r.get('vw_hits')) for r in ours) if x is not None]
    totals = [x for x in (_num(r.get('vw_total')) for r in ours) if x is not None]
    last = ours[-1] if ours else None
    vw_last = None
    if last is not None:
        vw_last = {k: last.get(k) for k in ('h', 'v', 'w', 'r1', 'r2', 'gate_ok') + HANDLE_VW_KEYS}
    return {
        'rows': len(ours),
        'v_values': sorted({r.get('v') for r in ours}),
        'r2_values': sorted({r.get('r2') for r in ours}),
        'gate_ok_values': sorted({r.get('gate_ok') for r in ours}),
        'ep_max': max((x for x in (_num(r.get('ep')) for r in ours) if x is not None), default=None),
        'vw_total_max': max(totals) if totals else None,
        'vw_hits_max': max(hits) if hits else None,
        'vw_last': vw_last,
        'last': last,
    }


def vwriter_summary(rows):
    """`v_writer` rows from Local\\KonchelgaVWriterBridge.v1 (hooks v0.12.0 detour21 on
    FUN_140035c50, the only non-zero v writer): per-handle call counts + last record."""
    by_h = defaultdict(int)
    for r in rows:
        by_h[str(r.get('h'))] += 1
    return {
        'rows': len(rows),
        'by_h': dict(sorted(by_h.items(), key=lambda kv: (-kv[1], kv[0]))[:16]),
        'rows_r1_before_1': sum(1 for r in rows if r.get('r1_before') == '1'),
        'rows_with_param4': sum(1 for r in rows if _num(r.get('param_4')) not in (None, 0)),
        'first': rows[0] if rows else None,
        'last': rows[-1] if rows else None,
    }


def _num(v, default=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def ring_summary(rows):
    """Per-decoder ring summary: fill/free range, pos/total first-last, song, stuck flags."""
    out = []
    groups = defaultdict(list)
    for r in rows:
        groups[(r.get('dec'), r.get('sid'))].append(r)
    for (dec, sid), rs in groups.items():
        fills = [x for x in (_num(r.get('fill')) for r in rs) if x is not None]
        frees = [x for x in (_num(r.get('free')) for r in rs) if x is not None]
        poss = [x for x in (_num(r.get('pos')) for r in rs) if x is not None]
        out.append({
            'dec': dec, 'sid': sid, 'rows': len(rs), 'dec_ok': rs[0].get('dec_ok'),
            'song': rs[0].get('song'), 'total': rs[0].get('total'),
            'fill_min': min(fills) if fills else None, 'fill_max': max(fills) if fills else None,
            'fill_last': fills[-1] if fills else None,
            'free_min': min(frees) if frees else None,
            'pos_first': poss[0] if poss else None, 'pos_last': poss[-1] if poss else None,
            'pos_stuck': len(poss) > 1 and poss[0] == poss[-1],
            'pos_zero': bool(poss) and all(x == 0 for x in poss),
            'fill_zero': bool(fills) and all(x == 0 for x in fills),
        })
    return out


def timeline(rows, hooks_lines, prov, t_first, t_last, caller_branch=None, slot=None, pool=None):
    """Event timeline for one target provider window: f94 -> freeze -> state_set -> dtor -> kill.

    Hook logs use the provider *pointer* while leafwatch uses the pool-slot id, so hook events
    are matched by (pool, slot) when supplied; never by a guessed pointer.
    """
    caller_branch = caller_branch or STATE3_BRANCH
    events = []
    for r in rows:
        if r.get('prov') != prov:
            continue
        if r.get('role') == 'parent' and r.get('f94') == '2':
            events.append((r['t_abs'], 'f94=2', f"state={r.get('state')}"))
            break
    cont = [r for r in rows if r.get('prov') == prov and r.get('role') == 'cont']
    for field, name in (('u120', 'u120 freeze'), ('s1', 'slot16.s1 freeze'), ('w+0x840', 'wave status freeze')):
        fp = freeze_field(cont, field)
        if fp:
            events.append((cont[0]['t_abs'] + fp['at_ms'], name, str(fp['value'])))
    if hooks_lines:
        # hooks.log t = GetTickCount64() - g_t0 (relative to each launch), probe t = absolute
        # GetTickCount64(). Align by first numeric line of each launch, never guess a delta.
        hook_ts = [int(l.split('\t')[0]) for l in hooks_lines
                   if l.split('\t') and l.split('\t')[0].isdigit()]
        h_first = min(hook_ts) if hook_ts else 0
        p_first = min(r['t_abs'] for r in rows) if rows else 0
        for line in hooks_lines:
            parts = line.split('\t')
            if len(parts) < 4 or not parts[0].isdigit():
                continue
            t = p_first + (int(parts[0]) - h_first)
            if not (t_first <= t <= t_last):
                continue
            if '\tstate_set\t' in line:
                d = kv_fields(parts[3:])
                same_slot = (slot is None or d.get('slot') == slot) and (pool is None or d.get('pool') == pool)
                if same_slot and d.get('state', '').endswith('->3'):
                    c = d.get('caller', '?')
                    events.append((t, 'state_set ->3',
                                   f"caller={c} {caller_branch.get(c, 'unmapped')} slot={d.get('slot')}"))
            elif '\tbundle_dtor\t' in line:
                d = kv_fields(parts[3:])
                if (slot is None or d.get('slot') == slot) and (pool is None or d.get('pool') == pool):
                    events.append((t, 'bundle_dtor', d.get('caller', '?')))
            elif '\tkill\t' in line:
                d = kv_fields(parts[3:])
                if slot is None or d.get('slot') == slot:
                    events.append((t, 'kill', d.get('reason', d.get('new_state', ''))))
    events.sort(key=lambda x: (x[0], x[1]))
    return [{'t_abs': t, 'event': e, 'detail': det} for t, e, det in events]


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
    # Session 100 (v0.33.0): s1/wave freeze + ordered timeline for our target windows.
    for w in res['ours']:
        if w['track'] != 'ours':
            continue
        wrs = [r for r in rows if r.get('prov') == w['prov']]
        cont = [r for r in wrs if r.get('role') == 'cont']
        w['cont_s1_first'] = cont[0].get('s1') if cont else None
        w['cont_s1_last'] = cont[-1].get('s1') if cont else None
        w['cont_s1_freeze'] = freeze_field(cont, 's1')
        w['wave'] = wave_summary(wrs)
        w['timeline'] = timeline(rows, hooks_lines, w['prov'], w['t_first'], w['t_last'],
                                 slot=w.get('slot'), pool=w.get('pool'))
    # A2: decks in state 4 with our duration (196.3410) vs stock promoted decks.
    gates = parse_s4_gate(probe_lines)
    our_decks = {w.get('deck') for w in res['ours'] if w['track'] == 'ours'}
    res['a2'] = {
        'our_stuck': [g for g in gates if g['state'] == '4->4' and g.get('deck') in our_decks],
        'stock_promoted': [g for g in gates if g['state'] == '5->5'][:3],
        'gate_total': len(gates),
    }
    # Session 104 (probe v0.36.0): voice_start bridge captures and periodic ring rows (A1).
    res['voice'] = parse_voice(probe_lines)
    ring_rows = parse_ring(probe_lines)
    res['ring_rows'] = len(ring_rows)
    res['ring'] = ring_summary(ring_rows)
    # Session 106 (probe v0.38.0): cache / decseek / handle discriminators (A1/A2 root).
    res['cache'] = cache_summary(parse_tagged_rows(probe_lines, 'cache'))
    res['decseek'] = decseek_summary(parse_tagged_rows(probe_lines, 'decseek'))
    res['handle'] = handle_summary(parse_tagged_rows(probe_lines, 'handle'))
    # Session 108 (probe v0.40.0 + hooks v0.12.0): v-writer bridge rows (A2).
    res['v_writer'] = vwriter_summary(parse_tagged_rows(probe_lines, 'v_writer'))
    bf = parse_bitflip(probe_lines)
    res['bitflip'] = bitflip_summary(bf)
    res['bitflip_events'] = bf
    wv = parse_wavevt(probe_lines)
    res['wavevt'] = [{'t_abs': w['t_abs'], 'label': w['label'], 'prov': w.get('prov'),
                      'ptr': w.get('ptr'), 'wave': w.get('wave'), 'vt': w['vt']} for w in wv]
    if hooks_lines is not None:
        res['join_by_pointer'] = join_by_pointer(probe_lines, hooks_lines)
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
        'schema': 'run54-radio81/6',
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
