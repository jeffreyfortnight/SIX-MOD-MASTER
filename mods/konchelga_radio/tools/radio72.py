"""Offline run 28 evidence and exact v0.33 layer verification. No writes."""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from audit_run26 import fields
from audit71 import report, POSH
from build_control import MUSIC, SOUNDS, OLD, require
from check_owner_audio import check
import native_author as na

MOD = Path(__file__).resolve().parents[1]
RUN = MOD / 'evidence/run28'
BUILD = json.loads((MOD/'evidence/build-v0330.json').read_text(encoding='utf-8-sig'))
CAT = '0x2be42a81'


def verify_files():
    for folder in (RUN, RUN/'run', RUN/'slices'):
        for row in (folder/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
            sha, name = row.split(' *')
            require(hashlib.sha256((RUN/name).read_bytes()).hexdigest() == sha, name)


def generations(lines):
    current, out = {}, []
    prev = None
    for n, line in enumerate(lines, 1):
        cols = line.lower().split('\t')
        if len(cols)<4 or not cols[0].isdigit(): continue
        kind = cols[2]
        f = fields(line.lower())
        obj = f.get('obj')
        ev = dict(line=n, ms=int(cols[0]), thread=cols[1], event=kind, **{'fields': f})
        if kind == 'stream_setup' and obj:
            old = current.pop(obj, None)
            if old: old['end'] = ['reuse', n]
            if f.get('station')==POSH and f.get('type')=='1':
                g = dict(setup=ev, events=[], end=['open', None], select=None)
                if (prev and prev['line']==n-1 and prev['event']=='track_select'
                        and prev['thread']==cols[1] and prev['fields'].get('station')==POSH
                        and prev['fields'].get('track')==f.get('track')):
                    g['select'] = prev
                out.append(g)
                current[obj] = g
        elif obj in current and kind in ('position','duration','state5_eval','kill'):
            g = current[obj]
            if f.get('station') != POSH:
                g['end'] = ['foreign', n]
                del current[obj]
            else:
                g['events'].append(ev)
                if kind=='kill':
                    g['end'] = ['kill', n]
                    del current[obj]
        prev = ev
    return out


def key(f, name):
    h = int(f.get('handle','ffff'),16)
    if h in (0,65535): return None
    return int(f[name],16), h


def correlate(gs, decks):
    candidates = defaultdict(set)
    for i,g in enumerate(gs):
        g['samples'] = []
        for e in g['events']:
            k = key(e['fields'],'obj')
            if k: candidates[k].add(i)
    for d in decks:
        hits = candidates.get(key(d,'deck'),set())
        if len(hits)==1: gs[next(iter(hits))]['samples'].append(d)
    return gs


def analyze(probe, hooks):
    a = report(probe,hooks)
    gs = generations(hooks)
    for d in a['timeline']['decks']:
        m = re.search(r'deck\+(0x\w+)',probe[d['line']-1])
        d['deck_slot'] = m[1] if m else None
    correlate(gs,a['timeline']['decks'])
    sels = Counter()
    for line in hooks:
        f = fields(line.lower())
        if '\ttrack_select\t' in line and f.get('station')==POSH and f.get('cat')==CAT:
            sels[f.get('entries','?')] += 1
    return dict(music_entries=sels, generations=gs,
                note='Candidates by unique observed object + handle only. Independent clocks. Not audibility.',
                audit={k:v for k,v in a.items() if k not in ('timeline','station_trace')})


def resolve(m,refs):
    stream = m.objects[m.by_hash[OLD]]
    b = m.obj_bytes(stream)
    require((stream.cls,stream.size,stream.off)==(8,25,0x922e6f),'class8')
    idx = na.u32(b,21)
    require(na.u32(b,15)==196341 and idx==198193 and refs[idx]==(0x3a80d69f,2),'sref')
    leaf = m.objects[m.by_hash[refs[idx][0]]]
    require((leaf.cls,leaf.size,leaf.off)==(12,21,stream.off+stream.size),'not adjacent target')
    c = m.obj_bytes(leaf)
    require((na.u32(c,2),na.u32(c,6))==(0xcd340973,0xd7082b91),'unexpected leaf')
    return b+c


def layer(root,awc):
    # root: staging or unpacked active layer, retaining archive directory names
    files = {'music':root/MUSIC,'sounds':root/SOUNDS}
    sizes = [p for p in (root/'audio.rpf').rglob('*') if p.is_file() and p.name.lower().split('.')[0]=='85428c98e5b4a8a6']
    require(len(sizes)==1,'expected one BankSizes file under audio.rpf')
    files['banksizes'] = sizes[0]
    for name,p in files.items():
        require(hashlib.sha256(p.read_bytes()).hexdigest()==BUILD['deployed_sha256'][name],name+' SHA')
    m = na.Meta(files['sounds'].read_bytes())
    raw = resolve(m,na.sound_ref_table(m)[1])
    audio = check(MOD,awc,sizes[0])
    require(all(all(x['checks'].values()) for x in audio.values()),'AWC or BankSizes')
    return dict(static_target=raw.hex(),audio=audio,scope='static only; mount UNKNOWN')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--layer',type=Path)
    p.add_argument('--awc',type=Path)
    p.add_argument('--logs',type=Path,help='single launch directory containing probe.log and hooks.log')
    a=p.parse_args()
    if a.layer or a.awc:
        if not (a.layer and a.awc) or a.logs: p.error('use --layer and --awc together, without --logs')
        result=layer(a.layer,a.awc)
    else:
        if not a.logs: verify_files()
        lines=[((a.logs or RUN/'slices')/n).read_text(encoding='utf-8-sig').splitlines() for n in ('probe.log','hooks.log')]
        require(sum('initial store2_ids:' in s.lower() for s in lines[0])==1,'need one probe launch')
        result=analyze(*lines)
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
