"""Single launch only. Times use separate clocks. Do not infer audibility."""
from collections import Counter
import argparse,json,re
from pathlib import Path
from audit_run26 import fields


def analyze(probe,hooks):
    ids=Counter(); marks=Counter(); events=[]; decks=[]; counts=Counter(); spans={}
    def span(key,t):
        lo,hi=spans.get(key,(t,t)); spans[key]=[min(lo,t),max(hi,t)]
    for i,line in enumerate(probe,1):
        line=line.lower(); f=fields(line)
        t=re.search(r'\bt=(\d+(?:\.\d+)?)s',line)
        if t: span('probe_s',float(t[1]))
        if 'store2_ids:' in line:
            m=re.search(r'ours@98214:([0-9a-f]{20})\b',line); ids[m[1] if m else 'missing']+=1
        if 'store1_offsets:' in line:
            for name,hx in re.findall(r'(ours|good4u|2phones)@0x[0-9a-f]+:in\[class=8\]=([a-f0-9]{64})\b',line):
                b=bytes.fromhex(hx)
                if b[25:27]==b'\x0c\x00':
                    marks[f'{name} sref={int.from_bytes(b[21:25],"little"):#x} next_leaf_bank={int.from_bytes(b[27:31],"little"):#x}']+=1
        if 'ours deck+' in line and f.get('id_sound','').lstrip('0').removeprefix('x').lstrip('0') in ('217fa6','217b3a'):
            decks.append(dict(line=i,**{k:f.get(k) for k in ('t','deck','id_sound','state','handle','f94','st61c','p340','prov_ok','prov_ptr')}))
    for i,line in enumerate(hooks,1):
        cols=line.lower().strip().split('\t')
        if len(cols)<4 or not cols[0].isdigit():continue
        t=int(cols[0])/1000; span('hooks_s',t)
        f=fields(line.lower()); station=f.get('station'); kind=cols[2]
        if station not in ('0xec536d31','0x89290e4e'):continue
        counts[station+' '+kind]+=1
        if kind in ('track_select','program_select','category_select','category_avail','weighted_list','stream_setup','stream_pick','kill','kill_fields','wrapper_register_tl'):
            events.append(dict(line=i,sec=t,event=kind,fields=f))
    return dict(warning='One segment only. Independent clocks. Samples are not proof of active audio. Adjacent leaf is not necessarily referenced.',spans=spans,store2=ids,alias_only=set(ids)=={'f9e64e128f2c88000100'},store1=marks,counts=counts,events=events,decks=decks)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('probe',type=Path);p.add_argument('hooks',type=Path);a=p.parse_args()
    with a.probe.open(encoding='utf-8-sig',errors='replace') as probe,a.hooks.open(encoding='utf-8-sig',errors='replace') as hooks:
        print(json.dumps(analyze(probe,hooks),indent=2))
