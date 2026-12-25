#!/usr/bin/env python3
"""KONCHELGA FM native audio-config object authoring and read-back.

Standard library only. No game data is embedded. The build command never writes to an
input file and refuses missing/ambiguous AWC streams, hash collisions, unknown schemas,
or a missing music-category anchor.

This is an object-graph writer, not an RPF9 writer and not evidence that the game mounts
a new pack. See ../AUTHORING.md for the evidence boundary and gated runtime tests.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys
import zlib
from dataclasses import dataclass
from typing import Any

MAGIC = 0x045A88EA
SCHEMA_MUSIC = 86
SCHEMA_SOUNDS = 166
MASK_29 = 0x1FFFFFFF
# Shared stock infrastructure referenced by class-16 stations. These rows already
# exist in schema-86; the writer must reuse them by hash instead of appending copies.
# Session 32: the station descriptor is cloned from the minimal visible stock station
# 0xACBC6409 (100 bytes). Its +0x14 class-21 is the real stock object 0xEAECC0F3 (36 B,
# five refs), not the 16-byte stub 0x52286504 used by the non-visible 84-byte template.
# Its tail +0x50..+0x5C references shared stock objects; +0x4C is a literal 2 with no
# relocation marker in the stock object; +0x60 is a literal 0.
SHARED_CLASS21 = 0xEAECC0F3
SHARED_CLASS30 = 0x3A273640
SHARED_KIND32 = 0xC76F5BDA
SHARED_DESC_CATEGORY = 0x2BE42A81   # class 28 radio_track_category_music anchor (+0x50)
SHARED_DESC_CLASS23_A = 0xE5297253  # class 23 (+0x54)
SHARED_DESC_CLASS28_B = 0x949F37D0  # class 28 (+0x58)
SHARED_DESC_CLASS23_B = 0x2C638F55  # class 23 (+0x5C)
SHARED_DESC_REFS = (
    (0x14, SHARED_CLASS21, 4, 21),
    (0x18, SHARED_CLASS30, 4, 30),
    (0x30, SHARED_KIND32, 32, None),
    (0x50, SHARED_DESC_CATEGORY, 4, 28),
    (0x54, SHARED_DESC_CLASS23_A, 4, 23),
    (0x58, SHARED_DESC_CLASS28_B, 4, 28),
    (0x5C, SHARED_DESC_CLASS23_B, 4, 23),
)
# Session 43: class-14 station list (RE 0x1dff140 -> 0x242ea80). Runtime station
# wrappers are populated only from these lists; a class-16 object appended without a
# class-14 entry is visible in the wheel but never receives its tracklists.
CLASS14_HASH = 0x14DA885C
CLASS14_SIZE_BASE = 572
CLASS14_COUNT_BASE = 141
CLASS14_NEW_FIELD = 0x23C  # +0x08 + 141*4
# Stock radio music (measured on Flash FM in schema-166): 25-byte class-8 header form,
# duration u32 at +0x0F, marker 0C 01 at +0x13, sound-reference index at +0x15.
SOUND_CLASS8_HEADER = bytes.fromhex("080b000102aaaaaaaaaaa8aaaa0000")
SOUND_REF_TYPES = {1, 2, 4, 32, 64, 66, 256}
# Stock schema-166 radio sound definitions. Measured on 2289 class-8 radio chains: every
# 21-byte class-12 leaf resolves its two sound-reference rows to these same two class-17
# objects. The bank/wave name hashes stay in class-12 +0x02/+0x06; the definition hashes
# are constants and are NOT joaat of our bank or stream names. See
# ../evidence/class17-wave-def-reverse.json. Never invent per-name definitions.
SHARED_RADIO_CONTAINER_DEF = 0xB301223E
SHARED_RADIO_WAVE_DEF = 0x20E07DFF
SHARED_RADIO_DEFS = {
    SHARED_RADIO_CONTAINER_DEF: bytes.fromhex("111100400100000000000000000000000000"),
    SHARED_RADIO_WAVE_DEF: bytes.fromhex("111100400201000000000000000000000000"),
}
EXPECTED_BLOB_SIZE = 54_143_351
EXPECTED_BLOB_SHA256 = "35b55a1d6df41d1c9997145238fb4315b14cb3db80259f358d86d6b053356d87"


class NativeError(RuntimeError):
    pass


def u32(b: bytes | bytearray, o: int) -> int:
    if o < 0 or o + 4 > len(b):
        raise NativeError(f"truncated u32 at 0x{o:x}")
    return struct.unpack_from("<I", b, o)[0]


def p32(v: int) -> bytes:
    return struct.pack("<I", v & 0xFFFFFFFF)


def joaat(text: str) -> int:
    """RAGE JOAAT, case-insensitive over ASCII bytes; return all 32 bits."""
    h = 0
    for c in text.encode("utf-8"):
        c = ord(chr(c).lower()) if c < 128 else c
        h = (h + c) & 0xFFFFFFFF
        h = (h + ((h << 10) & 0xFFFFFFFF)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + ((h << 3) & 0xFFFFFFFF)) & 0xFFFFFFFF
    h ^= h >> 11
    h = (h + ((h << 15) & 0xFFFFFFFF)) & 0xFFFFFFFF
    return h & 0xFFFFFFFF


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise NativeError(f"cannot read JSON {path}: {e}") from e


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


@dataclass(frozen=True)
class Obj:
    hash: int
    off: int
    size: int
    cls: int


@dataclass
class NewObj:
    name: str
    hash: int
    data: bytearray
    relocs: list[int]  # data offsets; schema-86 external relocations only


class Meta:
    """Parsed audMetadata header, data, two pre-index tables and object index."""

    def __init__(self, raw: bytes, name: str = "<bytes>"):
        self.raw = raw
        self.name = name
        if len(raw) < 16:
            raise NativeError(f"{name}: truncated audio metadata")
        self.schema = u32(raw, 0)
        self.data_len = u32(raw, 4)
        if self.data_len < 4 or 8 + self.data_len > len(raw):
            raise NativeError(f"{name}: invalid data length {self.data_len}")
        if u32(raw, 8) != MAGIC:
            raise NativeError(f"{name}: missing audMetadata magic 0x{MAGIC:08x}")
        self.data = raw[8:8 + self.data_len]
        p = 8 + self.data_len
        self.tables: list[bytes] = []
        for table in range(2):
            length = u32(raw, p)
            if length < 4 or p + 4 + length > len(raw):
                raise NativeError(f"{name}: bad pre-index table {table} length {length}")
            self.tables.append(raw[p:p + 4 + length])
            p += 4 + length
        self.index_at = p
        n = u32(raw, p)
        if n > 1_500_000 or p + 4 + n * 8 > len(raw):
            raise NativeError(f"{name}: invalid object count {n}")
        self.index = [(u32(raw, p + 4 + i * 8), u32(raw, p + 8 + i * 8)) for i in range(n)]
        self.index_end = p + 4 + n * 8
        if any(off >= self.data_len for _, off in self.index):
            raise NativeError(f"{name}: object index offset outside data")
        ordered = sorted(self.index, key=lambda x: x[1])
        self.objects: list[Obj] = []
        for i, (h, off) in enumerate(ordered):
            end = ordered[i + 1][1] if i + 1 < len(ordered) else self.data_len
            if end < off:
                raise NativeError(f"{name}: overlapping object index")
            self.objects.append(Obj(h, off, end - off, self.data[off]))
        self.by_hash: dict[int, int] = {}
        for i, obj in enumerate(self.objects):
            if obj.hash in self.by_hash and obj.hash != 0:
                raise NativeError(f"{name}: duplicate object hash 0x{obj.hash:08x}")
            self.by_hash[obj.hash] = i
        self.tail = raw[self.index_end:]
        self.ext: list[tuple[int, int]] = []
        self.ext_rel: list[int] = []
        self.sections: list[bytes] = []
        if self.schema == SCHEMA_MUSIC:
            self._parse_music_tail()

    @classmethod
    def load(cls, path: Path) -> "Meta":
        try:
            return cls(path.read_bytes(), str(path))
        except OSError as e:
            raise NativeError(f"cannot read {path}: {e}") from e

    def _parse_music_tail(self) -> None:
        b = self.raw
        p = self.index_end
        # Sec0/1/2: count followed by u32 entries.
        for section in range(3):
            start = p
            n = u32(b, p)
            p += 4
            if n > 10_000_000 or p + n * 4 > len(b):
                raise NativeError(f"{self.name}: bad schema-86 section {section}")
            p += n * 4
            self.sections.append(b[start:p])
        n = u32(b, p)
        p += 4
        if n > 10_000_000 or p + n * 8 > len(b):
            raise NativeError(f"{self.name}: bad external reference table")
        self.ext = [(u32(b, p + i * 8), u32(b, p + i * 8 + 4)) for i in range(n)]
        p += n * 8
        nr = u32(b, p)
        p += 4
        if nr > 10_000_000 or p + nr * 4 > len(b):
            raise NativeError(f"{self.name}: bad external relocation table")
        self.ext_rel = [u32(b, p + i * 4) for i in range(nr)]
        p += nr * 4
        if p != len(b):
            raise NativeError(f"{self.name}: {len(b) - p} unparsed bytes after schema-86 tail")

    def obj_bytes(self, obj: Obj) -> bytes:
        return self.data[obj.off:obj.off + obj.size]

    def require_category(self, category_hash: int) -> None:
        i = self.by_hash.get(category_hash)
        if i is None:
            raise NativeError(
                f"{self.name}: music category anchor 0x{category_hash:08x} is absent; "
                "refusing to invent class-28 category bytes"
            )
        if self.objects[i].cls != 28:
            raise NativeError(
                f"{self.name}: category anchor 0x{category_hash:08x} is class "
                f"{self.objects[i].cls}, expected class 28"
            )

    def index_sort_key(self):
        """Infer, rather than guess, the byte ordering used by this resource's index."""
        candidates = [
            ("hash-le-numeric", lambda h: h),
            ("hash-be-numeric", lambda h: struct.unpack(">I", struct.pack("<I", h))[0]),
            ("hash-le-bytes", lambda h: struct.pack("<I", h)),
            ("hash-be-bytes", lambda h: struct.pack(">I", h)),
            # Real GTA VI schema-86/166 resources group hashes by their low byte,
            # then sort numerically within that group. This was measured on the
            # named base resources; synthetic fixtures alone did not reveal it.
            ("hash-low8-then-numeric", lambda h: (h & 0xFF, h)),
        ]
        hashes = [h for h, _ in self.index]
        passing = [(name, fn) for name, fn in candidates if hashes == sorted(hashes, key=fn)]
        if not passing:
            raise NativeError(f"{self.name}: object index order is not a recognized hash ordering")
        # Numeric LE and LE bytes are different; retaining an actually observed order matters.
        return passing[0][1]


def _external(obj: bytearray, data_off: int, ext_index: int, relocs: list[int]) -> None:
    obj[data_off:data_off + 4] = p32(ext_index)
    relocs.append(data_off)


