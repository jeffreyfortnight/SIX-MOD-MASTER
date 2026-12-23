"""Check owner AWC metadata, optionally against named deployed extracts + BankSizes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import native_author as na

EXPECTED = {
    'budu_tvoim_pesikom': (0xcd340973, 0xd7082b91, 196341, '965e0d9329fc7c9d08e6e7bbedc5d735e63957fa0e4e2a71e694a882b792161a'),
    'rayskiye_tsvety': (0x7ca79c8f, 0x08de8da2, 138513, 'a4c9e447f7889f795c9dbaf0552beeb8be83213c8fda70f23e450dccbd92751e')}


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
