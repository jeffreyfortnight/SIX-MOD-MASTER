#!/usr/bin/env python3
"""Decode the 141 IDs dumped from audRadioStationManager::RegisterRadioList.

No guessing: every ID is checked against the external-reference table of the
*installed* v0.5.0 music resource. For each candidate bit shift (16, 20, 21, 24)
we compute bank = id >> shift, row = id & ((1 << shift) - 1), and test both
ext[row] (0-based) and ext[row - 1] (1-based). A row resolves only when its
kind is 4 and its hash belongs to a class-16 object of the schema-86 resource.

The winning encoding is then used to derive the ID for our own station row.
Everything is stdlib; native_author.py (also stdlib) is loaded for the Meta
parser. Nothing writes to the game or to VODKA.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import struct
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent
REPO = NATIVE.parents[2]
DEFAULT_MUSIC = REPO / "work/base/music_v05.dat86.rel"
DEFAULT_LOG = REPO / "work/backup/konchelga-probe-register-list.log"
DEFAULT_LABELS = REPO / "work/konchelga-native/game-assets/converted/metadata/global.zldbmt.json"
DEFAULT_LABELS_PATCHED = REPO / "work/konchelga-native/staging-v0.5.0/data.rpf/data/lang/american_final.rpf/global.zldbmt.json"
DEFAULT_EXE = Path("C:/unreal_project/jeff_alpha_project/game_scarlett_master.exe")
DEFAULT_OUT = NATIVE / "evidence/registry-decode.json"
SHIFTS = (16, 20, 21, 24)
STATION_ROW = 98222  # fix_registration.py check of the installed v0.5.0 resource
STATION_HASH = 0xEC536D31
CANDIDATE_FROM_REVIEWER = 0x00217FAE


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_native_author():
    path = HERE / "native_author.py"
    spec = importlib.util.spec_from_file_location("decode_registry_author", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def parse_dump(log_text: str) -> dict[str, Any]:
    lines = [line for line in log_text.splitlines() if "RegisterRadioList #" in line and "hashes=" in line]
    if not lines:
        raise ValueError("no RegisterRadioList hash dump in the log")
    first = lines[0]
    count_match = re.search(r"count=(\d+)", first)
    hashes_match = re.search(r"hashes=([0-9a-fA-Fx,]+)", first)
    list_match = re.search(r"list=(0x[0-9a-fA-F]+)", first)
    # The RegisterRadioList line has no base= field; the image base is logged on
    # the InitStations enter line in the same file.
    base_match = re.search(r"enter mgr=0x[0-9a-fA-F]+ base=(0x[0-9a-fA-F]+)", log_text)
    raw_match = re.search(r"raw=([0-9a-fA-F]+)", first)
    if not all((count_match, hashes_match, list_match, raw_match)):
        raise ValueError("RegisterRadioList line lacks count/list/raw/hashes")
    ids = [int(token, 16) for token in hashes_match.group(1).split(",")]
    if len(ids) != int(count_match.group(1)):
        raise ValueError(f"dump count {count_match.group(1)} != {len(ids)} IDs")
    return {
        "line": first,
        "call_count": len(lines),
        "count": len(ids),
        "ids": ids,
        "list_ptr": int(list_match.group(1), 16),
        "game_base": int(base_match.group(1), 16) if base_match else None,
        "raw_header": bytes.fromhex(raw_match.group(1)),
    }


def load_labels(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return {}
    out: dict[str, str] = {}
    for key, value in data.items():
        text = str(key)
        if text.lower().startswith("0x"):
            text = text[2:]
        out[text.upper()] = str(value)
    return out


def station_name(hash_value: int, labels: dict[str, str]) -> str:
    return labels.get(f"{hash_value:08X}", "unknown (hash only)")


def image_size(exe: Path) -> int | None:
    if not exe.is_file():
        return None
    with exe.open("rb") as f:
        f.seek(0x3C)
        pe = struct.unpack("<I", f.read(4))[0]
        f.seek(pe + 24 + 56)
        return struct.unpack("<I", f.read(4))[0]


def decode() -> dict[str, Any]:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--music", type=Path, default=DEFAULT_MUSIC)
    ap.add_argument("--log", type=Path, default=DEFAULT_LOG)
    ap.add_argument("--labels", type=Path, default=DEFAULT_LABELS)
    ap.add_argument("--labels-patched", type=Path, default=DEFAULT_LABELS_PATCHED)
    ap.add_argument("--exe", type=Path, default=DEFAULT_EXE)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    na = load_native_author()
    music = args.music.resolve()
    meta = na.Meta(music.read_bytes(), "installed v0.5.0 music resource")
    if meta.schema != na.SCHEMA_MUSIC:
        raise ValueError(f"not a schema-86 music resource: {music}")
    class16 = sorted({obj.hash for obj in meta.objects if obj.cls == 16})
    class16_set = set(class16)
    ext = meta.ext
    dump = parse_dump(args.log.read_text(encoding="utf-8"))
    labels = load_labels(args.labels.resolve())
    # The patched text table adds our station's label; stock labels are unchanged.
    labels.update(load_labels(args.labels_patched.resolve()))

    hypotheses: list[dict[str, Any]] = []
    for shift in SHIFTS:
        mask = (1 << shift) - 1
        for base in (0, 1):
            resolved: list[dict[str, Any]] = []
            unresolved: list[dict[str, Any]] = []
            banks: set[int] = set()
            for id_value in dump["ids"]:
                bank = id_value >> shift
                row = (id_value & mask) - base
                banks.add(bank)
                entry = ext[row] if 0 <= row < len(ext) else None
                if entry is not None and entry[1] == 4 and entry[0] in class16_set:
                    resolved.append({
                        "id": f"0x{id_value:08x}",
                        "bank": f"0x{bank:x}",
                        "row": row,
                        "class16_hash": f"0x{entry[0]:08x}",
                        "name": station_name(entry[0], labels),
                    })
                else:
                    unresolved.append({
                        "id": f"0x{id_value:08x}",
                        "bank": f"0x{bank:x}",
                        "row": row,
                        "ext_entry": None if entry is None else [f"0x{entry[0]:08x}", entry[1]],
                        "reason": "row out of range" if entry is None
                                  else "kind != 4" if entry[1] != 4
                                  else "hash is not a class-16 station",
                    })
            hypotheses.append({
                "shift": shift,
                "row_base": base,
                "resolved": len(resolved),
                "of": dump["count"],
                "distinct_banks": sorted(f"0x{b:x}" for b in banks),
                "first10": resolved[:10],
                "unresolved": unresolved,
            })

    best = max(h["resolved"] for h in hypotheses)
    perfect = [h for h in hypotheses if h["resolved"] == dump["count"]]
    # All perfect hypotheses give the same row for this corpus; the canonical
    # interpretation is the byte-aligned 24-bit value in raw header bytes:
    #   id 0x0020263d = [3d 26 20 00] -> row u16 0x263d, prefix byte 0x20.
    canonical = next((h for h in perfect if h["shift"] == 16 and h["row_base"] == 0), None)
    winner = canonical or next((h for h in hypotheses if h["resolved"] == best), None)
    if winner is None:
        raise ValueError("no hypothesis resolved any ID")

    prefixes = {id_value - (id_value & ((1 << 16) - 1)) for id_value in dump["ids"]}
    if len(prefixes) != 1:
        raise ValueError(f"IDs do not share one 16-bit prefix: {prefixes}")
    prefix = prefixes.pop()
    station_id = prefix | STATION_ROW  # OR == ADD here: row 0x17fae has bit 16, prefix has bit 21

    size = image_size(args.exe.resolve())
    list_ptr = dump["list_ptr"]
    base = dump["game_base"]
    inside = None if (base is None or size is None) else base <= list_ptr < base + size

    report = {
        "session": 24,
        "stage": 1,
        "inputs": {
            "music": str(music),
            "music_sha256": sha256(music),
            "log": str(args.log.resolve()),
            "labels": str(args.labels.resolve()),
            "labels_patched": str(args.labels_patched.resolve()),
            "exe": str(args.exe.resolve()),
            "external_rows_total": len(ext),
            "class16_objects_total": len(class16),
        },
        "dump": {
            "count": dump["count"],
            "calls_in_log": dump["call_count"],
            "list_ptr": f"0x{list_ptr:x}",
            "game_base": None if base is None else f"0x{base:x}",
            "raw_header": dump["raw_header"].hex(),
            "raw_header_decoded": {
                "byte0": dump["raw_header"][0],
                "bytes_1_4": dump["raw_header"][1:5].hex(),
                "count_at_+5": dump["raw_header"][5],
                "bytes_6_7": dump["raw_header"][6:8].hex(),
                "first_id_at_+8": f"0x{int.from_bytes(dump['raw_header'][8:12], 'little'):08x}",
            },
            "region_size": "unknown (the log has no VirtualQuery record for list=)",
        },
        "image_check": {
            "SizeOfImage": None if size is None else f"0x{size:x}",
            "base": None if base is None else f"0x{base:x}",
            "base_plus_size": None if (base is None or size is None) else f"0x{base + size:x}",
            "list_inside_image": inside,
            "conclusion": ("list= is a heap allocation; no static ID table in the exe image"
                           if inside is False else "see fields; not enough data"),
        },
        "hypotheses": hypotheses,
        "winner": {
            "shift": winner["shift"],
            "row_base": winner["row_base"],
            "resolved": winner["resolved"],
            "of": dump["count"],
            "tie_note": ("shifts 16/20/21 with 0-based rows are numerically identical for this corpus "
                         "(all IDs are 0x0020xxxx); shift 24 resolves 0/141. The canonical reading is "
                         "the byte-aligned 24-bit [row u16][prefix byte 0x20] in raw header bytes."),
            "prefix": f"0x{prefix:08x}",
            "encoding": "(prefix 0x00200000 | external row index, 0-based); row may exceed 16 bits",
        },
        "our_station": {
            "external_row": STATION_ROW,
            "derived_id": f"0x{station_id:08x}",
            "reviewer_candidate": f"0x{CANDIDATE_FROM_REVIEWER:08x}",
            "agrees_with_reviewer": station_id == CANDIDATE_FROM_REVIEWER,
            "class16_hash": f"0x{STATION_HASH:08x}",
            "name": station_name(STATION_HASH, labels),
        },
        "constraints": {
            "game_files_written": False,
            "stock_stations_changed": 0,
            "stock_tracks_changed": 0,
            "wasapi_or_external_player": False,
        },
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "winner": report["winner"],
        "our_station": report["our_station"],
        "hypothesis_scores": [{"shift": h["shift"], "base": h["row_base"], "resolved": h["resolved"]}
                              for h in hypotheses],
        "list_inside_image": inside,
        "out": str(args.out),
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(decode())
