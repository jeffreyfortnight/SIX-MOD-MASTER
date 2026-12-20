"""Session 75: offline, read-only evidence collector for Konchelga FM."""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

ARCHIVE = '25c5d56374fe11e1725b3fbef3800d2bdabee7dbdd737f55297b92adcd0a0e6f'
SONG = '015802c0523c903ee38a1d6047d16c5e8509f9bd4420e6df2df6c9d295b0718f'
KEYS = ('0xcd340973', '0xb28a65e1')
FIELDS = ['line', 'event', 'bank', 'result', 'runtime_id']
READ = re.compile(r'^read\s+.*[\\/]audio\.rpf\s+0x([\da-f]+)\s+\+0x([\da-f]+)\s*$', re.I)
HINT = re.compile(r'bank|leaf|mount|cd340973|b28a65e1|konchelga_fm|2_phones|budu_tvoim_pesikom', re.I)


def locate(path, song, chunk=16 << 20):
    # Compare the complete AWC even across chunk boundaries. No TOC assumptions.
    if len(song) < 64:
        raise ValueError('Short AWC')
    sha = hashlib.sha256()
    tail, pos, hits = b'', 0, []
    with path.open('rb') as f:
        while True:
            data = f.read(chunk)
            if not data:
                break
            sha.update(data)
            buf = tail + data
            start = 0
            while True:
                i = buf.find(song[:64], start)
                if i < 0 or i + len(song) > len(buf):
                    break
                if buf.startswith(song, i):
                    hits.append(pos - len(tail) + i)
                start = i + 1
            tail = buf[1-len(song):]
            pos += len(data)
    return sha.hexdigest(), hits


def scan(lines, span=None):
    out = dict(lines=0, headers=0, audio_reads=0, hint_count=0, first_hint_lines=[],
               intersects=None if span is None else 0, first_read_lines=[])
    for n, line in enumerate(lines, 1):
        out['lines'] = n
        if line.strip().lower().startswith('vicerpf_mods:'):
            out['headers'] += 1
        if HINT.search(line):
            out['hint_count'] += 1
            if out['hint_count'] <= 50:
                out['first_hint_lines'].append(n)
        m = READ.match(line)
        if not m:
            continue
        off, size = (int(s, 16) for s in m.groups())
        if size <= 0:
            continue
        out['audio_reads'] += 1
        if span and off < span[1] and off + size > span[0]:
            out['intersects'] += 1
            if len(out['first_read_lines']) < 10:
                out['first_read_lines'].append(n)
    return out


def events(f, line_count):
    reader = csv.DictReader(f)
    if reader.fieldnames != FIELDS:
        raise ValueError('Wrong CSV header')
    rows, prev = [], 0
    for r in reader:
        if None in r or None in r.values() or not re.fullmatch('[1-9][0-9]*', r['line']):
            raise ValueError('Malformed event')
        n = int(r['line'])
        if not prev < n <= line_count or r['bank'] not in KEYS:
            raise ValueError('Invalid line order, range or key')
        prev = r['line'] = n
        e, status, rid = r['event'], r['result'], r['runtime_id']
        if e not in ('register', 'leaf') or status not in ('ok', 'fail', 'unknown'):
            raise ValueError('Invalid event or result')
        if rid:
            if status != 'ok' or not re.fullmatch('0x[0-9a-f]{1,8}', rid) or int(rid, 16) == 0xffffffff:
                raise ValueError('Invalid runtime_id')
            r['runtime_id'] = hex(int(rid, 16))
        rows.append(r)
    return rows


def assess(rows, key):
    regs = [r for r in rows if r['bank'] == key and r['event'] == 'register']
    leaf = next((r for r in rows if r['bank'] == key and r['event'] == 'leaf'), None)
    if not leaf or not regs:
        return 'UNKNOWN'
    before = [r for r in regs if r['line'] < leaf['line']]
    if not before:
        return 'REGISTER_ONLY_AFTER_FIRST_OBSERVED_LEAF'
    if len(before) != 1:
        return 'REVIEW_MULTIPLE_REGISTRATIONS'
    reg = before[0]
    if reg['result'] == 'fail':
        return 'REPORTED_FAILURE_BEFORE_LEAF'
    if not reg['runtime_id']:
        return 'UNKNOWN'
    if leaf['runtime_id'] and reg['runtime_id'] != leaf['runtime_id']:
        return 'REVIEW_ID_DIFFERENCE'
    return 'REPORTED_ID_BEFORE_LEAF'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--log', type=Path, required=True)
    p.add_argument('--archive', type=Path)
    p.add_argument('--awc', type=Path)
    p.add_argument('--events', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if bool(a.archive) != bool(a.awc):
        p.error('Specify both --archive and --awc')
    span = None
    matches = None
    if a.archive:
        song = a.awc.read_bytes()
        if hashlib.sha256(song).hexdigest() != SONG:
            p.error('Reference AWC mismatch')
        digest, offsets = locate(a.archive, song)
        if digest != ARCHIVE:
            p.error('Active archive differs from run 29; STOP')
        matches = len(offsets)
        if matches == 1:
            span = offsets[0], offsets[0] + len(song)
    with a.log.open(encoding='utf-8-sig', errors='replace') as f:
        stats = scan(f, span)
    rows = []
    if a.events:
        if stats['headers'] > 1:
            p.error('Multiple launches; isolate one log')
        with a.events.open(encoding='utf-8-sig', newline='') as f:
            rows = events(f, stats['lines'])
    verdict = {k: assess(rows, k) for k in KEYS}
    result = dict(session=75, archive_sha256=ARCHIVE if a.archive else None,
                  exact_awc_copies=matches, log=stats, manual_events=rows,
                  registration=verdict, mount='UNKNOWN', sound='NOT_TESTED')
    with a.out.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(verdict))
    return 0 if all(v == 'REPORTED_ID_BEFORE_LEAF' for v in verdict.values()) else 3


if __name__ == '__main__':
    raise SystemExit(main())
