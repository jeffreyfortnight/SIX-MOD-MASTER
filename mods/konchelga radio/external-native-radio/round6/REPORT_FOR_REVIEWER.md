# KONCHELGA FM / POSHLAYA MOLLY — session 26 report for the reviewer (draft)

Date: 18.12.2026. Goal unchanged: a **new** station, native sound from the game's audio engine;
no WASAPI/external player, no stock station/track/schedule edits, game folder read-only.
Honesty convention: **verified by running** / **verified offline** / **hypothesis**.

**Current status: VERIFIED BY RUNNING — STILL SILENT.** The body/tracklist fix did not produce
sound. Stock stations work normally. No stock station, track, schedule or WASAPI workaround was added.

## 1. Independent offline re-check of `music_v07` (verified offline)

`evidence/station-body-fix.json` contains the full distributions and exact template bodies.

- 494 class-17 tracklists: `493 × 0x0A00`, `1 × 0` — the single zero is our
  `0x0F1BFFD1` tracklist.
- 144 class-16 stations: our `0xEC536D31` is the only one with `+0x14 == 0`.
  Stock `+0x14`, `+0x18`, `+0x30` are non-zero external references; float `+0x10` is `-2.0`
  for 121/144 (the others are 0.0/-1.0/1.0, still not our zero).
- Nuance recorded honestly: all-FF `+0x1C..+0x2C` is exact for the 84-byte template shape
  (1 stock template + ours); larger stock class-16 bodies use some of those fields for real refs.
  Our body had all zeros there, which is not a valid stock pattern.
- Shared infrastructure resolved by field usage, not invented:
  `0x52286504` (class-21, 55 stations at `+0x14`), `0x3A273640` (class-30, 114 at `+0x18`),
  `0xC76F5BDA` (kind-32 external row only, 132 at `+0x30`), `0xDA766FFD` (class-22,
  optional trailing rule at `+0x54`, 9 stations), `0x2BE42A81` (class-28 category, 93 at `+0x50`).
- Templates: `0x23F2399C` (84 B, direct TL `0x2680476B`, no trailing rule) and
  `0x1C9B892D` (92 B, direct TL `0x5C26A422`, trailing category rule). We follow the 84-byte one.

## 2. Writer fix (verified offline)

`native/tools/native_author.py` now writes:

| Field | Value |
|---|---|
| class-16 `+0x10` | float `-2.0` (`00 00 00 C0`) |
| class-16 `+0x14` | existing row `0x52286504` (kind 4), reused by hash |
| class-16 `+0x18` | existing row `0x3A273640` (kind 4), reused by hash |
| class-16 `+0x1C..+0x2C` | `0xFFFFFFFF` |
| class-16 `+0x30` | existing row `0xC76F5BDA` (kind 32), reused by hash |
| class-16 `+0x34/+0x38/+0x3C/+0x40` | `0 / 0 / 1 / our tracklist` |
| class-16 `+0x44/+0x48/+0x4C/+0x50` | `0xFFFFFFFF / 0 / 0 / 0` |
| class-16 `+0x00` | unchanged `10 00 A0 AA AA 00 00 00` |
| class-17 `+0x10` | `0x0A00` |

Only relocation offsets are added for the reused rows; no duplicate external rows and no
new infrastructure objects are authored. `verify_graph` fails closed on a duplicate or
on a shared row that is not from the base. `test_native_author.py` — **6/6 OK**.

## 3. Build and install (verified offline)

- Rebuilt from the **original** base resources; `readback` PASS, +7 music / +4 sound objects;
  every stock object byte-identical at its original offset.
- New `music_common` SHA-256 `2d65cf224697f0bbef4f1b8dfba16b696175eaf831a2ca925798fbb6d403b5f3`
  (11 031 475 B); `sounds_common` unchanged
  `85f36cfbaf72d1e576cee9d3cf06403bb272f8e44327aa870b0552e12e5bceac`.
- Mod installed as **v0.8.0**, 20 files; `music_common` inside installed `audio.rpf` matches.
  `mod check` — 0 errors, 2 expected warnings; `verify --deep` — `audio.rpf` 0 problems,
  `data.rpf` 0 problems, `ttdb_ui.ttpf` 0 problems.
- Unchanged: `konchelga_probe.dll` `2984b976…38c3`, `vicerpf_mods.dll` `0d09b392…`,
  `custom_radio.dll` `681bc7de…`, `mods.ini` `custom_radio.on = 0`.

## 4. Control run (verified by running — owner observation)

Owner's report after the v0.8.0 run: «Запустил игру, проверил радио. Игровые станции в полном
порядке. Наш мод по прежнему только иконка станции и название, звука нет».

- **Sound verdict: SILENCE.** Both body defects are fixed and read-back proves the new bytes, but
  they are **not sufficient**. Stock radio is unaffected and plays normally.
- `logs/konchelga-probe.log`: `list patch: OK`, `count 141 -> 142`, `m_TotalStations=142`,
  `m_NumWheelStations=23`, `STATION MATCH … WheelPosition=24000`, `UI[24] … match=true`.
  Registration, name and icon remain intact after the body fix.
- `logs/vicerpf-mod-reads-all.txt`: `audio.rpf` 559 reads / 13 entries / 4 changed by mods;
  the changed `music_common` entry `721304c4e3b39fd6` **was read**. `data.rpf` 612 reads / 496
  entries / 0 changed by mods (loader log), `ttdb_ui.ttpf` 2 reads with no texture reads —
  same pattern as v0.7.0, where the Russian label was nevertheless visible in game.
- No DirectStorage request log is available under VODKA v0.7.7, so «music_common was read» is
  **not** evidence that our AWC banks were opened or decoded.

Per the stop condition: preserve logs, do not edit stock schedules/stations/tracks, no WASAPI.
The next safe step is a read-only hook on track selection / audio-stream open with an exact
signature check, to learn whether the game requests `budu_tvoim_pesikom.awc` / `rayskiye_tsvety.awc`.

## 5. Bundle contents

- `resources/` — `music_v08.dat86.rel`, read-back and check/verify logs. `sounds_common` did not change
  and is not duplicated here.
- `evidence/` — `station-body-fix.json`, SHA-256 list.
- `logs/` — to be filled from the v0.8.0 control run before push.
- No executable, key, whole stock archive, stock AWC or texture store is included.
