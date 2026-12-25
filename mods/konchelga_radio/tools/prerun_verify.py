#!/usr/bin/env python3
"""MANDATORY pre-run verification gate (session 45).

Run BEFORE asking the owner for any game run. Catches the class of errors that
wasted runs 9/10 (hook prologue mismatch, wrong arg counts, data-build drift).
FAIL (nonzero exit) means: do NOT run the game; fix first.

Checks:
  A. Hook prologues: read the ACTUAL game exe bytes at each hooked RVA (PE
     RVA->file offset) and compare to the expected arrays in the hooks C source.
     Also flag any expected array shorter than its declared length (tail zeros).
  B. Hook signatures: detour call arity vs the known RE signature table.
  C. Data build (built music_common): class-14 registration, class-30 present,
     slot redirection, our tracklist form, 4-byte alignment.

Usage:
  python prerun_verify.py --exe <game_scarlett_master.exe> \
      --hooks ../vise/konchelga_runtime_hooks.c \
      --music <built music_common.dat86.rel> [--report work/prerun/report.json]
"""
from __future__ import annotations
import argparse, importlib.util, json, re, struct, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Known RE signatures (arg count) for the hooked RVAs. Source: SESSION42_RESEARCH.
SIGNATURES = {
    0x242EA80: ("class14_walk", 2),      # (runtime_manager, class14_list)
    0x14D88E0: ("wrapper_register_tl", 6),
    0x14D8AB0: ("wrapper_add_item", 6),
    0x1CB250:  ("category_select", 1),
    0x1CB460:  ("program_select", 3),
    0x245F090: ("wrapper_enum", 2),
    0x1D29560: ("tracklist_enum", 2),
    # Session 47 (run 12): stream start path observers (session 48: hot per-station
    # hooks 0x2199C0/0x4F22990 removed - they caused ~1 fps in run 13)
    0x245E150: ("stream_pick", 2),       # (station, out)
    0x11B0A90: ("stream_setup", 3),      # (obj, station, out)
    # Session 51 (run 15): category availability + weighted list builder (cold path)
    0x1CB9C0:  ("category_avail", 2),    # (station, entry {cat ptr, store})
    0x1CB630:  ("weighted_list", 3),     # (station, program, out_list)
    # Session 52 (run 16): weighted track selection inside a wrapper (cold path)
    0x1140970: ("track_select", 4),      # (station, out, category, entries)
    # Session 57 (run 19): class-32 rejection path (low-frequency, read-only)
    0x127320:  ("kill", 2),              # (obj, reason)
    0x126F60:  ("state5_eval", 1),       # (obj) -> 0 keep, 1 kill(7), 2 kill(5)
    0x4FC4550: ("duration", 1),          # (obj) -> double
    0x51D3B90: ("position", 1),          # (obj) -> double
    # Session 64 (run 22): stream readiness score. Session 66 (run 23): the real signature is EIGHT args
    # (rcx=obj, edx=id, r8=&provider_slot, r9=flag, stack: double, u32, u32, ptr) — see SESSION66_STREAM_RE.md.
    # Hooks v0.5.4 hooked it as 1-arg (detour16 dropped the 4 stack args) -> global music silence in runs 22/23.
    # Hooks rolled back to v0.5.3 (16 hooks, no stream_ready). Keep the true arity here for any future hook.
    0x245BA80: ("stream_ready", 8),
    # Session 95/96: provider pool-slot destructor and monotonic state writer (both read-only observers).
    0x4DDE700: ("release_eval", 2),      # (provider, pool)
    0x11B0BC0: ("state_wr", 2),          # (obj, state) - 9-byte body + 7 int3 padding
    # Session 97: music bundle parent provider deleting destructor (read-only observer: caller + stack).
    0x18350:   ("bundle_dtor", 2),       # (provider, delete_flag)
    # Session 98: provider state setter (read-only observer: old/new state + caller RVA).
    0x4DE1600: ("state_set", 2),         # (provider, state)
    # Session 104: voice start FUN_14007fc70(voice) (virtual vtable 0x65F4F10[0]; 1 arg rcx=voice).
    0x7FC70:   ("voice_start", 1),
    # Session 108: voice-handle v writer FUN_140035c50(mgr,h,param_3,param_4) (cold, 4 args).
    0x35C50:   ("v_writer", 4),
    # Session 121 (hooks v0.13.0): read-only race-chain observers.
    0x808300:  ("resched", 4),           # (station, stream, double xmm2, double xmm3)
    0x807870:  ("sched_fire", 2),        # (station, double xmm1)
    0x1733E70: ("commit", 1),            # (stream) history commit wrapper
    0x245E880: ("seq_pick", 3),          # (station, out_pair, cat_ptr_ptr)
}
OUR_STATION = 0xEC536D31; OUR_TL = 0x0F1BFFD1
OUR_TRACK1 = 0x29C9079D; OUR_TRACK2 = 0x8F405242
CLASS14 = 0x14DA885C; CLASS30 = 0x230ACF1D; MUSIC_CAT = 0x2BE42A81
OUR_CLASS30 = 0xEB1CEDD0; OUR_CLASS31 = 0x08316417


def pe_rva_to_offset(data: bytes, rva: int):
    e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
    assert data[e_lfanew:e_lfanew+4] == b"PE\x00\x00", "not a PE image"
    coff = e_lfanew + 4
    nsec = struct.unpack_from("<H", data, coff + 2)[0]
    opt_size = struct.unpack_from("<H", data, coff + 16)[0]
    opt = coff + 20
    magic = struct.unpack_from("<H", data, opt)[0]
    if magic != 0x20B:
        raise SystemExit(f"expected PE32+ (0x20B), got 0x{magic:x}")
    sec = opt + opt_size
    for i in range(nsec):
        s = sec + i * 40
        vsize = struct.unpack_from("<I", data, s + 8)[0]
        vaddr = struct.unpack_from("<I", data, s + 12)[0]
        rawsize = struct.unpack_from("<I", data, s + 16)[0]
        rawptr = struct.unpack_from("<I", data, s + 20)[0]
        if vaddr <= rva < vaddr + max(vsize, rawsize):
            return rawptr + (rva - vaddr)
    return None


def parse_hooks(src: str):
    # Session 108: 5-digit RVAs (0x7FC70 voice_start, 0x35C50 v_writer) must be checked too.
    rvas = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{5,8})ull", src.split("kRva[")[1].split("};")[0])]
    exps = {}
    for m in re.finditer(r"kExp(\d+)\[(\d+)\]\s*=\s*\{([^}]*)\}", src):
        idx, decl = int(m.group(1)), int(m.group(2))
        vals = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", m.group(3))]
        exps[idx] = (decl, vals)
    lens = re.findall(r"d\.expected_len\s*=\s*(\d+)u", src)
    default_len = int(lens[0]) if lens else 16
    # Session 108 (v0.12.0): per-hook expected length (detour21 uses a 21-byte prologue).
    lm = re.search(r"kExpectedLen\s*\[[^\]]*\]\s*=\s*\{([^}]*)\}", src)
    per_len = [int(x, 0) for x in re.findall(r"\b(\d+)\b", lm.group(1))] if lm else []
    return rvas, exps, default_len, per_len


def check_hooks(exe: Path, hooks: Path, report: dict):
    data = exe.read_bytes(); src = hooks.read_text(encoding="utf-8", errors="replace")
    rvas, exps, explen, per_len = parse_hooks(src)
    ok = True
    for i, rva in enumerate(rvas):
        elen = per_len[i] if i < len(per_len) else explen
        decl, vals = exps.get(i, (elen, []))
        off = pe_rva_to_offset(data, rva)
        actual = list(data[off:off+elen]) if off is not None else []
        filled = len(vals)
        match = (filled >= elen) and (vals[:elen] == actual) and len(actual) == elen
        short = filled < decl
        name, arity = SIGNATURES.get(rva, ("?", 0))
        report["hooks"].append({"rva": f"0x{rva:x}", "name": name, "declared": decl,
            "filled": filled, "expected_len": elen, "short_array": short,
            "exe_bytes": " ".join(f"{b:02x}" for b in actual),
            "expected_bytes": " ".join(f"{b:02x}" for b in vals[:elen]),
            "match": match})
        if not match or short:
            ok = False
    # arity check: detourN must call orig with the RE arg count
    for rva, (name, arity) in SIGNATURES.items():
        if rva in rvas:
            i = rvas.index(rva)
            dm = re.search(r"detour%d\b[^{]*\{.*?g_orig\[%d\];\s*(?:uint64_t|double) r = orig\(([^)]*)\)" % (i, i), src, re.S)
            if dm:
                nargs = len([a for a in dm.group(1).split(",") if a.strip()])
                if nargs != arity:
                    report["arity_errors"].append({"rva": f"0x{rva:x}", "name": name,
                        "expected_args": arity, "detour_calls_orig_with": nargs})
                    ok = False
    # Session 67 (D1): arity by CALL-SITE / callee body (tools/arity_check.py). A detour that
    # declares fewer args than the callee reads from the incoming stack area drops arguments and
    # breaks the game (v0.5.4 stream_ready: 1 vs 8 -> runs 22/23). Gate rule: declared >= callee est.
    try:
        spec = importlib.util.spec_from_file_location("arity_check", HERE / "arity_check.py")
        ac = importlib.util.module_from_spec(spec); sys.modules["arity_check"] = ac; spec.loader.exec_module(ac)
        pe = ac.PE(exe)
        report["arity_callsites"] = []
        for h in ac.parse_hooks(hooks):
            res = ac.check_rva(pe, h["rva"], h["declared_args"])
            report["arity_callsites"].append({
                "idx": h["idx"], "name": h["name"], "rva": res["rva"],
                "declared_args": h["declared_args"], "est_args_by_callee": res["est_args_by_callee"],
                "call_sites": res["call_sites"],
                "call_site_stack_upper_max": res["call_site_stack_upper_max"],
                "gate_ok": res["gate_ok"], "gate_note": res.get("gate_note", "")})
            if not res["gate_ok"]:
                report["arity_errors"].append({"rva": res["rva"], "name": h["name"],
                    "declared_args": h["declared_args"], "est_args_by_callee": res["est_args_by_callee"],
                    "source": "call-site/callee-body"})
                ok = False
        # calibration: the known 8-arg stream_ready (0x245BA80) must still measure 8
        cal = ac.check_rva(pe, 0x245BA80)
        report["arity_calibration_stream_ready"] = {
            "rva": "0x245ba80", "est_args_by_callee": cal["est_args_by_callee"],
            "call_sites": cal["call_sites"], "expected": 8,
            "ok": cal["est_args_by_callee"] == 8}
        if cal["est_args_by_callee"] != 8:
            report["arity_errors"].append({"rva": "0x245ba80", "name": "stream_ready",
                "expected_args": 8, "est_args_by_callee": cal["est_args_by_callee"],
                "source": "calibration"})
            ok = False
    except Exception as e:  # noqa: BLE001
        report["arity_errors"].append({"source": "arity_check", "error": str(e)})
        ok = False
    return ok


