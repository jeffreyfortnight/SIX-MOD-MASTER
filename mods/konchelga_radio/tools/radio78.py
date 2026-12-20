"""Run 31 analysis (session 78): BankSizes map probe, extra stock leaf windows, provider verdict.

Offline only. Reads probe.log + hooks.log from a single launch; never infers audibility.
"""
import argparse
import json
import re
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
FULL = re.compile(r'store1_full: ([a-z0-9]+)@0x([0-9a-f]+):in\[class=8\]=([0-9a-f]{92})$')
BANKMAP = re.compile(r'bankmap: nbuckets=(\d+) ptr=(0x[0-9a-f]+)')
BKEY = re.compile(
    r'bankmap_key: (\w+) key=(0x[0-9a-f]{8}) (?:found handle=(0x[0-9a-f]+) bucket=(\d+) slot=(\d+) '
    r'probes=(\d+) size=(\d+) loaded=(\d+) header=(\d+) group=(0x[0-9a-f]+) flag=(\d+)'
    r'|notfound bucket=(\d+) h2=(0x[0-9a-f]+) empty_seen=(\w+) probes=(\d+))')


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


def cross_check(bankmap, windows):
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
        out[name] = rec
    ours = windows.get('ours', {})
    out['ours'] = dict(observed_banks=[hex(b) for b in sorted({int(v['next_bank'], 16) for v in ours.values()})],
                       variants=len(ours), samples=sum(v['count'] for v in ours.values()))
    return out


def analyze(probe, hooks, static=None):
    result = {'bankmap': parse_bankmap(probe), 'windows': parse_windows(probe)}
    result['cross_check'] = cross_check(result['bankmap'], result['windows'])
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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('logs', type=Path, help='folder with probe.log and hooks.log')
    p.add_argument('--layer', type=Path)
    p.add_argument('--awc', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    static = None
    if a.layer or a.awc:
        if not (a.layer and a.awc):
            p.error('use --layer and --awc together')
        static = window(bytes.fromhex(radio73.base.layer(a.layer, a.awc)['static_target']))
    raw = {n: (a.logs / n).read_bytes() for n in ('probe.log', 'hooks.log')}
    probe = raw['probe.log'].decode('utf-8-sig', errors='replace').splitlines()
    hooks = raw['hooks.log'].decode('utf-8-sig', errors='replace').splitlines()
    data = analyze(probe, hooks, static=static)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    print(data['status'], a.out)


if __name__ == '__main__':
    main()
