#!/usr/bin/env python3
"""SIX Radio Editor -> Konchelga Radio stage 3: layer builder, gates, install/rollback.

Stage 3 builds a vicerpf staging layer FROM SCRATCH on a clean stock `base_staging` (default
work/base-layer-stock or bundled `<runtime>/base-layer`: stock music_common / sounds_common /
BankSizes / 24-item ZMT / 13-locale stock labels ONLY — no PM, MOBLAND, KONCHELGA or other AWCs)
from the project's selected stations (six.radio.source/1 or six.radio.project/1 bundle):

  - Base root is clean stock, so disabled/deleted/renamed project stations leave ZERO leftovers
    in music_common, sounds_common, BankSizes, ZMT, icons or labels: every build starts clean.
  - 0 stations -> clear `project_empty` refusal before any staging or target is touched; an
    already-installed mod in VODKA is never deleted or modified by plan/build/refusal. VODKA
    changes ONLY on explicit `install` or `rollback`.
  - audio: source (mp3|wav|flac|ogg|m4a|opus|aac) -> 48 kHz stereo float WAV (ffmpeg, -vn)
           -> Opus CBR 256 kbps, 20 ms frames, 640 B packets
           -> default loudness normalization to -10.3 LUFS / TP <= -1.0 dBTP (EBU R128 loop
              with gain + look-ahead limiter, fail closed) OR keep-original loudness (with
              warning) when requested by the owner;
           -> make_awc.py bank (MK_TRACKID = trackid, 7-point stock cue grid, stock markers);
           -> persistent content-keyed AWC disk cache so adding/reordering a station does NOT
              re-encode unchanged tracks.
           -> tracks with `awcRef` (imported stations) reuse their ready AWC from the local
              imported-AWC store via `retarget_awc` (cid + MK_TRACKID patch, Opus bytes untouched,
              full `check_awc_gates` re-verified — ZERO re-encoding).
  - music_common (schema 86): class-14 +4*K refs (u8 count <= 255), per track tag class-7 /
    title class-12 / track class-15 / RTT / RTB objects, per station CLEAN stock-shaped direct
    tracklist class-17 (b[1]=0x04, size 0x4C+4*N, N+1 relocs) and a PURE-SYNTHESIZED 408 B class-16
    (`build_station_class16`, no PM template needed: 19 slots -> TL, pairs (178,10485),
    flags_byte=3, WheelPosition u32 < 99000) pointing +0x18 to a shared music-only class-30/31
    program appended once per build from b43 builders on clean stock. All stock objects and ext
    rows stay byte-identical (only class-14 grows by K entries).
  - sounds_common (schema 166): class-8 + leaf pairs, sref rows, section 1 (existing bank IDs
    unchanged), ext_rel, table1 names re-encoded with b43 codec (round-trip verified).
  - BankSizes (schema 26): rows appended at end of BankSizes object, count/offsets shifted.
  - radiostationmetadata.zmt: existing staged (stock) ZMT items preserved (pack -> convert XML ->
    append items -> pack -> cat binary + XML verify; unmodified round-trip proven first).
  - icons: editor 768x768 PNG -> 512x512 RGBA PNG in data/ttdb/ui/ttdb_ui.ttpf/<label>.png
    (vicerpf converts to a NEW BC7 texture keyed by name64(label)).
  - labels: trackid + global zldbmt JSON in all 13 locales; station key = per-locale name from
    nameLocales[locale] with base name fallback; old keys never overwritten.

Layer import: `import_layer_stations(layer_dir, stock_staging)` reads custom (non-stock class-14)
stations from a LOCAL layer/package folder on disk and copies their AWCs into the local imported-AWC
store (`SIX_IMPORTED_AWC_DIR`, default `<SIX_EDITOR_HOME>/state/imported-awc`). Nothing from any
other mod is bundled or forced onto users; import is strictly user-initiated from local files.

Gates: internal fail-closed read-back of every patched binary + tree diff + manifest check +
`vicerpf mod check` (0 errors; every new icon warning explicitly states `is added as <name64>`).

Install / rollback (never writes to the game folder, never kills processes):
  profiles: `vodka` (C:\\unreal_project\\VODKA\\mods, layer vodka) and `custom` (explicit mods dir,
            e.g. another launcher profile or an isolated test folder).
  - requires --closed AND `tasklist` proof that game_scarlett_master.exe is not running;
  - refuses if mods_dir overlaps game_dir, is a drive root, is inside staging, or (for VODKA)
    a session.py session is still in READY state;
  - backs up the current installed package to an external backup root OUTSIDE mods_dir and
    writes a persistent journal + per-target state file (survives editor restarts);
  - runs `vicerpf mod install` (atomic in vicerpf; rebuilds targets from all installed mods);
  - post-install binary read-back through vicerpf (cat/convert/verify + PIL BC7 compare);
  - rollback reinstalls the backed-up previous package (or `mod uninstall` if none existed)
    and verifies installed archives against that previous package.

CLI: targets | plan | build | verify | install | rollback | import-layer | list-import-candidates | awc-preview.
stdout carries ONLY the final JSON object; progress lines go to stderr (UTF-8, flushed).
Exit codes: 0 = ok; 1 = validation / collision / gate / install / read-back failure;
2 = usage / missing environment / refused unsafe operation.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable

if os.name == "nt":
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO = MOD.parents[1]
WORK = REPO / "work"
sys.path.insert(0, str(HERE))

import native_author as na  # noqa: E402
import editor_adapter as ea  # noqa: E402
import build_v0410 as b41  # noqa: E402
import build_v0430 as b43  # noqa: E402
import build_v0440 as b44  # noqa: E402
import build_v0450 as b45  # noqa: E402
import build_v0460 as b46  # noqa: E402
import build_v0470 as b47  # noqa: E402
import make_awc as ma  # noqa: E402
import loudness_measure as lm  # noqa: E402

from PIL import Image, ImageChops, ImageStat  # noqa: E402

assert tuple(b45.LOCALES) == ea.LOCALES, "locale list mismatch with build_v0450"

BUILDER_VERSION = "six-radio-editor-builder/2-stage2"
LOCALES = ea.LOCALES

ZMT_REL = "data.rpf/data/audio/radiostationmetadata.zmt"
ICON_DIR_REL = "data/ttdb/ui/ttdb_ui.ttpf"
AWC_DIR_REL = b47.AWC_DIR_REL
MAN = "vicerpf-mod.json"
SOUNDS = ea.SOUNDS_RES
MUSIC = ea.MUSIC_RES
BANK_SIZES = ea.BANK_RES

MUSIC_CAT_HASH = 0x2BE42A81
SHARED_CAT_ROW = 178
SILENT_PAIR_ROW = 10485
SILENT_PAIR_HASH = 0xE8110925
# Fixed stock ext anchors of the proven music-only class-16 recipe (verified identical on clean
# stock 1.0.2.1 and on v0.47.0). Used by pure synthesis — PM class-16 0xEC536D31 is never read.
STATION_HEADER_EXT = (
    (8829, 0xEAECC0F3, 4),
    (10342, 0xEE8B0571, 4),
    (10260, 0x9B354AD6, 4),
    (10261, 0xBA3D1A4B, 4),
    (10307, 0xF23FD06F, 4),
    (10308, 0xD9210F0F, 32),
)
STATION_SIZE = 408
EXPECTED_ST_REL = sorted([0x14, 0x18, 0x1C, 0x20, 0x24, 0x28, 0x30]
                         + [0x40 + 12 * i for i in range(19)]
                         + [0x128 + 4 * j for j in range(20)]
                         + [0x17C])

AUDIO_PIPE_VERSION = "opus-256k-20ms-640b-awc-v1"
TARGET_I = -10.3
TP_CEIL = -1.0
I_TOL = 0.3
MIN_DURATION_MS = 1500
LOUDNESS_MAX_ITERS = 12

def _env_path(name: str, default: str | Path) -> Path:
    """Folder/binary override from the environment (set by the SIX Radio Editor first-run setup).

    Relative values are resolved against the repository root; an unset/blank variable keeps `default`.
    """
    raw = os.environ.get(name)
    if raw is not None and raw.strip():
        p = Path(raw.strip()).expanduser()
        return p if p.is_absolute() else (REPO / p)
    return Path(default)


def _default_vicerpf() -> Path:
    """vicerpf binary: SIX_VICERPF env -> bundled `<runtime>/vicerpf/vicerpf.exe` -> dev repo build."""
    if os.environ.get("SIX_VICERPF", "").strip():
        return _env_path("SIX_VICERPF", WORK / "vicerpf-src/target/release/vicerpf.exe")
    bundled = MOD / "vicerpf" / "vicerpf.exe"
    if bundled.is_file():
        return bundled
    return WORK / "vicerpf-src/target/release/vicerpf.exe"


# Every path below is environment-overridable so the editor can target a user's own folders
# (bridge-config.json -> SIX_GAME_DIR / SIX_VODKA_MODS / SIX_VICERPF / SIX_BASE_STAGING).
# In a standalone SIX Radio Editor bundle `MOD` is `<runtime>`, which carries base-layer/ and vicerpf/.
DEFAULT_VICERPF = _default_vicerpf()
DEFAULT_GAME_DIR = _env_path("SIX_GAME_DIR", r"C:\unreal_project\jeff_alpha_project")
DEFAULT_VODKA_MODS = _env_path("SIX_VODKA_MODS", r"C:\unreal_project\VODKA\mods")
GAME_EXE_NAME = "game_scarlett_master.exe"
GAME_PROC_NAMES = ("game_scarlett_master.exe",)

DEFAULT_BASE_STAGING = _env_path("SIX_BASE_STAGING", ea.DEFAULT_STAGING)

# Duplicate-track fix (engine late history commit, D81): VISE plugin + per-layer station scope.
HOOKS_ASI_NAME = "konchelga_runtime_hooks.asi"
HOOKS_SCOPE_NAME = "konchelga_runtime_hooks.scope.txt"


def default_hooks_asi() -> Path:
    """Duplicate-fix plugin: SIX_HOOKS_ASI env -> bundled `<runtime>/hooks/` -> dev `work/build/hooks/`."""
    if os.environ.get("SIX_HOOKS_ASI", "").strip():
        return _env_path("SIX_HOOKS_ASI", WORK / "build/hooks" / HOOKS_ASI_NAME)
    for cand in (HERE.parent / "hooks" / HOOKS_ASI_NAME, WORK / "build" / "hooks" / HOOKS_ASI_NAME):
        if cand.is_file():
            return cand
    return HERE.parent / "hooks" / HOOKS_ASI_NAME


VICERPF_TIMEOUT = 1800
CHECK_TIMEOUT = 300
FFMPEG_TIMEOUT = 900

ProgressFn = Callable[[str], None]


def _noop_progress(_msg: str) -> None:
    return None


def stderr_progress(msg: str) -> None:
    print(f"[progress] {msg}", file=sys.stderr, flush=True)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def json_safe(obj: Any) -> Any:
    """Recursively convert values so JSON is strict (no NaN/Infinity) and Path-free."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else str(obj)
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [json_safe(v) for v in obj]
    return obj


class BuildFailure(RuntimeError):
    """Stage-2 failure with a structured report dict (exit code 1 unless marked env/use error)."""

    def __init__(self, message: str, report: dict[str, Any] | None = None, *, exit_code: int = 1):
        super().__init__(message)
        self.report = report or {"ok": False, "error": message}
        self.exit_code = exit_code


# --------------------------------------------------------------------------- paths & env
def default_editor_home() -> Path:
    env = os.environ.get("SIX_EDITOR_HOME")
    if env:
        return Path(env)
    local = os.environ.get("LOCALAPPDATA")
    if local:
        return Path(local) / "SIX Radio Editor"
    return Path.home() / ".six-radio-editor"


def default_cache_dir() -> Path:
    env = os.environ.get("SIX_EDITOR_CACHE_DIR")
    if env:
        return Path(env)
    return default_editor_home() / "cache" / "awc"


def imported_awc_store_dir() -> Path:
    """Content-addressed store of imported ready AWCs (kept in `state/`, never wiped by temp cleanup)."""
    return _env_path("SIX_IMPORTED_AWC_DIR", default_editor_home() / "state" / "imported-awc").resolve()


def default_preview_dir() -> Path:
    """Regenerable Ogg Opus preview cache directory (safe to clean at any time)."""
    if os.environ.get("SIX_EDITOR_PREVIEW_DIR", "").strip():
        return _env_path("SIX_EDITOR_PREVIEW_DIR", "").resolve()
    if os.environ.get("SIX_EDITOR_CACHE_DIR", "").strip():
        return (Path(os.environ["SIX_EDITOR_CACHE_DIR"]).resolve().parent / "preview").resolve()
    return (default_editor_home() / "cache" / "preview").resolve()


def find_ffmpeg() -> tuple[Path | None, Path | None]:
    ff = os.environ.get("SIX_FFMPEG", "").strip()
    fp = os.environ.get("SIX_FFPROBE", "").strip()
    ff_path = Path(ff) if ff else Path(r"C:\ffmpeg\bin\ffmpeg.exe")
    fp_path = Path(fp) if fp else Path(r"C:\ffmpeg\bin\ffprobe.exe")
    if not ff_path.is_file() or not fp_path.is_file():
        # Managed one-click install location (inside SIX_EDITOR_HOME) and optional bundled folder.
        home = default_editor_home()
        for d in (home / "tools" / "ffmpeg" / "bin", home / "tools" / "ffmpeg",
                  MOD / "ffmpeg" / "bin", Path(r"C:\ffmpeg\bin")):
            if (d / "ffmpeg.exe").is_file() and (d / "ffprobe.exe").is_file():
                ff_path, fp_path = d / "ffmpeg.exe", d / "ffprobe.exe"
                break
    if not ff_path.is_file():
        w = shutil.which("ffmpeg")
        if w:
            ff_path = Path(w)
    if not fp_path.is_file():
        w = shutil.which("ffprobe")
        if w:
            fp_path = Path(w)
    return (ff_path if ff_path.is_file() else None), (fp_path if fp_path.is_file() else None)


def find_vicerpf_names() -> Path | None:
    """The entry-name list vicerpf needs to convert radiostationmetadata.zmt to XML.

    Order: SIX_VICERPF_NAMES (set by the editor setup / bridge-config.json namesFile), native
    VICERPF_NAMES, vicerpf's own data folder (`%LOCALAPPDATA%\\vicerpf\\names.txt`, created once by
    `vicerpf names build <game folder>`), then `<repo>/work/vicerpf-names.txt` for a copy kept in the repo.
    Returns None when no readable list exists (build_layer then fails early with an actionable error).
    """
    cands: list[Path] = []
    for key in ("SIX_VICERPF_NAMES", "VICERPF_NAMES"):
        raw = os.environ.get(key)
        if raw and raw.strip():
            p = Path(raw.strip()).expanduser()
            cands.append(p if p.is_absolute() else (REPO / p))
    cands.append(default_editor_home() / "tools" / "names.txt")
    local = os.environ.get("LOCALAPPDATA")
    if local:
        cands.append(Path(local) / "vicerpf" / "names.txt")
    cands.append(WORK / "vicerpf-names.txt")
    for p in cands:
        try:
            if p.is_file() and p.stat().st_size > 0:
                return p.resolve()
        except OSError:
            continue
    return None


def _creationflags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def run_cmd(cmd: list[str], *, timeout: int = VICERPF_TIMEOUT, binary_stdout: bool = False,
            progress: ProgressFn = _noop_progress) -> subprocess.CompletedProcess:
    """Run a child process non-interactively (stdin DEVNULL, UTF-8, no window)."""
    progress("run: " + " ".join(cmd[:3]) + (" ..." if len(cmd) > 3 else ""))
    kw: dict[str, Any] = {
        "stdin": subprocess.DEVNULL,
        "timeout": timeout,
        "creationflags": _creationflags(),
    }
    if binary_stdout:
        r = subprocess.run(cmd, capture_output=True, **kw)
    else:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    return r


def vicerpf_bin_bytes(vicerpf: Path, args: list[str], *, timeout: int = VICERPF_TIMEOUT) -> bytes:
    r = run_cmd([str(vicerpf), *args], timeout=timeout, binary_stdout=True)
    if r.returncode != 0:
        raise BuildFailure(f"vicerpf {' '.join(args[:2])} failed (rc={r.returncode}): "
                           f"{r.stderr.decode('utf-8', 'replace')[-600:]}", exit_code=2)
    return r.stdout


def vicerpf_text(vicerpf: Path, args: list[str], *, timeout: int = VICERPF_TIMEOUT) -> str:
    r = run_cmd([str(vicerpf), *args], timeout=timeout)
    if r.returncode != 0:
        raise BuildFailure(f"vicerpf {' '.join(args[:2])} failed (rc={r.returncode}): "
                           f"{(r.stderr or '')[-600:]}\n{(r.stdout or '')[-600:]}", exit_code=2)
    return r.stdout or ""


