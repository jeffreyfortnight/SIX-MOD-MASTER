# KONCHELGA FM / POSHLAYA MOLLY — session 28 report for the reviewer

Date: 18.12.2026. Goal unchanged: a **new** station, native sound from the game's audio engine;
no WASAPI/external player, no stock station/track/schedule edits, game folder read-only.
Convention: **verified by running** / **verified offline** / **hypothesis**.

This round is a **diagnosis-only** round: no mod data, graph, registration logic, schedule or game
file was changed after the offline preparation. The only new binary is the read-only diagnostic
DLL built from `native/probe/konchelga_diag.rs` (the session-24 copy-on-write list patch plus
memory dumps). Exactly **one** owner run was requested: «Прогон 1 из 1: диагностика (не фикс)».

## 1. Offline surfaces checked before the run (verified offline)

`evidence/radio-tuning-surfaces.json`: extracted and independently parsed 7 tuning/metadata ZMTs
(`poppedradioprofiles.zmt`, `poppedprofiles.zmt`, `scannerreportmetadata.zmt`,
`scannerreportgamestatemappings.zmt`, `police_scanner*.zmt`, `radiostationmetadata.zmt`).
Only `radiostationmetadata.zmt` contains station hashes (24 stock ones; ours is added only by our
mod's patch.json). `0x6098A50E` and `0xA734530E` are **PSCH/LSCH field-name hashes** of generic
container/song structs, not station identifiers.

`evidence/schedule-linkage.json` now includes `session28_hypothesis_checks`: 79 schedule IDs and
405 unique song hashes were compared against 27 candidate groups (station hashes, joaat of our
station label/name/category/pack/slug, our track/bank/title/artist names, our new audio-config
object hashes and their u32 fields). Only `0xACBC6409` (Worldwide FM) coincides with one schedule
ID; no song hash matches ours. **No schedule row was added.**

`evidence/static-signature-check.json`: Capstone over `audRadioStation` ctor RVA `0x01984410`
and base RVA `0x01984660` shows no vtable store in the station object (the base writes zero to
`+0x0`). No exact method signature was found, so the optional stream hook was **not** armed.

## 2. Runtime observation, one run (verified by running)

Diagnostic DLL SHA-256:
`1ad11875d748a5909f315bc9f972e2a1b9c516f15a630247cc2e8278e0ca5544`.
It kept the exact 141-ID guard and copy-on-write list patch, all three byte-signature checks,
and dumped 0x660 bytes of our station (`0xEC536D31`) and Flash FM (`0x89290E4E`) every 2 s.
36 ticks were captured before the owner closed the game (~72 s).

Owner result: **our station still silent, name and icon present; stock radio fully normal.**

Confirmed intact: `list patch: OK`, 142 stations, `STATION MATCH`, `UI[24] match=true`;
settings pointer `+0x360` -> our class-16 object; category pointers `+0x370/+0x378` -> class-28
`0x2BE42A81`; class-32 playlist objects at `+0x020/+0x028`; class-13 voice-like object at `+0x1A8`.
Playback counters at `+0x600/+0x60C` advance from 0 to `0x59` by t=38 s and to `0x323` by t=72 s.
So the station is selected, its playlist exists and its timeline/scheduler is running.

Decisive difference: the playing control holds two stable **class-208** objects at `+0x030/+0x038`
(`0x2930fc680`, `0x2930fbae0`, first qword `0x00007fffcb80a2d0` = game-image vtable-shaped
pointer) throughout the window. Our station **never** gets them: those fields point into the
`0x100000000` sentinel/allocator-index region (`+0x038` stays null). In the loader log the only
reads inside our pack (base `0x6A5566000`) are at rel `0x4000/0x5000/0x9000` (header/tables);
reads at or above rel `0xA000` (`0x6A5570000`) = **0**.

Full evidence and line-level facts: `evidence/playback-gate-diagnosis.json`.

## 3. Gate and its evidence boundary

**Localized gate (verified by running):** after station selection, playlist creation and scheduler
advance, at **stream open / voice-object creation**. Our station never binds the class-208
stream/voice objects that the playing control has, and the game never reads our AWC track data.

**Not proven (hypothesis):** which exact call rejects the stream — bank lookup/BankSizes,
sound-reference resolution, stream allocation or voice allocation. The diagnostic DLL was
read-only and had no confirmed signature for a hook, so this session does not claim it.

Excluded by this run: registration, name/icon, settings, category, playlist construction,
scheduler timing, stock playback.

## 4. Stop conditions observed

No game file write, no stock object or schedule edit, no WASAPI/external player, no speculative
hook, exactly one numbered run. No fix was applied. The previous DLL and log are in `work/backup/`.

## 5. Bundle contents

- `logs/` — probe dumps, loader log, launcher log, mod reads/list, pack-region reads, MANIFEST.
- `evidence/` — tuning surfaces, schedule linkage re-check, static signature check, experiment
  plan, playback-gate diagnosis.
- `bin/` — diagnostic DLL and its source. No game executable, key, stock AWC, whole archive or
  texture store is included.
