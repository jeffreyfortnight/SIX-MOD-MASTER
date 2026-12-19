# NEXT STEP - tracklist form was wrong (session 41): the real fix

Recap: run6 (full Flash FM descriptor clone) gave class-208 + native sound (stock LAZY via a reused
stock tracklist). Descriptor form was the play-trigger gate. run7 pointed the music slots to OUR
tracklist 0x0f1bffd1 -> silence. So the gate is now our TRACKLIST object itself.

## Root cause (measured from base music_common)

Stock MUSIC tracklists are class-17 DIRECT arrays, e.g. LAZY 0xd3413af0 (80 B):
  +0x00: 11 04 80 aa aa 00 00 00 | +0x08: b2 | +0x10: 0x0a00 | +0x14..+0x43: 0
  +0x44: FF FF FF FF | +0x48: count=1 | +0x4C: [0x2445]  (class-15 track ext-row idx, relocation)
Multi-track 0x20388d12 (92 B): byte1=05, +0x44=FFFFFFFF, +0x48=count=4, +0x4C=[4 track idx].
Our tracklist used +0x44 -> class-2 sound-set, +0x48=0 (the round13 hypothesis). That is NOT a music
tracklist. The engine reads zero tracks from it -> silence. Fix: author the DIRECT stock form.

## Correct 2-track tracklist template (84 B)

  11 05 80 aa aa 00 00 00   class17, byte1=05 (mirror multi-track stock; 04 also valid - verify)
  b2 00 00 00               +0x08 = 0xb2 (mirror Flash FM; verify if station-specific)
  00 00 00 00               +0x0C
  00 0a 00 00               +0x10 = 0x0a00
  00 ... (zeros +0x14..+0x43)
  ff ff ff ff               +0x44 = 0xFFFFFFFF
  02 00 00 00               +0x48 = count = 2
  r1 r2                     +0x4C,+0x50 = ext-row indices of our class-15 tracks (kind 4), relocations
Remove the class-2 sound-set object 0x4a69ca61.

## Build v0.18.0

1. native_author.py: replace the class-2-set tracklist authoring with the DIRECT form above.
   Register a relocation for each +0x4C track entry. Read-back: graph station->tracklist->tracks->
   sound->leaf->AWC; verify +0x44=FFFFFFFF, +0x48=count, entries resolve to our class-15.
2. Keep the full Flash FM class-16 descriptor clone (4-byte aligned, pad). Point the music-category
   tracklist slots (+0x40/+0x4C/+0x58/+0x64/+0x70/+0xD0/+0xDC) to our corrected tracklist.
3. RECOMPUTE the station external row and probe STATION_LIST_ID (class-2 set row removed -> shift).
4. Keep class-19 RTT/RTB (full grid), AWC (full beat grid), BankSizes. Tests 7/7.
5. Install only our station, patched CLI. Run N=1: POSHLAYA MOLLY ~60-120 s.

Expected: OUR tracks play fully and natively. If a stock title shows on the wheel, that is the
title_id=0x3EB placeholder (cosmetic, fix separately). If still silent, capture which tracklist slot
the engine selects and whether +0x4C entries resolve (probe), and compare byte-for-byte to 0xd3413af0.

## Not schedule
Stock tracks played on our station with no schedule row of ours -> radioschedule.zmt is NOT the gate.

## Report
evidence/run8-result.json + logs evidence/run8/, update PROJECT_STATE/CHANGELOG. Rollback on regression.
