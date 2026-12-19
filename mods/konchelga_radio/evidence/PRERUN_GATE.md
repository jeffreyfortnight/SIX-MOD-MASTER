# MANDATORY pre-run verification gate (session 45) - no game run until PASS

Runs 9 and 10 were wasted by agent bugs that an offline check would have caught (class-30 removal;
hook prologue arrays short by 1-2 bytes). From now on NO owner game run is requested until every
check below passes. Tool: tools/prerun_verify.py (added this session).

## Step 0 - fix the hooks (independent audit found MORE than the prologue bug)
1. Fill kExp1..kExp5 to exactly 16 bytes (correct 16th bytes in evidence/run10/ANALYSIS.md:
   0x14d88e0 ...0F; 0x14d8ab0 ...44; 0x1cb250 ...68; 0x1cb460 ...C5; 0x245f090 ...74).
2. A1: detour0 (0x242ea80) MUST call orig(mgr, list) as fn2_t - it currently drops the list arg.
3. A2: detour0 count = u8 at list+5 (not rd32).
4. A3: 0x242ea80 hook had ZERO calls in run10 - verify the RVA/role and install timing; it must fire.
5. A4: 0x1d29560 first arg is not class-17 - re-RE its signature before trusting its log.
6. Compile hooks /W4 /WX (warnings as errors), no warnings.

## Step 1 - OFFLINE pre-run verify (must PASS)
python mods/konchelga_radio/tools/prerun_verify.py --exe <game_scarlett_master.exe> ^
   --hooks mods/konchelga_radio/vise/konchelga_runtime_hooks.c ^
   --music <built music_common.dat86.rel> --report work/prerun/report.json
It reads the ACTUAL exe bytes at every hooked RVA (PE RVA->offset) and compares to the expected
arrays (catches short arrays AND wrong bytes), checks detour arg counts vs the RE signature table,
and verifies the data build: class-14 count=142 + our ref at +0x23C, class-16 +0x18 -> class-30
0x230acf1d (restored), class-16 off mod4==0, our TL (byte1 & 3) != 1 / eligible=true / count=2 /
+0x44=FFFFFFFF, and eligible_slots >= 1 (at least one bit-clear slot with tracks; session 46:
run 11 proved bit-set items are SKIPPED by 0x245f090/0x93560, so the old check `byte1&3==1`
was inverted).
Exit nonzero / PASS=false => DO NOT RUN. Fix and re-verify.

## Step 2 - hook registration gate (at load, BEFORE the listening run)
After install, load to the point where VISE registers hooks and capture konchelga_runtime_hooks.log.
ALL 7 hooks must be status=ok(0). If any not_found -> fix prologue/role, re-verify, reload. Only when
7/7 ok(0) AND the hooks actually fire (class14_walk has call lines) proceed to the owner listening run.
(run10 failed this gate: 5/7 not_found and 0x242ea80 zero calls - the listening run was wasted.)

## Step 3 - owner listening run (only after Steps 1-2 PASS)
v0.21.0 = v0.20.0 data (class-30 restored, class-14 reg, 19 slots ours, music pairs) + FIXED hooks.
Data unchanged from v0.20.0; only hooks fixed, so this run finally gives attribution data:
does 0x242ea80 walk our station, does 0x14d88e0/0x14d8ab0 register our TL with the activity bit,
does 0x1cb250/0x1cb460 select music, does 0x245f090/0x1d29560 enumerate our tracks.
POSHLAYA MOLLY ~60-120 s; copy logs incl. konchelga_runtime_hooks.log to evidence/run11/run/.

## Discipline
One data variable per run. The hooks are diagnostics, not a data change. Never request a run with
known-unverified hooks or a FAIL pre-run report. Report: evidence/run11-result.json + PROJECT_STATE/
CHANGELOG. Rollback: staging-v0.18.0 + probe v0.18.

## Session 45 execution status

- Step 0: DONE — hook source fixed (prologues, `fn2`, u8 count, container TL), `/W4 /WX` clean.
- Step 1: **PASS** — `evidence/run11/setup/prerun-report.json` (7/7 hook prologue match,
  arity OK, data-build OK).
- Step 2: PENDING — gate-only game load requested; no listening run until 7/7 `ok(0)` and
  `class14_walk` call rows are captured in `konchelga_runtime_hooks.log`.
- Step 3: NOT REQUESTED.

## Session 46 status (after run 11)

- Run 11: hooks 7/7 `ok(0)`; 6/7 produced data. `class14_walk` 0 calls is explained (InitStations
  registers wrappers through sibling `0x242ecb0`; `0x242ea80` sits behind a lookup guard that
  returns 0). Gate criterion "class14_walk must have rows" is therefore retired; Step 2 now means:
  7/7 `ok(0)` + registration rows for our station (`wrapper_register_tl station=0xec536d31`).
- Run 11 found the blocker: our TL `byte1=0x05` sets the wrapper bit and `0x245f090`/`0x93560`
  SKIP bit-set items, so the gate `0x4f22990` stayed 0 and `0x245ddb0`/`0x1cb250` never ran.
- v0.22.0 (single data variable `byte1 0x05 -> 0x04`): Step 1 **PASS** with the corrected TL
  check — `evidence/run12/setup/prerun-report.json`; installed; awaiting run 12
  (`evidence/run12/RUN12_INSTRUCTIONS.md`).

## Session 47 status (after run 12)

- Run 12: the v0.22.0 TL `byte1=0x04` passed the wrapper gate; music category selected, 2 tracks
  enumerated; stream start fails (`0x245e150` path) -> silence.
- Hooks v0.3.0: 11 read-only hooks (7 old + `0x245e150`, `0x11b0a90`, `0x2199c0`, `0x4f22990`).
  Gate: `prerun_verify.py` now parses multi-digit `kExp10`; `SIGNATURES` has arities 2/3/1/1.
  Step 1 **PASS** — `evidence/run13/setup/prerun-report.json` (11/11 prologue, arity 0).
  Awaiting run 13 (diagnostic, data unchanged): `evidence/run13/RUN13_INSTRUCTIONS.md`.

## Session 48 status (after run 13)

- Run 13: hooks v0.3.0 armed 11/11, diagnostic data captured, BUT per-station hooks `0x2199c0` and
  `0x4f22990` (called for all 142 stations from job threads) caused ~1 fps in gameplay and slow world
  load. Removed. Rule: never hook per-station per-tick functions.
- Hooks v0.3.1: 9 read-only (7 base + `0x245e150`, `0x11b0a90`). Gate PASS (9/9 prologue, arity 0).
- Data v0.24.0: wave/stream name = bank name (stock convention). Gate PASS; installed; awaiting run 14.