def existing_ext_index(base: Meta, target_hash: int, kind: int) -> int:
    """Return the single pre-existing external row for shared stock infrastructure."""
    matches = [i for i, (h, k) in enumerate(base.ext) if h == target_hash and k == kind]
    if len(matches) != 1:
        raise NativeError(
            f"expected exactly one existing external row (0x{target_hash:08x}, kind {kind}) "
            f"in {base.name}, found {len(matches)}; refusing to invent or duplicate it"
        )
    return matches[0]


def sound_ref_table(meta: Meta) -> tuple[int, list[tuple[int, int]]]:
    """Locate the schema-166 (hash, type) table in the tail, exactly by its shape."""
    if meta.schema != SCHEMA_SOUNDS:
        raise NativeError(f"{meta.name}: sound reference table requested for schema {meta.schema}")
    b = meta.tail
    p = 0
    for _ in range(16):
        n = u32(b, p)
        ok = n > 0 and p + 4 + 8 * n <= len(b)
        if ok:
            for k in range(min(n, 16)):
                if u32(b, p + 8 + 8 * k) not in SOUND_REF_TYPES:
                    ok = False
                    break
        if ok:
            end = p + 4 + 8 * n
            if end > len(b):
                raise NativeError(f"{meta.name}: sound reference table extends past tail")
            rows = [(u32(b, p + 4 + 8 * i), u32(b, p + 8 + 8 * i)) for i in range(n)]
            return p, rows
        p += 4 + 4 * n
        if p + 4 > len(b):
            break
    raise NativeError(f"{meta.name}: sound reference table not found")


def build_music_objects(cfg: dict[str, Any], base: Meta, tracks: list[dict[str, Any]]) -> list[NewObj]:
    station = cfg["station"]
    slug = station["slug"]
    station_label = station.get("label", f"radio_{slug}")
    category_name = cfg.get("category", "radio_track_category_music")
    category_hash = joaat(category_name)
    base.require_category(category_hash)
    # RadioStationSettings +0x0C is the native wheel sort position. Zero is not
    # a safe default for an added station (the reference implementation uses
    # 500 before AfroBank FM at 1000). Derive a unique final slot from stock
    # data; never move a stock station.
    occupied: set[int] = set()
    stock_max = 0
    for existing in base.objects:
        if existing.cls != 16 or existing.size < 0x10:
            continue
        existing_flags = u32(base.data, existing.off + 1)
        existing_pos = struct.unpack_from("<i", base.data, existing.off + 0x0C)[0]
        occupied.add(existing_pos)
        visible = (existing_flags & 0x0C) != 0x04 and (existing_flags & 0x30) != 0x10
        if visible and 0 < existing_pos < 100_000:
            stock_max = max(stock_max, existing_pos)
    if stock_max == 0:
        raise NativeError("no positive visible stock WheelPosition found")
    wheel_position = stock_max + int(cfg["station"].get("wheel_step", 1000))
    if wheel_position >= 100_000 or wheel_position in occupied:
        raise NativeError(f"unsafe or occupied new WheelPosition {wheel_position}")

    names: list[tuple[str, int]] = [
        (station_label, joaat(station_label)),
        (f"{slug}_music_tracklist", joaat(f"{slug}_music_tracklist")),
    ]
    for t in tracks:
        names.append((f"{slug}_track_{t['id']}", joaat(f"{slug}_track_{t['id']}")))
        names.append((t["sound_name"], joaat(t["sound_name"])))
        if t.get("title_key"):
            names.append((t["title_key"], joaat(t["title_key"])))
        if t.get("artist_key"):
            names.append((t["artist_key"], joaat(t["artist_key"])))
    # The same artist may be referenced by many tracks; deduplicate identical names before
    # collision checks while still detecting two different names with one hash.
    unique_names: list[tuple[str, int]] = []
    seen_names: set[str] = set()
    for name, h in names:
        if name in seen_names:
            continue
        seen_names.add(name)
        unique_names.append((name, h))
    names = unique_names
    for name, h in names:
        if h in base.by_hash:
            raise NativeError(f"object hash collision: {name} / 0x{h:08x} already exists in {base.name}")
    all_new = [h for _, h in names]
    if len(all_new) != len(set(all_new)):
        raise NativeError("hash collision among newly authored object names")

    # Each reference gets a fresh external-table row. Existing row numbers never move.
    ext_rows: list[tuple[int, int]] = []
    rel_file_offsets: list[int] = []
    objects: list[NewObj] = []
    authored_hashes: dict[int, str] = {}
    data_cursor = base.data_len

    def add(name: str, cls: int, size: int) -> tuple[NewObj, int]:
        nonlocal data_cursor
        h = joaat(name)
        if h in authored_hashes:
            raise NativeError(
                f"duplicate newly authored object hash 0x{h:08x}: {name} conflicts with {authored_hashes[h]}"
            )
        authored_hashes[h] = name
        data = bytearray(size)
        data[0] = cls
        relocs: list[int] = []
        obj = NewObj(name, h, data, relocs)
        objects.append(obj)
        at = data_cursor
        data_cursor += size
        return obj, at

    def ref(obj: NewObj, obj_at: int, field: int, target_hash: int, kind: int = 4) -> None:
        ext_rows.append((target_hash, kind))
        idx = len(base.ext) + len(ext_rows) - 1
        _external(obj.data, field, idx, obj.relocs)
        rel_file_offsets.append(obj_at + field + 8)

    def reuse_shared(obj: NewObj, obj_at: int, field: int, target_hash: int, kind: int) -> None:
        idx = existing_ext_index(base, target_hash, kind)
        _external(obj.data, field, idx, obj.relocs)
        rel_file_offsets.append(obj_at + field + 8)

    # Artist objects are shared by exact artist key, but remain newly authored objects.
    artists: dict[str, int] = {}
    for t in tracks:
        key = t.get("artist_key", "")
        if key and key not in artists:
            obj, _ = add(key, 7, 76)
            obj.data[1:5] = b"\xaa\xaa\xaa\xaa"
            encoded = key.encode("ascii")
            if len(encoded) > 63:
                raise NativeError(f"artist key is longer than 63 ASCII bytes: {key}")
            obj.data[5:5 + len(encoded)] = encoded
            artists[key] = obj.hash

    song_hashes: dict[str, int] = {}
    for t in tracks:
        title = t.get("title_key", "")
        if not title:
            continue
        obj, at = add(title, 12, 108)
        # Stock class-12 objects in the real schema-86 resource carry AA AA AA AA
        # flags at +1..+4 and zero at +0x4C (575/577 stock objects with this size).
        # The only zero-flag / FF-at-0x4C class-12 objects in that resource were
        # the two this tool authored; evidence: ../evidence/station-graph-compare.json.
        obj.data[1:8] = b"\xaa\xaa\xaa\xaa\x00\x00\x00"
        obj.data[8:12] = p32(obj.hash)
        encoded = title.encode("ascii")
        if len(encoded) > 63:
            raise NativeError(f"title key is longer than 63 ASCII bytes: {title}")
        obj.data[12:12 + len(encoded)] = encoded
        obj.data[0x4C:0x60] = bytes(0x60 - 0x4C)
        artist = t.get("artist_key", "")
        if artist:
            obj.data[0x60:0x64] = p32(1)
            ref(obj, at, 0x64, artists[artist])
            obj.data[0x68:0x6C] = p32(0)
        else:
            obj.data[0x60:0x64] = p32(0)
            obj.data[0x64:0x6C] = b"\xff" * 8
        song_hashes[t["id"]] = obj.hash

    track_hashes: list[int] = []
    for t in tracks:
        name = f"{slug}_track_{t['id']}"
        obj, at = add(name, 15, 20)
        # 2704/2706 stock class-15 objects have AA AA AA AA at +1..+4; the two
        # exceptions were this tool's tracks. See ../evidence/station-graph-compare.json.
        obj.data[1:8] = b"\xaa\xaa\xaa\xaa\x00\x00\x00"
        obj.data[8:12] = p32(obj.hash)
        ref(obj, at, 0x0C, joaat(t["sound_name"]), 2)
        if t["id"] in song_hashes:
            ref(obj, at, 0x10, song_hashes[t["id"]])
        else:
            obj.data[0x10:0x14] = p32(0xFFFFFFFF)
        track_hashes.append(obj.hash)

    # Session 41: stock MUSIC tracklists are class-17 direct arrays (LAZY 0xd3413af0: +0x44 =
    # 0xFFFFFFFF, +0x48 = count, +0x4C.. = class-15 track refs; multi 0x20388d12: byte1 = 0x05,
    # count = 4). The class-2 sound-set form (round 13) was a misinterpretation: the engine reads
    # 0 tracks from it. Author the direct form only.
    if cfg.get("playlist_sound_set"):
        raise NativeError("playlist_sound_set is retired (session 41): music tracklists are direct arrays")
    tl_name = f"{slug}_music_tracklist"
    tl, tl_at = add(tl_name, 17, 0x4C + 4 * len(track_hashes))
    # stock direct tracklists: 11 04/05/80 AA AA 00 00 00. Session 46 (run 11): 0x14d8ab0 sets the
    # wrapper item bit iff (byte1 & 3) == 1, and 0x245f090 / 0x93560 SKIP items whose bit is set.
    # Only byte1 0x00/0x04 are enumerated; 0x04 matches LAZY 0xd3413af0 and 17 stock multi-track
    # direct music TLs (12-46 tracks).
    tl.data[1:8] = bytes([0x04, 0x80, 0xAA, 0xAA, 0x00, 0x00, 0x00])
    # 493/494 stock tracklists in the real schema-86 resource carry 0x0A00 here.
    tl.data[0x10:0x14] = p32(0x0A00)
    ref(tl, tl_at, 0x08, category_hash)
    tl.data[0x44:0x48] = p32(0xFFFFFFFF)
    tl.data[0x48:0x4C] = p32(len(track_hashes))
    for i, h in enumerate(track_hashes):
        ref(tl, tl_at, 0x4C + 4 * i, h)

    st, st_at = add(station_label, 16, 0x64)
    # Visible-stock descriptor shape cloned byte-for-byte from the minimal visible stock
    # station 0xACBC6409 (100 bytes). Only the station hash (+0x08), WheelPosition (+0x0C)
    # and primary tracklist (+0x40) are ours; every other field is the stock value.
    st.data[1:8] = bytes([0x00, 0xA0, 0xAA, 0xAA, 0x00, 0x00, 0x00])
    st.data[8:12] = p32(st.hash)
    st.data[0x0C:0x10] = p32(wheel_position)
    struct.pack_into("<f", st.data, 0x10, 0.0)  # stock 0xACBC6409 has float 0.0 here
    # Shared stock infrastructure: reuse existing external rows by hash, add only
    # the relocation offsets for our new object. Never append duplicate rows or
    # author these infrastructure objects again.
    reuse_shared(st, st_at, 0x14, SHARED_CLASS21, 4)
    reuse_shared(st, st_at, 0x18, SHARED_CLASS30, 4)
    for field in (0x1C, 0x20, 0x24, 0x28, 0x2C):
        st.data[field:field + 4] = p32(0xFFFFFFFF)
    reuse_shared(st, st_at, 0x30, SHARED_KIND32, 32)
    st.data[0x34:0x38] = p32(0)
    st.data[0x38:0x3C] = p32(0)
    st.data[0x3C:0x40] = p32(1)
    ref(st, st_at, 0x40, tl.hash)
    st.data[0x44:0x48] = p32(0xFFFFFFFF)
    st.data[0x48:0x4C] = p32(0)
    # +0x4C is the literal value 2 in stock 0xACBC6409 and has NO relocation marker in
    # the stock ext_rel table (verified on the base resource); it is not a pointer.
    st.data[0x4C:0x50] = p32(2)
    reuse_shared(st, st_at, 0x50, SHARED_DESC_CATEGORY, 4)
    reuse_shared(st, st_at, 0x54, SHARED_DESC_CLASS23_A, 4)
    reuse_shared(st, st_at, 0x58, SHARED_DESC_CLASS28_B, 4)
    reuse_shared(st, st_at, 0x5C, SHARED_DESC_CLASS23_B, 4)
    st.data[0x60:0x64] = p32(0)

    # The station itself is a root object: nothing inside the config references it,
    # so ref() above never creates its external row. Every stock class-16 station
    # has a (hash, 4) row in this table; without one the game's station enumerator
    # cannot discover the object even though the object index and wheel UI row exist.
    # Append it after all reference rows so existing external indices stay valid.
    ext_rows.append((st.hash, 4))

    # Attach tail information out-of-band without making it part of object bytes.
    build_music_objects.ext_rows = ext_rows  # type: ignore[attr-defined]
    build_music_objects.ext_rel = rel_file_offsets  # type: ignore[attr-defined]
    return objects


