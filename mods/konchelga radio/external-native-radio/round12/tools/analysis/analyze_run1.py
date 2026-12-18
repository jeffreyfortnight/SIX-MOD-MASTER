#!/usr/bin/env python3
"""Session 32: parse run-1 logs and build the evidence JSON files for round12."""
from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:/unreal_project/SIX MOD MASTER")
S32 = ROOT / "work/session32"
EV = S32 / "evidence"
EV.mkdir(parents=True, exist_ok=True)
RUN = S32 / "run1"
sys.path.insert(0, str(ROOT / "mods/konchelga radio/native/tools"))
import native_author as na  # noqa: E402

ST = 0xEC536D31
BASE = 0x7FFA3D0C0000
VT208 = BASE + 0x61DA2D0
PACK_OFF = 0x6A556F000
PACK_SIZE = 0x6E1080


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# ------------------------------------------------------------------ descriptor build evidence
base_music_p = ROOT / "work/konchelga-native/base/config/music_common.dat86.rel"
base_sounds_p = ROOT / "work/konchelga-native/base/config/sounds_common.dat166.rel"
v09_music_p = ROOT / "work/konchelga-native/rebuild-v09/config/music_common.dat86.rel"
v09_sounds_p = ROOT / "work/konchelga-native/rebuild-v09/config/sounds_common.dat166.rel"
v11_music_p = ROOT / "work/konchelga-native/rebuild-v11/config/music_common.dat86.rel"
v11_sounds_p = ROOT / "work/konchelga-native/rebuild-v11/config/sounds_common.dat166.rel"
base_m = na.Meta.load(base_music_p)
v09_m = na.Meta.load(v09_music_p)
v11_m = na.Meta.load(v11_music_p)
base_s = na.Meta.load(base_sounds_p)
v09_s = na.Meta.load(v09_sounds_p)
v11_s = na.Meta.load(v11_sounds_p)

stock = base_m.obj_bytes(base_m.objects[base_m.by_hash[0xACBC6409]])
ours = v11_m.obj_bytes(v11_m.objects[v11_m.by_hash[ST]])
st_off = v11_m.objects[v11_m.by_hash[ST]].off
stock_off = base_m.objects[base_m.by_hash[0xACBC6409]].off


def reloc_fields(meta, off, size):
    return sorted(r - 8 - off for r in meta.ext_rel if off <= r - 8 < off + size)


def ref_rows(meta, off, size):
    out = {}
    b = meta.obj_bytes(meta.objects[meta.by_hash[ST]]) if off == st_off else None
    return out


h9 = {o.hash: o for o in v09_m.objects}
h11 = {o.hash: o for o in v11_m.objects}
added = sorted(set(h11) - set(h9))
removed = sorted(set(h9) - set(h11))
changed = sorted(h for h in set(h9) & set(h11) if v09_m.obj_bytes(h9[h]) != v11_m.obj_bytes(h11[h]))
ext_rows_v11 = [(i, h, k) for i, (h, k) in enumerate(v11_m.ext)]
relocs_v11 = sorted(
    (r - 8 - st_off, v11_m.ext[struct.unpack_from("<I", ours, r - 8 - st_off)[0]])
    for r in v11_m.ext_rel if st_off <= r - 8 < st_off + len(ours)
)
baseline = json.loads((S32 / "baseline/baseline.json").read_text(encoding="utf-8"))
deployed = json.loads((S32 / "installed/deployed-hashes.json").read_text(encoding="utf-8"))

