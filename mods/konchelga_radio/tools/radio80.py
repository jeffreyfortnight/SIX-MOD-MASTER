"""Run 34 analysis (session 82): container-table memory scan (probe v0.25.0).

Offline only. Splits probe.log by its attach markers and decodes every `scan_hit:` /
`scan_sig_tail:` line into the structure the 4-byte key was found in:

  * keys_array  - dense u32 array (id -> container key) that starts at `sig_first3`;
                  the allocation is 8 + 4990 * 4 = 0x4e00 bytes (probe header words);
  * pair_map    - (key, id) pairs of the runtime hash map (ids continue past 4990:
                  the map spans every loaded audio metadata resource);
  * rows_array  - the loaded BankSizes rows (24 B {group, kind, key, size, loaded, flags});
  * map_bucket  - the BankSizes hash map built by 0x1D28790;
  * collision   - a 4-byte key found by chance in unrelated data (~2.8 expected per
                  key in 12 GiB, so collisions are expected and are not evidence).

Never infers audibility. Keys are verified against the bank-id model of the sounds
metadata file when --sounds is given (first-appearance ordinal in tail+4).
"""
import argparse
import json
import re
import struct
from pathlib import Path

import radio78

PROBE_LAUNCH = '=== konchelga probe attach'
SCAN_SUMMARY = re.compile(
    r'scan: scanned_bytes=(\d+) regions=(\d+) skipped_committed_bytes=(\d+) '
    r'skipped_committed_regions=(\d+) hits_sig=(\d+) hits_new=(\d+) hits_good4u=(\d+) hits_2phones=(\d+)')
SCAN_SKIP = re.compile(
    r'scan_skip: base=(0x[0-9a-f]+) size=(0x[0-9a-f]+) state=(0x[0-9a-f]+) '
    r'protect=(0x[0-9a-f]+) type=(0x[0-9a-f]+)')
SCAN_HIT = re.compile(
    r'scan_hit: (\w+) at=(0x[0-9a-f]+) region=(0x[0-9a-f]+)\+(0x[0-9a-f]+) protect=(0x[0-9a-f]+) '
    r'ctx\[(0x[0-9a-f]+)\]=\[([0-9a-f]+)\]')
SIG_TAIL = re.compile(r'scan_sig_tail: at=(0x[0-9a-f]+) ctx\[(0x[0-9a-f]+)\]=\[([0-9a-f]+)\]')

KEYS_ARRAY_LEN = 4990
ROW_GROUPS = (0x2DF83B87, 0x803E392C)
MAP_CTRL = 0x80808080
NEW_KEY = radio78.NEW_KEY
STOCK = {'good4u': 0x819ECF49, '2phones': 0xB28A65E1}
PATTERN_KEYS = {'sig_first3': 0xFDE2C994, 'key_new': NEW_KEY, 'key_good4u': STOCK['good4u'],
                'key_2phones': STOCK['2phones']}
# wave u32 of the stock leaves (store1_full windows): raw leaf = {bank = container key, wave}
STOCK_WAVES = {STOCK['good4u']: 0x4FA36BB9, STOCK['2phones']: 0x020D604D}