PROFILES = {
    # profile: dict(rtt_key, container, wave, sref_row, leaf, leaf_kind, desc)
    "v28": dict(rtt_key=0x1B65, container=0x819ECF49, wave=0x4FA36BB9, sref_row=198193,
                leaf=0x3A80D69F, leaf_kind=2,
                desc="v0.27/v0.28: entry0 = our chain -> stock good_4_u bank"),
    "v29": dict(rtt_key=0x03EB, container=0xCD340973, wave=0xD7082B91, sref_row=198193,
                leaf=0x3A80D69F, leaf_kind=2,
                desc="v0.29: entry0 = our chain -> our konchelga_fm bank"),
    # Session 67: v0.30.0 = v0.28.0 with ONE 4-byte change: class-8 0x852BF263 +0x15..+0x18
    # 198193 -> 177968 (stock good_4_u sref row). The leaf becomes the STOCK leaf 0x915CB173
    # (byte-identical to our old leaf 0x3A80D69F); container/wave/RTT key stay good_4_u.
    "v30": dict(rtt_key=0x1B65, container=0x819ECF49, wave=0x4FA36BB9, sref_row=177968,
                leaf=0x915CB173, leaf_kind=2,
                desc="v0.30: class-8 sref row -> stock good_4_u row 177968 (H-ID2 test)"),
    # Session 68: v0.31.0 = v0.30.0 + 1 byte: class-8 0x852BF263 +0x0F duration 169591 -> 169590;
    # the class-8 becomes byte-identical (25/25) to stock good_4_u 0x124EE6F9.
    "v31": dict(rtt_key=0x1B65, container=0x819ECF49, wave=0x4FA36BB9, sref_row=177968,
                leaf=0x915CB173, leaf_kind=2, class8_duration_ms=169590, class8_identical_good4u=True,
                desc="v0.31: class-8 duration 169590 -> byte-identical to stock good_4_u"),
    # Session 87: v0.35.0 (and v0.37.0, which only appends a pre-index name) use RTT key
    # 0x03EB and our leaf already references the not-yet-registered container key
    # 0x4309E344. Earlier profiles describe older chains; this one checks the actual
    # v0.35/v0.37 read-back without weakening the other gates.
    "v37": dict(rtt_key=0x03EB, container=0x4309E344, wave=0xD7082B91, sref_row=198193,
                leaf=0x3A80D69F, leaf_kind=2, class8_duration_ms=196341,
                desc="v0.35/v0.37: our leaf -> container 0x4309e344 (id 4990 in table1)"),
    # Session 104 run52: dbg-TL1 staging is v0.40.0 with OUR TL count 2 -> 1 (only our
    # track 0x29C9079D; stock 2 PHONES row cleared + relocation dropped). Not a fix.
    "dbg-tl1": dict(rtt_key=0x03EB, container=0x4309E344, wave=0xD7082B91, sref_row=198193,
                    leaf=0x3A80D69F, leaf_kind=2, class8_duration_ms=196341,
                    tl_count=1, tl_rows=[98219], tl_hashes=["0x29c9079d"], tl_row1_cleared=True,
                    desc="run52 dbg-TL1: our TL count 2 -> 1, only our track (stock 2 PHONES row removed)"),
    # Session 110 run56: v0.42.0 = v0.41.0 + own program (all 19 class-16 slots -> our TL row 98221,
    # all 10 category pairs -> (music row 178, music wrapper row 10361)) + second track rayskiye in TL
    # (row 98220, class-15 0x8f405242) + table1 4992 names (0x7ca79c8f) + BankSizes 6754800/4768224
    # + both AWC rebuilt from Opus CBR 256k/20 ms (640 B payload).
    "v42": dict(rtt_key=0x03EB, container=0x4309E344, wave=0xD7082B91, sref_row=198193,
                leaf=0x3A80D69F, leaf_kind=2, class8_duration_ms=196341,
                tl_count=2, tl_rows=[98219, 98220], tl_hashes=["0x29c9079d", "0x8f405242"],
                all_slots_row=98221, all_pairs=[178, 10361],
                rayskiye_leaf=dict(hash=0x70AF47E1, container=0x7CA79C8F, wave=0x08DE8DA2, sref_row=198194, kind=2),
                bank_sizes={"0x4309e344": 6754800, "0x7ca79c8f": 4768224},
                table1_count=4992,
                desc="run56 v0.42.0: music-only program (19 slots/10 pairs), TL [budu, rayskiye], CBR 256k, table1 4992"),
    # Session 111 run57: v0.43.0 = v0.42.0 + RE-proven scheduler fix (cls16 +0x18 -> new class-30
    # 0xEB1CEDD0 -> new class-31 0x08316417 with only music cat row 178 and 1.0f weight subref),
    # rayskiye AWC moved into flash_fm.rpf (container key 0x5ad782c9 in leaf/table1/BankSizes),
    # packlist override dropped, loudness normalized to stock median (-10.3 LUFS).
    "v43": dict(rtt_key=0x03EB, container=0x4309E344, wave=0xD7082B91, sref_row=198193,
                leaf=0x3A80D69F, leaf_kind=2, class8_duration_ms=196341,
                tl_count=2, tl_rows=[98219, 98220], tl_hashes=["0x29c9079d", "0x8f405242"],
                all_slots_row=98221, all_pairs=[178, 10361],
                cls30_hash=OUR_CLASS30, cls31_hash=OUR_CLASS31,
                rayskiye_leaf=dict(hash=0x70AF47E1, container=0x5AD782C9, wave=0x08DE8DA2, sref_row=198194, kind=2),
                bank_sizes={"0x4309e344": 6754800, "0x5ad782c9": 4768224},
                table1_count=4992,
                table1_name4991=r"Core.RadioStation.flash_fm\rayskiye_tsvety",
                forbid_old_ray_container=0x7CA79C8F,
                desc="run57 v0.43.0: cls16+0x18 -> own class-30 -> own music-only class-31; rayskiye in flash_fm 0x5ad782c9"),
    # Session 112 run58: v0.44.0 = v0.43.0 with ONE data-only change: sounds_common ext_rel gets
    # the 3 missing u32 file offsets for rayskiye's pair (class-8 0xD1449318 +0x15 -> 0x922EBA,
    # leaf 0x70AF47E1 +13/+17 -> 0x922ECB/0x922ECF). Run 57 proved their absence left runtime
    # class-8 +0x15 = raw sref row 198194 (unrelocated), failing store-0 lookup (cnt 112077) and
    # producing provider NULL -> kill reason=2. Count 363165 -> 363168 (+12 B); rest byte-identical.
    "v44": dict(rtt_key=0x03EB, container=0x4309E344, wave=0xD7082B91, sref_row=198193,
                leaf=0x3A80D69F, leaf_kind=2, class8_duration_ms=196341,
                tl_count=2, tl_rows=[98219, 98220], tl_hashes=["0x29c9079d", "0x8f405242"],
                all_slots_row=98221, all_pairs=[178, 10361],
                cls30_hash=OUR_CLASS30, cls31_hash=OUR_CLASS31,
                rayskiye_leaf=dict(hash=0x70AF47E1, container=0x5AD782C9, wave=0x08DE8DA2, sref_row=198194, kind=2),
                bank_sizes={"0x4309e344": 6754800, "0x5ad782c9": 4768224},
                table1_count=4992,
                table1_name4991=r"Core.RadioStation.flash_fm\rayskiye_tsvety",
                forbid_old_ray_container=0x7CA79C8F,
                sounds_ext_rel=dict(n_rel=363168, rayskiye_offsets=[0x922EBA, 0x922ECB, 0x922ECF],
                                    budu_offsets=[0x922E8C, 0x922E9D, 0x922EA1],
                                    sref_count=198195, data_len=0x922ECB),
                desc="run58 v0.44.0: v0.43.0 + rayskiye 3 missing sounds_common ext_rel entries fixed"),
    # Session 113 run59: v0.45.0 = v0.44.0 + the three fixes the owner explicitly asked for together:
    #   D72: sounds_common section 1 (leaf.bank container relocation file offsets) appends 0x922EC0
    #        (rayskiye leaf 0x70AF47E1 +2, container key 0x5AD782C9 -> bank id 4991 = 0x137F); count
    #        51814 -> 51815 (+4 B), all existing bank ids 0..4990 unchanged, ext_rel stays 363168.
    #   D73: our own class-16 0xEC536D31 10 category pairs become (178, 10485): second element is
    #        stock silent class-22 0xE8110925 (sound ref 0xE38FCF16 via ext row 9862, all handle slots
    #        0xFFFFFFFF, clock offset +0x1C = 0 ms). Stock Flash FM objects are untouched.
    #   D26: rayskiye trackid 1005 (RTT 0x0A554F83 +16 and rayskiye AWC MK_TRACKID float 1005.0; budu
    #        stays 1003 / 1003.0); all 13 locales have trackid.zldbmt.json (all 1703 stock labels
    #        kept + 4 new label keys = 1707) and global.zldbmt.json carrying the 4 new keys too.
    "v45": dict(rtt_key=0x03EB, container=0x4309E344, wave=0xD7082B91, sref_row=198193,
                leaf=0x3A80D69F, leaf_kind=2, class8_duration_ms=196341,
                tl_count=2, tl_rows=[98219, 98220], tl_hashes=["0x29c9079d", "0x8f405242"],
                all_slots_row=98221, all_pairs=[178, 10485],
                cls30_hash=OUR_CLASS30, cls31_hash=OUR_CLASS31,
                rayskiye_leaf=dict(hash=0x70AF47E1, container=0x5AD782C9, wave=0x08DE8DA2, sref_row=198194, kind=2),
                bank_sizes={"0x4309e344": 6754800, "0x5ad782c9": 4768224},
                table1_count=4992,
                table1_name4991=r"Core.RadioStation.flash_fm\rayskiye_tsvety",
                forbid_old_ray_container=0x7CA79C8F,
                sounds_ext_rel=dict(n_rel=363168, rayskiye_offsets=[0x922EBA, 0x922ECB, 0x922ECF],
                                    budu_offsets=[0x922E8C, 0x922E9D, 0x922EA1],
                                    sref_count=198195, data_len=0x922ECB),
                pair_second_rows_relocated=True,
                silent_cat_check=dict(row=10485, hash=0xE8110925, kind=4, cls=22, sound=0xE38FCF16),
                rayskiye_rtt=dict(hash=0x0A554F83, key=0x3ED, ms_pos=1),
                awc_trackids={"budu_tvoim_pesikom.awc": 1003.0, "rayskiye_tsvety.awc": 1005.0},
                sounds_section1=dict(count=51815, last_offset=0x922EC0, ray_key=0x5AD782C9,
                                     ray_id=4991, budu_key=0x4309E344, budu_id=4990, distinct_ids=4992),
                trackid_labels=True,
                desc="run59 v0.45.0: D72 sec1 0x922EC0 -> id 4991; D73 silent class-22 0xE8110925 pairs; D26 trackid 1003/1005 labels"),
    # Session 116 run60: v0.46.0 = v0.45.0 + third track beamer_boy + flags_byte=3 (live entry, cyclic
    # playlist 1 budu -> 2 rayskiye -> 3 beamer). music: TL count 2 -> 3 (row3 +0x54 = ext 98228 ->
    # class-15 0x2852675A), new title 0xB417AB3E, class-7 tags 0xE53E38CB (rayskiye; ext 98213 repointed
    # from shared 0x2EEBD017) and 0x95E3B5A7 (beamer; ext 98227), RTT_575808A4 0xC5EC0C89 {1,1,1006},
    # RTB_575808A4 0x6CA04A1D (7 cue entries), flags_byte +0x184 2 -> 3. sounds: appended class-8
    # 0x575808A4 (180094 ms, sref 198195) + leaf 0x42B453EF (container 0xB1FA7D86, wave 0x1C520DDD),
    # sref 198195 -> 198196, section1 +0x922EEE (count 51815 -> 51816 -> bank id 4992), ext_rel
    # +0x922EE8/0x922EF9/0x922EFD (363168 -> 363171), table1 count 4992 -> 4993 (+ beamer name).
    # BankSizes +row 0xB1FA7D86 (6195696, +24 B); AWC beamer_boy.awc MK_TRACKID 1006.0; 13 locales
    # trackid 1707 -> 1709 keys (+ 1006S/1006A) and global title 0xB417AB3E='Beamer Boy'.
    "v46": dict(rtt_key=0x03EB, container=0x4309E344, wave=0xD7082B91, sref_row=198193,
                leaf=0x3A80D69F, leaf_kind=2, class8_duration_ms=196341,
                tl_count=3, tl_rows=[98219, 98220, 98228],
                tl_hashes=["0x29c9079d", "0x8f405242", "0x2852675a"],
                all_slots_row=98221, all_pairs=[178, 10485],
                cls30_hash=OUR_CLASS30, cls31_hash=OUR_CLASS31,
                rayskiye_leaf=dict(hash=0x70AF47E1, container=0x5AD782C9, wave=0x08DE8DA2, sref_row=198194, kind=2),
                beamer_leaf=dict(hash=0x42B453EF, container=0xB1FA7D86, wave=0x1C520DDD, sref_row=198195, kind=2,
                                 duration=180094),
                bank_sizes={"0x4309e344": 6754800, "0x5ad782c9": 4768224, "0xb1fa7d86": 6195696},
                table1_count=4993,
                table1_name4991=r"Core.RadioStation.flash_fm\rayskiye_tsvety",
                table1_name4992=r"Core.RadioStation.flash_fm\beamer_boy",
                forbid_old_ray_container=0x7CA79C8F,
                sounds_ext_rel=dict(n_rel=363171, rayskiye_offsets=[0x922EBA, 0x922ECB, 0x922ECF],
                                    budu_offsets=[0x922E8C, 0x922E9D, 0x922EA1],
                                    beamer_offsets=[0x922EE8, 0x922EF9, 0x922EFD],
                                    sref_count=198196, data_len=0x922EF9),
                pair_second_rows_relocated=True,
                silent_cat_check=dict(row=10485, hash=0xE8110925, kind=4, cls=22, sound=0xE38FCF16),
                rayskiye_rtt=dict(hash=0x0A554F83, key=0x3ED, ms_pos=1),
                beamer_rtt=dict(hash=0xC5EC0C89, key=0x3EE, ms_pos=1),
                awc_trackids={"budu_tvoim_pesikom.awc": 1003.0, "rayskiye_tsvety.awc": 1005.0,
                              "beamer_boy.awc": 1006.0},
                sounds_section1=dict(count=51816, last_offset=0x922EEE, ray_key=0x5AD782C9, ray_id=4991,
                                     budu_key=0x4309E344, budu_id=4990, beamer_key=0xB1FA7D86,
                                     beamer_id=4992, distinct_ids=4993),
                flags_byte=3,
                title_tags={0x7D90A808: 0x2EEBD017, 0x3AB8B6E1: 0xE53E38CB, 0xB417AB3E: 0x95E3B5A7},
                class12_hashes=(0x7D90A808, 0x3AB8B6E1, 0xB417AB3E),
                trackid_labels=dict(trackid_keys=1709,
                                    labels={"0x6AFEAE2D": "0x7D90A808", "0xF0FBBA4D": "0x2EEBD017",
                                            "0x6EA6EDA0": "0x3AB8B6E1", "0xAEAAED9F": "0x2EEBD017",
                                            "0x3A9C04A7": "0xB417AB3E", "0x479B9EAA": "0x2EEBD017"},
                                    title_text={"0xB417AB3E": "Beamer Boy"}),
                desc="run60 v0.46.0: 3 tracks (beamer_boy 1006), tags split, flags_byte=3, table1 4993, bank 0xb1fa7d86"),
    # Session 117 run61: v0.47.0 = v0.46.0 (POSHLAYA MOLLY 0xEC536D31 + TL 0x0F1BFFD1 byte-identical) +
    # second station MOBLAND (radio_mobland 0x657C50D8, TL 0x45E3F4FD, WheelPosition 25000, flags_byte=3,
    # 3 tracks: starburster 1008, foggy_dew 1010, lust_for_life 1012; 3 distinct artist tags). Class-14
    # 142 -> 143 refs (entry 142 -> ext row 98242); +14 ext rows 98229..98242; music ext_rel 599176;
    # sounds 3 pairs (class-8 + leaf), sref 198199, sec1 51819 (bank ids 4993/4994/4995), ext_rel 363180,
    # table1 4996; BankSizes 3 rows (5958..5960 -> count 5961); ZMT 26 items, Mobland icon, 13 locales
    # trackid 1715 / global 36909 keys.
    "v47": dict(rtt_key=0x03EB, container=0x4309E344, wave=0xD7082B91, sref_row=198193,
                leaf=0x3A80D69F, leaf_kind=2, class8_duration_ms=196341,
                class14_count=143,
                tl_count=3, tl_rows=[98219, 98220, 98228],
                tl_hashes=["0x29c9079d", "0x8f405242", "0x2852675a"],
                all_slots_row=98221, all_pairs=[178, 10485],
                cls30_hash=OUR_CLASS30, cls31_hash=OUR_CLASS31,
                rayskiye_leaf=dict(hash=0x70AF47E1, container=0x5AD782C9, wave=0x08DE8DA2, sref_row=198194, kind=2),
                beamer_leaf=dict(hash=0x42B453EF, container=0xB1FA7D86, wave=0x1C520DDD, sref_row=198195, kind=2,
                                 duration=180094),
                bank_sizes={"0x4309e344": 6754800, "0x5ad782c9": 4768224, "0xb1fa7d86": 6195696,
                            "0xba0e6c42": 9112064, "0xfea5f498": 6603248, "0x4a1b5bc6": 10326544},
                table1_count=4996,
                table1_name4991=r"Core.RadioStation.flash_fm\rayskiye_tsvety",
                table1_name4992=r"Core.RadioStation.flash_fm\beamer_boy",
                table1_names=[(4993, r"Core.RadioStation.flash_fm\mobland_starburster"),
                              (4994, r"Core.RadioStation.flash_fm\mobland_foggy_dew"),
                              (4995, r"Core.RadioStation.flash_fm\mobland_lust_for_life")],
                forbid_old_ray_container=0x7CA79C8F,
                sounds_ext_rel=dict(n_rel=363180, rayskiye_offsets=[0x922EBA, 0x922ECB, 0x922ECF],
                                    budu_offsets=[0x922E8C, 0x922E9D, 0x922EA1],
                                    beamer_offsets=[0x922EE8, 0x922EF9, 0x922EFD],
                                    mobland_offsets=[0x922F16, 0x922F27, 0x922F2B,
                                                     0x922F44, 0x922F55, 0x922F59,
                                                     0x922F72, 0x922F83, 0x922F87],
                                    sref_count=198199, data_len=0x922F83),
                pair_second_rows_relocated=True,
                silent_cat_check=dict(row=10485, hash=0xE8110925, kind=4, cls=22, sound=0xE38FCF16),
                rayskiye_rtt=dict(hash=0x0A554F83, key=0x3ED, ms_pos=1),
                beamer_rtt=dict(hash=0xC5EC0C89, key=0x3EE, ms_pos=1),
                awc_trackids={"budu_tvoim_pesikom.awc": 1003.0, "rayskiye_tsvety.awc": 1005.0,
                              "beamer_boy.awc": 1006.0, "mobland_starburster.awc": 1008.0,
                              "mobland_foggy_dew.awc": 1010.0, "mobland_lust_for_life.awc": 1012.0},
                awc_sha256_sizes={
                    "beamer_boy.awc": ("e4dc94a78af04b97e13988cc9c0c4df24940bb061844e0fa8a9ddc568393c519", 6195696),
                    "mobland_starburster.awc": ("7d3f63ba20bf88fa5d97bbac81c7c4db789a142035c93f3bae343551ed58bbee", 9112064),
                    "mobland_foggy_dew.awc": ("15ac058af16d3756fcc2366ac5eaf9ead826e9ab1257f527c0700a108c87a64e", 6603248),
                    "mobland_lust_for_life.awc": ("6ff7e4a8e903ea2f3d618a6eb54a84fced7cf1d89e65cd658c2b76db01e76f6c", 10326544),
                },
                sounds_section1=dict(count=51819, last_offset=0x922F78, ray_key=0x5AD782C9, ray_id=4991,
                                     budu_key=0x4309E344, budu_id=4990, beamer_key=0xB1FA7D86,
                                     beamer_id=4992, distinct_ids=4996,
                                     extra_bank_ids={"0xba0e6c42": 4993, "0xfea5f498": 4994, "0x4a1b5bc6": 4995}),
                flags_byte=3,
                title_tags={0x7D90A808: 0x2EEBD017, 0x3AB8B6E1: 0xE53E38CB, 0xB417AB3E: 0x95E3B5A7,
                            0xD6B3D465: 0x3257A260, 0xB392D9E4: 0xD8C0DBF3, 0x77699C8A: 0xB1E2A0F4},
                class12_hashes=(0x7D90A808, 0x3AB8B6E1, 0xB417AB3E, 0xD6B3D465, 0xB392D9E4, 0x77699C8A),
                trackid_labels=dict(trackid_keys=1715,
                                    global_keys={"american": 36909, "brazilian": 36850, "chinesesimp": 36909,
                                                 "chinesetrad": 36735, "french": 36655, "german": 36729,
                                                 "italian": 36254, "japanese": 36849, "korean": 36838,
                                                 "mexican": 36847, "polish": 36684, "russian": 36228,
                                                 "spanish": 36732},
                                    labels={"0x6AFEAE2D": "0x7D90A808", "0xF0FBBA4D": "0x2EEBD017",
                                            "0x6EA6EDA0": "0x3AB8B6E1", "0xAEAAED9F": "0x2EEBD017",
                                            "0x3A9C04A7": "0xB417AB3E", "0x479B9EAA": "0x2EEBD017",
                                            "0x8B7D242C": "0xD6B3D465", "0x6D26F1BF": "0xB392D9E4",
                                            "0xB043F5B8": "0x77699C8A"},
                                    title_text={"0xB417AB3E": "Beamer Boy", "0xD6B3D465": "Starburster",
                                                "0xB392D9E4": "The Foggy Dew",
                                                "0x77699C8A": "Lust for Life (The Prodigy Remix)"},
                                    exact_labels={"0x8B7D242C": "Starburster", "0x09C2A04D": "Fontaines D.C.",
                                                  "0x6D26F1BF": "The Foggy Dew", "0xDDC652DC": "The Young Dubliners",
                                                  "0xB043F5B8": "Lust for Life (The Prodigy Remix)",
                                                  "0x02B41A77": "Iggy Pop"},
                                    global_exact={"0x657C50D8": "MOBLAND", "0xEC536D31": "POSHLAYA MOLLY"}),
                mobland_station=dict(
                    class14=dict(count=143, size=580, st1_row=98222, mob_row=98242),
                    station=dict(hash=0x657C50D8, size=408, hash_field=0x657C50D8, wheel_pos=25000,
                                 ext30_row=98224, cls30_hash=OUR_CLASS30, tag_depth=6, slots=19,
                                 slot_tl_row=98241, npairs=10, pair=(178, 10485), flags_byte=3),
                    tl=dict(hash=0x45E3F4FD, size=200, count=3, rows=[98238, 98239, 98240],
                            track_hashes=[0x034A3480, 0x61C25322, 0x727BC545],
                            station_hash=0x657C50D8, wheel_pos=25000, self_row=98241, cat_row=98218),
                    tracks=[
                        dict(track=0x034A3480, sound=0x1CC30012, title=0xD6B3D465, tag=0x3257A260,
                             tag_text="FONTAINES D.C.", tag_row=98235, title_row=98232, sound_row=98229,
                             rtt=0x31E8B647, rtb=0xD7E1440A, trackid=1008,
                             cue=[[2661, 32], [38141, 80], [83293, 32], [118774, 112], [181968, 16], [200049, 113], [263827, 2]],
                             sound_dur_ms=264824, sref_row=198196, leaf=0xE7003B03,
                             container=0xBA0E6C42, wave=0xF324B741, bank_id=4993,
                             sec1_file_off=0x922F1C,
                             ext_rel_offsets=[0x922F16, 0x922F27, 0x922F2B]),
                        dict(track=0x61C25322, sound=0xEDF1E44E, title=0xB392D9E4, tag=0xD8C0DBF3,
                             tag_text="THE YOUNG DUBLINERS", tag_row=98236, title_row=98233, sound_row=98230,
                             rtt=0x8E9BBC0B, rtb=0xA491877E, trackid=1010,
                             cue=[[1928, 32], [27640, 80], [60361, 32], [86073, 112], [131869, 16], [144972, 113], [191191, 2]],
                             sound_dur_ms=191913, sref_row=198197, leaf=0x188EF379,
                             container=0xFEA5F498, wave=0x81CC3168, bank_id=4994,
                             sec1_file_off=0x922F4A,
                             ext_rel_offsets=[0x922F44, 0x922F55, 0x922F59]),
                        dict(track=0x727BC545, sound=0x62064363, title=0x77699C8A, tag=0xB1E2A0F4,
                             tag_text="IGGY POP", tag_row=98237, title_row=98234, sound_row=98231,
                             rtt=0xA1EF0D48, rtb=0xD3950662, trackid=1012,
                             cue=[[3016, 32], [43227, 80], [94401, 32], [134614, 112], [206236, 16], [226728, 113], [299012, 2]],
                             sound_dur_ms=300141, sref_row=198198, leaf=0xCFBFD04D,
                             container=0x4A1B5BC6, wave=0x2917F141, bank_id=4995,
                             sec1_file_off=0x922F78,
                             ext_rel_offsets=[0x922F72, 0x922F83, 0x922F87]),
                    ],
                ),
                packaging=dict(
                    version="0.47.0", manifest_files=38,
                    zmt_size=2432, zmt_sha256="5a207de23cc5d6a275e492599eac05d439a41e97fceca5bf24b26f9d73a4a8c7",
                    icon_mob_sha256="9dfee776f83812cdca48313d91fc301a8f0730bcb689e75c2f9c67220abb2d01",
                    icon_st1_sha256="358dbb2867f1cafe1e9e0b26fad14c3f3b3635a56bc43dd1b5793512695d8c92",
                ),
                desc="run61 v0.47.0: POSHLAYA MOLLY unchanged + new MOBLAND station (3 tracks, tags, ZMT 26, icon, 13 locales)"),
}