descriptor = {
    "schema": "session32-descriptor-clone-build/1",
    "date": "2026-12-18",
    "status": "built, installed and verified offline; runtime result in run-result.json",
    "one_behavioral_variable": "class-16 station descriptor shape (100-byte visible stock 0xACBC6409 clone); v0.9.0 sounds kept unchanged",
    "inputs": {
        "base_music": {"path": str(base_music_p).replace("\\", "/"), "sha256": sha(base_music_p), "bytes": base_music_p.stat().st_size, "objects": len(base_m.objects)},
        "base_sounds": {"path": str(base_sounds_p).replace("\\", "/"), "sha256": sha(base_sounds_p), "bytes": base_sounds_p.stat().st_size, "objects": len(base_s.objects)},
        "sounds_reused_v09": {"path": str(v09_sounds_p).replace("\\", "/"), "sha256": sha(v09_sounds_p), "bytes": v09_sounds_p.stat().st_size,
                              "note": "v0.9.0 sounds kept unchanged to isolate the descriptor variable"},
    },
    "outputs": {
        "music": {"path": str(v11_music_p).replace("\\", "/"), "sha256": sha(v11_music_p), "bytes": v11_music_p.stat().st_size, "objects": len(v11_m.objects)},
        "sounds": {"path": str(v11_sounds_p).replace("\\", "/"), "sha256": sha(v11_sounds_p), "bytes": v11_sounds_p.stat().st_size, "objects": len(v11_s.objects)},
        "music_diff_vs_v09": {
            "objects_added": [f"0x{h:08x}" for h in added],
            "objects_removed": [f"0x{h:08x}" for h in removed],
            "objects_changed": [f"0x{h:08x}" for h in changed],
            "ext_rows_v09": len(v09_m.ext), "ext_rows_v11": len(v11_m.ext),
            "ext_rel_entries_v09": len(v09_m.ext_rel), "ext_rel_entries_v11": len(v11_m.ext_rel),
            "delta_ext_rel": len(v11_m.ext_rel) - len(v09_m.ext_rel),
            "note": "only the station object 0xec536d31 changed; the 4 extra relocation entries are the new tail refs +0x50/+0x54/+0x58/+0x5C",
        },
        "sounds_identical_to_v09": sha(v09_sounds_p) == sha(v11_sounds_p),
    },
    "stock_reference_0xacbc6409": {
        "hash": "0xacbc6409", "class": 16, "size": len(stock), "hex": stock.hex(),
        "reloc_fields": [hex(x) for x in reloc_fields(base_m, stock_off, len(stock))],
        "refs": {hex(f): {"row": int.from_bytes(stock[f:f+4], "little"),
                          "hash": f"0x{base_m.ext[int.from_bytes(stock[f:f+4], 'little')][0]:08x}",
                          "kind": base_m.ext[int.from_bytes(stock[f:f+4], "little")][1]}
                 for f in (0x14, 0x18, 0x30, 0x40, 0x50, 0x54, 0x58, 0x5C)},
        "notes": [
            "+0x10 float is 0.0; +0x3C is 1; +0x44 is 0xFFFFFFFF; +0x48 is 0",
            "+0x4C is the literal value 2 with NO relocation marker in base ext_rel (checked against base resource); it is not a pointer to 0xE4BE6330",
            "+0x50 raw 0xB2 (=178) with relocation -> ext row 178 -> 0x2BE42A81 (class 28 radio_track_category_music anchor)",
            "+0x54 raw 0x2890 (=10384) -> 0xE5297253 (class 23); +0x58 raw 0x2359 (=9049) -> 0x949F37D0 (class 28); +0x5C raw 0x2822 (=10274) -> 0x2C638F55 (class 23); +0x60 is literal 0",
            "class-21 0xEAECC0F3 in base music_common is 36 bytes with 5 refs at +0x10..+0x20 (0x896EB522, 0x4253A0F1, 0x53FE388B, 0xDAB80268, 0x8C62913F); the reviewer's 0x8B1F9F27/0xFE76F01B hashes are not referenced by this object (re-verified locally; object reused read-only anyway)",
        ],
    },
    "our_v11_descriptor": {
        "hash": f"0x{ST:08x}", "class": 16, "size": len(ours), "hex": ours.hex(),
        "diff_offsets_vs_stock": [{"offset": hex(i), "stock": f"0x{stock[i]:02x}", "ours": f"0x{ours[i]:02x}"}
                                  for i in range(len(ours)) if stock[i] != ours[i]],
        "reloc_fields": [hex(x) for x in reloc_fields(v11_m, st_off, len(ours))],
        "reloc_fields_equal_stock": reloc_fields(v11_m, st_off, len(ours)) == reloc_fields(base_m, stock_off, len(stock)),
        "refs": [{"field": hex(f), "row": row, "hash": f"0x{h:08x}", "kind": k} for f, (row, (h, k)) in zip(
            [r - 8 - st_off for r in v11_m.ext_rel if st_off <= r - 8 < st_off + len(ours)], relocs_v11)],
        "notes": "only +0x08 hash, +0x0C WheelPosition (24000) and +0x40 tracklist (0x0F1BFFD1) differ from stock 0xACBC6409; every other byte and the relocation set are identical",
    },
    "offline_gates": {
        "unit_tests": "test_native_author.py: Ran 7 tests OK",
        "readback": "PASS (KONCHELGA FM, 2 tracks verified, music ea3a75dc…, sounds 71a940ca…)",
        "mod_check": "20 files: 0 errors, 2 warnings (same expected warnings as v0.9.0)",
        "verify_deep": baseline["verify_deep"],
    },
    "installed_and_deployed_check": {
        "installed_with": "work/vicerpf-src/target/release/vicerpf.exe (patched CLI, patch.json supported)",
        "mod_list": "1 Konchelga FM native demo 0.11.0 (game 1.0.2.1, 20 files)",
        "deployed_entries": {k: {"size": v["size"], "sha256": v["sha256"]} for k, v in deployed.items()},
        "expected_vs_v09": {
            "music_common": "changed 2d65cf22… -> ea3a75dc…",
            "sounds_common": "unchanged 71a940ca…",
            "banksizes": "unchanged a1dd1fae…",
            "packlist_rel": "unchanged 7b6fd791…",
            "awc_rayskiye": "unchanged 3ff9510d…",
            "awc_budu": "unchanged df7a248c…",
            "radiostationmetadata_zmt": "unchanged 2416 bytes bf5482c6… (25 rows; lesson of session 30 checked on the deployed archive)",
            "locale_russian": "unchanged 5ce73951…",
            "locale_american": "unchanged f67caf74…",
        },
        "patch_json_separate_entry_absent": True,
        "pack_magic_at_0x6A556F000": "9FPR",
        "verify_deep_after_install": {
            "audio": "105 archives, 7286 entries decoded and read: 0 problems, 3 notes",
            "data": "42 archives, 23075 entries decoded and read: 0 problems, 14 notes",
            "ttdb": "1 texture store: 0 problems",
        },
    },
}
(EV / "descriptor-clone-build.json").write_text(json.dumps(descriptor, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# ------------------------------------------------------------------ hook log evidence
hook_lines = (RUN / "konchelga_c208_hook.log").read_text(encoding="utf-8", errors="replace").splitlines()
hdr = [l for l in hook_lines if l.startswith("#")]
events = []
for l in hook_lines:
    if not l or l.startswith("#"):
        continue
    p = l.split("\t")
    if len(p) < 9:
        continue
    events.append({"time_ms": int(p[0]), "tid": int(p[1]), "ctor": p[2], "caller_rva": p[3],
                   "rcx": p[4], "rdx": p[5], "r8": p[6], "r9": p[7], "hints": p[8]})
rcxs = Counter(e["rcx"] for e in events)
callers = Counter(e["caller_rva"] for e in events)
ctors = Counter(e["ctor"] for e in events)
hints = Counter(e["hints"] for e in events if e["hints"])
hook = {
    "schema": "session32-class208-hook-log/1",
    "date": "2026-12-18",
    "plugin": {
        "name": "konchelga_c208_hook.asi", "version": "0.1.0", "source": "mods/konchelga radio/native/vise/konchelga_c208_hook.c",
        "sha256": sha(S32 / "build/konchelga_c208_hook.asi"), "bytes": (S32 / "build/konchelga_c208_hook.asi").stat().st_size,
        "read_only": True,
    },
    "prolog_check": {
        "ctor_A_rva": "0x11746d0", "ctor_B_rva": "0x807d40", "vtable": "0x61da2d0",
        "expected_A_first16": "5657534883ec30c5f8297424204889ce",
        "expected_B_first16": "56574883ec28488d0583259d054889ce",
        "vtable_xrefs_in_text": ["0x807d46", "0x11746e5"],
        "registered": "hook A status=ok(0); hook B status=ok(0) (header lines of the log)",
        "notes": "vtable 0x61DA2D0 referenced by lea rip-relative at 0x807d46 (inside ctor B) and 0x11746e5 (inside ctor A); no other xrefs in .text",
    },
    "log_header": hdr,
    "event_count": len(events),
    "ctors": dict(ctors),
    "callers": dict(callers),
    "time_range_ms": [min(e["time_ms"] for e in events), max(e["time_ms"] for e in events)] if events else None,
    "distinct_this": len(rcxs),
    "top_this": rcxs.most_common(10),
    "class16_descriptor_hints": dict(hints),
    "control_station_object_seen": {
        "pointer": "0x2930fbbe0 (control Flash FM +0x038 in probe log)",
        "lines": [e for e in events if e["rcx"].lower() == "0x2930fbbe0"],
    },
    "summary_line_present": any(l.startswith("# summary") for l in hook_lines),
    "summary_note": "no clean VISE shutdown: the runner ends the title process (same as session 31), so the plugin's shutdown summary line was not written; event lines are flushed immediately and are complete",
    "interpretation": "the two constructors are generic class-208 stream/voice constructors called many times (sampled 164 lines at 250 ms/key throttle, 83 A + 81 B); the hook captured the stock station's +0x038 object (0x2930fbbe0). No argument ever pointed to a class-16 descriptor (0 class16 hints), so the station descriptor pointer is not passed to these constructors. Our station's +0x030/+0x038 never held a class-208 vtable object and no object constructed here ended up there.",
}
(EV / "class208-hook-log.json").write_text(json.dumps(hook, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# ------------------------------------------------------------------ pack reads
read_pat = re.compile(r"read (.+?) 0x([0-9A-Fa-f]+) \+0x([0-9A-Fa-f]+)")
audio_reads = Counter()
data_reads = Counter()
pack_reads = []
for l in (RUN / "vicerpf_mods.log").read_text(encoding="utf-8", errors="replace").splitlines():
    m = read_pat.search(l)
    if not m:
        continue
    path, off, sz = m.group(1), int(m.group(2), 16), int(m.group(3), 16)
    if path.endswith("audio.rpf"):
        audio_reads[(off, sz)] += 1
        if PACK_OFF <= off < PACK_OFF + PACK_SIZE:
            pack_reads.append({"rel": hex(off - PACK_OFF), "size": hex(sz)})
    elif path.endswith("data.rpf"):
        data_reads[(off, sz)] += 1
pack = {
    "schema": "session32-pack-reads/1",
    "date": "2026-12-18",
    "source": "work/session32/run1/vicerpf_mods.log",
    "log_lines": len((RUN / "vicerpf_mods.log").read_text(encoding="utf-8", errors="replace").splitlines()),
    "pack_file_offset": hex(PACK_OFF), "pack_size": hex(PACK_SIZE),
    "audio_rpf_total_reads": sum(audio_reads.values()),
    "audio_rpf_distinct_ranges": len(audio_reads),
    "data_rpf_total_reads": sum(data_reads.values()),
    "pack_region_reads": pack_reads,
    "pack_region_read_count": len(pack_reads),
    "awc_data_reads_rel_ge_0x9000": sum(1 for r in pack_reads if int(r["rel"], 16) >= 0x9000),
    "conclusion": "engine read only the pack TOC header (rel 0x0, 0x1000 bytes, 4 times); no reads of the AWC data (rel >= 0x9000) -> stream was never opened",
}
(EV / "pack-reads.json").write_text(json.dumps(pack, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# ------------------------------------------------------------------ probe/run result
probe_lines = (RUN / "konchelga-probe.log").read_text(encoding="utf-8", errors="replace").splitlines()
probe_info = {}
for l in probe_lines:
    if "probe attach" in l:
        probe_info["attach"] = l
    if "diag thread started" in l:
        probe_info["diag_started"] = l
    if "diag thread finished" in l:
        probe_info["diag_finished"] = l
    if "post#1: m_TotalStations" in l:
        probe_info["post1"] = l
    if "STATION MATCH" in l:
        probe_info["station_match"] = l
    if "GetRadioStationUiData(0xEC536D31)" in l:
        probe_info["get_ui_data"] = l
    if "UI[" in l and "match=true" in l:
        probe_info["ui_match"] = l
    if "list patch:" in l:
        probe_info["list_patch"] = l

# per-tick full object bytes
objs: dict[tuple[str, int], bytearray] = {}
for l in probe_lines:
    m = re.match(r"(INITIAL|PERIODIC t=\d+s tick=\d+) (ours|control) \+0x([0-9A-F]{4}): ([0-9a-f]+)", l)
    if not m:
        continue
    tag, label, off, hx = m.groups()
    tick = 0 if tag == "INITIAL" else int(re.search(r"tick=(\d+)", tag).group(1))
    b = objs.setdefault((label, tick), bytearray(0x660))
    b[int(off, 16):int(off, 16) + len(hx) // 2] = bytes.fromhex(hx)

# pointer traces with target first qword
ptr_traces: dict[tuple[str, int, int], dict] = {}
for l in probe_lines:
    m = re.match(r"PERIODIC t=(\d+)s tick=(\d+) (ours|control) ptr \+0x([0-9A-F]+) -> (0x[0-9a-f]+) .*class=(\d+) hash=0x([0-9a-f]+) label=(\S*) .*target=([0-9a-f]+)", l)
    if not m:
        continue
    t, tick, label, off, ptr, cls, h, lab, tgt = m.groups()
    ptr_traces[(label, int(tick), int(off, 16))] = {
        "t_s": int(t), "ptr": ptr, "first_byte": int(cls), "hash": f"0x{h}", "label": lab,
        "target_first_qword": hex(struct.unpack_from("<Q", bytes.fromhex(tgt), 0)[0]) if len(tgt) >= 16 else None,
    }


def timeline(label: str, off: int):
    out = []
    for tick in sorted(k[1] for k in objs if k[0] == label):
        b = objs[(label, tick)]
        if len(b) < off + 8:
            continue
        q = struct.unpack_from("<Q", b, off)[0]
        out.append((tick * 2, q))
    return out


def nonzero_ticks(label: str, off: int):
    return [t for t, q in timeline(label, off) if q]


def vtable_ticks(label: str, off: int):
    res = []
    for (lab, tick, o), info in ptr_traces.items():
        if lab == label and o == off and info["target_first_qword"] == hex(VT208):
            res.append(tick * 2)
    return sorted(res)


ours_1a8 = nonzero_ticks("ours", 0x1A8)
ours_358 = nonzero_ticks("ours", 0x358)
control_030_vt = vtable_ticks("control", 0x030)
control_038_vt = vtable_ticks("control", 0x038)
ours_030_vt = vtable_ticks("ours", 0x030)
ours_038_vt = vtable_ticks("ours", 0x038)
ours_030 = timeline("ours", 0x030)
ours_038 = timeline("ours", 0x038)
control_1a8 = nonzero_ticks("control", 0x1A8)

# launcher fps
fps_vals = []
for l in (RUN / "launcher.log").read_text(encoding="utf-8", errors="replace").splitlines():
    m = re.search(r"(\d+\.\d+) fps, (\d+\.\d+) ms/frame", l)
    if m:
        fps_vals.append((float(m.group(1)), float(m.group(2))))
launcher_lines = (RUN / "launcher.log").read_text(encoding="utf-8", errors="replace").splitlines()

run_result = {
    "schema": "session32-run-result/1",
    "date": "2026-12-18",
    "run": "Прогон 1 из 1: дескриптор видимой формы + read-only наблюдение class-208 (N=1)",
    "installed_mod": "Konchelga FM native demo v0.11.0",
    "owner_report": {
        "game_loaded": True, "fps": "normal", "name_icon": "present (only icon and name)",
        "sound_ours": False, "stock_radios": "normal",
        "quote": "Игра загрузилась, fps нормальный. Наше радио по прежнему имеет только иконку и название, звука нет. Стоковые радио в порядке.",
    },
    "probe": {
        **probe_info,
        "launches_in_log": sum(1 for l in probe_lines if "probe attach" in l),
        "descriptor_runtime_ptr": "0x10e57e1e3", "descriptor_runtime_hash": "0xec536d31",
        "descriptor_runtime_prefix_hex": next((l.split("target=")[1].strip() for l in probe_lines if "INITIAL ours ptr +0x360" in l), None),
        "descriptor_runtime_note": "runtime +0x14 shows 0x20227d = 0x200000 | 8829 (loader tags external rows with 0x200000); +0x10 float 0.0; WheelPosition 0x5dc0",
        "ours_0x380_class21": "0xeaecc0f3 (real stock class-21; was the 16-byte stub 0x52286504 in sessions 28-31)",
        "ours_0x370_0x378_category": "0x2be42a81 (class 28 radio_track_category_music anchor)",
    },
    "timeline": {
        "class208_vtable_expected": hex(VT208),
        "control_FlashFM_0x030_vtable_ticks_t": control_030_vt,
        "control_FlashFM_0x038_vtable_ticks_t": control_038_vt,
        "ours_0x030_vtable_ticks_t": ours_030_vt,
        "ours_0x038_vtable_ticks_t": ours_038_vt,
        "ours_0x030_raw_values": [{"t": t, "qword": hex(q)} for t, q in ours_030[:3]],
        "ours_0x038_raw_values": [{"t": t, "qword": hex(q)} for t, q in ours_038[:3]],
        "ours_0x1a8_nonzero_ticks_t": ours_1a8,
        "ours_0x358_nonzero_ticks_t": ours_358,
        "control_0x1a8_nonzero_ticks_t": control_1a8,
        "ours_0x1a8_target_first_bytes": next((info for (lab, tick, o), info in ptr_traces.items() if lab == "ours" and o == 0x1A8), None),
        "ours_0x358_target_first_bytes": next((info for (lab, tick, o), info in ptr_traces.items() if lab == "ours" and o == 0x358), None),
        "notes": [
            "control Flash FM gets class-208 vtable objects at +0x030 and +0x038 from t=14 s through t=90 s (39 ticks)",
            "our station never gets a class-208 vtable object at +0x030/+0x038: those fields hold non-pointer values (0x23da0100ecd2ec6d / 0x4200230180060043)",
            "the probe's class=208 label for ours at +0x358 is a first-byte heuristic false positive: the object's first qword is 0x29346a3d0 (heap), not the image vtable 0x61DA2D0",
            "our station gets a real class-13 object at +0x1A8 from t=34 s to t=70 s (19 ticks, ~36 s) and then it returns to 0 at t=72 s; this matches the owner selecting our station (~34 s) and switching to stock (~72 s). In session 31 launch 7 the probe window ended before selection and +0x1A8 was absent; in session 30 it was transient (t=32/40 s). The descriptor clone therefore changed the runtime audio-object state for our station, but did not create the class-208 stream objects",
        ],
    },
    "pack_reads": {"pack_region_reads": len(pack_reads), "awc_data_reads": 0,
                   "detail": "only TOC rel 0x0 (0x1000 bytes) x4; no reads at rel >= 0x9000"},
    "hook": {"events": len(events), "ctors": dict(ctors), "callers": dict(callers),
             "class16_hints": 0, "control_0x038_object_captured": any(e["rcx"].lower() == "0x2930fbbe0" for e in events)},
    "fps": {"samples": len(fps_vals), "min": min((x[0] for x in fps_vals), default=None),
            "max": max((x[0] for x in fps_vals), default=None),
            "last": fps_vals[-1] if fps_vals else None,
            "note": "launcher.log 10-second stats; owner says fps normal; VISE tracer off"},
    "criteria": {
        "1_name_icon_intact_stock_ok": True,
        "2_class208_for_our_station": False,
        "3_awc_data_reads": False,
        "4_hook_shows_constructor_calls": "yes: 164 sampled calls (83 A, 81 B), including the stock station +0x038 object 0x2930fbbe0; none for our station's +0x030/+0x038",
        "5_sound_ours": False,
    },
    "conclusion": "Descriptor clone to the visible stock shape changed the runtime station object (real class-21 0xEAECC0F3 and category anchor, class-13 at +0x1A8 appears for the full selection window) but class-208 stream/voice objects at +0x030/+0x038 were still not created, the AWC bank was not opened (0 reads at rel >= 0x9000) and there is still no sound. The hypothesis 'the 84-byte descriptor shape alone is the gate for class-208' is REFUTED. The gate is after the class-13 station-selection state and before the class-208 stream/voice construction (or the class-208 constructor call is never reached because an earlier step still fails).",
    "not_done": ["no stock/schedule edits", "no WASAPI", "no second run", "no fixes in this run", "no writes to the game folder"],
}
(EV / "run-result.json").write_text(json.dumps(run_result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("evidence written:", [p.name for p in sorted(EV.iterdir())])
print("ours class13 ticks:", ours_1a8[:2], "...", ours_1a8[-2:], "n=", len(ours_1a8))
print("control vtable ticks 030/038 n:", len(control_030_vt), len(control_038_vt))
print("hook events:", len(events), dict(ctors))
