"""Session 74: offline bank lookup audit, no game writes. Python 3.10+."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

BASE = 'a2f7c08f337933b0bc85e4ac4a92c7b514861164'
ARCHIVE = '25c5d56374fe11e1725b3fbef3800d2bdabee7dbdd737f55297b92adcd0a0e6f'
ROW = struct.Struct('<6I')
# row = runtime sref with store bit removed; memory values are observations only
OBS = {'ours': (0x30631, 0xd7082b91, 0xffffffff),
       '2phones': (0x2bd72, 0x020d604d, 0xfdf),
       'good4u': (0x2b730, 0x4fa36bb9, 0x9de)}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda: f.read(1048576), b''):
            h.update(part)
    return h.hexdigest()


def hits(raw, key):
    sig = struct.pack('<I', key)
    at = raw.find(sig)
    out = []
    while at >= 0:
        out.append(at)
        at = raw.find(sig, at + 1)
    return out


def layout(raw, offsets):
    # Infer only. Do not interpret raw byte matches as parsed records.
    need(len(offsets) == 2, 'need two owner signatures')
    phase = offsets[0] % ROW.size
    need(all(x % ROW.size == phase for x in offsets), 'inconsistent row stride')
    rows = {}
    for pos in range(phase, len(raw)-ROW.size+1, ROW.size):
        row = ROW.unpack_from(raw, pos)
        rows.setdefault(row[0], []).append((pos, row))
    return phase, rows


def lookup(raw, rows, key):
    matches = rows.get(key, [])
    return dict(key=hex(key), raw_offsets=hits(raw, key), candidate_count=len(matches),
                candidates=[dict(offset=p, size=r[1], loaded=r[2], header=r[3],
                                 pack=hex(r[4]), tail=r[5]) for p,r in matches[:12]])


def compare(a, b, mem_a, mem_b):
    if len(a) != 1 or len(b) != 1:
        return 'AMBIGUOUS_OR_MISSING'
    delta = a[0][0] - b[0][0]
    need(delta % ROW.size == 0, 'different phases')
    return dict(delta_rows=delta//ROW.size, delta_ids=mem_a-mem_b,
                same_delta=delta//ROW.size == mem_a-mem_b)


def chain(meta, refs, obs):
    idx, wave, memory = obs
    h, kind = refs[idx]
    need(kind == 2, 'unexpected sref kind')
    leaf = meta.objects[meta.by_hash[h]]
    need((leaf.cls, leaf.size) == (12, 21), 'unexpected leaf shape')
    bank, actual = struct.unpack_from('<II', meta.obj_bytes(leaf), 2)
    need(actual == wave, 'wave differs from run29')
    return dict(sref=hex(idx), leaf=hex(h), wave=hex(wave), bank_disk=hex(bank),
                bank_memory_run29=hex(memory)), bank


def audit(layer, awc, archive):
    import radio72 as r
    import native_author as na
    need(archive.is_file() and archive.name.lower() == 'audio.rpf', 'need deployed archive file')
    digest = sha(archive)
    need(digest == ARCHIVE, 'active audio.rpf differs from run29: '+digest)
    verified = r.layer(layer, awc)
    sizes, = [p for p in (layer/'audio.rpf').rglob('*') if p.is_file() and
              p.name.lower().split('.')[0] == '85428c98e5b4a8a6']
    raw = sizes.read_bytes()
    meta = na.Meta((layer/r.SOUNDS).read_bytes())
    refs = na.sound_ref_table(meta)[1]
    cfg = json.loads((r.MOD/'konchelga.json').read_text(encoding='utf-8-sig'))
    pack = cfg['station']['pack']
    pack_key = na.joaat(pack)
    owners, offsets = {}, []
    for t in cfg['tracks']:
        path = pack+'/'+t['bank']
        key = na.joaat(path)
        n = verified['audio'][t['id']]['bytes']
        signature = ROW.pack(key, n, n, 0x800, 0x2df83b87, 2)
        need(raw.count(signature) == 1, 'owner signature count')
        pos = raw.index(signature)
        offsets.append(pos)
        owners[t['id']] = dict(container=path, key=hex(key), signature_offset=pos,
                               pack_word_matches_name=pack_key == 0x2df83b87)
    phase, rows = layout(raw, offsets)
    tracks, keys = {}, {}
    for name, obs in OBS.items():
        info, key = chain(meta, refs, obs)
        keys[name] = key
        info['scan'] = lookup(raw, rows, key)
        tracks[name] = info
    need(keys['ours'] == 0xcd340973, 'owner bank mismatch')
    need(len(set(keys.values())) == 3, 'banks not independent')
    for rec in owners.values():
        rec['scan'] = lookup(raw, rows, int(rec['key'], 16))
    # Coverage among stock-shaped leaves; no assumptions about row count/header.
    census = set()
    for obj in meta.objects:
        if (obj.cls, obj.size) == (12, 21):
            census.add(na.u32(meta.obj_bytes(obj), 2))
    delta = compare(rows.get(keys['2phones'], []), rows.get(keys['good4u'], []),
                    OBS['2phones'][2], OBS['good4u'][2])
    flags = []
    if any(len(rows.get(keys[k], [])) != 1 for k in ('2phones','good4u')):
        flags.append('CONTROL_LAYOUT_UNRESOLVED')
    if any(x['scan']['candidate_count'] != 1 for x in owners.values()):
        flags.append('REVIEW_OWNER_KEY_MULTIPLICITY')
    if pack_key != 0x2df83b87:
        flags.append('REVIEW_PACK_WORD')
    return dict(schema='radio74/1', base=BASE, archive_sha256=digest,
                banksizes_sha256=hashlib.sha256(raw).hexdigest(), pack=pack,
                pack_joaat=hex(pack_key), owners=owners, tracks=tracks,
                stride_hypothesis=dict(bytes=24, phase=phase, stock_shape_keys_including_mod=len(census),
                                       keys_with_candidate=len(census.intersection(rows)),
                                       control_delta=delta), flags=flags,
                status='REVIEW' if flags else 'STATIC_CONSISTENT_RUNTIME_UNKNOWN',
                registration='UNKNOWN', audibility='NOT_TESTED',
                caveat='Full-file stride scan, not a schema parser. Confirm boundaries and actual pack mount separately.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('layer','awc','archive','out'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    result = audit(a.layer, a.awc, a.archive)
    need(a.out.suffix == '.json', 'output must be JSON')
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
        f.write('\n')
    print(result['status'], result['flags'])
    return 3 if result['flags'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
