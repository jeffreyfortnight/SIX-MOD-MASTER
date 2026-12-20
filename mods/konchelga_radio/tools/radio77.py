"""Session 77: compare static container records, never install or launch. Python 3.10+."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import struct
import sys
import radio76 as r
from radio74 import OBS, ROW, need, sha

GOOD, PHONES, SECOND = 0x819ecf49, 0xb28a65e1, 0x7ca79c8f
OBJ = 0xdb84788c
FIELDS = ('key', 'size', 'loaded', 'header', 'group', 'flag')


def parse(raw, count):
    meta = r.na.Meta(raw)
    need(meta.schema == 26 and sum(h == OBJ for h, _ in meta.index) == 1, 'schema or object identity')
    obj = meta.objects[meta.by_hash[OBJ]]
    blob = meta.obj_bytes(obj)
    need(obj.off == 0x2a878 and len(blob) == 12 + count * ROW.size and blob[0] == 27, 'class 27 layout')
    need(struct.pack('<I', count) in blob[:12], 'count not found in header')
    return list(ROW.iter_unpack(blob[12:])), blob[:12].hex()


def verify_delta(before, after):
    need(len(before) == len(after) == 5957, 'wrong length')
    diff = [i for i, pair in enumerate(zip(before, after)) if pair[0] != pair[1]]
    need(len(diff) == 1, 'expected one changed record')
    i = diff[0]
    need(before[i][0] == r.OLD and after[i] == (r.NEW, *before[i][1:]), 'not key-only')
    need(all(sum(row[0] == k for row in rows) == n for rows, k, n in
             [(before,r.OLD,1),(before,r.NEW,0),(after,r.NEW,1),(after,r.OLD,0)]), 'key collision')
    return i


def ranges(indices):
    groups = []
    for i in sorted(indices):
        if not groups or i != groups[-1][1] + 1:
            groups.append([i, i])
        else:
            groups[-1][1] = i
    return groups


def shape(row):
    return (row[1] == row[2], *row[3:])


def inventory(folder):
    need(folder.is_dir(), 'missing Flash extract')
    files = r.tree(folder)
    need(len(files) == 169 and all(len(p.parts) == 1 for p in files), 'need flat 169-file stock Flash extract')
    out = {}
    for p in files:
        if p.suffix.lower() != '.awc':
            continue
        key = r.na.joaat(r.PACK + '/' + p.stem.lower())
        need(key not in out and key not in (r.NEW, r.OLD, SECOND, PHONES), 'ambiguous Flash name')
        out[key] = (p.name, (folder/p).stat().st_size, r.na.joaat(p.stem.lower()))
    need(GOOD in out, 'need named good_4_u.awc in stock extract')
    return out


def leaves(raw):
    m = r.na.Meta(raw)
    refs = defaultdict(list)
    for obj in m.objects:
        if (obj.cls, obj.size) == (12, 21):
            key, wave = struct.unpack_from('<II', m.obj_bytes(obj), 2)
            refs[key].append(wave)
    return refs


def compare(rows, refs, owner, flash):
    index = defaultdict(list)
    for i, row in enumerate(rows):
        index[row[0]].append(i)
    labels = {'budu':owner, 'rayskiye':SECOND, 'good4u':GOOD, '2phones':PHONES}
    for label, key in labels.items():
        need(len(index[key]) == 1, 'missing or ambiguous ' + label)
    positions = {label:index[key][0] for label,key in labels.items()}
    target = rows[positions['budu']]
    def record(i):
        row = rows[i]
        return dict(index=i, offset=hex(8+0x2a878+12+i*24), key=hex(row[0]), size=row[1],
                    loaded=row[2], header=row[3], group=hex(row[4]), flag=row[5])
    focus = {}
    waves = {'budu':r.WAVE, 'rayskiye':r.EXPECTED['rayskiye_tsvety'][1],
             'good4u':OBS['good4u'][1], '2phones':OBS['2phones'][1]}
    for label, i in positions.items():
        found = refs.get(rows[i][0], [])
        need(waves[label] in found, 'missing expected sounds pair: ' + label)
        focus[label] = dict(record(i), waves=[hex(x) for x in sorted(found)],
            differing_fields=[k for k,a,b in zip(FIELDS,target,rows[i]) if a != b],
            neighbors=[record(j) for j in range(max(0,i-2), min(len(rows),i+3)) if j != i])
    stock = [row for row in rows if row[0] not in (owner,SECOND)]
    matched, gaps, anomalies = [], [], []
    for k, (name, size, wave) in flash.items():
        if len(index[k]) != 1:
            gaps.append(dict(file=name, key=hex(k), hits=index[k]))
            continue
        i = index[k][0]
        matched.append(i)
        row = rows[i]
        flags = dict(size_equal=row[1] == size, same_shape=shape(row)==shape(target),
                     name_wave_in_leaf=wave in refs.get(k, []))
        if not all(flags.values()):
            anomalies.append(dict(file=name, row=record(i), **flags))
    i = positions['budu']
    return dict(focus=focus, stock_rows=len(stock), stock_same_shape=sum(shape(x)==shape(target) for x in stock),
                stock_same_group=sum(x[4]==target[4] for x in stock),
                stock_duplicate_keys=sum(n>1 for n in Counter(x[0] for x in stock).values()),
                flash_awc=len(flash), unique_matches=len(matched), unresolved=gaps, differences=anomalies,
                flash_ranges_inclusive=ranges(matched), nearest_flash_distance=min((abs(i-j) for j in matched), default=None),
                control_row_delta=positions['2phones']-positions['good4u'],
                run29_control_id_delta=OBS['2phones'][2]-OBS['good4u'][2])


def audit(src, exp, flash_dir, stock_file):
    need(src.is_dir() and exp.is_dir(), 'need both staging folders (session70 and session76)')
    edits, expected, info = r.expected(src)
    need(r.tree(exp) == expected, 'v0.35.0 is not exact radio76 output')
    bank, = [k for k in edits if k not in (r.SOUNDS,r.MAN)]
    old, h1 = parse((src/bank).read_bytes(),5957)
    new, h2 = parse((exp/bank).read_bytes(),5957)
    need(h1 == h2, 'header changed')
    pos = verify_delta(old,new)
    need(8+0x2a878+12+24*pos == info['bank_offset'], 'offset disagrees with radio76')
    original = None
    if stock_file:
        stock, _ = parse(stock_file.read_bytes(),5955)
        need(stock == [x for x in old if x[0] not in (r.OLD,SECOND)], 'stock content/order mismatch')
        original = sha(stock_file)
    flash = inventory(flash_dir) if flash_dir else {}
    results = {}
    for version, root, rows, key in [('033',src,old,r.OLD),('035',exp,new,r.NEW)]:
        data = compare(rows, leaves((root/r.SOUNDS).read_bytes()), key, flash)
        results[version] = dict(data, banksizes_sha256=sha(root/bank), sounds_sha256=sha(root/r.SOUNDS))
    return dict(schema='radio77/1', status='STATIC_COMPARISON' if flash else 'CONTROLS_ONLY',
                runtime_registry='UNKNOWN', selection_run30='UNKNOWN', sound='NOT_TESTED',
                stock_file_sha256=original, stock_order_verified=bool(original),
                changed_index=pos, key_only_in_table=True, header=h1, versions=results)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--src', type=Path, default=r.SRC)
    p.add_argument('--exp', type=Path, default=r.OUT)
    p.add_argument('--flash', type=Path, help='stock Flash FM folder before run30, not the merged pack')
    p.add_argument('--stock', type=Path, help='optional original BankSizes file')
    p.add_argument('--name', default='audit')
    a = p.parse_args()
    try:
        need(a.name.isascii() and a.name.isalnum() and len(a.name)<=32, 'invalid report name')
        folder = r.WORK/'session77'
        need(folder.resolve() == r.WORK.parent.resolve()/'work'/'session77', 'redirected output directory')
        output = folder/(a.name+'.json')
        need(not output.exists(), 'report exists; choose a new --name')
        result = audit(a.src,a.exp,a.flash,a.stock)
        folder.mkdir(parents=True,exist_ok=True)
        with output.open('x',encoding='utf-8') as f:
            json.dump(result,f,indent=2)
        print(result['status'],output)
        return 0 if a.flash else 3
    except (ValueError, KeyError, IndexError, OSError, RuntimeError, struct.error) as exc:
        print('STOP:',str(exc) or type(exc).__name__,file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
