"""Controlled offline test: exact v31 plus ONE relocation marker. No install."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
import native_author as na
from build_control import OLD, STOCK, MUSIC, SOUNDS, M_SHA, check_sounds, require, sha
from radio70 import arrays, rewrite, MAN, LIMIT


def marker(tables, stock, owner):
    keys = [p for p,v in tables.items() if stock+29 in v and 0x893f59+29 in v]
    require(len(keys)==1,'ambiguous stock controls')
    pos=keys[0]; vals=tables[pos]; target=owner+29
    require(vals==sorted(set(vals)) and vals[-1]<target,'not append-only')
    require(not any(target in v for v in tables.values()),'already present')
    return {pos:[target]}


def candidate(raw):
    check_sounds(raw)
    m=na.Meta(raw)
    pos,rows=na.sound_ref_table(m)
    require(rows[177968]==(0x915CB173,2),'stock leaf mismatch')
    tables=arrays(m.tail,pos,len(rows))
    off=lambda h:m.objects[m.by_hash[h]].off
    require(off(OLD)==LIMIT,'owner offset')
    plan=marker(tables,off(STOCK),off(OLD))
    tail=rewrite(m.tail,tables,plan)
    out=raw[:m.index_end]+tail
    after=na.Meta(out)
    p2,r2=na.sound_ref_table(after)
    require(len(out)==len(raw)+4 and r2==rows and after.index==m.index and after.data==m.data,'readback failed')
    require(list(arrays(after.tail,p2,len(r2)).values())==[v+plan.get(k,[]) for k,v in tables.items()],'unexpected tail diff')
    return out,plan


def stage(src,dst):
    link=lambda p:p.is_symlink() or getattr(p,'is_junction',lambda:False)()
    require(not link(src) and not link(dst),'linked path')
    src=src.resolve(strict=True); dst=dst.resolve()
    require(not dst.exists() and src not in dst.parents and not any(map(link,src.rglob('*'))),'unsafe staging')
    man=json.loads((src/MAN).read_text(encoding='utf-8-sig'))
    require(man['version']=='0.31.0' and sha((src/MUSIC).read_bytes())==M_SHA,'need exact v31')
    raw=(src/SOUNDS).read_bytes(); out,plan=candidate(raw)
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as d:
        tmp=Path(d)/'layer'; shutil.copytree(src,tmp)
        (tmp/SOUNDS).write_bytes(out)
        man.update(version='0.34.0',description='Diagnostic only: v31 + class8.sref marker; GOOD 4 U, not owner audio.')
        (tmp/MAN).write_text(json.dumps(man,indent=2)+'\n',encoding='utf-8')
        for f in src.rglob('*'):
            rel=f.relative_to(src)
            if f.is_file() and rel not in (MAN,SOUNDS): require((tmp/rel).read_bytes()==f.read_bytes(),str(rel))
        require((tmp/SOUNDS).read_bytes()==out and not dst.exists(),'readback or destination conflict')
        tmp.rename(dst)
    return dict(installed=False,version='0.34.0',music=M_SHA,before=sha(raw),after=sha(out),append=plan,delta=4)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('src',type=Path); ap.add_argument('dst',type=Path)
    a=ap.parse_args(); print(json.dumps(stage(a.src,a.dst),indent=2))
