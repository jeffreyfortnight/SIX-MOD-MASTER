#!/usr/bin/env python3
"""Build and verify the clean stock `base-layer` for SIX Radio Editor (stage 3, step 1).

The editor builds every project FROM SCRATCH on top of this base layer, so the base must be
pure game stock — never v0.47.0 (which contains PM + MOBLAND):

  - music_common (`721304c4e3b39fd6`), sounds_common (`eea904bacae41bbe`),
    BankSizes (`85428c98e5b4a8a6`) — exact byte copies `cat`-ed read-only from the game
    (SHA-256 pinned below);
  - radiostationmetadata.zmt — 24 stock items, exact stock bytes (SHA-256 pinned; NOT the
    26-item file in `mods/konchelga_radio/assets/data/`, which is v0.47.0's);
  - 13 locales `data.rpf/data/lang/{loc}_final.rpf/{global,trackid}.zldbmt.json` converted by
    official `vicerpf convert` (canonical `0xXXXXXXXX` keys, sorted) — NO binary `.zldbmt`;
  - `vicerpf-mod.json` keeping package identity `name="Konchelga FM native demo"`,
    `author="SIX MOD MASTER"`, `build="1.0.2.1"`, semver `version="1.0.2"` so installing an
    editor build REPLACES the owner's existing "Konchelga FM native demo" package in VODKA
    instead of installing a second one alongside it. Exactly 30 payload files, zero `.awc`/`.png`.

Stock station icons (for the editor's read-only stock reference list ONLY) are converted from
`data/ttdb/ui/ttdb_ui.ttpf/<name64hex>` into `--icons-dir` (default `work/stock-icons/`, gitignored)
and `<runtime>/assets/stock-icons/` when packaged. They are NEVER placed inside the layer and never
committed under `mods/`. `editor_library.json` lists the 24 stock stations sorted by `wheel_pos`
with `wheel_total=24`, `wheel_proven_total=27`, `tracks=[]`.

Standalone tool: NOT imported by `editor_build.py` (keeps `EXPECTED_EDITOR_CLOSURE` unchanged).
Game folder and VODKA are strictly READ-ONLY.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
REPO = MOD.parents[1]
sys.path.insert(0, str(HERE))

import native_author as na  # noqa: E402
import editor_adapter as ea  # noqa: E402
import build_v0430 as b43  # noqa: E402
import build_v0460 as b46  # noqa: E402
import editor_build as eb  # noqa: E402

from PIL import Image  # noqa: E402

SCHEMA_LIBRARY = "six.radio.library/1"
STOCK_LAYER_VERSION = "1.0.2"
STOCK_PACKAGE_NAME = "Konchelga FM native demo"
STOCK_PACKAGE_AUTHOR = "SIX MOD MASTER"
STOCK_PACKAGE_BUILD = "1.0.2.1"

ENTRY_MUSIC = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
ENTRY_SOUNDS = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
ENTRY_BANK = "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"
ENTRY_ZMT = "data.rpf/data/audio/radiostationmetadata.zmt"
ICON_TTPF_REL = "data/ttdb/ui/ttdb_ui.ttpf"

# Pinned clean-stock SHA-256 and byte sizes (game build 1.0.2.1, verified by read-only cat).
STOCK_BINARIES: dict[str, tuple[str, int]] = {
    eb.MUSIC: ("2400fd0e19b1638d4762c53d0869b1c071c1356586077810979b19f81862ae08", 11_030_779),
    eb.SOUNDS: ("6ee6638ac7f5b1ad308a6f6971500434b1f03272a02cf14daa3efe2ebd236a7d", 15_574_463),
    eb.BANK_SIZES: ("bacbfd62d30ee136e0ce3d3bffeb14cc68379eaeb399da38c3716ab8c510c5e4", 399_540),
    eb.ZMT_REL: ("4205b874150f29114528cbf0b99a32a60d12886d340daec2967e5e3b8d55fb8b", 1808),
}
ENTRY_BY_REL = {
    eb.MUSIC: ENTRY_MUSIC,
    eb.SOUNDS: ENTRY_SOUNDS,
    eb.BANK_SIZES: ENTRY_BANK,
    eb.ZMT_REL: ENTRY_ZMT,
}
CACHE_NAMES = {
    eb.MUSIC: "music_common.dat86.rel",
    eb.SOUNDS: "sounds_common.dat166.rel",
    eb.BANK_SIZES: "banksizes.dat26.rel",
    eb.ZMT_REL: "radiostationmetadata.stock.zmt",
}

STOCK_TRACKID_KEY_COUNT = 1703
FORBIDDEN_CUSTOM_HASHES = (
    0xEC536D31,  # PM station class-16
    0x0F1BFFD1,  # PM TL class-17
    0x657C50D8,  # MOBLAND station class-16
    0x45E3F4FD,  # MOBLAND TL class-17
    b43.OUR_C31_HASH,
    b43.OUR_C30_HASH,
)
_HEX8_RE = re.compile(r"^0x[0-9A-F]{8}$")


def default_vicerpf() -> Path:
    env = os.environ.get("SIX_VICERPF")
    if env and env.strip():
        return Path(env.strip()).resolve()
    bundled = REPO / "ui" / "six-radio-editor" / "build-resources" / "runtime" / "vicerpf" / "vicerpf.exe"
    if bundled.is_file():
        return bundled.resolve()
    dev = REPO / "work" / "vicerpf-src" / "target" / "release" / "vicerpf.exe"
    if dev.is_file():
        return dev.resolve()
    return Path(eb.DEFAULT_VICERPF).resolve()


def _write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + "." + uuid.uuid4().hex[:8] + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _write_json_atomic(path: Path, payload: Any) -> None:
    txt = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False, allow_nan=False) + "\n"
    _write_atomic(path, txt.encode("utf-8"))


def _check_paths_safe(out: Path, game_dir: Path, extra_forbidden: list[Path]) -> None:
    if out.name.lower() == "base-layer-v0.47.0":
        raise eb.BuildFailure(f"refusing to write over v0.47.0 staging: {out}", exit_code=2)
    protected = [("game folder", game_dir), ("VODKA mods", eb.DEFAULT_VODKA_MODS),
                 ("v0.47.0 staging", REPO / "work" / "base-layer-v0.47.0")] + [
                    (f"protected {i}", p) for i, p in enumerate(extra_forbidden)
                 ]
    for label, other in protected:
        other = Path(other).resolve()
        if eb._paths_overlap(out, other):
            raise eb.BuildFailure(f"output {out} overlaps {label} {other} — refusing", exit_code=2)


def fetch_stock_binary(rel: str, *, vicerpf: Path, game_dir: Path, cache_dir: Path | None,
                       progress: eb.ProgressFn = eb._noop_progress) -> bytes:
    want_sha, want_size = STOCK_BINARIES[rel]
    cache_file = (Path(cache_dir) / CACHE_NAMES[rel]) if cache_dir is not None else None
    if cache_file is not None and cache_file.is_file():
        try:
            cached = cache_file.read_bytes()
            if len(cached) == want_size and eb.sha256_bytes(cached) == want_sha:
                progress(f"stock cache hit: {rel} ({want_size} B, sha256 verified)")
                return cached
        except OSError:
            pass

    exe = game_dir / eb.GAME_EXE_NAME
    if not exe.is_file():
        raise eb.BuildFailure(f"game executable missing: {exe}", exit_code=2)
    if not vicerpf.is_file():
        raise eb.BuildFailure(f"vicerpf binary missing: {vicerpf}", exit_code=2)
    progress(f"vicerpf cat (victory layer, read-only): {rel}")
    r = subprocess.run(
        [str(vicerpf), "cat", ENTRY_BY_REL[rel], "--exe", str(exe), "--layer", "victory"],
        cwd=str(game_dir), capture_output=True, timeout=600,
    )
    if r.returncode != 0 or not r.stdout:
        raise eb.BuildFailure(f"vicerpf cat {ENTRY_BY_REL[rel]} failed rc={r.returncode}: "
                              f"{r.stderr[:400]!r}")
    raw = r.stdout
    got_sha = eb.sha256_bytes(raw)
    if len(raw) != want_size or got_sha != want_sha:
        raise eb.BuildFailure(f"stock {rel} from game does NOT match pinned stock: got size={len(raw)} "
                              f"sha256={got_sha}, expected size={want_size} sha256={want_sha} "
                              "(refusing non-stock game build/layer)")
    if cache_file is not None:
        _write_atomic(cache_file, raw)
    return raw


def _vicerpf_convert(vicerpf: Path, game_dir: Path, virtual_or_abs: str, out_dir: Path,
                     *, extra_env: dict[str, str]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update(extra_env)
    r = subprocess.run(
        [str(vicerpf), "convert", "--exe", str(game_dir / eb.GAME_EXE_NAME),
         virtual_or_abs, "-o", str(out_dir)],
        cwd=str(game_dir), env=env, capture_output=True, text=True, timeout=300,
    )
    if r.returncode != 0:
        raise eb.BuildFailure(f"vicerpf convert {virtual_or_abs} failed rc={r.returncode}: "
                              f"{(r.stderr or '')[-400:]} {(r.stdout or '')[-300:]}")


def _clean_label_text(s: Any, max_chars: int) -> str:
    if not isinstance(s, str):
        return ""
    t = "".join(ch for ch in s if ch >= " " and ch != "\x7f").strip()
    return t[:max_chars]


def _canon_no_collisions(raw: dict[str, Any], what: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for k, v in raw.items():
        ck = ea.canon_label_key(k)
        if ck in out and out[ck] != str(v):
            raise eb.BuildFailure(f"{what}: canonical key collision at {ck}")
        out[ck] = str(v)
    if len(out) != len(raw):
        raise eb.BuildFailure(f"{what}: canonical key count {len(out)} != raw {len(raw)}")
    return dict(sorted(out.items()))


def build_stock_staging(*, game_dir: Path, vicerpf: Path, cache_dir: Path | None,
                        tmp_parent: Path, icons_dir: Path | None,
                        progress: eb.ProgressFn = eb._noop_progress) -> tuple[Path, list[dict[str, Any]], dict[str, Any]]:
    """Materialize and verify a clean stock staging folder under `tmp_parent` (caller publishes)."""
    names = eb.find_vicerpf_names()
    if names is None:
        raise eb.BuildFailure("vicerpf names list not found (run `vicerpf names build <game>` or set "
                              "SIX_VICERPF_NAMES) — required for ZMT verification", exit_code=2)
    os.environ["VICERPF_NAMES"] = str(names)
    env_extra = {"VICERPF_NAMES": str(names)}
    game_dir = Path(game_dir).resolve()

    binaries = {rel: fetch_stock_binary(rel, vicerpf=vicerpf, game_dir=game_dir,
                                        cache_dir=cache_dir, progress=progress)
                for rel in STOCK_BINARIES}

    work = Path(tempfile.mkdtemp(prefix="stock_fetch_", dir=str(tmp_parent)))
    try:
        # 1. ZMT XML (read-only archive-virtual path)
        zmt_xml_dir = work / "zmt_xml"
        _vicerpf_convert(vicerpf, game_dir, ENTRY_ZMT, zmt_xml_dir, extra_env=env_extra)
        zmt_xmls = list(zmt_xml_dir.rglob("radiostationmetadata.zmt.xml"))
        if len(zmt_xmls) != 1:
            raise eb.BuildFailure(f"expected 1 stock ZMT XML, got {len(zmt_xmls)}")
        root = ET.parse(zmt_xmls[0]).getroot()
        arr = root.find(".//_0x161DDBB0")
        if arr is None:
            raise eb.BuildFailure("stock ZMT XML has no _0x161DDBB0 array")
        items = arr.findall("Item")
        if len(items) != ea.STOCK_WHEEL_COUNT or arr.attrib.get("n") != str(ea.STOCK_WHEEL_COUNT):
            raise eb.BuildFailure(f"stock ZMT items {len(items)} != {ea.STOCK_WHEEL_COUNT}")

        zmt_entries: list[tuple[int, int, str]] = []  # (h32, n64, key_hex)
        seen_h32: set[int] = set()
        seen_key: set[str] = set()
        for it in items:
            h32_txt = (it.findtext("_0x20B11317") or "").strip()
            c458 = (it.findtext("_0xC458D70E") or "").strip().lower()
            if not h32_txt or len(c458) != 16:
                raise eb.BuildFailure("stock ZMT item missing hash fields")
            h32 = int(h32_txt, 16)
            n64 = int.from_bytes(bytes.fromhex(c458), "little")
            key_hex = f"{n64:016x}"
            if h32 in seen_h32 or key_hex in seen_key:
                raise eb.BuildFailure(f"duplicate station hash/icon key in stock ZMT: 0x{h32:08X}")
            seen_h32.add(h32)
            seen_key.add(key_hex)
            zmt_entries.append((h32, n64, key_hex))

        # 2. Stock icons from game ttdb_ui.ttpf (converted into icons_dir, NEVER into the layer)
        icon_keys: dict[int, str] = {}
        if icons_dir is not None:
            icons_dir = Path(icons_dir).resolve()
            icons_dir.mkdir(parents=True, exist_ok=True)
        for idx, (h32, _n64, key_hex) in enumerate(zmt_entries):
            icon_keys[h32] = key_hex
            if icons_dir is None:
                continue
            ic_out = work / f"icon_{idx:02d}"
            virtual_icon = f"{(game_dir / ICON_TTPF_REL / key_hex).as_posix()}"
            _vicerpf_convert(vicerpf, game_dir, virtual_icon, ic_out, extra_env=env_extra)
            pngs = [p for p in ic_out.rglob("*.png") if p.is_file()]
            if len(pngs) != 1:
                raise eb.BuildFailure(f"expected 1 stock icon PNG for {key_hex}, got {len(pngs)}")
            data = pngs[0].read_bytes()
            if not (12 < len(data) <= 4 * 1024 * 1024) or not data.startswith(b"\x89PNG\r\n\x1a\n"):
                raise eb.BuildFailure(f"stock icon {key_hex} is not a valid PNG ({len(data)} B)")
            try:
                with Image.open(pngs[0]) as im:
                    im.verify()
            except Exception as e:
                raise eb.BuildFailure(f"stock icon {key_hex} failed PIL verify: {e}") from e
            _write_atomic(icons_dir / f"{key_hex}.png", data)
        progress(f"stock icons converted and verified: {0 if icons_dir is None else len(zmt_entries)}")

        # 3. Labels for all 13 locales (archive-virtual -> vicerpf convert -> canonical sorted JSON)
        g_maps: dict[str, dict[str, str]] = {}
        t_counts: dict[str, int] = {}
        stage_root = Path(tmp_parent) / f"stock_stage_{uuid.uuid4().hex[:10]}"
        if stage_root.exists():
            shutil.rmtree(stage_root)
        for rel, raw in binaries.items():
            dst = stage_root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(raw)

        for loc in ea.LOCALES:
            for kind in ("global", "trackid"):
                ldir = work / f"lbl_{loc}_{kind}"
                vpath = f"data.rpf/data/lang/{loc}_final.rpf/{kind}.zldbmt"
                _vicerpf_convert(vicerpf, game_dir, vpath, ldir, extra_env=env_extra)
                js = list(ldir.rglob(f"{kind}.zldbmt.json"))
                if len(js) != 1:
                    raise eb.BuildFailure(f"expected 1 {vpath} JSON, got {len(js)}")
                raw_map = json.loads(js[0].read_text(encoding="utf-8-sig"))
                if not isinstance(raw_map, dict) or not raw_map:
                    raise eb.BuildFailure(f"{vpath} JSON is not a non-empty object")
                cmap = _canon_no_collisions(raw_map, vpath)
                if kind == "global":
                    g_maps[loc] = cmap
                else:
                    if len(cmap) != STOCK_TRACKID_KEY_COUNT or b46.STOCK_TRACKID_CHECK_KEY not in cmap:
                        raise eb.BuildFailure(f"{loc} trackid stock key count {len(cmap)} != "
                                              f"{STOCK_TRACKID_KEY_COUNT} or missing check key")
                    t_counts[loc] = len(cmap)
                dst = stage_root / f"data.rpf/data/lang/{loc}_final.rpf/{kind}.zldbmt.json"
                _write_json_atomic(dst, cmap)
        progress("stock 13-locale global/trackid JSON labels converted and verified")

        # 4. Compute 24 stock station records from ZMT h32 + stock class-16 wheel_pos + global names
        m = na.Meta(binaries[eb.MUSIC], "stock-music")
        g_en = g_maps["american"]
        g_ru = g_maps.get("russian", {})
        recs: list[dict[str, Any]] = []
        for h32, _n64, key_hex in zmt_entries:
            if h32 not in m.by_hash:
                raise eb.BuildFailure(f"ZMT station 0x{h32:08X} not an object in stock music_common")
            o = m.objects[m.by_hash[h32]]
            if o.cls != 16 or o.size < 0x10:
                raise eb.BuildFailure(f"ZMT station 0x{h32:08X} is not class-16 (cls={o.cls})")
            wb = m.obj_bytes(o)
            wheel_pos = struct.unpack_from("<I", wb, 0x0C)[0]
            key = ea.hx(h32)
            name_en = _clean_label_text(g_en.get(key), 128) or f"Station {h32:08X}"
            name_ru = _clean_label_text(g_ru.get(key), 128) or name_en
            recs.append({
                "id": f"stock-{h32:08x}",
                "name": name_en,
                "name_ru": name_ru,
                "hash": key,
                "label": key,
                "wheel_pos": wheel_pos,
                "icon": f"assets/stock-icons/{key_hex}.png",
                "tracks": [],
            })
        recs.sort(key=lambda r: r["wheel_pos"])
        wheels = [r["wheel_pos"] for r in recs]
        if len(set(wheels)) != ea.STOCK_WHEEL_COUNT or wheels[-1] >= ea.RADIO_OFF_WHEEL_POS:
            raise eb.BuildFailure(f"stock wheel positions invalid: {wheels}")

        # 5. Manifest (30 payload files, no binary label files, no AWC/PNG)
        disk_files = sorted(
            p.relative_to(stage_root).as_posix() for p in stage_root.rglob("*")
            if p.is_file() and p.relative_to(stage_root).as_posix() != eb.MAN
        )
        expected_files = sorted([
            eb.MUSIC, eb.SOUNDS, eb.BANK_SIZES, eb.ZMT_REL,
            *[f"data.rpf/data/lang/{loc}_final.rpf/{k}.zldbmt.json"
              for loc in ea.LOCALES for k in ("global", "trackid")],
        ])
        if disk_files != expected_files or len(disk_files) != 30:
            raise eb.BuildFailure(f"stock staging file list mismatch: got {len(disk_files)} files")
        manifest = {
            "name": STOCK_PACKAGE_NAME,
            "author": STOCK_PACKAGE_AUTHOR,
            "build": STOCK_PACKAGE_BUILD,
            "version": STOCK_LAYER_VERSION,
            "description": "Clean stock GTA VI radio base extracted read-only from game 1.0.2.1 "
                           "(24 stock stations; no custom stations, icons or AWCs).",
            "files": disk_files,
        }
        _write_json_atomic(stage_root / eb.MAN, manifest)
        info = {
            "zmt_items": len(zmt_entries), "wheel_positions": wheels,
            "trackid_keys_per_locale": t_counts,
            "files": len(disk_files),
        }
        return stage_root, recs, info
    finally:
        shutil.rmtree(work, ignore_errors=True)


def verify_stock_layer(stage: Path, *, icons_dir: Path | None = None,
                       library_path: Path | None = None,
                       vicerpf: Path | None = None, game_dir: Path | None = None,
                       run_mod_check: bool = False,
                       run_zmt_roundtrip: bool = False,
                       tmp_parent: Path | None = None) -> dict[str, Any]:
    """Fail-closed purity and structure verification of a clean stock staging folder."""
    stage = Path(stage).resolve()
    checks: dict[str, Any] = {}
    if not stage.is_dir():
        raise eb.BuildFailure(f"stock layer folder missing: {stage}", exit_code=2)

    on_disk = []
    for p in stage.rglob("*"):
        if p.is_symlink():
            raise eb.BuildFailure(f"symlink inside stock layer: {p}")
        if p.is_file():
            on_disk.append(p.relative_to(stage).as_posix())
    on_disk.sort()
    non_man = [p for p in on_disk if p != eb.MAN]
    expected_files = sorted([
        eb.MUSIC, eb.SOUNDS, eb.BANK_SIZES, eb.ZMT_REL,
        *[f"data.rpf/data/lang/{loc}_final.rpf/{k}.zldbmt.json"
          for loc in ea.LOCALES for k in ("global", "trackid")],
    ])
    if non_man != expected_files:
        raise eb.BuildFailure(f"stock layer file list != exact 30 stock payload files: {non_man}")
    if any(p.lower().endswith((".awc", ".png", ".zldbmt")) for p in on_disk):
        raise eb.BuildFailure("stock layer contains forbidden .awc/.png/binary .zldbmt files")
    checks["files_count"] = len(non_man)

    shas = {}
    for rel, (want_sha, want_sz) in STOCK_BINARIES.items():
        raw = (stage / rel).read_bytes()
        got = eb.sha256_bytes(raw)
        if len(raw) != want_sz or got != want_sha:
            raise eb.BuildFailure(f"stock layer {rel} is not pure stock: size={len(raw)} sha256={got}")
        shas[rel] = got
    checks["stock_binary_sha256"] = shas

    man = json.loads((stage / eb.MAN).read_text(encoding="utf-8-sig"))
    if man.get("name") != STOCK_PACKAGE_NAME or man.get("version") != STOCK_LAYER_VERSION:
        raise eb.BuildFailure(f"stock layer manifest identity/version unexpected: {man.get('name')} {man.get('version')}")
    if man.get("files") != expected_files:
        raise eb.BuildFailure("stock layer manifest `files` != exact 30 payload files")
    checks["manifest"] = {"name": man["name"], "version": man["version"], "files": len(man["files"])}

    m = na.Meta((stage / eb.MUSIC).read_bytes(), "verify-stock-music")
    c14 = m.objects[m.by_hash[ea.CLASS14_HASH]]
    c14_count = m.data[c14.off + 5]
    if c14_count != ea.STOCK_CLASS14_COUNT:
        raise eb.BuildFailure(f"stock class-14 count {c14_count} != {ea.STOCK_CLASS14_COUNT}")
    for h in FORBIDDEN_CUSTOM_HASHES:
        if h in m.by_hash:
            raise eb.BuildFailure(f"forbidden custom object 0x{h:08X} present in stock music_common")
    ext_hashes = {h for h, _ in m.ext}
    for h in (b43.OUR_C31_HASH, b43.OUR_C30_HASH, 0xEC536D31, 0x657C50D8):
        if h in ext_hashes:
            raise eb.BuildFailure(f"forbidden custom ext hash 0x{h:08X} present in stock music_common")
    checks["class14_count"] = c14_count

    reg = ea.StagingRegistry(stage)
    if reg.class14_count != ea.STOCK_CLASS14_COUNT or reg.locales != len(ea.LOCALES):
        raise eb.BuildFailure(f"StagingRegistry mismatch: class14={reg.class14_count}, locales={reg.locales}")
    if reg.max_wheel_below_radio_off != 23000:
        raise eb.BuildFailure(f"stock max wheel position below radio off {reg.max_wheel_below_radio_off} != 23000")
    checks["max_wheel_below_radio_off"] = reg.max_wheel_below_radio_off

    loc_dirs = sorted(p.name for p in (stage / "data.rpf/data/lang").iterdir() if p.is_dir())
    if loc_dirs != sorted(f"{loc}_final.rpf" for loc in ea.LOCALES):
        raise eb.BuildFailure(f"locale folders mismatch: {loc_dirs}")

    lib_stations: list[dict[str, Any]] | None = None
    if library_path is not None:
        lib_path = Path(library_path)
        raw = json.loads(lib_path.read_text(encoding="utf-8-sig"))
        if raw.get("schema") != SCHEMA_LIBRARY:
            raise eb.BuildFailure(f"editor_library.json schema != {SCHEMA_LIBRARY}")
        base = raw.get("base_layer") or {}
        if base.get("wheel_total") != ea.STOCK_WHEEL_COUNT or base.get("wheel_proven_total") != ea.WHEEL_PROVEN_TOTAL:
            raise eb.BuildFailure("editor_library.json wheel_total/wheel_proven_total must be 24/27")
        if base.get("version") != man["version"] or base.get("name") != man["name"]:
            raise eb.BuildFailure("editor_library.json base name/version != stock layer manifest")
        sts = base.get("stations")
        if not isinstance(sts, list) or len(sts) != ea.STOCK_WHEEL_COUNT:
            raise eb.BuildFailure(f"editor_library.json must list {ea.STOCK_WHEEL_COUNT} stock stations")
        ids = [s.get("id") for s in sts]
        hashes = [s.get("hash") for s in sts]
        wheels = [s.get("wheel_pos") for s in sts]
        if len(set(ids)) != 24 or len(set(hashes)) != 24 or len(set(wheels)) != 24:
            raise eb.BuildFailure("editor_library.json stock id/hash/wheel_pos not all unique")
        if wheels != sorted(wheels) or wheels != sorted({s["wheel_pos"] for s in sts}):
            raise eb.BuildFailure("editor_library.json stock stations must be sorted by wheel_pos")
        if wheels[-1] >= ea.RADIO_OFF_WHEEL_POS:
            raise eb.BuildFailure("stock wheel_pos >= 99000")
        bad_hashes = {ea.hx(h) for h in FORBIDDEN_CUSTOM_HASHES}
        if bad_hashes & set(hashes):
            raise eb.BuildFailure("PM/MOBLAND/custom hash found in stock library")
        g_en = json.loads((stage / f"data.rpf/data/lang/american_final.rpf/global.zldbmt.json")
                          .read_text(encoding="utf-8"))
        for s in sts:
            if s.get("tracks") != []:
                raise eb.BuildFailure(f"stock library station {s.get('id')} must have tracks == [] (game reference)")
            if not _HEX8_RE.match(str(s.get("hash", ""))) or s.get("label") != s.get("hash"):
                raise eb.BuildFailure(f"stock station hash/label not canonical hex: {s}")
            if int(s["hash"], 16) not in reg.stations:
                raise eb.BuildFailure(f"stock station {s['hash']} not in stock class-14 registry")
            o = m.objects[m.by_hash[int(s["hash"], 16)]]
            if o.cls != 16 or struct.unpack_from("<I", m.obj_bytes(o), 0x0C)[0] != s["wheel_pos"]:
                raise eb.BuildFailure(f"stock station {s['hash']} class/wheel_pos != metadata")
            if s["hash"] not in g_en:
                raise eb.BuildFailure(f"stock station label key {s['hash']} missing from stock american global")
            if not isinstance(s.get("icon"), str) or not s["icon"].startswith("assets/stock-icons/") \
                    or ".." in s["icon"] or not s["icon"].endswith(".png"):
                raise eb.BuildFailure(f"stock station icon path invalid: {s.get('icon')}")
        lib_stations = sts
        checks["library_stations"] = len(sts)

    if icons_dir is not None:
        icons_dir = Path(icons_dir)
        expected_pngs = sorted(f"{Path(s['icon']).name}" for s in (lib_stations or []))
        if lib_stations:
            for s in lib_stations:
                ip = icons_dir / Path(s["icon"]).name
                if not ip.is_file():
                    raise eb.BuildFailure(f"stock icon PNG missing on disk: {ip}")
                data = ip.read_bytes()
                if len(data) <= 12 or not data.startswith(b"\x89PNG\r\n\x1a\n"):
                    raise eb.BuildFailure(f"stock icon PNG invalid: {ip}")
                with Image.open(ip) as im:
                    im.verify()
            checks["stock_icons_png"] = len(expected_pngs)

    if run_mod_check:
        if vicerpf is None or game_dir is None:
            raise eb.BuildFailure("run_mod_check requires vicerpf and game_dir")
        mc = eb.mod_check(stage, vicerpf=vicerpf, game_dir=game_dir,
                          expected_new_icons=[], expected_files=30, strict=True)
        checks["mod_check"] = {"ok": mc["ok"], "files": mc["files"], "errors": mc["errors"],
                               "warnings_count": len(mc["warnings"])}

    if run_zmt_roundtrip:
        if vicerpf is None or game_dir is None:
            raise eb.BuildFailure("run_zmt_roundtrip requires vicerpf and game_dir")
        names = eb.find_vicerpf_names()
        if names is not None:
            os.environ["VICERPF_NAMES"] = str(names)
        tp = Path(tmp_parent).resolve() if tmp_parent is not None else stage.parent
        _zout, zinfo = eb.build_zmt_from_staged((stage / eb.ZMT_REL).read_bytes(), [],
                                               vicerpf, game_dir, tp)
        checks["zmt_roundtrip"] = {"items": zinfo["items_after"], "byte_identical": True}

    checks["ok"] = True
    return checks


def _make_library(stations: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema": SCHEMA_LIBRARY,
        "base_layer": {
            "name": STOCK_PACKAGE_NAME,
            "version": STOCK_LAYER_VERSION,
            "staging": "work/base-layer-stock",
            "wheel_total": ea.STOCK_WHEEL_COUNT,
            "wheel_proven_total": ea.WHEEL_PROVEN_TOTAL,
            "stations": stations,
        },
    }


def publish_directory(tmp_dir: Path, target: Path) -> None:
    """Atomically swap `tmp_dir` (same volume) into `target`, restoring `target` on failure."""
    target = Path(target).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    backup = target.parent / f".{target.name}.old-{uuid.uuid4().hex[:8]}"
    had_old = target.exists()
    if had_old:
        os.rename(target, backup)
    try:
        os.rename(tmp_dir, target)
    except OSError:
        if had_old and backup.exists() and not target.exists():
            os.rename(backup, target)
        raise
    if backup.exists():
        shutil.rmtree(backup, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build / verify clean stock base layer and editor_library.json")
    ap.add_argument("--out", type=Path, default=REPO / "work" / "base-layer-stock")
    ap.add_argument("--icons-dir", type=Path, default=REPO / "work" / "stock-icons")
    ap.add_argument("--cache-dir", type=Path, default=REPO / "work" / "stock-base")
    ap.add_argument("--game", type=Path, default=eb.DEFAULT_GAME_DIR)
    ap.add_argument("--vicerpf", type=Path, default=None)
    ap.add_argument("--library-out", type=Path, default=MOD / "editor_library.json")
    ap.add_argument("--no-icons", action="store_true", help="skip extracting stock icons")
    ap.add_argument("--no-mod-check", action="store_true")
    ap.add_argument("--verify-only", action="store_true", help="verify existing files, no game reads or writes")
    ap.add_argument("--library-only", action="store_true", help="rebuild only editor_library.json from verified layer")
    ap.add_argument("--json", default=None)
    args = ap.parse_args(argv)

    game_dir = Path(args.game).resolve()
    out = Path(args.out).resolve()
    icons_dir = None if args.no_icons else Path(args.icons_dir).resolve()
    lib_out = Path(args.library_out).resolve() if args.library_out else None
    vicerpf = Path(args.vicerpf).resolve() if args.vicerpf else default_vicerpf()
    progress = eb.stderr_progress

    try:
        if args.verify_only:
            report = verify_stock_layer(
                out, icons_dir=icons_dir, library_path=lib_out,
                vicerpf=vicerpf, game_dir=game_dir,
                run_mod_check=not args.no_mod_check and vicerpf.is_file() and (game_dir / eb.GAME_EXE_NAME).is_file(),
                run_zmt_roundtrip=False,
            )
            payload = {"ok": True, "command": "stock-base-verify", "staging": str(out),
                       "verify": report}
        else:
            _check_paths_safe(out, game_dir, [p for p in (icons_dir, lib_out) if p is not None])
            if lib_out is not None:
                for forbidden in (game_dir, eb.DEFAULT_VODKA_MODS, out, icons_dir):
                    if forbidden is not None and eb._paths_overlap(lib_out, forbidden):
                        raise eb.BuildFailure(f"library path {lib_out} overlaps protected folder {forbidden}",
                                              exit_code=2)

            if args.library_only:
                # Rebuild station records from verified stock layer (labels + metadata), keeping icon names.
                report_pre = verify_stock_layer(out, icons_dir=None, library_path=None)
                man = json.loads((out / eb.MAN).read_text(encoding="utf-8-sig"))
                g_en = json.loads((out / "data.rpf/data/lang/american_final.rpf/global.zldbmt.json")
                                  .read_text(encoding="utf-8"))
                g_ru = json.loads((out / "data.rpf/data/lang/russian_final.rpf/global.zldbmt.json")
                                  .read_text(encoding="utf-8"))
                zmt_xml_dir = out.parent / f".zmt_lib_{uuid.uuid4().hex[:8]}"
                names = eb.find_vicerpf_names()
                os.environ["VICERPF_NAMES"] = str(names or "")
                env_extra = {"VICERPF_NAMES": str(names or "")} if names else {}
                m = na.Meta((out / eb.MUSIC).read_bytes(), "lib-music")
                # Recover h32 list from class-14 ZMT binary via pack-free XML of ZMT staging? Simpler:
                # use existing library icon mapping if present, else map ZMT items via temporary roundtrip.
                existing_icons: dict[str, str] = {}
                if lib_out is not None and lib_out.is_file():
                    try:
                        old = json.loads(lib_out.read_text(encoding="utf-8-sig"))
                        for s in old["base_layer"]["stations"]:
                            existing_icons[s["hash"]] = Path(s["icon"]).name
                    except Exception:
                        pass
                try:
                    _vicerpf_convert(vicerpf, game_dir, ENTRY_ZMT, zmt_xml_dir, extra_env=env_extra)
                    zx = list(zmt_xml_dir.rglob("radiostationmetadata.zmt.xml"))[0]
                    arr = ET.parse(zx).getroot().find(".//_0x161DDBB0")
                    recs = []
                    for it in arr.findall("Item"):
                        h32 = int(it.findtext("_0x20B11317"), 16)
                        c458 = (it.findtext("_0xC458D70E") or "").strip().lower()
                        n64 = int.from_bytes(bytes.fromhex(c458), "little")
                        key = ea.hx(h32)
                        recs.append({
                            "id": f"stock-{h32:08x}", "name": g_en.get(key, key),
                            "name_ru": g_ru.get(key, g_en.get(key, key)), "hash": key, "label": key,
                            "wheel_pos": struct.unpack_from("<I", m.obj_bytes(m.objects[m.by_hash[h32]]), 0x0C)[0],
                            "icon": f"assets/stock-icons/{existing_icons.get(key, f'{n64:016x}.png')}",
                            "tracks": [],
                        })
                    recs.sort(key=lambda r: r["wheel_pos"])
                finally:
                    shutil.rmtree(zmt_xml_dir, ignore_errors=True)
                if lib_out is not None:
                    _write_json_atomic(lib_out, _make_library(recs))
                report = verify_stock_layer(out, icons_dir=icons_dir, library_path=lib_out)
                payload = {"ok": True, "command": "stock-base-library-only", "staging": str(out),
                           "verify": report, "pre_files": report_pre["files_count"]}
            else:
                out.parent.mkdir(parents=True, exist_ok=True)
                tmp_stage, recs, binfo = build_stock_staging(
                    game_dir=game_dir, vicerpf=vicerpf, cache_dir=args.cache_dir.resolve() if args.cache_dir else None,
                    tmp_parent=out.parent, icons_dir=icons_dir, progress=progress,
                )
                try:
                    report = verify_stock_layer(
                        tmp_stage, icons_dir=icons_dir, library_path=None,
                        vicerpf=vicerpf, game_dir=game_dir,
                        run_mod_check=not args.no_mod_check,
                        run_zmt_roundtrip=not args.no_mod_check,
                        tmp_parent=out.parent,
                    )
                    # Write temp manifest version into library check by writing temp library to tmp file
                    tmp_lib = tmp_stage.parent / f".library_{uuid.uuid4().hex[:8]}.json"
                    _write_json_atomic(tmp_lib, _make_library(recs))
                    try:
                        report_lib = verify_stock_layer(tmp_stage, icons_dir=icons_dir, library_path=tmp_lib)
                        report.update(report_lib)
                    finally:
                        tmp_lib.unlink(missing_ok=True)
                except Exception:
                    shutil.rmtree(tmp_stage, ignore_errors=True)
                    raise

                publish_directory(tmp_stage, out)
                if lib_out is not None:
                    _write_json_atomic(lib_out, _make_library(recs))
                report_post = verify_stock_layer(out, icons_dir=icons_dir, library_path=lib_out)
                payload = {
                    "ok": True, "command": "stock-base-build", "staging": str(out),
                    "library": str(lib_out) if lib_out is not None else None,
                    "icons_dir": str(icons_dir) if icons_dir is not None else None,
                    "version": STOCK_LAYER_VERSION, "wheel_total": ea.STOCK_WHEEL_COUNT,
                    "wheel_proven_total": ea.WHEEL_PROVEN_TOTAL,
                    "manifest_files": 30, "build_info": binfo, "verify": report_post,
                    "verify_prepublish": {**report, **report_lib},
                }
        if args.json:
            eb._guard_report_path(args.json, [out, game_dir, eb.DEFAULT_VODKA_MODS])
        eb._emit(payload, args.json)
        return 0
    except eb.BuildFailure as bf:
        eb._emit(dict(bf.report or {}, ok=False, error=str(bf)), args.json)
        return bf.exit_code
    except Exception as e:
        eb._emit({"ok": False, "error": f"{type(e).__name__}: {e}"}, args.json)
        return 1


if __name__ == "__main__":
    sys.exit(main())
