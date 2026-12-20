"""Session 70: run27 alias/silence analysis. Read-only over saved slices."""
from pathlib import Path
import hashlib
import json
import re

W = Path(__file__).resolve().parent
BOUND = json.loads((W / 'boundaries.json').read_text(encoding='utf-8'))
PROBE_OFF = BOUND['probe_offset']
HOOKS_OFF = BOUND['hooks_offset']
END_T = 525.953

probe_lines = (W / 'probe27.log').read_text(encoding='utf-8', errors='replace').splitlines()
hook_lines = (W / 'hooks27.log').read_text(encoding='utf-8', errors='replace').splitlines()

# ---------- probe deck snapshots ----------
DECK_RE = re.compile(
    r'^PERIODIC t=(\d+)s tick=(\d+) (ours|control) deck\+0x(020|028) '
    r'deck=(\S+) state=(\d+) handle=(\S+) f94=(\d+) st61c=(-?\d+) id_sound=(\S+) '
    r'p318=(\S+) p340=(\S+) p348=(\S+) (.*)$')
decks = {}   # tick -> who -> slot -> dict
for lineno, line in enumerate(probe_lines, 1):
    m = DECK_RE.match(line)
    if not m:
        continue
    t, tick, who, slot, deck, state, handle, f94, st61c, ids, p318, p340, p348, rest = m.groups()
    d = dict(t=int(t), tick=int(tick), line=lineno, orig_line=lineno + PROBE_OFF,
             deck=deck.lower(), state=int(state), handle=handle.lower(), f94=int(f94),
             st61c=int(st61c), id_sound=ids.lower(), p340=p340.lower(), tail=rest.split()[0])
    decks.setdefault(int(tick), {}).setdefault(who, {})[slot] = d

probe_changes = []
last = {}
for tick in sorted(decks):
    for who in ('ours', 'control'):
        for slot in ('020', '028'):
            d = decks[tick].get(who, {}).get(slot)
            if not d:
                continue
            key = (who, slot, d['deck'], d['state'], d['handle'], d['f94'], d['st61c'],
                   d['id_sound'], d['p340'], d['tail'])
            if last.get((who, slot)) != key:
                entry = dict(d)
                entry.pop('line', None)
                probe_changes.append(entry)
                last[(who, slot)] = key

# ---------- hooks ----------
def parse_hook(line, lineno):
    c = line.rstrip('\n').split('\t')
    if len(c) < 4 or not c[0].isdigit():
        return None
    f = dict(x.split('=', 1) for x in c[3:] if '=' in x)
    return dict(line=lineno, orig_line=lineno + HOOKS_OFF, ms=int(c[0]), t=int(c[0]) / 1000.0,
                tid=c[1], kind=c[2], f=f, raw=line)

hooks = [h for h in (parse_hook(l, i) for i, l in enumerate(hook_lines, 1)) if h]
by_line = {h['line']: h for h in hooks}
OUR, CS = '0xec536d31', '0x89290e4e'


def st(h):
    return h['f'].get('station')


def obj_station(h):
    # stream_setup / stream_pick / state5 / duration / position do not carry station in all versions
    return h['f'].get('station') in (OUR, CS)