def words_of(hexstr):
    b = bytes.fromhex(hexstr)
    return list(struct.unpack('<%dI' % (len(b) // 4), b))


def parse_scan(lines):
    """Scan block of one launch: summary, skipped regions, hits, sig tails."""
    out = {'summary': None, 'skips': [], 'hits': [], 'sig_tail': None}
    for line in lines:
        s = line.strip()
        if ' scan: start' in s:
            out['started'] = True
            continue
        m = SCAN_SUMMARY.search(s)
        if m:
            out['summary'] = dict(zip(
                ('scanned_bytes', 'regions', 'skipped_committed_bytes', 'skipped_committed_regions',
                 'hits_sig', 'hits_new', 'hits_good4u', 'hits_2phones'), map(int, m.groups())))
            continue
        m = SCAN_SKIP.search(s)
        if m:
            out['skips'].append(dict(zip(('base', 'size', 'state', 'protect', 'type'), m.groups())))
            continue
        m = SCAN_HIT.search(s)
        if m:
            name, at, rbase, rsize, prot, ctx_at, hx = m.groups()
            out['hits'].append(dict(name=name, at=int(at, 16), region=rbase + '+' + rsize, protect=prot,
                                    ctx_at=int(ctx_at, 16), words=words_of(hx)))
            continue
        m = SIG_TAIL.search(s)
        if m:
            at, ctx_at, hx = m.groups()
            out['sig_tail'] = dict(at=int(at, 16), ctx_at=int(ctx_at, 16), words=words_of(hx))
    return out


def classify(hit, sig_at):
    """Name the runtime structure a hit belongs to; returns (kind, info).

    All ctx dumps start 32 bytes before the key (hit == words[8]).
    """
    w = hit['words']
    at = hit['at']
    key = w[8]
    if hit['name'] == 'sig_first3':
        return 'keys_array_head', dict(key=key, keys=w[8:11], alloc_self=w[4], alloc_size=w[5])
    if key != PATTERN_KEYS.get(hit['name']):
        # ctx was re-read after the scan; the page no longer holds the pattern (transient buffer)
        return 'stale_ctx', dict(pattern=hex(PATTERN_KEYS.get(hit['name'], 0)), reread=key)
    if sig_at is not None and sig_at <= at < sig_at + (KEYS_ARRAY_LEN + 1) * 4 and (at - sig_at) % 4 == 0:
        return 'keys_array', dict(index=(at - sig_at) // 4, key=key, prev=w[7], next=w[9])
    # BankSizes map bucket (0x1D28790): {key, size, loaded, header, group, flag} starting at the hit.
    if w[9] == w[10] and w[12] == 0x800 and w[13] in (0, 2) and 0 < w[9] < 0x10000000 and w[11] not in (0, 0x800):
        return 'map_bucket', dict(key=key, size=w[9], loaded=w[10], header=w[11], group=w[12],
                                  flag=w[13], next_key=w[14])
    # BankSizes rows array (file order): {group, kind, key, size, loaded, flags}, key at +8 of the row.
    if w[6] in ROW_GROUPS and w[7] in (1, 2) and w[9] == w[10] and w[11] == 0x800 and 0 < w[9] < 0x10000000:
        return 'rows_array', dict(group=w[6], kind=w[7], key=key, size=w[9], loaded=w[10], flags=w[11],
                                  prev_key=w[2], prev_group=w[0], prev_kind=w[1],
                                  next_key=w[14], next_group=w[12], next_kind=w[13])
    # (key, id) pair of a runtime hash map chunk: {key, id} at the hit; next pair or allocator header after.
    if 0 < w[9] < 0x20000 and w[10] not in (0, MAP_CTRL):
        return 'pair_map', dict(key=key, id=w[9], next_key=w[10], next_id=w[11], next_is_pair=w[9] < w[11] < 0x200000)
    # raw (not relocated) leaf copy: bank still holds the container key, followed by the wave u32
    if STOCK_WAVES.get(key) == w[9]:
        return 'raw_leaf', dict(key=key, wave=f'0x{w[9]:08x}')
    return 'collision', dict(key=key)


def decode_tail(tail, model_keys=None):
    """keys[4986..4989], keys[4990], keys[4991] and the allocator header after the array."""
    w = tail['words']
    info = dict(keys_4986_4989=w[0:4], key_4990=w[4], key_4991=w[5], next_alloc_self=w[6], next_alloc_size=w[7],
                next_alloc_prev=w[8], next_alloc_flags=w[9], type_ptr=w[10] | (w[11] << 32))
    if model_keys is not None and len(model_keys) >= KEYS_ARRAY_LEN:
        info['matches_model_4986_4989'] = w[0:4] == list(model_keys[4986:4990])
        info['model_key_4990'] = model_keys[KEYS_ARRAY_LEN] if len(model_keys) > KEYS_ARRAY_LEN else None
    return info


def model_keys_of(sounds_raw):
    seen, out = set(), []
    for k in radio78.reloc_keys(sounds_raw):
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


def analyze_launch(lines, model_keys=None, banksizes_rows=None):
    scan = parse_scan(lines)
    res = {'started': bool(scan.get('started')), 'summary': scan['summary'], 'skips': scan['skips']}
    sig = next((h for h in scan['hits'] if h['name'] == 'sig_first3'), None)
    sig_at = sig['at'] if sig else None
    groups = {'keys_array_head': [], 'keys_array': [], 'rows_array': [], 'map_bucket': [], 'pair_map': [],
              'raw_leaf': [], 'collision': [], 'stale_ctx': []}
    for hit in scan['hits']:
        kind, info = classify(hit, sig_at)
        info.update(at=hex(hit['at']), name=hit['name'], region=hit['region'])
        if kind == 'keys_array' and model_keys is not None and info['index'] < len(model_keys):
            info['model_key'] = hex(model_keys[info['index']])
            info['matches_model'] = model_keys[info['index']] == info['key']
        groups[kind].append(info)
    res['structures'] = groups
    res['sig_tail'] = decode_tail(scan['sig_tail'], model_keys) if scan['sig_tail'] else None
    ours = [h for h in scan['hits'] if h['name'] == 'key_new']
    ours_kinds = sorted(classify(h, sig_at)[0] for h in ours)
    res['ours_hits'] = ours_kinds
    res['ours_in_container_table'] = any(k in ('keys_array', 'pair_map') for k in ours_kinds)
    if scan['summary'] is None:
        res['verdict'] = 'NO_SCAN'
    elif sig is None:
        res['verdict'] = 'SIG_NOT_FOUND'
    elif res['ours_in_container_table']:
        res['verdict'] = 'CONTAINER_TABLE_HAS_OURS'
    else:
        res['verdict'] = 'CONTAINER_TABLE_STOCK_NO_OURS'
    if banksizes_rows is not None:
        res['rows_crosscheck'] = crosscheck_rows(groups['rows_array'], banksizes_rows)
    return res


def crosscheck_rows(row_hits, rows):
    """Compare runtime rows_array hits of our key with the BankSizes file rows."""
    out = []
    for h in row_hits:
        if h['key'] != NEW_KEY:
            continue
        idx = [i for i, r in enumerate(rows) if r[0] == NEW_KEY]
        rec = dict(at=h['at'], runtime=[hex(h['group']), h['kind']], next_key=hex(h['next_key']),
                   prev_key=hex(h['prev_key']))
        if len(idx) == 1:
            i = idx[0]
            rec.update(file_row=i, file=[hex(rows[i][4]), rows[i][5]],
                       neighbours_match=(rows[i - 1][0] == h['prev_key'] and rows[i + 1][0] == h['next_key']),
                       file_matches_runtime=(rows[i][4] == h['group'] and rows[i][5] == h['kind']))
        out.append(rec)
    return out


def bank_rows(raw):
    """BankSizes (schema 26, object 0xdb84788c at 0x2a878): 12-byte header + 5957 rows of 6 u32."""
    schema, dlen = struct.unpack_from('<II', raw, 0)
    data = raw[8:8 + dlen]
    blob = data[0x2a878:0x2a878 + 12 + 5957 * 24]
    if blob[0] != 27 or struct.unpack_from('<I', blob, 8)[0] != 5957:
        raise ValueError('unexpected BankSizes header')
    return list(struct.iter_unpack('<6I', blob[12:12 + 5957 * 24]))


def analyze_log(probe_lines, model_keys=None, banksizes_rows=None):
    starts = [i for i, l in enumerate(probe_lines) if l.startswith(PROBE_LAUNCH)]
    bounds = [(s, starts[k + 1] if k + 1 < len(starts) else len(probe_lines)) for k, s in enumerate(starts)]
    launches = []
    for k, (a, b) in enumerate(bounds, 1):
        data = analyze_launch(probe_lines[a:b], model_keys, banksizes_rows)
        data['launch'] = k
        data['attach'] = probe_lines[a][:120]
        launches.append(data)
    return launches


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('logs', type=Path, help='folder with probe.log')
    p.add_argument('--sounds', type=Path, help='sounds metadata file for the bank-id model')
    p.add_argument('--banksizes', type=Path, help='BankSizes metadata file for the row cross-check')
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    probe = (a.logs / 'probe.log').read_bytes().decode('utf-8-sig', errors='replace').splitlines()
    model_keys = model_keys_of(a.sounds.read_bytes()) if a.sounds else None
    rows = bank_rows(a.banksizes.read_bytes()) if a.banksizes else None
    launches = analyze_log(probe, model_keys, rows)
    out = {'launches': launches, 'count': len(launches), 'verdict': [x['verdict'] for x in launches]}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(out, f, indent=2)
    print(out['verdict'], a.out)


if __name__ == '__main__':
    main()
