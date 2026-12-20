"""SIX session 76. Offline staging, read-back and log review only. Python 3.10+."""
import argparse
import json
import os
import shutil
import struct
import tempfile
from pathlib import Path
import radio72 as base
import radio73
import native_author as na
from build_control import MUSIC, SOUNDS, sha, require
from check_owner_audio import EXPECTED
from radio74 import ROW, ARCHIVE, sha as file_sha

MOD = base.MOD
WORK = MOD.parents[1] / 'work'
SRC = WORK / 'session70/staging-v0.33.0'
OUT = WORK / 'session76/staging-v0.35.0'
BANK = 'budu_tvoim_pesikom'
PACK = 'core.radiostation.flash_fm'
OLD, WAVE, _, DIGEST = EXPECTED[BANK]
NEW = na.joaat(PACK + '/' + BANK)
SFX = Path('audio.rpf/sfx')
OWNER = SFX / 'core.radiostation.konchelga_fm.rpf'
FIRST = OWNER / (BANK + '.awc')
SECOND = OWNER / 'rayskiye_tsvety.awc'
ADD = SFX / (PACK + '.rpf') / FIRST.name
MAN = Path('vicerpf-mod.json')
GROUP = na.joaat('radio.stream')


def entry(blob, size):
    require(len(blob) == 12 + 5957 * ROW.size and blob[0] == 27, 'class 27 length/type')
    require(struct.pack('<I', 5957) in blob[:12], 'class 27 count not found')
    rows = list(ROW.iter_unpack(blob[12:]))
    keys = [r[0] for r in rows]
    require(keys.count(OLD) == 1 and NEW not in keys, 'missing, duplicate or conflicting bank key')
    i = keys.index(OLD)
    require(rows[i] == (OLD, size, size, 2048, GROUP, 2), 'owner row mismatch')
    require(keys.count(0x819ecf49) == 1, 'good_4_u missing or ambiguous')
    stock = [k for k in keys if k not in (OLD, 0x7ca79c8f)]
    require(stock != sorted(stock) and stock != sorted(stock, reverse=True), 'stock looks sorted; review insertion order')
    return 12 + i * ROW.size


def replace(raw, at):
    require(na.u32(raw, at) == OLD, 'wrong original key')
    return raw[:at] + na.p32(NEW) + raw[at+4:]


def plan(src):
    require((NEW, GROUP) == (0x4309e344, 0x2df83b87), 'hash convention')
    checked = base.layer(src, src/OWNER)
    sizes, = [p.relative_to(src) for p in (src/'audio.rpf').rglob('*') if p.is_file() and p.name.lower().split('.')[0]=='85428c98e5b4a8a6']
    b = na.Meta((src/sizes).read_bytes())
    obj = b.objects[b.by_hash[0xdb84788c]]
    require(b.schema == 26 and obj.off == 0x2a878, 'BankSizes schema/index')
    pos = 8 + obj.off + entry(b.obj_bytes(obj), checked['audio'][BANK]['bytes'])
    s = na.Meta((src/SOUNDS).read_bytes())
    leaf = s.objects[s.by_hash[0x3a80d69f]]
    at = 8 + leaf.off + 2
    require((leaf.cls, leaf.size)==(12,21) and na.u32(s.raw,at+4)==WAVE, 'leaf layout')
    require(na.p32(NEW) not in s.raw, 'new key already occurs in sounds')
    sounds = replace(s.raw, at)
    table = replace(b.raw, pos)
    require(na.Meta(table).index == b.index and na.Meta(sounds).index == s.index, 'index changed')
    target = bytes.fromhex(checked['static_target'])
    require(len(target)==46 and s.raw[at-27:at+19]==target, 'unexpected class8/leaf pair')
    return {sizes:table, SOUNDS:sounds}, dict(bank_offset=pos, leaf_offset=at, target=sounds[at-27:at+19].hex(), old=hex(OLD), new=hex(NEW), group=hex(GROUP))


