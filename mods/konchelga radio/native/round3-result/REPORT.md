# KONCHELGA FM — round 3 result

**Scope:** native data-only correction of run D, two owner tracks only. No stock station, stock track, stock schedule, WASAPI, DSP, external player, or external fade/panning is used.

## Status language

- **[FILE]** — directly established by the supplied round-3 files, or by the included deterministic read-back tool.
- **[SOURCE]** — established by cited public source for build 1.0.2.1, but not independently observed in the supplied game log.
- **[TEST]** — requires the owner's in-game run. Nothing below claims that run E/F has already happened.

## Deliverable

`tools/round3_patch.py` reads the temporary `round3/` corpus and stages a complete **v0.4.0** mod outside that corpus. It:

1. pins the original and run-D input SHA-256 values;
2. proves all original schema-86/166 objects remain byte-identical;
3. changes only the new `radio_konchelga_fm` class-16 object's lock/visibility bits and `WheelPosition`;
4. walks station → tracklist → both tracks → StreamingSound → SimpleSound and checks full wave hash / low-29-bit stream ID / duration / container;
5. verifies both BankSizes records against the real AWC bytes and verifies every stock BankSizes record is unchanged;
6. verifies the packlist differs by exactly one CRLF line;
7. hash-pins and carries forward the reviewed two-track run-D pack, packlist, PSIN patch and owner icon, and emits station + two title + artist CText labels;
8. writes `round3-verification.json`. Its `in_game_result` is always `NOT TESTED`.

The browser workbench accompanying this result implements the same station patch and read-back locally, without uploading game files.

---

## 1. Native enumeration and tuning

### What the wheel consumes

**[SOURCE]** Two independent native implementations for this build show `audRadioAudioEntity` with:

| Surface | Layout / role |
|---|---|
| runtime station array | `+0x40`, 256 `audRadioStation*` slots |
| total station count | `+0x840`, u32 |
| visible wheel count | `+0x964`, u32 |
| dirty/re-sort flag | `+0x978`, u8 |
| UI array pointer | `+0x08` |
| UI count / capacity | `+0x10` / `+0x12`, u16 |
| UI item | 24 bytes: `station_hash:u32`, `label_hash:u32`, `icon:TiledTextureId:u64`, `extra:u32`, `reserved:u32` |
| station settings pointer | `audRadioStation + 0x360` |
| settings name / wheel position | class 16 `+0x08` / `+0x0C` |

`GetRadioStationUiData(station_hash)` looks up the UI item. A missing item takes the missing-station fallback. The station pointer array and the UI array are therefore separate required surfaces; packlist and BankSizes are not station registries.

Sources: `fxceless/bbc-mods/mods/custom-radio/src/native_stations.rs`; `pwndr/VODKA-Radio-Mod/src/{custom_radio_station.cpp,custom_radio_station.hpp,game_offsets.hpp}`.

### Concrete run-D defect corrected here

**[FILE + SOURCE]** `native_author.py` never writes class-16 `+0x0C`, so KONCHELGA FM has `WheelPosition = 0`. Both native implementations assign a new position after the visible stock maximum. The result computes:

```text
new WheelPosition = max(position of visible stock class-16 stations where 0 < position < 100000) + 1000
```

The 1000 spacing follows the later wheel-order normalization in bbc-mods issue #55. Independently, VODKA-Radio-Mod sets its added station to **500**, explicitly before **AfroBank FM at 1000**, confirming both the field's role and the stock spacing model. Our step is configurable with `--wheel-step`. The patch refuses a missing/occupied/out-of-range value and never changes a stock position. A direct patch for future `native_author.py` builds is also included at `patches/native_author_wheel_position.patch`.

**[SOURCE]** Visibility is `!locked && !hidden`, where locked is `(flags & 0x0C) == 0x04` and hidden is `(flags & 0x30) == 0x10`. Run D already satisfies this predicate. The tool normalizes these bits only in our own new object and verifies visibility on read-back.

### Required new objects / entries

**[FILE]** Keep all of these; none replaces a stock station:

