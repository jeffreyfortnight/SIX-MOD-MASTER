"""Offline tests for radio81 (run 48 leafwatch parser); no game data needed."""
import unittest

import radio81


def lw(t, role, label='ours', prov='0x2f76', **fields):
    base = {
        't_abs': str(t), 'label': label, 'deck': '0x1000', 'state': '5', 'f94': '2',
        'id_sound': '0x217fa6', 'prov': prov, 'slot': '53', 'pool': '5',
        'role': role, 'ptr': '0x10a70000',
    }
    base.update(fields)
    prefix = '\t'.join([base['t_abs'], 'leafwatch', base['label']] + [
        f'{k}={base[k]}' for k in ('deck', 'state', 'f94', 'id_sound', 'prov', 'slot', 'pool', 'role', 'ptr')
    ])
    return prefix + ''.join('\t' + k + '=' + v for k, v in fields.items())


class TestRadio81(unittest.TestCase):
    def test_split_by_marker_and_parse_leafwatch(self):
        lines = [
            '=== konchelga probe attach pid=1 tid=2',
            lw(1000, 'parent', q1c0='0x10000000000137e'),
            lw(1220, 'leaf', h21c='0x008b', slot16='b89b1f0182664a0058cb000080bb1a00'),
            '=== konchelga probe attach pid=3 tid=4',
            lw(5000, 'parent', q1c0='0x100000000000fdf'),
        ]
        parts = radio81.split_by_marker(lines, radio81.PROBE_LAUNCH)
        self.assertEqual(len(parts), 2)
        rows = radio81.parse_leafwatch(parts[0])
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['t_abs'], 1000)
        self.assertEqual(rows[1]['role'], 'leaf')
        self.assertEqual(rows[1]['slot16'], 'b89b1f0182664a0058cb000080bb1a00')
        self.assertEqual(radio81.q1c0_key(rows[0]), 0x137e)

    def test_cadence_detects_gap_over_400(self):
        rows = [{'t_abs': t} for t in (1000, 1220, 1440, 1900)]
        c = radio81.cadence(rows)
        self.assertEqual(c['max_gap_ms'], 460)
        self.assertEqual(c['gaps_over_400'], 1)
        rows2 = [{'t_abs': t} for t in (1000, 1220, 1440, 1660)]
        self.assertTrue(radio81.cadence(rows2)['gaps_over_400'] == 0)

    def test_freeze_point_and_slot16_plus8(self):
        conts = [{'u120': '50790'}, {'u120': '51014'}, {'u120': '56993'},
                 {'u120': '56993'}, {'u120': '56993'}]
        self.assertEqual(radio81.freeze_point(conts, 'u120'), 2)
        self.assertIsNone(radio81.freeze_point([{'u120': '1'}, {'u120': '2'}]))
        self.assertTrue(radio81.slot16_plus8_is_minus1('b89b1f0182664a00ffffffff80bb1a00'))
        self.assertFalse(radio81.slot16_plus8_is_minus1('b89b1f0182664a0058cb000080bb1a00'))
        self.assertIsNone(radio81.slot16_plus8_is_minus1('unreadable'))
        self.assertIsNone(radio81.slot16_plus8_is_minus1('none'))

    def test_provider_windows_identifies_our_track_and_freeze(self):
        lines = [
            lw(1000, 'parent', q1c0='0x10000000000137e'),
            lw(1000, 'cont', u120='50790'),
            lw(1000, 'leaf', h21c='0x008b', slot16='b89b1f0182664a0058cb000080bb1a00'),
            lw(1220, 'cont', u120='56993'),
            lw(1440, 'cont', u120='56993'),
            lw(1660, 'leaf', h21c='0x008b', slot16='b89b1f0182664a0058cb000080bb1a00'),
        ]
        wins = radio81.provider_windows(radio81.parse_leafwatch(lines), 'ours')
        self.assertEqual(len(wins), 1)
        w = wins[0]
        self.assertEqual(w['track'], 'ours')
        self.assertEqual(w['dur_s'], 0.66)
        self.assertEqual(w['cont_u120_first'], '50790')
        self.assertEqual(w['cont_u120_last'], '56993')
        self.assertEqual(w['cont_u120_freeze']['u120'], '56993')
        self.assertEqual(w['leaf_conditions']['h21c_ffff'], 0)
        self.assertEqual(w['leaf_conditions']['slot16_bad'], 0)
        self.assertEqual(w['leaf_conditions']['slot16_plus8_minus1'], 0)

    def test_run49_s1_freeze_and_wave_summary(self):
        conts = [
            {'t_abs': 1000, 's1': '0x006c8ae2', 'u120': '74093'},
            {'t_abs': 1250, 's1': '0x006cd2e2', 'u120': '74290'},
            {'t_abs': 1500, 's1': '0x006cd2e2', 'u120': '74290'},
            {'t_abs': 1750, 's1': '0x006cd2e2', 'u120': '74290'},
        ]
        fp = radio81.freeze_field(conts, 's1')
        self.assertEqual(fp['at_ms'], 250)
        self.assertEqual(fp['value'], '0x006cd2e2')
        self.assertEqual(fp['rows_after'], 3)
        waves = [{'role': 'wave', **{f: '1' for f in radio81.WAVE_FIELDS}}]
        s = radio81.wave_summary(waves)
        self.assertEqual(s['rows'], 1)
        self.assertEqual(s['distinct']['w+0x840'], ['1'])
        self.assertEqual(radio81.wave_summary([])['note'], 'no wave rows (probe < v0.33.0?)')

    def test_run49_timeline_orders_events_and_maps_caller(self):
        rows = [
            lw(1000, 'parent', prov='0x2c35', f94='2', q1c0='0x137e'),
            lw(1000, 'cont', prov='0x2c35', s1='0x006c8ae2', u120='74093'),
            lw(1250, 'cont', prov='0x2c35', s1='0x006cd2e2', u120='74290'),
            lw(1500, 'cont', prov='0x2c35', s1='0x006cd2e2', u120='74290'),
            lw(1750, 'cont', prov='0x2c35', s1='0x006cd2e2', u120='74290'),
        ]
        hooks = [
            '2000\t1\tstats\tfoo=1',
            '3300\t1\tstate_set\tprov=0x2c35\tpool=5\tslot=27\tstate=2->3\tcaller=0x4ddafd9',
            '3600\t1\tbundle_dtor\tobj=0x1\tflag=1\tpool=5\tslot=27\tcaller=0x42e96a',
            '3700\t1\tkill\treason=7',
        ]
        tl = radio81.timeline(radio81.parse_leafwatch(rows), hooks, '0x2c35', 1000, 3000)
        self.assertEqual([e['event'] for e in tl],
                         ['f94=2', 'slot16.s1 freeze', 'u120 freeze', 'state_set ->3', 'bundle_dtor', 'kill'])
        self.assertIn('bit +0x1F', tl[3]['detail'])
        self.assertEqual(tl[1]['t_abs'], 1250)
        self.assertEqual(radio81.STATE3_BRANCH['0x4ddafc8'], 'vtable+0x70 == 0')

    def test_state_set_and_missing_hooks(self):
        hook_lines = [
            '# hook 19 state_set rva=0x4de1600 status=ok(0)',
            '1000\t1\tstate_set\tprov=0x1e9c\tpool=5\tslot=53\tstate=2->3\tcaller=0x4ddab50',
            '1200\t1\tstate_set\tprov=0x1e9c\tpool=5\tslot=53\tstate=1->2\tcaller=0x4ddab50',
            '1400\t1\tstate_set\tprov=0x2f76\tpool=5\tslot=20\tstate=2->3\tcaller=0x4de2690',
        ]
        st = radio81.parse_state_set(hook_lines)
        self.assertEqual(st['count'], 3)
        self.assertEqual(st['to3'], 2)
        self.assertEqual(st['to3_callers'], {'0x4ddab50': 1, '0x4de2690': 1})
        self.assertEqual(len(radio81.parse_hook_status(hook_lines)), 1)
        r = radio81.analyze([lw(1000, 'parent')], None)
        self.assertFalse(r['hooks_loaded'])
        self.assertIn('hooks.log absent', r['hooks_note'])


if __name__ == '__main__':
    unittest.main()