def build_sound_objects(cfg: dict[str, Any], base: Meta, tracks: list[dict[str, Any]]) -> list[NewObj]:
    """Author stock-shaped class-8/class-12 sounds and their sound-reference rows."""
    out: list[NewObj] = []
    ref_at, base_rows = sound_ref_table(base)
    initial_count = len(base_rows)
    by_row = {(h, k): i for i, (h, k) in enumerate(base_rows)}
    added_rows: list[tuple[int, int]] = []

    def sref_row(target_hash: int, kind: int = 2) -> int:
        key = (target_hash, kind)
        if key in by_row:
            return by_row[key]
        idx = initial_count + len(added_rows)
        added_rows.append(key)
        by_row[key] = idx
        return idx

    def definition_row(target_hash: int) -> int:
        """Reuse the stock class-17 definition; fail closed instead of inventing one."""
        idx = by_row.get((target_hash, 2))
        if idx is None:
            raise NativeError(
                f"stock class-17 definition 0x{target_hash:08x} has no type-2 sound-reference "
                f"row in {base.name}; refusing to invent one"
            )
        j = base.by_hash.get(target_hash)
        if j is None:
            raise NativeError(f"stock class-17 definition 0x{target_hash:08x} is absent from {base.name}")
        obj = base.objects[j]
        if obj.cls != 17 or obj.size != 18 or base.obj_bytes(obj) != SHARED_RADIO_DEFS[target_hash]:
            raise NativeError(
                f"stock class-17 definition 0x{target_hash:08x} changed shape; refusing to guess bytes"
            )
        return idx

    for t in tracks:
        stream_name = t["sound_name"]
        leaf_name = f"{stream_name}__wave"
        stream_hash = joaat(stream_name)
        leaf_hash = joaat(leaf_name)
        for h, name in [(stream_hash, stream_name), (leaf_hash, leaf_name)]:
            if h in base.by_hash or any(x.hash == h for x in out):
                raise NativeError(f"sound object hash collision: {name} / 0x{h:08x}")

        # Stock class-8 header form: 08 0B 00 01 02 AA AA AA AA AA A8 AA AA 00 00,
        # duration u32 at +0x0F, 0C 01 at +0x13, sound-reference row index at +0x15.
        # The row names our class-12 leaf; the object index is NOT used here.
        leaf_row = sref_row(leaf_hash, 2)
        # Stock radio resolves these two rows to shared class-17 definitions, not to the
        # bank/wave name hashes stored in the leaf's +0x02/+0x06 fields.
        container_row = definition_row(SHARED_RADIO_CONTAINER_DEF)
        wave_row = definition_row(SHARED_RADIO_WAVE_DEF)
        streaming = bytearray(25)
        streaming[0:15] = SOUND_CLASS8_HEADER
        streaming[15:19] = p32(t["duration_ms"])
        streaming[19:21] = b"\x0c\x01"
        streaming[21:25] = p32(leaf_row)
        out.append(NewObj(stream_name, stream_hash, streaming, []))

        # Stock schema-166 sound leaf: 21 bytes. hash_a is the container name hash,
        # hash_b is the full wave name hash; the two trailing u32s are sound-reference
        # row indices for the shared class-17 container/wave definitions (measured on
        # 2289 stock radio chains, including Flash FM's good_4_u).
        leaf = bytearray(21)
        leaf[0:2] = b"\x0c\x00"
        leaf[2:6] = p32(t["container_hash"])
        leaf[6:10] = p32(t["wave_hash"])
        leaf[10:13] = b"\x00\x00\x02"
        leaf[13:17] = p32(container_row)
        leaf[17:21] = p32(wave_row)
        out.append(NewObj(leaf_name, leaf_hash, leaf, []))

    build_sound_objects.sref_rows = added_rows  # type: ignore[attr-defined]
    build_sound_objects.sref_base_count = initial_count  # type: ignore[attr-defined]
    build_sound_objects.sref_base_offset = ref_at  # type: ignore[attr-defined]
    return out


def append_objects(base: Meta, additions: list[NewObj], music_tail: bool = False, pad_before: int = 0) -> bytes:
    if not additions:
        raise NativeError("no objects to append")
    data = bytearray(base.data)
    # pad_before: zero bytes inserted before the first appended object. Session 37 crash fix: the
    # engine's category parser (RVA 0x133af30 -> 0xf3d620) reads a dword at class-16+0x61, i.e. one
    # byte past our 100-byte minimal station object; without padding that byte is the class byte
    # (0x13) of the next object and the count becomes 0x13000000. Zero padding keeps it 0.
    if pad_before:
        data.extend(b"\0" * pad_before)
    index_add: list[tuple[int, int]] = []
    for obj in additions:
        off = len(data)
        data.extend(obj.data)
        index_add.append((obj.hash, off))
    entries = base.index + index_add
    key = base.index_sort_key()
    entries.sort(key=lambda pair: key(pair[0]))

    out = bytearray()
    out.extend(p32(base.schema))
    out.extend(p32(len(data)))
    out.extend(data)
    for table in base.tables:
        out.extend(table)
    out.extend(p32(len(entries)))
    for h, off in entries:
        out.extend(p32(h))
        out.extend(p32(off))
    if music_tail:
        if base.schema != SCHEMA_MUSIC:
            raise NativeError("external relocation rebuild requested for non-schema-86 input")
        for section in base.sections:
            out.extend(section)
        rows = base.ext + list(build_music_objects.ext_rows)  # type: ignore[attr-defined]
        out.extend(p32(len(rows)))
        for h, kind in rows:
            out.extend(p32(h))
            out.extend(p32(kind))
        rel = base.ext_rel + list(build_music_objects.ext_rel)  # type: ignore[attr-defined]
        out.extend(p32(len(rel)))
        for file_off in rel:
            out.extend(p32(file_off))
    else:
        tail = base.tail
        added = getattr(build_sound_objects, "sref_rows", [])
        if base.schema == SCHEMA_SOUNDS and added:
            ref_at, base_rows = sound_ref_table(base)
            rows = base_rows + added
            rebuilt = bytearray(tail[:ref_at])
            rebuilt.extend(p32(len(rows)))
            for h, kind in rows:
                rebuilt.extend(p32(h) + p32(kind))
            rebuilt.extend(tail[ref_at + 4 + 8 * len(base_rows):])
            tail = bytes(rebuilt)
        out.extend(tail)
    result = bytes(out)
    check = Meta(result, "read-back")  # structural read-back before returning
    if base.schema == SCHEMA_SOUNDS and getattr(build_sound_objects, "sref_rows", []):
        _, rows = sound_ref_table(check)
        expected = getattr(build_sound_objects, "sref_base_count", 0) + len(
            getattr(build_sound_objects, "sref_rows", [])
        )
        if len(rows) != expected:
            raise NativeError(f"sound reference table read-back count {len(rows)} != {expected}")
    return result


@dataclass
class AwcStream:
    sid: int
    duration_ms: int
    codec: int
    rate: int
    samples: int
    channels: int
    layout: str


def parse_awc(raw: bytes, name: str) -> list[AwcStream]:
    """Read ADAT headers and duration metadata; supports blocks and music banks."""
    if len(raw) < 16 or raw[:4] != b"ADAT":
        raise NativeError(f"{name}: not an ADAT/AWC bank")
    flags, count, header_len = u32(raw, 4), u32(raw, 8), u32(raw, 12)
    n = count & 0x0FFFFFFF
    if flags >> 24 != 0xFF or flags & 0xFFFF != 1 or n == 0 or not (16 <= header_len <= len(raw)):
        raise NativeError(f"{name}: invalid ADAT flags/count/header length")
    p = 16
    if flags & 0x00400000:
        p += 4
    if flags & 0x00010000:
        p += 2 * n
    if flags & 0x00200000:
        p += 4 * (n + 1)
    if p + 4 * n > header_len:
        raise NativeError(f"{name}: truncated stream-info table")
    info = [u32(raw, p + 4 * i) for i in range(n)]
    p += 4 * n
    total_tags = sum(x >> 29 for x in info)
    if p + 8 * total_tags != header_len:
        raise NativeError(f"{name}: tag table does not end at data offset")
    streams: list[AwcStream] = []
    for word in info:
        sid, tags_n = word & MASK_29, word >> 29
        tags: dict[int, tuple[int, int]] = {}
        for _ in range(tags_n):
            tag = struct.unpack_from("<Q", raw, p)[0]
            p += 8
            kind = tag >> 56
            # AWC tag words are 8 bits kind + 28 bits size + 28 bits offset.
            # MASK_29 is for stream IDs, not for these two fields.
            size = (tag >> 28) & 0x0FFFFFFF
            off = tag & 0x0FFFFFFF
            if off + size > len(raw):
                raise NativeError(f"{name}: tag 0x{kind:02x} lies beyond EOF")
            tags[kind] = (size, off)
        if 0x55 not in tags:
            continue
        channels = 1
        codec = 11
        rate = 48000
        samples = 0
        layout = "blocks"
        if 0x48 in tags:  # streamed/music bank; duration is from the channel table
            size, off = tags[0x48]
            if size < 12:
                raise NativeError(f"{name}: short 0x48 stream-format tag")
            nch = u32(raw, off + 8)
            if nch < 1 or nch > 64 or size < 12 + 16 * nch:
                raise NativeError(f"{name}: invalid music channel count")
            # A stream entry with ID 0 owns the channel table. Individual channel IDs
            # are selected by the track manifest, so emit one record per channel.
            for c in range(nch):
                at = off + 12 + 16 * c
                cid = u32(raw, at)
                ns = u32(raw, at + 4)
                crate = struct.unpack_from("<H", raw, at + 10)[0]
                ccodec = raw[at + 12]
                cchannels = raw[at + 13] or 1
                frames = ns // cchannels if ccodec == 11 else ns
                streams.append(AwcStream(cid, round(frames * 1000 / (crate or 48000)), ccodec,
                                         crate or 48000, ns, cchannels, "music"))
            continue
        if 0x76 in tags:
            size, off = tags[0x76]
            if size >= 0x1E:
                samples = u32(raw, off)
                rate = struct.unpack_from("<H", raw, off + 8)[0]
                codec = raw[off + 0x1C]
                channels = raw[off + 0x1D] or 1
                if codec == 11:
                    # Opus sample counts include every channel. If the old header left
                    # channel count zero, inspect the first packet's stereo TOC bit.
                    if channels == 1:
                        ds, do = tags[0x55]
                        if ds >= 3 and raw[do + 2] & 4:
                            channels = 2
                    frames = samples // channels
                    duration_ms = round(frames * 1000 / 48000)
                else:
                    if rate == 0:
                        raise NativeError(f"{name}: zero sample rate")
                    duration_ms = round(samples * 1000 / rate)
            else:
                raise NativeError(f"{name}: unsupported short 0x76 format tag")
        else:
            raise NativeError(f"{name}: no 0x76 format tag; duration would be a guess")
        streams.append(AwcStream(sid, duration_ms, codec, rate, samples, channels, layout))
    return streams


