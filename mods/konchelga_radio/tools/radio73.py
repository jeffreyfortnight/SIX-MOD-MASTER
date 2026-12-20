"""Run 29. Offline only. Compare full windows; never infer audible playback."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import radio72 as base
from audit71 import window

OFF = {'ours':'922e6f', 'good4u':'882c8f', '2phones':'893f59'}
FIELDS = ('sref','next_bank','next_wave','next_defA','next_defB')
FULL = re.compile(r'store1_full: ([a-z0-9]+)@0x([0-9a-f]+):in\[class=8\]=([0-9a-f]{92})$')


def windows(lines, static):
    groups = {name:{} for name in OFF}
    bad = []
    for n, line in enumerate(lines,1):
        line = line.strip().lower()
        if 'store1_full:' not in line:
            continue
        m = FULL.search(line)
        if not m:
            bad.append(n)
            continue
        name, _, hx = m.groups()
        if name not in OFF:
            continue  # extra stock windows added by probe v0.22; parsed by radio78
        if m[2] != OFF[name]:
            bad.append(n)
            continue
        w = window(bytes.fromhex(hx))
        if 'next_defB' not in w or (name=='ours' and w['duration_ms']!=196341):
            bad.append(n)
            continue
        if name=='ours' and static:
            w['changed_vs_disk'] = [k for k in FIELDS if w[k]!=static[k]]
        row = groups[name].setdefault(hx,dict(first_P=n,count=0,**w))
        row.update(last_P=n,count=row['count']+1)
    return {k:list(v.values()) for k,v in groups.items()}, bad


def inspect(probe, hooks, static=None):
    for lines, token in ((probe,'=== konchelga probe attach '),(probe,'INITIAL store2_ids:'),
                         (hooks,'# konchelga runtime hooks ')):
        if sum(token in line for line in lines)!=1:
            raise ValueError('Expected one launch: '+token)
    if not any('# konchelga runtime hooks v0.5.5 ' in s for s in hooks):
        raise ValueError('Wrong hooks version')
    a = base.analyze(probe,hooks)
    audit = a['audit']
    groups, bad = windows(probe,static)
    attempts = []
    for g in a['generations']:
        ds = [d for d in g['samples'] if int(d['id_sound'],16)==0x217fa6]
        if not ds:
            continue
        active = [d for d in ds if d['state']=='5' and int(d['deck_slot'] or '0',16)==32]
        valid = [d for d in active if d['f94']=='2' and re.match(r'^1(?:\D|$)',d['prov_ok'] or '')]
        attempts.append(dict(setup_H=g['setup']['line'],end=g['end'],first_P=ds[0]['line'],
                             last_P=ds[-1]['line'],matched=len(ds),slot020_state5=len(active),
                             joint_valid=len(valid),first_valid_P=valid[0]['line'] if valid else None))
    if audit['row']!='CUSTOM_ROW' or 'INCOMPLETE evidence' in audit['warnings']:
        status='INVALID_INPUT'
    elif bad or not all(groups.values()):
        status='INCOMPLETE_46'
    elif any(len(v)>1 for v in groups.values()):
        status='REVIEW_TRANSITIONS'
    elif not any(g['slot020_state5'] for g in attempts):
        status='NOT_OBSERVED'
    elif any(g['joint_valid'] for g in attempts):
        status='PROVIDER_OBSERVED'
    else:
        status='NO_JOINT_MATCH'
    return dict(status=status,row=audit['row'],disk=static,full=groups,rejected_P=bad,
                candidates=attempts,all_slots=audit['counts'],music_entries=a['music_entries'],
                warnings=audit['warnings'],note=a['note'],audibility='OWNER_ONLY')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('logs',type=Path)
    p.add_argument('--layer',type=Path,required=True)
    p.add_argument('--awc',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    checked=base.layer(args.layer,args.awc)
    static=window(bytes.fromhex(checked['static_target']))
    if 'next_defB' not in static:
        raise ValueError('Unexpected static leaf')
    raw={name:(args.logs/name).read_bytes() for name in ('probe.log','hooks.log')}
    data=inspect(*(b.decode('utf-8-sig').splitlines() for b in raw.values()), static=static)
    data['sha256']={name:hashlib.sha256(b).hexdigest() for name,b in raw.items()}
    with args.out.open('x',encoding='utf-8') as f:
        json.dump(data,f,indent=2)
    print(data['status'],args.out)


if __name__=='__main__':
    main()