# --------------------------------------------------------------------------- icon normalization
def normalize_stage_icon(raw: bytes) -> tuple[bytes, dict[str, Any]]:
    """Convert editor icon (768x768 PNG per contract) to a clean 512x512 8-bit RGBA PNG for staging."""
    try:
        im = Image.open(io.BytesIO(raw))
        im.load()
    except Exception as e:
        raise BuildFailure(f"icon cannot be decoded by PIL: {e}") from e
    src_w, src_h = im.size
    im = im.convert("RGBA")
    if src_w != src_h:
        s = min(src_w, src_h)
        im = im.crop(((src_w - s) // 2, (src_h - s) // 2, (src_w - s) // 2 + s, (src_h - s) // 2 + s))
    if im.size != (ea.GAME_ICON_SIDE, ea.GAME_ICON_SIDE):
        im = im.resize((ea.GAME_ICON_SIDE, ea.GAME_ICON_SIDE), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=False)
    out = buf.getvalue()
    hdr = ea.png_header(out)
    if hdr is None or hdr[:3] != (ea.GAME_ICON_SIDE, ea.GAME_ICON_SIDE, 8) or hdr[3] != 6:
        raise BuildFailure(f"internal icon normalization failed header check: {hdr}")
    return out, {"source_width": src_w, "source_height": src_h,
                 "staged_width": ea.GAME_ICON_SIDE, "staged_height": ea.GAME_ICON_SIDE,
                 "bytes": len(out), "sha256": sha256_bytes(out), "format": "PNG RGBA 8-bit"}


# --------------------------------------------------------------------------- AWC gates & cache
def check_awc_gates(raw: bytes, stream: str, trackid: int) -> dict[str, Any]:
    """Fail-closed AWC structural gates: cid, codec, MK_TRACKID, beat==cue grid, 640 B packets."""
    expected_cid = na.joaat(stream) & 0x1FFFFFFF
    back = ma.parse_back(raw)
    if back["cid"] != expected_cid:
        raise BuildFailure(f"{stream}: AWC cid {back['cid']:#x} != expected {expected_cid:#x}")
    if (back["channels"], back["codec"], back["rate"]) != (2, 11, 48000):
        raise BuildFailure(f"{stream}: AWC format unexpected ch/codec/rate="
                           f"{back['channels']}/{back['codec']}/{back['rate']}")
    mk = [m for m in back["markers"] if m[0] == ma.MK_TRACKID]
    if len(mk) != 1:
        raise BuildFailure(f"{stream}: MK_TRACKID count {len(mk)} != 1")
    tid_float = struct.unpack("<f", struct.pack("<I", mk[0][1]))[0]
    if tid_float != float(trackid):
        raise BuildFailure(f"{stream}: MK_TRACKID {tid_float} != trackid {trackid}")
    beat = [(m[2] // 48, int(round(struct.unpack("<f", struct.pack("<I", m[1]))[0])))
            for m in back["markers"] if m[0] == ma.MK_BEAT]
    cue = list(ma.cue_grid((back["ns"] // 2) * 1000.0 / 48000.0))
    if beat != cue or len(beat) != 7:
        raise BuildFailure(f"{stream}: beat markers {beat} != stock cue grid {cue}")
    pk = b41.scan_packets(raw)
    if pk["packets"] <= 0 or pk["min"] != 640 or pk["max"] != 640 or pk["over_gate"] != 0 or pk["unique"] != 1:
        raise BuildFailure(f"{stream}: packet gate failed: {pk}")
    streams = na.parse_awc(raw, stream + ".awc")
    if len(streams) != 1 or streams[0].sid != expected_cid:
        raise BuildFailure(f"{stream}: parse_awc stream table unexpected")
    dur_ms = int(streams[0].duration_ms)
    if dur_ms < MIN_DURATION_MS:
        raise BuildFailure(f"{stream}: duration {dur_ms} ms is below minimum {MIN_DURATION_MS} ms for radio markers")
    return {
        "stream": stream, "size": len(raw), "sha256": sha256_bytes(raw),
        "cid": f"0x{back['cid']:08X}", "cid_int": back["cid"], "ns": back["ns"], "samples": back["ns"] // 2,
        "duration_ms": dur_ms, "blocks": back["blocks"], "packets": pk["packets"],
        "packet_min": pk["min"], "packet_max": pk["max"], "over_gate": pk["over_gate"],
        "markers": len(back["markers"]), "mk_trackid": trackid, "cue": [[m, f] for m, f in beat],
        "codec": "Opus (11)", "channels": 2, "rate": 48000,
    }


def _encode_opus(ffmpeg: Path, wav: Path, opus: Path, gain_db: float | None, limit_val: float) -> None:
    cmd = [str(ffmpeg), "-y", "-nostdin", "-hide_banner", "-loglevel", "error", "-i", str(wav), "-vn"]
    if gain_db is not None:
        af = f"volume={gain_db:.4f}dB,alimiter=limit={limit_val:.3f}:attack=10:release=100:level=disabled"
        cmd += ["-af", af]
    cmd += ["-ar", "48000", "-ac", "2", "-c:a", "libopus", "-b:a", "256k", "-vbr", "off",
            "-frame_duration", "20", "-application", "audio", "-compression_level", "10", str(opus)]
    r = run_cmd(cmd, timeout=FFMPEG_TIMEOUT)
    if r.returncode != 0 or not opus.is_file() or opus.stat().st_size == 0:
        raise BuildFailure(f"ffmpeg Opus encode failed (rc={r.returncode}) for {wav.name}: {(r.stderr or '')[-800:]}")


def encode_track_awc(src_audio: Path, stream: str, trackid: int, *,
                     keep_original_loudness: bool = False,
                     cache_dir: Path | None = None,
                     ffmpeg: Path | None = None,
                     tmp_dir: Path,
                     progress: ProgressFn = _noop_progress) -> tuple[bytes, dict[str, Any]]:
    """Encode one source audio file into a gated AWC, using a verified content-keyed disk cache.

    Cache key covers: source file SHA256, stream name, trackid (MK_TRACKID), loudness mode and
    target constants, pipeline version. Unchanged tracks hit cache on rebuild; any change to
    audio bytes, trackid, stream name or loudness settings produces a different key.
    """
    src_audio = Path(src_audio)
    src_sha = sha256_file(src_audio)
    key_obj = {
        "v": AUDIO_PIPE_VERSION, "src_sha256": src_sha, "stream": stream, "trackid": trackid,
        "keep": bool(keep_original_loudness), "target_i": TARGET_I, "tp_ceil": TP_CEIL,
    }
    cache_key = sha256_bytes(json.dumps(key_obj, sort_keys=True).encode("ascii"))
    entry_dir = (Path(cache_dir) / cache_key[:2] / cache_key) if cache_dir is not None else None

    if entry_dir is not None and (entry_dir / "track.awc").is_file() and (entry_dir / "meta.json").is_file():
        try:
            cached_awc = (entry_dir / "track.awc").read_bytes()
            cached_meta = json.loads((entry_dir / "meta.json").read_text(encoding="utf-8"))
            if cached_meta.get("cache_key") == cache_key and cached_meta.get("info", {}).get("sha256") == sha256_bytes(cached_awc):
                gate = check_awc_gates(cached_awc, stream, trackid)
                info = dict(cached_meta["info"])
                info.update(gate)
                info["cache_hit"] = True
                info["cache_key"] = cache_key
                progress(f"audio cache HIT {stream} (trackid {trackid}, {gate['duration_ms']} ms)")
                return cached_awc, info
        except Exception as e:
            progress(f"audio cache entry invalid for {stream} ({e}); re-encoding")

    ff = ffmpeg or find_ffmpeg()[0]
    if ff is None or not Path(ff).is_file():
        raise BuildFailure("ffmpeg not found (expected C:\\ffmpeg\\bin\\ffmpeg.exe or PATH)", exit_code=2)

    tmp_dir.mkdir(parents=True, exist_ok=True)
    sub = Path(tempfile.mkdtemp(prefix="trk_", dir=tmp_dir))
    try:
        wav = sub / "decoded.wav"
        r = run_cmd([str(ff), "-y", "-nostdin", "-hide_banner", "-loglevel", "error", "-i", str(src_audio),
                     "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_f32le", str(wav)], timeout=FFMPEG_TIMEOUT)
        if r.returncode != 0 or not wav.is_file() or wav.stat().st_size < 1024:
            raise BuildFailure(f"ffmpeg decode failed for {stream} (src sha {src_sha[:12]}): {(r.stderr or '')[-600:]}")

        m0 = lm.measure_ebu_r128(wav, Path(ff))
        opus = sub / "encoded.opus"
        hist: list[dict[str, Any]] = []
        gain_applied: float | None = None
        limit_used: float | None = None

        if keep_original_loudness:
            _encode_opus(Path(ff), wav, opus, None, 0.82)
            m1 = lm.measure_ebu_r128(opus, Path(ff))
            gain_applied = 0.0
        else:
            if not math.isfinite(m0["I"]):
                raise BuildFailure(f"{stream}: integrated loudness is {m0['I']} (silent or unmeasurable audio) — "
                                   "cannot normalize to -10.3 LUFS")
            gain = max(-40.0, min(40.0, TARGET_I - m0["I"]))
            limit_val = 0.82
            m1 = {"I": m0["I"], "TP": m0["TP"], "LRA": m0.get("LRA")}
            for it in range(LOUDNESS_MAX_ITERS):
                _encode_opus(Path(ff), wav, opus, gain, limit_val)
                m1 = lm.measure_ebu_r128(opus, Path(ff))
                hist.append({"iter": it, "gain_db": round(gain, 4), "limit": round(limit_val, 3),
                             "I": m1["I"], "TP": m1["TP"]})
                progress(f"{stream} loudness iter {it + 1}: I={m1['I']} LUFS, TP={m1['TP']} dBTP (gain {gain:+.2f} dB)")
                i_ok = math.isfinite(m1["I"]) and abs(m1["I"] - TARGET_I) <= I_TOL
                tp_ok = math.isfinite(m1["TP"]) and m1["TP"] <= TP_CEIL + 1e-9
                if i_ok and tp_ok:
                    gain_applied = round(gain, 4)
                    limit_used = round(limit_val, 3)
                    break
                delta = (TARGET_I - m1["I"]) if math.isfinite(m1["I"]) else 0.0
                delta = max(-8.0, min(8.0, delta))
                if not tp_ok:
                    limit_val = max(0.50, limit_val - 0.02)
                    if m1["TP"] > TP_CEIL and delta > 0:
                        delta = 0.0
                gain += delta
            if gain_applied is None:
                gain_applied = round(gain - delta, 4) if hist else 0.0
                limit_used = round(limit_val, 3)
            if not (math.isfinite(m1["I"]) and abs(m1["I"] - TARGET_I) <= I_TOL):
                raise BuildFailure(f"{stream}: loudness normalization did not converge to {TARGET_I} +/- {I_TOL} LUFS "
                                   f"after {LOUDNESS_MAX_ITERS} iterations (last I={m1['I']}, TP={m1['TP']})")
            if not (math.isfinite(m1["TP"]) and m1["TP"] <= TP_CEIL + 1e-9):
                raise BuildFailure(f"{stream}: true peak {m1['TP']} dBTP above ceiling {TP_CEIL} dBTP after normalization")

        # build_awc with explicit stock-shaped markers
        raw_opus = opus.read_bytes()
        _ch, pre_skip, _packets, granule = ma.parse_ogg(raw_opus)
        samples = granule - pre_skip
        if samples * 1000.0 / 48000.0 < MIN_DURATION_MS:
            raise BuildFailure(f"{stream}: source duration too short ({samples / 48.0:.0f} ms) for radio markers")
        marks = ma.default_markers(samples, trackid)
        raw_awc, _ = ma.build_awc(opus, stream, markers=marks, title_id=trackid)
        gate = check_awc_gates(raw_awc, stream, trackid)

        warns: list[str] = []
        if keep_original_loudness and math.isfinite(m1["TP"]) and m1["TP"] > TP_CEIL:
            warns.append(f"true peak {m1['TP']} dBTP exceeds stock ceiling {TP_CEIL} dBTP (original loudness kept)")

        info: dict[str, Any] = {
            **gate,
            "cache_hit": False, "cache_key": cache_key,
            "source_sha256": src_sha, "source_bytes": src_audio.stat().st_size,
            "loudness_mode": "original" if keep_original_loudness else "normalize_stock",
            "source_loudness": m0, "output_loudness": m1,
            "gain_db": gain_applied, "limit": limit_used,
            "target_lufs": None if keep_original_loudness else TARGET_I,
            "tp_ceiling_dbtp": None if keep_original_loudness else TP_CEIL,
            "iterations": hist, "warnings": warns,
        }
        if entry_dir is not None:
            try:
                entry_dir.mkdir(parents=True, exist_ok=True)
                tmp_a = entry_dir / ("track.awc." + uuid.uuid4().hex[:8] + ".tmp")
                tmp_j = entry_dir / ("meta.json." + uuid.uuid4().hex[:8] + ".tmp")
                tmp_a.write_bytes(raw_awc)
                tmp_j.write_text(json.dumps(json_safe({"cache_key": cache_key, "info": info}),
                                            ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
                os.replace(tmp_a, entry_dir / "track.awc")
                os.replace(tmp_j, entry_dir / "meta.json")
            except OSError as e:
                progress(f"warning: could not write AWC cache for {stream}: {e}")
        progress(f"audio encoded {stream}: {gate['duration_ms']} ms, {len(raw_awc)} B, "
                 f"I={m1['I']} LUFS, TP={m1['TP']} dBTP ({'original' if keep_original_loudness else 'normalized'})")
        return raw_awc, info
    finally:
        b46._remove_tree_safely(sub, tmp_dir.resolve(), "trk_")


# --------------------------------------------------------------------------- AWC reuse & preview
def retarget_awc(raw: bytes, stream: str, trackid: int) -> tuple[bytes, dict[str, Any]]:
    """Rebind a ready AWC to `stream` (cid/sid) and `trackid` (MK_TRACKID) with zero audio re-encoding.

    Patches exactly three header/marker fields produced by make_awc.build_awc:
      1. stream-info table word 1 at 0x24 -> cid | 0x20000000
      2. tag 0x48 music header channel-0 cid u32 at t48_off + 12
      3. the single tag 0xBD MK_TRACKID marker's float32 value
    Opus audio tag 0x55 and block table 0xA3 stay byte-identical. Result is verified by the full
    fail-closed `check_awc_gates` (cid, format, MK_TRACKID, 7-point beat grid, 640 B packets, parse_awc).
    """
    if not isinstance(stream, str) or not re.fullmatch(r"[a-z0-9_]+", stream):
        raise BuildFailure(f"invalid stream name for AWC retarget: {stream!r}")
    if isinstance(trackid, bool) or not isinstance(trackid, int) or not (1 <= trackid <= 1_000_000):
        raise BuildFailure(f"invalid trackid for AWC retarget: {trackid!r}")
    try:
        back = ma.parse_back(raw)
    except Exception as e:
        raise BuildFailure(f"ready AWC header parse failed (unsupported music AWC layout): {e}") from e
    tags = {}
    for i in range(4):
        v = struct.unpack_from("<Q", raw, 0x28 + 8 * i)[0]
        tags[v >> 56] = ((v >> 28) & 0x0FFFFFFF, v & 0x0FFFFFFF)
    if 0x48 not in tags or 0xBD not in tags:
        raise BuildFailure("ready AWC missing 0x48/0xBD tags")
    cid = na.joaat(stream) & 0x1FFFFFFF
    out = bytearray(raw)
    struct.pack_into("<I", out, 0x24, cid | 0x20000000)
    t48_off = tags[0x48][1]
    if t48_off + 28 > len(raw):
        raise BuildFailure("ready AWC 0x48 tag out of range")
    struct.pack_into("<I", out, t48_off + 12, cid)
    bd_size, bd_off = tags[0xBD]
    mk_count = 0
    for rec in range(bd_off, bd_off + bd_size - 15, 16):
        if struct.unpack_from("<I", raw, rec)[0] == ma.MK_TRACKID:
            struct.pack_into("<I", out, rec + 4, ma.f32_bits(float(trackid)))
            mk_count += 1
    if mk_count != 1:
        raise BuildFailure(f"ready AWC MK_TRACKID marker count {mk_count} != 1")
    result = bytes(out)
    info = check_awc_gates(result, stream, trackid)
    info["retargeted_from_sha256"] = sha256_bytes(raw)
    info["opus_audio_sha256"] = sha256_bytes(raw[back["data_off"]:back["data_off"] + back["data_size"]])
    return result, info


def _ogg_crc(data: bytes) -> int:
    """Ogg page CRC (CRC-32 direct, poly 0x04C11DB7, init 0, no reflection, no final xor)."""
    crc = 0
    for b in data:
        crc ^= b << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if crc & 0x80000000 else (crc << 1) & 0xFFFFFFFF
    return crc


def _ogg_page(pkts: list[bytes], granule: int, seq: int, header_type: int, serial: int) -> bytes:
    segs: list[int] = []
    body = bytearray()
    for p in pkts:
        q = len(p)
        while q >= 255:
            segs.append(255)
            q -= 255
        segs.append(q)
        body.extend(p)
    if not segs or len(segs) > 255:
        raise BuildFailure(f"internal Ogg page segment count invalid: {len(segs)}")
    head = bytearray(struct.pack("<4sBBqIIIB", b"OggS", 0, header_type, granule, serial, seq, 0, len(segs)))
    head.extend(bytes(segs))
    page = bytearray(bytes(head) + bytes(body))
    # Ogg header: 0..3 magic, 4 ver, 5 type, 6..13 granule, 14..17 serial, 18..21 seq, 22..25 CRC, 26 nseg
    struct.pack_into("<I", page, 22, _ogg_crc(bytes(page)))
    return bytes(page)


def _ogg_verify_pages(ogg: bytes) -> None:
    """Verify Ogg capture, CRC (offset 22), serial consistency and sequential page numbers."""
    pos = 0
    seq_exp = 0
    serial: int | None = None
    n_pages = 0
    while pos < len(ogg):
        if pos + 27 > len(ogg) or ogg[pos:pos + 4] != b"OggS" or ogg[pos + 4] != 0:
            raise BuildFailure(f"Ogg page sync/version invalid at offset {pos}")
        nseg = ogg[pos + 26]
        if nseg == 0:
            raise BuildFailure("Ogg page has zero segments")
        body = pos + 27 + nseg
        end = body + sum(ogg[pos + 27:body])
        if end > len(ogg):
            raise BuildFailure("Ogg page body exceeds file size")
        want_crc = struct.unpack_from("<I", ogg, pos + 22)[0]
        zeroed = ogg[pos:pos + 22] + b"\0\0\0\0" + ogg[pos + 26:end]
        if _ogg_crc(zeroed) != want_crc:
            raise BuildFailure(f"Ogg page CRC mismatch at offset {pos}")
        ser, seq = struct.unpack_from("<II", ogg, pos + 14)
        if serial is None:
            serial = ser
        elif ser != serial:
            raise BuildFailure("Ogg serial changed across pages")
        if seq != seq_exp:
            raise BuildFailure(f"Ogg page sequence {seq} != expected {seq_exp}")
        seq_exp += 1
        n_pages += 1
        pos = end
    if pos != len(ogg) or n_pages < 3:
        raise BuildFailure("Ogg pages do not cover whole file or lack header pages")


def awc_to_ogg_opus(raw: bytes) -> bytes:
    """Extract Opus packets from a music AWC (tags 0x55/0xA3/0x48) and wrap them into Ogg Opus (.opus).

    Pure stdlib inverse of make_awc.music_data: each block holds `npages` 2 KiB pages of
    `<u16 len><packet>` records; Opus packets themselves are returned untouched. Output plays in
    any Ogg Opus player (Chromium `<audio>`, ffmpeg) and round-trips through `ma.parse_ogg`.
    """
    try:
        back = ma.parse_back(raw)
    except Exception as e:
        raise BuildFailure(f"AWC parse failed for preview: {e}") from e
    if (back["channels"], back["codec"], back["rate"]) != (2, 11, 48000):
        raise BuildFailure(f"AWC preview supports stereo 48 kHz Opus only, got {back}")
    tags = {}
    for i in range(4):
        v = struct.unpack_from("<Q", raw, 0x28 + 8 * i)[0]
        tags[v >> 56] = ((v >> 28) & 0x0FFFFFFF, v & 0x0FFFFFFF)
    d_size, d_off = tags[0x55]
    nblocks = int(back["blocks"])
    bsize = int(back["block_size"])
    page_sz = ma.PAGE
    if nblocks <= 0 or bsize < 4 * page_sz or d_size <= 0 or d_off + d_size > len(raw):
        raise BuildFailure("AWC music data block geometry invalid")

    packets: list[bytes] = []
    for bi in range(nblocks):
        boff = d_off + bi * bsize
        if boff + 24 > d_off + d_size:
            raise BuildFailure(f"AWC block {bi} header beyond data tag")
        hdr = struct.unpack_from("<6I", raw, boff)
        if hdr[0] != 0xFFFFFFFF:
            raise BuildFailure(f"AWC block {bi} magic {hdr[0]:#x} != 0xFFFFFFFF")
        npages = hdr[1]
        hdr_span = ((24 + 4 * npages + page_sz - 1) // page_sz) * page_sz
        pstart = boff + hdr_span
        if npages == 0 or npages >= (bsize // page_sz) or pstart + npages * page_sz > d_off + d_size:
            raise BuildFailure(f"AWC block {bi} page span out of range (npages={npages})")
        for j in range(npages):
            pg = raw[pstart + j * page_sz:pstart + (j + 1) * page_sz]
            c = 0
            while c + 2 <= page_sz:
                ln = struct.unpack_from("<H", pg, c)[0]
                if ln == 0:
                    break
                if c + 2 + ln > page_sz:
                    raise BuildFailure(f"AWC block {bi} page {j} record crosses page boundary")
                packets.append(pg[c + 2:c + 2 + ln])
                c += 2 + ln
            if any(pg[c:]):
                raise BuildFailure(f"AWC block {bi} page {j} non-zero bytes after last record")
    if not packets:
        raise BuildFailure("AWC contains no Opus packets")

    pre_skip = ma.PRE_SKIP
    samples = int(back["ns"]) // 2
    serial = 0x53495836  # "SIX6"
    out = bytearray()
    opus_head = (b"OpusHead" + bytes([1, 2]) + struct.pack("<H", pre_skip)
                 + struct.pack("<I", 48000) + struct.pack("<h", 0) + bytes([0]))
    opus_tags = b"OpusTags" + struct.pack("<II", 0, 0)
    out.extend(_ogg_page([opus_head], 0, 0, 0x02, serial))
    out.extend(_ogg_page([opus_tags], 0, 1, 0x00, serial))
    seq = 2
    cum = 0
    group: list[bytes] = []
    seg_count = 0
    prev_gran = 0
    for idx, p in enumerate(packets):
        segs_p = (len(p) // 255) + 1
        if group and seg_count + segs_p > 255:
            gran = max(prev_gran, pre_skip + cum)
            out.extend(_ogg_page(group, gran, seq, 0x00, serial))
            prev_gran = gran
            seq += 1
            group = []
            seg_count = 0
        group.append(p)
        seg_count += segs_p
        cum += ma.packet_samples(p)
        if idx == len(packets) - 1:
            end_gran = max(prev_gran, pre_skip + samples)
            out.extend(_ogg_page(group, end_gran, seq, 0x04, serial))
            seq += 1
    ogg = bytes(out)
    try:
        _ogg_verify_pages(ogg)
        _ch, ps, parsed_pkts, _gran = ma.parse_ogg(ogg)
        if ps != pre_skip or parsed_pkts != packets or _ch != 2:
            raise BuildFailure("Ogg Opus round-trip packet mismatch")
    except BuildFailure:
        raise
    except Exception as e:
        raise BuildFailure(f"Ogg Opus round-trip failed: {e}") from e
    return ogg


# --------------------------------------------------------------------------- music objects
def build_clean_direct_tl(track_ext_rows: list[int], music_cat_ext_row: int) -> tuple[bytes, list[int]]:
    """Stock-shaped class-17 direct tracklist (b[1]=0x04), size 0x4C + 4*N, N+1 relocations.

    Never clone OUR_TL (0x0F1BFFD1): it is a dirty 200 B resized clone with non-row fields at
    +0x5C/+0x60/+0x68.. which collide with track rows 4/5 when N >= 4.
    Verified against stock clean TL 0x6A5B8C3A (6 tracks, 100 B) and native_author.py 462-474.
    """
    n = len(track_ext_rows)
    if n <= 0:
        raise BuildFailure("tracklist must have at least 1 track")
    b = bytearray(0x4C + 4 * n)
    b[0:8] = bytes.fromhex("110480aaaa000000")  # b[1]=0x04 (bit (b[1]&3)==1 would set skip flag)
    struct.pack_into("<I", b, 0x08, music_cat_ext_row)
    struct.pack_into("<I", b, 0x0C, 0)
    struct.pack_into("<I", b, 0x10, 0x0A00)
    struct.pack_into("<I", b, 0x44, 0xFFFFFFFF)
    struct.pack_into("<I", b, 0x48, n)
    for i, row in enumerate(track_ext_rows):
        struct.pack_into("<I", b, 0x4C + 4 * i, row)
    rels = [0x08] + [0x4C + 4 * i for i in range(n)]
    return bytes(b), rels


def retarget_cached_awc(raw_awc: bytes, stream: str, trackid: int, awc_ref: str,
                        cache_dir: Path | None, *, progress: ProgressFn = _noop_progress
                        ) -> tuple[bytes, dict[str, Any]]:
    """Content-keyed cached wrapper around `retarget_awc` (zero audio re-encoding on every rebuild)."""
    key_obj = {"v": "retarget-awc-v1", "awc_ref": awc_ref, "stream": stream, "trackid": trackid}
    cache_key = sha256_bytes(json.dumps(key_obj, sort_keys=True).encode("ascii"))
    entry_dir = (Path(cache_dir) / cache_key[:2] / cache_key) if cache_dir is not None else None
    if entry_dir is not None and (entry_dir / "track.awc").is_file() and (entry_dir / "meta.json").is_file():
        try:
            cached_awc = (entry_dir / "track.awc").read_bytes()
            cached_meta = json.loads((entry_dir / "meta.json").read_text(encoding="utf-8"))
            if cached_meta.get("cache_key") == cache_key and cached_meta.get("info", {}).get("sha256") == sha256_bytes(cached_awc):
                gate = check_awc_gates(cached_awc, stream, trackid)
                info = dict(cached_meta["info"])
                info.update(gate)
                info["cache_hit"] = True
                info["imported_reuse"] = True
                progress(f"imported AWC cache HIT {stream} (trackid {trackid}, {gate['duration_ms']} ms)")
                return cached_awc, info
        except Exception as e:
            progress(f"retarget cache entry invalid for {stream} ({e}); retargeting again")

    result, gate = retarget_awc(raw_awc, stream, trackid)
    info = {
        **gate,
        "cache_hit": False, "cache_key": cache_key, "imported_reuse": True,
        "source_sha256": awc_ref, "source_bytes": len(raw_awc),
        "loudness_mode": "imported_original", "iterations": [], "warnings": [],
        "target_lufs": None, "tp_ceiling_dbtp": None,
    }
    if entry_dir is not None:
        try:
            entry_dir.mkdir(parents=True, exist_ok=True)
            tmp_a = entry_dir / ("track.awc." + uuid.uuid4().hex[:8] + ".tmp")
            tmp_j = entry_dir / ("meta.json." + uuid.uuid4().hex[:8] + ".tmp")
            tmp_a.write_bytes(result)
            tmp_j.write_text(json.dumps(json_safe({"cache_key": cache_key, "info": info}),
                                        ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
            os.replace(tmp_a, entry_dir / "track.awc")
            os.replace(tmp_j, entry_dir / "meta.json")
        except OSError as e:
            progress(f"warning: could not write retarget cache for {stream}: {e}")
    progress(f"imported AWC retargeted {stream}: {gate['duration_ms']} ms, {len(result)} B (no re-encoding)")
    return result, info


def preview_imported_awc(awc_ref: str, *, store_dir: Path | None = None,
                         preview_dir: Path | None = None) -> dict[str, Any]:
    """Convert an imported store AWC to cached Ogg Opus (.opus) for in-editor listening.

    Read-only for the store AWC; writes only a regenerable `.opus` cache file under `cache/preview`.
    Returns `path` so the Electron bridge can verify containment under its own cache root before
    reading bytes back to the renderer.
    """
    if not isinstance(awc_ref, str) or not re.fullmatch(r"[0-9a-f]{64}", awc_ref):
        raise BuildFailure("awcRef must be 64 lowercase hex characters", exit_code=2)
    store = (Path(store_dir).resolve() if store_dir is not None else imported_awc_store_dir().resolve())
    src = (store / f"{awc_ref}.awc").resolve()
    if src.parent != store:
        raise BuildFailure("imported AWC path escapes store directory", exit_code=2)
    if not src.is_file():
        raise BuildFailure(f"imported AWC not found in local store: {awc_ref}", exit_code=2)
    pdir = (Path(preview_dir).resolve() if preview_dir is not None else default_preview_dir())
    out_path = (pdir / f"{awc_ref}.opus").resolve()
    if out_path.parent != pdir:
        raise BuildFailure("preview path escapes preview cache directory", exit_code=2)
    raw = src.read_bytes()
    if sha256_bytes(raw) != awc_ref:
        raise BuildFailure("imported AWC content does not match its SHA-256 reference")
    cached = False
    if out_path.is_file() and out_path.stat().st_size > 64:
        ogg = out_path.read_bytes()
        try:
            _ogg_verify_pages(ogg)
            _c, _p, pkts, _g = ma.parse_ogg(ogg)
            if pkts and _c == 2:
                cached = True
            else:
                ogg = b""
        except Exception:
            ogg = b""
    else:
        ogg = b""
    if not cached:
        ogg = awc_to_ogg_opus(raw)
        pdir.mkdir(parents=True, exist_ok=True)
        tmp = out_path.with_name(out_path.name + "." + uuid.uuid4().hex[:8] + ".tmp")
        tmp.write_bytes(ogg)
        os.replace(tmp, out_path)
    _ch, _ps, _pkts, gran = ma.parse_ogg(ogg)
    dur_ms = max(0, int(round(max(0, gran - _ps) * 1000.0 / 48000.0)))
    return {
        "ok": True, "command": "awc-preview", "awcRef": awc_ref, "path": str(out_path),
        "preview_root": str(pdir), "bytes": len(ogg), "sha256": sha256_bytes(ogg),
        "duration_ms": dur_ms, "cache_hit": cached,
    }


# --------------------------------------------------------------------------- local layer import
def _u32(b: bytes | bytearray, off: int) -> int:
    return struct.unpack_from("<I", b, off)[0]


def _c14_hashes(m: "na.Meta") -> list[int]:
    if ea.CLASS14_HASH not in m.by_hash:
        raise BuildFailure("class-14 registry missing in music_common")
    c14 = m.objects[m.by_hash[ea.CLASS14_HASH]]
    if c14.cls != 14 or c14.size < 8:
        raise BuildFailure("class-14 object shape invalid")
    count = m.data[c14.off + 5]
    out: list[int] = []
    for i in range(count):
        r = _u32(m.data, c14.off + 8 + 4 * i)
        if r < len(m.ext):
            out.append(m.ext[r][0])
    return out


def _clean_text(s: Any, max_chars: int) -> str:
    if not isinstance(s, str):
        return ""
    t = ea.CONTROL_RE.sub("", s).strip()
    return t[:max_chars].rstrip()


def _label_lookup(labels_by_loc: dict[str, dict[str, str]], key: str, max_chars: int) -> str:
    ordered = ["american"] + [l for l in LOCALES if l != "american"]
    for loc in ordered:
        v = _clean_text(labels_by_loc.get(loc, {}).get(key), max_chars)
        if v:
            return v
    return ""


def _awc_file_summary(path: Path) -> dict[str, Any] | None:
    """Read only the AWC header/tag table and 0xBD markers block (never loads MBs of Opus audio)."""
    try:
        fsize = path.stat().st_size
        if fsize < 0x100:
            return None
        with open(path, "rb") as f:
            hdr = f.read(0x48)
            if len(hdr) < 0x48 or hdr[:4] != b"ADAT":
                return None
            flags, n, end = struct.unpack_from("<III", hdr, 4)
            if flags != ma.FLAGS or n != 2 or not (0x48 <= end <= 0x1000):
                return None
            tags: dict[int, tuple[int, int]] = {}
            for i in range(4):
                v = struct.unpack_from("<Q", hdr, 0x28 + 8 * i)[0]
                tags[v >> 56] = ((v >> 28) & 0x0FFFFFFF, v & 0x0FFFFFFF)
            if 0x48 not in tags or 0xBD not in tags:
                return None
            _t48_sz, t48_off = tags[0x48]
            bd_sz, bd_off = tags[0xBD]
            if t48_off + 28 > fsize or bd_sz <= 0 or bd_sz > 4_000_000 or bd_off + bd_sz > fsize:
                return None
            f.seek(t48_off)
            t48 = f.read(28)
            if len(t48) < 28:
                return None
            cid = _u32(t48, 12)
            f.seek(bd_off)
            bd = f.read(bd_sz)
        tid: int | None = None
        for rec in range(0, len(bd) - 15, 16):
            if struct.unpack_from("<I", bd, rec)[0] == ma.MK_TRACKID:
                val = struct.unpack("<f", struct.pack("<I", struct.unpack_from("<I", bd, rec + 4)[0]))[0]
                if 1.0 <= val <= 1_000_000.0 and abs(val - round(val)) < 1e-3:
                    tid = int(round(val))
                break
        return {"path": path, "cid": cid, "trackid": tid, "size": fsize, "stem": path.stem}
    except OSError:
        return None


def _store_imported_awc(store: Path, raw: bytes, expected_sha: str) -> Path:
    store.mkdir(parents=True, exist_ok=True)
    dst = (store / f"{expected_sha}.awc").resolve()
    if dst.parent != store:
        raise BuildFailure("imported AWC store path escapes store root", exit_code=2)
    if dst.is_file() and dst.stat().st_size == len(raw):
        return dst
    tmp = store / f".{expected_sha}.{uuid.uuid4().hex[:8]}.tmp"
    tmp.write_bytes(raw)
    os.replace(tmp, dst)
    return dst


def _load_layer_labels(layer_dir: Path) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    g_by: dict[str, dict[str, str]] = {}
    t_by: dict[str, dict[str, str]] = {}
    for loc in LOCALES:
        d = layer_dir / f"data.rpf/data/lang/{loc}_final.rpf"
        for kind, dest in (("global", g_by), ("trackid", t_by)):
            p = d / f"{kind}.zldbmt.json"
            out: dict[str, str] = {}
            if p.is_file():
                try:
                    raw = json.loads(p.read_text(encoding="utf-8"))
                    if isinstance(raw, dict):
                        for k, v in raw.items():
                            if isinstance(v, str):
                                out[ea.canon_label_key(k)] = v
                except (OSError, ValueError):
                    pass
            dest[loc] = out
    return g_by, t_by


def _import_icon_base64(icon_path: Path) -> str | None:
    try:
        im = Image.open(icon_path)
        im.load()
        im = im.convert("RGBA")
        w, h = im.size
        if w <= 0 or h <= 0:
            return None
        s = min(w, h)
        im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
        if im.size != (ea.ICON_SIDE, ea.ICON_SIDE):
            im = im.resize((ea.ICON_SIDE, ea.ICON_SIDE), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=False)
        return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return None


def _station_tl_rows(m: "na.Meta", st_b: bytes) -> list[int]:
    """Find a class-17 TL referenced by a station's 19 slots and return its track ext rows (cls 15)."""
    tl_hash: int | None = None
    for slot in range(19):
        off = 0x40 + 12 * slot
        if off + 4 > len(st_b):
            break
        row = _u32(st_b, off)
        if row < len(m.ext) and m.ext[row][1] == 4:
            h = m.ext[row][0]
            idx = m.by_hash.get(h)
            if idx is not None and m.objects[idx].cls == 17:
                tl_hash = h
                break
    if tl_hash is None:
        return []
    tl_obj = m.objects[m.by_hash[tl_hash]]
    tl_b = m.obj_bytes(tl_obj)
    rows: list[int] = []
    n_decl = _u32(tl_b, 0x48) if len(tl_b) >= 0x4C else 0
    if 0 < n_decl <= ea.LIMITS["tracks"] and 0x4C + 4 * n_decl <= len(tl_b):
        cand = [_u32(tl_b, 0x4C + 4 * i) for i in range(n_decl)]
    else:
        cand = [_u32(tl_b, off) for off in range(0x4C, len(tl_b) - 3, 4)]
    seen: set[int] = set()
    for r in cand:
        if r in seen or r >= len(m.ext) or m.ext[r][1] != 4:
            continue
        idx = m.by_hash.get(m.ext[r][0])
        if idx is not None and m.objects[idx].cls == 15:
            seen.add(r)
            rows.append(r)
    return rows


def import_layer_stations(layer_dir: Path, stock_staging: Path, *,
                          store_dir: Path | None = None,
                          progress: ProgressFn = _noop_progress) -> dict[str, Any]:
    """Import custom (non-stock) stations from a LOCAL staged-format layer/package folder on disk.

    Generic and strictly user-initiated: discovers custom `class-14` stations (layer `class-14` minus
    clean-stock `class-14`), reads names in all 13 locales, icon PNG, track order + titles/artists, and
    reuses each track's ready AWC by copying it (content-addressed by SHA-256, verified) into the local
    imported-AWC store (`store_dir`). Audio is NEVER re-encoded and never bundled into git/installers.

    `layer_dir` and `stock_staging` are strictly READ-ONLY. Only `store_dir` (default
    `<editor home>/state/imported-awc`) is written, and it is refused if it overlaps `layer_dir`,
    `stock_staging`, or the game folder.
    """
    layer_dir = Path(layer_dir).expanduser().resolve()
    stock_staging = Path(stock_staging).expanduser().resolve()
    store = Path(store_dir).expanduser().resolve() if store_dir is not None else imported_awc_store_dir()
    issues: list[dict[str, Any]] = []

    def warn(code: str, message: str, where: str | None = None) -> None:
        issues.append({"level": "warning", "code": code, "message": message, "where": where})

    if not layer_dir.is_dir():
        raise BuildFailure(f"layer folder does not exist: {layer_dir}", exit_code=2)
    if layer_dir.is_symlink():
        raise BuildFailure(f"refusing symlink layer folder: {layer_dir}", exit_code=2)
    for label, other in (("layer folder", layer_dir), ("stock staging", stock_staging),
                         ("game folder", DEFAULT_GAME_DIR)):
        if _paths_overlap(store, other):
            raise BuildFailure(f"imported AWC store {store} overlaps {label} {other} — refusing to write there",
                               exit_code=2)
    layer_music_path = layer_dir / MUSIC
    stock_music_path = stock_staging / MUSIC
    if not layer_music_path.is_file():
        raise BuildFailure(f"layer music_common is missing: {layer_music_path}", exit_code=2)
    if not stock_music_path.is_file():
        raise BuildFailure(f"clean stock base music_common is missing (needed to tell stock from custom): "
                           f"{stock_music_path}", exit_code=2)

    progress("import: parsing layer and clean-stock music_common")
    try:
        m_layer = na.Meta(layer_music_path.read_bytes(), "import-layer-music")
        m_stock = na.Meta(stock_music_path.read_bytes(), "import-stock-music")
    except na.NativeError as e:
        raise BuildFailure(f"cannot parse layer metadata for import: {e}") from e
    if m_layer.schema != na.SCHEMA_MUSIC or m_stock.schema != na.SCHEMA_MUSIC:
        raise BuildFailure("music_common schema is not 86")

    stock_c14 = set(_c14_hashes(m_stock))
    layer_c14 = _c14_hashes(m_layer)
    order_idx = {h: i for i, h in enumerate(layer_c14)}
    seen_h: set[int] = set()
    for h in layer_c14:
        if h in stock_c14 or h in seen_h or h not in m_layer.by_hash:
            continue
        o = m_layer.objects[m_layer.by_hash[h]]
        if o.cls != 16 or o.size < 0x44:
            continue
        seen_h.add(h)

    g_by, t_by = _load_layer_labels(layer_dir)

    awc_dir = layer_dir / AWC_DIR_REL
    awc_list: list[dict[str, Any]] = []
    if awc_dir.is_dir():
        for p in sorted(awc_dir.glob("*.awc")):
            if p.is_file() and not p.is_symlink():
                s = _awc_file_summary(p)
                if s is not None:
                    awc_list.append(s)
    awc_by_tid: dict[int, list[dict[str, Any]]] = {}
    for s in awc_list:
        if s["trackid"] is not None:
            awc_by_tid.setdefault(int(s["trackid"]), []).append(s)

    icon_dir = layer_dir / ICON_DIR_REL
    icon_by_hash: dict[int, Path] = {}
    if icon_dir.is_dir():
        for p in sorted(icon_dir.glob("*.png")):
            if p.is_file():
                icon_by_hash.setdefault(na.joaat(p.stem), p)

    ordered_custom_hashes = sorted(
        seen_h,
        key=lambda h: (_u32(m_layer.data, m_layer.objects[m_layer.by_hash[h]].off + 0x0C), order_idx[h]),
    )
    progress(f"import: found {len(ordered_custom_hashes)} custom class-16 candidate(s) above stock ({len(stock_c14)} stock refs)")
    out_stations: list[dict[str, Any]] = []
    skipped_stations = 0

    for st_hash in ordered_custom_hashes:
        s_idx = m_layer.by_hash[st_hash]
        st_obj = m_layer.objects[s_idx]
        st_b = m_layer.obj_bytes(st_obj)
        src_wheel = _u32(st_b, 0x0C)
        if src_wheel >= ea.RADIO_OFF_WHEEL_POS:
            continue
        st_key = ea.hx(st_hash)
        name_locales: dict[str, str] = {}
        for loc in LOCALES:
            nm = _clean_text(g_by.get(loc, {}).get(st_key), ea.LIMITS["name_chars"])
            if nm:
                name_locales[loc] = nm
        name = name_locales.get("american") or next(iter(name_locales.values()), "")
        if not name:
            warn("import_name_fallback", f"station 0x{st_hash:08X} has no name label; using hex label as name",
                 st_key)
            name = f"Station {st_hash:08X}"
            name_locales = {}

        tr_rows = _station_tl_rows(m_layer, st_b)
        tracks_out: list[dict[str, Any]] = []
        for ti_pos, r in enumerate(tr_rows, 1):
            th = m_layer.ext[r][0]
            t_idx = m_layer.by_hash[th]
            tr_b = m_layer.obj_bytes(m_layer.objects[t_idx])
            if len(tr_b) < 0x14:
                warn("import_track_short", f"track object 0x{th:08X} too short", st_key)
                continue
            sound_row = _u32(tr_b, 0x0C)
            sound_hash = m_layer.ext[sound_row][0] if sound_row < len(m_layer.ext) else None
            trackid: int | None = None
            if sound_hash is not None:
                rtt_idx = m_layer.by_hash.get(na.joaat(f"RTT_{sound_hash:08X}"))
                if rtt_idx is not None:
                    rb = m_layer.obj_bytes(m_layer.objects[rtt_idx])
                    if len(rb) >= 20 and _u32(rb, 8) == 1 and _u32(rb, 12) == 1:
                        cand_tid = _u32(rb, 16)
                        if 1 <= cand_tid <= 1_000_000:
                            trackid = cand_tid

            # Inline fallbacks from class-12 title (+0x10 in class-15) and class-7 tag
            inline_title = ""
            inline_artist = ""
            title_row = _u32(tr_b, 0x10)
            if title_row < len(m_layer.ext):
                tit_idx = m_layer.by_hash.get(m_layer.ext[title_row][0])
                if tit_idx is not None and m_layer.objects[tit_idx].cls == 12:
                    tit_b = m_layer.obj_bytes(m_layer.objects[tit_idx])
                    inline_title = tit_b[12:].split(b"\x00", 1)[0].decode("ascii", "ignore").strip()
                    if len(tit_b) >= 0x68:
                        tag_row = _u32(tit_b, 0x64)
                        if tag_row < len(m_layer.ext):
                            tag_idx = m_layer.by_hash.get(m_layer.ext[tag_row][0])
                            if tag_idx is not None:
                                tag_b = m_layer.obj_bytes(m_layer.objects[tag_idx])
                                inline_artist = tag_b[5:].split(b"\x00", 1)[0].decode("ascii", "ignore").strip()

            title = _label_lookup(t_by, ea.hx(na.joaat(f"{trackid}S")), ea.LIMITS["title_chars"]) if trackid else ""
            artist = _label_lookup(t_by, ea.hx(na.joaat(f"{trackid}A")), ea.LIMITS["artist_chars"]) if trackid else ""
            title = title or _clean_text(inline_title, ea.LIMITS["title_chars"]) or f"Track {ti_pos}"
            artist = artist or _clean_text(inline_artist, ea.LIMITS["artist_chars"]) or "Unknown Artist"

            cands = awc_by_tid.get(trackid, []) if trackid is not None else []
            if not cands:
                warn("import_track_no_awc",
                     f"track {ti_pos} ({title!r}, trackid={trackid}) has no matching AWC in layer flash_fm folder",
                     st_key)
                continue
            cand = cands[0]
            awc_path: Path = cand["path"]
            if cand["size"] > ea.LIMITS["audio_bytes"]:
                warn("import_awc_too_large", f"AWC {awc_path.name} exceeds size limit", st_key)
                continue
            try:
                raw_awc = awc_path.read_bytes()
            except OSError as e:
                warn("import_awc_unreadable", f"cannot read {awc_path.name}: {e}", st_key)
                continue
            awc_sha = sha256_bytes(raw_awc)
            probe_stream = f"imp{st_hash:08x}_{ti_pos:04d}"
            probe_tid = trackid if trackid is not None else 500_000
            try:
                _rt_bytes, gate = retarget_awc(raw_awc, probe_stream, probe_tid)
            except BuildFailure as e:
                warn("import_awc_unsupported", f"AWC {awc_path.name} is not a compatible editor music AWC: {e}", st_key)
                continue
            _store_imported_awc(store, raw_awc, awc_sha)
            tracks_out.append({
                "title": title, "artist": artist, "durationMs": int(gate["duration_ms"]),
                "awcRef": awc_sha, "size": len(raw_awc),
                "originalTrackid": trackid, "originalStream": cand["stem"],
                "loudnessMode": "imported_original",
            })

        if not tracks_out:
            skipped_stations += 1
            warn("import_station_no_tracks", f"station {name!r} (0x{st_hash:08X}) yielded 0 importable tracks — skipped",
                 st_key)
            continue

        icon_b64: str | None = None
        ip = icon_by_hash.get(st_hash)
        if ip is not None:
            icon_b64 = _import_icon_base64(ip)
        if not icon_b64:
            warn("import_icon_missing", f"no icon PNG matching {st_key} found in layer ttdb_ui.ttpf folder — "
                 "choose an icon in the editor before building", st_key)

        out_stations.append({
            "sourceHash": st_key, "sourceWheelPos": src_wheel,
            "name": name, "nameLocales": name_locales,
            "iconPngBase64": icon_b64, "iconLabel": ip.stem if ip is not None else None,
            "keepOriginalLoudness": False,
            "tracks": tracks_out,
            "totalAwcBytes": sum(t["size"] for t in tracks_out),
        })

    return {
        "ok": True, "command": "import-layer", "layer_dir": str(layer_dir),
        "stock_staging": str(stock_staging), "store_dir": str(store),
        "stock_class14_hashes": len(stock_c14), "layer_class14_count": len(layer_c14),
        "custom_candidates": len(ordered_custom_hashes), "stations_found": len(out_stations),
        "stations_skipped": skipped_stations,
        "awc_files_scanned": len(awc_list), "tracks_found": sum(len(s["tracks"]) for s in out_stations),
        "stations": out_stations, "issues": issues, "warnings": issues,
    }


def list_import_candidates(*, vodka_mods: Path | None = None, editor_home: Path | None = None,
                           stock_staging: Path | None = None, limit: int = 20) -> dict[str, Any]:
    """Read-only discovery of local layer/package folders the user might want to import from.

    Never imports automatically; returns candidate folder paths for the UI list. Only shallow,
    bounded directory checks are performed (no archive parsing, no writes).
    """
    home = Path(editor_home).expanduser().resolve() if editor_home is not None else default_editor_home().resolve()
    vm = Path(vodka_mods).expanduser().resolve() if vodka_mods is not None else DEFAULT_VODKA_MODS.resolve()
    stock = Path(stock_staging).expanduser().resolve() if stock_staging is not None else Path(DEFAULT_BASE_STAGING).resolve()
    cands: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(path: Path, kind: str) -> None:
        try:
            r = path.resolve()
        except OSError:
            return
        key = str(r).lower()
        if key in seen or not r.is_dir():
            return
        man_p = r / MAN
        music_p = r / MUSIC
        if not man_p.is_file() and not music_p.is_file():
            return
        name = r.name
        version = None
        if man_p.is_file():
            try:
                m = json.loads(man_p.read_text(encoding="utf-8-sig"))
                if isinstance(m, dict):
                    name = str(m.get("name") or name)
                    version = m.get("version")
            except (OSError, ValueError):
                pass
        try:
            mtime = r.stat().st_mtime
        except OSError:
            mtime = 0.0
        seen.add(key)
        cands.append({"layer_dir": str(r), "name": name, "version": version if isinstance(version, str) else None,
                      "kind": kind, "modified": mtime})

    # 1. VODKA installed packages
    pkgs = vm / "vicerpf" / "packages"
    if pkgs.is_dir():
        for p in sorted(pkgs.iterdir()):
            add(p, "vodka_package")
    # 2. Editor previous staging builds (newest first)
    builds_root = home / "staging-builds"
    if builds_root.is_dir():
        bdirs = [p for p in builds_root.iterdir() if p.is_dir() and p.name.startswith("build-")]
        try:
            bdirs.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        except OSError:
            pass
        for p in bdirs[:8]:
            add(p, "staging_build")
    # 3. Rollback backups (`backups/<target>/<stamp>/package` or `backups/<target>/<stamp>`)
    backups = home / "backups"
    if backups.is_dir():
        for tdir in sorted(backups.iterdir()):
            if not tdir.is_dir():
                continue
            for sdir in sorted(tdir.iterdir()):
                if not sdir.is_dir():
                    continue
                if (sdir / "package").is_dir():
                    add(sdir / "package", "backup")
                else:
                    add(sdir, "backup")

    cands.sort(key=lambda c: c["modified"], reverse=True)
    cands = cands[: max(1, min(int(limit), 50))]
    return {
        "ok": True, "command": "list-import-candidates",
        "stock_staging": str(stock), "stock_staging_ok": (stock / "vicerpf-mod.json").is_file(),
        "candidates": cands,
    }


# --------------------------------------------------------------------------- music objects
def build_station_class16(st_hash: int, wheel_pos: int, tl_row: int, music_cat_row: int,
                          c30_row: int) -> bytes:
    """Pure-synthesized 408 B music-only class-16 station (NO PM template dependency).

    Byte layout matches the proven music-only station recipe field-for-field (golden-verified
    byte-identical against PM 0xEC536D31 in tests): flags_byte=3 (+0x184), tag depth 6 (+0x38),
    19 slots -> `tl_row` with 0xFFFFFFFF sentinel, 10 pairs (music_cat_row, 10485) at 0x128,
    music-only class-30 program map row at +0x18, music category row at +0x17C, 47 relocs
    (`EXPECTED_ST_REL`).
    """
    b = bytearray(STATION_SIZE)
    b[0:8] = bytes.fromhex("1000a0aaaa000000")
    struct.pack_into("<I", b, 0x08, st_hash)
    struct.pack_into("<I", b, 0x0C, wheel_pos)
    struct.pack_into("<I", b, 0x10, 0xBF800000)  # -1.0f
    struct.pack_into("<I", b, 0x14, 8829)
    struct.pack_into("<I", b, 0x18, c30_row)
    struct.pack_into("<I", b, 0x1C, 10342)
    struct.pack_into("<I", b, 0x20, 10260)
    struct.pack_into("<I", b, 0x24, 10261)
    struct.pack_into("<I", b, 0x28, 10307)
    struct.pack_into("<I", b, 0x2C, 0xFFFFFFFF)
    struct.pack_into("<I", b, 0x30, 10308)
    # +0x34 = 0 (untouched); +0x38 tag depth 6; +0x3C slot count 19
    struct.pack_into("<II", b, 0x38, 6, 19)
    for slot in range(19):
        struct.pack_into("<III", b, 0x40 + 12 * slot, tl_row, 0xFFFFFFFF, 0)
    # slot 18 ends at 0x124 (its 3rd word 0x120 = 0); +0x124 pair count = 10
    struct.pack_into("<I", b, 0x124, 10)
    for i in range(10):
        struct.pack_into("<II", b, 0x128 + 8 * i, music_cat_row, SILENT_PAIR_ROW)
    struct.pack_into("<I", b, 0x178, 1)
    struct.pack_into("<I", b, 0x17C, music_cat_row)
    struct.pack_into("<I", b, 0x180, 64)
    struct.pack_into("<I", b, 0x184, 3)
    return bytes(b)


# --------------------------------------------------------------------------- music_common patch
def patch_music_common(raw: bytes, stations_in: list[dict[str, Any]], tracks_in: list[dict[str, Any]],
                       tracks_by_station: dict[str, list[dict[str, Any]]]) -> tuple[bytes, dict[str, Any]]:
    """Generalized schema-86 builder on clean stock (or stock-derived) music_common — PM-free.

    Adds K class-16 stations + K clean class-17 direct TLs + 5 objects per track + (once on clean
    stock) shared music-only class-31/class-30 program; class-14 gets K new refs appended at its
    end (u8 count <= 255); all stock objects (except class-14 growth) and all stock ext rows are
    byte-identical (offsets at/after insert shift by +4*K). Stock `data` is byte-packed (stock
    data_len % 4 may be 3 and stock relocs sit at all byte alignments), so the appended region is
    first padded with 1–3 zero bytes to a 4-byte boundary: class-16 must sit at data off % 4 == 0
    (parser 0xF3D620 rounds the pointer up; sessions 39/129), and all new object sizes are multiples
    of 4, so every new object is 4-byte aligned. Relocations are exact byte offsets `8 + obj_off + rel`.
    """
    m = na.Meta(raw, "stage2-base-music")
    if m.schema != na.SCHEMA_MUSIC:
        raise BuildFailure(f"expected schema 86 music_common, got {m.schema}")
    K = len(stations_in)
    if K <= 0 or not tracks_in:
        raise BuildFailure("patch_music_common needs at least 1 station and 1 track")
    if m.ext_rel != sorted(set(m.ext_rel)):
        raise BuildFailure("source music ext_rel is not strictly sorted unique")

    for row, exp_h, exp_k in STATION_HEADER_EXT:
        if row >= len(m.ext) or m.ext[row] != (exp_h, exp_k):
            got = m.ext[row] if row < len(m.ext) else None
            raise BuildFailure(f"stock class-16 header ext anchor row {row} is {got}, expected {(exp_h, exp_k)}")
    if SILENT_PAIR_ROW >= len(m.ext) or m.ext[SILENT_PAIR_ROW] != (SILENT_PAIR_HASH, 4):
        raise BuildFailure(f"silent pair ext row {SILENT_PAIR_ROW} is not {(SILENT_PAIR_HASH, 4)}")

    mc_rows = [i for i, x in enumerate(m.ext) if x == (MUSIC_CAT_HASH, 4)]
    if not mc_rows:
        raise BuildFailure("music category ext row (0x2BE42A81, kind 4) missing from music_common")
    music_cat_row = min(mc_rows)

    c14 = m.objects[m.by_hash[ea.CLASS14_HASH]]
    if c14.cls != 14 or c14.size != 8 + 4 * m.data[c14.off + 5]:
        raise BuildFailure("class-14 object shape mismatch")
    count_before = m.data[c14.off + 5]
    if count_before + K > ea.CLASS14_MAX_COUNT:
        raise BuildFailure(f"class-14 count {count_before} + {K} > 255")

    insert_at = c14.off + c14.size
    if insert_at not in {off for _, off in m.index}:
        raise BuildFailure("class-14 is not immediately followed by an indexed object")
    shift_at = 8 + insert_at
    relset = set(m.ext_rel)
    if shift_at in relset:
        raise BuildFailure("shift_at already present in music ext_rel")
    for i in range(count_before):
        if (8 + c14.off + 8 + 4 * i) not in relset:
            raise BuildFailure(f"class-14 existing ref {i} missing ext_rel")

    # ---- ext row plan ---------------------------------------------------------
    new_ext = list(m.ext)
    ext_set = set(new_ext)

    def add_ext(h: int, kind: int) -> int:
        if (h, kind) in ext_set:
            raise BuildFailure(f"ext row {(hx(h), kind)} already exists in base music_common")
        row = len(new_ext)
        new_ext.append((h, kind))
        ext_set.add((h, kind))
        return row

    # Shared music-only program (class-31 + class-30): appended once on clean stock where it is
    # absent (PM kept its class-30 at row 98224, which does NOT exist on clean stock); reused if
    # building on a base that already has it. Allocated FIRST so c31/c30 ext rows are deterministic.
    prog_reused = False
    c31_row = -1
    if b43.OUR_C30_HASH in m.by_hash:
        c30_rows = [i for i, (h, k) in enumerate(m.ext) if h == b43.OUR_C30_HASH and k == 4]
        if not c30_rows:
            raise BuildFailure("existing music-only class-30 object has no ext row")
        c30_row = min(c30_rows)
        prog_reused = True
    else:
        if b43.OUR_C31_HASH in m.by_hash or b43.OUR_C31_HASH in {h for h, _ in m.ext}:
            raise BuildFailure("music-only class-31 hash exists partially in base music_common")
        if music_cat_row != b43.MUSIC_CAT_ROW:
            raise BuildFailure(f"music category row {music_cat_row} != {b43.MUSIC_CAT_ROW} required for program map")
        if b43.STOCK_WEIGHT_SUBREF_ROW >= len(m.ext) or \
                m.ext[b43.STOCK_WEIGHT_SUBREF_ROW] != (b43.STOCK_WEIGHT_SUBREF_HASH, 4):
            raise BuildFailure("stock weight subref ext row 11099 (0xD5DC2864) changed")
        w_idx = m.by_hash.get(b43.STOCK_WEIGHT_SUBREF_HASH)
        w_obj = m.objects[w_idx] if w_idx is not None else None
        if w_obj is None or w_obj.cls != 33 or w_obj.size != 12:
            raise BuildFailure("stock weight subref 0xD5DC2864 is not a 12-byte class-33 object")
        wb = m.obj_bytes(w_obj)
        w_val = struct.unpack_from("<f", wb, 8)[0]
        if (wb[1] & 3) != 0 or w_val != 1.0:
            raise BuildFailure("stock weight subref is not a neutral 1.0 weight")
        c31_row = add_ext(b43.OUR_C31_HASH, 4)
        c30_row = add_ext(b43.OUR_C30_HASH, 4)

    track_rows: list[dict[str, int]] = []
    for t in tracks_in:
        r_sound = add_ext(t["sound_hash"], 2)
        r_title = add_ext(t["title_hash"], 4)
        r_tag = add_ext(t["tag_hash"], 4)
        r_track = add_ext(t["track_hash"], 4)
        track_rows.append({"sound": r_sound, "title": r_title, "tag": r_tag, "track": r_track})

    st_runtime: list[dict[str, Any]] = []
    for s in stations_in:
        st_hash = s["identity"]["station"]["hash"]
        tl_hash = s["identity"]["station"]["tracklist"]["hash"]
        if tl_hash in m.by_hash:
            raise BuildFailure(f"TL hash {tl_hash:#x} collides with base music objects")
        r_tl = add_ext(tl_hash, 4)
        r_st = add_ext(st_hash, 4)
        st_runtime.append({"st_hash": st_hash, "tl_hash": tl_hash, "tl_row": r_tl, "st_row": r_st,
                           "wheel_pos": s["identity"]["station"]["wheel_pos"], "slug": s["identity"]["station"]["slug"]})

    # ---- step 1: class-14 insert ----------------------------------------------
    data = bytearray(m.data)
    data[c14.off + 5] = count_before + K
    st_ext_rows = [sr["st_row"] for sr in st_runtime]
    data[insert_at:insert_at] = b"".join(na.p32(r) for r in st_ext_rows)
    index_work = [(h, off + 4 * K if off >= insert_at else off) for h, off in m.index]
    rel_work = [f + 4 * K if f >= shift_at else f for f in m.ext_rel]
    rel_work += [shift_at + 4 * i for i in range(K)]

    # ---- step 2: append new objects at final offsets --------------------------
    new_objs: list[tuple[str, int, bytes, list[int]]] = []  # (kind_label, hash, bytes, rels_in_obj)
    if not prog_reused:
        c31_bytes = b43.build_music_only_class31(subref_row=b43.STOCK_WEIGHT_SUBREF_ROW, cat_row=music_cat_row)
        c30_bytes = b43.build_music_only_class30(c31_row)
        new_objs.append(("program31", b43.OUR_C31_HASH, c31_bytes, list(b43.C31_REL_DATA_OFF)))
        new_objs.append(("program30", b43.OUR_C30_HASH, c30_bytes, list(b43.C30_REL_DATA_OFF)))
    track_tuples_by_hash: dict[int, tuple[int, int, int, int]] = {}
    for t, tr in zip(tracks_in, track_rows):
        tag_b = b47.build_tag_bytes_for(t["tag_inline"].encode("ascii"))
        title_b = b46.build_title_bytes(t["title_hash"], t["title_inline"].encode("ascii"), tr["tag"])
        track_b = b46.build_track_bytes(t["track_hash"], tr["sound"], tr["title"])
        rtt_b = b46.build_rtt_bytes(t["trackid"])
        cue_tuples = [(int(ms), int(fl)) for ms, fl in t["cue"]]
        rtb_b = b46.build_rtb_bytes(cue_tuples)
        new_objs.append(("tag", t["tag_hash"], tag_b, []))
        new_objs.append(("title", t["title_hash"], title_b, [0x64]))
        new_objs.append(("track", t["track_hash"], track_b, [0x0C, 0x10]))
        new_objs.append(("rtt", t["rtt_hash"], rtt_b, []))
        new_objs.append(("rtb", t["rtb_hash"], rtb_b, []))
        track_tuples_by_hash[t["track_hash"]] = (tr["sound"], tr["title"], tr["tag"], tr["track"])

    tl_rows_by_hash: dict[int, list[int]] = {}
    for sr in st_runtime:
        s_tracks = tracks_by_station[sr["slug"]]
        t_ext_rows = []
        for t in s_tracks:
            _rs, _rt, _rg, r_track = track_tuples_by_hash[t["track_hash"]]
            t_ext_rows.append(r_track)
        tl_b, tl_rels = build_clean_direct_tl(t_ext_rows, music_cat_row)
        tl_rows_by_hash[sr["tl_hash"]] = t_ext_rows

        st_bytes = build_station_class16(sr["st_hash"], sr["wheel_pos"], sr["tl_row"], music_cat_row, c30_row)
        new_objs.append(("tl", sr["tl_hash"], tl_b, tl_rels))
        new_objs.append(("station", sr["st_hash"], st_bytes, list(EXPECTED_ST_REL)))

    # Crash fix (sessions 39, 129): the engine's class-16 parser (0xF3D620) rounds the station pointer up
    # to 4 bytes ((ptr+7)&~3) before reading its arrays; all stock class-16 sit at data off % 4 == 0.
    # Clean stock data is byte-packed (data_len % 4 == 3), so appending straight after it put our
    # class-16 at off % 4 == 3 and the parser read the pair count as 0xB2000000 (crash 0x133af93, read
    # 0x16dd00004). Pad the appended region to a 4-byte boundary with zero bytes: every new object
    # (sizes are multiples of 4) then lands at off % 4 == 0, as on the proven v0.47.0 base (data % 4 == 0).
    pad_head = (-len(data)) % 4
    pad_owner = max(m.objects, key=lambda o: o.off).hash if pad_head else None
    if pad_head:
        data.extend(b"\0" * pad_head)

    obj_offs: dict[int, int] = {}
    new_index_add: list[tuple[int, int]] = []
    obj_rel_file: list[int] = []
    for _kind, h, b, rels_in_obj in new_objs:
        if len(b) % 4:
            raise BuildFailure(f"new music object {h:#x} size not a multiple of 4")
        off = len(data)
        data.extend(b)
        obj_offs[h] = off
        new_index_add.append((h, off))
        for r in rels_in_obj:
            if r < 0 or r + 4 > len(b):
                raise BuildFailure(f"reloc offset {r:#x} outside object {h:#x}")
            obj_rel_file.append(8 + off + r)

    if len(set(obj_rel_file)) != len(obj_rel_file):
        raise BuildFailure("new object relocation offsets are not unique")
    old_rel_after_shift = set(rel_work) - {shift_at + 4 * i for i in range(K)}
    for r in obj_rel_file:
        if r in old_rel_after_shift or shift_at <= r < shift_at + 4 * K:
            raise BuildFailure(f"new object relocation {r:#x} collides with existing relocation")

    new_rel = sorted(rel_work + obj_rel_file)
    sort_key = m.index_sort_key()
    new_index = sorted(index_work + new_index_add, key=lambda pair: sort_key(pair[0]))

    out = (
        struct.pack("<II", na.SCHEMA_MUSIC, len(data)) + bytes(data)
        + b"".join(m.tables)
        + na.p32(len(new_index)) + b"".join(struct.pack("<II", h, off) for h, off in new_index)
        + b"".join(m.sections)
        + na.p32(len(new_ext)) + b"".join(struct.pack("<II", h, k) for h, k in new_ext)
        + na.p32(len(new_rel)) + b"".join(na.p32(r) for r in new_rel)
    )

    # ---- fail-closed read-back -------------------------------------------------
    after = na.Meta(out, "stage2-music-readback")
    if after.schema != na.SCHEMA_MUSIC or after.tables != m.tables or after.sections != m.sections:
        raise BuildFailure("music read-back: schema/tables/sections changed")
    if after.ext != new_ext or after.ext_rel != new_rel or after.ext_rel != sorted(set(after.ext_rel)):
        raise BuildFailure("music read-back: ext/ext_rel mismatch")

    after_by_hash = {o.hash: o for o in after.objects}
    if len(after.objects) != len(m.objects) + len(new_objs):
        raise BuildFailure("music read-back: object count delta wrong")
    for o0 in m.objects:
        o1 = after_by_hash.get(o0.hash)
        if o1 is None:
            raise BuildFailure(f"music read-back: existing object lost {o0.hash:#x}")
        exp_off = o0.off + (4 * K if o0.off >= insert_at else 0)
        exp_pad = pad_head if o0.hash == pad_owner else 0
        exp_size = (c14.size + 4 * K if o0.hash == ea.CLASS14_HASH else o0.size) + exp_pad
        if (o1.off, o1.size, o1.cls) != (exp_off, exp_size, o0.cls):
            raise BuildFailure(f"music read-back: existing object header wrong {o0.hash:#x}")
        b0, b1 = m.obj_bytes(o0), after.obj_bytes(o1)
        if o0.hash == ea.CLASS14_HASH:
            if not (b1[:5] == b0[:5] and b1[5] == count_before + K
                    and b1[6:c14.size] == b0[6:c14.size]
                    and b1[c14.size:c14.size + 4 * K] == b"".join(na.p32(r) for r in st_ext_rows)
                    and b1[c14.size + 4 * K:] == b0[c14.size:]):
                raise BuildFailure("class-14 bytes outside count/new refs changed")
        elif b1[:len(b0)] != b0 or (exp_pad and any(b1[len(b0):])):
            raise BuildFailure(f"music read-back: existing object content changed {o0.hash:#x}")

    for _kind, h, b, _rels in new_objs:
        o1 = after_by_hash.get(h)
        if o1 is None or o1.off != obj_offs[h] or o1.size != len(b) or after.obj_bytes(o1) != b:
            raise BuildFailure(f"music read-back: new object {h:#x} bytes/offset mismatch")

    rel_after = set(after.ext_rel)
    c14_b = after.obj_bytes(after.objects[after.by_hash[ea.CLASS14_HASH]])
    c14_new_refs = [struct.unpack_from("<I", after.data, c14.off + 8 + 4 * (count_before + i))[0] for i in range(K)]
    if c14_new_refs != st_ext_rows:
        raise BuildFailure("class-14 appended refs read-back mismatch")
    for i, r in enumerate(c14_new_refs):
        if after.ext[r] != (st_runtime[i]["st_hash"], 4):
            raise BuildFailure("class-14 appended ref does not resolve to new station")
        if (8 + c14.off + 8 + 4 * (count_before + i)) not in rel_after:
            raise BuildFailure("class-14 new ref missing relocation")

    for sr in st_runtime:
        tl_b = after.obj_bytes(after_by_hash[sr["tl_hash"]])
        tl_o = after_by_hash[sr["tl_hash"]]
        n_t = len(tracks_by_station[sr["slug"]])
        if tl_b[1] != 0x04 or struct.unpack_from("<I", tl_b, 0x44)[0] != 0xFFFFFFFF \
                or struct.unpack_from("<I", tl_b, 0x48)[0] != n_t:
            raise BuildFailure(f"clean TL header invalid for {sr['slug']}")
        if tl_b[1] & 3 == 1:
            raise BuildFailure("clean TL has skip flag (b[1]&3)==1")
        if after.ext[struct.unpack_from("<I", tl_b, 0x08)[0]] != (MUSIC_CAT_HASH, 4):
            raise BuildFailure("clean TL +0x08 does not resolve to music category")
        rows = [struct.unpack_from("<I", tl_b, 0x4C + 4 * i)[0] for i in range(n_t)]
        exp_tracks = [t["track_hash"] for t in tracks_by_station[sr["slug"]]]
        if [after.ext[r][0] for r in rows] != exp_tracks or any(after.ext[r][1] != 4 for r in rows):
            raise BuildFailure(f"clean TL track order/kind mismatch for {sr['slug']}")
        for r_off in [0x08] + [0x4C + 4 * i for i in range(n_t)]:
            if (8 + tl_o.off + r_off) not in rel_after:
                raise BuildFailure("clean TL missing relocation")

        st_b = after.obj_bytes(after_by_hash[sr["st_hash"]])
        if struct.unpack_from("<I", st_b, 0x08)[0] != sr["st_hash"] \
                or struct.unpack_from("<I", st_b, 0x0C)[0] != sr["wheel_pos"]:
            raise BuildFailure("station class-16 hash/wheel pos read-back wrong")
        for slot in range(19):
            if struct.unpack_from("<I", st_b, 0x40 + 12 * slot)[0] != sr["tl_row"]:
                raise BuildFailure("station class-16 slot does not point to its TL")
            if (8 + after_by_hash[sr["st_hash"]].off + 0x40 + 12 * slot) not in rel_after:
                raise BuildFailure("station class-16 slot relocation missing")
        if struct.unpack_from("<I", st_b, 0x18)[0] != c30_row or after.ext[c30_row] != (b43.OUR_C30_HASH, 4):
            raise BuildFailure("station class-16 +0x18 does not resolve to music-only class-30")
        if struct.unpack_from("<I", st_b, 0x17C)[0] != music_cat_row or \
                after.ext[struct.unpack_from("<I", st_b, 0x17C)[0]] != (MUSIC_CAT_HASH, 4):
            raise BuildFailure("station class-16 +0x17C does not resolve to music category")
        if any(struct.unpack_from("<II", st_b, 0x128 + 8 * i) != (music_cat_row, SILENT_PAIR_ROW)
               for i in range(10)) or struct.unpack_from("<I", st_b, 0x184)[0] != 3:
            raise BuildFailure("station class-16 pairs or flags_byte=3 invalid")
        st_o = after_by_hash[sr["st_hash"]]
        if st_o.off % 4:
            raise BuildFailure(f"station class-16 {sr['st_hash']:#x} is not 4-byte aligned (data off "
                               f"0x{st_o.off:x}): parser 0xF3D620 reads the pair count shifted (0xB2000000)")
        if struct.unpack_from("<I", after.data, st_o.off + 0x178)[0] != 1:
            raise BuildFailure("station class-16 +0x178 pair count is not 1")

    if any(o.off % 4 for o in after.objects if o.cls == 16):
        raise BuildFailure("music read-back: a class-16 object is not 4-byte aligned")

    for t in tracks_in:
        th = t["track_hash"]
        tr_b = after.obj_bytes(after_by_hash[th])
        srow, trow = struct.unpack_from("<II", tr_b, 0x0C)
        if after.ext[srow] != (t["sound_hash"], 2) or after.ext[trow] != (t["title_hash"], 4):
            raise BuildFailure(f"track {t['stream']} ext refs wrong")
        tit_b = after.obj_bytes(after_by_hash[t["title_hash"]])
        if struct.unpack_from("<I", tit_b, 0x08)[0] != t["title_hash"]:
            raise BuildFailure("title inline hash field != title object hash")
        tag_row = struct.unpack_from("<I", tit_b, 0x64)[0]
        if after.ext[tag_row] != (t["tag_hash"], 4):
            raise BuildFailure("title->tag ext resolution wrong")
        tag_b = after.obj_bytes(after_by_hash[t["tag_hash"]])
        if tag_b[0] != 7 or tag_b[5:5 + len(t["tag_inline"])] != t["tag_inline"].encode("ascii") \
                or any(tag_b[5 + len(t["tag_inline"]):]):
            raise BuildFailure("tag inline text bytes mismatch")
        rtt_b = after.obj_bytes(after_by_hash[t["rtt_hash"]])
        if struct.unpack_from("<III", rtt_b, 8) != (1, 1, t["trackid"]):
            raise BuildFailure("RTT trackid mismatch")
        rtb_b = after.obj_bytes(after_by_hash[t["rtb_hash"]])
        got_cue = [struct.unpack_from("<II", rtb_b, 12 + 8 * i) for i in range(7)]
        if got_cue != [(int(ms), int(fl)) for ms, fl in t["cue"]]:
            raise BuildFailure("RTB cue entries != AWC beat grid")

    tag_hashes = [t["tag_hash"] for t in tracks_in]
    if len(set(tag_hashes)) != len(tag_hashes):
        raise BuildFailure("tag object hashes are not pairwise distinct")

    info = {
        "sha256_before": sha256_bytes(raw), "sha256_after": sha256_bytes(out),
        "size_delta": len(out) - len(raw), "data_delta": len(data) - len(m.data),
        "objects_before": len(m.objects), "objects_after": len(after.objects),
        "ext_before": len(m.ext), "ext_after": len(after.ext),
        "ext_rel_before": len(m.ext_rel), "ext_rel_after": len(after.ext_rel),
        "class14": {"count_before": count_before, "count_after": count_before + K,
                    "music_cat_ext_row": music_cat_row},
        "music_only_program": {
            "c30_hash": ea.hx(b43.OUR_C30_HASH), "c30_row": c30_row, "reused_existing": prog_reused,
            "c31_row": (c31_row if not prog_reused else None),
        },
        "class16_align": {"pad_head": pad_head, "pad_owner": (ea.hx(pad_owner) if pad_owner else None),
                          "all_class16_aligned": True},
        "all_old_objects_byte_identical_except_class14_growth": True,
        "stations": [dict(slug=sr["slug"], hash=ea.hx(sr["st_hash"]), tl_hash=ea.hx(sr["tl_hash"]),
                          wheel_pos=sr["wheel_pos"], tl_size=0x4C + 4 * len(tracks_by_station[sr["slug"]]),
                          track_count=len(tracks_by_station[sr["slug"]]),
                          data_off="0x%x" % after_by_hash[sr["st_hash"]].off) for sr in st_runtime],
    }
    return out, info


# --------------------------------------------------------------------------- sounds_common patch
def patch_sounds(raw: bytes, tracks_in: list[dict[str, Any]]) -> tuple[bytes, dict[str, Any]]:
    """Generalized schema-166 sounds_common builder (class-8/leaf pairs, sref, section 1, ext_rel, table1)."""
    m = na.Meta(raw, "stage2-base-sounds")
    if m.schema != na.SCHEMA_SOUNDS:
        raise BuildFailure(f"expected schema 166 sounds_common, got {m.schema}")
    K = len(tracks_in)
    if K <= 0:
        raise BuildFailure("patch_sounds needs at least 1 track")

    ref_at, srows = na.sound_ref_table(m)
    _after_rows, n_rel, rel = b44.ext_rel_span(m)
    def_rows = (177187, 177188)
    for dr in def_rows:
        if dr >= len(srows) or srows[dr][1] != 2:
            raise BuildFailure(f"shared sound definition sref row {dr} invalid")
    if srows[def_rows[0]] != (na.SHARED_RADIO_CONTAINER_DEF, 2) or srows[def_rows[1]] != (na.SHARED_RADIO_WAVE_DEF, 2):
        raise BuildFailure("shared radio sound definitions changed in base sounds_common")

    sref_hashes = {h for h, _ in srows}
    cont_keys: list[int] = []
    wave_keys: list[int] = []
    for t in tracks_in:
        if t["sound_hash"] in m.by_hash or t["leaf_hash"] in m.by_hash:
            raise BuildFailure(f"sound/leaf hash already in sounds_common: {t['stream']}")
        if t["sound_hash"] in sref_hashes or t["leaf_hash"] in sref_hashes:
            raise BuildFailure(f"sound/leaf hash already in sref: {t['stream']}")
        ck, wk = t["container"], t["wave"]
        if struct.pack("<I", ck) in raw:
            raise BuildFailure(f"container key already present in sounds_common: {t['stream']}")
        if struct.pack("<I", wk) in raw:
            raise BuildFailure(f"wave key already present in sounds_common: {t['stream']}")
        cont_keys.append(ck)
        wave_keys.append(wk)

    data = bytearray(m.data)
    pairs: list[tuple[int, int]] = []  # (s_off, l_off)
    base_sref_row = len(srows)
    for k, t in enumerate(tracks_in):
        s_off = len(data)
        sref_row = base_sref_row + k
        c8 = na.SOUND_CLASS8_HEADER + na.p32(int(t["dur_ms"])) + b"\x0c\x01" + na.p32(sref_row)
        data.extend(c8)
        l_off = len(data)
        lf = (b"\x0c\x00" + na.p32(cont_keys[k]) + na.p32(wave_keys[k]) + b"\x00\x00\x02"
              + na.p32(def_rows[0]) + na.p32(def_rows[1]))
        data.extend(lf)
        pairs.append((s_off, l_off))

    tail = m.tail
    n0 = na.u32(tail, 0)
    s1_cnt_at = 4 + 4 * n0
    c1 = na.u32(tail, s1_cnt_at)
    s1_entries = list(struct.unpack_from(f"<{c1}I", tail, s1_cnt_at + 4))
    s1_end = s1_cnt_at + 4 + 4 * c1
    n2 = na.u32(tail, s1_end)
    s2_end = s1_end + 4 + 4 * n2
    if s2_end != ref_at:
        raise BuildFailure(f"section 2 does not end at sref (s2_end={s2_end}, ref_at={ref_at})")
    if s1_entries != sorted(set(s1_entries)):
        raise BuildFailure("section 1 not strictly sorted")
    if rel != sorted(set(rel)):
        raise BuildFailure("sounds ext_rel not strictly sorted unique")

    cont_relocs = [8 + l_off + 2 for _, l_off in pairs]
    for off in cont_relocs:
        if (s1_entries and off <= s1_entries[-1]) or off in set(s1_entries):
            raise BuildFailure(f"section 1 new offset {off:#x} is not above existing last offset")
    new_s1 = s1_entries + cont_relocs
    new_rows = srows + [(t["leaf_hash"], 2) for t in tracks_in]
    rel_add: list[int] = []
    for s_off, l_off in pairs:
        rel_add.extend([8 + s_off + 21, 8 + l_off + 13, 8 + l_off + 17])
    rel_add.sort()
    if len(set(rel_add)) != 3 * K or (rel and rel_add[0] <= rel[-1]):
        raise BuildFailure("sounds ext_rel additions invalid or overlapping")
    new_rel = rel + rel_add

    new_tail = (
        tail[:s1_cnt_at]
        + na.p32(c1 + K)
        + struct.pack(f"<{len(new_s1)}I", *new_s1)
        + tail[s1_end:ref_at]
        + na.p32(len(new_rows))
        + b"".join(struct.pack("<II", h, kind) for h, kind in new_rows)
        + na.p32(len(new_rel))
        + struct.pack(f"<{len(new_rel)}I", *new_rel)
    )

    # table 1 (uses ORIGINAL m.data_len for offset in raw)
    q = 8 + m.data_len
    len0, cnt0 = struct.unpack_from("<II", raw, q)
    q2 = q + 4 + len0
    len1, cnt1 = struct.unpack_from("<II", raw, q2)
    index_at = q2 + 4 + len1
    if index_at != m.index_at or m.tables[0] != raw[q:q2] or m.tables[1] != raw[q2:index_at]:
        raise BuildFailure("sounds table0/table1/index boundary mismatch")
    enc = raw[q2 + 8:index_at]
    if len1 != 4 + len(enc):
        raise BuildFailure(f"table1 len1 field {len1} != 4 + payload {len(enc)}")
    dec = b43._decode_t1(enc)
    offs = list(struct.unpack_from(f"<{cnt1}I", dec, 0))
    strings = dec[cnt1 * 4:]
    old_blocks = []
    for i in range(cnt1):
        end = offs[i + 1] if i + 1 < cnt1 else len(strings)
        old_blocks.append(strings[offs[i]:end])

    new_strings = bytearray(strings)
    new_offs = list(offs)
    for t in tracks_in:
        raw_name = t["table1_name"].encode("ascii") + b"\x00"
        block = raw_name + b"\x00" * ((-len(raw_name)) % 4)
        new_offs.append(len(new_strings))
        new_strings.extend(block)
    new_cnt1 = cnt1 + K
    new_dec = struct.pack(f"<{new_cnt1}I", *new_offs) + bytes(new_strings)
    if len(new_dec) % 4:
        raise BuildFailure("new decoded table1 not 4-aligned")
    new_enc = b43._encode_t1(new_dec)
    if len(new_enc) != len(new_dec) or b43._decode_t1(new_enc) != new_dec:
        raise BuildFailure("table1 encode round-trip failed")

    sort_key = m.index_sort_key()
    new_index_add = []
    for k, t in enumerate(tracks_in):
        s_off, l_off = pairs[k]
        new_index_add.append((t["sound_hash"], s_off))
        new_index_add.append((t["leaf_hash"], l_off))
    new_index = sorted(m.index + new_index_add, key=lambda pair: sort_key(pair[0]))

    out = (
        struct.pack("<II", na.SCHEMA_SOUNDS, len(data)) + bytes(data)
        + m.tables[0]
        + struct.pack("<II", 4 + len(new_enc), new_cnt1) + new_enc
        + na.p32(len(new_index))
        + b"".join(struct.pack("<II", h, off) for h, off in new_index)
        + new_tail
    )

    # ---- fail-closed read-back -------------------------------------------------
    after = na.Meta(out, "stage2-sounds-readback")
    if after.schema != na.SCHEMA_SOUNDS or len(after.objects) != len(m.objects) + 2 * K:
        raise BuildFailure("sounds object count/schema read-back failed")
    if after.tables[0] != m.tables[0]:
        raise BuildFailure("sounds table0 changed")
    after_by_hash = {o.hash: o for o in after.objects}
    for o0 in m.objects:
        o1 = after_by_hash.get(o0.hash)
        if o1 is None or (o1.off, o1.size, o1.cls) != (o0.off, o0.size, o0.cls) \
                or after.obj_bytes(o1) != m.obj_bytes(o0):
            raise BuildFailure(f"existing sounds object moved/changed {o0.hash:#x}")
    for k, (s_off, l_off) in enumerate(pairs):
        t = tracks_in[k]
        sref_row = base_sref_row + k
        exp_c8 = na.SOUND_CLASS8_HEADER + na.p32(int(t["dur_ms"])) + b"\x0c\x01" + na.p32(sref_row)
        exp_lf = (b"\x0c\x00" + na.p32(cont_keys[k]) + na.p32(wave_keys[k]) + b"\x00\x00\x02"
                  + na.p32(def_rows[0]) + na.p32(def_rows[1]))
        if after.obj_bytes(after_by_hash[t["sound_hash"]]) != exp_c8 \
                or after.obj_bytes(after_by_hash[t["leaf_hash"]]) != exp_lf:
            raise BuildFailure(f"class-8/leaf bytes mismatch for {t['stream']}")

    ref_a, rows_a = na.sound_ref_table(after)
    if rows_a != new_rows or ref_a != ref_at + 4 * K:
        raise BuildFailure(f"sref table read-back mismatch (ref_a={ref_a}, expected {ref_at + 4 * K}, "
                           f"rows match={rows_a == new_rows})")
    _, n_rel_a, rel_a = b44.ext_rel_span(after)
    if n_rel_a != len(new_rel) or rel_a != new_rel:
        raise BuildFailure("sounds ext_rel read-back mismatch")

    pa = 0
    n0a = na.u32(after.tail, pa)
    pa += 4 + 4 * n0a
    c1a = na.u32(after.tail, pa)
    entries_a = list(struct.unpack_from(f"<{c1a}I", after.tail, pa + 4))
    if c1a != c1 + K or entries_a != new_s1:
        raise BuildFailure("section 1 read-back mismatch")
    for k, off in enumerate(cont_relocs):
        if struct.unpack_from("<I", out, off)[0] != cont_keys[k]:
            raise BuildFailure(f"section 1 offset {off:#x} does not point to new container key")

    l1a, c1n = struct.unpack_from("<II", out, 8 + len(data) + 4 + len0)
    if (l1a, c1n) != (4 + len(new_enc), new_cnt1):
        raise BuildFailure("table1 header read-back mismatch")
    enc_a = out[8 + len(data) + 4 + len0 + 8:after.index_at]
    dec_a = b43._decode_t1(enc_a)
    if dec_a != new_dec:
        raise BuildFailure("table1 decode read-back mismatch")
    offs_a = list(struct.unpack_from(f"<{new_cnt1}I", dec_a, 0))
    strings_a = dec_a[new_cnt1 * 4:]
    if offs_a != new_offs:
        raise BuildFailure("table1 offsets read-back mismatch")
    for i in range(cnt1):
        end_a = offs_a[i + 1]
        if strings_a[offs_a[i]:end_a] != old_blocks[i]:
            raise BuildFailure(f"table1 old name {i} changed")
    for k, t in enumerate(tracks_in):
        idx = cnt1 + k
        nm = strings_a[offs_a[idx]:].split(b"\x00", 1)[0].decode("ascii")
        if nm != t["table1_name"]:
            raise BuildFailure(f"table1 new name {idx} mismatch: {nm!r} != {t['table1_name']!r}")

    ids_before = na.intern_ids(na.reloc_keys(raw))
    ids_after = na.intern_ids(na.reloc_keys(out))
    if any(k not in ids_after or ids_after[k] != v for k, v in ids_before.items()):
        raise BuildFailure("existing bank ids changed")
    if len(ids_after) != len(ids_before) + K:
        raise BuildFailure(f"distinct bank id count {len(ids_before)} -> {len(ids_after)} (expected +{K})")
    bank_ids = [ids_after[c] for c in cont_keys]
    if len(set(bank_ids)) != K or any(bid < len(ids_before) for bid in bank_ids):
        raise BuildFailure(f"new bank ids unexpected: {bank_ids}")

    info = {
        "sha256_before": sha256_bytes(raw), "sha256_after": sha256_bytes(out),
        "size_delta": len(out) - len(raw), "sref_count_before": len(srows), "sref_count_after": len(rows_a),
        "sec1_count_before": c1, "sec1_count_after": c1a,
        "table1_count_before": cnt1, "table1_count_after": c1n,
        "distinct_bank_ids_before": len(ids_before), "distinct_bank_ids_after": len(ids_after),
        "bank_ids_by_stream": {t["stream"]: bank_ids[k] for k, t in enumerate(tracks_in)},
        "existing_bank_ids_unchanged": True, "all_old_sound_objects_unchanged": True,
    }
    return out, info


# --------------------------------------------------------------------------- BankSizes patch
def patch_bank(raw: bytes, tracks_in: list[dict[str, Any]]) -> tuple[bytes, dict[str, Any]]:
    """Append BankSizes rows at the end of the BankSizes object; shift following index offsets."""
    m = na.Meta(raw, "stage2-base-bank")
    if m.schema != 26 or b46.BANK_OBJ not in m.by_hash:
        raise BuildFailure("BankSizes schema 26 / object 0xDB84788C missing")
    o = m.objects[m.by_hash[b46.BANK_OBJ]]
    b = m.obj_bytes(o)
    if o.cls != 27 or len(b) < 12 or struct.unpack_from("<II", b, 0) != (0x02FB3C1B, 0xAAAAAAAA):
        raise BuildFailure("BankSizes object header unexpected")
    cnt = struct.unpack_from("<I", b, 8)[0]
    if o.size != 12 + 24 * cnt:
        raise BuildFailure(f"BankSizes object size {o.size} != 12 + 24*{cnt}")

    K = len(tracks_in)
    row_keys = {struct.unpack_from("<I", b, 12 + 24 * i)[0] for i in range(cnt)}
    new_rows_vals = []
    for t in tracks_in:
        key = t["container"]
        if key in row_keys or struct.pack("<I", key) in raw:
            raise BuildFailure(f"BankSizes key already present for {t['stream']}")
        sz = int(t["awc_size"])
        new_rows_vals.append((key, sz, sz, 2048, 0x2DF83B87, 2))

    insert_at = o.off + o.size
    row_blob = b"".join(struct.pack("<6I", *r) for r in new_rows_vals)
    data = bytearray(m.data[:insert_at]) + row_blob + m.data[insert_at:]
    struct.pack_into("<I", data, o.off + 8, cnt + K)
    entries = [(h, off + 24 * K if off >= insert_at else off) for h, off in m.index]
    out = (
        struct.pack("<II", 26, len(data)) + bytes(data)
        + b"".join(m.tables)
        + na.p32(len(entries)) + b"".join(struct.pack("<II", h, off) for h, off in entries)
        + m.tail
    )

    after = na.Meta(out, "stage2-bank-readback")
    if after.schema != 26 or after.tables != m.tables or after.tail != m.tail:
        raise BuildFailure("BankSizes header/tables/tail changed")
    if len(after.objects) != len(m.objects) or after.index != entries:
        raise BuildFailure("BankSizes object/index list mismatch")
    after_by_hash = {x.hash: x for x in after.objects}
    for x0 in m.objects:
        x1 = after_by_hash[x0.hash]
        exp_off = x0.off + 24 * K if x0.off >= insert_at else x0.off
        if x1.off != exp_off or x1.cls != x0.cls:
            raise BuildFailure(f"BankSizes object moved wrongly: {x0.hash:#x}")
        if x0.hash == b46.BANK_OBJ:
            continue
        if x1.size != x0.size or after.obj_bytes(x1) != m.obj_bytes(x0):
            raise BuildFailure(f"BankSizes other object bytes changed: {x0.hash:#x}")

    b1 = after.obj_bytes(after.objects[after.by_hash[b46.BANK_OBJ]])
    if struct.unpack_from("<I", b1, 8)[0] != cnt + K or b1[12:12 + 24 * cnt] != b[12:]:
        raise BuildFailure("BankSizes old rows/count changed")
    for r in new_rows_vals:
        needle = struct.pack("<I", r[0])
        pos = 0
        hits = 0
        while True:
            pos = out.find(needle, pos)
            if pos == -1:
                break
            if pos + 24 <= len(out) and tuple(struct.unpack_from("<6I", out, pos)) == r:
                hits += 1
            pos += 1
        if hits != 1:
            raise BuildFailure(f"BankSizes new row for key {r[0]:#x} found {hits} times")

    info = {
        "sha256_before": sha256_bytes(raw), "sha256_after": sha256_bytes(out),
        "rows_before": cnt, "rows_after": cnt + K, "size_delta": len(out) - len(raw),
        "all_other_objects_unchanged": True,
    }
    return out, info


# --------------------------------------------------------------------------- ZMT patch
def build_zmt_from_staged(staged_zmt: bytes, new_station_pairs: list[tuple[int, int]],
                          vicerpf: Path, game_dir: Path, work_parent: Path,
                          progress: ProgressFn = _noop_progress) -> tuple[bytes, dict[str, Any]]:
    """Append new stations to the base staging ZMT (preserving all existing items).

    Loose binary .zmt cannot be fed directly to `convert`, so we round-trip it through
    `vicerpf mod pack` (a temp archive holding ONLY this ZMT) -> `convert` to XML -> append
    items -> `mod pack` -> `cat` (binary) + `convert` (XML structure check). Also proves that
    re-packing the unmodified XML reproduces staged_zmt byte-for-byte before editing.
    """
    work_parent = work_parent.resolve()
    work_parent.mkdir(parents=True, exist_ok=True)
    tmp_root = Path(tempfile.mkdtemp(prefix="zmt_eb_", dir=work_parent))
    game_arg = game_dir.as_posix()
    exe_arg = (game_dir / GAME_EXE_NAME).as_posix()
    entry_virtual = "data.rpf/data/audio/radiostationmetadata.zmt"

    def run_v(args: list[str]) -> subprocess.CompletedProcess:
        r = run_cmd([str(vicerpf), *args], timeout=CHECK_TIMEOUT)
        if r.returncode != 0:
            raise BuildFailure(f"vicerpf {' '.join(args[:2])} failed during ZMT build: "
                               f"{(r.stderr or '')[-500:]} {(r.stdout or '')[-300:]}")
        return r

    def pack_one(src_dir: Path, out_dir: Path) -> Path:
        r = run_cmd([str(vicerpf), "mod", "pack", game_arg, str(src_dir),
                     "--out", str(out_dir), "--layer", "vodka"], timeout=CHECK_TIMEOUT)
        if r.returncode != 0:
            raise BuildFailure(f"vicerpf mod pack failed during ZMT build (rc={r.returncode}): "
                               f"{(r.stderr or '')[-600:]} {(r.stdout or '')[-400:]}")
        ar = out_dir / "data.rpf"
        if not ar.is_file() and out_dir.is_dir():
            nested = sorted(p for p in out_dir.rglob("data.rpf") if p.is_file())
            if len(nested) == 1:
                ar = nested[0]
        if not ar.is_file():
            listing = [p.relative_to(out_dir).as_posix() for p in out_dir.rglob("*")][:40] \
                if out_dir.is_dir() else "<out_dir missing>"
            raise BuildFailure("vicerpf mod pack did not produce data.rpf for ZMT",
                               {"ok": False, "stage": "zmt_pack",
                                "out_dir": str(out_dir), "listing": listing,
                                "stdout": (r.stdout or "")[-800:], "stderr": (r.stderr or "")[-800:]})
        return ar

    def convert_to_xml(rpf_file: Path, out_dir: Path) -> Path:
        run_v(["convert", "--exe", exe_arg, f"{rpf_file.as_posix()}/data/audio/radiostationmetadata.zmt",
               "-o", str(out_dir)])
        hits = list(out_dir.rglob("radiostationmetadata.zmt.xml"))
        if len(hits) != 1:
            raise BuildFailure(f"expected 1 converted ZMT XML, got {len(hits)}")
        return hits[0]

    try:
        progress("ZMT: packing staged ZMT and converting to XML")
        src1 = tmp_root / "src_base"
        (src1 / "data.rpf/data/audio").mkdir(parents=True)
        (src1 / entry_virtual).write_bytes(staged_zmt)
        ar1 = pack_one(src1, tmp_root / "out_base")
        xml1_path = convert_to_xml(ar1, tmp_root / "xml_base")
        xml_base = xml1_path.read_text(encoding="utf-8")

        # unmodified round-trip gate
        src_rt = tmp_root / "src_rt"
        dst_rt_xml = src_rt / "data.rpf/data/audio/radiostationmetadata.zmt.xml"
        dst_rt_xml.parent.mkdir(parents=True)
        dst_rt_xml.write_text(xml_base, encoding="utf-8")
        ar_rt = pack_one(src_rt, tmp_root / "out_rt")
        rt_bytes = vicerpf_bin_bytes(vicerpf, ["cat", "--exe", exe_arg,
                                              f"{ar_rt.as_posix()}/data/audio/radiostationmetadata.zmt"],
                                    timeout=CHECK_TIMEOUT)
        if rt_bytes != staged_zmt:
            raise BuildFailure(f"staged ZMT pack->convert->pack round-trip not byte-identical "
                               f"({len(rt_bytes)} vs {len(staged_zmt)} B)")
        progress("ZMT: unmodified round-trip byte-identical — OK")

        root = ET.fromstring(xml_base)
        arr = root.find(".//_0x161DDBB0")
        if arr is None:
            raise BuildFailure("ZMT XML missing _0x161DDBB0 array")
        old_items = arr.findall("Item")
        n_before = len(old_items)
        if arr.attrib.get("n") != str(n_before) or n_before == 0:
            raise BuildFailure(f"ZMT XML n attr {arr.attrib.get('n')} != item count {n_before}")

        old_pairs: set[tuple[int, str]] = set()
        old_hashes: set[int] = set()
        for it in old_items:
            h32_txt = it.findtext("_0x20B11317")
            n64_txt = (it.findtext("_0xC458D70E") or "").strip().lower()
            if not h32_txt or len(n64_txt) != 16:
                raise BuildFailure("ZMT XML item missing expected hash fields")
            h32 = int(h32_txt, 16)
            old_pairs.add((h32, n64_txt))
            old_hashes.add(h32)

        for h32, n64 in new_station_pairs:
            if h32 in old_hashes:
                raise BuildFailure(f"station hash 0x{h32:08X} is already present in staged ZMT")
            if struct.pack("<Q", n64).hex() in {n for _, n in old_pairs}:
                raise BuildFailure(f"station icon name64 0x{n64:016X} already used in staged ZMT")

        # item template cloned from the first station item INSIDE <_0x161DDBB0> (the ZMT root has
        # other arrays with their own nested <Item> structures — never search from XML offset 0)
        arr_pos = xml_base.find("<_0x161DDBB0")
        if arr_pos < 0:
            raise BuildFailure("ZMT XML missing <_0x161DDBB0> opening tag")
        i0 = xml_base.find("<Item", arr_pos)
        i1 = xml_base.find("</Item>", i0)
        arr_close = xml_base.find("</_0x161DDBB0>", arr_pos)
        if i0 < 0 or i1 < 0 or (arr_close >= 0 and i0 > arr_close):
            raise BuildFailure("ZMT _0x161DDBB0 array has no <Item> element")
        tmpl = xml_base[i0:i1 + len("</Item>")]
        if "<_0x20B11317>" not in tmpl or "<_0x93A9CD4C>" not in tmpl or "<_0xC458D70E" not in tmpl:
            raise BuildFailure("ZMT station item template lacks expected hash fields")

        def make_item(h32: int, n64: int) -> str:
            s = re.sub(r"(<_0x20B11317>)[^<]*(</_0x20B11317>)", rf"\g<1>0x{h32:08X}\g<2>", tmpl, count=1)
            s = re.sub(r"(<_0x93A9CD4C>)[^<]*(</_0x93A9CD4C>)", rf"\g<1>0x{h32:08X}\g<2>", s, count=1)
            s = re.sub(r"(<_0xC458D70E[^>]*>)[^<]*(</_0xC458D70E>)",
                       lambda m: m.group(1) + struct.pack("<Q", n64).hex() + m.group(2), s, count=1)
            if "0x%08X" % h32 not in s or struct.pack("<Q", n64).hex() not in s:
                raise BuildFailure("ZMT item template fields did not substitute")
            return s

        n_after = n_before + len(new_station_pairs)
        xml_mod, n_sub = re.subn(r'(<_0x161DDBB0\b[^>]*\bn=")' + str(n_before) + r'(")',
                                 rf"\g<1>{n_after}\g<2>", xml_base, count=1)
        if n_sub != 1:
            raise BuildFailure("could not update ZMT XML n attribute uniquely")
        items_xml = "\n    ".join(make_item(h, n64) for h, n64 in new_station_pairs)
        xml_mod, n_sub2 = re.subn(r"\n(\s*)</_0x161DDBB0>",
                                  lambda m: "\n    " + items_xml + "\n" + m.group(1) + "</_0x161DDBB0>",
                                  xml_mod, count=1)
        if n_sub2 != 1:
            raise BuildFailure("could not locate closing _0x161DDBB0 tag")

        src2 = tmp_root / "src_new"
        dst2_xml = src2 / "data.rpf/data/audio/radiostationmetadata.zmt.xml"
        dst2_xml.parent.mkdir(parents=True)
        dst2_xml.write_text(xml_mod, encoding="utf-8")
        ar2 = pack_one(src2, tmp_root / "out_new")
        zmt_out = vicerpf_bin_bytes(vicerpf, ["cat", "--exe", exe_arg,
                                             f"{ar2.as_posix()}/data/audio/radiostationmetadata.zmt"],
                                   timeout=CHECK_TIMEOUT)
        xml2_path = convert_to_xml(ar2, tmp_root / "xml_new")
        root2 = ET.parse(xml2_path).getroot()
        arr2 = root2.find(".//_0x161DDBB0")
        assert arr2 is not None
        items2 = arr2.findall("Item")
        new_pairs_set = {(int(it.findtext("_0x20B11317"), 16),
                          (it.findtext("_0xC458D70E") or "").strip().lower()) for it in items2}
        if (arr2.attrib.get("n") != str(n_after) or len(items2) != n_after
                or not old_pairs.issubset(new_pairs_set)
                or not all((h, struct.pack("<Q", n64).hex()) in new_pairs_set for h, n64 in new_station_pairs)):
            raise BuildFailure("rebuilt ZMT XML item set/count verification failed")

        info = {
            "items_before": n_before, "items_after": len(items2),
            "roundtrip_unmodified_byte_equal": True,
            "size_before": len(staged_zmt), "size_after": len(zmt_out),
            "sha256": sha256_bytes(zmt_out),
            "added_stations": [{"hash": f"0x{h:08X}", "name64": f"0x{n64:016X}"} for h, n64 in new_station_pairs],
            "all_item_pairs": [
                [int(it.findtext("_0x20B11317"), 16), (it.findtext("_0xC458D70E") or "").strip().lower()]
                for it in items2
            ],
        }
        return zmt_out, info
    finally:
        try:
            rp = tmp_root.resolve()
            if rp.parent == work_parent and rp.name.startswith("zmt_eb_"):
                shutil.rmtree(rp, ignore_errors=True)
        except OSError:
            pass


# --------------------------------------------------------------------------- labels patch
_LABEL_HEX_KEY_RE = re.compile(r"^0[xX]([0-9a-fA-F]{1,8})$")


def _canon_label_map(d: dict[str, Any]) -> dict[str, str]:
    """Normalize text-table JSON keys to canonical `0xXXXXXXXX` label hashes.

    vicerpf <=0.4 wrote hex keys only; vicerpf >=0.13 writes known label names (e.g. `csc_mlm_dlvr3`)
    where the name list knows them. Binary .zldbmt stores only the joaat label hash, so compare by hash.
    """
    out: dict[str, str] = {}
    for k, v in d.items():
        ks = str(k)
        m = _LABEL_HEX_KEY_RE.match(ks)
        h = int(m.group(1), 16) if m else (na.joaat(ks) & 0xFFFFFFFF)
        out[f"0x{h:08X}"] = v
    return out


def patch_labels(stage: Path, label_spec: list[dict[str, Any]]) -> dict[str, Any]:
    """Merge track S/A + title + per-locale station-name keys into all 13 locales' JSON dicts."""
    t_add: dict[str, str] = {}
    g_add: dict[str, str] = {}
    nt = 0
    for st in label_spec:
        for t in st["tracks"]:
            nt += 1
            t_add[t["s_key"]] = t["s_text"]
            t_add[t["a_key"]] = t["a_text"]
            g_add[t["s_key"]] = t["s_text"]
            g_add[t["a_key"]] = t["a_text"]
            g_add[t["title_key"]] = t["s_text"]
    # station key differs per locale -> added per locale below
    st_keys = {ea.hx(st["st_hash"]): st for st in label_spec}
    if len(t_add) != 2 * nt or len(g_add) != 3 * nt:
        raise BuildFailure(f"label plan key count unexpected: t_add={len(t_add)}, g_add={len(g_add)}, tracks={nt}")

    per_loc: dict[str, Any] = {}
    for loc in LOCALES:
        d = stage / f"data.rpf/data/lang/{loc}_final.rpf"
        gpath = d / "global.zldbmt.json"
        tpath = d / "trackid.zldbmt.json"
        if not gpath.is_file() or not tpath.is_file():
            raise BuildFailure(f"{loc}: staged label JSON missing")
        g_raw = json.loads(gpath.read_text(encoding="utf-8"))
        t_raw = json.loads(tpath.read_text(encoding="utf-8"))
        if not isinstance(g_raw, dict) or not isinstance(t_raw, dict):
            raise BuildFailure(f"{loc}: label JSON is not an object")
        g = _canon_label_map(g_raw)
        t = _canon_label_map(t_raw)
        if b46.STOCK_TRACKID_CHECK_KEY not in t:
            raise BuildFailure(f"{loc}: stock trackid check key missing in staged trackid labels")

        loc_g_add = dict(g_add)
        for k, st in st_keys.items():
            loc_g_add[k] = st["name_locales"].get(loc, st["name"])
        if len(loc_g_add) != 3 * nt + len(st_keys):
            raise BuildFailure(f"{loc}: per-locale global label key count collision")

        overlap_g = [k for k in loc_g_add if k in g]
        overlap_t = [k for k in t_add if k in t]
        if overlap_g or overlap_t:
            raise BuildFailure(f"{loc}: refusing to overwrite existing label keys "
                               f"(global {len(overlap_g)}, trackid {len(overlap_t)})")

        new_g = dict(sorted({**g, **loc_g_add}.items()))
        new_t = dict(sorted({**t, **t_add}.items()))
        if len(new_g) != len(g) + len(loc_g_add) or any(new_g[k] != v for k, v in g.items()):
            raise BuildFailure(f"{loc}: global label merge lost/changed old entries")
        if len(new_t) != len(t) + len(t_add) or any(new_t[k] != v for k, v in t.items()):
            raise BuildFailure(f"{loc}: trackid label merge lost/changed old entries")
        gpath.write_text(json.dumps(new_g, indent=2, ensure_ascii=False), encoding="utf-8")
        tpath.write_text(json.dumps(new_t, indent=2, ensure_ascii=False), encoding="utf-8")
        if json.loads(gpath.read_text(encoding="utf-8")) != new_g \
                or json.loads(tpath.read_text(encoding="utf-8")) != new_t:
            raise BuildFailure(f"{loc}: label JSON disk read-back mismatch")
        per_loc[loc] = {
            "trackid_keys_before": len(t), "trackid_keys": len(new_t),
            "global_keys_before": len(g), "global_keys": len(new_g),
            "station_names": {st["slug"]: loc_g_add[ea.hx(st["st_hash"])] for st in label_spec},
        }
    return {
        "locales": list(LOCALES), "locale_count": len(LOCALES),
        "trackid_keys_added": len(t_add), "global_keys_added_per_locale": 3 * nt + len(st_keys),
        "per_locale": per_loc,
    }


# =========================================================================== CHUNK 3
# --------------------------------------------------------------------------- safe fs helpers
def _rm_tmp(path: Path, allowed_parent: Path, prefix: str) -> None:
    """Remove a temp tree strictly inside allowed_parent with the given prefix (cross-volume safe)."""
    p = Path(path)
    if not p.exists():
        return
    rp = p.resolve()
    ra = Path(allowed_parent).resolve()
    if rp.parent != ra or not rp.name.startswith(prefix):
        raise ValueError(f"refusing to remove unexpected temp path: {rp}")
    def _onerr(func, target, _exc):
        try:
            os.chmod(target, 0o200)
            func(target)
        except OSError:
            pass

    try:
        shutil.rmtree(rp, onerror=_onerr)
    except OSError:
        pass
    # never mask an in-flight build exception with temp-cleanup failures
    try:
        if rp.exists():
            shutil.rmtree(rp, ignore_errors=True)
    except OSError:
        pass


def _paths_overlap(a: Path, b: Path) -> bool:
    ra, rb = Path(a).resolve(), Path(b).resolve()
    return ra == rb or ra in rb.parents or rb in ra.parents


def _check_no_symlink_tree(root: Path) -> None:
    for d, dirs, names in os.walk(root):
        for n in dirs + names:
            p = Path(d) / n
            if p.is_symlink() or (getattr(p.lstat(), "st_file_attributes", 0) & 0x400):
                raise BuildFailure(f"refusing staging tree with link/junction: {p}")


# --------------------------------------------------------------------------- mod check gate
def mod_check(staging_dir: Path, *, vicerpf: Path = DEFAULT_VICERPF, game_dir: Path = DEFAULT_GAME_DIR,
              expected_new_icons: list[dict[str, str]] | None = None,
              expected_files: int | None = None,
              progress: ProgressFn = _noop_progress, strict: bool = True) -> dict[str, Any]:
    """Run `vicerpf mod check <game> <staging> --layer vodka --json` and verify icon keys."""
    staging_dir = Path(staging_dir).resolve()
    progress(f"gate: vicerpf mod check on {staging_dir}")
    r = run_cmd([str(vicerpf), "mod", "check", Path(game_dir).as_posix(), staging_dir.as_posix(),
                 "--layer", "vodka", "--json"], timeout=CHECK_TIMEOUT)
    raw_out = (r.stdout or "").strip()
    parsed: dict[str, Any] | None = None
    if raw_out:
        try:
            v = json.loads(raw_out)
            if isinstance(v, dict):
                parsed = v
        except json.JSONDecodeError:
            for line in raw_out.splitlines():
                line = line.strip()
                if line.startswith("{"):
                    try:
                        v = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(v, dict) and ("errors" in v or "warnings" in v):
                        parsed = v
    errors = list(parsed.get("errors", [])) if parsed is not None else [f"unparseable mod check output: {raw_out[-400:]}"]
    warnings = list(parsed.get("warnings", [])) if parsed is not None and isinstance(parsed.get("warnings", []), list) else []
    files_count = parsed.get("files") if parsed is not None else None

    icon_checks: list[dict[str, Any]] = []
    icons_ok = True
    for ic in (expected_new_icons or []):
        rel, want_hex = ic["rel"], ic["name64_hex"].lower().removeprefix("0x").zfill(16)
        matched = [w for w in warnings if w.startswith(f"{rel}:") and f"is added as {want_hex}" in w]
        ok = len(matched) == 1
        icons_ok = icons_ok and ok
        icon_checks.append({"rel": rel, "expected_name64_hex": want_hex, "matched_warnings": matched, "ok": ok})

    files_ok = True if expected_files is None else (files_count == expected_files)
    ok = bool(r.returncode == 0 and parsed is not None and not errors and icons_ok and files_ok)
    info = {
        "ok": ok, "returncode": r.returncode, "files": files_count, "expected_files": expected_files,
        "errors": errors, "warnings": warnings, "icon_checks": icon_checks, "icons_ok": icons_ok,
        "files_ok": files_ok, "stderr_tail": (r.stderr or "")[-600:],
    }
    if not ok and strict:
        raise BuildFailure("vicerpf mod check failed", {"ok": False, "stage": "mod_check", "mod_check": info})
    return info


# --------------------------------------------------------------------------- plan (multi-station)
def _plan_internal(sources: list[Path], *, base_staging: Path, deep: bool,
                   pinned_trackids: dict[str, dict[str, int]] | None,
                   keep_original_loudness: bool):
    """Returns (project_plan_internal, items_or_None, issues_list, formatted_plan, pins)."""
    base_staging = Path(base_staging).resolve()
    try:
        registry = ea.StagingRegistry(base_staging)
    except ea.AdapterError as e:
        raise BuildFailure(f"cannot read base staging registry ({base_staging}): {e}", exit_code=2) from e

    items, vrep = ea.validate_project_sources([Path(s) for s in sources], deep=deep)
    issues: list[dict[str, Any]] = list(vrep.to_list())
    if not vrep.ok or not items:
        ea.close_sources(items)
        return None, None, issues, None, {}
    manifests = [m for m, _, _ in items]
    try:
        pp, prep = ea.plan_project(manifests, registry, pinned_trackids=pinned_trackids,
                                   keep_original_loudness=keep_original_loudness)
    finally:
        ea.close_sources(items)
    issues.extend(prep.to_list())
    formatted = ea.format_project_plan(pp)
    pins = ea.pins_from_report({"project": formatted}) if formatted is not None else {}
    ok = vrep.ok and prep.ok and pp is not None
    return (pp if ok else None), items, issues, formatted, pins


def plan_layer(sources: list[Path], *, base_staging: Path = DEFAULT_BASE_STAGING, deep: bool = False,
               pinned_trackids: dict[str, dict[str, int]] | None = None,
               keep_original_loudness: bool = False) -> dict[str, Any]:
    """Validate N station sources or one bundle and produce the stage-2 multi-station plan."""
    pp, _items, issues, formatted, pins = _plan_internal(
        [Path(s) for s in sources], base_staging=base_staging, deep=deep,
        pinned_trackids=pinned_trackids, keep_original_loudness=keep_original_loudness,
    )
    n_st = len(formatted["stations"]) if formatted else 0
    n_tr = sum(len(s["identity"]["tracks"]) for s in formatted["stations"]) if formatted else 0
    return {
        "ok": pp is not None, "stage": "plan", "builder_version": BUILDER_VERSION,
        "adapter_version": ea.STAGE2_ADAPTER_VERSION,
        "base_staging": str(Path(base_staging).resolve()),
        "station_count": n_st, "track_count": n_tr,
        "project": formatted, "identity": formatted, "pins": pins,
        "issues": issues, "warnings": [i for i in issues if i.get("level") == "warning"],
    }


# --------------------------------------------------------------------------- build staging layer
def build_layer(sources: list[Path], out_dir: Path, *,
                base_staging: Path = DEFAULT_BASE_STAGING,
                cache_dir: Path | None = None,
                imported_awc_dir: Path | None = None,
                pinned_trackids: dict[str, dict[str, int]] | None = None,
                keep_original_loudness: bool = False,
                version: str | None = None,
                vicerpf: Path = DEFAULT_VICERPF,
                game_dir: Path = DEFAULT_GAME_DIR,
                ffmpeg: Path | None = None,
                work_parent: Path | None = None,
                run_external_check: bool = True,
                progress: ProgressFn = _noop_progress) -> dict[str, Any]:
    """Build and verify a Konchelga stage-2 vicerpf staging layer; atomically publish at out_dir.

    `out_dir` must not exist beforehand. On any failure nothing is left at `out_dir` and all
    temp directories are removed. Only stdout-free progress callbacks are used.
    """
    t0 = time.time()
    sources = [Path(s) for s in sources]
    out_dir = Path(out_dir).resolve()
    base_staging = Path(base_staging).resolve()
    game_dir = Path(game_dir).resolve()
    vicerpf = Path(vicerpf).resolve()
    cache_dir = Path(cache_dir).resolve() if cache_dir is not None else default_cache_dir().resolve()
    imp_store = (Path(imported_awc_dir).resolve() if imported_awc_dir is not None
                 else imported_awc_store_dir())

    if out_dir.exists():
        raise BuildFailure(f"output staging already exists (refusing to overwrite): {out_dir}", exit_code=2)
    for label, other in (("base staging", base_staging), ("game folder", game_dir),
                         ("VODKA folder", DEFAULT_VODKA_MODS.parent),
                         ("editor runtime", MOD.resolve()),
                         ("AWC cache", cache_dir),
                         ("imported AWC store", imp_store)):
        if _paths_overlap(out_dir, other):
            raise BuildFailure(f"out_dir {out_dir} overlaps {label} {other} — refusing", exit_code=2)
    for s in sources:
        sr = Path(s).resolve()
        if sr.is_dir() and _paths_overlap(out_dir, sr):
            raise BuildFailure(f"out_dir {out_dir} overlaps source folder {sr} — refusing", exit_code=2)
    if not (base_staging / MAN).is_file():
        raise BuildFailure(f"base staging manifest missing: {base_staging / MAN}", exit_code=2)
    if not vicerpf.is_file():
        raise BuildFailure(f"vicerpf binary missing: {vicerpf}", exit_code=2)
    if not (game_dir / GAME_EXE_NAME).is_file():
        raise BuildFailure(f"game executable missing: {game_dir / GAME_EXE_NAME}", exit_code=2)
    # Resolved lazily: a project containing ONLY imported ready AWCs (`awcRef`) never re-encodes
    # audio and therefore does not need ffmpeg at all.
    ff_bin = Path(ffmpeg).resolve() if ffmpeg is not None else find_ffmpeg()[0]
    # vicerpf cannot convert radiostationmetadata.zmt to XML without its entry-name list. Make that a
    # clear early env error instead of the cryptic "expected 1 converted ZMT XML, got 0" later.
    names = find_vicerpf_names()
    if names is None:
        raise BuildFailure(
            "vicerpf names list not found (needed to convert radiostationmetadata.zmt): run "
            "`vicerpf names build <game folder>` once (writes %LOCALAPPDATA%\\vicerpf\\names.txt), "
            "or set SIX_VICERPF_NAMES / VICERPF_NAMES to a names.txt file",
            {"ok": False, "stage": "env", "code": "vicerpf_names_missing"}, exit_code=2)
    os.environ["VICERPF_NAMES"] = str(names)

    wparent = Path(work_parent).resolve() if work_parent is not None else out_dir.parent
    wparent.mkdir(parents=True, exist_ok=True)
    if wparent == out_dir or out_dir in wparent.parents:
        raise BuildFailure(f"temp work parent {wparent} must not be inside out_dir {out_dir}", exit_code=2)
    for bad in (game_dir, DEFAULT_VODKA_MODS, MOD.resolve(), Path(base_staging).resolve()):
        if _paths_overlap(wparent, bad):
            raise BuildFailure(f"temp work parent {wparent} overlaps protected folder {bad}", exit_code=2)

    progress("step 1/6: validate sources (deep CRC) + collision plan")
    pp, _items, plan_issues, formatted_plan, pins = _plan_internal(
        sources, base_staging=base_staging, deep=True,
        pinned_trackids=pinned_trackids, keep_original_loudness=keep_original_loudness,
    )
    if pp is None:
        raise BuildFailure("project source validation / collision plan failed",
                           {"ok": False, "stage": "plan", "project": formatted_plan, "identity": formatted_plan,
                            "pins": pins, "issues": plan_issues,
                            "warnings": [i for i in plan_issues if i.get("level") == "warning"]})

    need_ffmpeg = any(not t.get("awcRef") for st in pp["stations"] for t in st["manifest"]["tracks"])
    if need_ffmpeg and (ff_bin is None or not Path(ff_bin).is_file()):
        raise BuildFailure("ffmpeg binary not found (required to encode non-imported audio tracks)",
                           exit_code=2)

    base_man = json.loads((base_staging / MAN).read_text(encoding="utf-8-sig"))
    for k in ("name", "author", "build", "version", "files"):
        if k not in base_man:
            raise BuildFailure(f"base staging manifest missing {k!r}", exit_code=2)

    items, vrep2 = ea.validate_project_sources(sources, deep=False)
    if not vrep2.ok or not items:
        ea.close_sources(items)
        raise BuildFailure("sources became unreadable between plan and extraction",
                           {"ok": False, "stage": "validate", "issues": vrep2.to_list()})
    if [m["stationId"] for m, _, _ in items] != [s["stationId"] for s in pp["stations"]]:
        ea.close_sources(items)
        raise BuildFailure("internal station order mismatch between plan and source archive list")

    progress("step 2/6: copy base staging into isolated build directory")
    tmp_root = Path(tempfile.mkdtemp(prefix="eb_stage_", dir=wparent))
    published = False
    try:
        _check_no_symlink_tree(base_staging)
        base_tree = b41.tree(base_staging)
        stage_dir = tmp_root / "layer"
        shutil.copytree(base_staging, stage_dir)

        tracks_in: list[dict[str, Any]] = []
        tracks_by_station: dict[str, list[dict[str, Any]]] = {}
        label_spec: list[dict[str, Any]] = []
        audio_tracks_info: list[dict[str, Any]] = []
        icon_reports: list[dict[str, Any]] = []
        added_files: set[str] = set()
        total_tracks = sum(len(m["tracks"]) for m in (m for m, _, _ in items))
        done_tracks = 0
        n_hits = 0

        progress("step 3/6: encode audio tracks -> Opus 256k / AWC (using content cache)")
        for si, (s, (m, arc, _d)) in enumerate(zip(pp["stations"], items)):
            slug = s["identity"]["station"]["slug"]
            keep_orig = bool(s["keep_original_loudness"])
            s_tracks_in: list[dict[str, Any]] = []
            s_labels: list[dict[str, Any]] = []
            for t_ident, t_man in zip(s["identity"]["tracks"], m["tracks"]):
                if t_ident["track_id"] != t_man["id"] or t_ident["path"] != t_man["path"]:
                    raise BuildFailure("track identity/manifest order mismatch")
                awc_ref = t_man.get("awcRef")
                if awc_ref is not None:
                    if not isinstance(awc_ref, str) or not re.fullmatch(r"[0-9a-f]{64}", awc_ref):
                        raise BuildFailure(f"invalid awcRef for track {t_man.get('title')!r}: {awc_ref!r}")
                    raw_awc: bytes | None = None
                    sp = (imp_store / f"{awc_ref}.awc").resolve()
                    if sp.parent == imp_store and sp.is_file() and not sp.is_symlink():
                        if not (0 < sp.stat().st_size <= ea.LIMITS["audio_bytes"]):
                            raise BuildFailure(f"stored imported AWC has invalid size: {sp}")
                        raw_awc = sp.read_bytes()
                        if sha256_bytes(raw_awc) != awc_ref:
                            raise BuildFailure(f"stored imported AWC sha256 mismatch: {sp}")
                    if raw_awc is None and arc.has(t_man["path"]):
                        try:
                            raw_awc = arc.read(t_man["path"], ea.LIMITS["audio_bytes"])
                        except ea.AdapterError as e:
                            raise BuildFailure(f"cannot read bundled AWC {t_man['path']} from station "
                                               f"{s['name']!r}: {e}") from e
                        if sha256_bytes(raw_awc) != awc_ref:
                            raise BuildFailure(f"bundled AWC {t_man['path']} sha256 != awcRef")
                    if raw_awc is None:
                        raise BuildFailure(
                            f"imported AWC not found for track {t_man['title']!r} (awcRef {awc_ref}); "
                            "re-import the source layer on this PC (Import -> local layer) to restore it",
                            {"ok": False, "stage": "imported_awc_missing", "awcRef": awc_ref},
                        )
                    awc_bytes, awc_info = retarget_cached_awc(
                        raw_awc, t_ident["stream"], t_ident["trackid"], awc_ref, cache_dir,
                        progress=lambda msg, _slug=slug: progress(f"[{_slug}] {msg}"),
                    )
                else:
                    ext = t_man["path"].rsplit(".", 1)[1]
                    src_file = tmp_root / "src_audio" / f"s{si:03d}_{t_man['index']:04d}.{ext}"
                    src_file.parent.mkdir(parents=True, exist_ok=True)
                    try:
                        arc.extract_entry(t_man["path"], src_file, ea.LIMITS["audio_bytes"])
                    except ea.AdapterError as e:
                        raise BuildFailure(f"cannot extract {t_man['path']} from station {s['name']!r}: {e}") from e
                    try:
                        awc_bytes, awc_info = encode_track_awc(
                            src_file, t_ident["stream"], t_ident["trackid"],
                            keep_original_loudness=keep_orig, cache_dir=cache_dir,
                            ffmpeg=ff_bin, tmp_dir=tmp_root / "enc_tmp",
                            progress=lambda msg, _slug=slug: progress(f"[{_slug}] {msg}"),
                        )
                    finally:
                        try:
                            src_file.unlink()
                        except OSError:
                            pass
                if awc_info.get("cache_hit"):
                    n_hits += 1
                done_tracks += 1
                progress(f"audio progress {done_tracks}/{total_tracks}: {t_ident['stream']} ready")

                awc_rel = f"{AWC_DIR_REL}/{t_ident['stream']}.awc"
                if (stage_dir / awc_rel).exists():
                    raise BuildFailure(f"AWC path already exists in base staging: {awc_rel}")
                (stage_dir / awc_rel).parent.mkdir(parents=True, exist_ok=True)
                (stage_dir / awc_rel).write_bytes(awc_bytes)
                added_files.add(awc_rel)

                h = t_ident["hashes"]
                tr_in = {
                    "stream": t_ident["stream"], "sound_hash": h["sound"], "title_hash": h["title"],
                    "tag_hash": h["tag"], "track_hash": h["track"], "rtt_hash": h["rtt"],
                    "rtb_hash": h["rtb"], "leaf_hash": h["leaf"], "trackid": t_ident["trackid"],
                    "tag_inline": t_ident["tag_inline"], "title_inline": t_ident["title_inline"],
                    "cue": awc_info["cue"], "dur_ms": awc_info["duration_ms"],
                    "container": h["container"], "wave": h["wave"],
                    "table1_name": t_ident["table1_name"], "awc_size": len(awc_bytes),
                    "station_slug": slug,
                }
                tracks_in.append(tr_in)
                s_tracks_in.append(tr_in)
                s_labels.append({
                    "s_key": ea.hx(t_ident["label_keys"]["s"]), "a_key": ea.hx(t_ident["label_keys"]["a"]),
                    "title_key": ea.hx(h["title"]), "s_text": t_ident["s_text"], "a_text": t_ident["a_text"],
                })
                row_info = dict(awc_info)
                row_info.pop("cue", None)
                audio_tracks_info.append({
                    "stationId": s["stationId"], "slug": slug, "track_id": t_ident["track_id"],
                    "trackid": t_ident["trackid"],
                    "index": t_ident["index"], "path": t_ident["path"], "awc_rel": awc_rel,
                    **row_info, "cue": awc_info["cue"],
                })

            tracks_by_station[slug] = s_tracks_in
            try:
                icon_raw = arc.read(ea.ICON_NAME, ea.LIMITS["icon_bytes"])
            except ea.AdapterError as e:
                raise BuildFailure(f"cannot read icon.png of station {s['name']!r}: {e}") from e
            icon_png, icon_info = normalize_stage_icon(icon_raw)
            label = s["identity"]["station"]["label"]
            icon_rel = f"{ICON_DIR_REL}/{label}.png"
            if (stage_dir / icon_rel).exists():
                raise BuildFailure(f"icon path already exists in base staging: {icon_rel}")
            (stage_dir / icon_rel).parent.mkdir(parents=True, exist_ok=True)
            (stage_dir / icon_rel).write_bytes(icon_png)
            added_files.add(icon_rel)
            n64 = s["identity"]["station"]["name64"]
            icon_reports.append({
                "slug": slug, "label": label, "rel": icon_rel,
                "name64": ea.hx64(n64), "name64_hex_lower": f"{n64:016x}", **icon_info,
            })
            label_spec.append({
                "slug": slug, "st_hash": s["identity"]["station"]["hash"],
                "name": s["name"], "name_locales": dict(s["name_locales"]), "tracks": s_labels,
            })

        progress("step 4/6: patch music_common / sounds_common / BankSizes / ZMT / icons / 13-locale labels")
        stations_in = [{"identity": s["identity"]} for s in pp["stations"]]
        music_out, music_info = patch_music_common((stage_dir / MUSIC).read_bytes(), stations_in, tracks_in, tracks_by_station)
        (stage_dir / MUSIC).write_bytes(music_out)
        progress("music_common patched and read back OK")

        sounds_out, sounds_info = patch_sounds((stage_dir / SOUNDS).read_bytes(), tracks_in)
        (stage_dir / SOUNDS).write_bytes(sounds_out)
        progress("sounds_common patched and read back OK")

        bank_out, bank_info = patch_bank((stage_dir / BANK_SIZES).read_bytes(), tracks_in)
        (stage_dir / BANK_SIZES).write_bytes(bank_out)
        progress("BankSizes patched and read back OK")

        zmt_pairs = [(s["identity"]["station"]["hash"], s["identity"]["station"]["name64"]) for s in pp["stations"]]
        zmt_out, zmt_info = build_zmt_from_staged((stage_dir / ZMT_REL).read_bytes(), zmt_pairs,
                                                 vicerpf, game_dir, tmp_root, progress)
        (stage_dir / ZMT_REL).write_bytes(zmt_out)
        progress("radiostationmetadata.zmt rebuilt and verified OK")

        label_info = patch_labels(stage_dir, label_spec)
        progress("labels merged into all 13 locales OK")

        # ---- manifest ------------------------------------------------------------
        new_version = version or f"0.48.{int(time.strftime('%j')) * 1000000 + int(time.strftime('%H%M%S'))}"
        if not re.fullmatch(r"\d+\.\d+\.\d+", new_version):
            raise BuildFailure(f"version must be semver X.Y.Z, got {new_version!r}", exit_code=2)
        while new_version == base_man["version"]:
            maj, mino, pat = new_version.split(".")
            new_version = f"{maj}.{mino}.{int(pat) + 1}"

        station_names = ", ".join(s["name"] for s in pp["stations"])
        all_keep = all(s["keep_original_loudness"] for s in pp["stations"])
        any_keep = any(s["keep_original_loudness"] for s in pp["stations"])
        loud_txt = "original loudness (owner checkbox)" if all_keep else (
            "mixed loudness (some original)" if any_keep else f"normalize {TARGET_I} LUFS / TP<={TP_CEIL} dBTP")
        short_names = station_names[:160]
        description = (f"Konchelga SIX Radio Editor build on base {base_man['version']}: "
                       f"+{len(pp['stations'])} station(s) [{short_names}], +{len(tracks_in)} music-only tracks "
                       f"(clean direct TL, flags_byte=3, pairs (178,10485)); {loud_txt}; Opus 256k 20ms 640B.")
        new_man = dict(base_man)
        new_man["version"] = new_version
        new_man["description"] = description
        all_disk_files = sorted(
            p.relative_to(stage_dir).as_posix() for p in stage_dir.rglob("*")
            if p.is_file() and p.relative_to(stage_dir).as_posix() != MAN
        )
        if not set(base_man["files"]).issubset(set(all_disk_files)):
            raise BuildFailure("a base staging manifest file disappeared during build")
        new_man["files"] = all_disk_files
        (stage_dir / MAN).write_text(json.dumps(new_man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        # ---- tree diff + manifest exactness --------------------------------------
        _check_no_symlink_tree(stage_dir)
        after_tree = b41.tree(stage_dir)
        removed = sorted(set(base_tree) - set(after_tree))
        added = sorted(set(after_tree) - set(base_tree))
        changed = sorted(k for k in set(base_tree) & set(after_tree) if base_tree[k] != after_tree[k])
        expected_changed = sorted(
            {MUSIC, SOUNDS, BANK_SIZES, ZMT_REL, MAN}
            | {f"data.rpf/data/lang/{loc}_final.rpf/{kind}.zldbmt.json" for loc in LOCALES for kind in ("global", "trackid")}
        )
        if removed or set(added) != added_files or sorted(changed) != expected_changed:
            raise BuildFailure("staging tree diff does not match the stage-2 contract",
                               {"ok": False, "stage": "tree_diff", "removed": removed, "added": added,
                                "changed": changed, "expected_added": sorted(added_files),
                                "expected_changed": expected_changed})
        if len(all_disk_files) != len(after_tree) - 1:
            raise BuildFailure("manifest file list and on-disk tree disagree")

        # ---- external vicerpf gate (before publishing out_dir!) -------------------
        mc_info: dict[str, Any] | None = None
        if run_external_check:
            mc_info = mod_check(
                stage_dir, vicerpf=vicerpf, game_dir=game_dir,
                expected_new_icons=[{"rel": ic["rel"], "name64_hex": ic["name64_hex_lower"]} for ic in icon_reports],
                expected_files=len(new_man["files"]), progress=progress, strict=True,
            )

        progress(f"step 6/6: publish verified staging to {out_dir}")
        out_dir.parent.mkdir(parents=True, exist_ok=True)
        if out_dir.exists():
            raise BuildFailure(f"out_dir appeared during build — refusing to replace: {out_dir}", exit_code=2)
        try:
            os.rename(stage_dir, out_dir)
        except OSError:
            shutil.move(str(stage_dir), str(out_dir))
        published = True
    finally:
        ea.close_sources(items)
        if tmp_root.exists():
            _rm_tmp(tmp_root, wparent, "eb_stage_")

    return {
        "ok": True, "stage": "build", "builder_version": BUILDER_VERSION,
        "adapter_version": ea.STAGE2_ADAPTER_VERSION,
        "staging_dir": str(out_dir), "base_staging": str(base_staging),
        "manifest": new_man, "mod_name": new_man["name"], "version": new_version,
        "build": new_man["build"],
        "project": formatted_plan, "identity": formatted_plan, "pins": pins,
        "audio": {
            "pipe_version": AUDIO_PIPE_VERSION, "cache_dir": str(cache_dir),
            "tracks_total": len(audio_tracks_info), "cache_hits": n_hits,
            "cache_misses": len(audio_tracks_info) - n_hits,
            "target_lufs": TARGET_I, "tp_ceiling_dbtp": TP_CEIL, "tracks": audio_tracks_info,
        },
        "music_common": music_info, "sounds_common": sounds_info, "bank_sizes": bank_info,
        "zmt": zmt_info, "icons": icon_reports, "labels": label_info,
        "tree": {"removed": removed, "added": added, "changed": changed,
                 "files_count": len(new_man["files"]), "contract_ok": True},
        "mod_check": mc_info,
        "issues": plan_issues + vrep2.to_list(),
        "warnings": [i for i in (plan_issues + vrep2.to_list()) if i.get("level") == "warning"],
        "elapsed_sec": round(time.time() - t0, 2),
        "published": published,
    }


# --------------------------------------------------------------------------- post-install read-back
def _ls_json(vicerpf: Path, rpf_path: str, exe: Path) -> list[dict[str, Any]]:
    out = vicerpf_text(vicerpf, ["ls", "--json", "--exe", str(exe), rpf_path], timeout=CHECK_TIMEOUT)
    rows: list[dict[str, Any]] = []
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                v = json.loads(line)
            except json.JSONDecodeError as e:
                raise BuildFailure(f"vicerpf ls emitted invalid JSON line: {e}") from e
            if isinstance(v, dict):
                rows.append(v)
    return rows


def _cat_bytes(vicerpf: Path, entry_path: str, exe: Path, *, timeout: int = CHECK_TIMEOUT) -> bytes:
    return vicerpf_bin_bytes(vicerpf, ["cat", "--exe", str(exe), entry_path], timeout=timeout)


def _convert_files(vicerpf: Path, entry_path: str, out_dir: Path, exe: Path, pattern: str) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    vicerpf_text(vicerpf, ["convert", "--exe", str(exe), entry_path, "-o", str(out_dir)], timeout=CHECK_TIMEOUT)
    return list(out_dir.rglob(pattern))


def verify_installed(expected_dir: Path, mods_dir: Path, *,
                     game_dir: Path = DEFAULT_GAME_DIR, vicerpf: Path = DEFAULT_VICERPF,
                     work_dir: Path | None = None,
                     progress: ProgressFn = _noop_progress,
                     expected_zmt_count: int | None = None,
                     strict: bool = False) -> dict[str, Any]:
    """Independent binary read-back of installed archives via vicerpf vs expected package/staging.

    Works for both a freshly built staging folder and a backed-up installed package folder
    (`mods/vicerpf/packages/<name>`). Never writes to `mods_dir` or `game_dir`.
    """
    expected_dir = Path(expected_dir).resolve()
    mods_dir = Path(mods_dir).resolve()
    game_dir = Path(game_dir).resolve()
    vicerpf = Path(vicerpf).resolve()
    exe = game_dir / GAME_EXE_NAME
    rpf_root = mods_dir / "rpf"
    ia_path = rpf_root / "audio.rpf"
    id_path = rpf_root / "data.rpf"
    ttpf_path = rpf_root / ICON_DIR_REL.split("data.rpf/")[-1] if ICON_DIR_REL.startswith("data.rpf/") else rpf_root / "data/ttdb/ui/ttdb_ui.ttpf"

    if not (expected_dir / MAN).is_file():
        raise BuildFailure(f"expected package/staging manifest missing: {expected_dir / MAN}", exit_code=2)
    man = json.loads((expected_dir / MAN).read_text(encoding="utf-8-sig"))
    files = list(man.get("files", []))
    if not files:
        raise BuildFailure(f"expected manifest has empty files list: {expected_dir}", exit_code=2)

    res: dict[str, Any] = {
        "ok": False, "expected_dir": str(expected_dir), "mods_dir": str(mods_dir),
        "mod_name": man.get("name"), "version": man.get("version"), "checks_failed": [],
    }

    def section(name: str, ok: bool) -> bool:
        res[f"{name}_ok"] = bool(ok)
        if not ok:
            res["checks_failed"].append(name)
        progress(f"verify: {name} {'OK' if ok else 'FAIL'}")
        return bool(ok)

    progress("verify: reading vicerpf/mods.json")
    mj_path = mods_dir / "vicerpf/mods.json"
    mj = json.loads(mj_path.read_text(encoding="utf-8")) if mj_path.is_file() else None
    mj_info: dict[str, Any] = {"exists": mj is not None}
    if mj is not None:
        entries = [m for m in mj.get("mods", []) if str(m.get("name", "")).casefold() == str(man["name"]).casefold()]
        entry = entries[0] if len(entries) == 1 else None
        efiles = entry.get("files") if entry and isinstance(entry.get("files"), list) else None
        mj_ok = bool(
            mj.get("built_for") == man.get("build") and entry is not None
            and entry.get("version") == man.get("version")
            and efiles is not None and len(efiles) == len(files) and set(efiles) == set(files)
        )
        mj_info.update(built_for=mj.get("built_for"), mods_count=len(mj.get("mods", [])),
                       matched_entries=len(entries), version=entry.get("version") if entry else None,
                       expected_version=man.get("version"), files_count=len(efiles or []),
                       expected_files_count=len(files))
    else:
        mj_ok = False
    mj_info["ok"] = mj_ok
    res["mods_json"] = mj_info
    section("mods_json", mj_ok)

    if not ia_path.is_file() or not id_path.is_file():
        res["missing_installed_archives"] = [str(p) for p in (ia_path, id_path) if not p.is_file()]
        section("installed_archives_present", False)
        res["ALL_PASS"] = False
        if strict:
            raise BuildFailure("post-install read-back failed (installed archives missing)", res)
        return res
    section("installed_archives_present", True)

    ia, sa = ia_path.as_posix(), (game_dir / "audio.rpf").as_posix()
    idr = id_path.as_posix()

    progress("verify: packlist_rel.txt == stock and top-level audio.rpf entries == stock")
    inst_pl = _cat_bytes(vicerpf, f"{ia}/core.metadata.rpf/config/packlist_rel.txt", exe)
    stock_pl = _cat_bytes(vicerpf, f"{sa}/core.metadata.rpf/config/packlist_rel.txt", exe)
    top_inst = _ls_json(vicerpf, ia, exe)
    top_stock = _ls_json(vicerpf, sa, exe)
    ti = {str(e.get("hash")) for e in top_inst}
    ts = {str(e.get("hash")) for e in top_stock}
    stray = any("e03bf3d2440c477d" in str(v).lower() for e in top_inst for v in e.values())
    res["packlist_and_top"] = {
        "packlist_matches_stock": inst_pl == stock_pl,
        "top_level_count": len(top_inst), "top_stock_count": len(top_stock),
        "top_added_vs_stock": sorted(ti - ts), "top_removed_vs_stock": sorted(ts - ti),
        "stray_e03bf3d2440c477d_present": stray,
    }
    section("packlist_and_top", inst_pl == stock_pl and ti == ts and not stray)

    progress("verify: 3 core.metadata.rpf resources byte-identical")
    meta_checks = {}
    meta_ok = True
    for rel in (MUSIC, SOUNDS, BANK_SIZES):
        inner = rel.split("/", 1)[1]
        want = (expected_dir / rel).read_bytes()
        got = _cat_bytes(vicerpf, f"{ia}/{inner}", exe, timeout=VICERPF_TIMEOUT)
        ok = got == want
        meta_ok = meta_ok and ok
        meta_checks[inner] = {"size": len(got), "expected_size": len(want),
                              "sha256": sha256_bytes(got), "matches_expected": ok}
    res["metadata_binaries"] = meta_checks
    section("metadata_binaries", meta_ok)

    progress("verify: custom AWCs present and byte-identical (hash + joaat + size + sha256)")
    ff_rel = "sfx/core.radiostation.flash_fm.rpf"
    ff_path = f"{ia}/{ff_rel}"
    ff_ls = _ls_json(vicerpf, ff_path, exe)
    awc_files = sorted(f for f in files if f.startswith(AWC_DIR_REL + "/") and f.lower().endswith(".awc"))
    awc_info: dict[str, Any] = {}
    awc_ok = bool(awc_files)
    for rel in awc_files:
        fname = rel.rsplit("/", 1)[-1]
        want_b = (expected_dir / rel).read_bytes()
        want_sha = sha256_bytes(want_b)
        jt_exp = f"{na.joaat(fname):08x}"
        # vicerpf ls --json reports name=null for entries whose filename is not in names.txt
        # (normal for newly added custom AWCs); the joaat column always carries joaat(filename).
        jt_cands = [e for e in ff_ls if str(e.get("joaat") or "").lower().removeprefix("0x") == jt_exp]
        nm_cands = [e for e in ff_ls if str(e.get("name") or "").casefold() == fname.casefold()]
        cands = jt_cands
        uniq = (len(cands) == 1 and int(cands[0].get("size", -1)) == len(want_b)
                and (not nm_cands or cands[0] in nm_cands))
        got_sha = None
        if uniq:
            got_b = _cat_bytes(vicerpf, f"{ff_path}/{cands[0]['hash']}", exe, timeout=VICERPF_TIMEOUT)
            got_sha = sha256_bytes(got_b)
        ok = bool(uniq and got_sha == want_sha)
        awc_ok = awc_ok and ok
        awc_info[fname] = {"size": len(want_b), "joaat_expected": jt_exp,
                           "joaat_candidates": len(jt_cands), "name_candidates": len(nm_cands),
                           "listed_name": (cands[0].get("name") if cands else None),
                           "unique_joaat_and_size": uniq, "joaat_ok": bool(cands),
                           "sha256_expected": want_sha, "sha256_installed": got_sha, "ok": ok}
    res["awc_count_expected"] = len(awc_files)
    res["awc_count_in_flash_fm"] = len(ff_ls)
    res["awc_readback"] = awc_info
    section("awc_all_match", awc_ok)

    progress("verify: labels in all 13 locales (installed binary -> convert -> JSON exact compare)")
    wroot_parent = Path(work_dir).resolve() if work_dir is not None else Path(tempfile.gettempdir())
    wroot_parent.mkdir(parents=True, exist_ok=True)
    lbl_per_loc: dict[str, Any] = {}
    lbl_ok = True
    with tempfile.TemporaryDirectory(prefix="eb_vlbl_", dir=wroot_parent) as tmp:
        tmp_root = Path(tmp)
        for loc in LOCALES:
            lang_rel = f"data/lang/{loc}_final.rpf"
            out_t, out_g = tmp_root / loc / "t", tmp_root / loc / "g"
            ft = _convert_files(vicerpf, f"{idr}/{lang_rel}/trackid.zldbmt", out_t, exe, "trackid.zldbmt.json")
            fg = _convert_files(vicerpf, f"{idr}/{lang_rel}/global.zldbmt", out_g, exe, "global.zldbmt.json")
            if len(ft) != 1 or len(fg) != 1:
                raise BuildFailure(f"{loc}: vicerpf convert produced unexpected JSON count ({len(ft)}, {len(fg)})")
            tj = _canon_label_map(json.loads(ft[0].read_text(encoding="utf-8")))
            gj = _canon_label_map(json.loads(fg[0].read_text(encoding="utf-8")))
            st_t = _canon_label_map(json.loads((expected_dir / f"data.rpf/{lang_rel}/trackid.zldbmt.json").read_text(encoding="utf-8")))
            st_g = _canon_label_map(json.loads((expected_dir / f"data.rpf/{lang_rel}/global.zldbmt.json").read_text(encoding="utf-8")))
            t_kept = all(tj.get(k) == v for k, v in st_t.items())
            g_kept = all(gj.get(k) == v for k, v in st_g.items())
            stock_kept = tj.get(b46.STOCK_TRACKID_CHECK_KEY) == st_t.get(b46.STOCK_TRACKID_CHECK_KEY)
            ok = (len(tj) == len(st_t) and len(gj) == len(st_g) and t_kept and g_kept and stock_kept)
            lbl_ok = lbl_ok and ok
            lbl_per_loc[loc] = {"trackid_keys": len(tj), "trackid_expected": len(st_t),
                                "global_keys": len(gj), "global_expected": len(st_g),
                                "trackid_kept": t_kept, "global_kept": g_kept, "ok": ok}
    res["labels_per_locale"] = lbl_per_loc
    section("labels_13_locales", lbl_ok)

    progress("verify: installed radiostationmetadata.zmt byte-equal + valid XML item set")
    inst_zmt = _cat_bytes(vicerpf, f"{idr}/data/audio/radiostationmetadata.zmt", exe)
    staged_zmt = (expected_dir / ZMT_REL).read_bytes()
    zmt_eq = inst_zmt == staged_zmt
    zmt_info: dict[str, Any] = {"size": len(inst_zmt), "expected_size": len(staged_zmt),
                                "sha256": sha256_bytes(inst_zmt), "byte_equal_expected": zmt_eq}
    xml_ok = False
    with tempfile.TemporaryDirectory(prefix="eb_vzmt_", dir=wroot_parent) as tmp:
        fx = _convert_files(vicerpf, f"{idr}/data/audio/radiostationmetadata.zmt", Path(tmp), exe,
                            "radiostationmetadata.zmt.xml")
        if len(fx) == 1:
            root = ET.parse(fx[0]).getroot()
            arr = root.find(".//_0x161DDBB0")
            if arr is not None:
                items = arr.findall("Item")
                h32s = []
                n64s = set()
                fields_ok = True
                for it in items:
                    a = it.findtext("_0x20B11317")
                    b = (it.findtext("_0xC458D70E") or "").strip().lower()
                    if not a or len(b) != 16:
                        fields_ok = False
                        break
                    h32s.append(a.upper())
                    n64s.add(b)
                count_ok = arr.attrib.get("n") == str(len(items)) and len(items) > 0
                exp_cnt_ok = True if expected_zmt_count is None else len(items) == expected_zmt_count
                xml_ok = bool(fields_ok and count_ok and len(set(h32s)) == len(h32s) and exp_cnt_ok)
                zmt_info.update(item_count=len(items), n_attr=arr.attrib.get("n"),
                                unique_station_hashes=(len(set(h32s)) == len(h32s)), xml_ok=xml_ok)
    zmt_all_ok = bool(zmt_eq and xml_ok)
    zmt_info["ok"] = zmt_all_ok
    res["zmt"] = zmt_info
    section("zmt", zmt_all_ok)

    progress("verify: installed ttdb_ui.ttpf store passes verify and holds all custom icons")
    tv = run_cmd([str(vicerpf), "verify", "--exe", str(exe), str(ttpf_path)], timeout=CHECK_TIMEOUT)
    ttpf_verify_ok = bool(tv.returncode == 0 and "0 problems" in ((tv.stdout or "") + (tv.stderr or "")))
    icon_files = sorted(f for f in files if f.startswith(ICON_DIR_REL + "/") and f.lower().endswith(".png"))
    tex_checks: dict[str, Any] = {}
    tex_ok = bool(icon_files)
    ttpf_posix = ttpf_path.as_posix()
    with tempfile.TemporaryDirectory(prefix="eb_vtex_", dir=wroot_parent) as tmp:
        tmp_root = Path(tmp)
        for rel in icon_files:
            label = Path(rel).stem
            key_hex = f"{ea.name64(label):016x}"
            sub = tmp_root / key_hex
            pngs = _convert_files(vicerpf, f"{ttpf_posix}/{key_hex}", sub, exe, "*.png")
            ok = len(pngs) == 1
            entry: dict[str, Any] = {"key_hex": key_hex, "label": label, "png_count": len(pngs)}
            if ok:
                im_a = Image.open(pngs[0]).convert("RGBA")
                im_b = Image.open(expected_dir / rel).convert("RGBA")
                entry["size"] = list(im_a.size)
                if im_a.size == im_b.size and im_a.size[0] == im_a.size[1]:
                    d = ImageChops.difference(im_a, im_b)
                    stt = ImageStat.Stat(d)
                    max_ch = max(hi for _, hi in d.getextrema())
                    mean_max = max(stt.mean)
                    rms_max = max(stt.rms)
                    entry.update(max_channel_diff=max_ch, mean_abs_max=round(mean_max, 4), rms_max=round(rms_max, 4))
                    ok = bool(max_ch <= 16 and mean_max < 1.0 and rms_max < 3.0)
                else:
                    ok = False
            entry["ok"] = ok
            tex_ok = tex_ok and ok
            tex_checks[rel] = entry
    res["ttpf"] = {"exists": ttpf_path.is_file(), "verify_ok": ttpf_verify_ok,
                   "verify_tail": ((tv.stdout or "") + (tv.stderr or "")).strip()[-300:],
                   "textures": tex_checks, "ok": ttpf_verify_ok and tex_ok}
    section("ttpf_and_icons", ttpf_verify_ok and tex_ok)

    res["ALL_PASS"] = not res["checks_failed"] and all(
        v for k, v in res.items() if k.endswith("_ok") and isinstance(v, bool)
    )
    res["ok"] = res["ALL_PASS"]
    if strict and not res["ALL_PASS"]:
        raise BuildFailure("post-install binary read-back gate FAILED", res)
    return res


def verify_uninstalled(mods_dir: Path, mod_name: str, installed_awc_names: list[str], *,
                       vicerpf: Path = DEFAULT_VICERPF, game_dir: Path = DEFAULT_GAME_DIR) -> dict[str, Any]:
    """Check a mod is uninstalled and (if audio.rpf still exists in mods/rpf) its AWCs are gone."""
    mods_dir = Path(mods_dir).resolve()
    rpf_root = mods_dir / "rpf"
    mj_path = mods_dir / "vicerpf/mods.json"
    still_in_json = False
    if mj_path.is_file():
        mj = json.loads(mj_path.read_text(encoding="utf-8"))
        still_in_json = any(str(m.get("name", "")).casefold() == mod_name.casefold() for m in mj.get("mods", []))
    pkgs = mods_dir / "vicerpf/packages"
    pkg_present = pkgs.is_dir() and any(p.is_dir() and p.name.casefold() == mod_name.casefold() for p in pkgs.iterdir())
    audio_present = (rpf_root / "audio.rpf").is_file()
    awc_left: list[str] = []
    if audio_present and installed_awc_names:
        exe = Path(game_dir).resolve() / GAME_EXE_NAME
        ff_ls = _ls_json(Path(vicerpf), f"{(rpf_root / 'audio.rpf').as_posix()}/sfx/core.radiostation.flash_fm.rpf", exe)
        present_jt = {str(e.get("joaat", "")).lower() for e in ff_ls}
        for fn in installed_awc_names:
            if f"{na.joaat(fn):08x}" in present_jt:
                awc_left.append(fn)
    ok = (not still_in_json) and (not pkg_present) and (not awc_left)
    return {"ok": ok, "mod_in_mods_json": still_in_json, "package_dir_present": pkg_present,
            "installed_audio_rpf_present": audio_present, "awc_still_present": awc_left}


# --------------------------------------------------------------------------- target profiles & safety
TARGET_PROFILE_NAMES = ("vodka", "custom")
VICERPF_LAYERS = ("vodka", "victory", "larp", "darner")


def resolve_target(profile: str, *, custom_mods_dir: Path | str | None = None,
                   layer: str | None = None) -> dict[str, Any]:
    if profile not in TARGET_PROFILE_NAMES:
        raise BuildFailure(f"unknown target profile {profile!r} (expected one of {TARGET_PROFILE_NAMES})", exit_code=2)
    if profile == "vodka":
        if layer is not None and layer != "vodka":
            raise BuildFailure("the 'vodka' target profile only supports layer 'vodka'", exit_code=2)
        mods_dir = DEFAULT_VODKA_MODS.resolve()
        layer_name = "vodka"
    else:
        if custom_mods_dir is None or not str(custom_mods_dir).strip():
            raise BuildFailure("target profile 'custom' requires custom_mods_dir (path to launcher 'mods' folder)", exit_code=2)
        mods_dir = Path(str(custom_mods_dir)).expanduser().resolve()
        layer_name = layer or "vodka"
        if layer_name not in VICERPF_LAYERS:
            raise BuildFailure(f"layer must be one of {VICERPF_LAYERS}, got {layer_name!r}", exit_code=2)
    return {
        "profile": profile, "mods_dir": str(mods_dir), "layer": layer_name,
        "rpf_dir": str(mods_dir / "rpf"), "vicerpf_dir": str(mods_dir / "vicerpf"),
        "packages_dir": str(mods_dir / "vicerpf/packages"),
        "is_real_vodka": mods_dir == DEFAULT_VODKA_MODS.resolve(),
    }


def check_game_closed() -> dict[str, Any]:
    """Read-only `tasklist` proof that no game process is running (never kills anything)."""
    found: list[str] = []
    for proc in GAME_PROC_NAMES:
        r = run_cmd(["tasklist", "/FI", f"IMAGENAME eq {proc}", "/FO", "CSV", "/NH"], timeout=30)
        if r.returncode != 0:
            raise BuildFailure(f"tasklist failed (rc={r.returncode}) — cannot prove game is closed: {(r.stderr or '')[-300:]}",
                               exit_code=2)
        for line in (r.stdout or "").splitlines():
            if not line.strip():
                continue
            first = line.split('","')[0].strip('"').strip().lower()
            if first == proc.lower():
                found.append(line.strip())
    if found:
        raise BuildFailure(f"{GAME_EXE_NAME} is running ({len(found)} process(es)); close the game before installing",
                           {"ok": False, "stage": "safety", "code": "game_running", "processes": found[:5]}, exit_code=2)
    return {"game_running": False, "checked_names": list(GAME_PROC_NAMES)}


def game_running_readonly() -> bool | None:
    try:
        check_game_closed()
        return False
    except BuildFailure as e:
        if (e.report or {}).get("code") == "game_running":
            return True
        return None
    except Exception:
        return None


def validate_target_paths(mods_dir: Path, *, game_dir: Path, staging_dir: Path | None = None,
                          forbidden_overlaps: list[Path] | None = None) -> None:
    md = Path(mods_dir).resolve()
    gd = Path(game_dir).resolve()
    if md.parent == md:
        raise BuildFailure(f"refusing filesystem/drive root as mods_dir: {md}", exit_code=2)
    if _paths_overlap(md, gd):
        raise BuildFailure(f"mods_dir {md} overlaps the game folder {gd} — refusing (game folder is read-only)", exit_code=2)
    if MOD.name == "konchelga_radio" and (md == REPO.resolve() or md in REPO.resolve().parents):
        raise BuildFailure(f"refusing mods_dir {md}: repository root or its parent", exit_code=2)
    for prot in (MOD.resolve(), DEFAULT_BASE_STAGING.resolve(),
                 Path(DEFAULT_VICERPF).resolve().parent, (WORK / "probe").resolve()):
        if _paths_overlap(md, prot):
            raise BuildFailure(f"mods_dir {md} overlaps protected project path {prot}", exit_code=2)
    if staging_dir is not None and _paths_overlap(md, Path(staging_dir).resolve()):
        raise BuildFailure(f"mods_dir {md} overlaps staging_dir {staging_dir}", exit_code=2)
    for extra in (forbidden_overlaps or []):
        if _paths_overlap(md, Path(extra).resolve()):
            raise BuildFailure(f"mods_dir {md} overlaps protected state/backup path {extra}", exit_code=2)


def check_vodka_sessions_closed(mods_dir: Path) -> None:
    if Path(mods_dir).resolve() != DEFAULT_VODKA_MODS.resolve():
        return
    if not WORK.is_dir():
        return
    ready: list[str] = []
    for sj in sorted(WORK.glob("session*/session.json")):
        try:
            d = json.loads(sj.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if str(d.get("state", "")).upper() == "READY":
            ready.append(f"{sj.parent.name} (id={d.get('id')}, version={d.get('version')})")
    if ready:
        raise BuildFailure(f"a session.py session is still READY on real VODKA ({', '.join(ready)}); "
                           f"run session.py close/check first — refusing editor install", exit_code=2)


def default_state_dir() -> Path:
    env = os.environ.get("SIX_EDITOR_STATE_DIR")
    return Path(env) if env else (default_editor_home() / "state")


def default_backup_root() -> Path:
    env = os.environ.get("SIX_EDITOR_BACKUP_DIR")
    return Path(env) if env else (default_editor_home() / "backups")


def _state_key(mods_dir: Path) -> str:
    norm = os.path.normcase(str(Path(mods_dir).resolve()))
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:20]


def _state_file(state_dir: Path, mods_dir: Path) -> Path:
    return Path(state_dir) / f"target_{_state_key(mods_dir)}.json"


def _load_state(state_dir: Path, mods_dir: Path) -> dict[str, Any] | None:
    p = _state_file(state_dir, mods_dir)
    if not p.is_file():
        return None
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
        return v if isinstance(v, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def _save_state(state_dir: Path, mods_dir: Path, state: dict[str, Any]) -> None:
    state_dir = Path(state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)
    p = _state_file(state_dir, mods_dir)
    tmp = p.with_name(p.name + "." + uuid.uuid4().hex[:8] + ".tmp")
    tmp.write_text(json.dumps(json_safe(state), indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def _journal(state_dir: Path, mods_dir: Path, event: str, extra: dict[str, Any] | None = None) -> None:
    try:
        state_dir = Path(state_dir)
        state_dir.mkdir(parents=True, exist_ok=True)
        rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "event": event,
               "mods_dir": str(Path(mods_dir).resolve())}
        if extra:
            rec.update(json_safe(extra))
        with open(state_dir / f"journal_{_state_key(mods_dir)}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, allow_nan=False) + "\n")
    except OSError:
        pass


def _env_fingerprint(game_dir: Path, mods_dir: Path) -> dict[str, Any]:
    """Cheap non-mutating proof inputs: game files size+mtime_ns and loader DLL sha256."""
    game_dir = Path(game_dir).resolve()
    mods_dir = Path(mods_dir).resolve()
    out: dict[str, Any] = {}
    for name in ("audio.rpf", "data.rpf", GAME_EXE_NAME):
        p = game_dir / name
        if p.is_file():
            st = p.stat()
            out[f"game_{name}"] = [st.st_size, st.st_mtime_ns]
        else:
            out[f"game_{name}"] = None
    dll = mods_dir / "vicerpf_mods.dll"
    out["loader_dll_sha256"] = sha256_file(dll) if dll.is_file() else None
    return out


# --------------------------------------------------------------------------- install / rollback
def _run_vicerpf_mod(vicerpf: Path, args: list[str], *, action_label: str, progress: ProgressFn) -> dict[str, Any]:
    progress(f"vicerpf: {action_label}")
    r = run_cmd([str(vicerpf), *args], timeout=VICERPF_TIMEOUT, progress=progress)
    out_txt = ((r.stdout or "") + ("\n" + r.stderr if r.stderr else "")).strip()
    return {"ok": r.returncode == 0, "returncode": r.returncode, "output_tail": out_txt[-4000:]}


def _vicerpf_failure_summary(vi: dict[str, Any]) -> tuple[str, str, str]:
    """(reason, code, hint) from a failed vicerpf run: its last error line, a stable code, an actionable hint."""
    tail = str(vi.get("output_tail") or "")
    lines = [ln.strip() for ln in tail.splitlines() if ln.strip()]
    err_lines = [ln for ln in lines if ln.lower().startswith("error:")]
    reason = err_lines[-1] if err_lines else (lines[-1] if lines else "")
    reason = re.sub(r"^error\s*:\s*", "", reason, flags=re.I)
    if len(reason) > 500:
        reason = reason[:497] + "..."
    low = reason.lower()
    if any(s in low for s in ("access refused", "access is denied", "os error 5", "os error 32",
                              "being used by another process", "отказано в доступе")):
        return reason, "target_locked", (
            "the installed package folder or a deployed archive is locked by another program — close File "
            "Explorer windows and other apps opened inside the VODKA mods folder (mods\\vicerpf\\packages, "
            "mods\\rpf), then retry")
    return reason, ("vicerpf_failed" if reason else "vicerpf_failed_unknown"), ""


def custom_station_hashes(staging_dir: Path, *, stock_staging: Path | None = None) -> list[int]:
    """class-16 station hashes present in the staging layer but not in the clean stock base layer.

    Used as the duplicate-fix scope for the installed layer: only custom stations get the early
    history commit, stock stations are never touched by the hook."""
    stage_music = Path(staging_dir) / MUSIC
    if not stage_music.is_file():
        raise BuildFailure(f"staging music_common missing: {stage_music}",
                           {"ok": False, "code": "staging_invalid"}, exit_code=2)
    base = Path(stock_staging if stock_staging is not None else DEFAULT_BASE_STAGING)
    stock_music = base / MUSIC
    if not stock_music.is_file():
        raise BuildFailure(f"clean stock base layer music_common missing: {stock_music}",
                           {"ok": False, "code": "stock_base_missing"}, exit_code=2)
    try:
        m_stage = na.Meta(stage_music.read_bytes(), "hooks-stage-music")
        m_stock = na.Meta(stock_music.read_bytes(), "hooks-stock-music")
    except na.NativeError as e:
        raise BuildFailure(f"cannot parse music_common for the duplicate-fix scope: {e}",
                           {"ok": False, "code": "staging_invalid"}, exit_code=2)
    if m_stage.schema != na.SCHEMA_MUSIC or m_stock.schema != na.SCHEMA_MUSIC:
        raise BuildFailure("music_common schema mismatch while computing the duplicate-fix scope",
                           {"ok": False, "code": "staging_invalid"}, exit_code=2)
    stage16 = {o.hash for o in m_stage.objects if o.cls == 16}
    stock16 = {o.hash for o in m_stock.objects if o.cls == 16}
    return sorted(h & 0xFFFFFFFF for h in (stage16 - stock16) if h & 0xFFFFFFFF)


def _atomic_write_text(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + "." + uuid.uuid4().hex[:8] + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def deploy_duplicate_fix_hooks(vodka_root: Path, station_hashes: list[int], *,
                               hooks_asi: Path | None = None) -> dict[str, Any]:
    """Deploy the duplicate-fix VISE plugin and its station scope into a VODKA root (fail-closed).

    Without this hook the engine commits the started music track to the history ring too late and
    the next-slot pre-pick repeats it (D81 / run 62). Every VODKA-target install must end with the
    plugin active and the scope listing the layer's custom stations; anything else raises."""
    root = Path(vodka_root).resolve()
    plugins = root / "plugins"
    disabled = plugins / ".disabled"
    asi_src = Path(hooks_asi) if hooks_asi is not None else default_hooks_asi()
    active = plugins / HOOKS_ASI_NAME
    off = disabled / HOOKS_ASI_NAME
    scope_path = root / HOOKS_SCOPE_NAME
    hashes = sorted({int(h) & 0xFFFFFFFF for h in station_hashes if int(h) & 0xFFFFFFFF})

    def fail(code: str, msg: str, hint: str = "") -> None:
        raise BuildFailure(msg, {
            "ok": False, "action": "duplicate_fix_hooks", "code": code,
            "vodka_root": str(root), "hook_path": str(active), "scope_path": str(scope_path),
            "error": msg, "hint": hint,
        }, exit_code=1)

    if not plugins.is_dir():
        fail("hooks_no_plugin_dir", f"VISE plugin directory not found: {plugins}",
             "install/enable VISE in the VODKA launcher (its plugins folder is required for the "
             "duplicate-track fix), then retry")
    if not (root / "xinput1_4.dll").is_file():
        hint = ("VISE entry proxy is disabled (xinput1_4.dll.off) — re-enable VISE via the VODKA "
                "launcher, then retry" if (root / "xinput1_4.dll.off").is_file() else
                "VISE is not installed in this VODKA folder — install VISE via the VODKA launcher, then retry")
        fail("hooks_vise_inactive", f"VISE is not active in {root}: duplicate-track fix would not load", hint)
    if not asi_src.is_file():
        fail("hooks_binary_missing", f"duplicate-fix plugin binary not found: {asi_src}",
             "editor package is incomplete or hooks were not built — rebuild the editor runtime "
             "(build-runtime-hooks.cmd + prepare:runtime)")

    src_sha = sha256_file(asi_src)
    tmp = active.with_name(active.name + "." + uuid.uuid4().hex[:8] + ".tmp")
    shutil.copyfile(asi_src, tmp)
    os.replace(tmp, active)
    stale_disabled = False
    if off.is_file():
        off.unlink()  # VODKA reports a file conflict when active+disabled copies coexist
        stale_disabled = True
    scope_txt = ("# SIX Radio Editor duplicate-fix scope: custom station hashes of the installed layer\n"
                 "# read by konchelga_runtime_hooks.asi at game start; one hex hash per line\n"
                 + "\n".join(f"0x{h:08x}" for h in hashes) + "\n")
    _atomic_write_text(scope_path, scope_txt)

    got_sha = sha256_file(active) if active.is_file() else None
    got_scope = scope_path.read_text(encoding="utf-8") if scope_path.is_file() else ""
    missing = [f"0x{h:08x}" for h in hashes if f"0x{h:08x}" not in got_scope.lower()]
    if got_sha != src_sha or missing:
        fail("hooks_deploy_verify_failed", "installed duplicate-fix hook or scope file failed read-back",
             "retry install and check permissions on the VODKA folder")
    return {
        "ok": True, "status": "active", "action": "duplicate_fix_hooks",
        "vodka_root": str(root), "hook_path": str(active), "hook_sha256": got_sha,
        "scope_path": str(scope_path), "stations": [f"0x{h:08x}" for h in hashes],
        "stale_disabled_removed": stale_disabled,
    }


def install_layer(staging_dir: Path, *, profile: str = "vodka",
                  custom_mods_dir: Path | str | None = None, layer: str | None = None,
                  closed: bool = False,
                  game_dir: Path = DEFAULT_GAME_DIR, vicerpf: Path = DEFAULT_VICERPF,
                  state_dir: Path | None = None, backup_root: Path | None = None,
                  work_dir: Path | None = None,
                  hooks_asi: Path | None = None,
                  process_checker: Callable[[], dict[str, Any]] = check_game_closed,
                  progress: ProgressFn = _noop_progress) -> dict[str, Any]:
    """Install a staging layer into a target profile (atomic vicerpf deploy + read-back + rollback point)."""
    if not closed:
        raise BuildFailure("refusing to install without explicit confirmation that the game is closed (--closed)",
                           {"ok": False, "code": "closed_required"}, exit_code=2)
    target = resolve_target(profile, custom_mods_dir=custom_mods_dir, layer=layer)
    mods_dir = Path(target["mods_dir"])
    game_dir = Path(game_dir).resolve()
    vicerpf = Path(vicerpf).resolve()
    sdir = Path(state_dir).resolve() if state_dir is not None else default_state_dir().resolve()
    broot = Path(backup_root).resolve() if backup_root is not None else default_backup_root().resolve()

    validate_target_paths(mods_dir, game_dir=game_dir, staging_dir=staging_dir,
                          forbidden_overlaps=[sdir, broot])
    for p_label, p in (("state_dir", sdir), ("backup_root", broot)):
        if _paths_overlap(p, game_dir):
            raise BuildFailure(f"{p_label} {p} overlaps game folder — refusing", exit_code=2)

    staging_dir = Path(staging_dir).resolve()
    if not (staging_dir / MAN).is_file():
        raise BuildFailure(f"staging manifest missing: {staging_dir / MAN}", exit_code=2)
    man = json.loads((staging_dir / MAN).read_text(encoding="utf-8-sig"))
    for k in ("name", "version", "build", "files"):
        if k not in man:
            raise BuildFailure(f"staging manifest missing {k}", exit_code=2)

    proc_info = process_checker()
    check_vodka_sessions_closed(mods_dir)

    progress("install: running vicerpf mod check on staging before touching target")
    mc = mod_check(staging_dir, vicerpf=vicerpf, game_dir=game_dir,
                   expected_files=len(man["files"]), progress=progress, strict=True)

    env_before = _env_fingerprint(game_dir, mods_dir)
    mod_name = str(man["name"])

    # Duplicate-track fix (D81): the layer only plays without repeats when the VISE plugin is
    # active and its scope lists this layer's custom stations. Deploy before touching the target.
    if profile == "vodka":
        try:
            dup_stations = custom_station_hashes(staging_dir)
            duplicate_fix = deploy_duplicate_fix_hooks(mods_dir.parent, dup_stations, hooks_asi=hooks_asi)
        except BuildFailure as hbf:
            rep = dict(hbf.report or {})
            rep.update({
                "ok": False, "action": "install", "stage": "duplicate_fix_hooks",
                "target": target, "staging_dir": str(staging_dir), "version": man["version"],
                "mod_check": mc,
                "rollback_available": bool((_load_state(sdir, mods_dir) or {}).get("rollback_available")),
            })
            _journal(sdir, mods_dir, "install_failed_hooks", {"code": rep.get("code"), "error": str(hbf)})
            raise BuildFailure(str(hbf), rep, exit_code=hbf.exit_code) from hbf
    else:
        duplicate_fix = {
            "ok": True, "status": "skipped_non_vodka", "action": "duplicate_fix_hooks",
            "stations": [],
            "note": "duplicate-fix hook applies to the VODKA target only (no VISE in custom targets)",
        }
    progress(f"duplicate-fix hooks: {duplicate_fix['status']}"
             + (f" ({', '.join(duplicate_fix.get('stations') or [])})" if duplicate_fix.get("stations") else ""))

    # locate currently installed package (case-insensitive, matching vicerpf's mods.json name)
    pkgs_root = mods_dir / "vicerpf/packages"
    mj_pre_path = mods_dir / "vicerpf/mods.json"
    mj_pre = json.loads(mj_pre_path.read_text(encoding="utf-8")) if mj_pre_path.is_file() else {"mods": []}
    prior_names = [str(m.get("name")) for m in mj_pre.get("mods", [])
                   if str(m.get("name", "")).casefold() == mod_name.casefold()]
    installed_name = prior_names[0] if prior_names else mod_name
    pkg_dir = pkgs_root / installed_name
    prev_state = _load_state(sdir, mods_dir)

    ts = time.strftime("%Y%m%d_%H%M%S", time.gmtime()) + "_" + uuid.uuid4().hex[:6]
    safe_ver = re.sub(r"[^0-9A-Za-z._-]", "_", str(man["version"]))
    bdir = broot / _state_key(mods_dir) / f"{ts}_{safe_ver}"
    backup_info: dict[str, Any] = {"kind": "uninstall", "backup_dir": str(bdir),
                                  "backup_package_dir": None, "previous_version": None,
                                  "backup_manifest_sha256": None,
                                  "installed_awc_names": sorted(
                                      f.rsplit("/", 1)[-1] for f in man["files"]
                                      if f.startswith(AWC_DIR_REL + "/") and f.lower().endswith(".awc"))}
    if pkg_dir.is_dir():
        progress(f"backup: copying current installed package to {bdir / 'package'} (outside mods_dir)")
        _check_no_symlink_tree(pkg_dir)
        dest_pkg = bdir / "package"
        dest_pkg.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(pkg_dir, dest_pkg)
        src_t = b41.tree(pkg_dir)
        dst_t = b41.tree(dest_pkg)
        if src_t != dst_t or MAN not in dst_t:
            raise BuildFailure("backup copy of current package failed hash verification — refusing to install", exit_code=1)
        old_man = json.loads((dest_pkg / MAN).read_text(encoding="utf-8-sig"))
        backup_info.update(kind="package", backup_package_dir=str(dest_pkg),
                           previous_version=old_man.get("version"),
                           backup_manifest_sha256=dst_t[MAN])

    state_base = {
        "schema": "six.radio.target-state/1",
        "mods_dir": str(mods_dir), "layer": target["layer"], "profile": profile,
        "mod_name": mod_name, "mod_name_on_disk": installed_name,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    _journal(sdir, mods_dir, "install_start", {"version": man["version"], "backup_kind": backup_info["kind"]})

    vr_args = ["mod", "install", game_dir.as_posix(), staging_dir.as_posix(),
               "--mods", mods_dir.as_posix(), "--layer", target["layer"],
               "--exe", (game_dir / GAME_EXE_NAME).as_posix()]
    vi = _run_vicerpf_mod(vicerpf, vr_args, action_label=f"mod install v{man['version']}", progress=progress)

    env_after = _env_fingerprint(game_dir, mods_dir)
    game_untouched = all(env_before[k] == env_after[k] for k in env_before if k.startswith("game_"))
    loader_untouched = env_before["loader_dll_sha256"] == env_after["loader_dll_sha256"]

    if not vi["ok"]:
        # vicerpf install is all-or-nothing; never overwrite a prior good rollback point on failed install.
        reason, vi_code, hint = _vicerpf_failure_summary(vi)
        _journal(sdir, mods_dir, "install_failed_vicerpf", {"rc": vi["returncode"], "code": vi_code, "reason": reason})
        err = ("vicerpf mod install failed: " + reason if reason
               else "vicerpf mod install failed (target folder left unchanged by vicerpf)")
        report = {
            "ok": False, "action": "install", "stage": "vicerpf_install", "code": vi_code,
            "target": target, "staging_dir": str(staging_dir), "version": man["version"],
            "vicerpf_result": vi, "game_folder_untouched": game_untouched, "loader_untouched": loader_untouched,
            "rollback_available": bool((prev_state or {}).get("rollback_available")),
            "mod_check": mc, "error": err, "hint": hint,
        }
        raise BuildFailure(err, report)

    # Install landed in vicerpf: record rollback point BEFORE running our read-back gate.
    st_now = dict(prev_state or {})
    st_now.update(state_base)
    st_now.update({
        "rollback_available": True,
        "rollback": {
            "kind": backup_info["kind"], "backup_package_dir": backup_info["backup_package_dir"],
            "backup_manifest_sha256": backup_info["backup_manifest_sha256"],
            "previous_version": backup_info["previous_version"],
            "installed_awc_names": backup_info["installed_awc_names"],
            "created_at": state_base["updated_at"],
        },
        "installed": {"staging_dir": str(staging_dir), "version": man["version"], "at": state_base["updated_at"]},
        "duplicate_fix": duplicate_fix,
        "last_verify_ok": None, "needs_attention": False,
    })
    _save_state(sdir, mods_dir, st_now)

    try:
        vres = verify_installed(staging_dir, mods_dir, game_dir=game_dir, vicerpf=vicerpf,
                                work_dir=work_dir, progress=progress, strict=True)
    except BuildFailure as bf:
        st_now["last_verify_ok"] = False
        st_now["needs_attention"] = True
        st_now["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        _save_state(sdir, mods_dir, st_now)
        _journal(sdir, mods_dir, "install_verify_failed", {})
        report = dict(bf.report)
        report.update({
            "ok": False, "action": "install", "stage": "post_install_verify",
            "target": target, "staging_dir": str(staging_dir), "version": man["version"],
            "vicerpf_result": vi, "verify": bf.report,
            "rollback_available": True, "rollback_kind": backup_info["kind"],
            "rollback_previous_version": backup_info["previous_version"],
            "game_folder_untouched": game_untouched, "loader_untouched": loader_untouched,
            "duplicate_fix": duplicate_fix,
            "error": "install deployed, but post-install binary read-back FAILED — use Rollback to restore previous state",
        })
        raise BuildFailure("post-install read-back failed; rollback state saved", report) from bf

    st_now["last_verify_ok"] = True
    st_now["needs_attention"] = False
    _save_state(sdir, mods_dir, st_now)
    _journal(sdir, mods_dir, "install_done_verified", {"version": man["version"]})

    return {
        "ok": True, "action": "install", "target": target,
        "staging_dir": str(staging_dir), "version": man["version"], "mod_name": mod_name,
        "vicerpf_result": vi, "mod_check": mc, "verify": vres,
        "rollback_available": True, "rollback": st_now["rollback"],
        "game_folder_untouched": game_untouched, "loader_untouched": loader_untouched,
        "duplicate_fix": duplicate_fix,
        "process_check": proc_info,
    }


def rollback_target(*, profile: str = "vodka",
                    custom_mods_dir: Path | str | None = None, layer: str | None = None,
                    closed: bool = False,
                    game_dir: Path = DEFAULT_GAME_DIR, vicerpf: Path = DEFAULT_VICERPF,
                    state_dir: Path | None = None, work_dir: Path | None = None,
                    process_checker: Callable[[], dict[str, Any]] = check_game_closed,
                    progress: ProgressFn = _noop_progress) -> dict[str, Any]:
    """Rollback the last install on this target using its external backup (or uninstall if none existed)."""
    if not closed:
        raise BuildFailure("refusing to rollback without explicit confirmation that the game is closed (--closed)",
                           {"ok": False, "code": "closed_required"}, exit_code=2)
    target = resolve_target(profile, custom_mods_dir=custom_mods_dir, layer=layer)
    mods_dir = Path(target["mods_dir"])
    game_dir = Path(game_dir).resolve()
    vicerpf = Path(vicerpf).resolve()
    sdir = Path(state_dir).resolve() if state_dir is not None else default_state_dir().resolve()
    validate_target_paths(mods_dir, game_dir=game_dir, forbidden_overlaps=[sdir])

    proc_info = process_checker()
    check_vodka_sessions_closed(mods_dir)

    st = _load_state(sdir, mods_dir)
    if not st or not st.get("rollback_available") or not isinstance(st.get("rollback"), dict):
        raise BuildFailure("no rollback point recorded for this target",
                           {"ok": False, "action": "rollback", "target": target,
                            "code": "no_rollback_point"}, exit_code=2)
    rb = st["rollback"]
    env_before = _env_fingerprint(game_dir, mods_dir)
    _journal(sdir, mods_dir, "rollback_start", {"kind": rb.get("kind")})

    if rb.get("kind") == "package":
        bpkg_s = rb.get("backup_package_dir") or rb.get("package_dir")
        bpkg = Path(bpkg_s).resolve() if bpkg_s else None
        if bpkg is None or not (bpkg / MAN).is_file() or not bpkg.is_dir():
            raise BuildFailure(f"rollback backup package folder is missing: {bpkg_s}",
                               {"ok": False, "action": "rollback", "code": "backup_missing",
                                "rollback_available": True}, exit_code=1)
        actual_msha = sha256_file(bpkg / MAN)
        want_msha = rb.get("backup_manifest_sha256") or rb.get("manifest_sha256")
        if want_msha and actual_msha != want_msha:
            raise BuildFailure("rollback backup manifest SHA256 mismatch (backup modified?) — refusing to install",
                               {"ok": False, "action": "rollback", "code": "backup_tampered",
                                "rollback_available": True}, exit_code=1)
        vr_args = ["mod", "install", game_dir.as_posix(), bpkg.as_posix(),
                   "--mods", mods_dir.as_posix(), "--layer", target["layer"],
                   "--exe", (game_dir / GAME_EXE_NAME).as_posix()]
        vi = _run_vicerpf_mod(vicerpf, vr_args, action_label="mod install (rollback to previous package)",
                              progress=progress)
        if not vi["ok"]:
            _journal(sdir, mods_dir, "rollback_failed_vicerpf", {"rc": vi["returncode"]})
            report = {"ok": False, "action": "rollback", "mode": "restore_package",
                      "stage": "vicerpf_install", "target": target, "vicerpf_result": vi,
                      "rollback_available": True,
                      "error": "vicerpf mod install of the rollback package failed (mods folder unchanged)"}
            raise BuildFailure("rollback install failed", report)

        bman = json.loads((bpkg / MAN).read_text(encoding="utf-8-sig"))
        vres = verify_installed(bpkg, mods_dir, game_dir=game_dir, vicerpf=vicerpf,
                                work_dir=work_dir, progress=progress, strict=False)
        env_after = _env_fingerprint(game_dir, mods_dir)
        game_untouched = all(env_before[k] == env_after[k] for k in env_before if k.startswith("game_"))
        loader_untouched = env_before["loader_dll_sha256"] == env_after["loader_dll_sha256"]
        ok = bool(vres["ok"] and game_untouched and loader_untouched)

        st["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        st["last_verify_ok"] = ok
        st["needs_attention"] = not ok
        if ok:
            st["rollback_available"] = False
            st["rollback"] = None
            st["last_rollback"] = {"ok": True, "mode": "restore_package",
                                   "restored_version": bman.get("version"),
                                   "at": st["updated_at"]}
        _save_state(sdir, mods_dir, st)
        _journal(sdir, mods_dir, "rollback_done" if ok else "rollback_verify_failed", {})
        report = {
            "ok": ok, "action": "rollback", "mode": "restore_package", "target": target,
            "restored_version": bman.get("version"), "restored_from": str(bpkg),
            "vicerpf_result": vi, "verify": vres,
            "rollback_available": not ok,
            "game_folder_untouched": game_untouched, "loader_untouched": loader_untouched,
        }
        if not ok:
            report["error"] = "rollback deployed, but verification failed — backup rollback state kept, inspect before retrying"
            raise BuildFailure("rollback read-back verification failed", report)
        return report

    if rb.get("kind") == "uninstall":
        mod_name = str(st.get("mod_name") or "Konchelga FM native demo")
        mj_path = mods_dir / "vicerpf/mods.json"
        mj = json.loads(mj_path.read_text(encoding="utf-8")) if mj_path.is_file() else {"mods": []}
        present = any(str(m.get("name", "")).casefold() == mod_name.casefold() for m in mj.get("mods", []))
        vi: dict[str, Any] = {"ok": True, "skipped_already_uninstalled": True}
        if present:
            vr_args = ["mod", "uninstall", game_dir.as_posix(), mod_name,
                       "--mods", mods_dir.as_posix(), "--layer", target["layer"],
                       "--exe", (game_dir / GAME_EXE_NAME).as_posix()]
            vi = _run_vicerpf_mod(vicerpf, vr_args, action_label="mod uninstall (rollback when no prior mod)",
                                  progress=progress)
            if not vi["ok"]:
                _journal(sdir, mods_dir, "rollback_uninstall_failed", {"rc": vi["returncode"]})
                report = {"ok": False, "action": "rollback", "mode": "uninstall",
                          "stage": "vicerpf_uninstall", "target": target, "vicerpf_result": vi,
                          "rollback_available": True,
                          "error": "vicerpf mod uninstall failed (mods folder unchanged)"}
                raise BuildFailure("rollback uninstall failed", report)
        vres = verify_uninstalled(mods_dir, mod_name, list(rb.get("installed_awc_names") or []),
                                  vicerpf=vicerpf, game_dir=game_dir)
        env_after = _env_fingerprint(game_dir, mods_dir)
        game_untouched = all(env_before[k] == env_after[k] for k in env_before if k.startswith("game_"))
        loader_untouched = env_before["loader_dll_sha256"] == env_after["loader_dll_sha256"]
        ok = bool(vres["ok"] and game_untouched and loader_untouched)

        st["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        st["last_verify_ok"] = ok
        st["needs_attention"] = not ok
        if ok:
            st["rollback_available"] = False
            st["rollback"] = None
            st["last_rollback"] = {"ok": True, "mode": "uninstall", "at": st["updated_at"]}
        _save_state(sdir, mods_dir, st)
        _journal(sdir, mods_dir, "rollback_done" if ok else "rollback_verify_failed", {})
        report = {
            "ok": ok, "action": "rollback", "mode": "uninstall", "target": target,
            "vicerpf_result": vi, "verify": vres,
            "rollback_available": not ok,
            "game_folder_untouched": game_untouched, "loader_untouched": loader_untouched,
        }
        if not ok:
            report["error"] = "uninstall rollback did not verify cleanly — state kept for inspection"
            raise BuildFailure("rollback verification failed after uninstall", report)
        return report

    raise BuildFailure(f"unknown rollback kind {rb.get('kind')!r}", exit_code=2)


def targets_status(*, profile: str = "vodka", custom_mods_dir: Path | str | None = None,
                   layer: str | None = None, state_dir: Path | None = None,
                   game_dir: Path = DEFAULT_GAME_DIR, base_staging: Path = DEFAULT_BASE_STAGING,
                   vicerpf: Path = DEFAULT_VICERPF) -> dict[str, Any]:
    """Read-only status of a target profile + environment defaults (safe when target is empty)."""
    target = resolve_target(profile, custom_mods_dir=custom_mods_dir, layer=layer)
    mods_dir = Path(target["mods_dir"])
    sdir = Path(state_dir).resolve() if state_dir is not None else default_state_dir().resolve()
    st = _load_state(sdir, mods_dir)
    mj_path = mods_dir / "vicerpf/mods.json"
    mj_info: dict[str, Any] = {"exists": mj_path.is_file()}
    if mj_path.is_file():
        try:
            mj = json.loads(mj_path.read_text(encoding="utf-8"))
            mj_info.update(built_for=mj.get("built_for"),
                           mods=[{"name": m.get("name"), "version": m.get("version")}
                                 for m in mj.get("mods", [])])
        except (OSError, json.JSONDecodeError) as e:
            mj_info["error"] = str(e)
    ia = mods_dir / "rpf/audio.rpf"
    ff = find_ffmpeg()[0]
    names = find_vicerpf_names()
    return {
        "ok": True, "target": target,
        "installed_mods_json": mj_info,
        "installed_audio_rpf": {"exists": ia.is_file(), "size": ia.stat().st_size if ia.is_file() else None},
        "loader_present": (mods_dir / "vicerpf_mods.dll").is_file(),
        "rollback_available": bool(st and st.get("rollback_available") and st.get("rollback")),
        "rollback": (st or {}).get("rollback"),
        "needs_attention": bool((st or {}).get("needs_attention")),
        "last_rollback": (st or {}).get("last_rollback"),
        "state_dir": str(sdir),
        "game_running": game_running_readonly(),
        "defaults": {
            "base_staging": str(Path(base_staging).resolve()),
            "base_staging_exists": (Path(base_staging).is_dir()),
            "vicerpf": str(Path(vicerpf).resolve()), "vicerpf_exists": Path(vicerpf).is_file(),
            "game_dir": str(Path(game_dir).resolve()),
            "game_exe_exists": (Path(game_dir) / GAME_EXE_NAME).is_file(),
            "ffmpeg": str(ff) if ff else None,
            "names": str(names) if names else None,
            "names_exists": names is not None,
            "state_dir": str(default_state_dir()), "cache_dir": str(default_cache_dir()),
        },
    }


# --------------------------------------------------------------------------- CLI
def _load_pins_file(path_str: str | None) -> dict[str, dict[str, int]] | None:
    if not path_str:
        return None
    data = json.loads(Path(path_str).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise BuildFailure(f"--pins file must contain a JSON object: {path_str}", exit_code=2)
    via_report = ea.pins_from_report(data)
    if via_report:
        return via_report
    out: dict[str, dict[str, int]] = {}
    for k, v in data.items():
        if isinstance(v, dict) and all(isinstance(x, str) and isinstance(y, int) and not isinstance(y, bool)
                                       for x, y in v.items()):
            out[k] = dict(v)
    if out:
        return out
    raise BuildFailure(f"--pins file does not contain a valid pins mapping or previous report: {path_str}", exit_code=2)


def _guard_report_path(json_path: str | None, forbidden: list[Path]) -> None:
    if not json_path:
        return
    jp = Path(json_path).resolve()
    for f in forbidden:
        rf = Path(f).resolve()
        if jp == rf or rf in jp.parents:
            raise BuildFailure(f"--json report path {jp} must not be written inside staging/base/game folder {rf}",
                               exit_code=2)


def _write_json_file(path_str: str | None, payload: dict[str, Any]) -> None:
    if not path_str:
        return
    p = Path(path_str)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + "." + uuid.uuid4().hex[:8] + ".tmp")
    tmp.write_text(json.dumps(json_safe(payload), indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def _emit(payload: dict[str, Any], json_path: str | None = None) -> None:
    clean = json_safe(payload)
    txt = json.dumps(clean, ensure_ascii=False, allow_nan=False)
    _write_json_file(json_path, payload)
    print(txt, flush=True)


def make_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="SIX Radio Editor stage-2 builder: plan / build / verify / install / rollback "
                    "(stdout = ONLY final JSON; progress on stderr).")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("targets", help="read-only target profile and environment status")
    sp.add_argument("--profile", choices=TARGET_PROFILE_NAMES, default="vodka")
    sp.add_argument("--custom-mods-dir", default=None)
    sp.add_argument("--layer", default=None)
    sp.add_argument("--state-dir", default=None)
    sp.add_argument("--json", default=None)

    sp = sub.add_parser("plan", help="validate + collision plan for N stations or one project bundle")
    sp.add_argument("sources", nargs="*", help="station source ZIPs/folders")
    sp.add_argument("--project", default=None, help="multi-station project bundle ZIP/folder")
    sp.add_argument("--staging", default=str(DEFAULT_BASE_STAGING))
    sp.add_argument("--pins", default=None)
    sp.add_argument("--keep-original-loudness", action="store_true")
    sp.add_argument("--deep", action="store_true")
    sp.add_argument("--json", default=None)

    sp = sub.add_parser("build", help="build and verify a Konchelga staging layer into a NEW folder")
    sp.add_argument("sources", nargs="*", help="station source ZIPs/folders")
    sp.add_argument("--project", default=None, help="multi-station project bundle ZIP/folder")
    sp.add_argument("--out", required=True, help="output staging directory (must not exist)")
    sp.add_argument("--staging", default=str(DEFAULT_BASE_STAGING))
    sp.add_argument("--cache-dir", default=None)
    sp.add_argument("--imported-awc-dir", default=None)
    sp.add_argument("--pins", default=None)
    sp.add_argument("--keep-original-loudness", action="store_true")
    sp.add_argument("--version", default=None)
    sp.add_argument("--work-parent", default=None)
    sp.add_argument("--no-mod-check", action="store_true", help="skip external vicerpf mod check (testing only)")
    sp.add_argument("--json", default=None)

    sp = sub.add_parser("verify", help="read-only installed archive read-back vs expected staging/package")
    sp.add_argument("--expected", required=True, help="expected staging or backed-up package folder")
    sp.add_argument("--profile", choices=TARGET_PROFILE_NAMES, default=None)
    sp.add_argument("--mods-dir", default=None, help="explicit mods dir (read-only verify only)")
    sp.add_argument("--custom-mods-dir", default=None)
    sp.add_argument("--layer", default=None)
    sp.add_argument("--json", default=None)

    sp = sub.add_parser("install", help="install a staging layer into target profile and verify")
    sp.add_argument("--staging", required=True)
    sp.add_argument("--profile", choices=TARGET_PROFILE_NAMES, default="vodka")
    sp.add_argument("--custom-mods-dir", default=None)
    sp.add_argument("--layer", default=None)
    sp.add_argument("--closed", action="store_true", help="confirm the game is closed")
    sp.add_argument("--state-dir", default=None)
    sp.add_argument("--backup-root", default=None)
    sp.add_argument("--work-dir", default=None)
    sp.add_argument("--json", default=None)

    sp = sub.add_parser("rollback", help="rollback last install on target profile and verify")
    sp.add_argument("--profile", choices=TARGET_PROFILE_NAMES, default="vodka")
    sp.add_argument("--custom-mods-dir", default=None)
    sp.add_argument("--layer", default=None)
    sp.add_argument("--closed", action="store_true", help="confirm the game is closed")
    sp.add_argument("--state-dir", default=None)
    sp.add_argument("--work-dir", default=None)
    sp.add_argument("--json", default=None)

    sp = sub.add_parser("import-layer", help="import custom stations from a local layer/package folder (read-only source)")
    sp.add_argument("--layer", required=True, help="local staged layer / vicerpf package folder")
    sp.add_argument("--stock-staging", default=str(DEFAULT_BASE_STAGING))
    sp.add_argument("--store-dir", default=None)
    sp.add_argument("--json", default=None)

    sp = sub.add_parser("list-import-candidates", help="list local layer/package folders available for import (read-only)")
    sp.add_argument("--limit", type=int, default=20)
    sp.add_argument("--stock-staging", default=str(DEFAULT_BASE_STAGING))
    sp.add_argument("--json", default=None)

    sp = sub.add_parser("awc-preview", help="decode an imported store AWC to cached Ogg Opus for in-editor listening")
    sp.add_argument("--awc-ref", required=True)
    sp.add_argument("--store-dir", default=None)
    sp.add_argument("--preview-dir", default=None)
    sp.add_argument("--json", default=None)
    return p


def _mods_from_args(args: argparse.Namespace) -> tuple[str, Path | None, str | None]:
    if args.command == "verify" and args.mods_dir:
        return "custom", Path(args.mods_dir), args.layer
    return args.profile, args.custom_mods_dir, args.layer


def main(argv: list[str] | None = None) -> int:
    args = make_parser().parse_args(argv)
    code = 0
    payload: dict[str, Any]
    try:
        if args.command == "targets":
            payload = targets_status(profile=args.profile, custom_mods_dir=args.custom_mods_dir,
                                     layer=args.layer, state_dir=args.state_dir)
            _guard_report_path(args.json, [Path(payload["target"]["mods_dir"])])
            _emit(payload, args.json)
            return 0

        if args.command in ("plan", "build"):
            sources = [Path(s) for s in (args.sources or [])]
            if args.project:
                sources.append(Path(args.project))
            pins = _load_pins_file(args.pins)
            staging = Path(args.staging)
            if args.command == "plan":
                payload = plan_layer(sources, base_staging=staging, deep=args.deep,
                                     pinned_trackids=pins, keep_original_loudness=args.keep_original_loudness)
                _guard_report_path(args.json, [staging])
                _emit(payload, args.json)
                return 0 if payload["ok"] else 1
            out_dir = Path(args.out)
            _guard_report_path(args.json, [out_dir, staging, DEFAULT_GAME_DIR])
            payload = build_layer(
                sources, out_dir, base_staging=staging,
                cache_dir=Path(args.cache_dir) if args.cache_dir else None,
                imported_awc_dir=Path(args.imported_awc_dir) if args.imported_awc_dir else None,
                pinned_trackids=pins, keep_original_loudness=args.keep_original_loudness,
                version=args.version, work_parent=args.work_parent,
                run_external_check=not args.no_mod_check, progress=stderr_progress,
            )
            _emit(payload, args.json)
            return 0

        if args.command == "import-layer":
            layer_p = Path(args.layer)
            stock_p = Path(args.stock_staging)
            store_p = Path(args.store_dir) if args.store_dir else imported_awc_store_dir()
            _guard_report_path(args.json, [layer_p, stock_p, store_p, DEFAULT_GAME_DIR])
            payload = import_layer_stations(
                layer_p, stock_p, store_dir=store_p, progress=stderr_progress,
            )
            _emit(payload, args.json)
            return 0 if payload.get("ok") else 1

        if args.command == "list-import-candidates":
            stock_p = Path(args.stock_staging)
            _guard_report_path(args.json, [stock_p, DEFAULT_VODKA_MODS, default_editor_home(), DEFAULT_GAME_DIR])
            payload = list_import_candidates(
                vodka_mods=DEFAULT_VODKA_MODS, editor_home=default_editor_home(),
                stock_staging=stock_p, limit=args.limit,
            )
            _emit(payload, args.json)
            return 0 if payload.get("ok") else 1

        if args.command == "awc-preview":
            store_p = Path(args.store_dir) if args.store_dir else imported_awc_store_dir()
            prev_p = Path(args.preview_dir) if args.preview_dir else default_preview_dir()
            _guard_report_path(args.json, [store_p, prev_p, DEFAULT_GAME_DIR])
            payload = preview_imported_awc(args.awc_ref, store_dir=store_p, preview_dir=prev_p)
            _emit(payload, args.json)
            return 0 if payload.get("ok") else 1

        if args.command == "verify":
            prof, cm, lyr = _mods_from_args(args)
            target = resolve_target(prof, custom_mods_dir=cm, layer=lyr)
            payload = verify_installed(Path(args.expected), Path(target["mods_dir"]),
                                       progress=stderr_progress, strict=False)
            _guard_report_path(args.json, [target["mods_dir"], DEFAULT_GAME_DIR, Path(args.expected)])
            _emit(payload, args.json)
            return 0 if payload["ok"] else 1

        if args.command == "install":
            payload = install_layer(
                Path(args.staging), profile=args.profile, custom_mods_dir=args.custom_mods_dir,
                layer=args.layer, closed=args.closed,
                state_dir=Path(args.state_dir) if args.state_dir else None,
                backup_root=Path(args.backup_root) if args.backup_root else None,
                work_dir=Path(args.work_dir) if args.work_dir else None, progress=stderr_progress,
            )
            _guard_report_path(args.json, [payload["target"]["mods_dir"]])
            _emit(payload, args.json)
            return 0

        if args.command == "rollback":
            payload = rollback_target(
                profile=args.profile, custom_mods_dir=args.custom_mods_dir, layer=args.layer,
                closed=args.closed,
                state_dir=Path(args.state_dir) if args.state_dir else None,
                work_dir=Path(args.work_dir) if args.work_dir else None, progress=stderr_progress,
            )
            _guard_report_path(args.json, [payload["target"]["mods_dir"]])
            _emit(payload, args.json)
            return 0

        payload = {"ok": False, "error": f"unknown command {args.command}"}
        code = 2
    except BuildFailure as bf:
        rep = dict(bf.report or {})
        rep.setdefault("ok", False)
        rep["error"] = str(bf)
        payload = rep
        code = bf.exit_code
    except ea.AdapterError as e:
        payload = {"ok": False, "error": str(e)}
        code = 2
    except subprocess.TimeoutExpired as e:
        payload = {"ok": False, "error": f"command timed out: {e}"}
        code = 1
    except Exception as e:  # keep stdout strictly JSON even on unexpected errors
        payload = {"ok": False, "error": f"{type(e).__name__}: {e}"}
        code = 1
    try:
        _emit(payload, getattr(args, "json", None))
    except OSError as e:
        print(json.dumps({"ok": False, "error": f"{payload.get('error')} (also failed writing --json: {e})"}), flush=True)
        return 2
    return code


if __name__ == "__main__":
    sys.exit(main())