def collect_tracks(cfg: dict[str, Any], root: Path) -> list[dict[str, Any]]:
    station = cfg.get("station", {})
    slug = station.get("slug", "konchelga_fm")
    pack = station.get("pack", f"core.radiostation.{slug}").lower().removesuffix(".rpf")
    if not re.fullmatch(r"[a-z][a-z0-9_]{2,40}", slug):
        raise NativeError("station slug must be 3-41 lowercase letters, digits or underscores")
    if not re.fullmatch(r"core\.radiostation\.[a-z][a-z0-9_]{2,40}", pack):
        raise NativeError("pack must be core.radiostation.<slug> using safe lowercase identifier bytes")
    rows = cfg.get("tracks")
    if not isinstance(rows, list) or not rows:
        raise NativeError("manifest must contain at least one track")
    out: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_wave_hashes: set[int] = set()
    bank_sources: dict[str, tuple[str, str]] = {}
    container_names: dict[int, str] = {}
    for i, row in enumerate(rows):
        try:
            tid = str(row["id"])
            stream_name = str(row["stream"])
            awc_rel = str(row["awc"])
            if not re.fullmatch(r"[a-z0-9][a-z0-9_]{0,40}", tid) or tid in seen_ids:
                raise NativeError(f"duplicate or invalid track id {tid!r}")
            seen_ids.add(tid)
            if not re.fullmatch(r"[a-z0-9_]{3,96}", stream_name):
                raise NativeError(f"{tid}: invalid wave stream name")
            for key in ("title_key", "artist_key"):
                value = str(row.get(key, ""))
                if len(value.encode("utf-8")) > 63 or any(ord(c) < 0x20 or ord(c) > 0x7E for c in value):
                    raise NativeError(f"{tid}: {key} must be at most 63 printable ASCII bytes")
            awc_path = (root / awc_rel).resolve() if not Path(awc_rel).is_absolute() else Path(awc_rel)
            raw = awc_path.read_bytes()
            bank = str(row.get("bank", awc_path.stem)).lower().removesuffix(".awc")
            if not re.fullmatch(r"[a-z0-9_]{1,80}", bank):
                raise NativeError(f"{tid}: invalid or unsafe bank name {bank!r}")
            container_name = f"{pack}/{bank}"
            container_hash = joaat(container_name)
            if container_hash in container_names and container_names[container_hash] != container_name:
                raise NativeError(f"container hash collision: {container_name} vs {container_names[container_hash]}")
            container_names[container_hash] = container_name
            file_sha = sha256(raw)
            source = (str(awc_path), file_sha)
            if bank in bank_sources and bank_sources[bank] != source:
                raise NativeError(f"bank {bank} is claimed by two different AWC inputs")
            bank_sources[bank] = source
            if (u32(raw, 4) & 0x00400000) and not (0 < u32(raw, 16) <= len(raw)):
                raise NativeError(f"{awc_path}: invalid loaded size in ADAT flags")
            wave_hash = joaat(stream_name)
            sid = wave_hash & MASK_29
            if wave_hash in seen_wave_hashes:
                raise NativeError(f"duplicate full wave hash for {stream_name}")
            seen_wave_hashes.add(wave_hash)
            streams = parse_awc(raw, str(awc_path))
            matches = [s for s in streams if s.sid == sid]
            if len(matches) != 1:
                raise NativeError(
                    f"{awc_path}: stream name {stream_name} hashes to ID 0x{sid:08x}; "
                    f"found {len(matches)} matching streams, require exactly one"
                )
            stream = matches[0]
            if stream.codec != 11:
                raise NativeError(f"{awc_path}: stream 0x{sid:08x} is codec {stream.codec}, not Opus (11)")
            if stream.duration_ms <= 0:
                raise NativeError(f"{awc_path}: stream 0x{sid:08x} has zero duration")
            if "duration_ms" in row and abs(int(row["duration_ms"]) - stream.duration_ms) > 50:
                raise NativeError(
                    f"{awc_path}: declared duration {row['duration_ms']} ms differs from bank "
                    f"duration {stream.duration_ms} ms by more than 50 ms"
                )
            out.append({
                "id": tid,
                "title_key": row.get("title_key", ""),
                "artist_key": row.get("artist_key", ""),
                "awc": str(awc_path),
                "awc_sha256": file_sha,
                "awc_size": len(raw),
                "bank": bank,
                "container_name": container_name,
                "container_hash": container_hash,
                "sound_name": f"{slug}_sound_{tid}",
                "stream_name": stream_name,
                "wave_hash": wave_hash,
                "stream_id": sid,
                "duration_ms": stream.duration_ms,
                "layout": stream.layout,
            })
        except KeyError as e:
            raise NativeError(f"track {i}: missing required field {e.args[0]}") from e
        except OSError as e:
            raise NativeError(f"track {i}: cannot read AWC: {e}") from e
    return out


def prove_original_objects_unchanged(before: Meta, after_raw: bytes) -> None:
    after = Meta(after_raw, "read-back")
    if after.schema != before.schema or len(after.objects) <= len(before.objects):
        raise NativeError("read-back object count/schema regression")
    for old in before.objects:
        if after.data[old.off:old.off + old.size] != before.obj_bytes(old):
            raise NativeError(
                f"original object 0x{old.hash:08x} at data 0x{old.off:x} changed; aborting"
            )


