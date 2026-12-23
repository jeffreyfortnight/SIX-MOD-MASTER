#!/usr/bin/env python3
"""Session 108 (step 3, anti-INVALID gate): offline probe offset audit.

Extracts named constants and every `+ 0x...` / pointer-arithmetic expression from
`konchelga_stream_diag.rs` (`*_fields` parse functions) and cross-checks them against
the RE-derived offset table below (sources: evidence/run54/RE/A1_TRANSFER.md,
A2_VINIT.md, evidence/run53/RE/A1_LOAD.md, A2_ISSUER.md, probe/README.md).

Any mismatch or undocumented offset is a FAIL: `prepare` is forbidden until this
audit and the synthetic unit tests are green. Catches the D59–D63 class of errors
(ASLR low-24 comparison, deref-vs-static RVA, ×8 pointer arithmetic, wave-handle
via parent+0x7C instead of deck+0x7C).

Usage:
    python work/session108/probe_offset_audit.py [--rs PATH] [--report PATH]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_RS = ROOT / "mods" / "konchelga_radio" / "probe" / "konchelga_stream_diag.rs"

# Named constants verified against RE docs (see header for sources). Value = int.
EXPECTED_CONSTANTS: dict[str, tuple[int, str]] = {
    # A2_VINIT §1/§2/§7 (D63): DAT_14a924088 is a pointer to dev; mgr=dev+0x1660,
    # limit=u32[dev+0x1548]. A2_ISSUER: handle table mgr+0x608+h*8.
    "VOICE_MGR_RVA":         (0x0A924088, "A2_VINIT §1 (DAT_14a924088 pointer)"),
    "VOICE_MGR_BASE_OFF":    (0x1660,     "A2_VINIT §1 (FUN_144da4590)"),
    "VOICE_MGR_LIMIT_OFF":   (0x1548,     "A2_VINIT §1/§2 (FUN_144da4540)"),
    # A1_LOAD / A1_TRANSFER §2/§4/§9: per-wave cache, gate table, blkq/loadq.
    "CACHE_PTR_WAVE_OFF":    (0xC8,       "A1_LOAD (wave+0xC8)"),
    "CACHE_ENTRY_BYTES":     (0xB0,       "A1_LOAD (cache entry stride)"),
    "CACHE_KEY_OFF":         (0x4,        "A1_LOAD (+4 key = block<<32|song)"),
    "CACHE_STATE_OFF":       (0xC,        "A1_LOAD (+0xC state)"),
    "CACHE_REF_OFF":         (0x8C,       "A1_LOAD (+0x8C refcount)"),
    "CACHE_DATA_OFF":        (0xA0,       "A1_LOAD (+0xA0 data)"),
    "GATE_TABLE_RVA":        (0x09AE8C90, "A1_TRANSFER §4/§9 (gate table)"),
    "BLOCK_QUEUE_A_RVA":     (0x09AE8C74, "A1_TRANSFER §4 (q0 count)"),
    "BLOCK_QUEUE_B_RVA":     (0x09AE8C84, "A1_TRANSFER §4 (q1 count)"),
    "LOAD_QUEUE_BASE_RVA":   (0x09AB8170, "A1_TRANSFER §4 (load trigger queue)"),
    "OUR_SONG":              (4990,       "A1_TRANSFER §6 (song=0x137e=4990)"),
    # run51 / voice_start RE: ring / decoder vtable / wave table.
    "RING_OFF":              (0x100,      "A1_TRANSFER §2 (decoder+0x100 ring)"),
    "DECODER_VT_RVA":        (0x65F4730,  "D59 (ASLR-safe RVA vt-base)"),
    "WAVE_TABLE_RVA":        (0x0A9246E8, "A2_VINIT/RING (wave slot table)"),
    "WAVE_STRIDE":           (0x868,      "A1_TRANSFER/RING (FUN_145181e40)"),
    "WAIT_TIMER_TABLE_RVA":  (0x0AA31A7C, "FUN_144de2a30 (wait timer)"),
    "BITF_STOP":             (0x10,       "FUN_144de2a30 (+0xF8 & 0x10)"),
    "WAIT_TIMEOUT_MS":       (0xEA61,     "FUN_144ddab50 (60001 ms)"),
    "RING_MAX_WATCH":        (16,         "D59 fix (RING_MAX_WATCH 4->16)"),
}

# Inline `+ 0x...` literals allowed in each `*_fields` parse function (RE-verified).
# Anything outside these sets is reported as an undocumented offset -> FAIL.
EXPECTED_INLINE: dict[str, set[int]] = {
    "voice_entry_fields": {0x4, 0x8, 0xC, 0x10, 0x14, 0x18, 0x20, 0x28, 0x30, 0x38},
    "ring_fields": {
        0xC, 0x34, 0x38, 0x4, 0x8,       # ring + arr
        0xAC, 0xDC, 0x114,               # voice
        0xC0, 0xD0, 0x10,                # slot / hb / hdr
        0x4, 0xC,                        # hb +4 song, +0xC state
    },
    "cache_fields": {
        0xC8, 0x8, 0x4, 0xC, 0x8C, 0xA0, 0xB0,  # wave/cache (0xB0 stride)
        0x4, 0x8,                               # loadq head/tail
    },
    "decseek_fields": {
        0xF4, 0x10, 0x20, 0x4C, 0x50, 0x60,  # act / blk (0x60 stride)
        0x5B58, 0xC, 0xD0, 0xA8, 0x10, 0x18, 0xD4, 0xDC, 0xF9,
        0x1F, 0x46, 0x281, 0xFFFFFF01,         # gate_b8 math (not `+`, harmless)
    },
    "voice_mgr": set(),
    "handle_fields": {
        0x50, 0x608, 0x60C, 0x60E, 0x1E08, 0x2408, 0x2A08, 0x8, 0x2,
        0x94, 0x9C, 0x340, 0x348, 0x62A, 0x54, 0x78, 0x61C,
    },
    "parent_wave_handle": {0x340, 0x7C},  # D61: parent+0x7C, NOT deck+0x7C
}

# Pointer-arithmetic / stride expressions that MUST be present (regression guards D61/D62/D63).
EXPECTED_EXPR: dict[str, tuple[str, str]] = {
    "decseek_fields": ("0x60", "act*0x60 + 0x10 (D62 longlong* x8)"),
    "handle_fields":  ("(f.h as usize) * 8", "mgr+0x608+h*8 (A2_ISSUER)"),
    "voice_mgr":      ("m.usize(base + VOICE_MGR_RVA)", "D63 deref of DAT_14a924088 (no static BSS)"),
    "parent_wave_handle": ("read_u16(pp + 0x7C)", "D61 wave handle via parent+0x7C"),
}


def parse_int(s: str) -> int:
    return int(s.replace("_", ""), 0)


def fn_body(src: str, name: str) -> str:
    m = re.search(rf"\bfn\s+{name}(?:<[^>]*>)?\s*\([^)]*\)[^{{]*\{{", src, re.S)
    if not m:
        return ""
    start = m.end()
    depth = 1
    i = start
    while i < len(src) and depth:
        if src[i] == "{":
            depth += 1
        elif src[i] == "}":
            depth -= 1
        i += 1
    return src[start:i - 1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rs", type=Path, default=DEFAULT_RS)
    ap.add_argument("--report", type=Path, default=None)
    a = ap.parse_args(argv)
    src = a.rs.read_text(encoding="utf-8")
    fails: list[str] = []
    checked = 0

    # 1. Named constants (usize / u64 / u32 / u8, hex or decimal).
    consts: dict[str, int] = {}
    for m in re.finditer(
        r"^const\s+([A-Z0-9_]+)\s*:\s*(?:usize|u64|u32|u8)\s*=\s*(0x[0-9A-Fa-f_]+|\d+)\s*;",
        src, re.M,
    ):
        val = m.group(2)
        consts[m.group(1)] = parse_int(val) if val.startswith("0x") else int(val)
    for name, (want, source) in EXPECTED_CONSTANTS.items():
        got = consts.get(name)
        checked += 1
        if got != want:
            fails.append(f"CONST {name}: got {got}, expected {want:#x} ({source})")

    # 2. Inline offsets in each *_fields parse function.
    for name, allowed in EXPECTED_INLINE.items():
        body = fn_body(src, name)
        if not body:
            fails.append(f"FN {name}: not found in {a.rs.name}")
            continue
        # Matches `+ 0x...` only (skip comments).
        code = re.sub(r"//[^\n]*", "", body)
        for m in re.finditer(r"\+\s*(0x[0-9A-Fa-f_]+)\b", code):
            off = parse_int(m.group(1))
            checked += 1
            if off not in allowed:
                fails.append(f"OFFSET {name}: +{off:#x} undocumented (allowed: "
                             + ", ".join(f"{x:#x}" for x in sorted(allowed)) + ")")
        expr = EXPECTED_EXPR.get(name)
        if expr:
            needle, why = expr
            checked += 1
            hay = body + ("\n" + fn_body(src, "decseek_block_off") if name == "decseek_fields" else "")
            if needle not in hay:
                fails.append(f"EXPR {name}: missing `{needle}` ({why})")

    # 3. Regression guards: bootleg handle must never be read via deck+0x7C,
    #    BSS static mgr must never be used, low-24 absolute vtable check must be gone.
    guards = [
        ("read_u16(deck + 0x7C)", "D61: deck+0x7C is a decoy wave handle"),
        ("base + VOICE_MGR_RVA + VOICE_MGR_BASE_OFF", "D63: static BSS mgr read"),
        ("vt & 0xFF_FFFF", "D59: low-24 absolute vtable check"),
    ]
    for bad, why in guards:
        checked += 1
        if bad in src:
            fails.append(f"REGRESSION: `{bad}` present ({why})")

    lines = [
        "=== Session 108 probe offset audit (anti-INVALID gate) ===",
        f"source: {a.rs}",
        f"checks: {checked}, failures: {len(fails)}",
    ]
    lines += [f"FAIL: {f}" for f in fails]
    lines.append("RESULT: " + ("FAIL" if fails else "PASS"))
    text = "\n".join(lines) + "\n"
    print(text, end="")
    if a.report:
        a.report.write_text(text, encoding="utf-8")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
