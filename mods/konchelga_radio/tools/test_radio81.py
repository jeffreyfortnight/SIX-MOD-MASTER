"""Offline tests for radio81 (run 48 leafwatch parser); no game data needed."""
import unittest
from pathlib import Path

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
        # Session 101 errata: 0x4ddafd9 = vtable+0x70 == 0 (stop bit is +0xF8 & 0x10).
        self.assertIn('vtable+0x70 == 0', tl[3]['detail'])
        self.assertEqual(tl[1]['t_abs'], 1250)
        self.assertEqual(radio81.STATE3_BRANCH['0x4ddafc8'], 'bit +0xF8 & 0x10 (no live child / timeout 0xea61)')
        self.assertEqual(radio81.STATE3_BRANCH['0x4ddafd9'], 'vtable+0x70 == 0 (normal tick said done)')

    def test_run50_bitflip_parser_and_summary(self):
        lines = [
            '50239750\tbitflip\tcontrol\tdeck=0x2930f4cd0\tprov=0x1aec8\tslot=12\tpool=5\trole=parent'
            '\tptr=0x10a463040\tf8=0x20->0x22\tf7=0x02->0x06\tf9=0x6a->0xea\tf1f=0x00->0x00'
            '\tbit10=0->0\ts1=?\tu120=?\tt48=0x00000000\tnowtbl=160394\twait_elapsed=?\texpired=0',
            '51238250\tbitflip\tours\tdeck=0x2930f8320\tprov=0x91e2\tslot=20\tpool=5\trole=cont'
            '\tptr=0x10a82f440\tf8=0x00->0x22\tf7=0x02->0x02\tf9=0x6a->0xea\tf1f=0x00->0x00'
            '\tbit10=0->1\ts1=8155318\tu120=84945\tt48=0x0001a2b0\tnowtbl=87680\twait_elapsed=420\texpired=1',
        ]
        bf = radio81.parse_bitflip(lines)
        self.assertEqual(len(bf), 2)
        self.assertEqual(bf[0]['t_abs'], 50239750)
        self.assertEqual(bf[1]['label'], 'ours')
        self.assertEqual(bf[1]['bit10'], '0->1')
        s = radio81.bitflip_summary(bf)
        self.assertEqual(s['rows'], 2)
        self.assertEqual(s['ours'], 1)
        self.assertEqual(s['control'], 1)
        self.assertEqual(s['bit10_0to1'], 1)
        self.assertEqual(s['bit10_1to0'], 0)
        self.assertEqual(s['t48_nonzero'], 1)
        self.assertEqual(s['expired_1'], 1)
        self.assertEqual(radio81.bitflip_summary([])['rows'], 0)

    def test_run50_wavevt_parser(self):
        lines = [
            '51207625\tleafwatch\tours\tdeck=0x2930f8320\tstate=5\tf94=2\tid_sound=0x00217fa6'
            '\tprov=0x3bb2\tslot=5\tpool=5\trole=wavevt\tptr=0x7ffd7a4a45a0\twave=0x10be1a810'
            '\tvt0=rva=0x43a63e0\tvt1=rva=0x2eac50\tvt2=rva=0x4f6f700\tvt3=rva=0x110730'
            '\tvt4=rva=0x4380\tvt5=rva=0x4380\tvt6=rva=0x21b9c40\tvt7=rva=0x5f40510',
            '51207625\tleafwatch\tours\tdeck=0x2930f8320\tstate=5\tf94=2\tprov=0x3bb2'
            '\trole=parent\tptr=0x10a82f6a0',
        ]
        wv = radio81.parse_wavevt(lines)
        self.assertEqual(len(wv), 1)
        self.assertEqual(wv[0]['label'], 'ours')
        self.assertEqual(wv[0]['vt'][0], 'rva=0x43a63e0')
        self.assertEqual(wv[0]['vt'][7], 'rva=0x5f40510')
        r = radio81.analyze(lines, None)
        self.assertEqual(len(r['wavevt']), 1)
        self.assertEqual(r['bitflip']['rows'], 0)

    def test_run50_join_by_pointer_vtbl_disambiguates_reused_slot(self):
        # Same pointer 0x10a82f6a0 appears as PARENT_VT (0x65f9580 -> class 0x9580) in leafwatch
        # and as a different vtable (0x65f82f0 -> class 0x82f0) in state_set bit-branch events.
        probe = [
            '51207625\tleafwatch\tours\tdeck=0x2930f8320\tstate=5\tf94=2\tprov=0x3bb2\tslot=5\tpool=5'
            '\trole=parent\tptr=0x10a82f6a0\tvtbl=0x65f9580(parent)\tf8=0x22',
            '51207890\tleafwatch\tours\tdeck=0x2930f8320\tstate=5\tf94=2\tprov=0x3bb2\tslot=5\tpool=5'
            '\trole=parent\tptr=0x10a82f6a0\tvtbl=0x65f9580(parent)\tf8=0x22',
        ]
        hooks = [
            # Our parent dies via vtable+0x70 (0x4ddafd9), bit 0x10 clear.
            '40000\t1\tstate_set\tprov=000000010A82F6A0\tvtbl=0x7a4a9580\tpool=5\tslot=5'
            '\tstate=2->3\tcaller=0x4ddafd9\tpf8=0x22\tpf7=0x06',
            # Bit-branch (0x4ddafc8, pf8=0xba) on same pointer but DIFFERENT vtbl class.
            '20000\t1\tstate_set\tprov=000000010A82F6A0\tvtbl=0x7a4a82f0\tpool=5\tslot=5'
            '\tstate=2->3\tcaller=0x4ddafc8\tpf8=0xba\tpf7=0xe6',
        ]
        self.assertEqual(radio81.norm_ptr('000000010A82F6A0'), '10a82f6a0')
        self.assertEqual(radio81.vtbl_class('0x7a4a9580'), 0x9580)
        self.assertEqual(radio81.vtbl_class('0x65f9580'), 0x9580)
        j = radio81.join_by_pointer(probe, hooks)
        self.assertEqual(len(j), 1)
        p = j[0]
        self.assertEqual(p['vtbl_class'], 0x9580)
        self.assertEqual(p['state_to3_callers'], {'0x4ddafd9': 1})
        self.assertEqual(p['bit_branch_same_ptr']['total'], 1)
        self.assertEqual(p['bit_branch_same_ptr']['matching_vtbl_class'], 0)
        self.assertEqual(p['bit_branch_same_ptr']['other_vtbl_class'], 1)
        self.assertEqual(p['bit_branch_same_ptr']['other_vtbl_classes'], {'0x82f0': 1})
        self.assertEqual(radio81.analyze(probe, hooks)['join_by_pointer'][0]['prov'], '0x3bb2')

    def test_run51_ungated_pf8_p7f_and_a2_r1_fields(self):
        lines = [
            '51207625\tleafwatch\tours\tdeck=0x2930f8320\tstate=4\tf94=2\tprov=0x3bb2\tslot=5\tpool=5'
            '\trole=parent\tptr=0x10a82f6a0\tprov_ptr=0x10a82f6a0\tst20=0x2930f8320\tst28=0x293114c60'
            '\td60=0x00\td61=0x01\td62=0x00\tpf8=0x22\tp7f=0x0a',
            '51207890\tleafwatch\tours\tdeck=0x2930f8320\tstate=4\tf94=2\tprov=0x3bb2\tslot=5\tpool=5'
            '\trole=parent\tptr=0x10a82f6a0\tprov_ptr=0x10a82f6a0\tst20=0x2930f8320\tst28=0x293114c60'
            '\td60=0x00\td61=0x01\td62=0x00\tpf8=0x32\tp7f=0x0a',
        ]
        w = radio81.provider_windows(radio81.parse_leafwatch(lines), 'ours')[0]
        self.assertEqual(w['prov_ptr'], '0x10a82f6a0')
        self.assertEqual(w['pf8'], ['0x22', '0x32'])
        self.assertEqual(w['p7f'], ['0x0a'])
        self.assertEqual(w['st20'], '0x2930f8320')
        self.assertEqual(w['st28'], '0x293114c60')
        self.assertEqual((w['d60'], w['d61'], w['d62']), ('0x00', '0x01', '0x00'))
        # Old logs (run50) have no such fields -> empty lists / None, never fabricated.
        old = radio81.provider_windows(radio81.parse_leafwatch([lw(1000, 'parent')]), 'ours')[0]
        self.assertEqual(old['pf8'], [])
        self.assertIsNone(old['st20'])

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


    def test_run52_voice_ring_rows_and_a2_fields(self):
        lines = [
            '1000\tvoice\tseq=1\tvoice=0x1234\tdec=0x5678\tdec_ok=1\tdec_vt=0x1400065f4730\tsid=0x010d\tflags=0x00200000\tpos=0\ttotal=196341\tcap=16384\tfill=0\tarr=0x9000\tcaller=0x1272d8',
            '1200\tring\tvoice=0x1234\tdec=0x5678\thb_state=4\tsid=0x010d\tdec=0x5678\tdec_ok=1\tcap=16384\tfill=4096\twrite=4096\tfree=12288\tsections=1\tpos=1000\ttotal=196341\tvflags=0x00200000\tsong=0x12345678\thb=0x3000\tdsmp=18848640\tarr=0x3100',
            '1420\tring\tvoice=0x1234\tdec=0x5678\thb_state=4\tsid=0x010d\tdec=0x5678\tdec_ok=1\tcap=16384\tfill=0\twrite=4096\tfree=16384\tsections=1\tpos=1000\ttotal=196341\tvflags=0x00200000\tsong=0x12345678\thb=0x3000\tdsmp=18848640\tarr=0x3100',
            '1500 s4_gate ours state=4->4 handle=0x010d f94=2 gate_limit=0 gate_v=0x0 gate_w=0x0 gate_b=0x0 gate_r1=1 gate_r2=1 gate_ep=0 g1=1 g2=0x0 prov_ptr=0x10',
            lw(1500, 'parent', q1c0='0x10000000000137e', d9c='-1', d318='0x1', d330='0x0', d94='2'),
        ]
        v = radio81.parse_voice(lines)
        self.assertEqual(len(v), 1)
        self.assertEqual(v[0]['sid'], '0x010d')
        self.assertEqual(v[0]['total'], '196341')
        r = radio81.parse_ring(lines)
        self.assertEqual(len(r), 2)
        s = radio81.ring_summary(r)
        self.assertEqual(len(s), 1)
        self.assertEqual(s[0]['fill_min'], 0)
        self.assertEqual(s[0]['fill_max'], 4096)
        self.assertEqual(s[0]['free_min'], 12288)
        self.assertTrue(s[0]['pos_stuck'])
        self.assertFalse(s[0]['fill_zero'])
        self.assertEqual(s[0]['song'], '0x12345678')
        g = radio81.parse_s4_gate(lines)
        self.assertEqual(g[0]['gate_r1'], '1')
        self.assertEqual(g[0]['gate_r2'], '1')
        self.assertEqual(g[0]['gate_ep'], '0')
        rows = radio81.parse_leafwatch([lines[4]])
        self.assertEqual(rows[0]['d9c'], '-1')
        self.assertIn('w+0xc0', radio81.WAVE_FIELDS)
        self.assertIn('c0+4', radio81.WAVE_FIELDS)

    def test_run52_schema_and_wave_fields(self):
        res = radio81.analyze([])
        self.assertEqual(res['voice'], [])
        self.assertEqual(res['ring'], [])
        self.assertEqual(res['ring_rows'], 0)
        self.assertEqual(res['cache'], {'rows': 0, 'ours': 0, 'own_min': (None, None),
                                       'loaded_min': (None, None), 'evicted_max': (None, None),
                                       'free_min': (None, None), 'last': None})
        self.assertEqual(res['decseek'], [])
        self.assertEqual(res['handle'], {'rows': 0, 'v_values': [], 'r2_values': [],
                                         'gate_ok_values': [], 'ep_max': None,
                                         'vw_total_max': None, 'vw_hits_max': None,
                                         'vw_last': None, 'last': None})
        self.assertEqual(res['v_writer'], {'rows': 0, 'by_h': {}, 'rows_r1_before_1': 0,
                                           'rows_with_param4': 0, 'first': None, 'last': None})

    def test_run53_cache_decseek_handle(self):
        lines = (
            "1000\tcache\twave=0x10bc042b8\tsong=4990\tcache=0x10a00000\tcount=64\tread=64\tfree=3\towns=2\tloaded=1\tevicted=1\tblkq=0/0\tloadq=0/0\tours=0:4:1:0x1000;1:5:0:0x0\n"
            "1000\tdecseek\tdec=0x109d219b0\tsid=0x01bc\tsong=4990\tact=0\tblk_st=0\tblk_cnt=2\tblk_lim=9\tseek0=2284800\tgate=0\tgate_b8=0\tgate_c0=0\tvta8=0x4e64710\tvta8_ok=1\td10=0\td18=0\td4=2048\tdc=18848696\tf9=0x01\n"
            "1000\thandle\tours\tdeck=0x293115090\tstate=4\th=0x00d8\tmgr=0x7ffd7e7d56e8\tlimit=269\tv=0x7fffffff\tw=0x0001\tb=0x00\tr1=1\tr2=-1\tep=65535\tfree_head=0\td94=2\td9c=-1\td340=0x10a5907e0\td348=0x0\tp62a=0x0/0x0\tst61c=7\n"
        ).splitlines()
        c = radio81.cache_summary(radio81.parse_tagged_rows(lines, 'cache'))
        self.assertEqual(c['ours'], 1)
        self.assertEqual(c['free_min'], (3, 3))
        self.assertEqual(c['evicted_max'], (1, 1))
        self.assertIn('ours', c['last'])
        ds = radio81.decseek_summary(radio81.parse_tagged_rows(lines, 'decseek'))
        self.assertEqual(len(ds), 1)
        self.assertEqual(ds[0]['gate_b8'], '0')
        self.assertEqual(ds[0]['vta8_ok'], '1')
        self.assertEqual(ds[0]['blk_cnt'], ('2', '2'))
        h = radio81.handle_summary(radio81.parse_tagged_rows(lines, 'handle'))
        self.assertEqual(h['rows'], 1)
        self.assertEqual(h['v_values'], ['0x7fffffff'])
        self.assertEqual(h['r2_values'], ['-1'])
        self.assertEqual(h['ep_max'], 65535)
        res = radio81.analyze(lines)
        self.assertEqual(res['decseek'][0]['song'], '4990')
        self.assertEqual(res['handle']['rows'], 1)
        # v0.39.0 lines (no v0.40.0 fields) still parse; new keys degrade to None/empty.
        self.assertEqual(ds[0]['stop_branches'], {})
        self.assertEqual(ds[0]['ring_free'], (None, None))
        self.assertEqual(h['vw_hits_max'], None)

    def test_run54_decseek_stop_branch_handle_vw_and_v_writer(self):
        lines = (
            "1000\tdecseek\tdec=0x109d58440\tsid=0x01bc\tsong=4990\tact=0\tblk_st=0\tblk_cnt=50\tblk_lim=254\tseek0=372\tgate=4\tgate_b8=1\tgate_c0=0\tvta8=0x4e64710\tvta8_ok=1\td10=16\td18=2048\td4=1920\tdc=48000\tf9=0x01\tring_cap=23040\tring_fill=344\tring_free=22696\tblkq=0/0\tfree_xapu=128\tlen_ok=1\tstop_branch=pass\n"
            "1200\tdecseek\tdec=0x109d58440\tsid=0x01bc\tsong=4990\tact=0\tblk_st=0\tblk_cnt=83\tblk_lim=254\tseek0=713\tgate=4\tgate_b8=1\tgate_c0=0\tvta8=0x4e64710\tvta8_ok=1\td10=16\td18=2048\td4=1920\tdc=48000\tf9=0x01\tring_cap=23040\tring_fill=20568\tring_free=2472\tblkq=0/0\tfree_xapu=127\tlen_ok=0\tstop_branch=vta8_len\n"
            "1400\tdecseek\tdec=0x109d58440\tsid=0x01bc\tsong=4990\tact=0\tblk_st=0\tblk_cnt=83\tblk_lim=254\tseek0=713\tgate=4\tgate_b8=1\tgate_c0=0\tvta8=0x4e64710\tvta8_ok=1\td10=16\td18=2048\td4=1920\tdc=48000\tf9=0x01\tring_cap=23040\tring_fill=344\tring_free=22696\tblkq=0/0\tfree_xapu=128\tlen_ok=0\tstop_branch=vta8_len\n"
            "1400\thandle\tours\tdeck=0x293115090\tstate=4\th=0x0114\tdev=0x7ffd7e7d4060\tmgr=0x7ffd7e7d56c0\tlimit=269\tv=0x00000000\tw=0x0080\tb=0x01\tr1=1\tr2=1\tep=0\tfree_head=0\tgate_ok=1\tg2=0x0100\td94=2\td9c=3\td340=0x10a5907e0\td348=0x0\tp62a=0x0/0x0\tst61c=3\tvw_total=2\tvw_hits=1\tvw_p3=256\tvw_p4=123456\tvw_r1b=1\tvw_r1a=0\tvw_v=0x0001e240\tvw_w=0x0100\tvw_caller=0x4da4380\tvw_age_ms=40\n"
            "1400\tv_writer\tseq=1\th=0x010a\tparam_3=0\tparam_4=0\tr1_before=1\tr1_after=0\tv=0x00000000\tw=0x0000\tcaller=0x7d440\tmgr=0x7ffd7e7d56c0\tt_ms=999900\n"
            "1400\tv_writer\tseq=2\th=0x0114\tparam_3=256\tparam_4=123456\tr1_before=1\tr1_after=0\tv=0x0001e240\tw=0x0100\tcaller=0x4da4380\tmgr=0x7ffd7e7d56c0\tt_ms=999960\n"
        ).splitlines()
        ds = radio81.decseek_summary(radio81.parse_tagged_rows(lines, 'decseek'))
        self.assertEqual(len(ds), 1)
        d = ds[0]
        self.assertEqual(d['stop_branches'], {'pass': 1, 'vta8_len': 2})
        self.assertEqual(d['last_stop_branch'], 'vta8_len')
        self.assertEqual(d['ring_free'], (2472, 22696))
        self.assertEqual(d['free_xapu'], (127, 128))
        self.assertEqual(d['blkq'], '0/0')
        self.assertEqual(d['blk_st_values'], ['0'])
        self.assertEqual(d['len_ok'], '1')
        h = radio81.handle_summary(radio81.parse_tagged_rows(lines, 'handle'))
        self.assertEqual(h['vw_total_max'], 2)
        self.assertEqual(h['vw_hits_max'], 1)
        self.assertEqual(h['gate_ok_values'], ['1'])
        self.assertEqual(h['v_values'], ['0x00000000'])
        self.assertEqual(h['vw_last']['vw_p4'], '123456')
        self.assertEqual(h['vw_last']['vw_caller'], '0x4da4380')
        self.assertEqual(h['vw_last']['vw_age_ms'], '40')
        vw = radio81.vwriter_summary(radio81.parse_tagged_rows(lines, 'v_writer'))
        self.assertEqual(vw['rows'], 2)
        self.assertEqual(vw['by_h'], {'0x0114': 1, '0x010a': 1})
        self.assertEqual(vw['rows_r1_before_1'], 2)
        self.assertEqual(vw['rows_with_param4'], 1)
        self.assertEqual(vw['last']['seq'], '2')
        res = radio81.analyze(lines)
        self.assertEqual(res['v_writer']['rows'], 2)
        self.assertEqual(res['decseek'][0]['stop_branches']['vta8_len'], 2)
        # schema string is bumped for run54 (run54-radio81/6)
        src = Path(radio81.__file__).read_text(encoding='utf-8')
        self.assertIn("'schema': 'run54-radio81/6'", src)


if __name__ == '__main__':
    unittest.main()