# ---------- clock alignment anchors ----------
ANCHORS = [
    dict(tick=6, t=32.563, line=59, kind='stream_setup',
         check=('control', '020', 'deck', '0x2930a0250'),
         why='control a0250 first visible (setup)'),
    dict(tick=6, t=32.703, line=68, kind='stream_setup',
         check=('ours', '020', 'deck', '0x2930a39a0'),
         why='ours a39a0 first visible (setup)'),
    dict(tick=7, t=34.313, line=108, kind='state5_eval',
         check=('control', '020', 'handle', '0x00a1'),
         why='control state5 handle 00a1'),
    dict(tick=7, t=34.344, line=112, kind='stream_setup',
         check=('control', '028', 'deck', '0x2930be560'),
         why='control preload be560 first visible'),
    dict(tick=7, t=34.719, line=140, kind='stream_setup',
         check=('ours', '028', 'deck', '0x2930c1cb0'),
         why='ours preload c1cb0 first visible'),
    dict(tick=8, t=36.031, line=201, kind='track_select',
         check=('control', '020', 'handle', '0x012c'),
         why='control active handle changes to 012c'),
    dict(tick=8, t=36.109, line=208, kind='stream_setup',
         check=('control', '028', 'deck', '0x2930be910'),
         why='control preload be910 first visible'),
    dict(tick=9, t=37.375, line=272, kind='stream_setup',
         check=('ours', '028', 'deck', '0x2930c4540'),
         why='ours preload c4540 first visible'),
    dict(tick=15, t=52.781, line=591, kind='state5_eval',
         check=('control', '020', 'p340', '0x0005001500000ad2'),
         why='control p340 AD2 first visible'),
    dict(tick=58, t=161.844, line=2447, kind='state5_eval',
         check=('control', '020', 'p340', '0x000500210003794f'),
         why='control p340 3794F first visible'),
    dict(tick=64, t=176.141, line=2679, kind='state5_eval',
         check=('control', '020', 'p340', '0x0005001b0004134c'),
         why='control p340 4134C first visible'),
    dict(tick=86, t=227.969, line=3533, kind='state5_eval',
         check=('control', '020', 'p340', '0x000500380005c036'),
         why='control p340 5C036 first visible'),
    dict(tick=98, t=257.906, line=4003, kind='stream_setup',
         check=('ours', '028', 'deck', '0x2930c4540'),
         why='ours c4540 2 PHONES preload first visible'),
    dict(tick=106, t=276.156, line=4318, kind='state5_eval',
         check=('control', '020', 'p340', '0x00050029000777d5'),
         why='control p340 777D5 first visible'),
    dict(tick=106, t=276.969, line=4333, kind='kill',
         check=('ours', '020', 'deck', '0x2930c4540'),
         why='ours active slot switches to c4540 after a39a0 kill'),
    dict(tick=106, t=278.797, line=4434, kind='state5_eval',
         check=('control', '028', 'p340', '0x00050021000777d1'),
         why='control preload p340 777D1 first visible'),
    dict(tick=114, t=293.813, line=5236, kind='state5_eval',
         check=('control', '020', 'p340', '0x0005002100080373'),
         why='control p340 80373 first visible'),
    dict(tick=127, t=322.328, line=6651, kind='state5_eval',
         check=('control', '020', 'p340', '0x0005001100089afe'),
         why='control p340 89AFE first visible'),
    dict(tick=134, t=337.578, line=7424, kind='state5_eval',
         check=('control', '020', 'p340', '0x000500110008c686'),
         why='control p340 8C686 first visible'),
    dict(tick=157, t=387.953, line=10031, kind='state5_eval',
         check=('control', '020', 'p340', '0x000500110009d810'),
         why='control p340 9D810 first visible'),
    dict(tick=185, t=446.828, line=13114, kind='state5_eval',
         check=('control', '020', 'p340', '0x00050012000b20c3'),
         why='control p340 B20C3 first visible'),
    dict(tick=205, t=489.875, line=15304, kind='kill',
         check=('ours', '020', 'state', 0),
         why='ours last music deck state 0 first visible'),
    dict(tick=208, t=497.984, line=15733, kind='state5_eval',
         check=('control', '020', 'p340', '0x00050011000ba4f3'),
         why='control p340 BA4F3 first visible'),
    dict(tick=210, t=505.891, line=16130, kind='state5_eval',
         check=('control', '028', 'p340', '0x00050031000bb801'),
         why='control preload p340 BB801 first visible'),
]
for a in ANCHORS:
    h = by_line[a['line']]
    assert h['ms'] == round(a['t'] * 1000), (a, h['ms'])
    assert h['kind'] == a['kind'], (a, h['kind'])
    who, slot, field, val = a['check']
    d = decks.get(a['tick'], {}).get(who, {}).get(slot)
    assert d is not None, a
    got = d[field]
    assert (got == val) or (str(got) == str(val)), (a, field, got, val)
    prev = decks.get(a['tick'] - 1, {}).get(who, {}).get(slot)
    if prev is not None:
        assert prev[field] != d[field], ('not first-seen', a, field, prev[field])
    a['hook_ok'] = True

