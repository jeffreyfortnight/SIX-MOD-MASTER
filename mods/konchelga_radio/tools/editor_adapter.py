#!/usr/bin/env python3
"""SIX Radio Editor adapter — stage 1: manifest validation + identity plan + collision checks.

Input is the source archive produced by SIX Radio Editor 0.1.0 (ui/six-radio-editor):
  station.json    schema "six.radio.source/1", mode "add", name <= 36 chars, icon "icon.png"
  icon.png        768x768 PNG
  audio/NNN.<ext> tracks in playback order (mp3|wav|flac|ogg|m4a|opus|aac), audio not re-encoded

This stage is read-only and offline (no game run, no writes outside --json):
  validate  strict check of archive layout, manifest fields, editor limits, PNG header, audio entries
  plan      validate + derive the deterministic game identity (labels, hashes, trackids) + check every
            derived identifier for collisions against the current staging layer (default
            work/session117/staging-v0.47.0 = stock + POSHLAYA MOLLY + MOBLAND)

NOT in stage 1 (stage 2, after run 61 and the own .rpf pack instead of the flash_fm.rpf host):
  AWC encode (Opus CBR 256k / 20 ms, 640 B packets, -10.3 LUFS), music/sounds metadata objects,
  BankSizes rows, radiostationmetadata.zmt, icon into ttdb_ui.ttpf, 13-locale labels, staging/install.

Naming contract (identical to the hand-built stations; golden-checked against MOBLAND in tests):
  slug                  ascii lowercase slug of the station name (Cyrillic transliterated), <= 20 chars
  station label         radio_<slug>; hash = joaat(label); name64 = murmur3 x64_128 low64(lower(label))
  tracklist label       <slug>_music_tracklist; hash = joaat(label)
  per track i           track_slug = slug(title) (<= 24 chars, word boundary, duplicates get _2..) or track_NN
    stream              <slug>_<track_slug>; wave hash = joaat(stream) (AWC cid = low 29 bits)
    container           joaat("core.radiostation.flash_fm/" + stream)   [temporary host; own pack later]
    table1 name         Core.RadioStation.flash_fm\\<stream>
    labels              <slug>_track_<track_slug>, <slug>_tag_<track_slug>, <slug>_sound_<track_slug>
    hashes              track = joaat(track label)
                        title = joaat(title.strip().upper())
                        tag   = joaat(tag label); tag text = artist.strip().upper()
                        sound = joaat(sound label)
                        leaf  = joaat(sound label + "__wave")
                        rtt   = joaat("RTT_%08X" % sound), rtb = joaat("RTB_%08X" % sound)
    label keys          joaat("<trackid>S") / joaat("<trackid>A") -> trackid.zldbmt + global.zldbmt
    title/station keys  title hash and station hash -> global.zldbmt, all 13 locales
  trackid               smallest free numbers in 1001..15102; free = S and A keys absent from
                        trackid.zldbmt AND global.zldbmt of all 13 locales (stock + ours)

Exit codes: 0 = ok; 1 = validation or collision errors; 2 = usage / I/O / registry unavailable.
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import unicodedata
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO = MOD.parents[1]
WORK = REPO / "work"
sys.path.insert(0, str(HERE))
import native_author as na  # noqa: E402

ADAPTER_VERSION = "six-radio-editor-adapter/1-stage1"
SCHEMA = "six.radio.source/1"
MODE_ADD = "add"
MANIFEST_NAME = "station.json"
ICON_NAME = "icon.png"
ICON_SIDE = 768

# Limits mirror SIX Radio Editor 0.1.0 (ui/six-radio-editor/src/studio.ts restore(), README "Работа").
LIMITS = {
    "manifest_bytes": 2_000_000,     # station.json <= 2 MB
    "icon_bytes": 8_000_000,         # icon.png <= 8 MB
    "audio_bytes": 500_000_000,      # one audio file <= 500 MB
    "tracks": 5000,                  # tracks.length <= 5000
    "title_chars": 120,              # title.slice(0, 120)
    "artist_chars": 100,             # artist.slice(0, 100)
    "name_chars": 36,                # name.trim().slice(0, 36)
    "station_id_chars": 128,
    "source_chars": 255,
    "large_station_bytes": 512_000_000,  # warning only: layer/install time grows with AWC bytes
}

AUDIO_EXTS = ("mp3", "wav", "flac", "ogg", "m4a", "opus", "aac")
TRACK_PATH_RE = re.compile(r"^audio/\d+\.(mp3|wav|flac|ogg|m4a|opus|aac)$")
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")

# Stock resource names inside audio.rpf/core.metadata.rpf/ (stable across our layers).
MUSIC_RES = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
SOUNDS_RES = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
BANK_RES = "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"
CLASS14_HASH = 0x14DA885C

TRACKID_MIN = 1001
TRACKID_MAX = 15102

# Current verified layer (session 117, v0.47.0). Override with --staging for a newer layer.
DEFAULT_STAGING = WORK / "session117/staging-v0.47.0"

# Temporary AWC host used by v0.43.0..v0.47.0; the own .rpf pack is a later stage.
AWC_HOST = "core.radiostation.flash_fm"
TABLE1_PREFIX = "Core.RadioStation.flash_fm\\"

STAGE2_NOT_IMPLEMENTED = (
    "AWC encode (Opus CBR 256k/20 ms 640 B, -10.3 LUFS, MK_TRACKID), music/sounds metadata objects, "
    "BankSizes rows, radiostationmetadata.zmt, icon into ttdb_ui.ttpf, 13-locale label merge, "
    "staging build + install/rollback"
)


class AdapterError(RuntimeError):
    """Unrecoverable input or environment problem (reported as an error issue)."""


# --------------------------------------------------------------------------- report
@dataclass(frozen=True)
class Issue:
    level: str  # "error" | "warning" | "info"
    code: str
    message: str
    where: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"level": self.level, "code": self.code, "message": self.message}
        if self.where is not None:
            d["where"] = self.where
        return d


class Report:
    def __init__(self) -> None:
        self.issues: list[Issue] = []

    def error(self, code: str, message: str, where: str | None = None) -> None:
        self.issues.append(Issue("error", code, message, where))

    def warn(self, code: str, message: str, where: str | None = None) -> None:
        self.issues.append(Issue("warning", code, message, where))

    def info(self, code: str, message: str, where: str | None = None) -> None:
        self.issues.append(Issue("info", code, message, where))

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.level == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.level == "warning"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def extend(self, other: "Report") -> None:
        self.issues.extend(other.issues)

    def to_list(self) -> list[dict[str, Any]]:
        return [i.to_dict() for i in self.issues]


# --------------------------------------------------------------------------- archive
class SourceArchive:
    """Read-only view over the editor ZIP or an extracted station folder."""

    def __init__(self, path: Path, report: Report):
        self.path = path
        self._zf: zipfile.ZipFile | None = None
        self._files: dict[str, Path] = {}
        self._sizes: dict[str, int] = {}
        self._names: list[str] = []
        self.open_error: str | None = None
        if path.is_dir():
            for p in sorted(path.rglob("*")):
                if p.is_dir():
                    continue
                rel = p.relative_to(path).as_posix()
                if p.is_symlink() or not p.is_file():
                    report.error("bad_entry", f"unsupported entry (symlink or special file): {rel}", rel)
                    continue
                self._files[rel] = p
                self._sizes[rel] = p.stat().st_size
                self._names.append(rel)
        elif path.is_file():
            try:
                self._zf = zipfile.ZipFile(path)
            except (zipfile.BadZipFile, OSError) as e:
                self.open_error = f"not a readable ZIP archive: {e}"
                return
            seen: set[str] = set()
            for info in self._zf.infolist():
                name = info.filename
                if name in seen:
                    report.error("dup_entry", f"duplicate archive entry: {name}", name)
                    continue
                seen.add(name)
                if info.is_dir():
                    report.error("bad_entry", f"directory entry in archive: {name}", name)
                    continue
                if "\\" in name:
                    report.error("bad_entry", f"backslash in archive entry name: {name}", name)
                    continue
                if info.flag_bits & 0x1:
                    report.error("encrypted_entry", f"encrypted archive entry: {name}", name)
                    continue
                if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                    report.error("bad_compression", f"unsupported compression in entry: {name}", name)
                    continue
                self._sizes[name] = info.file_size
                self._names.append(name)
        else:
            self.open_error = f"no such file or folder: {path}"

    def names(self) -> list[str]:
        return list(self._names)

    def has(self, name: str) -> bool:
        return name in self._sizes

    def size(self, name: str) -> int:
        return self._sizes[name]

    def read(self, name: str, limit: int) -> bytes:
        if name not in self._sizes:
            raise AdapterError(f"missing entry: {name}")
        if self._sizes[name] > limit:
            raise AdapterError(f"entry {name} is {self._sizes[name]} bytes, limit is {limit}")
        if self._zf is not None:
            try:
                with self._zf.open(self._zf.getinfo(name)) as f:
                    data = f.read(limit + 1)
            except (zipfile.BadZipFile, OSError, RuntimeError, KeyError) as e:
                raise AdapterError(f"cannot read {name}: {e}") from e
            if len(data) > limit:
                raise AdapterError(f"entry {name} exceeds {limit} bytes when read")
            if len(data) != self._sizes[name]:
                raise AdapterError(f"entry {name} size mismatch ({len(data)} != header {self._sizes[name]})")
            return data
        try:
            return self._files[name].read_bytes()
        except OSError as e:
            raise AdapterError(f"cannot read {name}: {e}") from e

    def verify_deep(self, name: str, report: Report) -> None:
        """Stream the whole entry to verify CRC/size without holding big audio in memory."""
        if name not in self._sizes:
            return
        if self._zf is not None:
            try:
                total = 0
                with self._zf.open(self._zf.getinfo(name)) as f:
                    while True:
                        chunk = f.read(1 << 20)
                        if not chunk:
                            break
                        total += len(chunk)
            except (zipfile.BadZipFile, OSError, RuntimeError, KeyError) as e:
                report.error("crc_error", f"deep check failed for {name}: {e}", name)
                return
            if total != self._sizes[name]:
                report.error("size_mismatch", f"deep check size mismatch for {name}: {total} != {self._sizes[name]}", name)
        else:
            try:
                if self._files[name].stat().st_size != self._sizes[name]:
                    report.error("size_mismatch", f"file size changed while validating: {name}", name)
            except OSError as e:
                report.error("crc_error", f"deep check failed for {name}: {e}", name)

    def close(self) -> None:
        if self._zf is not None:
            self._zf.close()
            self._zf = None


# --------------------------------------------------------------------------- validation
def png_header(data: bytes) -> tuple[int, int, int, int] | None:
    """Return (width, height, bit_depth, color_type) of a PNG, or None if it is not a PNG."""
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    w, h = struct.unpack(">II", data[16:24])
    return w, h, data[24], data[25]


def _text_field(value: Any, where: str, report: Report, code: str, limit: int) -> str | None:
    if not isinstance(value, str):
        report.error(code + "_type", f"{where} must be a string", where)
        return None
    s = value.strip()
    if not s:
        report.error(code + "_empty", f"{where} must not be empty", where)
        return None
    if len(s) > limit:
        report.error(code + "_long", f"{where} is {len(s)} chars, limit is {limit}", where)
        return None
    if CONTROL_RE.search(s):
        report.error(code + "_ctrl", f"{where} contains control characters", where)
        return None
    if s != value:
        report.warn("trimmed", f"{where} had leading/trailing whitespace (trimmed)", where)
    return s


def validate_source(path: Path, *, deep: bool = False) -> tuple[dict[str, Any] | None, Report]:
    """Validate an editor source archive. Returns (normalized manifest or None, report)."""
    report = Report()
    path = Path(path)
    arc = SourceArchive(path, report)
    try:
        if arc.open_error:
            report.error("archive", arc.open_error, str(path))
            return None, report
        names = arc.names()
        referenced: set[str] = set()

        # ---- manifest ---------------------------------------------------------
        data: Any = None
        if not arc.has(MANIFEST_NAME):
            report.error("manifest_missing", f"{MANIFEST_NAME} is missing from the archive", MANIFEST_NAME)
        else:
            try:
                raw = arc.read(MANIFEST_NAME, LIMITS["manifest_bytes"])
            except AdapterError as e:
                report.error("manifest_unreadable", str(e), MANIFEST_NAME)
            else:
                try:
                    data = json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as e:
                    report.error("manifest_json", f"{MANIFEST_NAME} is not valid UTF-8 JSON: {e}", MANIFEST_NAME)
        if data is not None and not isinstance(data, dict):
            report.error("manifest_shape", f"{MANIFEST_NAME} must be a JSON object", MANIFEST_NAME)
            data = None
        if data is None:
            return None, report

        if data.get("schema") != SCHEMA:
            report.error("schema", f"schema must be {SCHEMA!r}, got {data.get('schema')!r}", "schema")
        if data.get("mode") != MODE_ADD:
            report.error("mode", f"mode must be {MODE_ADD!r} (adding a new station), got {data.get('mode')!r}", "mode")

        station_id = _text_field(data.get("stationId"), "stationId", report, "stationId", LIMITS["station_id_chars"])
        name = _text_field(data.get("name"), "name", report, "name", LIMITS["name_chars"])

        if data.get("icon") != ICON_NAME:
            report.error("icon_field", f"icon must be {ICON_NAME!r}, got {data.get('icon')!r}", "icon")

        # ---- icon -------------------------------------------------------------
        icon_info: dict[str, int] | None = None
        if not arc.has(ICON_NAME):
            report.error("icon_missing", f"{ICON_NAME} is missing from the archive", ICON_NAME)
        else:
            try:
                icon_raw = arc.read(ICON_NAME, LIMITS["icon_bytes"])
            except AdapterError as e:
                report.error("icon_unreadable", str(e), ICON_NAME)
            else:
                hdr = png_header(icon_raw)
                if hdr is None:
                    report.error("icon_png", f"{ICON_NAME} is not a PNG file", ICON_NAME)
                else:
                    w, h, depth, ctype = hdr
                    if (w, h) != (ICON_SIDE, ICON_SIDE):
                        report.error("icon_size", f"{ICON_NAME} must be {ICON_SIDE}x{ICON_SIDE}, got {w}x{h}", ICON_NAME)
                    if (depth, ctype) not in ((8, 6), (8, 2)):
                        report.warn("icon_format", f"{ICON_NAME} is not 8-bit RGB/RGBA PNG (depth={depth}, color_type={ctype}); "
                                    "stage 2 will convert it", ICON_NAME)
                    icon_info = {"width": w, "height": h, "bit_depth": depth, "color_type": ctype, "bytes": len(icon_raw)}

        # ---- tracks -----------------------------------------------------------
        raw_tracks = data.get("tracks")
        tracks_out: list[dict[str, Any]] = []
        if not isinstance(raw_tracks, list):
            report.error("tracks_type", "tracks must be an array", "tracks")
            raw_tracks = []
        elif not raw_tracks:
            report.error("tracks_empty", "tracks must contain at least one track", "tracks")
        elif len(raw_tracks) > LIMITS["tracks"]:
            report.error("tracks_limit", f"{len(raw_tracks)} tracks exceed the editor limit {LIMITS['tracks']}", "tracks")

        seen_ids: set[str] = set()
        seen_paths: set[str] = set()
        total_audio = 0
        for i, t in enumerate(raw_tracks):
            w = f"tracks[{i}]"
            if not isinstance(t, dict):
                report.error("track_shape", f"{w} must be an object", w)
                continue
            ok_before = len(report.errors)
            tid = _text_field(t.get("id"), w + ".id", report, "track_id", LIMITS["station_id_chars"])
            if tid is not None:
                if tid in seen_ids:
                    report.error("track_id_dup", f"{w}.id duplicates an earlier track id: {tid!r}", w + ".id")
                seen_ids.add(tid)
            title = _text_field(t.get("title"), w + ".title", report, "track_title", LIMITS["title_chars"])
            artist = _text_field(t.get("artist"), w + ".artist", report, "track_artist", LIMITS["artist_chars"])
            dur = t.get("durationMs")
            if isinstance(dur, bool) or not isinstance(dur, int) or dur <= 0:
                report.error("track_duration", f"{w}.durationMs must be a positive integer, got {dur!r}", w + ".durationMs")
                dur = None
            tpath = t.get("path")
            if not isinstance(tpath, str) or not TRACK_PATH_RE.match(tpath):
                report.error("track_path", f"{w}.path must match audio/<digits>.<{'|'.join(AUDIO_EXTS)}>, got {tpath!r}", w + ".path")
                tpath = None
            else:
                if tpath in seen_paths:
                    report.error("track_path_dup", f"{w}.path duplicates an earlier track path: {tpath}", w + ".path")
                seen_paths.add(tpath)
            source = t.get("source")
            if source is not None:
                if not isinstance(source, str):
                    report.error("track_source", f"{w}.source must be a string when present", w + ".source")
                    source = None
                else:
                    source = source.strip()
                    if not source:
                        report.error("track_source", f"{w}.source must not be empty when present", w + ".source")
                        source = None
                    elif len(source) > LIMITS["source_chars"]:
                        report.error("track_source", f"{w}.source is {len(source)} chars, limit is {LIMITS['source_chars']}", w + ".source")
                        source = None
                    elif "/" in source or "\\" in source:
                        report.error("track_source", f"{w}.source must be a file name, not a path: {source!r}", w + ".source")
                        source = None
            size = 0
            if tpath is not None:
                if not arc.has(tpath):
                    report.error("audio_missing", f"{w}.path is not present in the archive: {tpath}", tpath)
                else:
                    referenced.add(tpath)
                    size = arc.size(tpath)
                    if size <= 0:
                        report.error("audio_empty", f"audio entry is empty: {tpath}", tpath)
                    elif size > LIMITS["audio_bytes"]:
                        report.error("audio_limit", f"audio entry {tpath} is {size} bytes, limit is {LIMITS['audio_bytes']}", tpath)
                    total_audio += max(size, 0)
            if len(report.errors) == ok_before and tid and title and artist and dur and tpath:
                tracks_out.append({
                    "index": len(tracks_out) + 1, "id": tid, "title": title, "artist": artist,
                    "durationMs": dur, "path": tpath, "source": source, "size": size,
                })

        # ---- archive layout ---------------------------------------------------
        for nm in names:
            if nm in (MANIFEST_NAME, ICON_NAME):
                continue
            if TRACK_PATH_RE.match(nm):
                if nm not in referenced:
                    report.error("audio_unreferenced", f"audio entry is not referenced by {MANIFEST_NAME}: {nm}", nm)
                continue
            report.error("entry_unexpected", f"unexpected archive entry (editor archives contain only "
                         f"{MANIFEST_NAME}, {ICON_NAME}, audio/NNN.<ext>): {nm}", nm)

        # ---- warnings ---------------------------------------------------------
        by_pair: dict[tuple[str, str], int] = {}
        by_src: dict[tuple[str, int], int] = {}
        for t in tracks_out:
            k = (t["title"].casefold(), t["artist"].casefold())
            if k in by_pair:
                report.warn("dup_title_artist", f"tracks {by_pair[k]} and {t['index']} share title and artist "
                            f"({t['title']!r} / {t['artist']!r})", f"tracks[{t['index'] - 1}]")
            else:
                by_pair[k] = t["index"]
            if t["source"]:
                k2 = (t["source"].casefold(), t["size"])
                if k2 in by_src:
                    report.warn("dup_source_size", f"tracks {by_src[k2]} and {t['index']} have the same source name "
                                f"and size ({t['source']}, {t['size']} B) — the editor would treat them as duplicates",
                                f"tracks[{t['index'] - 1}]")
                else:
                    by_src[k2] = t["index"]
        if total_audio > LIMITS["large_station_bytes"]:
            report.warn("large_station", f"total audio {total_audio / 1e6:.1f} MB is above "
                        f"{LIMITS['large_station_bytes'] / 1e6:.0f} MB: staging/install time grows with AWC bytes")

        # ---- deep CRC check ---------------------------------------------------
        if deep:
            for nm in sorted(referenced):
                arc.verify_deep(nm, report)

        if not report.ok:
            return None, report
        return {
            "schema": SCHEMA, "stationId": station_id, "name": name, "icon": ICON_NAME,
            "tracks": tracks_out, "total_audio_bytes": total_audio, "icon_info": icon_info,
        }, report
    finally:
        arc.close()


# --------------------------------------------------------------------------- identity
_TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z",
    "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "і": "i", "ї": "yi", "є": "ye", "ґ": "g", "ў": "u",
}


def hx(v: int) -> str:
    return f"0x{v:08X}"


def hx64(v: int) -> str:
    return f"0x{v:016X}"


def slugify(text: str, max_len: int) -> str:
    """ASCII lowercase slug: Cyrillic transliterated, other letters NFKD-folded, runs -> '_'.

    Over max_len the slug is cut at a word boundary when possible (never mid-word unless the
    first word alone is too long).
    """
    parts: list[str] = []
    for ch in text.lower():
        if ch in _TRANSLIT:
            parts.append(_TRANSLIT[ch])
        elif ch.isascii() and ch.isalnum():
            parts.append(ch)
        else:
            folded = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode("ascii")
            parts.append(folded.lower() if folded and folded.isalnum() else "_")
    s = re.sub(r"[^a-z0-9]+", "_", "".join(parts)).strip("_")
    if len(s) <= max_len:
        return s
    acc = ""
    for word in s.split("_"):
        cand = word if not acc else acc + "_" + word
        if len(cand) > max_len:
            break
        acc = cand
    return acc or s[:max_len].rstrip("_")


def assign_track_slugs(titles: list[str]) -> list[str]:
    """Per-track slug from the title (<= 24 chars, word boundary), deduplicated with _2, _3, ..."""
    used: set[str] = set()
    out: list[str] = []
    for i, title in enumerate(titles, 1):
        base = slugify(title, 24) or f"track_{i:02d}"
        cand = base
        n = 2
        while cand in used:
            suffix = f"_{n}"
            cand = base[: 24 - len(suffix)].rstrip("_") + suffix
            n += 1
        used.add(cand)
        out.append(cand)
    return out


def _rotl64(x: int, r: int) -> int:
    return ((x << r) | (x >> (64 - r))) & 0xFFFFFFFFFFFFFFFF


def _fmix64(k: int) -> int:
    m = 0xFFFFFFFFFFFFFFFF
    k ^= k >> 33
    k = (k * 0xFF51AFD7ED558CCD) & m
    k ^= k >> 33
    k = (k * 0xC4CEB9FE1A85EC53) & m
    k ^= k >> 33
    return k


def name64(s: str) -> int:
    """MurmurHash3 x64_128 low 64 bits, seed 0, of lowercase ASCII (vicerpf core/src/hash.rs)."""
    data = s.lower().encode("ascii")
    c1, c2 = 0x87C37B91114253D5, 0x4CF5AD432745937F
    mask = 0xFFFFFFFFFFFFFFFF
    h1 = h2 = 0
    blocks = len(data) // 16
    for i in range(blocks):
        k1 = int.from_bytes(data[i * 16:i * 16 + 8], "little")
        k2 = int.from_bytes(data[i * 16 + 8:i * 16 + 16], "little")
        h1 ^= (_rotl64((k1 * c1) & mask, 31) * c2) & mask
        h1 = (_rotl64(h1, 27) + h2) & mask
        h1 = (h1 * 5 + 0x52DCE729) & mask
        h2 ^= (_rotl64((k2 * c2) & mask, 33) * c1) & mask
        h2 = (_rotl64(h2, 31) + h1) & mask
        h2 = (h2 * 5 + 0x38495AB5) & mask
    tail = data[blocks * 16:]
    k1 = k2 = 0
    for i, b in enumerate(tail):
        if i < 8:
            k1 |= b << (8 * i)
        else:
            k2 |= b << (8 * (i - 8))
    if len(tail) > 8:
        h2 ^= (_rotl64((k2 * c2) & mask, 33) * c1) & mask
    if tail:
        h1 ^= (_rotl64((k1 * c1) & mask, 31) * c2) & mask
    ln = len(data)
    h1 ^= ln
    h2 ^= ln
    h1 = (h1 + h2) & mask
    h2 = (h2 + h1) & mask
    h1 = _fmix64(h1)
    h2 = _fmix64(h2)
    return (h1 + h2) & mask


def resolve_station(slug: str) -> dict[str, Any]:
    label = f"radio_{slug}"
    tl_label = f"{slug}_music_tracklist"
    return {
        "slug": slug, "label": label, "hash": na.joaat(label),
        "name64": name64(label),
        "tracklist": {"label": tl_label, "hash": na.joaat(tl_label)},
    }


def resolve_track(slug: str, track_slug: str, *, title: str, artist: str, trackid: int, index: int) -> dict[str, Any]:
    stream = f"{slug}_{track_slug}"
    track_label = f"{slug}_track_{track_slug}"
    tag_label = f"{slug}_tag_{track_slug}"
    sound_label = f"{slug}_sound_{track_slug}"
    title_text = title.strip().upper()
    tag_text = artist.strip().upper()
    sound_hash = na.joaat(sound_label)
    rtt_label = f"RTT_{sound_hash:08X}"
    rtb_label = f"RTB_{sound_hash:08X}"
    return {
        "index": index, "track_slug": track_slug, "stream": stream, "trackid": trackid,
        "title": title.strip(), "artist": artist.strip(),
        "title_text": title_text, "tag_text": tag_text,
        "labels": {"track": track_label, "tag": tag_label, "sound": sound_label,
                   "leaf": sound_label + "__wave", "rtt": rtt_label, "rtb": rtb_label},
        "hashes": {
            "track": na.joaat(track_label), "title": na.joaat(title_text), "tag": na.joaat(tag_label),
            "sound": sound_hash, "leaf": na.joaat(sound_label + "__wave"),
            "rtt": na.joaat(rtt_label), "rtb": na.joaat(rtb_label),
            "container": na.joaat(f"{AWC_HOST}/{stream}"), "wave": na.joaat(stream),
        },
        "table1_name": TABLE1_PREFIX + stream,
        "label_keys": {"s": na.joaat(f"{trackid}S"), "a": na.joaat(f"{trackid}A")},
    }


def allocate_trackids(count: int, is_taken: Callable[[int], bool],
                      lo: int = TRACKID_MIN, hi: int = TRACKID_MAX) -> list[int]:
    out: list[int] = []
    for n in range(lo, hi + 1):
        if not is_taken(n):
            out.append(n)
            if len(out) == count:
                return out
    raise AdapterError(f"only {len(out)} free trackids in {lo}..{hi}, need {count}")


# --------------------------------------------------------------------------- registry
class StagingRegistry:
    """Read-only view of identifiers already taken in a Konchelga staging layer (stock + ours)."""

    def __init__(self, staging: Path):
        self.staging = Path(staging)
        try:
            music_raw = (self.staging / MUSIC_RES).read_bytes()
            sounds_raw = (self.staging / SOUNDS_RES).read_bytes()
            bank_raw = (self.staging / BANK_RES).read_bytes()
        except OSError as e:
            raise AdapterError(f"not a readable staging folder ({self.staging}): {e}") from e
        try:
            m = na.Meta(music_raw, "music_common")
            s = na.Meta(sounds_raw, "sounds_common")
            if m.schema != na.SCHEMA_MUSIC or s.schema != na.SCHEMA_SOUNDS:
                raise AdapterError(f"unexpected metadata schemas: music={m.schema}, sounds={s.schema}")
            self.music_objects = len(m.objects)
            self.music_hashes = frozenset(m.by_hash.keys())
            self.music_ext = frozenset(h for h, _ in m.ext)
            self.music_ext_rows = len(m.ext)
            self.sounds_objects = len(s.objects)
            self.sounds_hashes = frozenset(s.by_hash.keys())
            _, sref_rows = na.sound_ref_table(s)
            self.sref_rows = len(sref_rows)
            self.sref_hashes = frozenset(h for h, _ in sref_rows)
            self.raw_sounds = sounds_raw
            self.raw_bank = bank_raw
            self.stations = self._read_stations(m)
            self.table1_names = self._read_table1_names(s)
            self.label_keys, self.trackid_keys, self.global_keys, self.locales = self._read_labels()
        except na.NativeError as e:
            raise AdapterError(f"cannot parse staging metadata: {e}") from e

    @staticmethod
    def _read_stations(m: "na.Meta") -> frozenset[int]:
        if CLASS14_HASH not in m.by_hash:
            raise AdapterError("class-14 station registry object is missing from music_common")
        c14 = m.objects[m.by_hash[CLASS14_HASH]]
        if c14.cls != 14:
            raise AdapterError(f"class-14 object has class {c14.cls}, expected 14")
        count = m.data[c14.off + 5]
        refs = [struct.unpack_from("<I", m.data, c14.off + 8 + 4 * i)[0] for i in range(count)]
        return frozenset(m.ext[r][0] for r in refs)

    @staticmethod
    def _read_table1_names(s: "na.Meta") -> frozenset[str]:
        import build_v0430 as b43  # proven table1 codec (T1_CODEC_KEY + word codec)
        raw = s.raw
        q = 8 + s.data_len
        len0 = struct.unpack_from("<I", raw, q)[0]
        q2 = q + 4 + len0
        len1, cnt1 = struct.unpack_from("<II", raw, q2)
        index_at = q2 + 4 + len1
        if index_at != s.index_at:
            raise AdapterError("sounds_common table1/index boundary mismatch")
        dec = b43._decode_t1(raw[q2 + 8:index_at])
        offs = struct.unpack_from(f"<{cnt1}I", dec, 0)
        strings = dec[cnt1 * 4:]
        names: set[str] = set()
        for i in range(cnt1):
            end = offs[i + 1] if i + 1 < cnt1 else len(strings)
            nm = strings[offs[i]:end].split(b"\x00", 1)[0].decode("ascii", "replace")
            names.add(nm.lower())
        return frozenset(names)

    def _read_labels(self) -> tuple[frozenset[str], frozenset[str], frozenset[str], int]:
        loc_dir = self.staging / "data.rpf/data/lang"
        if not loc_dir.is_dir():
            raise AdapterError(f"labels folder missing: {loc_dir}")
        trackid_union: set[str] = set()
        global_union: set[str] = set()
        locales = 0
        for d in sorted(p for p in loc_dir.iterdir() if p.is_dir()):
            tp, gp = d / "trackid.zldbmt.json", d / "global.zldbmt.json"
            if not tp.is_file() or not gp.is_file():
                raise AdapterError(f"label JSON missing in locale folder {d.name}")
            try:
                trackid_union.update(json.loads(tp.read_text(encoding="utf-8")).keys())
                global_union.update(json.loads(gp.read_text(encoding="utf-8")).keys())
            except (OSError, json.JSONDecodeError, AttributeError) as e:
                raise AdapterError(f"cannot read labels of {d.name}: {e}") from e
            locales += 1
        if locales == 0:
            raise AdapterError("no locale folders found under data.rpf/data/lang")
        return frozenset(trackid_union | global_union), frozenset(trackid_union), frozenset(global_union), locales

    def is_trackid_taken(self, n: int) -> bool:
        return (hx(na.joaat(f"{n}S")) in self.label_keys) or (hx(na.joaat(f"{n}A")) in self.label_keys)


# --------------------------------------------------------------------------- plan + collisions
def check_collisions(identity: dict[str, Any], registry: StagingRegistry) -> Report:
    rep = Report()
    st = identity["station"]
    music = registry.music_hashes | registry.music_ext
    seen_hash: dict[int, str] = {}
    seen_label: dict[str, str] = {}
    seen_trackid: dict[int, str] = {}

    def claim_hash(h: int, what: str) -> None:
        if h in seen_hash:
            rep.error("plan_dup_hash", f"derived hash {hx(h)} repeats inside the plan: {seen_hash[h]} and {what}", what)
        else:
            seen_hash[h] = what

    def claim_label(k: str, what: str) -> None:
        if k in seen_label:
            rep.error("plan_dup_key", f"label key {k} repeats inside the plan: {seen_label[k]} and {what}", what)
        else:
            seen_label[k] = what

    # station + tracklist
    claim_hash(st["hash"], "station")
    claim_label(hx(st["hash"]), "station key")
    if st["hash"] in registry.stations:
        rep.error("station_taken", f"station hash {hx(st['hash'])} ({st['label']}) is already registered in class-14", "station")
    if st["hash"] in music:
        rep.error("station_hash_taken", f"station hash {hx(st['hash'])} already exists in music_common objects/ext", "station")
    if hx(st["hash"]) in registry.label_keys:
        rep.error("station_key_taken", f"station key {hx(st['hash'])} already exists in zldbmt labels", "station")
    tl = st["tracklist"]
    claim_hash(tl["hash"], "tracklist")
    if tl["hash"] in music:
        rep.error("tl_hash_taken", f"tracklist hash {hx(tl['hash'])} ({tl['label']}) already exists in music_common objects/ext", "tracklist")

    for t in identity["tracks"]:
        w = f"track {t['index']}"
        h = t["hashes"]
        for role in ("track", "title", "tag", "rtt", "rtb"):
            claim_hash(h[role], f"{w} {role}")
            if h[role] in music:
                rep.error("music_hash_taken", f"{w}: {role} hash {hx(h[role])} already exists in music_common objects/ext", w)
        for role in ("sound", "leaf"):
            claim_hash(h[role], f"{w} {role}")
            if h[role] in registry.sounds_hashes or h[role] in registry.sref_hashes:
                rep.error("sound_hash_taken", f"{w}: {role} hash {hx(h[role])} already exists in sounds_common", w)
            if h[role] in registry.music_ext:
                rep.error("sound_ext_taken", f"{w}: {role} hash {hx(h[role])} already exists as a music_common ext row", w)
        for role in ("container", "wave"):
            claim_hash(h[role], f"{w} {role}")
            raw4 = struct.pack("<I", h[role])
            if raw4 in registry.raw_sounds or raw4 in registry.raw_bank:
                rep.error(f"{role}_taken", f"{w}: {role} hash {hx(h[role])} already occurs in sounds_common/BankSizes bytes", w)
        if hx(h["title"]) in registry.label_keys:
            rep.error("title_key_taken", f"{w}: title key {hx(h['title'])} already exists in zldbmt labels", w)
        claim_label(hx(h["title"]), f"{w} title key")
        for kind in ("s", "a"):
            k = hx(t["label_keys"][kind])
            claim_label(k, f"{w} {kind} key")
            if k in registry.label_keys:
                rep.error("label_key_taken", f"{w}: {kind.upper()} key {k} (trackid {t['trackid']}) already exists in zldbmt labels", w)
        if t["trackid"] in seen_trackid:
            rep.error("plan_dup_trackid", f"trackid {t['trackid']} repeats inside the plan: {seen_trackid[t['trackid']]} and {w}", w)
        else:
            seen_trackid[t["trackid"]] = w
        if t["table1_name"].lower() in registry.table1_names:
            rep.error("table1_taken", f"{w}: table1 name {t['table1_name']} already exists in sounds_common", w)
    return rep


def plan(manifest: dict[str, Any], registry: StagingRegistry, *,
         trackid_range: tuple[int, int] = (TRACKID_MIN, TRACKID_MAX)) -> tuple[dict[str, Any] | None, Report]:
    """Derive the deterministic identity of a validated manifest and check collisions."""
    report = Report()
    slug = slugify(manifest["name"], 20)
    if not slug:
        report.error("slug", f"cannot derive an ASCII slug from station name {manifest['name']!r}", "name")
        return None, report
    station = resolve_station(slug)
    track_slugs = assign_track_slugs([t["title"] for t in manifest["tracks"]])
    lo, hi = trackid_range
    try:
        trackids = allocate_trackids(len(manifest["tracks"]), registry.is_trackid_taken, lo, hi)
    except AdapterError as e:
        report.error("trackids", str(e), "tracks")
        return None, report
    tracks = [resolve_track(slug, ts, title=t["title"], artist=t["artist"], trackid=tid, index=t["index"])
              for t, ts, tid in zip(manifest["tracks"], track_slugs, trackids)]
    identity = {"station": station, "tracks": tracks}
    report.extend(check_collisions(identity, registry))
    return identity, report


def format_identity(identity: dict[str, Any]) -> dict[str, Any]:
    """JSON-friendly identity (hex strings instead of ints)."""
    st = identity["station"]
    out: dict[str, Any] = {
        "station": {
            "slug": st["slug"], "label": st["label"], "hash": hx(st["hash"]),
            "name64": hx64(st["name64"]), "icon_texture_key": hx64(st["name64"]),
            "tracklist": {"label": st["tracklist"]["label"], "hash": hx(st["tracklist"]["hash"])},
        },
        "tracks": [],
    }
    for t in identity["tracks"]:
        out["tracks"].append({
            "index": t["index"], "title": t["title"], "artist": t["artist"], "trackid": t["trackid"],
            "track_slug": t["track_slug"], "stream": t["stream"],
            "title_text": t["title_text"], "tag_text": t["tag_text"],
            "labels": dict(t["labels"]),
            "hashes": {k: hx(v) for k, v in t["hashes"].items()},
            "table1_name": t["table1_name"],
            "label_keys": {k: hx(v) for k, v in t["label_keys"].items()},
        })
    return out


# --------------------------------------------------------------------------- CLI
def _print_issues(report: Report) -> None:
    for i in report.issues:
        loc = f" [{i.where}]" if i.where else ""
        print(f"  {i.level.upper()} {i.code}{loc}: {i.message}")


def _write_json(path: str | None, payload: dict[str, Any]) -> None:
    if not path:
        return
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_validate(args: argparse.Namespace) -> int:
    manifest, report = validate_source(Path(args.archive), deep=args.deep)
    _print_issues(report)
    if manifest is None:
        print(f"validate: FAIL ({len(report.errors)} errors, {len(report.warnings)} warnings)")
        _write_json(args.json, {"ok": False, "command": "validate", "adapter": ADAPTER_VERSION,
                                "archive": str(args.archive), "issues": report.to_list()})
        return 1
    ic = manifest["icon_info"]
    print(f"validate: OK — name={manifest['name']!r} stationId={manifest['stationId']!r} "
          f"tracks={len(manifest['tracks'])} audio={manifest['total_audio_bytes'] / 1e6:.2f} MB "
          f"icon={ic['width']}x{ic['height']} ({len(report.warnings)} warnings)")
    _write_json(args.json, {"ok": True, "command": "validate", "adapter": ADAPTER_VERSION,
                            "archive": str(args.archive), "manifest": manifest, "issues": report.to_list()})
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    manifest, report = validate_source(Path(args.archive), deep=args.deep)
    if manifest is None:
        _print_issues(report)
        print(f"plan: FAIL — validation failed ({len(report.errors)} errors, {len(report.warnings)} warnings)")
        _write_json(args.json, {"ok": False, "command": "plan", "adapter": ADAPTER_VERSION,
                                "archive": str(args.archive), "issues": report.to_list()})
        return 1
    staging = Path(args.staging) if args.staging else DEFAULT_STAGING
    try:
        registry = StagingRegistry(staging)
    except AdapterError as e:
        print(f"plan: FAIL — registry unavailable: {e}")
        _write_json(args.json, {"ok": False, "command": "plan", "adapter": ADAPTER_VERSION,
                                "archive": str(args.archive), "staging": str(staging),
                                "issues": report.to_list() + [{"level": "error", "code": "registry", "message": str(e)}]})
        return 2
    identity, coll = plan(manifest, registry)
    report.extend(coll)
    _print_issues(report)
    reg = {
        "staging": str(staging), "music_objects": registry.music_objects, "music_ext_rows": registry.music_ext_rows,
        "sounds_objects": registry.sounds_objects, "sref_rows": registry.sref_rows,
        "table1_names": len(registry.table1_names), "stations": len(registry.stations),
        "label_keys": len(registry.label_keys), "trackid_keys": len(registry.trackid_keys),
        "global_keys": len(registry.global_keys), "locales": registry.locales,
    }
    if identity is None or not report.ok:
        print(f"plan: FAIL ({len(report.errors)} errors, {len(report.warnings)} warnings)")
        _write_json(args.json, {"ok": False, "command": "plan", "adapter": ADAPTER_VERSION,
                                "archive": str(args.archive), "staging": str(staging), "manifest": manifest,
                                "identity": format_identity(identity) if identity else None,
                                "registry": reg, "issues": report.to_list()})
        return 1
    st = identity["station"]
    print(f"plan: OK — station {st['label']} {hx(st['hash'])} icon_key {hx64(st['name64'])} "
          f"tracklist {st['tracklist']['label']} {hx(st['tracklist']['hash'])}; "
          f"{len(identity['tracks'])} tracks; registry {staging} "
          f"({len(registry.stations)} stations, {len(registry.label_keys)} label keys, {registry.locales} locales)")
    for t in identity["tracks"]:
        h = t["hashes"]
        print(f"  track {t['index']}: trackid={t['trackid']} stream={t['stream']} "
              f"track={hx(h['track'])} title={hx(h['title'])} tag={hx(h['tag'])} sound={hx(h['sound'])} "
              f"leaf={hx(h['leaf'])} rtt={hx(h['rtt'])} rtb={hx(h['rtb'])} "
              f"container={hx(h['container'])} wave={hx(h['wave'])}")
    print(f"  stage 2 (not implemented): {STAGE2_NOT_IMPLEMENTED}")
    _write_json(args.json, {"ok": True, "command": "plan", "adapter": ADAPTER_VERSION,
                            "archive": str(args.archive), "staging": str(staging), "manifest": manifest,
                            "identity": format_identity(identity), "registry": reg,
                            "issues": report.to_list(), "stage2_not_implemented": STAGE2_NOT_IMPLEMENTED})
    return 0


def make_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="SIX Radio Editor adapter, stage 1: validate station source ZIP and plan game identifiers "
                    "(read-only; stage 2 layer build is not implemented yet).")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("validate", "plan"):
        sp = sub.add_parser(name)
        sp.add_argument("archive", help="source ZIP from SIX Radio Editor (or an extracted station folder)")
        sp.add_argument("--deep", action="store_true", help="stream every audio entry to verify CRC/size")
        sp.add_argument("--json", metavar="PATH", help="write the JSON report to PATH")
        if name == "plan":
            sp.add_argument("--staging", metavar="DIR", help=f"staging layer to check collisions against "
                            f"(default: {DEFAULT_STAGING})")
    return p


def main(argv: list[str] | None = None) -> int:
    args = make_parser().parse_args(argv)
    if args.command == "validate":
        return cmd_validate(args)
    return cmd_plan(args)


if __name__ == "__main__":
    sys.exit(main())
