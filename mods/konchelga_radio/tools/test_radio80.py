import struct
import unittest
import radio80 as r


def line(name, at, words, ctx_at=None):
    ctx_at = at - 32 if ctx_at is None else ctx_at
    hx = b''.join(struct.pack('<I', w) for w in words).hex()
    return (f'PERIODIC t=4s tick=2 scan_hit: {name} at={at:#x} region=0x100200000+0x49400000 '
            f'protect=0x4 ctx[{ctx_at:#x}]=[{hx}]')


def row(words, group, kind, key, size):
    words.extend([group, kind, key, size, size, 0x800])


class ScanParse(unittest.TestCase):
    def test_parse_summary_skip_hit_tail(self):
        lines = [
            'PERIODIC t=4s tick=2 scan: start',
            'PERIODIC t=4s tick=2 scan: scanned_bytes=12786253824 regions=5845 skipped_committed_bytes=5659570176 '
            'skipped_committed_regions=6 hits_sig=1 hits_new=2 hits_good4u=7 hits_2phones=7',
            'PERIODIC t=4s tick=2 scan_skip: base=0x180000000 size=0x1000 state=0x1000 protect=0x2 type=0x1000000',
            line('key_new', 0x1000, [0] * 8 + [r.NEW_KEY] + [0] * 15),
            'PERIODIC t=4s tick=2 scan_sig_tail: at=0x2000 ctx[0x1ff0]=[' + '00' * 64 + ']',
        ]
        s = r.parse_scan(lines)
        self.assertTrue(s['started'])
        self.assertEqual(s['summary']['scanned_bytes'], 12786253824)
        self.assertEqual(s['summary']['hits_new'], 2)
        self.assertEqual(s['skips'][0]['base'], '0x180000000')
        self.assertEqual(len(s['hits']), 1)
        self.assertEqual(s['hits'][0]['at'], 0x1000)
        self.assertEqual(s['sig_tail']['at'], 0x2000)

    def test_decode_tail(self):
        w = [0x336d260a, 0xfcf8b43d, 0x7b64fbb4, 0x0cfdded1, 0, 0, 0x0ae87b00, 0xf0, 0x4e10, 0x04010000,
             0xc3accde0, 0x7ff8] + [0] * 4
        tail = dict(at=0, ctx_at=0, words=w)
        info = r.decode_tail(tail)
        self.assertEqual(info['keys_4986_4989'], [0x336d260a, 0xfcf8b43d, 0x7b64fbb4, 0x0cfdded1])
        self.assertEqual(info['key_4990'], 0)
        self.assertEqual(info['next_alloc_size'], 0xf0)
        self.assertEqual(info['next_alloc_prev'], 0x4e10)
        self.assertEqual(info['type_ptr'], 0x7ff8c3accde0)
        model = list(range(6000))
        model[4986:4990] = [0x336d260a, 0xfcf8b43d, 0x7b64fbb4, 0x0cfdded1]
        info = r.decode_tail(tail, model)
        self.assertTrue(info['matches_model_4986_4989'])
        self.assertEqual(info['model_key_4990'], 4990)


class Classify(unittest.TestCase):
    def test_keys_array(self):
        sig = 0x10ae82d00
        hit = dict(name='key_good4u', at=sig + 0x9de * 4,
                   words=[0] * 7 + [0xaf699d39, 0x819ecf49, 0x7725f126] + [0] * 14)
        kind, info = r.classify(hit, sig)
        self.assertEqual(kind, 'keys_array')
        self.assertEqual(info['index'], 0x9de)

    def test_rows_array(self):
        w = [0x803e392c, 1, 0x226a4ff8, 0x25230, 0x25230, 0x800]
        w += [0x803e392c, 1, r.NEW_KEY, 0x420130, 0x420130, 0x800]
        w += [0x2df83b87, 2, 0x7ca79c8f, 0x2bf120, 0x2bf120, 0x800]
        w += [0x2df83b87, 2, 0x02fb4609, 0xaaaaaaaa, 0x1f8, 0xca654607]
        kind, info = r.classify(dict(name='key_new', at=0x108ecef2c, words=w), None)
        self.assertEqual(kind, 'rows_array')
        self.assertEqual((info['group'], info['kind']), (0x803e392c, 1))
        self.assertEqual(info['prev_key'], 0x226a4ff8)
        self.assertEqual(info['next_key'], 0x7ca79c8f)
        self.assertEqual(info['size'], 0x420130)

    def test_map_bucket(self):
        w = [0] * 4 + [0x753f5378, 0x4d2f1809, 0x80808080, 0x80808080]
        w += [r.NEW_KEY, 0x420130, 0x420130, 0x2df83b87, 0x800, 2]
        w += [0x358cce08, 0x6220, 0x6220, 0xbd0671a3, 0x800, 0]
        kind, info = r.classify(dict(name='key_new', at=0x12bfb4220, words=w), None)
        self.assertEqual(kind, 'map_bucket')
        self.assertEqual((info['header'], info['group'], info['flag']), (0x2df83b87, 0x800, 2))

    def test_pair_map(self):
        w = [0] * 4 + [0x574a4676, 0x1b2d3264, 0x5e09613d, 0x33680831]
        w += [0x819ecf49, 0x9de, 0x7647e2a6, 0xd21, 0x3274a22e, 0x103d, 0xd6fa73ad, 0x73f3]
        w += [0] * 8
        kind, info = r.classify(dict(name='key_good4u', at=0x12ca02ea8, words=w), None)
        self.assertEqual(kind, 'pair_map')
        self.assertEqual(info['id'], 0x9de)
        self.assertTrue(info['next_is_pair'])

    def test_pair_map_chunk_end(self):
        w = [0, 0, 0xef, 0, 0, 0, 0x01011d81, 0x1327, 0x819ecf49, 0x9de, 0x0b21ccf0, 0xf0, 0x100, 0x04010b24]
        w += [0] * 10
        kind, info = r.classify(dict(name='key_good4u', at=0x10b21cce8, words=w), None)
        self.assertEqual(kind, 'pair_map')
        self.assertFalse(info['next_is_pair'])

    def test_stale_ctx(self):
        w = [0] * 8 + [0] + [0x00050005] * 6 + [0] * 9
        kind, info = r.classify(dict(name='key_good4u', at=0x1f996376604, words=w), None)
        self.assertEqual(kind, 'stale_ctx')
        self.assertEqual(info['pattern'], '0x819ecf49')

    def test_raw_leaf(self):
        w = [0x02b42400, 0x000b0800, 0xaaaa0201, 0xa8aaaaaa, 0x0000aaaa, 0x00029676, 0xb730010c, 0x000c0002,
             0x819ecf49, 0x4fa36bb9, 0x23020000, 0x240002b4, 0x080002b4, 0x0201000b, 0xaaaaaaaa, 0xa8aaaaaa]
        kind, info = r.classify(dict(name='key_good4u', at=0x1a20e222cb2, words=w), None)
        self.assertEqual(kind, 'raw_leaf')
        self.assertEqual(info['wave'], '0x4fa36bb9')

    def test_collision(self):
        w = [0x935c1870, 0x3187d854, 0x97947822, 0x2e926020, 0x14f917e3, 0x474e1fad, 0xcfe95ab5, 0xa60afceb,
             0x819ecf49, 0x5c795b15, 0x10d6d510, 0x0d5e2d69, 0x0a02e0fc, 0x8f20a4c1, 0x5d8d1dd2, 0x02ec2207]
        kind, _ = r.classify(dict(name='key_good4u', at=0x1fb18d13675, words=w), None)
        self.assertEqual(kind, 'collision')