N = 221
LOW = {k: float('-inf') for k in range(0, N + 2)}
HIGH = {k: float('inf') for k in range(0, N + 2)}
for a in ANCHORS:
    k, T = a['tick'], a['t']
    LOW[k] = max(LOW[k], T)
    HIGH[k - 1] = min(HIGH[k - 1], T)
# Sleep(2000) before each tick: hook-clock spacing is >= 2.0 s (dump work can add more).
for _ in range(1000):
    changed = False
    for k in range(1, N):
        v = LOW[k] + 2.0
        if LOW[k + 1] < v:
            LOW[k + 1] = v
            changed = True
    for k in range(N, 1, -1):
        v = HIGH[k] - 2.0
        if HIGH[k - 1] > v:
            HIGH[k - 1] = v
            changed = True
    if not changed:
        break
assert all(LOW[k] <= HIGH[k] + 1e-9 for k in range(1, N + 1))


def interval(k):
    lo = None if LOW[k] == float('-inf') else round(LOW[k], 3)
    hi = None if HIGH[k] == float('inf') else round(HIGH[k], 3)
    if lo is not None and hi is not None:
        return dict(lo=lo, hi=hi, mid=round((lo + hi) / 2, 3), half=round((hi - lo) / 2, 3))
    return dict(lo=lo, hi=hi)


# ---------- hook lifecycle / summary ----------
def fbool(h, *keys):
    return {k: h['f'].get(k) for k in keys}


ours_ts = [h for h in hooks if h['kind'] == 'track_select' and st(h) == OUR]
ctrl_ts = [h for h in hooks if h['kind'] == 'track_select' and st(h) == CS]

# entries transitions for ours music category
music_cat = '0x2be42a81'
ours_music = [h for h in ours_ts if h['f'].get('cat') == music_cat]
entries_changes = []
prev_e = None
for h in ours_music:
    if h['f'].get('entries') != prev_e:
        entries_changes.append(dict(t=h['t'], ms=h['ms'], line=h['line'], orig_line=h['orig_line'],
                                    entries=int(h['f']['entries']), track=h['f'].get('track'),
                                    ret=h['f'].get('ret')))
        prev_e = h['f'].get('entries')

ctrl_music = [h for h in ctrl_ts if h['f'].get('cat') == music_cat]
ctrl_music_entries = [dict(t=h['t'], ms=h['ms'], line=h['line'], orig_line=h['orig_line'],
                           entries=int(h['f']['entries']), track=h['f'].get('track'))
                      for h in ctrl_music]

SILENCE_T = 277.016
suffix = [h for h in hooks if h['t'] >= SILENCE_T]
suf_ours = [h for h in suffix if st(h) == OUR]
suf_ctrl = [h for h in suffix if st(h) == CS]

def count_by_kind(hs):
    out = {}
    for h in hs:
        out[h['kind']] = out.get(h['kind'], 0) + 1
    return out


# lane summary after SILENCE_T (hook station field present) plus deck-specific state5/position without station
suf_deck_ours = [h for h in suffix if h['kind'] in ('state5_eval', 'position', 'duration')
                 and h['f'].get('obj') in ('00000002930C4540', '00000002930A39A0', '00000002930F9288')]
# stream_pick on ours carries station
suf_pick = [h for h in suffix if h['kind'] == 'stream_pick' and st(h) == OUR]
suf_setup = [h for h in suffix if h['kind'] == 'stream_setup' and st(h) == OUR]
suf_kill = [h for h in suffix if h['kind'] == 'kill' and st(h) == OUR]
suf_ca = [h for h in suf_ours if h['kind'] == 'category_avail']
suf_ca_music = [h for h in suf_ca if h['f'].get('cat_hash') == music_cat]
suf_wl = [h for h in suf_ours if h['kind'] == 'weighted_list']
suf_ps = [h for h in suf_ours if h['kind'] == 'program_select']
suf_cs = [h for h in suf_ours if h['kind'] == 'category_select']

