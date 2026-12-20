"""Offline staging only. Requires native_author.py from SIX-MOD-MASTER f05ad9d."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import tempfile
import native_author as na

ROOT = Path('audio.rpf/core.metadata.rpf')
MUSIC = ROOT / '721304c4e3b39fd6'
SOUNDS = ROOT / 'eea904bacae41bbe'
M_SHA = '64bafd6caa6b51b4b1be14790832ba988bb64a22655f385fc6cfab8d5b4f1b2e'
S_SHA = 'a35bff482d345c8a46579539b4fd05395a9552a2df7d79eab170b25fd2ff06b6'
OLD, STOCK = 0x852BF263, 0x124EE6F9
ROW, REF = 98214, 94263
VERSIONS = {'alias': '0.32.0', 'direct': '0.32.1'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(buf):
    return hashlib.sha256(buf).hexdigest()


def check_sounds(buf):
    require(sha(buf) == S_SHA, 'Not v31 sounds')
    sm = na.Meta(buf)
    for h, off in [(OLD, 0x922e6f), (STOCK, 0x882c8f)]:
        o = sm.objects[sm.by_hash[h]]
        require(o.off == off and sm.obj_bytes(o).hex() == '080b000102aaaaaaaaaaa8aaaa0000769602000c0130b70200', 'class8 mismatch')


def change(raw, mode):
    before = na.Meta(raw)
    track = before.objects[before.by_hash[0x29C9079D]]
    require(before.obj_bytes(track).hex() == '0faaaaaaaa0000009d07c929a67f0100a77f0100', 'unexpected class15')
    loc = 8 + track.off + 12
    require(before.ext[ROW] == (OLD, 2) and before.ext[REF] == (STOCK, 2), 'wrong ext rows')
    refs = [p for p in before.ext_rel if na.u32(raw, p) == ROW]
    require(refs == [loc], f'unknown/shared relocation: {refs}')
    require(mode in VERSIONS, 'bad mode')
    if mode == 'alias':
        # schema 86: three sections, then count, then (hash, kind) pairs
        pos = before.index_end + sum(map(len, before.sections)) + 4 + 8 * ROW
        old, new = OLD, STOCK
    else:
        pos, old, new = loc, ROW, REF
    require(na.u32(raw, pos) == old, 'unexpected original u32')
    edited = raw[:pos] + struct.pack('<I', new) + raw[pos+4:]
    after = na.Meta(edited)
    row = na.u32(edited, loc)
    require(row == (ROW if mode == 'alias' else REF) and after.ext[row] == (STOCK, 2), 'resolution failed')
    require(after.ext_rel == before.ext_rel and after.index == before.index, 'structure changed')
    return edited, dict(mode=mode, file_offset=pos, old=hex(old), new=hex(new), sound_row=row,
                        expected_id=hex(0x200000 | row), expected_store2='f9e64e128f2c88000100',
                        changed_bytes=sum(x != y for x, y in zip(raw[pos:pos+4], edited[pos:pos+4])), music_sha256=sha(edited))


def build(src, dst, mode, verify=False):
    src, dst = src.resolve(), dst.resolve()
    require(src not in (dst, *dst.parents) and dst not in src.parents, 'overlapping directories')
    require(not any(p.is_symlink() for p in src.rglob('*')), 'links in source')
    raw = (src / MUSIC).read_bytes()
    require(sha(raw) == M_SHA, 'Not v31 music')
    check_sounds((src / SOUNDS).read_bytes())
    data, report = change(raw, mode)
    manifest = Path('vicerpf-mod.json')
    man = json.loads((src / manifest).read_text(encoding='utf-8-sig'))
    require(man['version'] == '0.31.0', 'wrong manifest')
    man.update(version=VERSIONS[mode], description=f'DIAGNOSTIC ONLY: GOOD 4 U {mode}, base v31. No custom audio test.')

    def validate(folder):
        files = lambda d: {p.relative_to(d) for p in d.rglob('*') if p.is_file()}
        require(files(folder) == files(src), 'unexpected file list')
        for p in files(src):
            if p == manifest:
                require(json.loads((folder / p).read_text(encoding='utf-8')) == man, 'manifest mismatch')
            elif p == MUSIC:
                require((folder / p).read_bytes() == data, 'music mismatch')
            else:
                require(sha((folder / p).read_bytes()) == sha((src / p).read_bytes()), f'changed {p}')
        check_sounds((folder / SOUNDS).read_bytes())

    if verify:
        validate(dst)
    else:
        require(not dst.exists(), 'destination exists; choose a fresh directory')
        dst.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
            folder = Path(tmp) / 'stage'
            shutil.copytree(src, folder)
            (folder / MUSIC).write_bytes(data)
            (folder / manifest).write_text(json.dumps(man, indent=2) + '\n', encoding='utf-8')
            validate(folder)
            folder.rename(dst)
    return dict(report, version=VERSIONS[mode], sounds_sha256=S_SHA, verified=True, installed=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=VERSIONS)
    parser.add_argument('src', type=Path)
    parser.add_argument('dst', type=Path)
    parser.add_argument('--verify', action='store_true')
    print(json.dumps(build(**vars(parser.parse_args())), indent=2))