def verify_graph(music: Meta, sounds: Meta, cfg: dict[str, Any], tracks: list[dict[str, Any]],
                 base_ext_count: int | None = None, sounds_layout: str = "stock") -> None:
    """Independently walk every newly authored reference after serialization.

    sounds_layout="stock" verifies the current stock-definition leaf form;
    sounds_layout="v09" verifies the legacy v0.9 sound leaves (name-hash rows with no
    objects) that are intentionally kept unchanged in the session-32 isolated test.
    """
    if sounds_layout not in ("stock", "v09"):
        raise NativeError(f"unknown sounds layout {sounds_layout!r}")
    if music.schema != SCHEMA_MUSIC or sounds.schema != SCHEMA_SOUNDS:
        raise NativeError("read-back schema mismatch")

    def resolve_row(meta: Meta, data_off: int, want_kind: int) -> tuple[int, int, int]:
        if data_off + 8 not in meta.ext_rel:
            raise NativeError(f"read-back: data 0x{data_off:x} is not marked as an external relocation")
        row = u32(meta.data, data_off)
        if row >= len(meta.ext):
            raise NativeError(f"read-back: external row {row} is out of range")
        h, kind = meta.ext[row]
        if kind != want_kind:
            raise NativeError(f"read-back: external row {row} has kind {kind}, expected {want_kind}")
        return row, h, kind

    def resolve(meta: Meta, data_off: int, want_kind: int) -> int:
        return resolve_row(meta, data_off, want_kind)[1]

    station_label = cfg["station"].get("label", f"radio_{cfg['station']['slug']}")
    st_hash = joaat(station_label)
    if st_hash not in music.by_hash:
        raise NativeError("read-back: station object is absent")
    st = music.objects[music.by_hash[st_hash]]
    if st.cls != 16 or u32(music.data, st.off + 8) != st_hash or u32(music.data, st.off + 0x3C) != 1:
        raise NativeError("read-back: malformed class-16 station")
    if not any(h == st_hash and kind == 4 for h, kind in music.ext):
        raise NativeError(
            "read-back: station has no external reference row; native discovery will not find it"
        )
    if u32(music.data, st.off + 0x0C) == 0:
        raise NativeError("read-back: new station has no native WheelPosition")
    new_flags = u32(music.data, st.off + 1)
    if (new_flags & 0x0C) == 0x04 or (new_flags & 0x30) == 0x10:
        raise NativeError("read-back: new station is locked or hidden")
    if st.size != 0x64:
        raise NativeError(f"read-back: class-16 station size is {st.size}, expected 100 (visible-stock shape)")
    if struct.unpack_from("<f", music.data, st.off + 0x10)[0] != 0.0:
        raise NativeError("read-back: class-16 +0x10 is not float 0.0")
    for field in (0x1C, 0x20, 0x24, 0x28, 0x2C):
        if u32(music.data, st.off + field) != 0xFFFFFFFF:
            raise NativeError(f"read-back: class-16 +0x{field:02x} is not 0xFFFFFFFF")
    for field, expected in ((0x34, 0), (0x38, 0), (0x44, 0xFFFFFFFF), (0x48, 0), (0x4C, 2), (0x60, 0)):
        if u32(music.data, st.off + field) != expected:
            raise NativeError(f"read-back: class-16 +0x{field:02x} is not 0x{expected:x}")
    if (st.off + 0x4C + 8) in music.ext_rel:
        raise NativeError("read-back: class-16 +0x4C must stay a literal 2, not a relocation")
    for field, expected_hash, kind, expected_cls in SHARED_DESC_REFS:
        row, h, _ = resolve_row(music, st.off + field, kind)
        if h != expected_hash:
            raise NativeError(
                f"read-back: class-16 +0x{field:02x} points at 0x{h:08x}, expected 0x{expected_hash:08x}"
            )
        # The category anchor is also referenced by the tracklist through its own new
        # external row (pre-existing v0.9 behaviour); every other descriptor target must
        # have exactly its one base row and the station must reuse that base row.
        category_hash = joaat(cfg.get("category", "radio_track_category_music"))
        if expected_hash != category_hash and sum(
            1 for rh, rk in music.ext if rh == expected_hash and rk == kind
        ) != 1:
            raise NativeError(f"read-back: shared row 0x{expected_hash:08x} was duplicated")
        if base_ext_count is not None and row >= base_ext_count:
            raise NativeError(f"read-back: shared 0x{expected_hash:08x} did not reuse a base row")
        if expected_cls is not None:
            j = music.by_hash.get(expected_hash)
            if j is None or music.objects[j].cls != expected_cls:
                raise NativeError(
                    f"read-back: shared object 0x{expected_hash:08x} is not class {expected_cls}"
                )
    tl_row, tl_hash, _ = resolve_row(music, st.off + 0x40, 4)
    if base_ext_count is not None and tl_row < base_ext_count:
        raise NativeError("read-back: tracklist did not get a new external row")
    tl = music.objects[music.by_hash[tl_hash]]
    count = len(tracks)
    if tl.cls != 17 or tl.size != 0x4C + 4 * count or u32(music.data, tl.off + 0x48) != count:
        raise NativeError("read-back: malformed class-17 direct tracklist or wrong track count")
    if u32(music.data, tl.off + 0x44) != 0xFFFFFFFF:
        raise NativeError("read-back: class-17 +0x44 is not 0xFFFFFFFF (direct tracklist)")
    if (tl.off + 0x44) in music.ext_rel:
        raise NativeError("read-back: class-17 +0x44 must not be relocated")
    if bytes(music.data[tl.off + 1:tl.off + 2]) != b"\x04":
        raise NativeError("read-back: class-17 direct tracklist byte1 is not 0x04 (eligible item)")
    if u32(music.data, tl.off + 0x10) != 0x0A00:
        raise NativeError("read-back: class-17 +0x10 is not 0x0A00")
    category_hash = resolve(music, tl.off + 8, 4)
    if category_hash != joaat(cfg.get("category", "radio_track_category_music")):
        raise NativeError("read-back: wrong music category")
    if music.objects[music.by_hash[category_hash]].cls != 28:
        raise NativeError("read-back: category target is not class 28")

    first = tl.off + 0x4C
    for i, expected in enumerate(tracks):
        tr_hash = resolve(music, first + 4 * i, 4)
        tr = music.objects[music.by_hash[tr_hash]]
        if tr.cls != 15 or tr_hash != joaat(f"{cfg['station']['slug']}_track_{expected['id']}"):
            raise NativeError(f"read-back: track {i} identity/class mismatch")
        snd_hash = resolve(music, tr.off + 0x0C, 2)
        if snd_hash != joaat(expected["sound_name"]):
            raise NativeError(f"read-back: track {i} points at the wrong sound")
        snd = sounds.objects[sounds.by_hash[snd_hash]]
        if snd.cls != 8 or snd.size != 25:
            raise NativeError(f"read-back: track {i} class-8 is not the 25-byte stock header form")
        if bytes(sounds.data[snd.off:snd.off + 15]) != SOUND_CLASS8_HEADER:
            raise NativeError(f"read-back: track {i} class-8 header does not match stock radio music")
        if u32(sounds.data, snd.off + 0x0F) != expected["duration_ms"]:
            raise NativeError(f"read-back: track {i} has wrong streaming duration")
        if bytes(sounds.data[snd.off + 0x13:snd.off + 0x15]) != b"\x0c\x01":
            raise NativeError(f"read-back: track {i} class-8 marker 0C01 is missing")
        _, sref = sound_ref_table(sounds)
        child = u32(sounds.data, snd.off + 0x15)
        if child >= len(sref):
            raise NativeError(f"read-back: track {i} sound-reference index is out of range")
        leaf_hash_from_row, kind = sref[child]
        expected_leaf = joaat(f"{expected['sound_name']}__wave")
        if kind != 2 or leaf_hash_from_row != expected_leaf:
            raise NativeError(f"read-back: track {i} class-8 does not point at its class-12 leaf")
        if sum(1 for h, k in sref if h == expected_leaf and k == 2) != 1:
            raise NativeError(f"read-back: track {i} class-12 sound-reference row was duplicated")
        leaf = sounds.objects[sounds.by_hash[leaf_hash_from_row]]
        if leaf.cls != 12 or leaf.size != 21:
            raise NativeError(f"read-back: track {i} class-12 leaf is not the 21-byte stock form")
        body = sounds.obj_bytes(leaf)
        if bytes(body[10:13]) != b"\x00\x00\x02":
            raise NativeError(f"read-back: track {i} class-12 flags are wrong")
        for field, expected_hash in ((0x02, expected["container_hash"]), (0x06, expected["wave_hash"])):
            if u32(body, field) != expected_hash:
                raise NativeError(f"read-back: track {i} class-12 +0x{field:02x} hash mismatch")
        if sounds_layout == "stock":
            for field, expected_hash in (
                (0x0D, SHARED_RADIO_CONTAINER_DEF),
                (0x11, SHARED_RADIO_WAVE_DEF),
            ):
                idx = u32(body, field)
                if idx >= len(sref) or sref[idx] != (expected_hash, 2):
                    raise NativeError(f"read-back: track {i} class-12 +0x{field:02x} has wrong sound reference")
                j = sounds.by_hash.get(expected_hash)
                if j is None:
                    raise NativeError(f"read-back: shared class-17 definition 0x{expected_hash:08x} is absent")
                definition = sounds.objects[j]
                if definition.cls != 17 or definition.size != 18:
                    raise NativeError(f"read-back: shared class-17 definition 0x{expected_hash:08x} has wrong shape")
                if sounds.obj_bytes(definition) != SHARED_RADIO_DEFS[expected_hash]:
                    raise NativeError(f"read-back: shared class-17 definition 0x{expected_hash:08x} bytes changed")
        else:  # legacy v0.9 leaves: rows point at the container/wave name hashes, no objects
            for field, expected_hash in (
                (0x0D, expected["container_hash"]),
                (0x11, expected["wave_hash"]),
            ):
                idx = u32(body, field)
                if idx >= len(sref) or sref[idx] != (expected_hash, 2):
                    raise NativeError(f"read-back: track {i} legacy class-12 +0x{field:02x} has wrong sound reference")
        wave = u32(body, 0x06)
        if wave != expected["wave_hash"] or wave & MASK_29 != expected["stream_id"]:
            raise NativeError(f"read-back: track {i} full hash_b / low-29-bit ID mismatch")
        if expected.get("title_key"):
            song_hash = resolve(music, tr.off + 0x10, 4)
            song = music.objects[music.by_hash[song_hash]]
            raw_title = bytes(music.data[song.off + 0x0C:song.off + 0x4C]).split(b"\0", 1)[0]
            if song.cls != 12 or raw_title.decode("ascii") != expected["title_key"]:
                raise NativeError(f"read-back: track {i} song metadata mismatch")


def _unique_ext_row(meta: Meta, target_hash: int, kind: int, what: str) -> int:
    """Return the only external row for a hash/kind pair; fail closed on ambiguity."""
    rows = [i for i, (h, k) in enumerate(meta.ext) if h == target_hash and k == kind]
    if len(rows) != 1:
        raise NativeError(
            f"{what}: expected exactly one external row (0x{target_hash:08x}, kind {kind}) "
            f"in {meta.name}, found {len(rows)}"
        )
    return rows[0]


def _resolved_row(meta: Meta, data: bytes | bytearray, data_off: int, what: str) -> tuple[int, tuple[int, int]]:
    if 8 + data_off not in meta.ext_rel:
        raise NativeError(f"{what}: data 0x{data_off:x} is not an external relocation")
    row = u32(data, data_off)
    if row >= len(meta.ext):
        raise NativeError(f"{what}: external row {row} is out of range")
    return row, meta.ext[row]


def patch_class14_register_and_content(
    raw: bytes,
    station_label: str = "radio_konchelga_fm",
    tracklist_label: str = "konchelga_fm_music_tracklist",
    clear_class30: bool = True,
) -> tuple[bytes, dict[str, Any]]:
    """Session 43 data-only patch of an already-built v0.18 music resource.

    TZ3: append our class-16 external row to the stock class-14 station list
    (141 -> 142 refs, 572 -> 576 bytes) with its own relocation, so
    0x1dff140 -> 0x242ea80 registers our tracklists into runtime wrappers.
    TZ2: point every class-16 content slot to our tracklist, and every category
    pair to music.  When ``clear_class30`` is true the copied class-30 reference
    at +0x18 is removed: disassembly of 0x1cb250 shows a missing class-30 object
    takes the branch at 0x1cb2e3 -> 0x1cb3f8, which returns the music category
    directly.  Stock objects are never modified; our class-16 clone is the only
    station object whose bytes are intentionally changed.
    """
    before = Meta(raw, "v0.18-input")
    if before.schema != SCHEMA_MUSIC:
        raise NativeError(f"expected schema 86 music resource, got {before.schema}")
    if CLASS14_HASH not in before.by_hash:
        raise NativeError("class-14 station list 0x14da885c is absent; refusing to guess")

    st_hash = joaat(station_label)
    tl_hash = joaat(tracklist_label)
    if st_hash not in before.by_hash or tl_hash not in before.by_hash:
        raise NativeError("our station or tracklist object is absent from the built resource")

    c14 = before.objects[before.by_hash[CLASS14_HASH]]
    st = before.objects[before.by_hash[st_hash]]
    tl = before.objects[before.by_hash[tl_hash]]
    if c14.cls != 14 or c14.size != CLASS14_SIZE_BASE or before.data[c14.off + 5] != CLASS14_COUNT_BASE:
        raise NativeError(
            f"class-14 shape changed: cls={c14.cls} size={c14.size} "
            f"count={before.data[c14.off + 5]}; expected 14/{CLASS14_SIZE_BASE}/{CLASS14_COUNT_BASE}"
        )
    if st.cls != 16 or st.size < 0x188 or st.off % 4:
        raise NativeError("our class-16 clone is missing, truncated or not 4-byte aligned")
    if tl.cls != 17 or u32(before.data, tl.off + 0x48) == 0:
        raise NativeError("our class-17 direct tracklist is missing or empty")

    st_row = _unique_ext_row(before, st_hash, 4, "station registration")
    tl_row = _unique_ext_row(before, tl_hash, 4, "our tracklist")
    category_hash = joaat("radio_track_category_music")
    # Session 43: +0x08 is an external-row index, not the literal 0xb2. Our tracklist
    # already resolves through its own row (98218) to the same music category as the
    # stock row 178; reuse OUR row so the patch never invents a category reference.
    music_row, resolved = _resolved_row(before, before.data, tl.off + 8, "our tracklist category")
    if resolved != (category_hash, 4):
        raise NativeError("our tracklist +0x08 does not resolve to the music category")

    c14_refs = [u32(before.data, c14.off + 8 + 4 * i) for i in range(CLASS14_COUNT_BASE)]
    if st_row in c14_refs:
        raise NativeError("our station is already in class-14; refusing to append it twice")
    for i, row in enumerate(c14_refs):
        _resolved_row(before, before.data, c14.off + 8 + 4 * i, f"class-14 ref {i}")

    nslots = u32(before.data, st.off + 0x3C)
    npairs = u32(before.data, st.off + 0x124)
    if nslots != 19 or npairs != 10:
        raise NativeError(f"unexpected Flash FM clone shape: {nslots} slots, {npairs} pairs")
    slot_offsets = [st.off + 0x40 + 12 * i for i in range(nslots)]
    pair_offsets = [st.off + 0x128 + 8 * i for i in range(npairs)]
    for off in slot_offsets + pair_offsets:
        _resolved_row(before, before.data, off, "class-16 slot/pair")
    # Derive the music class-23 row from the clone's own first (music) pair instead
    # of hard-coding a row number; both halves must be unique in the resource.
    _, first_pair = _resolved_row(before, before.data, pair_offsets[0], "music pair category")
    if first_pair != (category_hash, 4):
        raise NativeError("first class-16 category pair is not music; refusing to guess the music pair")
    c23_row = u32(before.data, pair_offsets[0] + 4)
    c23_hash = before.ext[c23_row][0]
    if _unique_ext_row(before, c23_hash, 4, "music class-23") != c23_row:
        raise NativeError("music class-23 row is not unique")

    insert_at = c14.off + CLASS14_SIZE_BASE
    if not any(off == insert_at for _, off in before.index):
        raise NativeError("class-14 is not followed by an indexed object; cannot extend it safely")
    removed_relocs: set[int] = set()
    data = bytearray(before.data)
    # TZ2: every content slot becomes our tracklist; every category pair music.
    for off in slot_offsets:
        struct.pack_into("<I", data, off, tl_row)
    for off in pair_offsets:
        struct.pack_into("<I", data, off, music_row)
        struct.pack_into("<I", data, off + 4, c23_row)
    if clear_class30:
        class30_off = st.off + 0x18
        _resolved_row(before, before.data, class30_off, "class-30 reference")
        struct.pack_into("<I", data, class30_off, 0xFFFFFFFF)
        removed_relocs.add(8 + class30_off)
    # TZ3: grow the class-14 list in place by inserting the new reference at its
    # end, shift all following objects/relocations, and reuse the station's
    # existing type-4 external row (no new ext row, no duplicate station id).
    data[c14.off + 5] = CLASS14_COUNT_BASE + 1
    data[insert_at:insert_at] = p32(st_row)
    shift_at = 8 + insert_at
    relocations = [f + (4 if f >= shift_at else 0) for f in before.ext_rel if f not in removed_relocs]
    relocations.append(shift_at)
    relocations.sort()
    entries = [(h, off + (4 if off >= insert_at else 0)) for h, off in before.index]
    index_key = before.index_sort_key()
    entries.sort(key=lambda pair: index_key(pair[0]))

    out = bytearray()
    out.extend(p32(before.schema))
    out.extend(p32(len(data)))
    out.extend(data)
    for table in before.tables:
        out.extend(table)
    out.extend(p32(len(entries)))
    for h, off in entries:
        out.extend(p32(h) + p32(off))
    for section in before.sections:
        out.extend(section)
    out.extend(p32(len(before.ext)))
    for h, kind in before.ext:
        out.extend(p32(h) + p32(kind))
    out.extend(p32(len(relocations)))
    for file_off in relocations:
        out.extend(p32(file_off))
    result = bytes(out)

    report = verify_class14_patch(before, Meta(result, "session43-readback"), st_hash, tl_hash,
                                  category_hash, c23_hash, st_row, tl_row, insert_at,
                                  clear_class30, removed_relocs)
    report.update({
        "status": "class-14 registration + music-only slots authored; mount/runtime NOT proven",
        "station": station_label,
        "station_hash": f"0x{st_hash:08x}",
        "tracklist_hash": f"0x{tl_hash:08x}",
        "station_ext_row": st_row,
        "tracklist_ext_row": tl_row,
        "music_category_row": music_row,
        "music_class23_row": c23_row,
        "class14": {"hash": f"0x{CLASS14_HASH:08x}", "off": hex(c14.off), "count": 141,
                    "new_count": 142, "size": 572, "new_size": 576,
                    "new_field": hex(CLASS14_NEW_FIELD), "new_ref_row": st_row},
        "tz2": {"slots_redirected": nslots, "pairs_set_to_music": npairs,
                "class30_cleared": clear_class30},
        "music_sha256": sha256(result),
        "music_bytes": len(result),
    })
    return result, report


