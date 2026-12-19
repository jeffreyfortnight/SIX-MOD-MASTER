# NEXT STEP - one-field fix: tracklist +0x08 (session 42)

> **SUPERSEDED by session 43.** `+0x08` is an external-row index, not a literal
> category id. Our row 98218 already resolves to music `0x2be42a81`, so writing
> `0xb2` literally is a no-op. See `SESSION43_PLAN.md` and `run9-result.json`.

Run 8: our station plays a full native Flash FM broadcast (DJ/jingles/stock music) non-stop, but NOT
our music. The 7 music slots point to our tracklist, yet the engine did not select it.

## The bug (measured)

Our tracklist 0x0f1bffd1 +0x08 was set to 0x2be42a81 (the category HASH). WRONG.
Stock direct-form class-17 music tracklists use +0x08 = 0xb2 (178): measured distribution 178 x89
(dominant music id); other values are other categories. The LAZY tracklist 0xd3413af0 that PLAYED in
run6 has +0x08 = 0xb2. The category hash 0x2be42a81 is never a +0x08 value.
With the wrong +0x08 our tracklist is not a valid music tracklist -> engine skips it -> the cloned
stock class-31 program plays Flash FM content. In run6 a valid stock tracklist (+0x08=0xb2) at +0x64
WAS selected and played.

## Fix (v0.19.0) - one field

Set our tracklist +0x08 = 0xb2 (178). Keep:
  byte1=0x05, +0x10=0x0a00, +0x44=0xFFFFFFFF, +0x48=2, +0x4C/+0x50 = our class-15 ext-row indices.
Everything else unchanged from v0.18.0: full Flash FM descriptor clone (4-byte aligned), class-19
RTT/RTB (full grid), AWC (full beat grid), BankSizes, probe STATION_LIST_ID=0x00217FAE.
native_author tests 7/7. Install only our station, patched CLI.

Run N=1: POSHLAYA MOLLY ~60-120 s. Expected: OUR two tracks play fully and natively (the engine
selects our valid music tracklist exactly as it selected LAZY in run6).

## Fallback (only if stock music still plays)

The cloned stock class-31 program (+0x24/+0x28) may override music selection. Then set descriptor
+0x24/+0x28 = 0xFFFFFFFF (remove the stock program; 4/22 visible stock stations lack class-31 and still
broadcast), keep class-56 (+0x1C)/class-3 (+0x20) trigger + our tracklist slots. One variable per run.

## Cosmetic
title_id=0x3EB shows a stock title on the wheel; fix after playback works.

## Report
evidence/run9-result.json + logs evidence/run9/, update PROJECT_STATE/CHANGELOG. Rollback on regression.
