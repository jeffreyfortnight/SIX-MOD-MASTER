#!/usr/bin/env python3
"""SIX Radio Editor adapter — manifest validation, identity plan, collision checks (stage 1 + 2 planning).

Input is the source archive produced by SIX Radio Editor 0.1.0 (ui/six-radio-editor):
  station.json    schema "six.radio.source/1", mode "add", name <= 36 chars, icon "icon.png",
                  optional nameLocales {locale: name} (13 game locales / aliases),
                  optional keepOriginalLoudness (bool)
  icon.png        768x768 PNG
  audio/NNN.<ext> tracks in playback order (mp3|wav|flac|ogg|m4a|opus|aac), audio not re-encoded

Stage 1 (single station):
  validate        strict check of archive layout, manifest fields, editor limits, PNG header, audio entries
  plan            validate + derive the deterministic game identity (labels, hashes, trackids) + check every
                  derived identifier for collisions against the current staging layer (default
                  work/base-layer-stock = clean GTA VI stock layer, 24 stock wheel stations)

Stage 2 planning (N stations or one multi-station project bundle "six.radio.project/1"):
  validate-project / plan-project
                  validate N station ZIPs/folders, or one project bundle (project.json + stations/<k>/...),
                  plan all stations on one shared registry (stable order-independent track slugs, title
                  object labels <slug>_title_<track_slug>, pinned trackids for rebuilds, WheelPosition
                  = max(< Radio Off 99000) + 1000*k, class-14 u8 limit, wheel-capacity warning beyond the
                  proven 27-station live wheel cap).
  Layer build / verify / install / rollback lives in editor_build.py (not here); this module stays
  read-only and offline (no game run, no writes outside --json).

Naming contract (identical to the hand-built stations; golden-checked against MOBLAND in tests):
  slug                  ascii lowercase slug of the station name (Cyrillic transliterated), <= 20 chars
  station label         radio_<slug>; hash = joaat(label); name64 = murmur3 x64_128 low64(lower(label))
  tracklist label       <slug>_music_tracklist; hash = joaat(label)
  per track i           track_slug = slug(title) (<= 24 chars, word boundary, duplicates get _2..) or track_NN;
                        stage 2: base = slug(title) or trk_<joaat(title) 8hex> for CJK/emoji titles, ties
                        broken by editor track id so playlist reorder never changes the slug
    stream              <slug>_<track_slug>; wave hash = joaat(stream) (AWC cid = low 29 bits)
    container           joaat("core.radiostation.flash_fm/" + stream)   [temporary host; own pack later]
    table1 name         Core.RadioStation.flash_fm\\<stream>
    labels              <slug>_track_<track_slug>, <slug>_tag_<track_slug>, <slug>_sound_<track_slug>
    hashes              track = joaat(track label)
                        title = joaat(title.strip().upper())  [stage 1] /
                                joaat("<slug>_title_<track_slug>")  [stage 2: unique per station track]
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
import os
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
# Optional ready-AWC track entry: manifest has "awcRef" (64 lowercase hex SHA-256 of a ready AWC
# stored in the editor's local imported-AWC store) and path "audio/NNN.awc" (may be omitted from the
# ZIP so bundles stay small; if embedded in the ZIP it is verified by size/SHA at build time).
AWC_REF_PATH_RE = re.compile(r"^audio/\d+\.awc$")
AWC_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
AUDIO_LAYOUT_RE = re.compile(r"^audio/\d+\.(mp3|wav|flac|ogg|m4a|opus|aac|awc)$")
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
_LABEL_HEX_KEY_RE = re.compile(r"^0[xX]([0-9a-fA-F]{1,8})$")


def canon_label_key(k: Any) -> str:
    """Canonical `0xXXXXXXXX` hash key for a zldbmt JSON key (hex string or label name)."""
    ks = str(k)
    m = _LABEL_HEX_KEY_RE.match(ks)
    h = int(m.group(1), 16) if m else (na.joaat(ks) & 0xFFFFFFFF)
    return f"0x{h:08X}"

# Stock resource names inside audio.rpf/core.metadata.rpf/ (stable across our layers).
MUSIC_RES = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
SOUNDS_RES = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
BANK_RES = "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"
CLASS14_HASH = 0x14DA885C

TRACKID_MIN = 1001
TRACKID_MAX = 15102

def _default_staging() -> Path:
    """Base layer location: SIX_BASE_STAGING env -> bundled `<runtime>/base-layer` -> repo clean stock `base-layer-stock`.

    Never falls back to `work/base-layer-v0.47.0` (which contains PM/MOBLAND): a project build must
    start from clean stock so removed/disabled stations leave zero leftovers.
    """
    env = os.environ.get("SIX_BASE_STAGING")
    if env and env.strip():
        p = Path(env.strip()).expanduser()
        return p if p.is_absolute() else (REPO / p)
    bundled = MOD / "base-layer"
    if (bundled / "vicerpf-mod.json").is_file():
        return bundled
    return WORK / "base-layer-stock"


# Clean stock GTA VI radio base (24 stock wheel stations). Override with --staging or SIX_BASE_STAGING.
DEFAULT_STAGING = _default_staging()

# Temporary AWC host used by v0.43.0..v0.47.0; the own .rpf pack is a later stage.
AWC_HOST = "core.radiostation.flash_fm"
TABLE1_PREFIX = "Core.RadioStation.flash_fm\\"

STAGE2_NOTE = (
    "this is the stage-1 single-station plan; for N stations / a project bundle use "
    "validate-project / plan-project, and for the layer build/verify/install/rollback use editor_build.py"
)
STAGE2_ADAPTER_VERSION = "six-radio-editor-adapter/2-stage2"

# ---- stage 2 constants -------------------------------------------------------
PROJECT_SCHEMA = "six.radio.project/1"
PROJECT_MANIFEST_NAME = "project.json"
# Owner requirement: editor icon is a 768x768 PNG. Verified in session 120 on vicerpf:
# `vicerpf mod check`/`mod pack` REJECT a new 768x768 texture in ttdb_ui.ttpf ("none of 768 x 768
# vicerpf reads to take a new one's form from"), whereas 512x512 (the size of the PM and MOBLAND
# icons proven in runs 59-61) is accepted, encoded as a new BC7 texture keyed by name64(label),
# and decodes back to 512x512. Stage 2 therefore stages a Lanczos-downscaled 512x512 PNG.
GAME_ICON_SIDE = 512

LOCALES = (
    "american", "brazilian", "chinesesimp", "chinesetrad", "french", "german",
    "italian", "japanese", "korean", "mexican", "polish", "russian", "spanish",
)
LOCALE_ALIASES = {
    "american": "american", "en": "american", "en-us": "american", "en_us": "american",
    "en-gb": "american", "english": "american",
    "brazilian": "brazilian", "pt": "brazilian", "pt-br": "brazilian", "pt_br": "brazilian",
    "chinesesimp": "chinesesimp", "zh": "chinesesimp", "zh-cn": "chinesesimp", "zh-hans": "chinesesimp",
    "chinesetrad": "chinesetrad", "zh-tw": "chinesetrad", "zh-hant": "chinesetrad", "zh-hk": "chinesetrad",
    "french": "french", "fr": "french", "fr-fr": "french",
    "german": "german", "de": "german", "de-de": "german",
    "italian": "italian", "it": "italian", "it-it": "italian",
    "japanese": "japanese", "ja": "japanese", "ja-jp": "japanese",
    "korean": "korean", "ko": "korean", "ko-kr": "korean",
    "mexican": "mexican", "es-mx": "mexican", "es-419": "mexican",
    "polish": "polish", "pl": "polish", "pl-pl": "polish",
    "russian": "russian", "ru": "russian", "ru-ru": "russian",
    "spanish": "spanish", "es": "spanish", "es-es": "spanish",
}
RADIO_OFF_WHEEL_POS = 99000
CLASS14_MAX_COUNT = 255
STOCK_WHEEL_COUNT = 24
STOCK_CLASS14_COUNT = 141
WHEEL_PROVEN_TOTAL = 27  # session 126: 24 stock + PM + MOBLAND + KONCHELGA = 27 on wheel without logs


def canonical_locale(key: str) -> str | None:
    if not isinstance(key, str):
        return None
    return LOCALE_ALIASES.get(key.strip().lower())


def validate_name_locales(raw: Any, report: Report) -> dict[str, str] | None:
    """Validate optional station name translations for the 13 game locales."""
    if not isinstance(raw, dict):
        report.error("nameLocales_type", "nameLocales must be a JSON object {locale: station name}", "nameLocales")
        return None
    out: dict[str, str] = {}
    seen_alias: dict[str, str] = {}
    for k, v in raw.items():
        loc = canonical_locale(k)
        if loc is None:
            report.error("nameLocales_unknown", f"unknown game locale {k!r} in nameLocales (allowed: {', '.join(LOCALES)})",
                         "nameLocales")
            continue
        if loc in seen_alias:
            report.error("nameLocales_dup", f"nameLocales keys {seen_alias[loc]!r} and {k!r} both map to {loc!r}",
                         "nameLocales")
            continue
        seen_alias[loc] = str(k)
        txt = _text_field(v, f"nameLocales.{k}", report, "nameLocales", LIMITS["name_chars"])
        if txt is not None:
            out[loc] = txt
    return out


def ascii_inline(text: str, max_bytes: int, fallback: str) -> str:
    """ASCII uppercase inline string for class-7 (<=60 B) / class-12 (<=63 B) fixed buffers.

    Cyrillic is transliterated, other letters NFKD-folded to ASCII; full Unicode title/artist
    always go to zldbmt labels (which drive the HUD). Never returns NUL/control bytes.
    """
    def clean(s: str) -> str:
        mapped = "".join(_TRANSLIT.get(ch.lower(), ch) for ch in s)
        folded = unicodedata.normalize("NFKD", mapped).encode("ascii", "ignore").decode("ascii")
        up = folded.upper()
        printable = "".join(ch if 0x20 <= ord(ch) <= 0x7E else " " for ch in up)
        squashed = re.sub(r"\s+", " ", printable).strip()
        cut = squashed.encode("ascii")[:max_bytes].decode("ascii").rstrip()
        return cut

    return clean(text) or clean(fallback) or ("T" if max_bytes == 1 else "X")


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

    def __init__(self, path: Path, report: Report, prefix: str = ""):
        self.path = path
        pfx = prefix.strip("/")
        self._prefix = (pfx + "/") if pfx else ""
        self._zip_names: dict[str, str] = {}  # relative name -> full entry name in zip
        self._zf: zipfile.ZipFile | None = None
        self._files: dict[str, Path] = {}
        self._sizes: dict[str, int] = {}
        self._names: list[str] = []
        self.open_error: str | None = None
        if path.is_dir():
            root = path / pfx if pfx else path
            if pfx and not root.is_dir():
                self.open_error = f"station folder {pfx!r} is missing from {path}"
                return
            for p in sorted(root.rglob("*")):
                if p.is_dir():
                    continue
                rel = p.relative_to(root).as_posix()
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
                full = info.filename
                if "\\" in full or full.startswith("/") or ".." in full.split("/"):
                    report.error("bad_entry", f"unsafe entry name in archive: {full}", full)
                    continue
                if self._prefix and not full.startswith(self._prefix):
                    continue
                name = full[len(self._prefix):]
                if info.is_dir() or full.endswith("/"):
                    # pure directory markers (JSZip / Windows Explorer add these by default) carry no data
                    continue
                if name in seen:
                    report.error("dup_entry", f"duplicate archive entry: {full}", full)
                    continue
                seen.add(name)
                if info.flag_bits & 0x1:
                    report.error("encrypted_entry", f"encrypted archive entry: {full}", full)
                    continue
                if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                    report.error("bad_compression", f"unsupported compression in entry: {name}", name)
                    continue
                self._sizes[name] = info.file_size
                self._names.append(name)
                self._zip_names[name] = full
            if self._prefix and not self._names:
                self.open_error = f"folder {self._prefix.rstrip('/')!r} has no files in archive {path.name}"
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
                with self._zf.open(self._zip_names[name]) as f:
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

    def extract_entry(self, name: str, dst: Path, limit: int) -> int:
        """Stream one entry to `dst` (never loads big audio in memory). Returns bytes written."""
        if name not in self._sizes:
            raise AdapterError(f"missing entry: {name}")
        want = self._sizes[name]
        if want > limit:
            raise AdapterError(f"entry {name} is {want} bytes, limit is {limit}")
        dst = Path(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            if self._zf is not None:
                with self._zf.open(self._zip_names[name]) as f, open(dst, "wb") as out:
                    total = 0
                    while True:
                        chunk = f.read(1 << 20)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > limit or total > want:
                            raise AdapterError(f"entry {name} exceeds declared size/limit while streaming")
                        out.write(chunk)
            else:
                with open(self._files[name], "rb") as f, open(dst, "wb") as out:
                    total = 0
                    while True:
                        chunk = f.read(1 << 20)
                        if not chunk:
                            break
                        total += len(chunk)
                        out.write(chunk)
            if total != want:
                raise AdapterError(f"entry {name} streamed {total} bytes, expected {want}")
            return total
        except (OSError, zipfile.BadZipFile, RuntimeError, KeyError) as e:
            try:
                if dst.exists():
                    dst.unlink()
            except OSError:
                pass
            if isinstance(e, AdapterError):
                raise
            raise AdapterError(f"cannot extract {name}: {e}") from e

    def verify_deep(self, name: str, report: Report) -> None:
        """Stream the whole entry to verify CRC/size without holding big audio in memory."""
        if name not in self._sizes:
            return
        if self._zf is not None:
            try:
                total = 0
                with self._zf.open(self._zip_names[name]) as f:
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


def validate_source(path: Path, *, deep: bool = False, _arc: SourceArchive | None = None
                    ) -> tuple[dict[str, Any] | None, Report]:
    """Validate an editor source archive. Returns (normalized manifest or None, report).

    `_arc` (internal) validates a prefixed station folder inside a multi-station project archive.
    """
    report = Report()
    path = Path(path)
    arc = _arc if _arc is not None else SourceArchive(path, report)
    own_arc = _arc is None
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

        name_locales_raw = data.get("nameLocales")
        name_locales: dict[str, str] = {}
        if name_locales_raw is not None:
            nl = validate_name_locales(name_locales_raw, report)
            if nl is not None:
                name_locales = nl
        keep_orig_raw = data.get("keepOriginalLoudness", False)
        keep_orig = False
        if isinstance(keep_orig_raw, bool):
            keep_orig = keep_orig_raw
        else:
            report.error("keepOriginalLoudness_type", "keepOriginalLoudness must be a boolean when present",
                         "keepOriginalLoudness")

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
            awc_ref = t.get("awcRef")
            if awc_ref is not None:
                if not isinstance(awc_ref, str) or not AWC_SHA256_RE.match(awc_ref):
                    report.error("track_awc_ref", f"{w}.awcRef must be 64 lowercase hex chars (SHA-256), got {awc_ref!r}",
                                 w + ".awcRef")
                    awc_ref = None
                if not isinstance(tpath, str) or not AWC_REF_PATH_RE.match(tpath):
                    report.error("track_path", f"{w}.path with awcRef must match audio/<digits>.awc, got {tpath!r}",
                                 w + ".path")
                    tpath = None
            elif not isinstance(tpath, str) or not TRACK_PATH_RE.match(tpath):
                report.error("track_path", f"{w}.path must match audio/<digits>.<{'|'.join(AUDIO_EXTS)}>, got {tpath!r}", w + ".path")
                tpath = None
            if tpath is not None:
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
                    if awc_ref is None:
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
                row = {
                    "index": len(tracks_out) + 1, "id": tid, "title": title, "artist": artist,
                    "durationMs": dur, "path": tpath, "source": source, "size": size,
                }
                if awc_ref is not None:
                    row["awcRef"] = awc_ref
                tracks_out.append(row)

        # ---- archive layout ---------------------------------------------------
        for nm in names:
            if nm in (MANIFEST_NAME, ICON_NAME):
                continue
            if AUDIO_LAYOUT_RE.match(nm):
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
            "nameLocales": name_locales, "keepOriginalLoudness": keep_orig,
            "tracks": tracks_out, "total_audio_bytes": total_audio, "icon_info": icon_info,
        }, report
    finally:
        if own_arc:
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


def resolve_track(slug: str, track_slug: str, *, title: str, artist: str, trackid: int, index: int,
                  title_label: str | None = None) -> dict[str, Any]:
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
        "s_text": title.strip(), "a_text": artist.strip(),
        "title_inline": ascii_inline(title, 63, "TRACK"),
        "tag_inline": ascii_inline(artist, 60, "ARTIST"),
        "title_label": title_label,
        "labels": {"track": track_label, "tag": tag_label, "sound": sound_label,
                   "leaf": sound_label + "__wave", "rtt": rtt_label, "rtb": rtb_label},
        "hashes": {
            "track": na.joaat(track_label),
            "title": na.joaat(title_label) if title_label is not None else na.joaat(title_text),
            "tag": na.joaat(tag_label),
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
            self.stations, self.class14_count = self._read_stations(m)
            self.wheel_positions = frozenset(
                struct.unpack_from("<I", m.data, o.off + 0x0C)[0]
                for o in m.objects if o.cls == 16 and o.size >= 0x10
            )
            below = [p for p in self.wheel_positions if 0 < p < RADIO_OFF_WHEEL_POS]
            self.max_wheel_below_radio_off = max(below) if below else 0
            self.table1_names = self._read_table1_names(s)
            self.label_keys, self.trackid_keys, self.global_keys, self.locales = self._read_labels()
        except na.NativeError as e:
            raise AdapterError(f"cannot parse staging metadata: {e}") from e

    @staticmethod
    def _read_stations(m: "na.Meta") -> tuple[frozenset[int], int]:
        if CLASS14_HASH not in m.by_hash:
            raise AdapterError("class-14 station registry object is missing from music_common")
        c14 = m.objects[m.by_hash[CLASS14_HASH]]
        if c14.cls != 14:
            raise AdapterError(f"class-14 object has class {c14.cls}, expected 14")
        count = m.data[c14.off + 5]
        refs = [struct.unpack_from("<I", m.data, c14.off + 8 + 4 * i)[0] for i in range(count)]
        return frozenset(m.ext[r][0] for r in refs), count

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
                trackid_union.update(canon_label_key(k) for k in json.loads(tp.read_text(encoding="utf-8")).keys())
                global_union.update(canon_label_key(k) for k in json.loads(gp.read_text(encoding="utf-8")).keys())
            except (OSError, json.JSONDecodeError, AttributeError) as e:
                raise AdapterError(f"cannot read labels of {d.name}: {e}") from e
            locales += 1
        if locales == 0:
            raise AdapterError("no locale folders found under data.rpf/data/lang")
        return frozenset(trackid_union | global_union), frozenset(trackid_union), frozenset(global_union), locales

    def is_trackid_taken(self, n: int) -> bool:
        return (hx(na.joaat(f"{n}S")) in self.label_keys) or (hx(na.joaat(f"{n}A")) in self.label_keys)


# --------------------------------------------------------------------------- plan + collisions
def check_collisions(identity: dict[str, Any], registry: StagingRegistry,
                     _state: dict[str, dict] | None = None) -> Report:
    rep = Report()
    st = identity["station"]
    music = registry.music_hashes | registry.music_ext
    if _state is None:
        _state = {"hash": {}, "label": {}, "trackid": {}}
    seen_hash: dict[int, str] = _state["hash"]
    seen_label: dict[str, str] = _state["label"]
    seen_trackid: dict[int, str] = _state["trackid"]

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
    if "wheel_pos" in st:
        out["station"]["wheel_pos"] = st["wheel_pos"]
    for t in identity["tracks"]:
        out["tracks"].append({
            "index": t["index"], "title": t["title"], "artist": t["artist"], "trackid": t["trackid"],
            "track_id": t.get("track_id"), "path": t.get("path"),
            "track_slug": t["track_slug"], "stream": t["stream"],
            "title_text": t["title_text"], "tag_text": t["tag_text"],
            "title_inline": t.get("title_inline"), "tag_inline": t.get("tag_inline"),
            "title_label": t.get("title_label"),
            "labels": dict(t["labels"]),
            "hashes": {k: hx(v) for k, v in t["hashes"].items()},
            "table1_name": t["table1_name"],
            "label_keys": {k: hx(v) for k, v in t["label_keys"].items()},
        })
    return out


# --------------------------------------------------------------------------- stage 2: projects
def assign_track_slugs_stable(tracks: list[dict[str, Any]]) -> list[str]:
    """Stage-2 track slugs independent of playlist order (reordering never changes stream/AWC).

    - base = slugify(title, 24) or deterministic hash fallback `trk_<8hex>` for CJK/emoji titles;
    - duplicate-title ties broken by stable editor track `id`, so playlist reorder is a pure
      tracklist-row permutation (track slugs, title hashes, streams and pinned trackids stay put).
    """
    bases: list[str] = []
    for t in tracks:
        title = str(t.get("title", ""))
        b = slugify(title, 24) or f"trk_{na.joaat(title) & 0xFFFFFFFF:08x}"
        bases.append(b[:24].rstrip("_") or "track")
    out: list[str] = [""] * len(tracks)
    used: set[str] = set()
    order = sorted(range(len(tracks)), key=lambda i: (bases[i], str(tracks[i].get("id", ""))))
    for i in order:
        base = bases[i]
        cand = base
        n = 2
        while cand in used:
            suffix = f"_{n}"
            cand = base[: max(1, 24 - len(suffix))].rstrip("_") + suffix
            n += 1
        used.add(cand)
        out[i] = cand
    return out


def _dedup_slug(base: str, max_len: int, used: set[str]) -> str:
    cand = base
    n = 2
    while cand in used:
        suffix = f"_{n}"
        cand = base[: max_len - len(suffix)].rstrip("_") + suffix
        n += 1
    used.add(cand)
    return cand


def plan_project(manifests: list[dict[str, Any]], registry: StagingRegistry, *,
                 trackid_range: tuple[int, int] = (TRACKID_MIN, TRACKID_MAX),
                 pinned_trackids: dict[str, dict[str, int]] | None = None,
                 keep_original_loudness: bool = False) -> tuple[dict[str, Any] | None, Report]:
    """Stage-2 multi-station identity plan on one shared staging registry.

    - `pinned_trackids`: {stationId: {track_id (editor track id): trackid}} from a previous build
      so unchanged tracks keep their trackid across rebuilds (MK_TRACKID inside AWC stays valid).
    - Each track's title object hash uses a unique label `<slug>_title_<track_slug>` so identical
      song titles (or titles matching stock names) never collide; Unicode title/artist go to zldbmt.
    - WheelPosition is a proven u32 (+0x0C of class-16; Radio Off 0x48535026 holds 99000). New
      stations get max(existing below 99000) + 1000*k, always < 99000 and never reused.
    """
    report = Report()
    if not manifests:
        report.error("project_empty", "project must contain at least one station", "stations")
        return None, report

    seen_st_ids: set[str] = set()
    for i, m in enumerate(manifests):
        sid = m["stationId"]
        if sid in seen_st_ids:
            report.error("project_dup_station_id", f"stationId {sid!r} appears more than once in the project",
                         f"stations[{i}]")
        seen_st_ids.add(sid)
    if not report.ok:
        return None, report

    # 1. pinned trackids first (all validated before allocating fresh ones)
    used_tids: set[int] = set()
    pinned_for: dict[tuple[str, str], int] = {}
    lo, hi = trackid_range
    for m in manifests:
        pins = (pinned_trackids or {}).get(m["stationId"], {}) or {}
        if not isinstance(pins, dict):
            report.error("trackid_pin_invalid", "pinned_trackids[stationId] must be an object", m["stationId"])
            continue
        track_ids_here = {t["id"] for t in m["tracks"]}
        for k, v in pins.items():
            if k not in track_ids_here:
                # pin for a removed track is ignored (never blocks a new track with a different id)
                continue
            if isinstance(v, bool) or not isinstance(v, int) or not (lo <= v <= hi):
                report.error("trackid_pin_invalid", f"pinned trackid {v!r} for track {k!r} outside {lo}..{hi}", m["stationId"])
                continue
            if registry.is_trackid_taken(v):
                report.error("trackid_pin_taken", f"pinned trackid {v} (track {k!r}) is already taken in staging labels",
                             m["stationId"])
                continue
            if v in used_tids:
                report.error("trackid_pin_dup", f"pinned trackid {v} is used by more than one track in the project",
                             m["stationId"])
                continue
            used_tids.add(v)
            pinned_for[(m["stationId"], k)] = v
    if not report.ok:
        return None, report

    # sorted candidate list for fresh allocation (13k ints -> tiny)
    free_candidates = [n for n in range(lo, hi + 1) if not registry.is_trackid_taken(n)]
    free_idx = 0

    def next_free_tid(where: str) -> int | None:
        nonlocal free_idx
        while free_idx < len(free_candidates) and free_candidates[free_idx] in used_tids:
            free_idx += 1
        if free_idx >= len(free_candidates):
            report.error("trackids", f"ran out of free trackids in {lo}..{hi} at {where}", where)
            return None
        v = free_candidates[free_idx]
        free_idx += 1
        used_tids.add(v)
        return v

    used_slugs: set[str] = set()
    occupied_wheel = set(registry.wheel_positions)
    next_wheel = registry.max_wheel_below_radio_off + 1000
    shared_state: dict[str, dict] = {"hash": {}, "label": {}, "trackid": {}}
    seen_name64: dict[int, str] = {}
    stations_out: list[dict[str, Any]] = []

    for si, m in enumerate(manifests):
        where = f"stations[{si}]"
        base_slug = slugify(m["name"], 20)
        if not base_slug:
            report.error("slug", f"cannot derive an ASCII slug from station name {m['name']!r}", f"{where}.name")
            continue
        slug = _dedup_slug(base_slug, 20, used_slugs)
        if slug != base_slug:
            report.warn("station_slug_dedup", f"station name {m['name']!r} slug {base_slug!r} is already used; using {slug!r}",
                        f"{where}.name")
        st_ident = resolve_station(slug)
        if st_ident["name64"] in seen_name64:
            report.error("plan_dup_name64", f"icon name64 repeats with {seen_name64[st_ident['name64']]}", where)
        seen_name64[st_ident["name64"]] = where

        while next_wheel in occupied_wheel:
            next_wheel += 1000
        if next_wheel >= RADIO_OFF_WHEEL_POS or next_wheel < 1000:
            report.error("wheel_pos_exhausted", f"no safe WheelPosition left below {RADIO_OFF_WHEEL_POS} (Radio Off)", where)
            next_wheel = None
        else:
            st_ident["wheel_pos"] = next_wheel
            occupied_wheel.add(next_wheel)
            next_wheel += 1000

        track_slugs = assign_track_slugs_stable(m["tracks"])
        tracks: list[dict[str, Any]] = []
        for t, ts in zip(m["tracks"], track_slugs):
            key = (m["stationId"], t["id"])
            tid = pinned_for.get(key)
            if tid is None:
                tid = next_free_tid(f"{where} track {t['index']}")
                if tid is None:
                    continue
            rt = resolve_track(slug, ts, title=t["title"], artist=t["artist"], trackid=tid,
                               index=t["index"], title_label=f"{slug}_title_{ts}")
            rt["track_id"] = t["id"]
            rt["path"] = t["path"]
            tracks.append(rt)
        identity = {"station": st_ident, "tracks": tracks}
        coll = check_collisions(identity, registry, _state=shared_state)
        for iss in coll.issues:
            w = f"{where}.{iss.where}" if iss.where else where
            report.issues.append(Issue(iss.level, iss.code, iss.message, w))

        keep_orig = bool(keep_original_loudness or m.get("keepOriginalLoudness", False))
        if keep_orig:
            report.warn("original_loudness", f"{m['name']!r}: original loudness kept (normalization off); "
                        "tracks may be quieter or louder than stock radio and may peak above -1 dBTP", where)
        stations_out.append({
            "stationId": m["stationId"],
            "name": m["name"],
            "name_locales": dict(m.get("nameLocales") or {}),
            "keep_original_loudness": keep_orig,
            "identity": identity,
            "manifest": m,
        })

    c14_after = registry.class14_count + len(manifests)
    if c14_after > CLASS14_MAX_COUNT:
        report.error("class14_limit", f"class-14 station count {registry.class14_count} + {len(manifests)} = {c14_after} "
                     f"exceeds the u8 maximum {CLASS14_MAX_COUNT}", "stations")
    # Live wheel total after build = distinct wheel positions below Radio Off 99000 (stock 24 + custom).
    wheels_after = {w for w in registry.wheel_positions if 0 < w < RADIO_OFF_WHEEL_POS}
    for s in stations_out:
        wp = s["identity"]["station"].get("wheel_pos")
        if isinstance(wp, int) and 0 < wp < RADIO_OFF_WHEEL_POS:
            wheels_after.add(wp)
    wheel_total_after = len(wheels_after)
    if wheel_total_after > WHEEL_PROVEN_TOTAL:
        report.warn("wheel_capacity_unproven",
                    f"{wheel_total_after} stations on the radio wheel after build: live radio wheel is proven up to "
                    f"{WHEEL_PROVEN_TOTAL} total stations (session 126, without hooks). Stations beyond {WHEEL_PROVEN_TOTAL} "
                    "may not appear or be tunable on the in-game radio wheel.", "stations")
    if not report.ok:
        # return partial project for diagnostics, mirroring stage-1 plan behavior
        return {"schema": PROJECT_SCHEMA, "stations": stations_out}, report
    return {"schema": PROJECT_SCHEMA, "stations": stations_out}, report


def format_project_plan(project_plan: dict[str, Any] | None) -> dict[str, Any] | None:
    if project_plan is None:
        return None
    out_st = []
    for s in project_plan["stations"]:
        out_st.append({
            "stationId": s["stationId"], "name": s["name"], "nameLocales": s["name_locales"],
            "keepOriginalLoudness": s["keep_original_loudness"],
            "identity": format_identity(s["identity"]),
        })
    return {"schema": PROJECT_SCHEMA, "stations": out_st}


def validate_project_sources(sources: list[Path], *, deep: bool = False
                             ) -> tuple[list[tuple[dict[str, Any], SourceArchive, str | None]], Report]:
    """Validate N station ZIP/folders OR one project bundle (project.json + stations/<k>/...).

    Returns [(normalized_manifest, open SourceArchive (with prefix for bundle members), dir_in_bundle)],
    caller closes each SourceArchive via close_sources().
    """
    report = Report()
    results: list[tuple[dict[str, Any], SourceArchive, str | None]] = []
    if not sources:
        report.error("project_empty", "no station sources given (pass at least one --source or --project)", None)
        return [], report

    # Project bundle mode: exactly one path containing project.json (or six.radio.project/1 file)
    bundle_path: Path | None = None
    if len(sources) == 1:
        sp = Path(sources[0])
        probe_rep = Report()
        probe_arc = SourceArchive(sp, probe_rep)
        try:
            if not probe_arc.open_error and probe_arc.has(PROJECT_MANIFEST_NAME):
                bundle_path = sp
        finally:
            probe_arc.close()

    if bundle_path is None:
        for sp in sources:
            m, rep = validate_source(Path(sp), deep=deep)
            report.extend(rep)
            if m is not None:
                arc = SourceArchive(Path(sp), Report())
                if arc.open_error:
                    report.error("archive", arc.open_error, str(sp))
                    arc.close()
                else:
                    results.append((m, arc, None))
        if not report.ok:
            close_sources(results)
            return [], report
        return results, report

    # ---- project bundle (ZIP or extracted directory) --------------------------
    top_rep = Report()
    top = SourceArchive(bundle_path, top_rep)
    results_arcs: list[SourceArchive] = []
    try:
        report.extend(top_rep)
        if top.open_error:
            report.error("project_archive", top.open_error, str(bundle_path))
            return [], report
        try:
            pdata = json.loads(top.read(PROJECT_MANIFEST_NAME, LIMITS["manifest_bytes"]).decode("utf-8"))
        except (AdapterError, UnicodeDecodeError, json.JSONDecodeError) as e:
            report.error("project_json", f"{PROJECT_MANIFEST_NAME} is not valid UTF-8 JSON: {e}", PROJECT_MANIFEST_NAME)
            return [], report
        if not isinstance(pdata, dict):
            report.error("project_json", f"{PROJECT_MANIFEST_NAME} must be a JSON object", PROJECT_MANIFEST_NAME)
            return [], report
        if pdata.get("schema") != PROJECT_SCHEMA:
            report.error("project_schema", f"project schema must be {PROJECT_SCHEMA!r}, got {pdata.get('schema')!r}",
                         "project.json:schema")
        p_keep = pdata.get("keepOriginalLoudness", False)
        if not isinstance(p_keep, bool):
            report.error("keepOriginalLoudness_type", "project keepOriginalLoudness must be a boolean",
                         "project.json:keepOriginalLoudness")
            p_keep = False
        raw_st = pdata.get("stations")
        if not isinstance(raw_st, list) or not raw_st:
            report.error("project_stations", "project.json.stations must be a non-empty array", "project.json:stations")
            return [], report
        allowed_dirs: list[str] = []
        for i, item in enumerate(raw_st):
            w = f"project.json:stations[{i}]"
            if not isinstance(item, dict) or not isinstance(item.get("dir"), str):
                report.error("project_station_entry", f"{w} must be an object with a relative 'dir' string", w)
                continue
            d = item["dir"].strip().strip("/")
            if (not d or "\\" in d or d.startswith("/") or ".." in d.split("/")
                    or d in ("", ".") or d == MANIFEST_NAME):
                report.error("project_station_dir", f"{w}.dir is not a safe relative folder: {item.get('dir')!r}", w)
                continue
            if any(d == prev or d.startswith(prev + "/") or prev.startswith(d + "/") for prev in allowed_dirs):
                report.error("project_station_dir_dup", f"{w}.dir {d!r} overlaps another station folder", w)
                continue
            allowed_dirs.append(d)
            sub_arc = SourceArchive(bundle_path, report, prefix=d)
            if sub_arc.open_error:
                report.error("project_station_missing", sub_arc.open_error, d)
                sub_arc.close()
                continue
            results_arcs.append(sub_arc)
            m, rep = validate_source(bundle_path, deep=deep, _arc=sub_arc)
            report.extend(rep)
            if m is not None:
                if p_keep:
                    m["keepOriginalLoudness"] = True
                results.append((m, sub_arc, d))

        # reject stray files outside project.json and declared station folders
        for nm in top.names():
            if nm == PROJECT_MANIFEST_NAME:
                continue
            if not any(nm.startswith(d + "/") for d in allowed_dirs):
                report.error("project_entry_unexpected", f"unexpected file outside declared station folders: {nm}", nm)
    finally:
        top.close()
    if not report.ok:
        close_sources(results)
        for a in results_arcs:
            a.close()
        return [], report
    return results, report


def close_sources(items: list[tuple[dict[str, Any], SourceArchive, str | None]]) -> None:
    for _, arc, _ in items:
        arc.close()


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
    print(f"  note: {STAGE2_NOTE}")
    _write_json(args.json, {"ok": True, "command": "plan", "adapter": ADAPTER_VERSION,
                            "archive": str(args.archive), "staging": str(staging), "manifest": manifest,
                            "identity": format_identity(identity), "registry": reg,
                            "issues": report.to_list(), "stage2_note": STAGE2_NOTE})
    return 0


def _cmd_project_cli(args: argparse.Namespace) -> int:
    cmd = args.command
    sources: list[Path] = []
    if getattr(args, "project", None):
        sources.append(Path(args.project))
    sources.extend(Path(s) for s in (args.sources or []))
    items, rep = validate_project_sources(sources, deep=args.deep)
    _print_issues(rep)
    payload: dict[str, Any] = {
        "ok": False, "command": cmd, "adapter": STAGE2_ADAPTER_VERSION,
        "issues": rep.to_list(),
    }
    try:
        if not rep.ok:
            close_sources(items)
            print(f"{cmd}: FAIL — source validation failed ({len(rep.errors)} errors, {len(rep.warnings)} warnings)")
            _write_json(args.json, payload)
            return 1
        staging = Path(args.staging) if args.staging else DEFAULT_STAGING
        payload["staging"] = str(staging)
        payload["stations"] = [
            {"stationId": m["stationId"], "name": m["name"], "tracks": len(m["tracks"]),
             "dir": d, "nameLocales": m["nameLocales"], "keepOriginalLoudness": m["keepOriginalLoudness"]}
            for (m, _arc, d) in items
        ]
        if cmd == "validate-project":
            close_sources(items)
            payload["ok"] = True
            print(f"validate-project: OK — {len(items)} station(s), "
                  f"{sum(len(m['tracks']) for m, _, _ in items)} tracks total")
            _write_json(args.json, payload)
            return 0
        try:
            registry = StagingRegistry(staging)
        except AdapterError as e:
            close_sources(items)
            payload["issues"] = rep.to_list() + [{"level": "error", "code": "registry", "message": str(e)}]
            print(f"{cmd}: FAIL — registry unavailable: {e}")
            _write_json(args.json, payload)
            return 2
        pinned = None
        if getattr(args, "pins", None):
            try:
                raw_pins = json.loads(Path(args.pins).read_text(encoding="utf-8-sig"))
            except (OSError, json.JSONDecodeError) as e:
                close_sources(items)
                print(f"{cmd}: FAIL — cannot read --pins JSON: {e}")
                payload["issues"] = rep.to_list() + [{"level": "error", "code": "pins_json", "message": str(e)}]
                _write_json(args.json, payload)
                return 2
            # accept either {stationId: {trackId: tid}} or a previous plan/build report JSON
            if isinstance(raw_pins, dict) and "stations" in raw_pins and isinstance(raw_pins["stations"], list):
                pinned = pins_from_report(raw_pins)
            else:
                pinned = raw_pins
        pp, prep = plan_project([m for m, _, _ in items], registry, pinned_trackids=pinned,
                                keep_original_loudness=args.keep_original_loudness)
        close_sources(items)
        rep.extend(prep)
        payload["identity"] = format_project_plan(pp)
        payload["issues"] = rep.to_list()
        _print_issues(prep)
        if pp is not None and rep.ok:
            payload["ok"] = True
            _write_json(args.json, payload)
            print(f"plan-project: OK — {len(pp['stations'])} station(s), "
                  f"{sum(len(s['identity']['tracks']) for s in pp['stations'])} tracks; trackids "
                  + ", ".join(f"{s['identity']['station']['slug']}:{s['identity']['tracks'][0]['trackid']}.."
                              f"{s['identity']['tracks'][-1]['trackid']}" for s in pp["stations"] if s["identity"]["tracks"]))
            return 0
        _write_json(args.json, payload)
        print(f"{cmd}: FAIL ({len(rep.errors)} errors, {len(rep.warnings)} warnings)")
        return 1
    except Exception as e:  # fail closed, always emit JSON for bridge callers
        close_sources(items)
        payload["ok"] = False
        payload["issues"] = rep.to_list() + [{"level": "error", "code": "internal", "message": str(e)}]
        _write_json(args.json, payload)
        print(f"{cmd}: FAIL — {e}")
        return 2


def pins_from_report(data: dict[str, Any]) -> dict[str, dict[str, int]]:
    """Extract {stationId: {track_id: trackid}} from a previous plan/build JSON report."""
    pins: dict[str, dict[str, int]] = {}
    # Prefer the full identity tree: CLI plan-project reports also carry a top-level summary
    # `stations` list whose `tracks` value is a COUNT, not the track list.
    st_list = None
    for key in ("identity", "project"):
        sub = data.get(key)
        if isinstance(sub, dict) and isinstance(sub.get("stations"), list):
            st_list = sub["stations"]
            break
    if st_list is None and isinstance(data.get("stations"), list):
        st_list = data["stations"]
    if not isinstance(st_list, list):
        return pins
    for s in st_list:
        if not isinstance(s, dict):
            continue
        sid = s.get("stationId")
        if not isinstance(sid, str):
            continue
        tracks = s.get("tracks")
        if not isinstance(tracks, list) and isinstance(s.get("identity"), dict):
            tracks = s["identity"].get("tracks")
        m: dict[str, int] = {}
        if isinstance(tracks, list):
            for t in tracks:
                if not isinstance(t, dict):
                    continue
                tid = t.get("trackid", t.get("trackId"))
                key = t.get("track_id") or t.get("trackIdKey") or t.get("id")
                if isinstance(tid, int) and not isinstance(tid, bool) and isinstance(key, str):
                    m[key] = tid
        pins[sid] = m
    return pins


def make_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="SIX Radio Editor adapter: stage-1 validate/plan and stage-2 validate-project/plan-project "
                    "(all read-only; layer build/install is in editor_build.py).")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("validate", "plan"):
        sp = sub.add_parser(name)
        sp.add_argument("archive", help="source ZIP from SIX Radio Editor (or an extracted station folder)")
        sp.add_argument("--deep", action="store_true", help="stream every audio entry to verify CRC/size")
        sp.add_argument("--json", metavar="PATH", help="write the JSON report to PATH")
        if name == "plan":
            sp.add_argument("--staging", metavar="DIR", help=f"staging layer to check collisions against "
                            f"(default: {DEFAULT_STAGING})")
    for name in ("validate-project", "plan-project"):
        sp = sub.add_parser(name)
        sp.add_argument("sources", nargs="*", help="station source ZIPs or folders (or one project ZIP via --project)")
        sp.add_argument("--project", metavar="PATH", help="project bundle ZIP/folder with project.json")
        sp.add_argument("--deep", action="store_true", help="stream every audio entry to verify CRC/size")
        sp.add_argument("--json", metavar="PATH", help="write the JSON report to PATH")
        sp.add_argument("--staging", metavar="DIR", help=f"staging layer (default: {DEFAULT_STAGING})")
        sp.add_argument("--pins", metavar="JSON", help="JSON with pinned trackids (or previous plan/build report)")
        sp.add_argument("--keep-original-loudness", action="store_true",
                        help="disable default -10.3 LUFS normalization (emits warnings)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = make_parser().parse_args(argv)
    if args.command == "validate":
        return cmd_validate(args)
    if args.command == "plan":
        return cmd_plan(args)
    return _cmd_project_cli(args)


if __name__ == "__main__":
    sys.exit(main())
