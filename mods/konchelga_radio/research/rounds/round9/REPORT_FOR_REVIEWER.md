# KONCHELGA FM / POSHLAYA MOLLY — session 29 report for the reviewer

Date: 18.12.2026. Goal unchanged: a **new** station with native game-engine sound; no WASAPI,
no stock station/track/schedule edits, game folder read-only, extraction into `work/`.
Convention: **verified by running** / **verified offline** / **hypothesis**.

**Result: the experiment failed and was rolled back.** One owner run was requested and performed
(«Прогон 1 из 1»). The station lost its name and icon in the radio wheel and remained silent;
stock radio was normal. The previous v0.9.0 was reinstalled before any second run.

## 1. Offline reverse, before the run (verified offline)

`evidence/class17-wave-def-reverse.json`:

- Stock naming rule: class-12 `+0x02` = joaat(`<pack>/<bank>`), `+0x06` = joaat(stream name),
  low 29 bits = AWC stream ID. Proved on **3 different radio stations** (Flash FM `good_4_u`,
  Emotion `angel_of_the_morning`, Back Country `polk_salad_annie`) with freshly extracted AWC.
- All **2289/2289** stock radio class-8 → class-12 chains resolve their two sound-reference rows
  to the **same two** class-17 objects: row 177187 → `0xB301223E` (18 B, `u32@4=1`) and row
  177188 → `0x20E07DFF` (18 B, `u32@4=0x102`). Both have bytes `11 11 00 40 …`, no external refs.
- Bank/wave name hashes have **no** objects in the base resource; the two shared definition hashes
  are not resolved by the name index or the executable strings, and are reported as measured
  constants, not named.

**Deviation from the task:** it proposed authoring per-name class-17 objects keyed by our
`0xCD340973`/`0x7CA79C8F`/`0x1DA1805C`/`0x977C8C51`. That contradicts the measured 2289/2289
stock convention. Per the owner's "no invented facts" rule, the writer reuses the existing
shared definitions and fails closed if they are absent or changed. `native_author.py` tests 7/7,
read-back PASS, stock objects byte-identical, `mod check` 0 errors, `verify --deep` 0 problems.
Built sounds SHA-256 `d38c1444…3be3fbe`, music unchanged `2d65cf22…403b5f3`; installed files
matched the build before the run.

## 2. The one run (verified by running)

Owner: empty cell — no image, no name; the slot toggles on/off; no sound; stock radio normal.

Probe log (`logs/konchelga-probe.log`):

- Registration survived: `list patch: OK`, 142 stations, `STATION MATCH`, station object present
  with `NameHash=0xec536d31`, `WheelPosition=24000`.
- **UI data broke:** `m_UIStations.m_Count=24` (session 28: 25), `ui_item_konchelga=absent`,
  `GetRadioStationUiData(0xEC536D31)` returned `0xa5a5a5a5` (session 28: `0xec536d31` plus our
  icon `0x0f1bd6be66f3a428`).
- Playback did not improve: no AWC data read of our pack, no class-208 objects on the playing
  control's `+0x030/+0x038`; our counters still advance, so the scheduler still runs.

`evidence/control-run-facts.json` holds the line-level facts and the session-28 comparison.

## 3. Conclusion and boundary

**Verified by running:** pointing our class-12 sref rows at the shared stock class-17 definitions
did **not** open the audio stream and additionally broke the UI-data lookup for our station.
**Hypothesis, not proven:** which step converts the changed sound-reference resolution into a
failed `GetRadioStationUiData` lookup. No new hook or speculative fix was applied; the exact
stream-open gate from session 28 remains the next thing to observe with a signature-verified
read-only hook (separate task).

## 4. Stop conditions and rollback

Exactly one numbered run; no second run requested; no game-file write; no stock/schedule edit;
no WASAPI; no speculative hook. v0.9.0 was reinstalled from the saved package, and the installed
`sounds_common` SHA-256 matches the previous v0.9.0 build `71a940ca…440fa6ad`.

## 5. Bundle

- `resources/` — v0.10.0 music/sounds and read-back, build/install/check/verify/rollback logs.
- `evidence/` — class-17 reverse, build evidence, three-station examples, sref resolution,
  session-29 plan (N=1), facts of the single run.
- `logs/` — probe, loader, launcher, mod reads/list, pack-region note.