1. the appended schema-86 class-16 `radio_konchelga_fm` and its reachable graph;
2. **corrected nonzero unique `WheelPosition`** in that new object;
3. one new item in `data/audio/radiostationmetadata.zmt`:
   - station `0xEC536D31`;
   - label `0xEC536D31`;
   - icon name64 `0x0F1BD6BE66F3A428`, serialized as `28a4f366bed61b0f`;
   - extra `0`;
4. CText `0xEC536D31 = KONCHELGA FM` and the track/artist labels emitted by the tool;
5. the new owner-only tiled texture `radio_konchelga_fm` in `data/ttdb/ui/ttdb_ui.ttpf`;
6. the packlist entry, nested pack and BankSizes records for native streaming.

**[TEST]** The sources prove the runtime structures but not whether this exact data build automatically instantiates every appended class-16 object. If run E has no new wheel entry, use a **read-only** probe immediately after `InitStations` and record:

- `m_TotalStations` before/after run D vs run E;
- whether an array element's `m_Settings->NameHash == 0xEC536D31`;
- `m_NumWheelStations`;
- `m_UIStations.m_Count` and whether item 25 is found by `GetRadioStationUiData`.

That four-way result isolates the blocker:

| Runtime station | UI item | Diagnosis |
|---|---|---|
| absent | absent/present | class-16 discovery/registration gate; inspect `RegisterRadioList`, not the icon |
| present | absent | PSIN loading/patching gate |
| present | present | wheel visibility/order/count gate |
| present and wheel entry visible | present | registration passed; move to playback gate |

Do **not** respond to a failure by adding a guessed schedule row or modifying a stock station.

### Schedule

**[FILE]** No supplied evidence identifies `radioschedule.zmt` as the station-list authority. Earlier analysis found schedule IDs generally differ from station hashes. The class-16/class-17 graph already describes this station's tracks. This result adds **zero** schedule records and changes zero stock schedules.

---

## 2. Station graph and native playback

**[SOURCE]** SixNG validates the variable layouts across the retail resources:

- class 16: tracklist count at `+0x3C`, then 12-byte `(tracklist ref, condition, flags)` entries, then category-rule and trailing-rule arrays;
- class 17: class-28 category, optional class-2 set, direct class-15 tracks;
- class 15: external schema-166 sound ref and optional class-12 song metadata;
- class 12/7: title and artist metadata;
- schema 166 class 8/12: duration and container/full-wave linkage.

**[FILE]** Run D's one music tracklist, `condition=0xFFFFFFFF`, flags 0, and empty transition/DJ/category-rule arrays fit those layouts. Transition, DJ, ident, song metadata and schedule objects are not wheel registration prerequisites. Song metadata is optional to the format, although it is useful for native now-playing text.

**[TEST]** Structural validity is not proof that the engine schedules and plays a two-item music-only station. Run F must establish actual tuning, track sequencing and engine-owned world playback. No extra DJ/transition objects are added preemptively.

**[FILE]** Run D adds only the station CText label. The graph's title keys `BUDU TVOIM PESIKOM`, `RAYSKIYE TSVETY` and artist key `POSHLAYA MOLLY` also need CText entries for reliable native display. The staging tool emits all four labels with correctly computed JOAAT keys.

---

## 3. BankSizes, packlist and nested pack

### Verdict

**[FILE]** The installed run-D records are internally correct for the identified **streamed-radio** record family and should be retained:

| Bank | container | size | loaded | header | group | flag |
|---|---:|---:|---:|---:|---:|---:|
| `budu_tvoim_pesikom.awc` | `0xCD340973` | `0x420080` | `0x420080` | `0x800` | `0x2DF83B87` | 2 |
| `rayskiye_tsvety.awc` | `0x7CA79C8F` | `0x2BF080` | `0x2BF080` | `0x800` | `0x2DF83B87` | 2 |

