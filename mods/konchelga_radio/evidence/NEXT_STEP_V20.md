# NEXT STEP v0.20.0 - revert the class-30 deviation + mandatory hooks (session 44)

Run9 REGRESSED vs run8: class-14 registration works (142 stations, visible) but 0 class-208 / 0
category / 0 playlist -> silence. Run8 (v0.18) had 181 class-208 hits and a working audio path.
Run9 changed 5 things at once; the admitted deviation is the prime suspect.

## Prime suspect: class-30 ref removed
+0x18 was set to 0xFFFFFFFF (class-30 0x230acf1d dropped) BEYOND the plan (class-30 was in KEEP).
class-30 is the category->program map read by 0x1cb250; without it category selection / playback init
can fail entirely (run9 has NO category, run8 cycled advert/ident). This is the most likely single
cause of losing class-208.

## v0.20.0 = v0.19.0 with class-30 RESTORED (--keep-class30)
Restore +0x18 -> 0x230acf1d and its relocation. Keep everything else from v0.19.0: class-14
registration, all 19 slots -> our TL 0x0f1bffd1, 10 category pairs -> music, probe auto-guard.
ONE variable reverted. native_author tests 7/7; read-back; install only our station, patched CLI.

## Hooks MANDATORY this run (read-only, VISE register_hook, no game writes)
run9 failed without them. Log:
- 0x242ea80: how many class-14 lists/stations walked; is our class-16 0xec536d31 processed?
- 0x14d88e0: (station, category, TL) registered into wrapper.
- 0x14d8ab0: item ptr + activity bit (our TL byte1=0x05 MUST set the bit).
- 0x1cb250 / 0x1cb460: chosen category / program.
- 0x245f090 / 0x1d29560: playlist TL / tracks enumerated (look for 0x0f1bffd1, 0x29c9079d, 0x8f405242).

## Decision tree
- playback returns + OUR music (all slots ours) -> SUCCESS; cosmetic title_id later.
- playback returns but stock content -> hooks show which slot/category is still stock; redirect it.
- still no class-208 -> class-14 path differs from the probe-patch path that gave playback in run8.
  Hooks reveal whether 0x242ea80 processes us and registers TLs. Fallback: revert to v0.18.0 probe-patch
  registration (confirmed playback) and register our TL into the wrapper via a verified runtime call
  to 0x14d88e0, or find the data-only wrapper path. Do NOT guess.

## Discipline
ONE variable per run. Keep our music TL (byte1=0x05, direct, our 2 tracks), class-19 RTT/RTB full grid,
AWC full beat grid, BankSizes, full class-16 infra (aligned + pad). Schedule NOT needed.
Rollback: staging-v0.18.0 + konchelga_probe_v018.dll.

## Report
evidence/run10-result.json + logs evidence/run10/ (incl. hook log), update PROJECT_STATE/CHANGELOG.
