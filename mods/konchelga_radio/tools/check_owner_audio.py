"""Check owner AWC metadata, optionally against named deployed extracts + BankSizes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import native_author as na

EXPECTED = {
    'budu_tvoim_pesikom': (0xcd340973, 0xd7082b91, 196341, '807850bf710f9f6523a754d94a8d2f5711172dec8d656c52b6ea373021a6b52e'),
    'rayskiye_tsvety': (0x7ca79c8f, 0x08de8da2, 138513, '17cbfffc1cb731302236fdefe436201188da17709043777d4edadbd0f54a134b')}


def check(mod, extracted=None, sizes=None):
    cfg = json.loads((mod / 'konchelga.json').read_text(encoding='utf-8-sig'))
    rows = cfg['tracks']
    if sorted(x['id'] for x in rows) != sorted(EXPECTED):
        raise ValueError('track list differs from f05ad9d')
    report = {}
    for t in rows:
        bank = t['id']
        container, wave, ms, digest = EXPECTED[bank]
        raw = (mod / t['awc']).read_bytes()
        stream, = na.parse_awc(raw, bank)
        checks = dict(source_sha=hashlib.sha256(raw).hexdigest() == digest,
                      container=na.joaat(cfg['station']['pack'] + '/' + t['bank']) == container,
                      wave=na.joaat(t['stream']) == wave, sid=stream.sid == wave & 0x1fffffff,
                      metadata=(stream.codec, stream.rate, stream.channels, stream.duration_ms) == (11, 48000, 2, ms))
        if extracted:
            checks['deployed_bytes'] = (extracted / (bank + '.awc')).read_bytes() == raw
        if sizes:
            sig = struct.pack('<IIIIII', container, len(raw), len(raw), 0x800, 0x2df83b87, 2)
            checks['unique_bank_signature'] = sizes.read_bytes().count(sig) == 1
        report[bank] = dict(bytes=len(raw), duration_ms=stream.duration_ms, stream_id=hex(stream.sid), checks=checks)
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mod', type=Path)
    p.add_argument('--extracted', type=Path)
    p.add_argument('--sizes', type=Path)
    a = p.parse_args()
    if bool(a.extracted) != bool(a.sizes):
        p.error('For deployed comparison supply both --extracted and --sizes')
    result = check(**vars(a))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if all(all(x['checks'].values()) for x in result.values()) else 1)