- `0x420080 = 4,325,504`; `0x2BF080 = 2,879,616`, exactly the supplied AWC sizes.
- The AWCs do not use the bit-22 separate loaded size, so `loaded=size`.
- `0x800` is the actual AWC header end rounded up to 2 KiB.
- `0x2DF83B87 = joaat("radio.stream")`; flag 2 matches the stock streamed-radio records identified in the supplied schema-26 resource.
- The old generic candidate generator's `pack hash + tail 4` describes a different candidate/resident-bank family. It must not overwrite these streamed-radio records merely because it is newer code.

The tool verifies the original 5,955 records remain an exact prefix and the two new records have the exact values above.

**[TEST]** Runtime allocator acceptance and payload streaming remain unproven until a station is tuned. A BankSizes resource read and a pack-header read do not prove bank acceptance.

### Pack and TOC

**[FILE]** These are correct and are carried forward unchanged:

- packlist line `Core.RadioStation.konchelga_fm`, exactly once, CRLF;
- outer typed entry `sfx/core.radiostation.konchelga_fm` (no `.rpf` in the typed name);
- outer name64 `0x854B3F0CD21C8679`;
- inner untyped `budu_tvoim_pesikom.awc` and `rayskiye_tsvety.awc` entries;
- name64-sorted outer `audio.rpf` TOC and JOAAT-sorted nested/core metadata TOCs.

Run C/D proves the new pack header opens only after the outer TOC ordering fix. Packlist remains a mount list, not wheel registration.

---

## 4. Wheel label and icon mechanism

**[SOURCE]** The native wheel uses CText for the label and a **u64 TiledTextureId** for the icon. `FindTiledTexture` validates the ID and `LoadTiledTextureImage` draws it. This supports the existing `ttdb_ui.ttpf` path and `radio_konchelga_fm` name64 value; no evidence justifies moving to a HUD `.ztd` or borrowing a stock station's tile.

**[FILE]** The PSIN u64 byte order is correct: name64 `0x0F1BD6BE66F3A428` becomes `28a4f366bed61b0f`. The stock Flash FM row independently establishes this byte order. Keep the owner-provided 256×256 RGBA icon as a separate tile.

**[SOURCE]** vicerpf's ordinary `mod reads` output can be supplemented with `--dstorage` for VIctory's DirectStorage request log. Therefore run D's absence from the ordinary loader log is not sufficient to prove that the PSIN/language/texture/AWC paths were never requested.

**[TEST]** Run E must collect both logs. Change the UI store only if the patched PSIN item is proven loaded and the new TiledTextureId is proven requested but unresolved. Never permanently share a stock icon record: the bbc-mods source documents shared-slot disappearance and streaming crashes.

---

## Ordered test plan

1. **Offline E0:** run the staging tool. Require `offline_result=PASS`; inspect changed file offsets and hashes. Any failure blocks installation.
2. **Registration E1:** install v0.4.0 with bbc-mods Custom Radio disabled. Expect all stock entries in their original order plus one KONCHELGA FM at the computed final position.
3. **UI E2:** collect ordinary loader and DirectStorage reads. Require the 25th PSIN row, CText label and our own tile request. If absent, capture the four-way runtime probe above.
4. **Playback F1:** tune the station. Require payload requests inside our nested pack and audible playback from both owner tracks over time. No external audio process or output is allowed.
5. **World F2:** test vehicle and supported world speaker, distance/occlusion/retuning, native title/artist display and sequencing to the second track.
6. **Regression F3:** sample all stock stations and confirm unchanged order/labels/icons/tracks; uninstall and verify rollback.

### Stop conditions

- Any stock byte difference outside archive layout metadata.
- Any new schedule/stock-station edit proposed to mask a registration failure.
- Any temptation to substitute WASAPI/DSP for a failed native playback gate.
- Any pack-header-only result described as playback.

## Bottom line

The most concrete omission found in run D is the new station's zero `WheelPosition`; the staging patch fixes it without touching stock objects. The PSIN + CText + `ttdb_ui` mechanism is consistent with both native implementations and should not be discarded based on incomplete read logging. The minimal graph and BankSizes/pack records pass structural checks, but native enumeration, allocator acceptance and actual playback remain explicitly gated on runs E/F.
