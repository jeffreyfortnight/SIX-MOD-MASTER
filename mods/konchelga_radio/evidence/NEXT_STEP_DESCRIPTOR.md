# NEXT STEP - descriptor form (session 39): why our station never opens the stream

Run 5: class-19 metadata populated (playlist +0xB8 count=1, +0xC8 non-empty), class-13 present,
AWC proven playable (Flash FM, run 4) - yet our station still has NO class-208 and 0 AWC reads.
The gate is BELOW playlist population, at the play-trigger.

## Measured difference (stock-radio-sound-template.json)

Flash FM class-16 descriptor: 47 external refs, classes [3,17,21,22,23,28,30,31,56]:
- +0x1C class-56, +0x20 class-3, +0x24/+0x28 class-31 x2, +0x40 tracklist, +0x4C..+0x7C 6+ extra class-17.
Our class-16: 100-byte clone of WWFM 0xACBC6409 (~6 refs), NO class-56/3/31 and no extra class-17
(+0x1C..+0x2C = 0xFFFFFFFF).

## Unification hypothesis (explains every run)

WWFM (our template) is a minimal SCHEDULE-driven station: its hash is in radioschedule.zmt
(schedule-linkage, 1/79). Flash FM is a FULL self-playing station (class-3/31/56). We cloned the
minimal WWFM descriptor but added no schedule row, so neither play path fires -> silence.
Registration/UI/playlist/timeline work; the play-trigger does not.
(Session 32 refuted only the MINIMAL form, never the FULL form.)

## Experiment B-lite (one variable = descriptor form, no new object authoring)

1. Read the full Flash FM class-16 object from base music_common (0x89290E4E, data_offset 0x00113654, 47 refs).
2. Create a NEW class-16 object for our station as a copy of those bytes; change ONLY:
   +0x08 -> 0xEC536D31 (our hash), +0x0C -> 24000 (WheelPosition), +0x40 -> our tracklist 0x0F1BFFD1.
   Leave the other refs (class-3/31/56/22/23/28 + extra class-17) stock. Do NOT modify Flash FM.
   Add our external-row (hash, kind 4) as before.
3. class-19 (RTT/RTB), AWC (full grid), BankSizes - unchanged from v0.15.0.
4. Read-back: object size, all refs valid, no out-of-bounds (pad if needed). native_author tests.
   Build v0.16.0, install only our station with the patched CLI.
5. Run N=1: POSHLAYA MOLLY ~40 s. Measure class-208 (+0x030/+0x038), AWC reads, audibility.

Outcome: any sound (even mixed stock Flash FM tracks via reused refs) -> descriptor form is the gate;
then refine to our tracks only. Silence -> form is not the gate -> Path A.

## Path A (fallback): schedule row

If B-lite is silent, decode the radioschedule.zmt format from a stock sample (WWFM/Flash FM) and add
ONE row for our station (hash 0xEC536D31 + our sound hashes). Do not guess blindly; decode from
evidence/schedule-evidence.json + the extracted radioschedule.zmt.xml.

## Report
evidence/run6-result.json + logs evidence/run6/, update PROJECT_STATE/CHANGELOG. Rollback on regression.