def verify_class14_patch(before: Meta, after: Meta, st_hash: int, tl_hash: int,
                         category_hash: int, c23_hash: int, st_row: int, tl_row: int,
                         insert_at: int, clear_class30: bool,
                         removed_relocs: set[int]) -> dict[str, Any]:
    """Fail-closed read-back of the session-43 patch."""
    if after.schema != before.schema or after.ext != before.ext:
        raise NativeError("read-back: schema or external table changed")
    if after.tables != before.tables or after.sections != before.sections:
        raise NativeError("read-back: pre-index tables or sections changed")
    c14 = after.objects[after.by_hash[CLASS14_HASH]]
    if c14.size != CLASS14_SIZE_BASE + 4 or after.data[c14.off + 5] != CLASS14_COUNT_BASE + 1:
        raise NativeError("read-back: class-14 count/size is wrong")
    old = before.objects[before.by_hash[CLASS14_HASH]]
    old_bytes = before.obj_bytes(old)
    new_bytes = after.obj_bytes(c14)
    # The only intentional in-place change is the one-byte count at +5; the new
    # fourth-byte reference lives at +0x23C (the first appended byte).
    if new_bytes[:5] != old_bytes[:5] or new_bytes[6:CLASS14_SIZE_BASE] != old_bytes[6:CLASS14_SIZE_BASE]:
        raise NativeError("read-back: class-14 stock bytes changed")
    if struct.unpack_from("<I", after.data, c14.off + CLASS14_NEW_FIELD)[0] != st_row:
        raise NativeError("read-back: class-14 new ref is not our station row")
    if 8 + c14.off + CLASS14_NEW_FIELD not in after.ext_rel:
        raise NativeError("read-back: class-14 new ref has no relocation")
    refs = [u32(after.data, c14.off + 8 + 4 * i) for i in range(CLASS14_COUNT_BASE + 1)]
    if refs[:-1] != [u32(before.data, old.off + 8 + 4 * i) for i in range(CLASS14_COUNT_BASE)]:
        raise NativeError("read-back: a stock class-14 reference changed")
    if refs[-1] != st_row or after.ext[refs[-1]] != (st_hash, 4):
        raise NativeError("read-back: last class-14 reference is not our station")

    st = after.objects[after.by_hash[st_hash]]
    if st.cls != 16 or st.off % 4:
        raise NativeError("read-back: station object is not an aligned class-16")
    st_before = before.objects[before.by_hash[st_hash]]
    expected_st_off = st_before.off + (4 if st_before.off >= insert_at else 0)
    if st.off != expected_st_off:
        raise NativeError("read-back: station object offset shift is wrong")
    # Only the 19 slot refs, 10 category pairs and (optionally) +0x18 may change;
    # the rest of the 392-byte Flash FM clone core stays byte-identical.
    changed = set()
    for i in range(19):
        changed.update(range(0x40 + 12 * i, 0x44 + 12 * i))
    for i in range(10):
        changed.update(range(0x128 + 8 * i, 0x130 + 8 * i))
    if clear_class30:
        changed.update(range(0x18, 0x1C))
    for i in range(392):
        if i not in changed and after.data[st.off + i] != before.data[st_before.off + i]:
            raise NativeError(f"read-back: station core byte 0x{i:x} changed unexpectedly")
    for i in range(u32(after.data, st.off + 0x3C)):
        _, resolved = _resolved_row(after, after.data, st.off + 0x40 + 12 * i, "read-back slot")
        if resolved != (tl_hash, 4):
            raise NativeError("read-back: a content slot does not point at our tracklist")
    for i in range(u32(after.data, st.off + 0x124)):
        off = st.off + 0x128 + 8 * i
        if _resolved_row(after, after.data, off, "read-back pair")[1] != (category_hash, 4):
            raise NativeError("read-back: a category pair is not music")
        if _resolved_row(after, after.data, off + 4, "read-back class-23")[1] != (c23_hash, 4):
            raise NativeError("read-back: a category pair has the wrong class-23")
    if clear_class30:
        if u32(after.data, st.off + 0x18) != 0xFFFFFFFF:
            raise NativeError("read-back: class-30 reference was not cleared")
        if 8 + st.off + 0x18 in after.ext_rel:
            raise NativeError("read-back: cleared class-30 still has a relocation")

    expected_rel = {f + (4 if f >= 8 + insert_at else 0)
                    for f in before.ext_rel if f not in removed_relocs}
    expected_rel.add(8 + insert_at)
    if set(after.ext_rel) != expected_rel:
        raise NativeError("read-back: relocation set does not match the patch")
    for old_obj in before.objects:
        shifted = old_obj.off + (4 if old_obj.off >= insert_at else 0)
        new_obj = after.objects[after.by_hash[old_obj.hash]]
        if new_obj.off != shifted:
            raise NativeError(f"read-back: object 0x{old_obj.hash:08x} offset shift is wrong")
        if old_obj.hash in (CLASS14_HASH, st_hash):
            continue
        if after.obj_bytes(new_obj) != before.obj_bytes(old_obj):
            raise NativeError(f"read-back: stock object 0x{old_obj.hash:08x} changed")
    return {
        "readback": "PASS",
        "class14_refs": len(refs),
        "relocations": len(after.ext_rel),
        "objects": len(after.objects),
    }


def cmd_patch_v0190(args: argparse.Namespace) -> int:
    raw = Path(args.music).read_bytes()
    result, report = patch_class14_register_and_content(
        raw, args.station_label, args.tracklist_label, not args.keep_class30
    )
    atomic_write(Path(args.out), result)
    if args.report:
        write_json(Path(args.report), report)
    print(json.dumps({k: report[k] for k in ("status", "readback", "class14", "tz2",
                                             "music_sha256", "music_bytes")}, indent=2))
    return 0


