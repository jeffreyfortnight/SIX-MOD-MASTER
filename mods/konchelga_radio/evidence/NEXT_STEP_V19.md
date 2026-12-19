# NEXT STEP v0.19.0 - real registration via class-14 + music-only content (session 43)

## Correction accepted
My +0x08=0xb2 literal fix was a NO-OP (agent SESSION42 5.1 is right): tracklist +0x08 is a relocation
ROW INDEX. Stock LAZY raw 0xb2 -> ext row 178 -> music category; our v0.18 row 98218 -> SAME music
category. Our tracklist is already correctly music-categorized. Drop the +0x08 literal change.

## Root cause (main candidate, from agent RE + run8 logs)
Run8: our station cycles advert/ident categories, NEVER music; our TL/tracks never appear; class-208
active (audio works). Wrappers are populated ONLY via class-14 lists (0x1dff140 -> 0x242ea80 ->
0x14d88e0 -> 0x14d8ab0; activity bit iff TL byte1&3==1). Our class-16 is NOT in class-14 0x14da885c
(count 141, byte-identical to base). The probe patches the derived heap list (creates the runtime
station) but NOT the class-14 object that registers TLs into the wrapper -> our wrapper has no TL ->
music has no tracks -> fallback to advert/ident.

## Fix TZ3 (primary) - authoritative data-only registration
1. In music_common, modify class-14 0x14da885c: count byte+5 141->142; append our class-16 ext row
   (98222) as a 4-byte ref at +0x08+141*4 (=+0x23C); add its relocation; object 572->576B.
2. native_author: add a patch-existing-object mode that rebuilds music_common with the 576B class-14,
   recomputing shifted offsets/relocations, preserving every other object byte-for-byte. Read-back:
   stock 141 refs unchanged + our ref appended; all stations resolve.
3. DISABLE the probe list-patch (class-14 now registers us natively -> 142 stations; patching again
   would double-register). Probe = pure telemetry. Verify m_TotalStations=142 WITHOUT patch.
4. 0x242ea80 now registers our TLs into our wrapper (byte1=0x05 -> active bit) -> music selectable.

## Fix TZ2 - music-only content (so ONLY our music broadcasts)
The cloned stock class-30 program + 12 non-music stock TL slots still play stock advert/DJ/idents.
Read EVERY stock TL from base; redirect ALL content-bearing TL slots in the clone to our tracklist
and set their category pairs (class-28/class-23) to music 0x2be42a81 (or author a music-only class-30
program). Goal: the only broadcast content is our 2 tracks.

## Keep
Full class-16 play-trigger infra (class-3/31/56/21/22/30, 4-byte aligned + pad); our music TL
(byte1=0x05, direct array our 2 tracks 0x29c9079d/0x8f405242, +0x08->music row); class-19 RTT/RTB full
grid; AWC full beat grid; BankSizes. native_author tests 7/7.

## Optional read-only hooks (confirm, no game writes)
0x14d88e0 / 0x14d8ab0 (wrapper item + activity bit), 0x242ea80 (stations walked), 0x1cb250/0x1cb460
(chosen category/program), 0x245f090/0x1d29560 (playlist TL/tracks). Use if music still not selected.

## Build + run
v0.19.0, install only our station, patched CLI. N=1: POSHLAYA MOLLY ~60-120 s. Expected: our 2 tracks
loop as the ONLY content, native world sound, track change continues. title_id=0x3EB cosmetic later.

## Not schedule
Refuted: stock tracks played on our station with no schedule row of ours.

## Report
evidence/run9-result.json + logs evidence/run9/, update PROJECT_STATE/CHANGELOG. Rollback on regression.
