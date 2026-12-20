"""Offline single-launch report. No clock joins, no audibility verdicts."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from timeline70 import analyze
from audit_run26 import fields

OWNER = '63f22b856f2e92000100'
ALIAS = 'f9e64e128f2c88000100'
POSH = '0xec536d31'


def window(b):
    if len(b) not in (32, 46) or b[0] != 8:
        return {'error': 'unexpected shape'}
    out = {}
    for name, offset in [('duration_ms',15), ('sref',21), ('next_bank',27),
                         ('next_wave',31), ('next_defA',38), ('next_defB',42)]:
        if offset >= 25 and b[25:27] != b'\x0c\x00':
            break
        if offset + 4 <= len(b):
            val = int.from_bytes(b[offset:offset+4], 'little')
            out[name] = val if offset == 15 else f'0x{val:08x}'
    return out


def report(probe, hooks):
    base = analyze(probe, hooks)
    ids = set(base['store2']) - {'missing'}
    mode = 'NO_ROW' if not ids else 'MIXED_OR_UNKNOWN'
    if ids == {OWNER}: mode = 'CUSTOM_ROW'
    if ids == {ALIAS}: mode = 'ALIAS_ROW'
    windows = {}
    starts = 0
    for i, line in enumerate(probe, 1):
        line = line.lower()
        starts += int('initial store2_ids:' in line)
        if not ('store1_offsets:' in line or 'store1_full:' in line): continue
        for label, off, hx in re.findall(r'(ours|good4u|2phones)@(0x[0-9a-f]+):in\[class=8\]=([0-9a-f]+)\b', line):
            if len(hx) not in (64, 92): continue
            k = f'{label}@{off}:{hx}'
            w = windows.setdefault(k,dict(first_line=i, count=0, **window(bytes.fromhex(hx))))
            w.update(last_line=i, count=w['count']+1)
    stats = Counter()
    for d in base['decks']:
        key = hex(int(d['id_sound'],16))
        stats[key+' samples'] += 1
        if d['state']=='5' and d['f94']=='2' and re.match(r'^1(?:\D|$)', d['prov_ok'] or ''):
            stats[key+' state5_f94_2_prov1'] += 1
    trace = []
    times = []
    for i, line in enumerate(hooks,1):
        cols = line.lower().strip().split('\t')
        if len(cols)<4 or not cols[0].isdigit(): continue
        f = fields(line.lower())
        if f.get('station') != POSH: continue
        kind = cols[2]
        times.append(int(cols[0]))
        if kind in ('track_select','stream_setup','stream_pick','state5_eval','kill','kill_fields','position','duration'):
            trace.append(dict(line=i, ms=times[-1], event=kind, fields=f))
            if kind=='track_select' and f.get('entries')=='0': stats['empty_select_station']+=1
    warnings = ['Samples are not selections or audible playback. next_* is adjacent, not necessarily referenced. Compare against exact staging. Separate clocks.']
    if starts > 1 or mode == 'MIXED_OR_UNKNOWN': warnings.append('STOP: check launch boundaries and row identity')
    if not times or not windows or not ids: warnings.append('INCOMPLETE evidence')
    if any(a>b for a,b in zip(times,times[1:])): warnings.append('Nonmonotonic hook timestamps: review thread order / launch boundaries')
    return dict(row=mode, initial_rows=starts, warnings=warnings, windows=windows, counts=stats,
                station_trace=trace, timeline=base)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('probe',type=Path); p.add_argument('hooks',type=Path); p.add_argument('output',type=Path)
    a=p.parse_args()
    def lines(path): return path.read_text(encoding='utf-8-sig',errors='replace').splitlines()
    r=report(lines(a.probe), lines(a.hooks))
    with a.output.open('x',encoding='utf-8') as f: json.dump(r,f,indent=2)
    print(json.dumps({k:r[k] for k in ('row','counts','warnings')},indent=2))