def patch_tl_eligible(raw: bytes, station_label: str = "radio_konchelga_fm",
                      tracklist_label: str = "konchelga_fm_music_tracklist",
                      ) -> tuple[bytes, dict[str, Any]]:
    """Session 46 (run 11): flip our class-17 tracklist byte1 0x05 -> 0x04 (eligible item).

    0x14d8ab0 sets the wrapper item bit iff (byte1 & 3) == 1, and 0x245f090 / 0x93560 skip
    items whose bit is set. Our station's 19 slots all point at one TL with byte1=0x05, so
    the only wrapper item was excluded, 0x4f22990 stayed 0 and 0x245ddb0/0x1cb250 never ran.
    byte1 0x04 matches stock playable direct music TLs (LAZY 0xd3413af0 and 17 multi-track
    direct music TLs). Only that single byte may change; everything else is verified equal.
    """
    before = Meta(raw, "v0.22-input")
    if before.schema != SCHEMA_MUSIC:
        raise NativeError(f"expected schema 86 music resource, got {before.schema}")
    st_hash = joaat(station_label)
    tl_hash = joaat(tracklist_label)
    if st_hash not in before.by_hash or tl_hash not in before.by_hash:
        raise NativeError("our station or tracklist object is absent from the input resource")
    c14 = before.objects[before.by_hash[CLASS14_HASH]]
    st = before.objects[before.by_hash[st_hash]]
    tl = before.objects[before.by_hash[tl_hash]]
    if before.data[c14.off + 5] != CLASS14_COUNT_BASE + 1:
        raise NativeError("class-14 is not the registered 142-entry list; refusing to patch")
    if tl.cls != 17 or tl.size < 0x4C + 8:
        raise NativeError("our tracklist is not a 2-track class-17 direct array (core >= 84 bytes)")
    if u32(before.data, tl.off + 0x44) != 0xFFFFFFFF or u32(before.data, tl.off + 0x48) != 2:
        raise NativeError("our tracklist is not the expected direct form (+0x44=FFFFFFFF, count 2)")
    if (tl.off + 0x44) in before.ext_rel:
        raise NativeError("our tracklist +0x44 must not be relocated")
    old_byte1 = before.data[tl.off + 1]
    if old_byte1 != 0x05:
        raise NativeError(f"our tracklist byte1 is 0x{old_byte1:02x}, expected 0x05 (v0.21 input)")
    if st.cls != 16 or st.off % 4 or u32(before.data, st.off + 0x3C) != 19:
        raise NativeError("our class-16 clone is missing, unaligned or has unexpected slot count")
    if u32(before.data, st.off + 0x18) == 0xFFFFFFFF:
        raise NativeError("class-30 reference at +0x18 is missing; expected restored v0.20+ data")
    tl_row = _unique_ext_row(before, tl_hash, 4, "our tracklist")
    for i in range(19):
        _, resolved = _resolved_row(before, before.data, st.off + 0x40 + 12 * i, f"slot {i}")
        if resolved != (tl_hash, 4):
            raise NativeError(f"slot {i} does not point at our tracklist")

    data = bytearray(before.data)
    data[tl.off + 1] = 0x04
    out = bytearray()
    out.extend(p32(before.schema))
    out.extend(p32(len(data)))
    out.extend(data)
    for table in before.tables:
        out.extend(table)
    out.extend(p32(len(before.index)))
    for h, off in before.index:
        out.extend(p32(h) + p32(off))
    for section in before.sections:
        out.extend(section)
    out.extend(p32(len(before.ext)))
    for h, kind in before.ext:
        out.extend(p32(h) + p32(kind))
    out.extend(p32(len(before.ext_rel)))
    for file_off in before.ext_rel:
        out.extend(p32(file_off))
    result = bytes(out)

    after = Meta(result, "session46-readback")
    if after.schema != before.schema or after.ext != before.ext:
        raise NativeError("read-back: schema or external table changed")
    if after.tables != before.tables or after.sections != before.sections:
        raise NativeError("read-back: pre-index tables or sections changed")
    if after.index != before.index or after.ext_rel != before.ext_rel:
        raise NativeError("read-back: object index or relocations changed")
    if len(after.data) != len(before.data):
        raise NativeError("read-back: data length changed")
    diffs = [i for i in range(len(before.data)) if before.data[i] != after.data[i]]
    if diffs != [tl.off + 1]:
        raise NativeError(f"read-back: expected exactly one changed byte, got {len(diffs)}")
    tl2 = after.objects[after.by_hash[tl_hash]]
    if after.data[tl2.off + 1] != 0x04:
        raise NativeError("read-back: our tracklist byte1 is not 0x04")
    if (after.data[tl2.off + 1] & 3) == 1:
        raise NativeError("read-back: our tracklist would still be excluded by the wrapper bit")
    report = {
        "status": "TL byte1 0x05 -> 0x04 authored; runtime NOT proven",
        "readback": "PASS",
        "station": station_label,
        "station_hash": f"0x{st_hash:08x}",
        "tracklist_hash": f"0x{tl_hash:08x}",
        "tracklist_ext_row": tl_row,
        "tracklist_off": hex(tl.off),
        "tl_byte1": {"old": "0x05", "new": "0x04"},
        "tl_count": 2,
        "tl_form": "direct",
        "changed_data_bytes": len(diffs),
        "class14_refs": CLASS14_COUNT_BASE + 1,
        "class30_plus18_raw": f"0x{u32(after.data, st.off + 0x18):08x}",
        "slots_to_our_tl": 19,
        "eligible_slots": 19,
        "objects": len(after.objects),
        "relocations": len(after.ext_rel),
        "music_sha256": sha256(result),
        "music_bytes": len(result),
    }
    return result, report


def cmd_patch_v0220(args: argparse.Namespace) -> int:
    raw = Path(args.music).read_bytes()
    result, report = patch_tl_eligible(raw, args.station_label, args.tracklist_label)
    atomic_write(Path(args.out), result)
    if args.report:
        write_json(Path(args.report), report)
    print(json.dumps({k: report[k] for k in ("status", "readback", "tl_byte1", "tl_count",
                                             "changed_data_bytes", "music_sha256", "music_bytes")},
                     indent=2))
    return 0


def cmd_hash(args: argparse.Namespace) -> int:
    for text in args.names:
        h = joaat(text)
        print(f"{text}\t0x{h:08X}\tlow29=0x{h & MASK_29:08X}")
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    cfg_path = Path(args.manifest).resolve()
    cfg = read_json(cfg_path)
    music_path = Path(args.music).resolve()
    sounds_path = Path(args.sounds).resolve()
    music = Meta.load(music_path)
    sounds = Meta.load(sounds_path)
    if music.schema != SCHEMA_MUSIC:
        raise NativeError(f"{music_path}: schema {music.schema}, expected 86")
    if sounds.schema != SCHEMA_SOUNDS:
        raise NativeError(f"{sounds_path}: schema {sounds.schema}, expected 166")
    if args.music_sha256 and sha256(music.raw).lower() != args.music_sha256.lower():
        raise NativeError("base music SHA-256 does not match required source hash")
    if args.sounds_sha256 and sha256(sounds.raw).lower() != args.sounds_sha256.lower():
        raise NativeError("base sounds SHA-256 does not match required source hash")

    tracks = collect_tracks(cfg, cfg_path.parent)
    music_add = build_music_objects(cfg, music, tracks)
    music_raw = append_objects(music, music_add, music_tail=True)
    if args.sounds_from:
        if args.sounds_sha256:
            raise NativeError("--sounds-sha256 applies to the base sounds input; do not combine with --sounds-from")
        sounds_raw = Path(args.sounds_from).resolve().read_bytes()
        sound_add = []
        sounds_meta = Meta(sounds_raw, "sounds-from")
        if sounds_meta.schema != SCHEMA_SOUNDS:
            raise NativeError(f"{args.sounds_from}: schema {sounds_meta.schema}, expected 166")
    else:
        sound_add = build_sound_objects(cfg, sounds, tracks)
        sounds_raw = append_objects(sounds, sound_add)
    prove_original_objects_unchanged(music, music_raw)
    prove_original_objects_unchanged(sounds, sounds_raw)
    verify_graph(Meta(music_raw, "music read-back"), Meta(sounds_raw, "sounds read-back"), cfg, tracks,
                 base_ext_count=len(music.ext), sounds_layout=args.sounds_layout)

    out = Path(args.out)
    if out.exists() and any(out.iterdir()) and not args.force:
        raise NativeError(f"output directory {out} is not empty (use --force to replace generated files)")
    out.mkdir(parents=True, exist_ok=True)
    atomic_write(out / "config/music_common.dat86.rel", music_raw)
    atomic_write(out / "config/sounds_common.dat166.rel", sounds_raw)
    # Copy only the user's own AWCs into the proposed pack tree, never stock recordings.
    pack = cfg["station"].get("pack", "core.radiostation.konchelga_fm").lower().removesuffix(".rpf")
    pack_root = out / "pack" / pack
    for t in tracks:
        src = Path(t["awc"])
        atomic_write(pack_root / f"{t['bank']}.awc", src.read_bytes())

    report = {
        "status": "object-graph-built; mount-not-proven",
        "station": cfg["station"],
        "inputs": {
            "music": {"path": str(music_path), "sha256": sha256(music.raw), "objects": len(music.objects)},
            "sounds": {"path": str(sounds_path), "sha256": sha256(sounds.raw), "objects": len(sounds.objects)},
        },
        "outputs": {
            "music": {"sha256": sha256(music_raw), "bytes": len(music_raw), "added_objects": len(music_add)},
            "sounds": {"sha256": sha256(sounds_raw), "bytes": len(sounds_raw), "added_objects": len(sound_add),
                       **({"reused_from": str(Path(args.sounds_from).resolve()), "layout": args.sounds_layout}
                          if args.sounds_from else {})},
        },
        "preservation": "every original indexed object is byte-identical at its original data offset",
        "graph_readback": "station -> tracklist (direct array) -> tracks -> sound -> leaf -> AWC ID passed",
        "tracks": [{k: (f"0x{v:08x}" if k in {"container_hash", "wave_hash", "stream_id"} else v)
                    for k, v in t.items() if k != "awc"} for t in tracks],
        "required_next_gates": [
            "replace the base config entries in a copy through an RPF9 writer; do not install loose .rel files",
            "register and mount the new nested pack; a file named core.radiostation.konchelga_fm.rpf is not itself registration",
            "add exact new bank records to BankSizes or prove the target banks are streamed/unlisted",
            "verify all existing stations and tracks against the pre-build catalog",
            "run the gated loader/read tests before any in-game playback test",
        ],
    }
    write_json(out / "readback.json", report)

    # Concrete, reviewable BankSizes candidates. They are deliberately not patched into
    # schema 26: whether this target accepts streamed/unlisted banks is a separate gate.
    candidates: list[dict[str, Any]] = []
    candidate_bytes = bytearray()
    seen_banks: set[int] = set()
    for t in tracks:
        if t["container_hash"] in seen_banks:
            continue
        seen_banks.add(t["container_hash"])
        raw = Path(t["awc"]).read_bytes()
        flags = u32(raw, 4)
        header_len = u32(raw, 12)
        loaded = u32(raw, 16) if flags & 0x00400000 else len(raw)
        if loaded <= 0 or loaded > len(raw):
            raise NativeError(f"{t['awc']}: invalid loaded size {loaded} for BankSizes candidate")
        aligned_header = (header_len + 0x7FF) & ~0x7FF
        pack_hash = joaat(pack)
        words = [t["container_hash"], len(raw), loaded, aligned_header, pack_hash, 4]
        record = b"".join(p32(x) for x in words)
        candidate_bytes.extend(record)
        candidates.append({
            "container_name": t["container_name"],
            "container_hash": f"0x{t['container_hash']:08x}",
            "size": len(raw), "loaded": loaded, "aligned_header": aligned_header,
            "pack_hash": f"0x{pack_hash:08x}", "tail": 4,
            "record_hex": record.hex(), "applied": False,
            "evidence": "candidate only; target bank class and mount behavior not proven",
        })
    atomic_write(out / "bank_sizes_candidates.bin", bytes(candidate_bytes))
    mount_plan = {
        "status": "UNPROVEN / NOT AN INSTALLABLE MOUNT PATCH",
        "parent_archive": "audio.rpf",
        "nested_pack_path": f"sfx/{pack}.rpf",
        "new_pack_contents": sorted({f"{t['bank']}.awc" for t in tracks}),
        "config_outputs": [
            "core.metadata.rpf/config/music_common.dat86.rel",
            "core.metadata.rpf/config/sounds_common.dat166.rel",
        ],
        "registration_surfaces_to_test": [
            "audio mount-list text (the resource beginning BaseCommon: in the supplied carve)",
            "audio pack-list text (the resource beginning core.ambience. in the supplied carve)",
            "outer audio.rpf table-of-contents entry for the new nested RPF",
        ],
        "bank_size_candidates": candidates,
        "negative_control": "pack bytes present but registration absent must produce no new-pack read; registration present must produce a logged read before playback testing",
    }
    write_json(out / "mount-plan.json", mount_plan)
    print(json.dumps(report["outputs"], indent=2))
    print(f"Wrote {out / 'readback.json'}")
    print("Mount remains UNPROVEN; no game files were modified.")
    return 0