def uniq(hs, keyfn):
    out = {}
    for h in hs:
        v = keyfn(h)
        out[str(v)] = out.get(str(v), 0) + 1
    return out

probe_after = []
for tick in sorted(decks):
    if tick >= 106:
        for who in ('ours', 'control'):
            for slot in ('020', '028'):
                d = decks[tick].get(who, {}).get(slot)
                if d:
                    probe_after.append(dict(tick=tick, who=who, slot=slot, deck=d['deck'],
                                            state=d['state'], handle=d['handle'], f94=d['f94'],
                                            id_sound=d['id_sound'], p340=d['p340'],
                                            tail=d['tail']))

# summarize deck state runs for ticks 106..221
def deck_runs(who, slot):
    runs = []
    prev = None
    for tick in range(106, 222):
        d = decks.get(tick, {}).get(who, {}).get(slot)
        if not d:
            continue
        sig = (d['deck'], d['state'], d['handle'], d['f94'], d['st61c'],
               d['id_sound'], d['p340'], d['tail'])
        if sig != prev:
            runs.append(dict(tick_from=tick, tick_to=tick, deck=d['deck'], state=d['state'],
                             handle=d['handle'], f94=d['f94'], st61c=d['st61c'],
                             id_sound=d['id_sound'], p340=d['p340'], tail=d['tail']))
            prev = sig
        else:
            runs[-1]['tick_to'] = tick
    return runs

# last-setup / kill timeline extract
lifecycle = []
for h in hooks:
    if h['kind'] in ('stream_setup', 'kill', 'track_select') and st(h) in (OUR, CS):
        d = dict(t=h['t'], ms=h['ms'], line=h['line'], orig_line=h['orig_line'],
                 kind=h['kind'], station=st(h))
        if h['kind'] == 'stream_setup':
            d.update({k: h['f'].get(k) for k in ('obj', 'type', 'cat', 'track', 'out20', 'out00')})
        elif h['kind'] == 'kill':
            d.update({k: h['f'].get(k) for k in ('obj', 'reason', 'handle', 'state')})
        else:
            d.update({k: h['f'].get(k) for k in ('cat', 'entries', 'track', 'ret')})
        lifecycle.append(d)

# ---------- output ----------
key_ticks = [6, 7, 8, 9, 15, 19, 29, 38, 51, 58, 64, 86, 96, 98, 103, 105, 106, 107,
             114, 127, 134, 157, 185, 204, 205, 207, 208, 209, 210, 213, 221]
