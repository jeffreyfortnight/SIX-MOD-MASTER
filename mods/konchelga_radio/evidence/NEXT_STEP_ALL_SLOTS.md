# NEXT STEP - replace ALL stock content with ours (session 42)

> **Partially superseded by session 43.** Fix 1 (all content slots) was applied,
> together with class-14 registration and music category pairs. Fix 2 (literal
> `+0x08=0xb2`) was rejected as a no-op: `+0x08` is a relocation row index.
> See `SESSION43_PLAN.md`.

Run 8: our station broadcasts stock Flash FM content (music/DJ/jingles/ads) non-stop, native sound.
The audio path WORKS. The engine plays the STOCK tracklists still in the descriptor clone: v0.18
redirected only 7 music slots; the other 12 tracklists + category pairs are still stock Flash FM.

## Fix 1 - redirect every content slot

Point ALL content-bearing tracklist slots in the full descriptor clone to our tracklist (or empty
the stock music/DJ/jingle/ads slots). Read each stock tracklist from base music_common to identify
which carry music - do not assume only the 7 are music. Goal: the ONLY broadcast content is our music.
If you redirect non-music slots to our music tracklist, also set their category pairs (class-28 +
class-23) to the music category so our music is not treated as talk/ads.

## Fix 2 - tracklist header +0x08 (likely why our 7 slots were not selected)

Our tracklist +0x08 = 0x2be42a81 (category hash). Stock Flash FM MUSIC tracklists use +0x08 = 0xb2
(178), a small index, NOT a hash:
  LAZY 0xd3413af0: +0x08=0xb2, byte1=04, +0x10=0x0a00, +0x44=FFFFFFFF, +0x48=count, +0x4C=track idx
  main 0x62ceee4d / multi 0x20388d12: +0x08=0xb2
Clone a stock music tracklist header VERBATIM and only swap the +0x4C track array to our 2 tracks
(0x29c9079d, 0x8f405242). Do not guess +0x08; mirror 0xb2. byte1=04/05 mirror stock.

## Keep

Full class-16 play-trigger infrastructure (class-3/31/56/21/22/30, 4-byte aligned + pad), class-19
RTT/RTB (full grid), AWC (full beat grid), BankSizes, probe STATION_LIST_ID=0x00217FAE (row 98222).

## Build v0.19.0 + run

native_author tests 7/7; read-back graph station->tracklist->our tracks->sound->leaf->AWC; install
only our station, patched CLI. Run N=1: POSHLAYA MOLLY ~60-120 s - our tracks loop, native world
sound, track change continues. Capture which tracklist slot the engine selects (probe).

Expected: our 2 tracks loop as the only content. title_id=0x3EB shows a stock title (cosmetic, fix
later). If stock content still plays, a slot was missed - dump the descriptor refs and verify every
content slot points to 0x0f1bffd1.

## Report
evidence/run9-result.json + logs evidence/run9/, update PROJECT_STATE/CHANGELOG. Rollback on regression.
