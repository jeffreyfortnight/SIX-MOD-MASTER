"""Offline probe v0.20.0 + runtime hooks v0.5.5 summary. No playback verdict."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import struct

EXPECTED = '080b000102aaaaaaaaaaa8aaaa0000769602000c0130b70200'
OFF = 0x922e6f


def fields(line):
    return dict(re.findall(r'\b(\w+)=([^\s]+)', line))


def store1(line):
    f = fields(line)
    try:
        n = int(f['g0cnt'], 0)
        if not int(f['g0base'], 0) or not n or f.get('g0flag') != '1' or int(f['groups']) < 1:
            return 'UNREADY'
    except (ValueError, KeyError):
        return 'UNKNOWN'
    for label, off in [('good4u', '882c8f'), ('2phones', '893f59')]:
        c = re.search(label + r'@0x0*' + off + r':in\[class=8\]=([0-9a-f]{64})\b', line)
        if not c or not c[1].startswith('08') or (label == 'good4u' and not c[1].startswith(EXPECTED)):
            return 'CONTROL_MISSING'
    m = re.search(r'ours@0x0*922e6f:(\S+)', line)
    if not m:
        return 'UNKNOWN'
    if n <= OFF:
        return 'START_OUT' if m[1] == 'out(off>=cnt)' else 'CONFLICT'
    if n < OFF + 25:
        return 'PARTIAL'
    if m[1] == 'in-unreadable':
        return 'UNREADABLE'
    b = re.fullmatch(r'in\[class=(\d+)\]=([0-9a-f]{64})', m[1])
    if not b:
        return 'UNKNOWN'
    return 'MATCH25' if b[1] == '8' and b[2].startswith(EXPECTED) else 'DIFFERENT'


def audit(probe, hooks=()):
    counts = defaultdict(Counter)
    for i, line in enumerate(probe, 1):
        line = line.lower()
        f = fields(line)
        if 'store1_offsets:' in line:
            k = store1(line)
            counts['store1'][k] += 1
            counts['samples'][f"{k} cnt={f.get('g0cnt')} base={f.get('g0base')} flag={f.get('g0flag')}"] += 1
            counts['first_probe_line'].setdefault(k, i)
        elif 'store2_ids:' in line:
            for name, row in [('ours', 98214), ('2phones', 97082)]:
                m = re.search(fr'{name}@{row}:([0-9a-f]{{20}})\b', line)
                if m:
                    h, off, flags = struct.unpack('<IIH', bytes.fromhex(m[1]))
                    key = f'{row}:hash={h:#010x} offset={off:#010x} flags={flags}'
                else:
                    key = f'{row}:missing'
                counts['store2'][key] += 1
        elif 'deck+0x' in line and 'id_sound' in f:
            key = ' '.join(x + '=' + f.get(x, '?') for x in ['id_sound', 'state', 'st61c', 'prov_ok'])
            counts['deck_samples_all_stations'][key] += 1
    for line in hooks:
        cols = line.lower().strip().split('\t')
        if len(cols) < 4 or not cols[0].isdigit():
            continue
        f = fields(line.lower())
        station = f.get('station')
        if station in ('0xec536d31', '0x89290e4e'):
            counts['hooks_by_station'][station + ' ' + cols[2] + (' reason=' + f.get('reason','?') if cols[2]=='kill' else '')] += 1
    usable = set(counts['store1']) & {'START_OUT','PARTIAL','MATCH25','DIFFERENT','CONFLICT'}
    return {'coverage_only': next(iter(usable)) if len(usable)==1 else ('MIXED' if usable else 'UNKNOWN'),
            'warning': 'Counts are not time-joined. Inspect original active deck windows; no kill or audibility inference.', **counts}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('probe', type=Path)
    p.add_argument('hooks', type=Path)
    a = p.parse_args()
    with a.probe.open(encoding='utf-8-sig', errors='replace') as probe, a.hooks.open(encoding='utf-8-sig', errors='replace') as hooks:
        print(json.dumps(audit(probe, hooks), indent=2))
