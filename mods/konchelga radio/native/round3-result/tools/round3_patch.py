#!/usr/bin/env python3
"""KONCHELGA FM round-3 station-only correction and verifier.

Standard library only. Reads the temporary round3 corpus explicitly; never writes
into it or into the game folder. The build command stages a complete mod from the
run-D files, changes only RadioStationSettings flags/WheelPosition in our own new
class-16 object, adds CText labels, and proves stock-object preservation.

This tool does not claim in-game registration or playback. See ../REPORT.md.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import sys
from typing import Any

STATION = "radio_konchelga_fm"
STATION_HASH = 0xEC536D31
CATEGORY_HASH = 0x2BE42A81
MUSIC_ENTRY = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"
SOUNDS_ENTRY = "audio.rpf/core.metadata.rpf/eea904bacae41bbe"
BANK_ENTRY = "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6"
PACKLIST_ENTRY = "audio.rpf/core.metadata.rpf/config/packlist_rel.txt"
PACK_ENTRY = "audio.rpf/sfx/core.radiostation.konchelga_fm.rpf"
PSIN_ENTRY = "data.rpf/data/audio/radiostationmetadata.zmt.patch.json"
TEXT_ENTRY = "data.rpf/data/lang/american_final.rpf/global.zldbmt.json"
ICON_ENTRY = "data/ttdb/ui/ttdb_ui.ttpf/radio_konchelga_fm.png"
BASE_MUSIC_SHA256 = "2400fd0e19b1638d4762c53d0869b1c071c1356586077810979b19f81862ae08"
BUILT_MUSIC_SHA256 = "3b4cc8010789a7568b7e872fc108aee783f8c753989a28520257bbddee4e3826"
BASE_SOUNDS_SHA256 = "6ee6638ac7f5b1ad308a6f6971500434b1f03272a02cf14daa3efe2ebd236a7d"
BUILT_SOUNDS_SHA256 = "85f36cfbaf72d1e576cee9d3cf06403bb272f8e44327aa870b0552e12e5bceac"
BANK_PATCHED_SHA256 = "a1dd1faed9eb94cc6e7b04dd0f5f1b0a6b5d8f7718de996e545a6e8de1b9472c"
PACK_SHA256 = "fd043a7a95b3a855467e70b3e1cb1e98b4abf798c58792418edaac2397475c38"
PACKLIST_SHA256 = "7b6fd7915237cb6be31c85c4e21a3f444f6e0ec180ffda64decd7cea3aca98ae"
PSIN_PATCH_SHA256 = "3dc8fe3d3d702aa1dcdffc1a5ec1f2c11f75f7388f9937432fe9ae7af8f809e1"
ICON_SHA256 = "5a15e4cc3443fa1e757799107188b04ed0ad08445f6f3ab3bb0f7c648044228d"

LABELS = {
    "radio_konchelga_fm": "KONCHELGA FM",
    "BUDU TVOIM PESIKOM": "Буду твоим пёсиком",
    "RAYSKIYE TSVETY": "Райские цветы",
    "POSHLAYA MOLLY": "POSHLAYA MOLLY",
}

TRACKS = (
    {
        "id": "budu_tvoim_pesikom",
        "stream": "konchelga_fm_budu_tvoim_pesikom",
        "bank": "budu_tvoim_pesikom",
        "awc": "budu_tvoim_pesikom.awc",
        "title_key": "BUDU TVOIM PESIKOM",
        "artist_key": "POSHLAYA MOLLY",
        "container_hash": 0xCD340973,
        "size": 4_325_504,
    },
    {
        "id": "rayskiye_tsvety",
        "stream": "konchelga_fm_rayskiye_tsvety",
        "bank": "rayskiye_tsvety",
        "awc": "rayskiye_tsvety.awc",
        "title_key": "RAYSKIYE TSVETY",
        "artist_key": "POSHLAYA MOLLY",
        "container_hash": 0x7CA79C8F,
        "size": 2_879_616,
    },
)

EXPECTED_BANK_WORDS = {
    0xCD340973: (0xCD340973, 0x420080, 0x420080, 0x800, 0x2DF83B87, 2),
    0x7CA79C8F: (0x7CA79C8F, 0x2BF080, 0x2BF080, 0x800, 0x2DF83B87, 2),
}

class Round3Error(RuntimeError):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(data)
    os.replace(temp, path)


def atomic_copy(source: Path, destination: Path) -> None:
    if not source.is_file():
        raise Round3Error(f"missing input {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.with_name(destination.name + ".tmp")
    shutil.copyfile(source, temp)
    os.replace(temp, destination)


def write_json(path: Path, value: Any) -> None:
    atomic_write(path, (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))


def load_native_author(round3: Path):
    # Prefer the repository's patched writer; older corpora still ship a copy.
    local = Path(__file__).resolve().parent.parent.parent / "tools/native_author.py"
    path = local if local.is_file() else round3 / "tools/native_author.py"
    if not path.is_file():
        raise Round3Error(f"cannot find {path}")
    spec = importlib.util.spec_from_file_location("round3_native_author", path)
    if spec is None or spec.loader is None:
        raise Round3Error(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise Round3Error(f"cannot import native_author.py: {exc}") from exc
    return module


def pinned(raw: bytes, expected: str, label: str, strict: bool) -> None:
    actual = sha256(raw)
    if actual != expected:
        message = f"{label}: SHA-256 {actual}, expected {expected}"
        if strict:
            raise Round3Error(message)
        print("WARNING: " + message, file=sys.stderr)


def config_for(round3: Path) -> dict[str, Any]:
    return {
        "station": {
            "slug": "konchelga_fm",
            "label": STATION,
            "display_name": "KONCHELGA FM",
            "pack": "core.radiostation.konchelga_fm",
        },
        "category": "radio_track_category_music",
        "tracks": [
            {key: (str(round3 / "audio" / row[key]) if key == "awc" else row[key])
             for key in ("id", "stream", "awc", "bank", "title_key", "artist_key")}
            for row in TRACKS
        ],
    }


def station_view(na, meta, station_hash: int) -> dict[str, Any]:
    index = meta.by_hash.get(station_hash)
    if index is None:
        raise Round3Error(f"station object 0x{station_hash:08X} is absent")
    obj = meta.objects[index]
    if obj.cls != 16 or obj.size < 0x44:
        raise Round3Error(f"0x{station_hash:08X} is not a complete class-16 object")
    flags = na.u32(meta.data, obj.off + 1)
    position = struct.unpack_from("<i", meta.data, obj.off + 0x0C)[0]
    own_hash = na.u32(meta.data, obj.off + 8)
    return {
        "hash": station_hash,
        "object": obj,
        "flags": flags,
        "wheel_position": position,
        "locked": (flags & 0x0C) == 0x04,
        "hidden": (flags & 0x30) == 0x10,
        "visible": (flags & 0x0C) != 0x04 and (flags & 0x30) != 0x10,
        "tracklist_count": na.u32(meta.data, obj.off + 0x3C),
        "own_hash": own_hash,
    }


def public_station(row: dict[str, Any]) -> dict[str, Any]:
    return {key: (f"0x{value:08X}" if key in {"hash", "flags", "own_hash"} else value)
            for key, value in row.items() if key != "object"}


def stock_wheel_maximum(na, base) -> int:
    positions = []
    for obj in base.objects:
        if obj.cls != 16 or obj.size < 0x44 or obj.hash == STATION_HASH:
            continue
        try:
            row = station_view(na, base, obj.hash)
        except Round3Error:
            continue
        if row["visible"] and 0 < row["wheel_position"] < 100_000:
            positions.append(row["wheel_position"])
    if not positions:
        raise Round3Error("no positive visible stock WheelPosition found; refusing to invent one")
    return max(positions)


def patch_music(na, base_raw: bytes, built_raw: bytes, step: int, strict: bool) -> tuple[bytes, dict[str, Any]]:
    if not 1 <= step <= 100_000:
        raise Round3Error("wheel step must be in 1..100000")
    pinned(base_raw, BASE_MUSIC_SHA256, "original music_common", strict)
    pinned(built_raw, BUILT_MUSIC_SHA256, "run-D music_common", strict)
    base = na.Meta(base_raw, "original music")
    built = na.Meta(built_raw, "run-D music")
    if base.schema != 86 or built.schema != 86:
        raise Round3Error("music resources must use schema 86")
    if STATION_HASH in base.by_hash:
        raise Round3Error("stock base already contains our station; use the clean original")
    na.prove_original_objects_unchanged(base, built_raw)
    station = station_view(na, built, STATION_HASH)
    maximum = stock_wheel_maximum(na, base)
    position = maximum + step
    if position >= 100_000:
        raise Round3Error("computed WheelPosition exceeds the observed native range")
    occupied = {
        station_view(na, built, obj.hash)["wheel_position"]
        for obj in built.objects if obj.cls == 16 and obj.size >= 0x44 and obj.hash != STATION_HASH
    }
    if position in occupied:
        raise Round3Error(f"WheelPosition {position} is occupied")
    output = bytearray(built_raw)
    obj = station["object"]
    flags = station["flags"] & ~0x3C & 0xFFFFFFFF
    struct.pack_into("<I", output, 8 + obj.off + 1, flags)
    struct.pack_into("<i", output, 8 + obj.off + 0x0C, position)
    changed = [i for i, (before, after) in enumerate(zip(built_raw, output)) if before != after]
    allowed = {8 + obj.off + i for i in range(1, 5)} | {8 + obj.off + i for i in range(0x0C, 0x10)}
    if any(i not in allowed for i in changed):
        raise Round3Error("internal guard: patch escaped our station fields")
    result = bytes(output)
    na.prove_original_objects_unchanged(base, result)
    readback = na.Meta(result, "patched music read-back")
    after = station_view(na, readback, STATION_HASH)
    if not after["visible"] or after["wheel_position"] != position or after["own_hash"] != STATION_HASH:
        raise Round3Error("station patch read-back failed")
    report = {
        "result": "PASS",
        "before": public_station(station),
        "after": public_station(after),
        "stock_visible_maximum": maximum,
        "wheel_step": step,
        "changed_file_offsets": changed,
        "stock_objects_preserved": True,
        "music_sha256": sha256(result),
        "music_bytes": len(result),
        "in_game_status": "NOT TESTED",
    }
    return result, report


def bank_records(na, meta) -> list[tuple[int, int, int, int, int, int]]:
    index = meta.by_hash.get(0xDB84788C)
    if index is None:
        raise Round3Error("BankSizes object 0xDB84788C is absent")
    obj = meta.objects[index]
    count = na.u32(meta.data, obj.off + 8)
    if 12 + count * 24 > obj.size:
        raise Round3Error("BankSizes count exceeds object")
    return [tuple(na.u32(meta.data, obj.off + 12 + i * 24 + word * 4) for word in range(6))
            for i in range(count)]


def audit_banks(na, base_raw: bytes, patched_raw: bytes, round3: Path, strict: bool) -> dict[str, Any]:
    pinned(patched_raw, BANK_PATCHED_SHA256, "run-D BankSizes", strict)
    before = bank_records(na, na.Meta(base_raw, "original BankSizes"))
    after = bank_records(na, na.Meta(patched_raw, "patched BankSizes"))
    errors = []
    if len(after) != len(before) + 2:
        errors.append(f"record delta {len(after) - len(before)} != 2")
    if after[:len(before)] != before:
        errors.append("one or more stock BankSizes records changed")
    for container, expected in EXPECTED_BANK_WORDS.items():
        matches = [row for row in after if row[0] == container]
        if matches != [expected]:
            errors.append(f"0x{container:08X}: found {matches}, expected {[expected]}")
    for row in TRACKS:
        awc = round3 / "audio" / row["awc"]
        raw = awc.read_bytes()
        if len(raw) != row["size"]:
            errors.append(f"{awc.name}: actual size {len(raw)} != {row['size']}")
        if raw[:4] != b"ADAT":
            errors.append(f"{awc.name}: ADAT magic missing")
            continue
        flags, header_end = struct.unpack_from("<II", raw, 4)[0], struct.unpack_from("<I", raw, 12)[0]
        loaded = struct.unpack_from("<I", raw, 16)[0] if flags & 0x00400000 else len(raw)
        header = (header_end + 0x7FF) & ~0x7FF
        record = EXPECTED_BANK_WORDS[row["container_hash"]]
        if loaded != record[2] or header != record[3]:
            errors.append(f"{awc.name}: loaded/header {loaded}/{header} != {record[2]}/{record[3]}")
    return {
        "result": "PASS" if not errors else "FAIL",
        "original_records": len(before),
        "patched_records": len(after),
        "stock_records_preserved": after[:len(before)] == before,
        "new_records": {f"0x{key:08X}": [f"0x{word:08X}" for word in value]
                         for key, value in EXPECTED_BANK_WORDS.items()},
        "group_meaning": "joaat(radio.stream)=0x2DF83B87; streamed-radio template, not resident-bank tail 4",
        "errors": errors,
        "allocator_acceptance": "NOT TESTED IN GAME",
    }


def audit_packlist(original: bytes, patched: bytes) -> dict[str, Any]:
    before = original.decode("utf-8").splitlines()
    after = patched.decode("utf-8").splitlines()
    addition = "Core.RadioStation.konchelga_fm"
    filtered = [line for line in after if line != addition]
    errors = []
    if filtered != before:
        errors.append("stock packlist lines or ordering changed")
    if after.count(addition) != 1:
        errors.append("new packlist line must occur exactly once")
    if b"\r\n" not in patched:
        errors.append("patched packlist no longer uses CRLF")
    return {
        "result": "PASS" if not errors else "FAIL",
        "original_lines": len(before), "patched_lines": len(after),
        "line": addition, "errors": errors,
        "role": "pack mounting only; not wheel registration",
    }


def label_document(na) -> dict[str, str]:
    result = {f"0x{na.joaat(key):08X}": value for key, value in LABELS.items()}
    if result.get(f"0x{STATION_HASH:08X}") != "KONCHELGA FM":
        raise Round3Error("station label hash self-check failed")
    return result


def load_paths(round3: Path) -> dict[str, Path]:
    return {
        "base_music": round3 / "game-assets/audio.rpf/core.metadata.rpf/721304c4e3b39fd6.bin",
        "built_music": round3 / "mod" / MUSIC_ENTRY,
        "base_sounds": round3 / "game-assets/audio.rpf/core.metadata.rpf/eea904bacae41bbe.bin",
        "built_sounds": round3 / "mod" / SOUNDS_ENTRY,
        "base_banks": round3 / "game-assets/audio.rpf/core.metadata.rpf/85428c98e5b4a8a6.bin",
        "built_banks": round3 / "mod" / BANK_ENTRY,
        "base_packlist": round3 / "game-assets/audio.rpf/core.metadata.rpf/config_packlist_rel.txt.bin",
        "built_packlist": round3 / "mod" / PACKLIST_ENTRY,
    }


def require_paths(paths: dict[str, Path]) -> None:
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        raise Round3Error("missing required inputs:\n" + "\n".join(missing))


def command_build(args: argparse.Namespace) -> int:
    round3 = args.round3.resolve()
    out = args.out.resolve()
    if out == round3 or round3 in out.parents:
        raise Round3Error("output must not be inside the read-only round3 corpus")
    if any((candidate / "game_scarlett_master.exe").is_file() for candidate in (out, *out.parents)):
        raise Round3Error("refusing to write staging files into the game folder")
    if out.exists() and any(out.iterdir()) and not args.force:
        raise Round3Error("output directory is not empty; use --force to replace generated files")
    na = load_native_author(round3)
    paths = load_paths(round3)
    require_paths(paths)
    raw = {key: path.read_bytes() for key, path in paths.items()}
    pinned(raw["base_sounds"], BASE_SOUNDS_SHA256, "original sounds_common", args.strict)
    pinned(raw["built_sounds"], BUILT_SOUNDS_SHA256, "run-D sounds_common", args.strict)
    music, music_report = patch_music(na, raw["base_music"], raw["built_music"], args.wheel_step, args.strict)
    sounds = na.Meta(raw["built_sounds"], "run-D sounds")
    tracks = na.collect_tracks(config_for(round3), round3)
    na.verify_graph(na.Meta(music, "final music"), sounds, config_for(round3), tracks)
    na.prove_original_objects_unchanged(na.Meta(raw["base_sounds"], "original sounds"), raw["built_sounds"])
    bank_report = audit_banks(na, raw["base_banks"], raw["built_banks"], round3, args.strict)
    pack_report = audit_packlist(raw["base_packlist"], raw["built_packlist"])
    if bank_report["result"] != "PASS" or pack_report["result"] != "PASS":
        raise Round3Error("BankSizes/packlist audit failed; no mod staged")
    # Pin every carried-forward asset, not only the graph. In particular this is
    # the reviewed nested pack with the stock template entries deleted and only
    # our two owner AWCs present.
    for relative, expected in (
        (PACK_ENTRY, PACK_SHA256),
        (PACKLIST_ENTRY, PACKLIST_SHA256),
        (PSIN_ENTRY, PSIN_PATCH_SHA256),
        (ICON_ENTRY, ICON_SHA256),
    ):
        pinned((round3 / "mod" / relative).read_bytes(), expected, relative, args.strict)

    atomic_write(out / MUSIC_ENTRY, music)
    for relative, source in (
        (SOUNDS_ENTRY, round3 / "mod" / SOUNDS_ENTRY),
        (BANK_ENTRY, round3 / "mod" / BANK_ENTRY),
        (PACKLIST_ENTRY, round3 / "mod" / PACKLIST_ENTRY),
        (PACK_ENTRY, round3 / "mod" / PACK_ENTRY),
        (PSIN_ENTRY, round3 / "mod" / PSIN_ENTRY),
        (ICON_ENTRY, round3 / "mod" / ICON_ENTRY),
    ):
        atomic_copy(source, out / relative)
    labels = label_document(na)
    write_json(out / TEXT_ENTRY, labels)
    files = [MUSIC_ENTRY, BANK_ENTRY, PACKLIST_ENTRY, SOUNDS_ENTRY, PACK_ENTRY,
             PSIN_ENTRY, TEXT_ENTRY, ICON_ENTRY]
    manifest = {
        "author": "", "build": "1.0.2.1",
        "description": "Round-3 station-position correction; native data only; in-game test required",
        "files": files, "name": "Konchelga FM native demo", "version": "0.4.0",
    }
    write_json(out / "vicerpf-mod.json", manifest)
    report = {
        "schema": "konchelga-round3-result/1",
        "offline_result": "PASS",
        "in_game_result": "NOT TESTED",
        "station": music_report,
        "graph": {
            "result": "PASS", "tracks": len(tracks),
            "walk": "station -> tracklist -> tracks -> StreamingSound -> SimpleSound; full wave hash and low29 id",
            "sounds_stock_objects_preserved": True,
        },
        "bank_sizes": bank_report,
        "packlist": pack_report,
        "carried_asset_hashes": {
            PACK_ENTRY: PACK_SHA256,
            PACKLIST_ENTRY: PACKLIST_SHA256,
            PSIN_ENTRY: PSIN_PATCH_SHA256,
            ICON_ENTRY: ICON_SHA256,
        },
        "labels": labels,
        "ui_psin": {
            "result": "UNCHANGED FROM RUN D",
            "station": "0xEC536D31", "label": "0xEC536D31",
            "icon_name64": "0x0F1BD6BE66F3A428", "icon_psin_le": "28a4f366bed61b0f",
        },
        "constraints": {
            "stock_station_or_track_changes": 0,
            "external_audio_or_dsp": False,
            "owner_awcs_only": [row["awc"] for row in TRACKS],
            "radioschedule_changes": 0,
        },
        "next_gate": "Run E with Custom Radio disabled and both loader and DirectStorage read logs",
    }
    write_json(out / "round3-verification.json", report)
    print(json.dumps({"offline_result": "PASS", "out": str(out),
                      "wheel_position": music_report["after"]["wheel_position"],
                      "music_sha256": music_report["music_sha256"],
                      "in_game_result": "NOT TESTED"}, indent=2))
    return 0


def command_labels(args: argparse.Namespace) -> int:
    class HashOnly:
        @staticmethod
        def joaat(text: str) -> int:
            h = 0
            for byte in text.encode("utf-8"):
                if 65 <= byte <= 90:
                    byte += 32
                h = (h + byte) & 0xFFFFFFFF
                h = (h + ((h << 10) & 0xFFFFFFFF)) & 0xFFFFFFFF
                h ^= h >> 6
            h = (h + ((h << 3) & 0xFFFFFFFF)) & 0xFFFFFFFF
            h ^= h >> 11
            h = (h + ((h << 15) & 0xFFFFFFFF)) & 0xFFFFFFFF
            return h & 0xFFFFFFFF
    document = label_document(HashOnly)
    text = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.out:
        atomic_write(args.out, text.encode("utf-8"))
    else:
        print(text, end="")
    return 0


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = root.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="stage and verify the corrected v0.4.0 mod")
    build.add_argument("--round3", type=Path, required=True, help="temporary round3 directory")
    build.add_argument("--out", type=Path, required=True, help="empty staging directory outside round3/game")
    build.add_argument("--wheel-step", type=int, default=1000)
    build.add_argument("--strict", action=argparse.BooleanOptionalAction, default=True)
    build.add_argument("--force", action="store_true")
    build.set_defaults(func=command_build)
    labels = sub.add_parser("labels", help="emit the four CText additions without game assets")
    labels.add_argument("--out", type=Path)
    labels.set_defaults(func=command_labels)
    return root


def main() -> int:
    try:
        args = parser().parse_args()
        return int(args.func(args))
    except (Round3Error, OSError, ValueError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