analysis = dict(
    source=dict(
        probe='work/session70/probe27.log', hooks='work/session70/hooks27.log',
        probe_sha256=hashlib.sha256((W / 'probe27.log').read_bytes()).hexdigest(),
        hooks_sha256=hashlib.sha256((W / 'hooks27.log').read_bytes()).hexdigest(),
        probe_slice_lines=[1, len(probe_lines)], probe_orig_lines=[1 + PROBE_OFF, len(probe_lines) + PROBE_OFF],
        hooks_slice_lines=[1, len(hook_lines)], hooks_orig_lines=[1 + HOOKS_OFF, len(hook_lines) + HOOKS_OFF],
        hooks_t_range=[hooks[0]['t'], hooks[-1]['t']],
        probe_ticks=[min(decks), max(decks)], probe_label_note='t=2*tick seconds, not wall clock',
        launch_utc=BOUND['launcher_run3_start_utc'] + '..' + BOUND['launcher_run3_end_utc'],
        launch_wall_s=528.727, pid=BOUND['probe_pid'],
    ),
    clock=dict(
        model='S(k)=hook-clock time of probe tick k. Anchors: S(k-1)<T<=S(k) for first-seen events; S(k+1)-S(k)>=2.0s (Sleep(2000)+dump work, not constant).',
        anchors=[dict(tick=a['tick'], hook_s=a['t'], hook_line=a['line'],
                      hook_orig_line=a['line'] + HOOKS_OFF, kind=a['kind'],
                      probe_check=a['check'], why=a['why']) for a in ANCHORS],
        tick_intervals={str(k): interval(k) for k in key_ticks},
        probe_note='Probe clock labels are tick*2, not wall seconds; actual mean spacing over run ~2.39 s/tick because each dump takes time. Bounds above are conservative (min 2.0 s spacing, no max).',
    ),
    silence=dict(
        classification='NO_NEXT_CHOICE_EMPTY_CANDIDATE_LIST_AFTER_TWO_ENTRIES',
        first_entries_zero=dict(t=SILENCE_T, ms=277016, line=4347, orig_line=4347 + HOOKS_OFF),
        last_setup=dict(t=257.906, ms=257906, line=4003, orig_line=4003 + HOOKS_OFF),
        last_music_kill=dict(t=489.875, ms=489875, line=15304, orig_line=15304 + HOOKS_OFF),
        observed_silence_after_last_kill_s=round(END_T - 489.875, 3),
        post_silence_observed_s=round(END_T - SILENCE_T, 3),
        entries_changes_ours_music=entries_changes,
        ours_silence_counts=count_by_kind(suf_ours),
        ours_silence_counts_all_kinds=count_by_kind(suffix),
        ours_category_avail_music=uniq(suf_ca_music, lambda h: h['f'].get('ret')),
        ours_category_avail_all=uniq(suf_ca, lambda h: (h['f'].get('cat_hash'), h['f'].get('ret'))),
        ours_weighted_list_music_present=sum(1 for h in suf_wl if music_cat in h['raw']),
        ours_weighted_list_count=len(suf_wl),
        ours_program_select_out_cat=uniq(suf_ps, lambda h: h['f'].get('out_cat')),
        ours_category_select_result=uniq(suf_cs, lambda h: (h['f'].get('result'),
                                                            h['f'].get('active_cat_hash'),
                                                            h['f'].get('active_state'))),
        ours_track_select_entries=uniq([h for h in suf_ours if h['kind'] == 'track_select'],
                                       lambda h: (h['f'].get('cat'), h['f'].get('entries'),
                                                  h['f'].get('track'))),
        ours_stream_pick=dict(count=len(suf_pick),
                              track_ret=uniq(suf_pick, lambda h: (h['f'].get('track'), h['f'].get('ret')))),
        ours_stream_setup_count=len(suf_setup),
        ours_kills=[dict(t=h['t'], obj=h['f'].get('obj'), reason=h['f'].get('reason'),
                         handle=h['f'].get('handle'), line=h['line'], orig_line=h['orig_line'])
                    for h in suf_kill],
        probe_ours_runs_106_221=deck_runs('ours', '020'),
        probe_ours_slot28_runs_106_221=deck_runs('ours', '028'),
        last_phase_note='After kill at 489.875 both ours deck slots report state=0; ticks 205..221 (to run end) show no replacement deck.',
    ),
    control=dict(
        music_track_select_entries=ctrl_music_entries,
        music_entries_min=min(x['entries'] for x in ctrl_music_entries),
        music_entries_max=max(x['entries'] for x in ctrl_music_entries),
        all_track_select_n=len(ctrl_ts),
        music_track_select_n=len(ctrl_music),
        flash_music_after_silence=[dict(t=h['t'], entries=h['f'].get('entries'),
                                        track=h['f'].get('track'), line=h['line'],
                                        orig_line=h['orig_line'])
                                   for h in ctrl_ts if h['t'] >= SILENCE_T],
        probe_control_runs_106_221=deck_runs('control', '020'),
        probe_control_slot28_runs_106_221=deck_runs('control', '028'),
        category_avail_music_after_silence=uniq(
            [h for h in suf_ctrl if h['kind'] == 'category_avail' and h['f'].get('cat_hash') == music_cat],
            lambda h: h['f'].get('ret')),
    ),
    lifecycle=lifecycle,
    probe_changes=probe_changes,
)

(W / 'analysis70.json').write_text(json.dumps(analysis, indent=2, ensure_ascii=False), encoding='utf-8')

