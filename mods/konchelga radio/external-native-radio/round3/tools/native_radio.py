#!/usr/bin/env python3
"""KONCHELGA FM native-radio evidence and research-package tooling.

Python 3.10+ standard library only. This program never opens or writes the game
folder. It reads converted reference files explicitly supplied by the owner and
writes reports below --out. It does not claim to author the undocumented RAGE
audio-config resources.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MASK29 = 0x1FFFFFFF
STATION_KEY = "radio_konchelga_fm"
ICON_NAME = "radio_konchelga_fm"
CATEGORY_WORDS = (
    "music", "music_night", "music_bed", "advert", "ident", "ident_night",
    "ident_to_ads", "identfromads", "identfromnews", "talk", "talk_night",
    "showintro", "showintro_night", "showoutro", "showoutro_night", "news",
    "weather", "djsolo", "to_ad", "to_news", "identfromtalk", "dj_banter",
    "dj_banter_night", "dj_banter_story", "dj_banter_welcome",
)
# Names previously observed by the owner in docs/RADIO_RESEARCH.md. Names and
# hashes are research metadata, not game assets.
PACK_STEMS = """african back_country_radio busybody_neighbour cellerica circoloco
clb_evi_dungeon clb_party_ig26 club_joh_bodega club_joh_tracks club_vyb_stevie_j
cocoteo_fm cocoteo_fm_unlockables csc_eco_finale_sprunk dirty_south_classics
disc_seasonal_house dj_mixes_giorgios_apartment dj_mixes_the_vault elevators
emotion emotion_unlockables flash_fm flash_fm_unlockables fortune_teller gang_kolt
gloriana_blues_radio haitian_mixtape haitian_mixtape_hidden hidden_radio_arcade_themes
hidden_wax_fth_studio hiddenradiobearcollector honey_fm honey_fm_unlockables
hotel_lobby_generic hotel_y_lobby kaleidoscope_fm leonida_jazz_radio minigolf_radio
minigolf_wildwest_radio mny_escrt_ig35 mudclub muzak_backbeat muzak_country
muzak_general muzak_latin_classic muzak_latin_modern muzak_soft_rock news oceanarium
podcast_drunk_kings podcast_final_act podcast_fmm podcast_safetrap
podcast_vice_city_true_stories radio_csc_stunt_promoter_calm radio_la_ola
radio_meditation radio_on_u radio_on_u_hidden rusty_anchor_jukebox shared stockyard_fm
stockyard_fm_unlockables symphony_fm symphony_fm_unlockables the_chamber
the_chamber_unlockables the_vault the_wipe v_rock v_rock_unlockables vcrr vcrr_hidden
vcrr_unlockables vice_city_fm vice_city_fm_unlockables wktt wwfm wwfm_hidden""".split()


def joaat(text: str) -> int:
    """Rockstar Jenkins one-at-a-time, lowercase, verified against vicerpf."""
    h = 0
    for byte in text.encode("utf-8"):
        h = (h + (byte | 0x20 if 65 <= byte <= 90 else byte)) & 0xFFFFFFFF
        h = (h + ((h << 10) & 0xFFFFFFFF)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + ((h << 3) & 0xFFFFFFFF)) & 0xFFFFFFFF
    h ^= h >> 11
    return (h + ((h << 15) & 0xFFFFFFFF)) & 0xFFFFFFFF


def _fmix(value: int) -> int:
    value ^= value >> 33
    value = (value * 0xFF51AFD7ED558CCD) & 0xFFFFFFFFFFFFFFFF
    value ^= value >> 33
    value = (value * 0xC4CEB9FE1A85EC53) & 0xFFFFFFFFFFFFFFFF
    return value ^ (value >> 33)


def name64(text: str) -> int:
    """Low 64 bits of MurmurHash3 x64_128(seed=0), exactly as vicerpf."""
    data = text.lower().encode("utf-8")
    c1, c2 = 0x87C37B91114253D5, 0x4CF5AD432745937F
    h1 = h2 = 0
    mask = 0xFFFFFFFFFFFFFFFF
    for offset in range(0, len(data) // 16 * 16, 16):
        k1, k2 = struct.unpack_from("<QQ", data, offset)
        h1 ^= (((k1 * c1 & mask) << 31 | (k1 * c1 & mask) >> 33) * c2) & mask
        h1 = ((h1 << 27) | (h1 >> 37)) & mask
        h1 = (h1 + h2) & mask
        h1 = (h1 * 5 + 0x52DCE729) & mask
        h2 ^= (((k2 * c2 & mask) << 33 | (k2 * c2 & mask) >> 31) * c1) & mask
        h2 = ((h2 << 31) | (h2 >> 33)) & mask
        h2 = (h2 + h1) & mask
        h2 = (h2 * 5 + 0x38495AB5) & mask
    tail = data[len(data) // 16 * 16:]
    k1 = sum(byte << (8 * i) for i, byte in enumerate(tail[:8]))
    k2 = sum(byte << (8 * i) for i, byte in enumerate(tail[8:]))
    if len(tail) > 8:
        mixed = k2 * c2 & mask
        h2 ^= (((mixed << 33) | (mixed >> 31)) * c1) & mask
    if tail:
        mixed = k1 * c1 & mask
        h1 ^= (((mixed << 31) | (mixed >> 33)) * c2) & mask
    h1 ^= len(data)
    h2 ^= len(data)
    h1 = (h1 + h2) & mask
    h2 = (h2 + h1) & mask
    h1, h2 = _fmix(h1), _fmix(h2)
    return (h1 + h2) & mask


def icon_xml_value(icon_name: str = ICON_NAME) -> str:
    """PSIN u64 XML is byte order; The Vault sample proves little-endian here."""
    return struct.pack("<Q", name64(icon_name)).hex()


def _hex(value: int, width: int = 8) -> str:
    return f"0x{value:0{width}X}"


def candidate_names(sample_names: set[str]) -> dict[str, str]:
    """Name -> evidence origin. Variants are hypotheses, never asserted mappings."""
    result: dict[str, str] = {}
    def add(name: str, origin: str) -> None:
        if name and "\x00" not in name:
            result.setdefault(name.lower(), origin)
    for word in CATEGORY_WORDS:
        add("radio_track_category_" + word, "RadioSim CategoryNames")
    for stem in PACK_STEMS:
        plain = stem[:-6] if stem.endswith("_radio") else stem
        plain = plain[6:] if plain.startswith("radio_") else plain
        keys = {f"radio_{plain}", f"hidden_radio_{plain}", stem}
        for key in keys:
            add(key, "station/pack candidate")
            add(key + "_schedule", "schedule-name hypothesis")
            add("schedule_" + key, "schedule-name hypothesis")
        add("core.radiostation." + stem, "pack-name candidate")
        add("core.radiostation." + stem + ".rpf", "pack-name candidate")
    for name in sample_names:
        add(name, "supplied AWC filename")
        if name.lower().endswith(".awc"):
            add(name[:-4], "supplied AWC stream basename")
    return result


def _read_names(path: Path, wanted: set[int], wanted29: set[int]) -> dict[int, list[str]]:
    """Stream a large name index; keep only names relevant to this schedule."""
    hits: dict[int, list[str]] = collections.defaultdict(list)
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.strip() or line.startswith("#"):
                continue
            first = line.split("\t", 1)[0].strip()
            tokens = first.split()
            if not tokens:
                continue
            name = tokens[1] if tokens[0].startswith(("0x", "0X")) and len(tokens) > 1 else tokens[0]
            name = name.strip().lower()
            if not name:
                continue
            forms = {name}
            if "/" in name or "\\" in name:
                forms.add(name.replace("\\", "/").rsplit("/", 1)[-1])
            for form in list(forms):
                if form.endswith(".awc"):
                    forms.add(form[:-4])
            for form in forms:
                value = joaat(form)
                if value in wanted or (value & MASK29) in wanted29:
                    for key in {value, value & MASK29}:
                        if len(hits[key]) < 12 and form not in hits[key]:
                            hits[key].append(form)
    return hits


def _uint(text: str | None) -> int:
    if text is None:
        return 0
    return int(text, 16) if text.lower().startswith("0x") else int(text)


def analyze(args: argparse.Namespace) -> int:
    schedule_root = ET.parse(args.schedule).getroot()
    array = schedule_root.find("./_0x09AE5DF2")
    if array is None:
        raise SystemExit("schedule: /_0x09AE5DF2 was not found; wrong converted input")
    if args.sample_awc_dir and not args.sample_awc_dir.is_dir():
        raise ValueError(f"sample AWC directory not found: {args.sample_awc_dir}")
    sample_names = {p.name for p in args.sample_awc_dir.glob("*.awc")} if args.sample_awc_dir else set()
    names = candidate_names(sample_names)
    by_hash: dict[int, list[str]] = collections.defaultdict(list)
    for name, origin in names.items():
        by_hash[joaat(name)].append(name)
    schedules = []
    all_tracks: set[int] = set()
    track_owners: dict[int, set[str]] = collections.defaultdict(set)
    schedule_items = array.findall("./Item")
    for index, item in enumerate(schedule_items):
        sid_node = item.find("./_0x6098A50E")
        if sid_node is None:
            continue
        sid = _uint(sid_node.text)
        starts, markers = [], []
        type_counts: collections.Counter[str] = collections.Counter()
        command_counts: collections.Counter[int] = collections.Counter()
        for event in item.findall("./_0x063FA3F2/_0x6EC9EC5A/Item"):
            kind = event.attrib.get("type", "unknown")
            type_counts[kind] += 1
            at_node = event.find("./_0x2989AC41")
            at = _uint(at_node.text) if at_node is not None else 0
            track_node = event.find("./_0xA734530E")
            if track_node is not None:
                track = _uint(track_node.text)
                all_tracks.add(track)
                track_owners[track].add(_hex(sid))
                command = event.find("./_0x3B53A876")
                command_value = _uint(command.text) if command is not None else 0
                command_counts[command_value] += 1
                starts.append({"at_ms": at, "type": kind, "command": _hex(command_value),
                               "track": _hex(track), "stream_id": _hex(track & MASK29)})
            else:
                stop = event.find("./_0x53A1DF3D")
                markers.append({"at_ms": at, "type": kind,
                                "marker": _hex(_uint(stop.text)) if stop is not None else None})
        pair_errors = 0
        for i, start in enumerate(starts):
            if i + 1 < len(starts):
                # Start S → marker E → next start E. A final start may be open.
                if (i >= len(markers) or markers[i]["at_ms"] != starts[i + 1]["at_ms"]
                        or markers[i]["at_ms"] <= start["at_ms"]):
                    pair_errors += 1
            elif i < len(markers) and markers[i]["at_ms"] < start["at_ms"]:
                pair_errors += 1
        if len(markers) > len(starts):
            pair_errors += len(markers) - len(starts)
        resolved_sid = sorted(set(by_hash.get(sid, []) + by_hash.get(sid & MASK29, [])))
        schedules.append({
            "index": index, "id": _hex(sid), "id_low29": _hex(sid & MASK29),
            "resolved_id_candidates": resolved_sid,
            "start_events": len(starts), "marker_events": len(markers),
            "unique_tracks": len({e["track"] for e in starts}),
            "pairing_errors": pair_errors,
            "timeline_start_ms": min([e["at_ms"] for e in starts + markers] or [0]),
            "timeline_end_ms": max([e["at_ms"] for e in starts + markers] or [0]),
            "event_types": dict(type_counts),
            "start_commands": {_hex(k): v for k, v in command_counts.items()},
            "first_events": sorted(starts + markers, key=lambda event: event["at_ms"])[:12],
        })
    external_hits = _read_names(args.names, all_tracks | {s["id"] and int(s["id"], 16) for s in schedules},
                                {v & MASK29 for v in all_tracks}) if args.names else {}
    for row in schedules:
        for event in row["first_events"]:
            if "track" in event:
                value = int(event["track"], 16)
                event["name_candidates"] = sorted(set(by_hash.get(value, []) + external_hits.get(value, []) +
                                                       by_hash.get(value & MASK29, []) + external_hits.get(value & MASK29, [])))
    metadata = ET.parse(args.metadata).getroot() if args.metadata else None
    label_data = json.loads(args.labels.read_text(encoding="utf-8-sig")) if args.labels else {}
    metadata_rows = []
    if metadata is not None:
        for item in metadata.findall("./_0x161DDBB0/Item"):
            station = _uint(item.findtext("./_0x20B11317"))
            metadata_rows.append({
                "station": _hex(station), "label": _hex(_uint(item.findtext("./_0x93A9CD4C"))),
                "icon_xml_le": item.findtext("./_0xC458D70E"),
                "label_text": label_data.get(_hex(station)) or label_data.get(_hex(station).lower()),
            })
    vault_xml = next((r["icon_xml_le"] for r in metadata_rows if r["station"] == "0x914C61B6"), None)
    vault_match = vault_xml == struct.pack("<Q", 0x718DC4E912037335).hex()
    track_evidence = []
    for value in sorted(all_tracks):
        candidates = sorted(set(by_hash.get(value, []) + external_hits.get(value, []) +
                                by_hash.get(value & MASK29, []) + external_hits.get(value & MASK29, [])))
        track_evidence.append({"hash_b": _hex(value), "awc_stream_id": _hex(value & MASK29),
                               "schedule_ids": sorted(track_owners[value]), "name_candidates": candidates})
    sample_matches = []
    for sample in sorted(sample_names):
        full = joaat(sample[:-4] if sample.lower().endswith(".awc") else sample)
        sample_matches.append({"awc": sample, "joaat_basename": _hex(full),
                               "awc_stream_id": _hex(full & MASK29), "schedule_occurrences": []})
    # One direct pass for the supplied sample-pack probes; no repeated XML walks.
    for item in schedule_items:
        sid = _hex(_uint(item.findtext("./_0x6098A50E")))
        for node in item.findall(".//_0xA734530E"):
            value = _uint(node.text)
            for sample in sample_matches:
                full = int(sample["joaat_basename"], 16)
                if value in (full, full & MASK29):
                    sample["schedule_occurrences"].append({"schedule": sid, "value": _hex(value)})
    report = {
        "schema": "konchelga-schedule-evidence/1",
        "input_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in (args.schedule, args.metadata, args.labels) if p},
        "schedule_count": len(schedules),
        "declared_schedule_count": int(array.attrib.get("n", "0")),
        "metadata_count": len(metadata_rows),
        "metadata": metadata_rows,
        "icon_field_crosscheck": {
            "the_vault_metadata": vault_xml,
            "the_vault_texture_name64": "0x718DC4E912037335",
            "little_endian_match": vault_match,
            "conclusion": "_0xC458D70E is strongly evidenced as the station icon name64, serialized little-endian in PSIN XML" if vault_match else "not reproduced; do not infer icon semantics",
        },
        "observations": {
            "start_record_type": "_0xB4EEC03E carries _0xA734530E",
            "marker_record_type": "_0x66052325 carries _0x53A1DF3D",
            "records_with_id_name_candidate": sum(bool(r["resolved_id_candidates"]) for r in schedules),
            "records_with_pairing_errors": sum(r["pairing_errors"] > 0 for r in schedules),
        },
        "sample_awc_correlations": sample_matches,
        "track_hash_evidence": track_evidence,
        "schedules": schedules,
        "limits": [
            "A name-hash match is evidence, not proof of ownership; collisions and shared streams remain possible.",
            "radioschedule.zmt is not shown by this analysis to be the authoritative station/category/track graph.",
            "The native graph is in audio.rpf audio-config resources; vicerpf 0.4.0 has no documented writer for those objects.",
            "No in-game test has been run by this tool.",
        ],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(args.out), "schedules": len(schedules),
                      "icon_little_endian_match": vault_match,
                      "sample_awc_correlations": sample_matches}, indent=2))
    return 0


def opus_packets(data: bytes):
    """Yield complete Ogg packets, including packets continued across pages."""
    offset, pending = 0, bytearray()
    while offset < len(data):
        if data[offset:offset + 4] != b"OggS" or offset + 27 > len(data):
            raise ValueError(f"invalid Ogg page at byte {offset}")
        segments = data[offset + 26]
        end = offset + 27 + segments
        table = data[offset + 27:end]
        body_end = end + sum(table)
        if body_end > len(data):
            raise ValueError("truncated Ogg page")
        cursor = end
        for size in table:
            pending.extend(data[cursor:cursor + size])
            cursor += size
            if size < 255:
                yield bytes(pending)
                pending.clear()
        offset = body_end
    if pending:
        raise ValueError("truncated continued Ogg packet")


def inspect_opus(path: Path) -> dict:
    packets = list(opus_packets(path.read_bytes()))
    if len(packets) < 3 or not packets[0].startswith(b"OpusHead") or len(packets[0]) < 19:
        raise ValueError("not an Ogg Opus stream")
    head = packets[0]
    channels, pre_skip = head[9], struct.unpack_from("<H", head, 10)[0]
    input_rate = struct.unpack_from("<I", head, 12)[0]
    durations = []
    for packet in packets[2:]:
        if not packet:
            continue
        toc = packet[0]
        config, code = toc >> 3, toc & 3
        if config < 12:
            frame = (10, 20, 40, 60)[config & 3]
        elif config < 16:
            frame = (10, 20)[config & 1]
        else:
            frame = (2.5, 5, 10, 20)[config & 3]
        count = 1 if code == 0 else 2 if code in (1, 2) else (packet[1] & 0x3F if len(packet) > 1 else 0)
        durations.append(frame * count)
    bad = sorted(set(durations) - {20})
    result = {
        "file": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "channels": channels, "pre_skip": pre_skip, "input_sample_rate": input_rate,
        "audio_packets": len(durations), "frame_durations_ms": sorted(set(durations)),
        "valid_native_source": channels == 2 and pre_skip == 312 and input_rate == 48000 and not bad,
    }
    if bad:
        result["invalid_frame_durations_ms"] = bad
    return result


def prepare(args: argparse.Namespace) -> int:
    """Emit a research candidate, deliberately without an installable manifest."""
    out = args.out.resolve()
    game_root = args.game.resolve() if args.game else None
    if game_root and (out == game_root or game_root in out.parents):
        raise SystemExit("refusing to write below the game folder")
    out.mkdir(parents=True, exist_ok=True)
    patch = (ROOT / "templates/radiostationmetadata.zmt.patch.json").read_text(encoding="utf-8")
    patch = patch.replace("{{ICON_NAME64_LE_HEX}}", icon_xml_value())
    targets = {
        "data.rpf/data/audio/radiostationmetadata.zmt.patch.json": patch,
        "data.rpf/data/lang/american_final.rpf/global.zldbmt.json":
            (ROOT / "templates/global.zldbmt.json").read_text(encoding="utf-8"),
    }
    for relative, content in targets.items():
        target = out / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    if args.icon:
        target = out / "data/ttdb/ui/ttdb_ui.ttpf/radio_konchelga_fm.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(args.icon.read_bytes())
    (out / "vicerpf-mod.json.example").write_text(
        (ROOT / "templates/vicerpf-mod.json.example").read_text(encoding="utf-8"), encoding="utf-8")
    proof = {
        "schema": "konchelga-native-package/1", "installable": False,
        "station_key": STATION_KEY, "station_hash": _hex(joaat(STATION_KEY)),
        "expected_station_hash": "0xEC536D31", "icon_name": ICON_NAME,
        "icon_name64": _hex(name64(ICON_NAME), 16), "icon_xml_little_endian": icon_xml_value(),
        "blocking_gates": ["audio.rpf native station object", "music category and two track items",
                           "sound records with hash_b/duration/bank linkage", "new pack mount rule",
                           "in-game native playback and stock-station regression test"],
        "note": "vicerpf-mod.json.example is intentionally not named vicerpf-mod.json; mod install cannot consume this research folder.",
    }
    if proof["station_hash"] != proof["expected_station_hash"]:
        raise SystemExit("joaat self-check failed: station hash differs from the brief")
    (out / "research-status.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(proof, indent=2))
    return 0


def self_test() -> int:
    """Check hash implementations against independent vicerpf source vectors."""
    joaat_vectors = {
        "radio_konchelga_fm": 0xEC536D31,
        "data/fenceposingvalues": 0x2625B9CF,
        "data/ui/loose/map/data/gps": 0xF4E6A8B0,
    }
    name64_vectors = {
        "data/version.txt": 0xB25191F9E85DFDA4,
        "persistent_assets/busy_spinner": 0x96DCF0EDEACF2ECA,
        "data/ui/loose/map/data/map_interiors_attr": 0x2E55B32423E42A7F,
        "": 0,
    }
    failures = []
    for text, expected in joaat_vectors.items():
        actual = joaat(text)
        if actual != expected:
            failures.append(f"joaat({text!r})={actual:#x}, expected {expected:#x}")
    for text, expected in name64_vectors.items():
        actual = name64(text)
        if actual != expected:
            failures.append(f"name64({text!r})={actual:#x}, expected {expected:#x}")
    vault_le = struct.pack("<Q", 0x718DC4E912037335).hex()
    if vault_le != "35730312e9c48d71":
        failures.append("Vault little-endian cross-check failed")
    result = {"ok": not failures, "joaat_vectors": len(joaat_vectors),
              "name64_vectors": len(name64_vectors), "vault_little_endian": vault_le,
              "failures": failures}
    print(json.dumps(result, indent=2))
    return 0 if not failures else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("hashes", help="print deterministic station/icon/track hashes")
    sub.add_parser("self-test", help="check hashes against published vicerpf vectors")
    analysis = sub.add_parser("analyze", help="analyze converted schedule/metadata without changing them")
    analysis.add_argument("--schedule", type=Path, required=True)
    analysis.add_argument("--metadata", type=Path)
    analysis.add_argument("--labels", type=Path)
    analysis.add_argument("--names", type=Path)
    analysis.add_argument("--sample-awc-dir", type=Path)
    analysis.add_argument("--out", type=Path, required=True)
    analysis.set_defaults(func=analyze)
    opus = sub.add_parser("verify-opus", help="validate real Ogg Opus framing and headers")
    opus.add_argument("files", type=Path, nargs="+")
    build = sub.add_parser("prepare", help="write a non-installable research candidate")
    build.add_argument("--out", type=Path, required=True)
    build.add_argument("--icon", type=Path)
    build.add_argument("--game", type=Path, help="optional game path used only as a write-safety guard")
    build.set_defaults(func=prepare)
    args = parser.parse_args()
    if args.command == "self-test":
        return self_test()
    if args.command == "hashes":
        config = json.loads((ROOT / "station.json").read_text(encoding="utf-8"))
        result = {
            "station": {"key": STATION_KEY, "joaat": _hex(joaat(STATION_KEY)),
                        "icon_name": ICON_NAME, "icon_name64": _hex(name64(ICON_NAME), 16),
                        "icon_xml_little_endian": icon_xml_value()},
            "tracks": [{"stream_name": t["stream_name"], "joaat": _hex(joaat(t["stream_name"])),
                        "awc_stream_id": _hex(joaat(t["stream_name"]) & MASK29)} for t in config["tracks"]],
        }
        print(json.dumps(result, indent=2))
        return 0
    if args.command == "verify-opus":
        rows = [inspect_opus(path) for path in args.files]
        print(json.dumps(rows, indent=2))
        return 0 if all(row["valid_native_source"] for row in rows) else 1
    return args.func(args)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, ET.ParseError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(2)
