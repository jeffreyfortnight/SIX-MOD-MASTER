#!/usr/bin/env python3
"""Build a new streamed (music) AWC bank from our own Ogg Opus file.

Session 37 run 2 (see ../evidence/substitution-result.json): the earlier 3-tag layout was not played
by the game on Flash FM (idents/banter played after BankSizes was fixed, our music AWC stayed silent).
Stock music banks (72/72 Flash FM tracks and samples from other packs) all have:
  ADAT header (flags 0xFF250001, n=2, header end 0x48),
    u16[2] first tag per stream = (0, 3)            [flag 0x10000]
    u32 extra0, u32[2] per-stream values (0, alt)   [flag 0x200000]
    u32 stream words: 0x60000000 (hash 0, 3 tags), cid | 0x20000000 (hash cid, 1 tag)
    tags at 0x28: 0x48 (music header), 0x55 (data), 0xA3 (block table), 0xBD (markers)
  layout: A3 table at 0x48, 0x48 block, 0xBD marker block, 0x55 data at the next 16-byte boundary.
The 0xBD block holds 16-byte records {u32 joaat(type); u32 value (float or u32); u64 sample position}:
trackid (value = float title id), intro (position 0), outro (~end), beat (value = float flag;
position/48 = RTB ms). Session 38: the beat markers are the full 7-point stock good_4_u cue grid
scaled to the track duration; dj markers are NOT written (our tracks have no DJ banter). The class-19
audio-config objects RTT_/RTB_ mirror trackid/beat markers byte-consistently (author_track_meta.py).

Only the audio of the given Ogg Opus file is used; no game audio is read or copied.
Standard library only. Output is deterministic for the same input file and options.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

MASK29 = 0x1FFFFFFF
PAGE = 0x800
BLOCK = 0x80000
FLAGS = 0xFF250001
PRE_SKIP = 312
CODEC_OPUS = 11
HEADER_END = 0x48

# Marker keys (joaat of the stock names), measured from stock Flash FM music banks.
MK_TRACKID = 0xA6D93246  # joaat("trackid"), value = float title id (matches RTT_ entry key)
MK_INTRO = 0xDA8F5F53    # joaat("intro")
MK_OUTRO = 0x5D40B28D    # joaat("outro")
MK_BEAT = 0xE89AE78C     # joaat("beat"), value = float (matches RTB_ entry second field)
MK_DJ = 0x08DBA0F8       # joaat("dj"), value = RTDJ key hash; section table ignores it (RE 0x1871d4c)
MK_SECTION_A = 0x3A423FE8  # section kind 3 (RE 0x1871dc0)
MK_SECTION_B = 0x74E06FAC  # section kind 2 (RE 0x1871d76)
DJ_KEYS = (0x449687BA, 0x2CC6E05E, 0x7DCE9FA0, 0x71D8DCAD)
MARKER_NAMES = {
    "trackid": MK_TRACKID, "intro": MK_INTRO, "outro": MK_OUTRO, "beat": MK_BEAT, "dj": MK_DJ,
    "section_a": MK_SECTION_A, "section_b": MK_SECTION_B,
}
DEFAULT_TITLE_ID = 0x3EB  # unused in-range placeholder (stock ids are 0x3E9..0x3AFE)
# Session 38: stock good_4_u cue grid (7 beat markers across the whole 169591 ms track), measured from
# its class-19 RTB_124EE6F9 / AWC 0xBD markers. Scaled to our track duration; flags unchanged.
STOCK_GOOD_4_U_MS = 169591
CUE_STOCK_MS = (1704, 24425, 53340, 76062, 116531, 128110, 168953)
CUE_FLAGS = (0x20, 0x50, 0x20, 0x70, 0x10, 0x71, 0x2)
OUTRO_LEAD_MS = 1000  # outro marker this far before the end (stock good_4_u: outro 1360 ms before the end)
# Session 90: section markers from stock 2_phones.awc (213992 ms). Scaled positions reproduce the
# contiguous section table {kind4 intro, kind3/kind2 alternating, kind5 outro, kind6 sentinel}
# that the engine builds at RVA 0x18718e0 into deck+0xB0. 0x08dba0f8 is parsed but ignored;
# it is kept to mirror the stock marker set. Values are copied byte-for-byte from the stock bank.
STOCK_2PHONES_MS = 213992
SECTION_STOCK = (
    (MK_SECTION_A, 0x00000000, 1519.9),
    (MK_DJ,        0x449687BA, 4121.3),
    (MK_DJ,        0x2CC6E05E, 16766.1),
    (MK_SECTION_B, 0x00000000, 32995.6),
    (MK_SECTION_A, 0x00000000, 64471.9),
    (MK_SECTION_B, 0x00000000, 95946.5),
    (MK_SECTION_A, 0x00000000, 127424.2),
    (MK_SECTION_B, 0x00000000, 158898.2),
    (MK_SECTION_A, 0x00000000, 190370.8),
    (MK_DJ,        0x7DCE9FA0, 197747.2),
    (MK_DJ,        0x71D8DCAD, 211519.1),
)


def joaat(text: str) -> int:
    h = 0
    for b in text.encode("utf-8"):
        h = (h + (b | 0x20 if 65 <= b <= 90 else b)) & 0xFFFFFFFF
        h = (h + ((h << 10) & 0xFFFFFFFF)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + ((h << 3) & 0xFFFFFFFF)) & 0xFFFFFFFF
    h ^= h >> 11
    return (h + ((h << 15) & 0xFFFFFFFF)) & 0xFFFFFFFF


def stream_id(name: str) -> int:
    return joaat(name) & MASK29


def f32_bits(value: float) -> int:
    return struct.unpack("<I", struct.pack("<f", float(value)))[0]


def parse_ogg(raw: bytes) -> tuple[int, int, list[bytes], int]:
    """Return (channels, pre_skip, audio packets, last granule) of one Ogg Opus stream."""
    if raw[:4] != b"OggS":
        raise ValueError("not an Ogg file")
    packets: list[bytes] = []
    cur = bytearray()
    end_granule = 0
    serial = None
    pos = 0
    n = len(raw)
    while pos + 27 <= n:
        if raw[pos:pos + 4] != b"OggS":
            raise ValueError(f"lost Ogg sync at 0x{pos:x}")
        ver = raw[pos + 4]
        if ver != 0:
            raise ValueError("unsupported Ogg version")
        granule = struct.unpack_from("<q", raw, pos + 6)[0]
        page_serial = struct.unpack_from("<I", raw, pos + 14)[0]
        nseg = raw[pos + 26]
        segs = raw[pos + 27:pos + 27 + nseg]
        body = pos + 27 + nseg
        if serial is None:
            serial = page_serial
        elif page_serial != serial:
            raise ValueError("chained or multiplexed Ogg streams are not supported")
        if granule >= 0:
            end_granule = granule
        at = body
        for seg in segs:
            cur.extend(raw[at:at + seg])
            at += seg
            if seg < 255:
                packets.append(bytes(cur))
                cur = bytearray()
        pos = at
    if cur:
        raise ValueError("truncated Ogg packet")
    if len(packets) < 3 or not packets[0].startswith(b"OpusHead") or not packets[1].startswith(b"OpusTags"):
        raise ValueError("not an Ogg Opus file (missing OpusHead/OpusTags/audio packets)")
    head = packets[0]
    if len(head) < 19:
        raise ValueError("short OpusHead")
    channels = head[9]
    pre_skip = struct.unpack_from("<H", head, 10)[0]
    return channels, pre_skip, packets[2:], end_granule


def packet_samples(pkt: bytes) -> int:
    """Samples per channel in one Opus packet (RFC 6716 TOC), as the game's readers count them."""
    if not pkt:
        return 0
    toc = pkt[0]
    cfg = toc >> 3
    c = toc & 3
    if cfg < 12:
        fs = (480, 960, 1920, 2880)[cfg & 3]
    elif cfg < 16:
        fs = (480, 960)[cfg & 1]
    else:
        fs = (120, 240, 480, 960)[cfg & 3]
    nf = 1 if c == 0 else 2 if c < 3 else (pkt[1] & 0x3F if len(pkt) > 1 else 0)
    return fs * nf