# Session 113 D26: 13 locales and 4 new title/artist label keys (values sourced from staged global).
PRV_LOCALES = (
    "american", "brazilian", "chinesesimp", "chinesetrad", "french", "german",
    "italian", "japanese", "korean", "mexican", "polish", "russian", "spanish",
)
PRV_NEW_LABELS = ("0x6AFEAE2D", "0xF0FBBA4D", "0x6EA6EDA0", "0xAEAAED9F")


def check_music(music: Path, report: dict, profile: str = "v28"):
    spec = importlib.util.spec_from_file_location("na", HERE / "native_author.py")
    na = importlib.util.module_from_spec(spec); sys.modules["na"] = na; spec.loader.exec_module(na)
    m = na.Meta(music.read_bytes(), str(music)); ok = True
    prof = PROFILES[profile]
    def fail(k, v):
        nonlocal ok; report["music"][k] = v; ok = False
    # class-14 registration
    if CLASS14 in m.by_hash:
        o = m.objects[m.by_hash[CLASS14]]; b = m.obj_bytes(o)
        cnt = b[5]; ref = struct.unpack_from("<I", b, 8 + 141*4)[0] if o.size >= 8+142*4 else None
        report["music"]["class14_count"] = cnt
        report["music"]["class14_our_ref_at_0x23C"] = (f"0x{ref:x}" if ref is not None else None)
        exp_c14 = prof.get("class14_count", 142)
        if cnt != exp_c14: fail(f"class14_count_expected_{exp_c14}", cnt)
    else:
        fail("class14_missing", True)
    # our class-16: class-30 present at +0x18, alignment, slots
    if OUR_STATION in m.by_hash:
        o = m.objects[m.by_hash[OUR_STATION]]; b = m.obj_bytes(o)
        report["music"]["class16_off_mod4"] = o.off % 4
        if o.off % 4 != 0: fail("class16_alignment", o.off % 4)
        # +0x18 should resolve to class-30 (not 0xFFFFFFFF).  m.ext_rel holds FILE offsets
        # (8 + obj_data_off + field_off); older code checked o.off + 0x18 which never matched.
        relset = set(m.ext_rel); v18 = struct.unpack_from("<I", b, 0x18)[0]
        exp_cls30 = prof.get("cls30_hash", CLASS30)
        if (8 + o.off + 0x18) in relset and v18 < len(m.ext):
            h, k = m.ext[v18]; report["music"]["class16_plus18_target"] = f"0x{h:08x}"
            report["music"]["class16_plus18_relocated"] = True
            if h != exp_cls30: fail("class30_target_unexpected", f"0x{h:08x}")
        else:
            report["music"]["class16_plus18_raw"] = f"0x{v18:08x}"
            report["music"]["class16_plus18_relocated"] = False
            if v18 == 0xFFFFFFFF: fail("class30_removed", "0xFFFFFFFF")
            if v18 >= len(m.ext) or m.ext[v18][0] != exp_cls30:
                fail("class30_target_unexpected", f"0x{v18:08x}")
        # Session 111 (v0.43.0): full class-30 -> class-31 music-only program chain verification.
        exp_c31 = prof.get("cls31_hash")
        if exp_c31 is not None:
            try:
                if CLASS30 not in m.by_hash or m.objects[m.by_hash[CLASS30]].cls != 30:
                    fail("stock_class30_missing", True)
                if exp_cls30 not in m.by_hash or exp_c31 not in m.by_hash:
                    fail("own_class30_or_class31_missing", True)
                else:
                    o30 = m.objects[m.by_hash[exp_cls30]]; b30 = m.obj_bytes(o30)
                    dflt = struct.unpack_from("<I", b30, 8)[0]
                    np30 = b30[0xC]
                    pairs30 = [struct.unpack_from("<II", b30, 0x10 + 8 * i) for i in range(min(np30, 64))]
                    row31 = dflt
                    ok30 = (o30.cls == 30 and b30[0] == 0x1E and np30 == 10
                            and m.ext[dflt][0] == exp_c31
                            and all(cat_r != 0 and prog_r == dflt and cat_r < len(m.ext) and m.ext[cat_r][0] == MUSIC_CAT
                                    for cat_r, prog_r in pairs30)
                            and all((8 + o30.off + doff) in relset for doff in (8, *[0x10 + 8*i for i in range(10)], *[0x14 + 8*i for i in range(10)])))
                    if not ok30:
                        fail("own_class30_structure_bad", {"default": dflt, "np": np30, "hash": f"0x{m.ext[dflt][0]:08x}"})
                    o31 = m.objects[m.by_hash[exp_c31]]; b31 = m.obj_bytes(o31)
                    n31 = b31[5] if len(b31) > 5 else 0
                    ok31 = (o31.cls == 31 and n31 == 1 and len(b31) == 20)
                    sh = None; wval = None
                    if ok31:
                        cat31 = struct.unpack_from("<I", b31, 8)[0]
                        nsub31 = b31[12]
                        sub31 = struct.unpack_from("<I", b31, 16)[0]
                        ok31 = (cat31 < len(m.ext) and m.ext[cat31][0] == MUSIC_CAT and nsub31 == 1 and sub31 < len(m.ext)
                                and (8 + o31.off + 8) in relset and (8 + o31.off + 16) in relset)
                        if ok31:
                            sh, _ = m.ext[sub31]
                            so = m.objects[m.by_hash[sh]]; sb = m.obj_bytes(so)
                            wval = struct.unpack_from("<f", sb, 8)[0]
                            ok31 = (so.cls == 33 and (sb[1] & 3) == 0 and wval == 1.0)
                        report["music"]["class30_31_chain"] = {
                            "cls30": f"0x{exp_cls30:08x}", "cls31": f"0x{exp_c31:08x}",
                            "c31_row": row31, "cat_row": cat31, "cat_hash": f"0x{m.ext[cat31][0]:08x}" if cat31 < len(m.ext) else None,
                            "subref_row": sub31, "subref_hash": f"0x{sh:08x}" if 'sh' in locals() else None,
                            "weight": wval if 'wval' in locals() else None, "ok": ok31,
                        }
                    else:
                        report["music"]["class30_31_chain"] = {"ok": False, "n31": n31, "size": len(b31)}
                    if not ok31:
                        fail("own_class31_not_music_only", report["music"].get("class30_31_chain"))
            except Exception as e:  # noqa: BLE001
                fail("class30_31_chain_error", str(e))
    else:
        fail("our_class16_missing", True)
    # our tracklist form. Session 46 (run 11): 0x14d8ab0 sets the wrapper item bit iff
    # (byte1 & 3) == 1 and 0x245f090 / 0x93560 SKIP items with the bit set. Only byte1
    # 0x00/0x04 are enumerated, so our TL must have (byte1 & 3) != 1 (v0.22: 0x04).
    if OUR_TL in m.by_hash:
        o = m.objects[m.by_hash[OUR_TL]]; b = m.obj_bytes(o)
        b1 = b[1]; cnt = struct.unpack_from("<I", b, 0x48)[0]; p44 = struct.unpack_from("<I", b, 0x44)[0]
        exp_count = prof.get("tl_count", 2)
        exp_rows = prof.get("tl_rows", [98219, 9437])
        exp_hashes = prof.get("tl_hashes", ["0x29c9079d", "0x3fde28e0"])
        report["music"]["our_tl"] = {"byte1": f"0x{b1:02x}", "eligible": (b1 & 3) != 1,
                                     "count": cnt, "plus44": f"0x{p44:08x}"}
        if (b1 & 3) == 1: fail("tl_byte1_excluded_by_wrapper_bit", f"0x{b1:02x}")
        if cnt != exp_count: fail(f"tl_count_expected_{exp_count}", cnt)
        if p44 != 0xFFFFFFFF: fail("tl_plus44_expected_FFFFFFFF", f"0x{p44:08x}")
        # Session 62 (v0.27.0): entry 0 = OUR class-15 (row 98219, hash 0x29C9079d), entry 1 = STOCK class-15
        # row 9437 (0x3FDE28E0); RTT_852BF263 key == 0x1B65 (stock good_4_u trackid).
        rows = [struct.unpack_from("<I", b, 0x4C + 4 * i)[0] for i in range(min(cnt, 8))]
        ents = []
        for r in rows:
            if r >= len(m.ext): fail("tl_entry_row_out_of_range", r); continue
            eh, ek = m.ext[r]; eo = m.objects[m.by_hash[eh]] if eh in m.by_hash else None
            ents.append({"row": r, "hash": f"0x{eh:08x}", "class": eo.cls if eo else None})
            if eo is None or eo.cls != 15: fail("tl_entry_not_class15", r)
        if rows != exp_rows: fail("tl_rows_expected_" + "_".join(str(x) for x in exp_rows), rows)
        if [e["hash"] for e in ents] != exp_hashes:
            fail("tl_entry_hashes_unexpected", ents)
        if prof.get("tl_row1_cleared"):
            row1_val = struct.unpack_from("<I", b, 0x50)[0]
            row1_rel = (8 + o.off + 0x50) in m.ext_rel
            report["music"]["our_tl"]["row1_value"] = f"0x{row1_val:08x}"
            report["music"]["our_tl"]["row1_relocated"] = row1_rel
            if row1_val != 0: fail("tl_row1_not_cleared", f"0x{row1_val:08x}")
            if row1_rel: fail("tl_row1_relocation_present", True)
        rtt = 0xA0DB2C35
        if rtt in m.by_hash:
            ro = m.objects[m.by_hash[rtt]]; rb = m.obj_bytes(ro)
            rkey = struct.unpack_from("<I", rb, 16)[0]
            report["music"]["rtt_852bf263_key"] = f"0x{rkey:x}"
            exp_key = PROFILES[profile]["rtt_key"]
            if rkey != exp_key: fail(f"rtt_key_expected_0x{exp_key:x}", f"0x{rkey:x}")
        else:
            fail("rtt_852bf263_missing", True)
        # Session 113 D26: rayskiye RTT key must differ from budu and match profile (1005).
        # Session 116 run60: beamer RTT (0xC5EC0C89, key 0x3EE = 1006) checked the same way.
        for rtt_name in ("rayskiye_rtt", "beamer_rtt"):
            spec_rtt = prof.get(rtt_name)
            if not spec_rtt:
                continue
            if spec_rtt["hash"] in m.by_hash:
                rro = m.objects[m.by_hash[spec_rtt["hash"]]]
                rrb = m.obj_bytes(rro)
                rrk = struct.unpack_from("<I", rrb, 16)[0]
                rmp = struct.unpack_from("<I", rrb, 12)[0]
                report["music"][rtt_name] = {"hash": f"0x{spec_rtt['hash']:08x}", "key": rrk, "ms_pos": rmp}
                if (rro.cls != 19 or len(rrb) != 20 or rrk != spec_rtt["key"]
                        or rmp != spec_rtt["ms_pos"] or rrk == prof["rtt_key"]):
                    fail(f"{rtt_name}_key_unexpected", report["music"][rtt_name])
            else:
                fail(f"{rtt_name}_missing", f"0x{spec_rtt['hash']:08x}")
        # Session 66: chain consistency in the sibling sounds resource (class-8 0x852BF263 -> sref row ->
        # our leaf 0x3A80D69F -> container/wave per profile). Skipped silently if the sibling is absent.
        sounds = music.parent / "eea904bacae41bbe"
        if sounds.exists():
            try:
                sm = na.Meta(sounds.read_bytes(), str(sounds))
                _, srows = na.sound_ref_table(sm)
                b8 = sm.obj_bytes(sm.objects[sm.by_hash[0x852BF263]])
                row = struct.unpack_from("<I", b8, 0x15)[0]
                rh, rk = srows[row]
                lf = sm.obj_bytes(sm.objects[sm.by_hash[rh]])
                cont, wave = struct.unpack_from("<II", lf, 2)
                report["music"]["chain"] = {"class8_sref_row": row, "leaf": f"0x{rh:08x}", "leaf_kind": rk,
                                            "leaf_container": f"0x{cont:08x}", "leaf_wave": f"0x{wave:08x}",
                                            "class8_duration_ms": struct.unpack_from("<I", b8, 0x0F)[0]}
                prof = PROFILES[profile]
                report["music"]["chain"]["expected"] = {"sref_row": prof["sref_row"], "leaf": f"0x{prof['leaf']:08x}"}
                if row != prof["sref_row"]:
                    fail(f"class8_sref_row_expected_{prof['sref_row']}", row)
                if rh != prof["leaf"] or rk != prof["leaf_kind"]:
                    fail("chain_leaf_unexpected", report["music"]["chain"])
                if (cont, wave) != (prof["container"], prof["wave"]):
                    fail(f"leaf_expected_{prof['container']:08x}_{prof['wave']:08x}", report["music"]["chain"])
                if "class8_duration_ms" in prof:
                    dur = struct.unpack_from("<I", b8, 0x0F)[0]
                    report["music"]["chain"]["class8_duration_expected"] = prof["class8_duration_ms"]
                    if dur != prof["class8_duration_ms"]:
                        fail(f"class8_duration_expected_{prof['class8_duration_ms']}", dur)
                if prof.get("class8_identical_good4u"):
                    if 0x124EE6F9 in sm.by_hash:
                        gb = sm.obj_bytes(sm.objects[sm.by_hash[0x124EE6F9]])
                        report["music"]["class8_identical_good4u"] = (b8 == gb)
                        if b8 != gb:
                            fail("class8_not_identical_good4u",
                                 [i for i in range(min(len(b8), len(gb))) if b8[i] != gb[i]])
                    else:
                        fail("stock_good4u_class8_missing", True)
            except Exception as e:  # noqa: BLE001
                fail("chain_check_error", str(e))
        report["music"]["our_tl"]["entries"] = ents
        # Session 64 (v0.28.0): both our class-12 title objects must carry the FF sentinel at +0x50..+0x5F
        for h in prof.get("class12_hashes", (0x7D90A808, 0x3AB8B6E1)):
            if h in m.by_hash:
                cb = m.obj_bytes(m.objects[m.by_hash[h]])
                sent = cb[0x50:0x60]
                if sent != b"\xff" * 16: fail("class12_sentinel_not_ff", f"0x{h:08x}:{sent.hex()}")
            else:
                fail("class12_missing", f"0x{h:08x}")
        # Session 116 run60: title class-12 tag pointers (+0x60 count=1, +0x64 ext row -> class-7 tag).
        if prof.get("title_tags"):
            tag_info = {}
            for th, want_tag in prof["title_tags"].items():
                if th not in m.by_hash:
                    fail("title_tag_title_missing", f"0x{th:08x}"); continue
                to = m.objects[m.by_hash[th]]
                tb = m.obj_bytes(to)
                row = struct.unpack_from("<I", tb, 0x64)[0]
                cnt_tag = struct.unpack_from("<I", tb, 0x60)[0]
                ok_tag = (cnt_tag == 1 and row < len(m.ext) and m.ext[row][0] == want_tag
                          and m.ext[row][1] == 4 and want_tag in m.by_hash
                          and m.objects[m.by_hash[want_tag]].cls == 7
                          and (8 + to.off + 0x64) in relset)
                tag_info[f"0x{th:08x}"] = {"tag_count": cnt_tag, "tag_row": row,
                                           "tag_hash": f"0x{m.ext[row][0]:08x}" if row < len(m.ext) else None,
                                           "tag_class": m.objects[m.by_hash[m.ext[row][0]]].cls
                                           if row < len(m.ext) and m.ext[row][0] in m.by_hash else None,
                                           "ok": ok_tag}
                if not ok_tag:
                    fail("title_tag_mismatch", {f"0x{th:08x}": tag_info[f"0x{th:08x}"]})
            report["music"]["title_tags"] = tag_info
    else:
        fail("our_tl_missing", True)
    # gate 0x4f22990 / wrapper_enum 0x245f090 need at least one wrapper item whose bit is
    # clear and which has tracks: check the 19 class-16 slots of our station resolve to such a TL.
    if OUR_STATION in m.by_hash:
        o = m.objects[m.by_hash[OUR_STATION]]; b = m.obj_bytes(o)
        nslots = struct.unpack_from("<I", b, 0x3C)[0]
        eligible = 0
        for i in range(min(nslots, 64)):
            raw = struct.unpack_from("<I", b, 0x40 + 12 * i)[0]
            if raw >= len(m.ext):
                continue
            th = m.ext[raw][0]
            if th not in m.by_hash:
                continue
            to = m.objects[m.by_hash[th]]
            if to.cls != 17:
                continue
            tb = m.obj_bytes(to)
            if (tb[1] & 3) == 1:
                continue
            p44 = struct.unpack_from("<I", tb, 0x44)[0]
            tracks = struct.unpack_from("<I", tb, 0x48)[0]
            if p44 != 0xFFFFFFFF and p44 < len(m.ext):
                sh = m.ext[p44][0]
                if sh in m.by_hash and m.objects[m.by_hash[sh]].cls == 2:
                    tracks = struct.unpack_from("<I", m.obj_bytes(m.objects[m.by_hash[sh]]), 8)[0]
            if tracks > 0:
                eligible += 1
        report["music"]["eligible_slots"] = eligible
        if eligible < 1: fail("no_eligible_tl_with_tracks", eligible)
        want_slot = prof.get("all_slots_row")
        if want_slot is not None:
            bad = [i for i in range(nslots) if struct.unpack_from("<I", b, 0x40 + 12 * i)[0] != want_slot]
            report["music"]["all_slots_row"] = {"expected": want_slot, "bad": bad[:5]}
            if bad:
                fail("station_slots_not_all_our_tl", bad[:5])
        want_pairs = prof.get("all_pairs")
        if want_pairs is not None:
            npairs = struct.unpack_from("<I", b, 0x124)[0]
            bad = [i for i in range(npairs) if list(struct.unpack_from("<II", b, 0x128 + 8 * i)) != want_pairs]
            report["music"]["all_pairs"] = {"expected": want_pairs, "npairs": npairs, "bad": bad[:5]}
            if npairs != 10 or bad:
                fail("station_pairs_not_all_music", bad[:5])
        if prof.get("flags_byte") is not None:
            fb = b[0x184]
            report["music"]["flags_byte"] = {"value": fb, "expected": prof["flags_byte"]}
            if fb != prof["flags_byte"]:
                fail(f"flags_byte_expected_{prof['flags_byte']}", fb)
        # Session 113 D73: every patched pair second field must already be an ext_rel relocation.
        if prof.get("pair_second_rows_relocated"):
            npairs = struct.unpack_from("<I", b, 0x124)[0]
            miss = [i for i in range(min(npairs, 64)) if (8 + o.off + 0x12C + 8 * i) not in relset]
            report["music"]["pair_second_rows_relocated"] = {"missing": miss}
            if miss or npairs != 10:
                fail("pair_second_rows_not_relocated", miss)
        # Session 113 D73: stock silent class-22 descriptor integrity (sound ref, handles, zero shift).
        if prof.get("silent_cat_check"):
            sc = prof["silent_cat_check"]
            try:
                ok_sc = (sc["row"] < len(m.ext) and m.ext[sc["row"]][0] == sc["hash"] and m.ext[sc["row"]][1] == sc["kind"]
                         and sc["hash"] in m.by_hash)
                if ok_sc:
                    o22 = m.objects[m.by_hash[sc["hash"]]]
                    b22 = m.obj_bytes(o22)
                    srow = struct.unpack_from("<I", b22, 8)[0]
                    hs = {hex(ho): struct.unpack_from("<I", b22, ho)[0] for ho in (0x10, 0x18, 0x24, 0x70, 0x8C, 0xD8, 0xF4)}
                    shift = struct.unpack_from("<i", b22, 0x1C)[0]
                    ok_sc = (o22.cls == sc["cls"] and srow < len(m.ext) and m.ext[srow][0] == sc["sound"]
                             and (8 + o22.off + 8) in relset and shift == 0
                             and all(v == 0xFFFFFFFF for v in hs.values()))
                    report["music"]["silent_cat"] = {
                        "row": sc["row"], "hash": f"0x{sc['hash']:08x}", "cls": o22.cls,
                        "sound_row": srow, "sound_hash": f"0x{m.ext[srow][0]:08x}" if srow < len(m.ext) else None,
                        "clock_offset_ms": shift, "handle_slots": hs, "ok": ok_sc,
                    }
                if not ok_sc:
                    fail("silent_cat_descriptor_invalid", report["music"].get("silent_cat"))
            except Exception as e:  # noqa: BLE001
                fail("silent_cat_check_error", str(e))
    # session 110 run56 optional checks: second track leaf, BankSizes rows, table1 count
    sounds_p = music.parent / "eea904bacae41bbe"
    if sounds_p.exists() and prof.get("rayskiye_leaf"):
        try:
            sm = na.Meta(sounds_p.read_bytes(), str(sounds_p))
            _, srows = na.sound_ref_table(sm)
            b8 = sm.obj_bytes(sm.objects[sm.by_hash[0xD1449318]])
            row = struct.unpack_from("<I", b8, 0x15)[0]
            rh, rk = srows[row]
            lf = sm.obj_bytes(sm.objects[sm.by_hash[rh]])
            cont, wave = struct.unpack_from("<II", lf, 2)
            rl = prof["rayskiye_leaf"]
            info = {"class8_sref_row": row, "leaf": f"0x{rh:08x}", "leaf_kind": rk,
                    "leaf_container": f"0x{cont:08x}", "leaf_wave": f"0x{wave:08x}",
                    "class8_duration_ms": struct.unpack_from("<I", b8, 0x0F)[0]}
            report["music"]["rayskiye_chain"] = info
            if (row, rh, rk, cont, wave) != (rl["sref_row"], rl["hash"], rl["kind"], rl["container"], rl["wave"]):
                fail("rayskiye_chain_unexpected", info)
            if info["class8_duration_ms"] != 138513:
                fail("rayskiye_duration_expected_138513", info["class8_duration_ms"])
            if prof.get("beamer_leaf"):
                bl = prof["beamer_leaf"]
                b8b = sm.obj_bytes(sm.objects[sm.by_hash[0x575808A4]])
                brow = struct.unpack_from("<I", b8b, 0x15)[0]
                brh, brk = srows[brow]
                blf = sm.obj_bytes(sm.objects[sm.by_hash[brh]])
                bcont, bwave = struct.unpack_from("<II", blf, 2)
                binfo = {"class8_sref_row": brow, "leaf": f"0x{brh:08x}", "leaf_kind": brk,
                         "leaf_container": f"0x{bcont:08x}", "leaf_wave": f"0x{bwave:08x}",
                         "class8_duration_ms": struct.unpack_from("<I", b8b, 0x0F)[0]}
                report["music"]["beamer_chain"] = binfo
                if (brow, brh, brk, bcont, bwave) != (bl["sref_row"], bl["hash"], bl["kind"],
                                                      bl["container"], bl["wave"]):
                    fail("beamer_chain_unexpected", binfo)
                if binfo["class8_duration_ms"] != bl.get("duration", 180094):
                    fail("beamer_duration_unexpected", binfo["class8_duration_ms"])
            raw = sounds_p.read_bytes()
            dlen = struct.unpack_from("<I", raw, 4)[0]
            q = 8 + dlen
            len0 = struct.unpack_from("<I", raw, q)[0]
            q2 = q + 4 + len0
            cnt = struct.unpack_from("<I", raw, q2 + 4)[0]
            report["music"]["table1_count"] = cnt
            if prof.get("table1_count") is not None and cnt != prof["table1_count"]:
                fail(f"table1_count_expected_{prof['table1_count']}", cnt)
            old_key = prof.get("forbid_old_ray_container")
            if old_key is not None and struct.pack("<I", old_key) in raw:
                fail("old_rayskiye_container_key_still_present", f"0x{old_key:08x}")
            if prof.get("table1_name4991"):
                spec_c = importlib.util.spec_from_file_location("codec_recovered", HERE / "codec_recovered.py")
                cr = importlib.util.module_from_spec(spec_c); sys.modules["codec_recovered"] = cr; spec_c.loader.exec_module(cr)
                key = [0xF261D3DB, 0x06A8B9BA, 0x4F0CA747, 0x8070B780]
                l1 = struct.unpack_from("<I", raw, q2)[0]
                enc = raw[q2 + 8:q2 + 4 + l1]
                dec = cr.words_to_bytes(cr.decode_words(cr.bytes_to_words(enc), key))
                offs = struct.unpack_from("<%dI" % cnt, dec, 0)
                strings = dec[cnt * 4:]
                s4991 = strings[offs[4991]:].split(b"\x00", 1)[0].decode("ascii")
                report["music"]["table1_name4991"] = s4991
                if s4991 != prof["table1_name4991"]:
                    fail("table1_name4991_unexpected", s4991)
                if prof.get("table1_name4992"):
                    if cnt <= 4992:
                        fail("table1_name4992_missing", cnt)
                    else:
                        s4992 = strings[offs[4992]:].split(b"\x00", 1)[0].decode("ascii")
                        report["music"]["table1_name4992"] = s4992
                        if s4992 != prof["table1_name4992"]:
                            fail("table1_name4992_unexpected", s4992)
                if prof.get("table1_names"):
                    got_names = {}
                    for idx, want_nm in prof["table1_names"]:
                        if idx >= cnt:
                            got_names[idx] = None
                            fail("table1_extra_name_index_missing", {"idx": idx, "count": cnt})
                        else:
                            nm = strings[offs[idx]:].split(b"\x00", 1)[0].decode("ascii")
                            got_names[idx] = nm
                            if nm != want_nm:
                                fail("table1_extra_name_unexpected", {"idx": idx, "got": nm, "want": want_nm})
                    report["music"]["table1_names_extra"] = got_names
        except Exception as e:  # noqa: BLE001
            fail("rayskiye_chain_check_error", str(e))
    bank_p = music.parent / "85428c98e5b4a8a6"
    if bank_p.exists() and prof.get("bank_sizes"):
        try:
            braw = bank_p.read_bytes()
            got = {}
            for kstr, want in prof["bank_sizes"].items():
                key = int(kstr, 16)
                rows = [struct.unpack_from("<6I", braw, off) for off in range(0, len(braw) - 24, 4)
                        if struct.unpack_from("<I", braw, off)[0] == key]
                sizes = sorted({(r[1], r[2]) for r in rows})
                got[kstr] = {"rows": len(rows), "sizes": sizes}
                if len(rows) != 1 or sizes != [(want, want)]:
                    fail(f"bank_size_{kstr}_expected_{want}", got[kstr])
            report["music"]["bank_sizes"] = got
        except Exception as e:  # noqa: BLE001
            fail("bank_sizes_check_error", str(e))
    if sounds_p.exists() and prof.get("sounds_ext_rel"):
        try:
            sp = importlib.util.spec_from_file_location("b44", HERE / "build_v0440.py")
            b44 = importlib.util.module_from_spec(sp); sys.modules["b44"] = b44; sp.loader.exec_module(b44)
            sm = na.Meta(sounds_p.read_bytes(), str(sounds_p))
            _, n_rel, rel = b44.ext_rel_span(sm)
            relset = set(rel)
            spec_e = prof["sounds_ext_rel"]
            census = b44.missing_pair_relocs(sm)
            _, srows = na.sound_ref_table(sm)
            info = {
                "n_rel": n_rel, "n_rel_expected": spec_e["n_rel"],
                "rayskiye_offsets_present": [x in relset for x in spec_e["rayskiye_offsets"]],
                "budu_offsets_present": [x in relset for x in spec_e["budu_offsets"]],
                "beamer_offsets_present": [x in relset for x in spec_e.get("beamer_offsets", [])],
                "mobland_offsets_present": [x in relset for x in spec_e.get("mobland_offsets", [])],
                "sref_count": len(srows), "data_len": len(sm.data),
                "census_missing_class8": census["class8_missing_sref_reloc"],
                "census_missing_leaf": census["leaf_missing_def_relocs"],
            }
            report["music"]["sounds_ext_rel"] = info
            if n_rel != spec_e["n_rel"]:
                fail("sounds_ext_rel_count_expected", info)
            if (not all(info["rayskiye_offsets_present"]) or not all(info["budu_offsets_present"])
                    or not all(info["beamer_offsets_present"]) or not all(info["mobland_offsets_present"])):
                fail("sounds_ext_rel_offsets_missing", info)
            if len(srows) != spec_e["sref_count"] or len(sm.data) != spec_e["data_len"]:
                fail("sounds_shape_changed_unexpectedly", info)
            if info["census_missing_class8"] or info["census_missing_leaf"]:
                fail("sounds_census_missing_relocs", info)
        except Exception as e:  # noqa: BLE001
            fail("sounds_ext_rel_check_error", str(e))
    # session 113 D72: sounds_common section-1 leaf.bank container relocation list + bank ids
    if sounds_p.exists() and prof.get("sounds_section1"):
        try:
            sps = importlib.util.spec_from_file_location("radio78", HERE / "radio78.py")
            r78 = importlib.util.module_from_spec(sps); sys.modules["radio78"] = r78; sps.loader.exec_module(r78)
            raw_s = sounds_p.read_bytes()
            sm = na.Meta(raw_s, str(sounds_p))
            n0 = struct.unpack_from("<I", raw_s, sm.index_end)[0]
            s1_pos = sm.index_end + 4 + 4 * n0
            cnt1 = struct.unpack_from("<I", raw_s, s1_pos)[0]
            s1_end = s1_pos + 4 + 4 * cnt1
            entries1 = list(struct.unpack_from(f"<{cnt1}I", raw_s, s1_pos + 4)) if cnt1 < 2_000_000 else []
            spec_s1 = prof["sounds_section1"]
            keys_after = r78.reloc_keys(raw_s)
            ids = r78.intern_ids(keys_after)
            sorted_ok = bool(entries1) and entries1 == sorted(set(entries1))
            info_s1 = {
                "count": cnt1, "count_expected": spec_s1["count"],
                "strictly_sorted": sorted_ok,
                "last_offset": f"0x{entries1[-1]:x}" if entries1 else None,
                "last_offset_expected": f"0x{spec_s1['last_offset']:x}",
                "reloc_keys_len": len(keys_after),
                "distinct_bank_ids": len(ids), "distinct_bank_ids_expected": spec_s1["distinct_ids"],
                "rayskiye_bank_id": ids.get(spec_s1["ray_key"]), "rayskiye_bank_id_expected": spec_s1["ray_id"],
                "budu_bank_id": ids.get(spec_s1["budu_key"]), "budu_bank_id_expected": spec_s1["budu_id"],
            }
            report["music"]["sounds_section1"] = info_s1
            if (cnt1 != spec_s1["count"] or not sorted_ok or s1_end > len(raw_s)
                    or not entries1 or entries1[-1] != spec_s1["last_offset"]):
                fail("sounds_section1_layout_unexpected", info_s1)
            if spec_s1.get("beamer_key") is not None:
                info_s1["beamer_bank_id"] = ids.get(spec_s1["beamer_key"])
                info_s1["beamer_bank_id_expected"] = spec_s1["beamer_id"]
            extra_ok = True
            if spec_s1.get("extra_bank_ids"):
                info_s1["extra_bank_ids"] = {}
                for khex, wid in spec_s1["extra_bank_ids"].items():
                    got_id = ids.get(int(khex, 16))
                    info_s1["extra_bank_ids"][khex] = {"got": got_id, "want": wid}
                    if got_id != wid:
                        extra_ok = False
            if (len(ids) != spec_s1["distinct_ids"] or not extra_ok
                    or ids.get(spec_s1["ray_key"]) != spec_s1["ray_id"]
                    or ids.get(spec_s1["budu_key"]) != spec_s1["budu_id"]
                    or (spec_s1.get("beamer_key") is not None
                        and ids.get(spec_s1["beamer_key"]) != spec_s1["beamer_id"])):
                fail("sounds_container_bank_ids_unexpected", info_s1)
        except Exception as e:  # noqa: BLE001
            fail("sounds_section1_check_error", str(e))
    # session 113 D26: AWC MK_TRACKID floats (budu AWC in sibling flash_fm.rpf path) and 13 locale labels
    if prof.get("awc_trackids"):
        try:
            awc_dir = music.resolve().parent.parent / "sfx" / "core.radiostation.flash_fm.rpf"
            mk_key = struct.pack("<I", 0xA6D93246)
            got_awc = {}
            for name, want_f in prof["awc_trackids"].items():
                ap = awc_dir / name
                if not ap.is_file():
                    fail("awc_trackid_missing_file", str(ap)); continue
                ab = ap.read_bytes()
                off = ab.find(mk_key)
                cnt_k = ab.count(mk_key)
                val = struct.unpack_from("<f", ab, off + 4)[0] if (off != -1 and off + 8 <= len(ab)) else None
                got_awc[name] = {"size": len(ab), "key_offset": off, "key_occurrences": cnt_k, "value": val, "expected": want_f}
                if cnt_k != 1 or val != want_f:
                    fail(f"awc_trackid_value_unexpected_{name}", got_awc[name])
            report["music"]["awc_trackids"] = got_awc
        except Exception as e:  # noqa: BLE001
            fail("awc_trackids_check_error", str(e))
    if prof.get("awc_sha256_sizes"):
        try:
            import hashlib as _hl
            awc_dir = music.resolve().parent.parent / "sfx" / "core.radiostation.flash_fm.rpf"
            got_s = {}
            all_sok = True
            for name, (want_sha, want_sz) in prof["awc_sha256_sizes"].items():
                ap = awc_dir / name
                if not ap.is_file():
                    got_s[name] = {"error": "missing"}; all_sok = False; continue
                ab = ap.read_bytes()
                h = _hl.sha256(ab).hexdigest()
                ok = (len(ab) == want_sz and h == want_sha)
                got_s[name] = {"size": len(ab), "sha256": h, "ok": ok}
                if not ok:
                    all_sok = False
            report["music"]["awc_sha256_sizes"] = got_s
            if not all_sok:
                fail("awc_sha256_or_size_mismatch", got_s)
        except Exception as e:  # noqa: BLE001
            fail("awc_sha256_check_error", str(e))
    if prof.get("trackid_labels"):
        try:
            tl_spec = prof["trackid_labels"]
            if tl_spec is True:
                tl_spec = dict(trackid_keys=1707, labels={
                    "0x6AFEAE2D": "0x7D90A808", "0xF0FBBA4D": "0x2EEBD017",
                    "0x6EA6EDA0": "0x3AB8B6E1", "0xAEAAED9F": "0x2EEBD017"})
            staging_root = music.resolve().parents[2]
            loc_info = {}
            all_lok = True
            for loc in PRV_LOCALES:
                tpath = staging_root / f"data.rpf/data/lang/{loc}_final.rpf/trackid.zldbmt.json"
                gpath = staging_root / f"data.rpf/data/lang/{loc}_final.rpf/global.zldbmt.json"
                if not tpath.is_file() or not gpath.is_file():
                    loc_info[loc] = {"error": "missing trackid or global json"}
                    all_lok = False
                    continue
                tj = json.loads(tpath.read_text(encoding="utf-8"))
                gj = json.loads(gpath.read_text(encoding="utf-8"))
                vals = {k: gj.get(src) for k, src in tl_spec["labels"].items()}
                lok = (len(tj) == tl_spec["trackid_keys"] and "0xDE689594" in tj
                       and "Good 4 U" in str(tj.get("0xDE689594"))
                       and all(tj.get(k) == v and gj.get(k) == v and v for k, v in vals.items()))
                if tl_spec.get("title_text"):
                    lok = lok and all(gj.get(k) == v for k, v in tl_spec["title_text"].items())
                if tl_spec.get("global_keys") is not None:
                    gk_spec = tl_spec["global_keys"]
                    if isinstance(gk_spec, dict):
                        lok = lok and (gk_spec.get(loc) == len(gj))
                    else:
                        lok = lok and len(gj) == gk_spec
                if tl_spec.get("exact_labels"):
                    lok = lok and all(tj.get(k) == v and gj.get(k) == v for k, v in tl_spec["exact_labels"].items())
                if tl_spec.get("global_exact"):
                    lok = lok and all(gj.get(k) == v for k, v in tl_spec["global_exact"].items())
                loc_info[loc] = {"trackid_keys": len(tj), "global_keys": len(gj), "ok": lok}
                if not lok:
                    all_lok = False
            report["music"]["trackid_labels"] = loc_info
            if not all_lok:
                fail("trackid_labels_invalid", {k: v for k, v in loc_info.items() if not v.get("ok")})
        except Exception as e:  # noqa: BLE001
            fail("trackid_labels_check_error", str(e))
    # session 117 run61: second custom station MOBLAND end-to-end graph + packaging gates
    if prof.get("mobland_station"):
        try:
            import hashlib as _hl
            ms = prof["mobland_station"]
            st_spec = ms["station"]; tl_spec_m = ms["tl"]; c14_spec = ms["class14"]
            rel_m = set(m.ext_rel)

            # class-14: 143 entries, entry 141 = station 1 row, entry 142 = Mobland station row, all relocated
            co = m.objects[m.by_hash[CLASS14]]; cb = m.obj_bytes(co)
            c141 = struct.unpack_from("<I", cb, 8 + 141 * 4)[0]
            c142 = struct.unpack_from("<I", cb, 8 + 142 * 4)[0]
            c14_miss = [i for i in range(c14_spec["count"])
                        if (8 + co.off + 8 + 4 * i) not in rel_m]
            c14_info = {"count": cb[5], "size": co.size, "entry141": c141, "entry142": c142,
                        "missing_relocs": len(c14_miss)}
            report["music"]["mobland_class14"] = c14_info
            if (cb[5] != c14_spec["count"] or co.size != c14_spec["size"]
                    or c141 != c14_spec["st1_row"] or c142 != c14_spec["mob_row"]
                    or c14_miss or c14_spec["mob_row"] >= len(m.ext)
                    or m.ext[c14_spec["mob_row"]] != (st_spec["hash"], 4)):
                fail("mobland_class14_registration_bad", c14_info)

            # Mobland class-16
            if st_spec["hash"] not in m.by_hash:
                fail("mobland_station_missing", True)
            else:
                so = m.objects[m.by_hash[st_spec["hash"]]]; sb = m.obj_bytes(so)
                nsl = struct.unpack_from("<I", sb, 0x3C)[0]
                npairs = struct.unpack_from("<I", sb, 0x124)[0]
                slot_vals = [struct.unpack_from("<I", sb, 0x40 + 12 * i)[0] for i in range(min(nsl, 64))]
                pair_vals = [tuple(struct.unpack_from("<II", sb, 0x128 + 8 * i)) for i in range(min(npairs, 64))]
                v18 = struct.unpack_from("<I", sb, 0x18)[0]
                st_info = dict(cls=so.cls, size=so.size, off_mod4=so.off % 4,
                               hash_field=f"0x{struct.unpack_from('<I', sb, 0x08)[0]:08x}",
                               wheel_pos=struct.unpack_from("<I", sb, 0x0C)[0],
                               plus38=struct.unpack_from("<I", sb, 0x38)[0], slots=nsl, npairs=npairs,
                               flags_byte=sb[0x184],
                               ext30_row=v18,                                slots_all_tl=all(v == st_spec["slot_tl_row"] for v in slot_vals),
                               pairs_all_music=all(p == tuple(st_spec["pair"]) for p in pair_vals))
                st_rel_missing = []
                for doff in ([0x14, 0x18, 0x1C, 0x20, 0x24, 0x28, 0x30, 0x17C]
                             + [0x40 + 12 * i for i in range(19)]
                             + [0x128 + 4 * j for j in range(20)]):
                    if (8 + so.off + doff) not in rel_m:
                        st_rel_missing.append(doff)
                st_info["missing_relocs"] = st_rel_missing
                report["music"]["mobland_station"] = st_info
                exp_sb = bytearray(m.obj_bytes(m.objects[m.by_hash[OUR_STATION]]))
                struct.pack_into("<I", exp_sb, 0x08, st_spec["hash_field"])
                struct.pack_into("<I", exp_sb, 0x0C, st_spec["wheel_pos"])
                for si in range(19):
                    struct.pack_into("<I", exp_sb, 0x40 + 12 * si, st_spec["slot_tl_row"])
                st_info["byte_identical_to_expected_clone"] = (sb == bytes(exp_sb))
                if (so.cls != 16 or so.size != st_spec["size"] or so.off % 4 != 0
                        or struct.unpack_from("<I", sb, 0x08)[0] != st_spec["hash_field"]
                        or struct.unpack_from("<I", sb, 0x0C)[0] != st_spec["wheel_pos"]
                        or st_info["plus38"] != st_spec["tag_depth"] or nsl != st_spec["slots"]
                        or npairs != st_spec["npairs"] or sb[0x184] != st_spec["flags_byte"]
                        or v18 != st_spec["ext30_row"] or st_info["ext30_row"] >= len(m.ext)
                        or m.ext[v18] != (st_spec["cls30_hash"], 4)
                        or not st_info["slots_all_tl"] or not st_info["pairs_all_music"]
                        or sb != bytes(exp_sb)
                        or struct.unpack_from("<III", sb, 0x17C) != (178, 64, st_spec["flags_byte"])
                        or struct.unpack_from("<I", sb, 0x188)[0] != 0
                        or st_rel_missing):
                    fail("mobland_class16_structure_bad", st_info)

            # Mobland TL (class-17 direct)
            if tl_spec_m["hash"] not in m.by_hash:
                fail("mobland_tl_missing", True)
            else:
                to = m.objects[m.by_hash[tl_spec_m["hash"]]]; tb = m.obj_bytes(to)
                cnt = struct.unpack_from("<I", tb, 0x48)[0]
                rows = [struct.unpack_from("<I", tb, 0x4C + 4 * i)[0] for i in range(min(cnt, 8))]
                t_hashes = [m.ext[r][0] if r < len(m.ext) else None for r in rows]
                tl_rel_miss = [doff for doff in [0x8, 0x4C, 0x50, 0x54, 0x68, 0x6C, 0x84, 0x94, 0xA4, 0xA8, 0xAC, 0xB0]
                               if (8 + to.off + doff) not in rel_m]
                tl_info = dict(cls=to.cls, size=to.size, byte1=f"0x{tb[1]:02x}", count=cnt,
                               plus44=f"0x{struct.unpack_from('<I', tb, 0x44)[0]:08x}", rows=rows,
                               track_hashes=[f"0x{h:08x}" if h is not None else None for h in t_hashes],
                               station_hash=f"0x{struct.unpack_from('<I', tb, 0x5C)[0]:08x}",
                               wheel_pos=struct.unpack_from("<I", tb, 0x60)[0],
                               self_row=struct.unpack_from("<I", tb, 0x94)[0],
                               cat_row=struct.unpack_from("<I", tb, 0x08)[0], missing_relocs=tl_rel_miss)
                exp_tb = bytearray(m.obj_bytes(m.objects[m.by_hash[OUR_TL]]))
                struct.pack_into("<III", exp_tb, 0x4C, *tl_spec_m["rows"])
                struct.pack_into("<I", exp_tb, 0x5C, tl_spec_m["station_hash"])
                struct.pack_into("<I", exp_tb, 0x60, tl_spec_m["wheel_pos"])
                struct.pack_into("<I", exp_tb, 0x94, tl_spec_m["self_row"])
                tl_info["byte_identical_to_expected_clone"] = (tb == bytes(exp_tb))
                report["music"]["mobland_tl"] = tl_info
                if (to.cls != 17 or to.size != tl_spec_m["size"] or tb[1] != 0x04 or (tb[1] & 3) == 1
                        or struct.unpack_from("<I", tb, 0x44)[0] != 0xFFFFFFFF or cnt != tl_spec_m["count"]
                        or rows != tl_spec_m["rows"] or t_hashes != tl_spec_m["track_hashes"]
                        or any(r >= len(m.ext) or m.ext[r][1] != 4 for r in rows)
                        or struct.unpack_from("<I", tb, 0x5C)[0] != tl_spec_m["station_hash"]
                        or struct.unpack_from("<I", tb, 0x60)[0] != tl_spec_m["wheel_pos"]
                        or struct.unpack_from("<I", tb, 0x94)[0] != tl_spec_m["self_row"]
                        or struct.unpack_from("<I", tb, 0x08)[0] != tl_spec_m["cat_row"]
                        or tb != bytes(exp_tb)
                        or tl_rel_miss):
                    fail("mobland_tl_structure_bad", tl_info)

            # per-track music + sounds chains
            sm = na.Meta((music.parent / "eea904bacae41bbe").read_bytes(), "sounds")
            _, srows = na.sound_ref_table(sm)
            sp_b44 = importlib.util.spec_from_file_location("b44_mob", HERE / "build_v0440.py")
            b44_mob = importlib.util.module_from_spec(sp_b44); sys.modules["b44_mob"] = b44_mob; sp_b44.loader.exec_module(b44_mob)
            _, _, srel_list = b44_mob.ext_rel_span(sm)
            srel_set = set(srel_list)
            raw_sounds_bytes = (music.parent / "eea904bacae41bbe").read_bytes()
            sp_r78 = importlib.util.spec_from_file_location("radio78_mob", HERE / "radio78.py")
            r78_mob = importlib.util.module_from_spec(sp_r78); sys.modules["radio78_mob"] = r78_mob; sp_r78.loader.exec_module(r78_mob)
            sids = r78_mob.intern_ids(r78_mob.reloc_keys(raw_sounds_bytes))
            sdata_len = len(sm.data)

            tag_ptrs = []
            tr_info = []
            tr_all_ok = True
            for ts in ms["tracks"]:
                one_ok = True
                def chk(cond, why):
                    nonlocal one_ok
                    if not cond:
                        one_ok = False
                # track class-15
                chk(ts["track"] in m.by_hash, "track missing")
                if ts["track"] in m.by_hash:
                    tro = m.objects[m.by_hash[ts["track"]]]; trb = m.obj_bytes(tro)
                    srow, trow = struct.unpack_from("<II", trb, 0x0C)
                    chk(tro.cls == 15 and tro.size == 20, "track shape")
                    chk(srow == ts["sound_row"] and trow == ts["title_row"], "track ext rows")
                    chk(srow < len(m.ext) and m.ext[srow] == (ts["sound"], 2), "track->sound ext")
                    chk(trow < len(m.ext) and m.ext[trow] == (ts["title"], 4), "track->title ext")
                    chk((8 + tro.off + 0x0C) in rel_m and (8 + tro.off + 0x10) in rel_m, "track relocs")
                # title class-12 + tag class-7
                chk(ts["title"] in m.by_hash and ts["tag"] in m.by_hash, "title/tag missing")
                if ts["title"] in m.by_hash and ts["tag"] in m.by_hash:
                    tio = m.objects[m.by_hash[ts["title"]]]; tib = m.obj_bytes(tio)
                    gto = m.objects[m.by_hash[ts["tag"]]]; gtb = m.obj_bytes(gto)
                    tag_row = struct.unpack_from("<I", tib, 0x64)[0]
                    tag_txt = gtb[5:5 + len(ts["tag_text"])]
                    chk(tio.cls == 12 and len(tib) == 108 and tib[0x50:0x60] == b"\xff" * 16, "title sentinel/shape")
                    chk(struct.unpack_from("<I", tib, 0x60)[0] == 1 and tag_row == ts["tag_row"], "title tag count/row")
                    chk(tag_row < len(m.ext) and m.ext[tag_row] == (ts["tag"], 4), "title->tag ext")
                    chk((8 + tio.off + 0x64) in rel_m, "title tag reloc")
                    chk(gto.cls == 7 and len(gtb) == 76 and tag_txt.decode("ascii", "replace") == ts["tag_text"], "tag text")
                    tag_ptrs.append(ts["tag"])
                # RTT / RTB
                chk(ts["rtt"] in m.by_hash and ts["rtb"] in m.by_hash, "rtt/rtb missing")
                if ts["rtt"] in m.by_hash and ts["rtb"] in m.by_hash:
                    rrb = m.obj_bytes(m.objects[m.by_hash[ts["rtt"]]])
                    tbb = m.obj_bytes(m.objects[m.by_hash[ts["rtb"]]])
                    exp_rtt = bytes([0x13, 0xAA, 0xAA, 0xAA, 0xAA, 0, 0, 0]) + struct.pack("<III", 1, 1, ts["trackid"])
                    chk(bytes(rrb) == exp_rtt, "rtt bytes")
                    exp_rtb = bytearray(bytes([0x13, 0xAA, 0xAA, 0xAA, 0xAA, 0, 0, 0])) + bytearray(struct.pack("<I", len(ts["cue"])))
                    for ms_c, fl_c in ts["cue"]:
                        exp_rtb += struct.pack("<II", ms_c, fl_c)
                    chk(bytes(tbb) == bytes(exp_rtb), "rtb bytes/cue grid")
                # sounds class-8 + sref + leaf + bank id
                chk(ts["sound"] in sm.by_hash and ts["leaf"] in sm.by_hash, "sound/leaf missing")
                if ts["sound"] in sm.by_hash and ts["leaf"] in sm.by_hash:
                    c8o = sm.objects[sm.by_hash[ts["sound"]]]; c8b = sm.obj_bytes(c8o)
                    lfo = sm.objects[sm.by_hash[ts["leaf"]]]; lfb = sm.obj_bytes(lfo)
                    srow_c8 = struct.unpack_from("<I", c8b, 21)[0]
                    cont_c, wave_c = struct.unpack_from("<II", lfb, 2)
                    chk(len(c8b) == 25 and c8b[:15] == na.SOUND_CLASS8_HEADER and c8b[19:21] == b"\x0c\x01", "c8 header")
                    chk(struct.unpack_from("<I", c8b, 15)[0] == ts["sound_dur_ms"] and srow_c8 == ts["sref_row"], "c8 dur/sref row")
                    chk(srow_c8 < len(srows) and srows[srow_c8] == (ts["leaf"], 2), "sref->leaf")
                    chk(len(lfb) == 21 and lfb[:2] == b"\x0c\x00" and lfb[10:13] == b"\x00\x00\x02", "leaf header")
                    chk((cont_c, wave_c) == (ts["container"], ts["wave"]), "leaf cont/wave")
                    chk(struct.unpack_from("<II", lfb, 13) == (177187, 177188), "leaf def rows")
                    chk((8 + c8o.off + 21) in srel_set and (8 + lfo.off + 13) in srel_set and (8 + lfo.off + 17) in srel_set, "sounds ext_rel entries")
                    # container key in section 1 relocation offsets and bank id
                    s1_fo = ts["sec1_file_off"]
                    chk(s1_fo + 4 <= len(raw_sounds_bytes) and struct.unpack_from("<I", raw_sounds_bytes, s1_fo)[0] == ts["container"], "section 1 points to container")
                    chk(sids.get(ts["container"]) == ts["bank_id"], "bank id")
                    for er in ts["ext_rel_offsets"]:
                        chk(er in srel_set, "expected ext_rel offset missing")
                tr_info.append({"key": f"0x{ts['track']:08x}", "trackid": ts["trackid"], "ok": one_ok})
                if not one_ok:
                    tr_all_ok = False
            report["music"]["mobland_tracks"] = tr_info
            if not tr_all_ok:
                fail("mobland_track_chains_bad", tr_info)
            if len(tag_ptrs) == 3 and len(set(tag_ptrs)) != 3:
                fail("mobland_tags_not_distinct_pointers", tag_ptrs)

            # packaging gates (staging root or extracted mirror)
            pk = prof.get("packaging")
            if pk:
                staging_root = music.resolve().parents[2]
                pk_info = {}
                man_p = staging_root / "vicerpf-mod.json"
                if not man_p.is_file():
                    fail("packaging_manifest_missing", str(man_p))
                else:
                    man = json.loads(man_p.read_text(encoding="utf-8-sig"))
                    files_ok = len(man.get("files", [])) == pk["manifest_files"]
                    pk_info["manifest"] = {"version": man.get("version"), "files_len": len(man.get("files", [])),
                                           "files_ok": files_ok}
                    if man.get("version") != pk["version"] or not files_ok:
                        fail("packaging_manifest_mismatch", pk_info["manifest"])
                zmt_p = staging_root / "data.rpf/data/audio/radiostationmetadata.zmt"
                if not zmt_p.is_file():
                    fail("packaging_zmt_missing", str(zmt_p))
                else:
                    zb = zmt_p.read_bytes()
                    zh = _hl.sha256(zb).hexdigest()
                    has_hashes = (struct.pack("<I", 0xEC536D31) in zb and struct.pack("<I", 0x657C50D8) in zb
                                  and struct.pack("<Q", 0x0F1BD6BE66F3A428) in zb
                                  and struct.pack("<Q", 0x9854BAFE287ADCC5) in zb)
                    pk_info["zmt"] = {"size": len(zb), "sha256": zh, "has_station_keys": has_hashes}
                    if len(zb) != pk["zmt_size"] or zh != pk["zmt_sha256"] or not has_hashes:
                        fail("packaging_zmt_mismatch", pk_info["zmt"])
                for key_nm, rel_ic, want_h in (
                        ("icon_mob", "data/ttdb/ui/ttdb_ui.ttpf/radio_mobland.png", pk["icon_mob_sha256"]),
                        ("icon_st1", "data/ttdb/ui/ttdb_ui.ttpf/radio_konchelga_fm.png", pk["icon_st1_sha256"])):
                    ic_p = staging_root / rel_ic
                    if not ic_p.is_file():
                        fail("packaging_icon_missing", rel_ic)
                        pk_info[key_nm] = {"error": "missing"}
                    else:
                        ib = ic_p.read_bytes()
                        ih = _hl.sha256(ib).hexdigest()
                        pk_info[key_nm] = {"size": len(ib), "sha256": ih, "ok": ih == want_h}
                        if ih != want_h:
                            fail("packaging_icon_hash_mismatch", pk_info[key_nm])
                report["music"]["packaging"] = pk_info
        except Exception as e:  # noqa: BLE001
            fail("mobland_station_check_error", str(e))
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", required=True); ap.add_argument("--hooks", required=True)
    ap.add_argument("--music", required=True); ap.add_argument("--report", default="work/prerun/report.json")
    ap.add_argument("--profile", choices=sorted(PROFILES), default="v28")
    a = ap.parse_args()
    report = {"schema": "prerun-verify/1", "hooks": [], "arity_errors": [], "music": {}}
    hok = check_hooks(Path(a.exe), Path(a.hooks), report)
    report["profile"] = a.profile
    mok = check_music(Path(a.music), report, a.profile)
    report["PASS"] = bool(hok and mok)
    rp = Path(a.report); rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("PRE-RUN VERIFY:", "PASS" if report["PASS"] else "FAIL — DO NOT RUN THE GAME")
    return 0 if report["PASS"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
