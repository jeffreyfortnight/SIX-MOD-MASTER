"""Run 32 analysis (session 79): registry stores dump (regstore / store0 / store0_key).

Offline only. Reads probe.log lines written by probe v0.23.0 and reports what the ten
runtime stores (0x764E3A0[i]) look like and whether the container keys were found in
store 0. Never infers audibility.
"""
import argparse
import json
import re
from pathlib import Path

REGSTORE = re.compile(r'regstore: idx=(\d+) store=(0x[0-9a-f]+) groups=(\d+)(.*)$')
GROUP = re.compile(r'g(\d+)\[flag=(\d+) cnt=(\d+) arr=(0x[0-9a-f]+)\]')
STORE0 = re.compile(r'store0: store=(0x[0-9a-f]+) groups=(\d+) g0flag=(\d+) g0cnt=(\d+) g0arr=(0x[0-9a-f]+)')
ROW = re.compile(r'store0_row: (\d+) ([0-9a-f]{20})$')
KEY = re.compile(r'store0_key: (\w+) key=(0x[0-9a-f]{8}) (?:row=(\d+) ([0-9a-f]{20})|absent scanned=(\d+))')
STOCK_CONTAINERS = 4990


def parse(lines):
    stores, store0, rows, keys = {}, None, {}, {}
    for line in lines:
        s = line.strip().lower()
        m = REGSTORE.search(s)
        if m:
            groups = [dict(index=int(g[0]), flag=int(g[1]), count=int(g[2]), arr=g[3])
                      for g in GROUP.findall(m[4])]
            stores[int(m[1])] = dict(store=m[2], groups=int(m[3]), head=groups)
            continue
        m = STORE0.search(s)
        if m:
            store0 = dict(store=m[1], groups=int(m[2]), flag=int(m[3]), count=int(m[4]), arr=m[5])
            continue
        m = ROW.search(s)
        if m:
            rows[int(m[1])] = m[2]
            continue
        m = KEY.search(s)
        if m:
            name, key = m[1], int(m[2], 16)
            if m[3] is not None:
                keys[name] = dict(key=f'0x{key:08x}', found=True, row=int(m[3]), record=m[4])
            else:
                keys[name] = dict(key=f'0x{key:08x}', found=False, scanned=int(m[5]))
    return dict(stores=stores, store0=store0, rows=rows, keys=keys)


def verdict(data):
    """Classify the store 0 dump against the container-table hypothesis (H-TABLE1)."""
    s0 = data['store0']
    if not s0:
        return 'NO_STORE0'
    found = [n for n, v in data['keys'].items() if v.get('found')]
    if found:
        return 'KEYS_IN_STORE0:' + ','.join(sorted(found))
    if s0['count'] in (STOCK_CONTAINERS, STOCK_CONTAINERS + 1) and data['keys']:
        return 'COUNT_MATCHES_CONTAINERS_BUT_KEYS_ABSENT'
    return 'KEYS_ABSENT_STORE0_NOT_CONTAINER_TABLE'


def analyze(lines):
    data = parse(lines)
    data['verdict'] = verdict(data)
    data['store0_rows'] = len(data['rows'])
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('logs', type=Path, help='folder with probe.log')
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    lines = (a.logs / 'probe.log').read_bytes().decode('utf-8-sig', errors='replace').splitlines()
    data = analyze(lines)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    print(data['verdict'], a.out)


if __name__ == '__main__':
    main()