def units(pkt: bytes) -> int:
    """Sample units the music tables count a packet in: samples times the Opus stream's channels."""
    return packet_samples(pkt) * (2 if pkt and (pkt[0] & 4) else 1)


def pages(packets: list[bytes]) -> list[tuple[bytes, int]]:
    """Packets into 2 KiB pages: (page bytes padded to 0x800, units before the page's first packet)."""
    out: list[tuple[bytes, int]] = []
    at = 0
    for p in packets:
        if not p or len(p) + 4 > PAGE:
            raise ValueError(f"Opus packet of {len(p)} bytes does not fit a 2 KiB page")
        if not out or len(out[-1][0]) + 2 + len(p) + 2 > PAGE:
            out.append((bytearray(), at))
        pg = out[-1][0]
        pg.extend(struct.pack("<H", len(p)))
        pg.extend(p)
        at += units(p)
    return [(bytes(pg).ljust(PAGE, b"\0"), first) for pg, first in out]


def music_data(packets: list[bytes], block: int = BLOCK) -> tuple[bytes, list[int]]:
    """Blocks of `block` bytes for one channel and the tag 0xA3 table (first unit per block)."""
    if not packets:
        raise ValueError("no audio packets")
    data = bytearray()
    a3: list[int] = []
    pos = 0
    at = 0
    total = len(packets)

    def layout(start: int, k: int) -> list[tuple[bytes, int]]:
        return pages(packets[start:min(start + k, total)])

    def size(l: list[tuple[bytes, int]]) -> int:
        n = len(l)
        return ((24 + 4 * n + PAGE - 1) // PAGE) * PAGE + n * PAGE

    while pos < total:
        most = total - pos
        if size(layout(pos, 1)) >= block:
            raise ValueError(f"one packet does not fit a {block}-byte block")
        lo, hi = 1, most
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if size(layout(pos, mid)) < block:
                lo = mid
            else:
                hi = mid - 1
        l = layout(pos, lo)
        n = min(pos + lo, total) - pos
        u = sum(units(p) for p in packets[pos:pos + n])
        if pos + n == total:
            u -= units(packets[pos + n - 1])
        blk = bytearray(struct.pack("<6I", 0xFFFFFFFF, len(l), 0, u & 0xFFFFFFFF, 0, 0))
        for _, first in l:
            blk.extend(struct.pack("<I", at + first))
        blk.extend(b"\0" * (((len(blk) + PAGE - 1) // PAGE) * PAGE - len(blk)))
        for pg, _ in l:
            blk.extend(pg)
        a3.append(at)
        at += sum(units(p) for p in packets[pos:pos + n])
        pos += n
        if pos < total:
            blk.extend(b"\0" * (block - len(blk)))
        data.extend(blk)
    return bytes(data), a3


def cue_grid(dur_ms: float) -> list[tuple[int, int]]:
    """Full stock-pattern beat cue grid scaled to dur_ms: [(ms, flag)] (7 points, last ~ duration)."""
    if dur_ms <= 0:
        raise ValueError("zero duration")
    return [(int(round(dur_ms * stock_ms / STOCK_GOOD_4_U_MS)), flag) for stock_ms, flag in zip(CUE_STOCK_MS, CUE_FLAGS)]


def section_markers(dur_ms: float) -> list[tuple[int, int, int]]:
    """Session 90: stock 2_phones section markers scaled to dur_ms (positions in samples)."""
    return [(key, value, int(round(dur_ms * stock_ms / STOCK_2PHONES_MS * 48)))
            for key, value, stock_ms in SECTION_STOCK]


def default_markers(samples: int, title_id: int = DEFAULT_TITLE_ID) -> list[tuple[int, int, int]]:
    """Stock-shaped marker list: (key, value, sample position). Full cue grid + section markers."""
    dur_ms = samples * 1000.0 / 48000.0

    def ms_to_pos(v: float) -> int:
        return int(round(v * 48))

    marks = [
        (MK_TRACKID, f32_bits(title_id), 0),
        (MK_INTRO, f32_bits(0.0), 0),
    ]
    for cue_ms, flag in cue_grid(dur_ms):
        marks.append((MK_BEAT, f32_bits(float(flag)), ms_to_pos(cue_ms)))
    marks += section_markers(dur_ms)
    marks.append((MK_OUTRO, f32_bits(0.0), ms_to_pos(dur_ms - OUTRO_LEAD_MS)))
    return validate_markers(marks, samples)


def validate_markers(marks: list[tuple[int, int, int]], samples: int) -> list[tuple[int, int, int]]:
    if not marks:
        raise ValueError("marker list is empty")
    out = sorted(marks, key=lambda m: m[2])
    prev = -1
    for key, value, pos in out:
        if not (0 <= key <= 0xFFFFFFFF and 0 <= value <= 0xFFFFFFFF):
            raise ValueError("marker key/value out of u32 range")
        if not (0 <= pos < samples):
            raise ValueError(f"marker position {pos} outside the stream ({samples} samples)")
        if pos < prev:
            raise ValueError("marker positions must be non-decreasing")
        prev = pos
    if not any(k == MK_TRACKID for k, _, _ in out):
        raise ValueError("marker list must contain trackid")
    return out


def parse_marker_spec(path: Path, samples: int) -> list[tuple[int, int, int]]:
    """JSON: [{"key": "trackid"|"intro"|"outro"|"beat"|"dj"|"0x..", "value": number, "pos_ms": number}]."""
    rows = json.loads(path.read_text(encoding="utf-8"))
    out: list[tuple[int, int, int]] = []
    for row in rows:
        k = row["key"]
        key = MARKER_NAMES[k] if isinstance(k, str) and k in MARKER_NAMES else int(k, 0) if isinstance(k, str) else int(k)
        v = row["value"]
        value = f32_bits(v) if isinstance(v, float) else int(v) & 0xFFFFFFFF
        pos = int(round(float(row["pos_ms"]) * 48))
        out.append((key, value, pos))
    return validate_markers(out, samples)


def markers_block(marks: list[tuple[int, int, int]]) -> bytes:
    out = bytearray()
    for key, value, pos in marks:
        out.extend(struct.pack("<IIQ", key, value, pos))
    return bytes(out)


def build_awc(opus_path: Path, stream_name: str, extra0: int = 0, unk8: int = 0, alt: int = 0,
              markers: list[tuple[int, int, int]] | None = None,
              title_id: int = DEFAULT_TITLE_ID) -> tuple[bytes, dict]:
    raw = opus_path.read_bytes()
    channels, pre_skip, packets, granule = parse_ogg(raw)
    if channels != 2:
        raise ValueError(f"{opus_path}: {channels} channel(s), stereo required for a radio song")
    if pre_skip != PRE_SKIP:
        raise ValueError(f"{opus_path}: pre-skip {pre_skip}, AWC streams are read with {PRE_SKIP}")
    samples = granule - pre_skip
    if samples <= 0:
        raise ValueError(f"{opus_path}: zero samples")
    cid = stream_id(stream_name)
    data, a3 = music_data(packets)
    total_units = sum(units(p) for p in packets)
    # The Ogg end-granule (granule = samples + pre_skip) trims the encoder's trailing padding
    # of the last frame, so packets may hold more units than the granule names, never fewer
    # beyond one last frame.  Compare against granule*2 (not samples*2, which omits pre_skip
    # and falsely rejects streams where pre_skip + end_pad > one 20 ms frame).
    tail_units = units(packets[-1])
    if not (0 <= total_units - granule * 2 <= tail_units):
        raise ValueError(
            f"{opus_path}: packet units {total_units} do not cover Ogg granule units {granule * 2} "
            f"(trailing padding {total_units - granule * 2} vs last packet {tail_units})"
        )
    if total_units > 0xFFFFFFFF:
        raise ValueError("stream too long")
    nblocks = len(a3)
    if nblocks > 0xFFFFFFFF:
        raise ValueError("too many blocks")
    marks = validate_markers(markers, samples) if markers is not None else default_markers(samples, title_id)
    bd = markers_block(marks)
    # header: "ADAT" + flags + n=2 + header end 0x48 + u16[2] + u32[3] + u32[2] + 4 tags (0x28..0x48)
    head = bytearray(b"ADAT")
    head.extend(struct.pack("<III", FLAGS, 2, HEADER_END))
    head.extend(struct.pack("<2H", 0, 3))                 # first tag per stream: stream0 -> 0, stream1 -> 3
    head.extend(struct.pack("<3I", extra0, 0, alt))       # flag 0x200000 block: one u32, then per-stream u32
    head.extend(struct.pack("<2I", 0x60000000, cid | 0x20000000))  # stream0: hash 0, 3 tags; stream1: cid, 1 tag
    t48_at = len(head)                                    # 0x28
    head.extend(b"\0" * 8)
    head.extend(b"\0" * 8)
    head.extend(b"\0" * 8)
    head.extend(b"\0" * 8)
    assert len(head) == HEADER_END
    # layout: A3 table right after the header, 0x48 block, 0xBD markers, 0x55 data at the next 16-byte boundary
    a3_off = len(head)
    a3_bytes = b"".join(struct.pack("<I", v) for v in a3)
    head.extend(a3_bytes)
    m48_off = len(head)
    m48 = struct.pack("<3I", nblocks, BLOCK, 1)
    m48 += struct.pack("<IIHHBBH", cid, samples * 2, unk8 & 0xFFFF, 48000, CODEC_OPUS, 2, 0xFFFF)
    head.extend(m48)
    bd_off = len(head)
    head.extend(bd)
    pad = (-len(head)) % 16
    head.extend(b"\0" * pad)
    d55_off = len(head)

    def tag(ty: int, size: int, off: int) -> bytes:
        return struct.pack("<Q", (ty << 56) | ((size & 0x0FFFFFFF) << 28) | (off & 0x0FFFFFFF))

    head[t48_at:t48_at + 8] = tag(0x48, len(m48), m48_off)
    head[t48_at + 8:t48_at + 16] = tag(0x55, len(data), d55_off)
    head[t48_at + 16:t48_at + 24] = tag(0xA3, len(a3_bytes), a3_off)
    head[t48_at + 24:t48_at + 32] = tag(0xBD, len(bd), bd_off)
    out = bytes(head) + data
    info = {
        "stream_name": stream_name,
        "stream_id": f"0x{cid:08x}",
        "stream1_word": f"0x{cid | 0x20000000:08x}",
        "samples": samples,
        "duration_ms": round(samples * 1000 / 48000),
        "packets": len(packets),
        "blocks": nblocks,
        "markers": len(marks),
        "title_id": f"0x{title_id:x}",
        "data_bytes": len(data),
        "file_bytes": len(out),
        "header_bytes": d55_off,
        "extra0": f"0x{extra0:08x}",
        "alt": f"0x{alt:08x}",
        "unk8": unk8 & 0xFFFF,
    }
    return out, info


def parse_back(raw: bytes) -> dict:
    """Minimal independent header check of a bank written by build_awc."""
    if raw[:4] != b"ADAT":
        raise ValueError("not ADAT")
    flags, n, end = struct.unpack_from("<III", raw, 4)
    if flags != FLAGS or n != 2:
        raise ValueError("unexpected flags/stream count")
    first = struct.unpack_from("<2H", raw, 0x10)
    extra = struct.unpack_from("<3I", raw, 0x14)
    w0, w1 = struct.unpack_from("<2I", raw, 0x20)
    tags = []
    for i in range(4):
        v = struct.unpack_from("<Q", raw, 0x28 + 8 * i)[0]
        tags.append((v >> 56, (v >> 28) & 0x0FFFFFFF, v & 0x0FFFFFFF))
    if first != (0, 3) or w0 != 0x60000000 or (w1 >> 29) != 1:
        raise ValueError("unexpected stream table")
    if end != HEADER_END:
        raise ValueError("unexpected header end")
    if [t[0] for t in tags] != [0x48, 0x55, 0xA3, 0xBD]:
        raise ValueError("unexpected tag list")
    ty = {t[0]: (t[1], t[2]) for t in tags}
    blocks, block, ch = struct.unpack_from("<III", raw, ty[0x48][1])
    cid, ns, unk, rate, codec, cch, tail = struct.unpack_from("<IIHHBBH", raw, ty[0x48][1] + 12)
    a3 = [struct.unpack_from("<I", raw, ty[0xA3][1] + 4 * i)[0] for i in range(ty[0xA3][0] // 4)]
    marks = []
    for i in range(ty[0xBD][0] // 16):
        key, value, pos = struct.unpack_from("<IIQ", raw, ty[0xBD][1] + 16 * i)
        marks.append((key, value, pos))
    return {
        "cid": cid, "ns": ns, "unk": unk, "rate": rate, "codec": codec, "channels": cch,
        "blocks": blocks, "block_size": block, "table_channels": ch, "a3": a3,
        "data_size": ty[0x55][0], "data_off": ty[0x55][1], "markers": marks,
        "extra": extra, "stream_word1": w1, "header_end": end,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--opus", required=True, type=Path, help="input Ogg Opus file (48 kHz stereo, libopus 20 ms frames)")
    ap.add_argument("--stream", required=True, help="wave stream name; id = joaat(name) & 0x1FFFFFFF")
    ap.add_argument("--out", required=True, type=Path, help="output .awc path")
    ap.add_argument("--title-id", type=lambda s: int(s, 0), default=DEFAULT_TITLE_ID,
                    help="trackid marker value / RTT key (default 0x3EB placeholder)")
    ap.add_argument("--markers", type=Path, help="JSON marker list instead of the default placeholder timings")
    ap.add_argument("--extra0", type=lambda s: int(s, 0), default=0, help="first u32 of the flag 0x200000 block (default 0)")
    ap.add_argument("--alt", type=lambda s: int(s, 0), default=0, help="stream1 value of the flag 0x200000 block (default 0)")
    ap.add_argument("--unk8", type=lambda s: int(s, 0), default=0, help="u16 at +8 of the channel record (default 0)")
    args = ap.parse_args()
    raw_probe = args.opus.read_bytes()
    _, pre_skip, _, granule = parse_ogg(raw_probe)
    samples = granule - pre_skip
    marks = parse_marker_spec(args.markers, samples) if args.markers else None
    raw, info = build_awc(args.opus, args.stream, args.extra0, args.unk8, args.alt, marks, args.title_id)
    back = parse_back(raw)
    if back["cid"] != stream_id(args.stream):
        raise SystemExit("internal error: stream id mismatch")
    if back["stream_word1"] != (stream_id(args.stream) | 0x20000000):
        raise SystemExit("internal error: stream word mismatch")
    if back["codec"] != CODEC_OPUS or back["channels"] != 2 or back["rate"] != 48000:
        raise SystemExit("internal error: channel record mismatch")
    if back["blocks"] != info["blocks"] or back["ns"] != info["samples"] * 2:
        raise SystemExit("internal error: block/units mismatch")
    if len(back["markers"]) != info["markers"]:
        raise SystemExit("internal error: marker count mismatch")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(raw)
    print(json.dumps({"out": str(args.out), **info}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
