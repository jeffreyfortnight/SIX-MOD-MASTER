# KONCHELGA FM / POSHLAYA MOLLY — session 27 report for the reviewer

Date: 18.12.2026. Goal unchanged: a **new** station, native sound from the game's audio engine;
no WASAPI/external player, no stock station/track/schedule edits, game folder read-only.
Convention: **verified by running** / **verified offline** / **hypothesis**.

## 1. Offline research was completed before any run (verified offline)

`evidence/stock-radio-sound-template.json` traces Flash FM (owner previously confirmed its normal
playback) from class-16 station → class-17 tracklist → class-2 SoundSet → class-15 track → kind-2
sound → schema-166 **class-8 header form** → sound-reference row → 21-byte class-12 sound leaf →
container/wave references → AWC. Every object's class, size, header, u32 fields, full hex and
reference offsets are recorded.

Key measured values:

- class-8 header form: `08 0B 00 01 02 AA AA AA AA AA A8 AA AA 00 00`, duration `u32` at `+0x0F`,
  marker `0C 01` at `+0x13`, sound-reference index at `+0x15`.
- class-12 sound leaf: 21 bytes, `hash_a=container` at `+0x02`, `hash_b=wave` at `+0x06`,
  `00 00 02` at `+0x0A`, then two sound-reference indices at `+0x0D/+0x11`.
- Flash FM's `good_4_u.awc`: container `0x819ECF49`, wave `0x4FA36BB9`, duration 169 590 ms —
  the values match `joaat("core.radiostation.flash_fm/good_4_u")` and `joaat("good_4_u")`.

Comparison (`evidence/stock-radio-sound-template.json` → `comparison`):

- Stock class-8 objects: **3048**; byte1=0 — **0**. Our v07: **3050**; byte1=0 — **2**, both ours.
- Stock exact `08 00` 12-byte no-header form: **0**. Our v07: **2**.
- Stock class-8 with `08 0B 00 01 02` header: **2840**.
- 28 stock class-8 objects have a last u32 that coincidentally indexes a class-12 object, but they
  are other multi-child layouts (sizes 22/25/26/31/34, byte1 3/11), not our exact form.
- Sound-reference table: base 198 193 rows; v07 still 198 193 — our writer added **zero** rows,
  while our class-8 child indices pointed past the table. This is the fixed defect.

Schedule (`evidence/schedule-linkage.json`): 40 080 `_0xA734530E` values, **0** matches with any
stock class-12 hash_a/hash_b or RadioSim stream hash; `_0x6098A50E` unresolved (1/80 coincidence
with a station hash). **No schedule row was added.**

## 2. Plan and fix (offline)

`evidence/EXPERIMENT_PLAN.md` fixed **N=1**: one change, one run. v0.9.0 changes only `sounds_common`:
class-8 header form, 6 new sound-reference rows by hash, 21-byte class-12 leaves. `music_common`,
labels, icon, registration DLL, `mods.ini` and schedule are untouched. Tests 6/6 OK; `readback` PASS;
stock objects byte-identical; `mod check` 0 errors; `verify --deep` 0 problems; installed
`sounds_common` SHA-256 `71a940cad34d79e9605d36dad7fa42723ca1c8c771c5cecf6c6ef663440fa6ad`.

## 3. Прогон 1 из 1 (verified by running — silence)

Owner's answer: **«Тишина»**. Registration/name/icon remain intact: `list patch: OK`, 142 stations,
`STATION MATCH … WheelPosition=24000`, `UI[24] match=true`.

Decisive offline signal in `logs/pack-region-reads.txt`: the only reads inside our pack region are
`0x6A556F000` (rel `0x9000`, pack base `0x6A5566000`), i.e. header/AWC tables. **Reads at or above
`0x6A5570000` (rel > `0xA000`) = 0.** The game still does not open track data in our AWC pack.
`vicerpf-mod-reads-all.txt` shows both changed config entries were read.

Conclusion: the stock-shaped sound graph is necessary but **not sufficient**. Track selection/stream
opening is still blocked upstream. No evidence for a schedule row and no stock edits were made.

## 4. Stop and residual hypotheses

N=1 is complete; **no run 2 was requested**. Stop conditions observed: no stock/schedule edits,
no WASAPI, no external player. Residual hypothesis for the next session: read-only hook on
`audRadioStation` track selection / audio-stream open with an exact signature check, to learn
whether the game asks for our wave hashes at all. «Header read» is not playback.

## 5. Bundle contents

- `resources/` — `music_v09.dat86.rel`, `sounds_v09.dat166.rel`, read-back, mod-check, verify logs.
- `evidence/` — stock sound template, schedule linkage, experiment plan, hashes, control-run facts.
- `logs/` — all artefacts of Прогон 1: probe, loader, launcher, pack-region reads, mod reads, list.
- No executable, key, whole stock archive, stock AWC or texture store is included.