def tree(root):
    require(root.is_dir(), 'missing directory: '+str(root))
    files = {}
    for d, dirs, names in os.walk(root, onerror=lambda e: (_ for _ in ()).throw(e)):
        for n in dirs + names:
            p = Path(d)/n
            require(not p.is_symlink() and not getattr(p.lstat(), 'st_file_attributes', 0) & 1024, 'link/reparse point: '+str(p))
        for n in names:
            p = Path(d)/n
            require(p.is_file(), 'not a regular file')
            files[p.relative_to(root)] = file_sha(p)
    return files


def expected(src):
    files = tree(src)
    require(files.get(FIRST)==DIGEST and ADD not in files and not any(ADD.parent in p.parents for p in files), 'unexpected staging pack')
    edits, info = plan(src)
    manifest = json.loads((src/MAN).read_text(encoding='utf-8-sig'))
    require(manifest['version']=='0.33.0', 'wrong manifest')
    manifest.update(version='0.35.0', description='POSHLAYA MOLLY / session 76 / experimental additive bank route, not a release')
    edits[MAN] = (json.dumps(manifest,indent=2)+'\n').encode()
    files[ADD] = files.pop(FIRST)
    files.update({k:sha(v) for k,v in edits.items()})
    info.update(changed={str(k):files[k] for k in edits}, awc=files[ADD], audibility='NOT_TESTED')
    return edits, files, info


def build(src, dst):
    src, dst = src.resolve(), dst.resolve()
    require(not dst.exists() and src not in dst.parents and WORK.resolve() in dst.parents, 'output must be new under work, outside source')
    edits, files, info = expected(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        stage = Path(tmp)/'copy'
        shutil.copytree(src,stage)
        (stage/ADD).parent.mkdir(parents=True,exist_ok=True)
        (stage/FIRST).rename(stage/ADD)
        for k, data in edits.items():
            (stage/k).write_bytes(data)
        require(tree(stage)==files, 'read-back mismatch')
        stage.rename(dst)
    return dict(info,status='STAGED_ONLY',folder=str(dst))


def stock(before, after):
    old, new = tree(before), tree(after)
    require(len(old)==169 and len(new)==170, 'need full 169 -> 170 Flash pack extracts')
    require(all(new.get(k)==v for k,v in old.items()), 'stock file changed or missing')
    require(new.get(Path(ADD.name))==DIGEST and Path(ADD.name) not in old, 'not an additive owner AWC')


def review(src, layer, before, logs):
    edits, files, info = expected(src)
    require(not (layer/FIRST).exists(), 'stale owner bank')
    for p in [MUSIC,SOUNDS,SECOND,ADD,*[k for k in edits if k not in (MAN,SOUNDS)]]:
        require(file_sha(layer/p)==files[p], 'deployed mismatch: '+str(p))
    stock(before,layer/ADD.parent)
    info.update(status='LAYER_MATCH',stock_unchanged=169)
    if logs:
        raw = [(logs/n).read_bytes() for n in ('probe.log','hooks.log')]
        result = radio73.inspect(*(x.decode('utf-8-sig').splitlines() for x in raw),static=radio73.window(bytes.fromhex(info['target'])))
        info.update(status='REVIEW_OWNER_AND_CONTROL',analysis=result,log_sha256=list(map(sha,raw)),audibility='OWNER_ONLY')
    return info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=['build','check','logs'])
    p.add_argument('--src',type=Path,default=SRC)
    p.add_argument('--archive',type=Path)
    p.add_argument('--layer',type=Path)
    p.add_argument('--before',type=Path)
    p.add_argument('--logs',type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    require(not a.out.exists() and WORK.resolve() in a.out.resolve().parents, 'new report under work required')
    if a.mode=='build':
        require(a.archive and file_sha(a.archive)==ARCHIVE, 'need active run29 audio.rpf')
        result=build(a.src, OUT)
    else:
        require(a.layer and a.before and (a.mode!='logs' or a.logs), 'need --layer --before and for logs --logs')
        result=review(a.src,a.layer,a.before,a.logs if a.mode=='logs' else None)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2)
    print(result['status'],a.out)


if __name__=='__main__':
    main()
