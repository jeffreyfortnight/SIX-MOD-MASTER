"""Run 31 analysis (session 78): BankSizes map probe, extra stock leaf windows, provider verdict.

Offline only. Reads probe.log + hooks.log from one or more launches in a single log pair
(launches are split by the probe/hook attach markers); never infers audibility.

Session 79: the runtime bank id in leaf.bank is the ordinal of the container key in the
relocation list (tail array at offset 4): distinct keys get 0,1,2,... in order of first
appearance.  Verified 9/9 against the stock windows of run 31; `bank_id_model` recomputes it
from the sounds metadata file.
"""
import argparse
import json
import re
import struct
from pathlib import Path

import radio73
from audit71 import window

STOCK_KEYS = {
    'good4u': 0x819ecf49,
    '2phones': 0xb28a65e1,
    'f1901': 0xa38835ed,
    'candy': 0xf0af6aeb,
    'dvno': 0x7fbcbd7c,
    'friends': 0xa55b962d,
    'heat': 0x9ab40c44,
    'lemon': 0x1de754fb,
    'wild': 0xadd33aae,
}
NEW_KEY = 0x4309e344
FULL = re.compile(r'store1_full: ([a-z0-9]+)@0x([0-9a-f]+):in\[class=8\]=([0-9a-f]{92})$')
BANKMAP = re.compile(r'bankmap: nbuckets=(\d+) ptr=(0x[0-9a-f]+)')
BKEY = re.compile(
    r'bankmap_key: (\w+) key=(0x[0-9a-f]{8}) (?:found handle=(0x[0-9a-f]+) bucket=(\d+) slot=(\d+) '
    r'probes=(\d+) size=(\d+) loaded=(\d+) header=(\d+) group=(0x[0-9a-f]+) flag=(\d+)'
    r'|notfound bucket=(\d+) h2=(0x[0-9a-f]+) empty_seen=(\w+) probes=(\d+))')
PROBE_LAUNCH = '=== konchelga probe attach'
HOOKS_LAUNCH = '# konchelga runtime hooks v'  # version-agnostic (v0.10.0 in run47+; run49 again)


def intern_ids(keys):
    """Runtime container ids: 0,1,2,... in order of first appearance of a distinct key."""
    seen = {}
    for k in keys:
        if k not in seen:
            seen[k] = len(seen)
    return seen


def reloc_keys(raw):
    """Container keys referenced by the leaf.bank relocation list (tail array at offset 4)."""
    import native_author as na
    m = na.Meta(raw)
    ref, _ = na.sound_ref_table(m)
    tail = m.tail
    tables = {}
    q = 0
    while q < len(tail):
        n = struct.unpack_from('<I', tail, q)[0]
        if q == ref:
            q += 4 + 8 * n
        else:
            tables[q] = list(struct.unpack_from(f'<{n}I', tail, q + 4))
            q += 4 + 4 * n
        if q >= len(tail):
            break
    return [struct.unpack_from('<I', raw, v)[0] for v in tables[4]]


def bank_id_model(raw):
    """Predicted runtime bank id for every container key of a sounds metadata file."""
    ids = intern_ids(reloc_keys(raw))
    out = {'distinct_keys': len(ids), 'predicted': {}}
    for name, key in STOCK_KEYS.items():
        if key in ids:
            out['predicted'][name] = ids[key]
    if NEW_KEY in ids:
        out['predicted']['new'] = ids[NEW_KEY]
    return out


def split_launches(probe, hooks):
    """Split probe/hooks lines into per-launch slices using their attach markers."""
    def bounds(lines, marker):
        idx = [i for i, line in enumerate(lines) if line.startswith(marker)]
        return [(start, idx[k + 1] if k + 1 < len(idx) else len(lines)) for k, start in enumerate(idx)]
    pb, hb = bounds(probe, PROBE_LAUNCH), bounds(hooks, HOOKS_LAUNCH)
    if not pb or len(pb) != len(hb):
        raise ValueError(f'launch markers differ: probe={len(pb)} hooks={len(hb)}')
    return [(probe[a:b], hooks[c:d]) for (a, b), (c, d) in zip(pb, hb)]


def parse_bankmap(lines):
    table = None
    keys = {}
    for line in lines:
        s = line.strip().lower()
        m = BANKMAP.search(s)
        if m:
            table = {'nbuckets': int(m[1]), 'ptr': m[2]}
            continue
        m = BKEY.search(s)
        if not m:
            continue
        name, key = m[1], int(m[2], 16)
        if m[3] is not None:
            keys[name] = dict(key=key, found=True, handle=int(m[3], 16), bucket=int(m[4]),
                              slot=int(m[5]), probes=int(m[6]), size=int(m[7]), loaded=int(m[8]),
                              header=int(m[9]), group=int(m[10], 16), flag=int(m[11]))
        else:
            keys[name] = dict(key=key, found=False, bucket=int(m[12]), h2=int(m[13], 16),
                              empty_seen=m[14] == 'true', probes=int(m[15]))
    return {'table': table, 'keys': keys}