md = []
md.append('# Сессия 70 — разбор run 27 (срезы probe27/hooks27)\n')
md.append('**Источник:** сохранённые срезы одного запуска (pid 25112, 3-й запуск в логах, UTC 01:23:24.607–01:32:13.334, 528.727 с). '
          '`probe27.log` = исходные строки 45276–85389 (offset +45274), `hooks27.log` = 12131–29308 (offset +12130). '
          'Часы проб и хуков разные; ниже только наблюдательные факты, без доказательства слышимости.\n')
md.append('## Часы и привязка тиков\n')
md.append('Модель: `S(k)` — время тика k в часах хуков. Для каждого якоря «событие впервые видно в тике k»: '
          '`S(k-1) < T <= S(k)`; между тиками не менее 2.0 с (`Sleep(2000)`), сверху интервал не ограничен, '
          'т.к. дамп пробы добавляет работу (средний шаг ~2.39 с/тик, метка `t=2*k` — не секунды стен-часа).\n')
md.append('| тик | интервал S(k), с хуков | ± |')
md.append('|---:|---|---:|')
for k in key_ticks:
    iv = interval(k)
    if iv.get('lo') is not None and iv.get('hi') is not None:
        md.append(f"| {k} | {iv['lo']:.3f} .. {iv['hi']:.3f} | {iv['half']:.3f} |")
    elif iv.get('lo') is not None:
        md.append(f"| {k} | >= {iv['lo']:.3f} | — |")
    else:
        md.append(f"| {k} | <= {iv['hi']:.3f} | — |")
md.append('\nЯкоря (строка хуков = срез; оригинал = срез + 12130):\n')
md.append('| тик | T хуков, с | строка хуков | вид | что в пробе |')
md.append('|---:|---:|---:|---|---|')
for a in ANCHORS:
    who, slot, field, val = a['check']
    md.append(f"| {a['tick']} | {a['t']:.3f} | {a['line']} / {a['line'] + HOOKS_OFF} | {a['kind']} | "
              f"{who} +0x{slot} {field}={val} ({a['why']}) |")
md.append('\nПогрешность: от ±0.3 с (тики 6–8) до ±2–5 с в середине и до ±12.5 с на разреженных участках (тики 15–57). '
          'Это интервалы, а не точные времена; для причинных выводов использованы события внутри логов.\n')

md.append('## Тишина: первая точка расхождения\n')
md.append(f"- Категория музыки `{music_cat}` доступна: `category_avail ret=1` во всех проверках (и до, и после {SILENCE_T:.3f}).")
md.append('- `program_select` продолжает выбирать `out_cat=0x2be42a81`; `category_select` даёт `result=0x2be42a81, active_state=5`; '
          '`weighted_list` продолжает включать музыкальную категорию.')
md.append('- `track_select` для нашего station `0xec536d31`: записи `entries` меняются только так:')
md.append('')
md.append('| t хуков, с | строка | entries | track | ret |')
md.append('|---:|---:|---:|---|---|')
for x in entries_changes:
    md.append(f"| {x['t']:.3f} | {x['line']} / {x['orig_line']} | {x['entries']} | {x['track']} | {x['ret']} |")
md.append('')
md.append(f"- С {SILENCE_T:.3f} (`строка 4347 / {4347 + HOOKS_OFF}`) и до конца хуков {END_T:.3f} ({round(END_T - SILENCE_T, 3)} с): "
          "`track_select entries=0, track=0, ret=0`; новых `stream_setup` — 0.")
md.append(f"- За это же окно (логируются с троттлингом): `stream_pick` — {len(suf_pick)} попыток, все `track=0 ret=0`; "
          f"`category_avail` — {len(suf_ca)} строк; `weighted_list` — {len(suf_wl)}; `program_select` — {len(suf_ps)}; "
          f"`category_select` — {len(suf_cs)}; `track_select` — {sum(1 for h in suf_ours if h['kind'] == 'track_select')} строк.")
