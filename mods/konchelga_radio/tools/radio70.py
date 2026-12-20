"""Offline experiment, SIX-MOD-MASTER b849db1. No install or runtime writes."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import tempfile
import native_author as na
from build_control import SOUNDS, MUSIC, require, sha, OLD
from check_owner_audio import check

MSHA = 'd45119c4c9ec6db579a026bd79507e48fbad56c0331b8eb3cf3fbbb004d2b844'
SSHA = '970dcf47390606e5b6de0cf1fec614baa3c824225073541e57c6bde94fea82f0'
LEAF = 0x3a80d69f
LIMIT = 0x922e6f
MAN = Path('vicerpf-mod.json')


def arrays(tail, ref, count):
    p = 0
    result = {}
    while p < len(tail):
        require(p + 4 <= len(tail), 'partial count')
        n = na.u32(tail, p)
        end = p + 4 + n * (8 if p == ref else 4)
        require(end <= len(tail), 'unknown tail format')
        if p == ref:
            require(n == count, 'sref count')
        else:
            result[p] = list(struct.unpack_from(f'<{n}I', tail, p+4))
        p = end
    require(ref in [0] + [a+4+4*len(v) for a,v in result.items()], 'sref not aligned')
    return result


def census(tables, streams, leaves, own, leaf):
    # Infer only homogeneous stock populations. Never hard-code runtime IDs.
    targets = [('stream.sref', streams, own, 21), ('leaf.bank', leaves, leaf, 2),
               ('leaf.wave', leaves, leaf, 6), ('leaf.defA', leaves, leaf, 13),
               ('leaf.defB', leaves, leaf, 17)]
    rows, plan, errors = [], {}, []
    sets = {p:set(v) for p,v in tables.items()}
    for name, bases, dest, field in targets:
        hits = []
        matches = []
        for p, values in sets.items():
            for bias in (0,8):
                k = sum(b+field+bias in values for b in bases)
                if k:
                    hits.append([p,bias,k])
                    if k == len(bases):
                        matches.append((p,bias))
        rows.append(dict(field=name, sample=len(bases), hits_table_bias_count=hits))
        if len(bases) < 100 or len(matches) > 1 or (hits and not matches):
            errors.append(name + ': insufficient or inconsistent evidence')
        elif matches:
            p,bias = matches[0]
            vals = tables[p]
            x = dest+field+bias
            if vals != sorted(sets[p]) or not vals or vals[-1] >= x:
                errors.append(name + ': not append-only')
            else:
                plan.setdefault(p, []).append(x)
        elif name in ('stream.sref','leaf.bank'):
            errors.append(name + ': no relocation array found')
    return dict(census=rows, append={p:sorted(v) for p,v in plan.items()}, blockers=errors)


def rewrite(tail, tables, plan):
    out = tail
    for p, add in sorted(plan.items(), reverse=True):
        values = tables[p] + add
        require(values == sorted(set(values)), 'non-monotone patch')
        end = p+4+4*len(tables[p])
        out = out[:p]+struct.pack(f'<{len(values)+1}I',len(values),*values)+out[end:]
    return out


def candidate(raw, build):
    require(sha(raw) == SSHA, 'need exact v29 sounds')
    m = na.Meta(raw)
    ref, refs = na.sound_ref_table(m)
    tables = arrays(m.tail, ref, len(refs))
    s,l = [m.objects[m.by_hash[h]] for h in (OLD, LEAF)]
    sb,lb = m.obj_bytes(s),m.obj_bytes(l)
    require((s.off,l.off,s.size,l.size)==(LIMIT,LIMIT+25,25,21), 'owner offsets')
    require(na.u32(sb,15)==196341 and na.u32(sb,21)==198193 and refs[198193]==(LEAF,2),'owner sref')
    require(struct.unpack_from('<II',lb,2)==(0xcd340973,0xd7082b91),'owner bank')
    streams, leaves = set(),set()
    byhash = m.by_hash
    for o in m.objects:
        if o.off >= LIMIT or o.cls!=8 or o.size!=25:
            continue
        b=m.obj_bytes(o)
        if b[:15]!=sb[:15] or b[19:21]!=sb[19:21]:
            continue
        idx=na.u32(b,21)
        if idx>=len(refs) or refs[idx][1]!=2 or refs[idx][0] not in byhash:
            continue
        child=m.objects[byhash[refs[idx][0]]]
        c=m.obj_bytes(child)
        if child.off<LIMIT and len(c)==21 and c[:2]==lb[:2] and c[10:]==lb[10:]:
            streams.add(o.off); leaves.add(child.off)
    r=census(tables,streams,leaves,s.off,l.off)
    r['arrays']=[dict(offset=p,count=len(v),last=v[-1:] ) for p,v in tables.items()]
    if not {0x882c8f,0x893f59} <= streams or not {0x882ca8,0x893f72} <= leaves:
        r['blockers'].append('missing stock controls')
    if not build or r['blockers']:
        return r,None
    tail=rewrite(m.tail,tables,r['append'])
    edited=raw[:m.index_end]+tail
    after=na.Meta(edited)
    pos,rows=na.sound_ref_table(after)
    rebuilt=arrays(tail,pos,len(rows))
    require(rows==refs and after.index==m.index and after.data==m.data,'readback mismatch')
    require(list(rebuilt.values())==[v+r['append'].get(p,[]) for p,v in tables.items()],'unexpected array diff')
    r.update(sounds_sha256=sha(edited),music_sha256=MSHA,installed=False)
    return r,edited


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('src',type=Path)
    ap.add_argument('--build',type=Path,metavar='NEW_DIR')
    a=ap.parse_args(); src=a.src.resolve()
    require(not any(p.is_symlink() or getattr(p,'is_junction',lambda:False)() for p in src.rglob('*')), 'links')
    require(sha((src/MUSIC).read_bytes())==MSHA,'need v29 music')
    man=json.loads((src/MAN).read_text(encoding='utf-8-sig'))
    require(man['version']=='0.29.0','need v29 manifest')
    require(all(all(x['checks'].values()) for x in check(Path(__file__).resolve().parents[1]).values()),'owner AWC')
    report,edited=candidate((src/SOUNDS).read_bytes(),bool(a.build))
    if report['blockers']:
        print(json.dumps(report,indent=2)); return 2
    if a.build:
        dst=a.build.resolve()
        require(not dst.exists() and src not in dst.parents and not a.build.is_symlink(),'unsafe destination')
        dst.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dst.parent) as d:
            tmp=Path(d)/'staging'; shutil.copytree(src,tmp)
            (tmp/SOUNDS).write_bytes(edited)
            man.update(version='0.33.0',description='EXPERIMENT ONLY: owner entry 0, inferred sound tail markers. Not verified in game.')
            (tmp/MAN).write_text(json.dumps(man,indent=2)+'\n',encoding='utf-8')
            require((tmp/SOUNDS).read_bytes()==edited and sha((tmp/MUSIC).read_bytes())==MSHA,'disk readback')
            for f in src.rglob('*'):
                rel=f.relative_to(src)
                if f.is_file() and rel not in (MAN,SOUNDS):
                    require(f.read_bytes()==(tmp/rel).read_bytes(),str(rel))
            require(not dst.exists(),'destination exists'); tmp.rename(dst)
        report['staging']=str(dst)
    print(json.dumps(report,indent=2)); return 0


if __name__=='__main__':
    raise SystemExit(main())