def parse_windows(lines):
    groups = {}
    for n, line in enumerate(lines, 1):
        m = FULL.search(line.strip().lower())
        if not m:
            continue
        name, off, hx = m[1], int(m[2], 16), m[3]
        w = window(bytes.fromhex(hx))
        if 'next_defB' not in w:
            continue
        g = groups.setdefault(name, {})
        row = g.setdefault(hx, dict(first=n, count=0, offset=hex(off), **w))
        row.update(last=n, count=row['count'] + 1)
    return groups


def cross_check(bankmap, windows, model=None):
    out = {}
    for name, key in STOCK_KEYS.items():
        obs = windows.get(name, {})
        entry = bankmap['keys'].get(name)
        banks = sorted({int(v['next_bank'], 16) for v in obs.values()})
        rec = dict(container=hex(key), observed_banks=[hex(b) for b in banks],
                   variants=len(obs), samples=sum(v['count'] for v in obs.values()))
        if entry is not None:
            rec['map_found'] = entry['found']
            if entry['found']:
                rec['map_handle'] = hex(entry['handle'])
                rec['matches_handle'] = banks == [entry['handle']]
        else:
            rec['map_found'] = False
        if model is not None and name in model.get('predicted', {}):
            rec['model_id'] = hex(model['predicted'][name])
            rec['matches_model'] = banks == [model['predicted'][name]]
        out[name] = rec
    ours = windows.get('ours', {})
    rec = dict(observed_banks=[hex(b) for b in sorted({int(v['next_bank'], 16) for v in ours.values()})],
               variants=len(ours), samples=sum(v['count'] for v in ours.values()))
    if model is not None and 'new' in model.get('predicted', {}):
        rec['model_id'] = hex(model['predicted']['new'])
        rec['matches_model'] = rec['observed_banks'] == [rec['model_id']]
    out['ours'] = rec
    return out


def analyze(probe, hooks, static=None, model=None):
    result = {'bankmap': parse_bankmap(probe), 'windows': parse_windows(probe)}
    result['cross_check'] = cross_check(result['bankmap'], result['windows'], model)
    try:
        result['attempt'] = radio73.inspect(probe, hooks, static=static)
        result['status'] = result['attempt']['status']
    except ValueError as exc:
        result['attempt'] = None
        result['status'] = 'HOOKS_UNAVAILABLE: ' + str(exc)
    ours = result['windows'].get('ours', {})
    result['ours_banks'] = sorted({v['next_bank'] for v in ours.values()})
    result['new_key_in_map'] = result['bankmap']['keys'].get('new')
    result['audibility'] = 'OWNER_ONLY'
    return result


def analyze_logs(probe, hooks, model=None):
    """Analyze every launch found in the log pair; returns one report per launch."""
    out = []
    for k, (p, h) in enumerate(split_launches(probe, hooks), 1):
        data = analyze(p, h, model=model)
        data['launch'] = k
        out.append(data)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('logs', type=Path, help='folder with probe.log and hooks.log')
    p.add_argument('--layer', type=Path)
    p.add_argument('--awc', type=Path)
    p.add_argument('--sounds', type=Path, help='sounds metadata file for the bank-id model')
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    static = None
    if a.layer or a.awc:
        if not (a.layer and a.awc):
            p.error('use --layer and --awc together')
        static = window(bytes.fromhex(radio73.base.layer(a.layer, a.awc)['static_target']))
    model = bank_id_model(a.sounds.read_bytes()) if a.sounds else None
    raw = {n: (a.logs / n).read_bytes() for n in ('probe.log', 'hooks.log')}
    probe = raw['probe.log'].decode('utf-8-sig', errors='replace').splitlines()
    hooks = raw['hooks.log'].decode('utf-8-sig', errors='replace').splitlines()
    if static is None and model is None:
        data = analyze(probe, hooks)
    else:
        launches = analyze_logs(probe, hooks, model=model)
        data = launches[0] if len(launches) == 1 else {'launches': launches, 'count': len(launches),
                                                       'status': [x['status'] for x in launches]}
    if model is not None:
        data['bank_id_model'] = model
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    print(data['status'] if isinstance(data['status'], str) else data['status'], a.out)


if __name__ == '__main__':
    main()