class Verdict(unittest.TestCase):
    def _lines(self, with_ours):
        sig = 0x100000
        rows = line('sig_first3', sig, [0, 0, 0, 0, 0x0ae82cf0, 0x4e00, 0, 0,
                                        0xfde2c994, 0x645c193d, 0x0dd9873d] + [0] * 13)
        good = line('key_good4u', sig + 0x9de * 4, [0] * 7 + [0, 0x819ecf49, 0] + [0] * 14)
        lines = [rows, good]
        if with_ours:
            lines.append(line('key_new', sig + 4990 * 4, [0] * 7 + [0, r.NEW_KEY, 0] + [0] * 14))
        else:
            lines.append(line('key_new', 0x300000, [0x803e392c, 1, 0x226a4ff8, 0x25230, 0x25230, 0x800,
                                                     0x803e392c, 1, r.NEW_KEY, 0x420130, 0x420130, 0x800,
                                                     0x2df83b87, 2, 0x7ca79c8f, 0x2bf120, 0x2bf120, 0x800] + [0] * 6))
        summary = ('PERIODIC t=4s tick=2 scan: scanned_bytes=1 regions=1 skipped_committed_bytes=0 '
                   'skipped_committed_regions=0 hits_sig=1 hits_new=1 hits_good4u=1 hits_2phones=0')
        return lines + [summary]

    def test_stock_table_no_ours(self):
        res = r.analyze_launch(self._lines(False))
        self.assertEqual(res['verdict'], 'CONTAINER_TABLE_STOCK_NO_OURS')
        self.assertEqual(res['ours_hits'], ['rows_array'])
        self.assertFalse(res['ours_in_container_table'])
        self.assertEqual(res['structures']['keys_array'][0]['index'], 0x9de)

    def test_ours_in_table(self):
        res = r.analyze_launch(self._lines(True))
        self.assertEqual(res['verdict'], 'CONTAINER_TABLE_HAS_OURS')
        self.assertEqual(res['ours_hits'], ['keys_array'])
        self.assertEqual(res['structures']['keys_array'][1]['index'], 4990)

    def test_no_scan(self):
        res = r.analyze_launch(['=== konchelga probe attach pid=1', 'PERIODIC t=2s tick=1'])
        self.assertEqual(res['verdict'], 'NO_SCAN')

    def test_model_marks_ours_key(self):
        keys = list(range(5000))
        keys[0x9de] = 0x819ecf49
        keys[4990] = r.NEW_KEY
        res = r.analyze_launch(self._lines(True), model_keys=keys)
        ours = [h for h in res['structures']['keys_array'] if h['key'] == r.NEW_KEY][0]
        self.assertEqual(ours['index'], 4990)
        self.assertTrue(ours['matches_model'])

    def test_rows_crosscheck(self):
        rows = [None] * 5957
        for i in range(5957):
            rows[i] = (0x1000 + i, 0, 0, 0x800, 0x2DF83B87, 2)
        rows[5954] = (0x226a4ff8, 0x25230, 0x25230, 0x800, 0x803E392C, 1)
        rows[5955] = (r.NEW_KEY, 0x420130, 0x420130, 0x800, 0x2DF83B87, 2)
        rows[5956] = (0x7ca79c8f, 0x2bf120, 0x2bf120, 0x800, 0x2DF83B87, 2)
        res = r.analyze_launch(self._lines(False), banksizes_rows=rows)
        cc = res['rows_crosscheck'][0]
        self.assertEqual(cc['file_row'], 5955)
        self.assertTrue(cc['neighbours_match'])
        self.assertFalse(cc['file_matches_runtime'])
        self.assertEqual(cc['runtime'], ['0x803e392c', 1])


if __name__ == '__main__':
    unittest.main()