md.append(f"- Последний музыкальный дек: `stream_setup` 257.906 (строка 4003 / {4003 + HOOKS_OFF}, C4540, 2 PHONES), "
          f"`kill` 489.875 (строка 15304 / {15304 + HOOKS_OFF}, reason 7). После kill — {round(END_T - 489.875, 3)} с наблюдения "
          "до конца лога: оба слота деков в пробе `state=0`, замены нет.\n")
md.append('Фаза активного дека по пробе (тик 106 → 221):\n')
md.append('| тики | дек | state | handle | f94 | id_sound | p340 |')
md.append('|---|---|---:|---|---:|---|---|')
for r in deck_runs('ours', '020'):
    md.append(f"| {r['tick_from']}..{r['tick_to']} | {r['deck']} | {r['state']} | {r['handle']} | "
              f"{r['f94']} | {r['id_sound']} | {r['p340']} |")
md.append('')
md.append('Оба слота `+0x020/+0x028` с тика 106 показывают один и тот же указатель `0x2930c4540`, потому что новый preload '
          'после 277.016 не выбирался; это не отдельный активный дек. До тика 105 `+0x020` = активный (A39A0→C4540), `+0x028` = preload.\n')

md.append('## Сравнение со стоком (Flash FM `0x89290e4e`) и история повтора\n')
md.append('| t хуков, с | строка | cat | entries | track |')
md.append('|---:|---:|---|---:|---|')
for h in ctrl_ts:
    md.append(f"| {h['t']:.3f} | {h['line']} / {h['orig_line']} | {h['f'].get('cat')} | {h['f'].get('entries')} | {h['f'].get('track')} |")
md.append('')
md.append(f"- У Flash FM музыкальная категория `{music_cat}`: entries от {min(x['entries'] for x in ctrl_music_entries)} "
          f"до {max(x['entries'] for x in ctrl_music_entries)}, никогда 0; после {SILENCE_T:.3f} ещё выбирает музыку "
          f"({', '.join(str(h['f'].get('entries')) for h in ctrl_ts if h['t'] >= SILENCE_T)}) и играет до конца лога.")
md.append('- Flash FM в те же секунды проходит обычные перебивки/категории (35/8 entries), возвращается к музыке и не пустеет.')
md.append('- Наша станция имеет ровно 2 записи TL (2 PHONES + GOOD 4 U alias); после того как обе были выбраны/проиграны, '
          '`entries` стал 0 и остаётся 0 при доступной категории. Это согласуется с фильтром истории повтора: кандидаты '
          'кончаются, когда оба трека уже в истории. Точная внутренняя реализация фильтра (ветка `0x1140970`) в этом '
          'разборе не дизассемблировалась; вывод — по наблюдаемому контрасту и двум записям TL.\n')

md.append('## Вывод по причине тишины\n')
md.append('- Классификация: **нет следующего выбора** (пустой список кандидатов `entries=0` при живой категории и выборе программы), '
          'а не отказ провайдера/дека: последний активный 2 PHONES имел валидный `p340`/`prov_ok=1` до kill(7), после kill нет нового setup.')
md.append('- Покрытие: проба идёт до конца запуска (тик 221; следующий тик ≥2 с не успевает до выхода игры; '
          'хуки пишут до 525.953 с при длительности запуска 528.727 с). Это не `INSUFFICIENT_COVERAGE`.')
md.append('- Окно после kill 489.875 до конца лога: 36.078 с (игра закрыта раньше 60 с); все это окно — state 0 и попытки выбора с entries=0.')
md.append('- Следующий отдельный A/B (не смешивать с v0.33.0): только список станции с дополнительными валидными ссылками '
          '(>2 записей TL) и проверка повтора после обеих ротаций; глобальные ограничения не сбрасывать. '
          'В этой сессии не устанавливался: один переменный шаг — run28 с кандидатом v0.33.0.\n')

(W / 'analysis70.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
print('ok', len(hooks), 'hook events', len(probe_changes), 'probe changes')
print('entries changes:', entries_changes)
print('silence counts ours:', count_by_kind(suf_ours))
print('intervals:', {k: interval(k) for k in (6, 7, 8, 9, 15, 58, 98, 106, 205, 208, 210, 221)})