def cmd_readback(args: argparse.Namespace) -> int:
    cfg_path = Path(args.manifest).resolve()
    cfg = read_json(cfg_path)
    tracks = collect_tracks(cfg, cfg_path.parent)
    music = Meta.load(Path(args.music))
    sounds = Meta.load(Path(args.sounds))
    music_base = Meta.load(Path(args.music_base)) if args.music_base else None
    verify_graph(music, sounds, cfg, tracks,
                 base_ext_count=len(music_base.ext) if music_base else None,
                 sounds_layout=args.sounds_layout)
    if music_base:
        prove_original_objects_unchanged(music_base, music.raw)
    if args.sounds_base:
        prove_original_objects_unchanged(Meta.load(Path(args.sounds_base)), sounds.raw)
    print(json.dumps({
        "result": "PASS",
        "station": cfg["station"].get("display_name", "KONCHELGA FM"),
        "tracks_verified": len(tracks),
        "music_sha256": sha256(music.raw),
        "sounds_sha256": sha256(sounds.raw),
        "mount_status": "not tested by this command",
    }, indent=2))
    return 0


def _page_list(report: Any) -> list[dict[str, Any]]:
    pages = report.get("pages") if isinstance(report, dict) else report
    if not isinstance(pages, list) or not all(isinstance(p, dict) for p in pages):
        raise NativeError("audio_config_report.json has no page object list")
    return pages


def _field(page: dict[str, Any], names: tuple[str, ...]) -> Any | None:
    for name in names:
        if name in page:
            return page[name]
    return None


def _int_field(page: dict[str, Any], names: tuple[str, ...]) -> int | None:
    value = _field(page, names)
    if value is None:
        return None
    return int(value, 0) if isinstance(value, str) else int(value)


def verify_page_report(report: Any, blob: bytes, region: bytes | None) -> dict[str, Any]:
    pages = _page_list(report)
    if len(pages) != 835:
        raise NativeError(f"page report contains {len(pages)} pages, expected 835")
    cursor = 0
    hashes_checked = 0
    inflated_checked = 0
    previous_offset = -1
    region_view = memoryview(region) if region is not None else None
    for i, page in enumerate(pages):
        size = _int_field(page, ("uncompressed_size", "output_size", "usize", "inflated_size", "size_out", "out_size", "decompressed_size"))
        if size is None or size <= 0 or cursor + size > len(blob):
            raise NativeError(f"page {i}: missing/invalid uncompressed size")
        chunk = blob[cursor:cursor + size]
        expected_hash = _field(page, ("sha256", "output_sha256", "inflated_sha256", "out_sha256", "hash"))
        if expected_hash is not None:
            normalized = str(expected_hash).lower().removeprefix("sha256:")
            if normalized != sha256(chunk):
                raise NativeError(f"page {i}: output SHA-256 mismatch")
            hashes_checked += 1
        offset = _int_field(page, ("offset", "raw_offset", "rpf_offset", "archive_offset", "compressed_offset"))
        if offset is not None:
            if offset < previous_offset:
                raise NativeError(f"page {i}: raw offsets are not monotonic")
            previous_offset = offset
        if region is not None:
            if offset is None:
                raise NativeError(f"page {i}: raw region supplied but page has no offset")
            errors: list[str] = []
            inflated: bytes | None = None
            # Reports in the wild use either region-relative or RPF-absolute offsets.
            for candidate in dict.fromkeys((offset, offset - 0x1350)):
                if candidate < 0 or candidate >= len(region):
                    continue
                try:
                    dec = zlib.decompressobj()
                    assert region_view is not None
                    produced = dec.decompress(region_view[candidate:], size + 1)
                    produced += dec.flush()
                    if dec.eof and produced == chunk:
                        inflated = produced
                        break
                    errors.append(f"0x{candidate:x}: eof={dec.eof}, {len(produced)} output bytes")
                except zlib.error as e:
                    errors.append(f"0x{candidate:x}: {e}")
            if inflated is None:
                raise NativeError(f"page {i}: zlib read-back failed ({'; '.join(errors)})")
            inflated_checked += 1
        cursor += size
    if cursor != len(blob):
        raise NativeError(f"page sizes reconstruct {cursor} bytes, blob has {len(blob)}")
    return {
        "pages": len(pages), "page_hashes_checked": hashes_checked,
        "zlib_pages_inflated_and_matched": inflated_checked,
        "concatenation_exact": True, "raw_region_supplied": region is not None,
    }


def cmd_verify_blob(args: argparse.Namespace) -> int:
    path = Path(args.blob)
    raw = path.read_bytes()
    actual = sha256(raw)
    expected = args.sha256 or EXPECTED_BLOB_SHA256
    result = {
        "path": str(path), "bytes": len(raw), "sha256": actual,
        "expected_sha256": expected, "hash_match": actual.lower() == expected.lower(),
        "size_match": len(raw) == args.size,
        "resources": [],
    }
    if not result["hash_match"] or not result["size_match"]:
        write_json(Path(args.out), result)
        raise NativeError(f"blob identity mismatch; report written to {args.out}")
    if args.report:
        region = Path(args.region).read_bytes() if args.region else None
        result["page_report"] = verify_page_report(read_json(Path(args.report)), raw, region)
    elif args.region:
        raise NativeError("--region requires --report so page offsets can be interpreted")
    pos = 0
    for i in range(1_000_000):
        if pos + 12 > len(raw):
            break
        schema = u32(raw, pos)
        data_len = u32(raw, pos + 4)
        if schema in {18, 20, 25, 26, 41, 61, 86, 166, 581} and data_len >= 4 and pos + 8 + data_len <= len(raw) and u32(raw, pos + 8) == MAGIC:
            try:
                meta = Meta(raw[pos:], f"blob+0x{pos:x}")
                result["resources"].append({
                    "offset": f"0x{pos:x}", "schema": schema, "data_len": data_len,
                    "objects": len(meta.objects), "index_end": f"0x{pos + meta.index_end:x}",
                    "schema86_exact_length": len(raw) - pos if schema == SCHEMA_MUSIC else None,
                })
                if schema == SCHEMA_MUSIC:
                    pos += len(raw) - pos
                    continue
            except NativeError:
                pass
        pos += 1
    result["note"] = "Candidate scan is diagnostic, not file-boundary proof. Use page report or real RPF entries for extraction."
    write_json(Path(args.out), result)
    print(json.dumps(result, indent=2))
    return 0


def make_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    h = sub.add_parser("hash", help="compute full JOAAT and low-29-bit stream ID")
    h.add_argument("names", nargs="+")
    h.set_defaults(fn=cmd_hash)
    b = sub.add_parser("build", help="append KONCHELGA objects and read them back")
    b.add_argument("--manifest", required=True)
    b.add_argument("--music", required=True, help="unmodified standalone schema-86 Music resource")
    b.add_argument("--sounds", required=True, help="unmodified standalone schema-166 Sounds resource")
    b.add_argument("--music-sha256")
    b.add_argument("--sounds-sha256")
    b.add_argument("--out", required=True)
    b.add_argument("--force", action="store_true")
    b.add_argument("--sounds-from", help="reuse an existing built sounds resource unchanged (isolated experiment)")
    b.add_argument("--sounds-layout", choices=("stock", "v09"), default="stock",
                   help="read-back sound-leaf layout (v09 = legacy leaves kept unchanged in --sounds-from)")
    b.set_defaults(fn=cmd_build)
    r = sub.add_parser("readback", help="independently traverse a built station and optionally prove preservation")
    r.add_argument("--manifest", required=True)
    r.add_argument("--music", required=True, help="built schema-86 output")
    r.add_argument("--sounds", required=True, help="built schema-166 output")
    r.add_argument("--music-base", help="optional original schema-86 input")
    r.add_argument("--sounds-base", help="optional original schema-166 input")
    r.add_argument("--sounds-layout", choices=("stock", "v09"), default="stock",
                   help="sound-leaf layout to verify (v09 = legacy leaves kept unchanged)")
    r.set_defaults(fn=cmd_readback)
    q = sub.add_parser("patch-v0190", help="session 43: class-14 registration + music-only slots")
    q.add_argument("--music", required=True, help="built v0.18 schema-86 resource")
    q.add_argument("--out", required=True)
    q.add_argument("--report")
    q.add_argument("--station-label", default="radio_konchelga_fm")
    q.add_argument("--tracklist-label", default="konchelga_fm_music_tracklist")
    q.add_argument("--keep-class30", action="store_true",
                   help="keep the copied class-30 reference (default: clear it to force music)")
    q.set_defaults(fn=cmd_patch_v0190)
    q2 = sub.add_parser("patch-v0220",
                        help="session 46: flip our TL byte1 0x05 -> 0x04 so wrapper_enum includes it")
    q2.add_argument("--music", required=True, help="built v0.20/v0.21 schema-86 resource (TL byte1=0x05)")
    q2.add_argument("--out", required=True)
    q2.add_argument("--report")
    q2.add_argument("--station-label", default="radio_konchelga_fm")
    q2.add_argument("--tracklist-label", default="konchelga_fm_music_tracklist")
    q2.set_defaults(fn=cmd_patch_v0220)
    v = sub.add_parser("verify-blob", help="verify supplied blob identity and list diagnostic resource candidates")
    v.add_argument("--blob", required=True)
    v.add_argument("--sha256")
    v.add_argument("--size", type=int, default=EXPECTED_BLOB_SIZE)
    v.add_argument("--report", help="audio_config_report.json; require and verify all 835 pages")
    v.add_argument("--region", help="raw/audio_config_region.bin; inflate each reported page offset")
    v.add_argument("--out", required=True)
    v.set_defaults(fn=cmd_verify_blob)
    return p


def intern_ids(keys):
    """Runtime container ids: 0,1,2,... in order of first appearance of a distinct key."""
    seen = {}
    for k in keys:
        if k not in seen:
            seen[k] = len(seen)
    return seen


def reloc_keys(raw):
    """Container keys referenced by the leaf.bank relocation list (tail array at offset 4)."""
    m = Meta(raw)
    ref, _ = sound_ref_table(m)
    tail = m.tail
    tables = {}
    q = 0
    while q < len(tail):
        n = struct.unpack_from('<I', tail, q)[0]
        if q == ref:
            q += 4 + 8 * n
        else:
            tables[q] = list(struct.unpack_from(f'<{n}I', tail, q + 4))
            q += 4 + 4 * n
        if q >= len(tail):
            break
    return [struct.unpack_from('<I', raw, v)[0] for v in tables[4]]


def main(argv: list[str] | None = None) -> int:
    try:
        args = make_parser().parse_args(argv)
        return int(args.fn(args))
    except NativeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
