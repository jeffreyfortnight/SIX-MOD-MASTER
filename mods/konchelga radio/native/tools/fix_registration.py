#!/usr/bin/env python3
"""Add the missing root external-reference row for KONCHELGA FM (v0.4.0 -> v0.5.0).

Evidence (run E2 read-only runtime probe, 18.12.2026): the wheel UI item 0xEC536D31
was present (index 24), but no audRadioStation slot had NameHash 0xEC536D31.
Every stock class-16 station in music_common.dat86.rel has a (station_hash, 4) row
in the schema-86 external reference table; the appended station did not. Nothing
inside the audio-config references the station itself, so native_author.py's
ref() calls created rows only for the tracklist, tracks, titles and artist.

This tool inserts exactly one row, (0xEC536D31, 4), at the end of that table.
All object bytes, the object index, the three section tables and the relocation
table stay byte-identical. No game file is written; output is a staging mod.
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

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent
STATION_HASH = 0xEC536D31
V04_MUSIC_SHA256 = "56f9ae915aa0cf1927916993c62c3993acdb42debeaec31e568b822e9bf20017"
MUSIC_ENTRY = "audio.rpf/core.metadata.rpf/721304c4e3b39fd6"

FILES = (
    MUSIC_ENTRY,
    "audio.rpf/core.metadata.rpf/85428c98e5b4a8a6",
    "audio.rpf/core.metadata.rpf/config/packlist_rel.txt",
    "audio.rpf/core.metadata.rpf/eea904bacae41bbe",
    "audio.rpf/sfx/core.radiostation.konchelga_fm.rpf",
    "data.rpf/data/audio/radiostationmetadata.zmt.patch.json",
    "data.rpf/data/lang/american_final.rpf/global.zldbmt.json",
    "data/ttdb/ui/ttdb_ui.ttpf/radio_konchelga_fm.png",
)


class FixError(RuntimeError):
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
        raise FixError(f"missing input {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.with_name(destination.name + ".tmp")
    shutil.copyfile(source, temp)
    os.replace(temp, destination)


def load_native_author():
    path = HERE / "native_author.py"
    spec = importlib.util.spec_from_file_location("fix_registration_author", path)
    if spec is None or spec.loader is None:
        raise FixError(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def registration_view(na, meta) -> dict[str, Any]:
    idx = meta.by_hash.get(STATION_HASH)
    if idx is None:
        raise FixError("station object is absent from the object index")
    obj = meta.objects[idx]
    ext_rows = [i for i, (h, kind) in enumerate(meta.ext) if h == STATION_HASH and kind == 4]
    class16 = [o for o in meta.objects if o.cls == 16]
    registered16 = [o for o in class16 if any(h == o.hash and k == 4 for h, k in meta.ext)]
    return {
        "index_present": True,
        "class": obj.cls,
        "wheel_position": na.u32(meta.data, obj.off + 0x0C),
        "flags": f"0x{na.u32(meta.data, obj.off + 1):08x}",
        "external_rows": ext_rows,
        "registered": bool(ext_rows),
        "class16_objects": len(class16),
        "class16_registered": len(registered16),
    }


def patch_music(na, raw: bytes, sounds_raw: bytes) -> tuple[bytes, dict[str, Any]]:
    before_sha = sha256(raw)
    if before_sha != V04_MUSIC_SHA256:
        raise FixError(f"input music resource is not v0.4.0: sha256 {before_sha}")
    before = na.Meta(raw, "v0.4.0 music")
    if before.schema != na.SCHEMA_MUSIC:
        raise FixError("input is not a schema-86 music resource")
    view = registration_view(na, before)
    if not view["index_present"] or view["class"] != 16:
        raise FixError("station object is not a class-16 station")
    if view["wheel_position"] == 0:
        raise FixError("station has no WheelPosition; apply the v0.4.0 patch first")
    if view["registered"]:
        raise FixError("station already has an external reference row; nothing to fix")
    if view["class16_registered"] != view["class16_objects"] - 1:
        raise FixError(
            f"unexpected stock registration state: {view['class16_registered']}/"
            f"{view['class16_objects'] - 1} stock class-16 objects have external rows"
        )

    out = bytearray()
    out.extend(raw[:before.index_end])
    for section in before.sections:
        out.extend(section)
    out.extend(na.p32(len(before.ext) + 1))
    for h, kind in before.ext:
        out.extend(na.p32(h) + na.p32(kind))
    out.extend(na.p32(STATION_HASH) + na.p32(4))
    out.extend(na.p32(len(before.ext_rel)))
    for file_off in before.ext_rel:
        out.extend(na.p32(file_off))
    result = bytes(out)

    if len(result) != len(raw) + 8:
        raise FixError(f"internal guard: expected +8 bytes, got {len(result) - len(raw)}")
    after = na.Meta(result, "v0.5.0 music read-back")
    if after.schema != before.schema or len(after.objects) != len(before.objects):
        raise FixError("read-back object count/schema regression")
    for old in before.objects:
        if after.obj_bytes(old) != before.obj_bytes(old):
            raise FixError(f"object 0x{old.hash:08x} changed")
    if raw[:before.index_end] != result[:before.index_end]:
        raise FixError("internal guard: header/data/index changed")
    if before.sections != after.sections or before.ext != after.ext[:len(before.ext)]:
        raise FixError("internal guard: section tables or old external rows changed")
    if before.ext_rel != after.ext_rel:
        raise FixError("internal guard: external relocation table changed")
    after_view = registration_view(na, after)
    if not after_view["registered"] or after_view["class16_registered"] != view["class16_objects"]:
        raise FixError("read-back: station is still not discoverable")

    # The graph must remain intact after the tail rebuild.
    cfg = na.read_json(NATIVE / "konchelga.json")
    tracks = na.collect_tracks(cfg, NATIVE)
    na.verify_graph(after, na.Meta(sounds_raw, "v0.4.0 sounds"), cfg, tracks)

    report = {
        "result": "PASS",
        "input_sha256": before_sha,
        "output_sha256": sha256(result),
        "input_bytes": len(raw),
        "output_bytes": len(result),
        "before": view,
        "after": after_view,
        "inserted_external_row": [f"0x{STATION_HASH:08X}", 4],
        "in_game_status": "NOT TESTED",
    }
    return result, report


def command_check(args: argparse.Namespace) -> int:
    na = load_native_author()
    path = args.file.resolve()
    meta = na.Meta(path.read_bytes(), str(path))
    print(json.dumps(registration_view(na, meta), indent=2, sort_keys=True))
    return 0


def command_build(args: argparse.Namespace) -> int:
    na = load_native_author()
    src = args.mod.resolve()
    out = args.out.resolve()
    if out == src or src in out.parents:
        raise FixError("output must not be inside the input mod")
    if any((candidate / "game_scarlett_master.exe").is_file() for candidate in (out, *out.parents)):
        raise FixError("refusing to write staging files into the game folder")
    if out.exists() and any(out.iterdir()) and not args.force:
        raise FixError("output directory is not empty; use --force to replace generated files")
    missing = [str(src / rel) for rel in FILES if not (src / rel).is_file()]
    if missing:
        raise FixError("missing input files:\n" + "\n".join(missing))
    music, report = patch_music(na, (src / MUSIC_ENTRY).read_bytes(),
                                (src / "audio.rpf/core.metadata.rpf/eea904bacae41bbe").read_bytes())
    atomic_write(out / MUSIC_ENTRY, music)
    for rel in FILES:
        if rel != MUSIC_ENTRY:
            atomic_copy(src / rel, out / rel)
    manifest = {
        "author": "",
        "build": "1.0.2.1",
        "description": "Root external-reference fix for KONCHELGA FM; native data only; in-game test required",
        "files": list(FILES),
        "name": "Konchelga FM native demo",
        "version": "0.5.0",
    }
    atomic_write(out / "vicerpf-mod.json",
                 (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    report["mod_version"] = "0.5.0"
    report["constraints"] = {
        "stock_object_bytes_changed": 0,
        "stock_station_or_track_changes": 0,
        "radioschedule_changes": 0,
        "external_audio_or_dsp": False,
    }
    atomic_write(out / "registration-fix-verification.json",
                 (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    print(json.dumps({
        "offline_result": "PASS",
        "out": str(out),
        "music_sha256": report["output_sha256"],
        "in_game_result": "NOT TESTED",
    }, indent=2))
    return 0


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = root.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="stage a v0.5.0 mod with the station registration row")
    build.add_argument("--mod", type=Path, required=True, help="v0.4.0 staging mod directory")
    build.add_argument("--out", type=Path, required=True, help="new v0.5.0 staging directory")
    build.add_argument("--force", action="store_true")
    build.set_defaults(func=command_build)
    check = sub.add_parser("check", help="print registration state of a music resource")
    check.add_argument("file", type=Path)
    check.set_defaults(func=command_check)
    return root


def main() -> int:
    try:
        args = parser().parse_args()
        return int(args.func(args))
    except (FixError, OSError, ValueError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
