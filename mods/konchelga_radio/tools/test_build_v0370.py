import hashlib
import json
import struct
import unittest
from pathlib import Path

import build_v0370 as b
import codec_recovered as codec
import native_author as na

REPO = Path(__file__).resolve().parents[3]


class Layout(unittest.TestCase):
    def test_new_name_hash_and_length(self):
        self.assertEqual(len(b.NEW_NAME.encode("ascii")), 45)
        self.assertEqual(na.joaat(b.NEW_NAME.replace("\\", "/")), b.NEW_NAME_HASH)

    def test_constants_are_word_aligned(self):
        self.assertEqual(b.PAYLOAD_OLD % 4, 0)
        self.assertEqual(b.PAYLOAD_NEW % 4, 0)
        self.assertEqual(b.PAYLOAD_NEW - b.PAYLOAD_OLD, 52)
        self.assertEqual(b.LEN_NEW - b.LEN_OLD, 52)

    def test_parse_block_tolerates_trailing_padding(self):
        strings = b"abc\x00de\x00\x00\x00"
        dump = struct.pack("<3I", 0, 4, 7) + strings
        offs, s, names = b.parse_block(dump, 3)
        self.assertEqual(offs, [0, 4, 7])
        self.assertEqual(s, strings)
        self.assertEqual(names, [b"abc\x00", b"de\x00", b"\x00\x00"])

    def test_parse_arrays(self):
        tail = struct.pack("<II", 0, 2) + struct.pack("<II", 11, 22)
        self.assertEqual(b.parse_arrays(tail, 0), {4: [11, 22]})


class RealArtifacts(unittest.TestCase):
    def setUp(self):
        self.sounds = REPO / "work/session76/staging-v0.35.0/audio.rpf/core.metadata.rpf/eea904bacae41bbe"
        self.decoded = REPO / "work/session84/table1.decoded.bin"
        self.built = REPO / "work/session87/staging-v0.37.0/audio.rpf/core.metadata.rpf/eea904bacae41bbe"
        if not (self.sounds.is_file() and self.decoded.is_file()):
            self.skipTest("v0.35.0 sounds / decoded table1 not available")

    def test_known_pair_round_trip_with_recovered_key(self):
        raw = self.sounds.read_bytes()
        dec = self.decoded.read_bytes()
        o = 9588019
        ln = struct.unpack_from("<I", raw, o)[0]
        enc = raw[o + 8:o + 8 + (ln - 4)]
        out = codec.words_to_bytes(codec.decode_words(codec.bytes_to_words(enc), b.KEY_WORDS))
        self.assertEqual(hashlib.sha256(out).hexdigest(), b.DECODED_SHA)
        back = codec.words_to_bytes(codec.encode_words(codec.bytes_to_words(dec), b.KEY_WORDS))
        self.assertEqual(back, enc)

    def test_built_v0370_header_and_names(self):
        if not self.built.is_file():
            self.skipTest("v0.37.0 staging not built")
        raw = self.built.read_bytes()
        m = na.Meta(raw, "v0.37.0")
        self.assertEqual(struct.unpack_from("<II", m.tables[1], 0), (b.LEN_NEW, b.COUNT_NEW))
        self.assertEqual(m.index_at, 9838771 + 52)
        dec = codec.words_to_bytes(codec.decode_words(codec.bytes_to_words(m.tables[1][8:]), b.KEY_WORDS))
        _, _, names = b.parse_block(dec, b.COUNT_NEW)
        self.assertEqual(len(names), 4991)
        self.assertEqual(na.joaat(names[4990][:45].decode("ascii").replace("\\", "/")), b.NEW_NAME_HASH)
        report = REPO / "mods/konchelga_radio/evidence/build-v0370.json"
        if report.is_file():
            info = json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual(info["count_after"], 4991)
            self.assertTrue(info["roundtrip_decode"] and info["roundtrip_encode"])


if __name__ == "__main__":
    unittest.main()
