# KONCHELGA FM / POSHLAYA MOLLY — session 25 report for the reviewer

Date: 18.12.2026. Goal unchanged: a **new** station, native sound through the game's own audio
engine, no WASAPI/external player, no edits to stock stations, tracks or schedules, game folder
read-only. All extracted data is in `work/`; only derived evidence is pushed here temporarily.
Round4 is kept in the repo with the owner's two AWC tracks; round5 does **not** duplicate them.

Honesty convention used below: **verified by running** / **verified offline** / **hypothesis**.

## 1. Registration (verified by running)

`konchelga_probe.dll` (SHA-256 `2984b976…38c3`) patched the in-memory station list in all three
recorded runs. The last log (`logs/konchelga-probe-v07.log`) contains three appended sections:

```
list patch: OK appended ID=0x00217fae at index 141; count 141 -> 142
RegisterRadioList #1: original returned; list_used=… (replaced=true)
post#1: m_TotalStations=142 m_NumWheelStations=23
  STATION MATCH index=22 … NameHash=0xec536d31 WheelPosition=24000 …
post#1: konchelga_station=true station_slots_valid=142/142
  UI[24] station_hash=0xec536d31 label_hash=0xec536d31 icon=0x0f1bd6be66f3a428 match=true
```

The station is a real `audRadioStation` created by the game's own `RegisterRadioList`; this gate
from round4 is now closed.

## 2. Name and icon (verified by running, owner observation)

- v0.5.0 had labels only in `american_final.rpf`; the owner's UI is **Russian** so the wheel showed
  an icon with no name. Evidence for the active locale: `locale/active-locale-evidence.json`.
- v0.6.0 added the four labels to all 13 shipped locales, including `russian_final.rpf`.
  Owner: **"наша станция получила название"** — KONCHELGA FM appeared in the wheel. Music: silent.
- v0.7.0 changed only the station label text to `POSHLAYA MOLLY` and replaced the icon content with
  the owner's album art from `packs/poshlaya-molly/icon.png`, keeping the texture name
  `radio_konchelga_fm` (name64 `0x0F1BD6BE66F3A428`) so the station hash and
  `radiostationmetadata.zmt` patch stayed unchanged. Owner: **new picture and new name are visible**,
  music still silent, **stock stations work normally**.

Offline read-back: `resources/readback-labels-v07.json` — 4 labels in Russian and American,
0 changed and 0 removed stock text-table entries. `resources/icon-readback-v07.json` — installed
texture re-encoded to PNG but visually the album art. The probe log still reports the same icon
name64 in `UI[24]`, as expected. No screenshot was attached by the owner; the name/icon statements
are his direct observation, not an agent screenshot.

## 3. DirectStorage log (unavailable — recorded, not worked around)

`vicerpf mod reads --dstorage` accepts only VIctory's request log (`VICTORY_DSTORAGE_LOG`); VODKA
v0.7.7 has no equivalent flag in its launcher config, README, changelog or `vodka.exe` strings.
`logs/vicerpf-mod-reads-dstorage-v07.txt` says so explicitly. The ordinary loader log shows the four
changed `audio.rpf` entries read on every run, but `data.rpf` is read through DirectStorage and its
13 rebuilt locale archives are invisible to that log (`0 changed by mods`). The in-game name change
is therefore the positive evidence that our `russian_final.rpf` patch was consumed.

## 4. Playback (fact + offline diagnosis; open)

Fact: **our station is silent** in both v0.6.0 and v0.7.0; owner explicitly confirmed stock stations
are fine. No AWC request evidence exists because DirectStorage logging is unavailable.

`evidence/station-graph-compare.json` is a field-by-field comparison of our schema-86 objects with
stock objects from the same resource:

- class-16 station: header `10 00 A0 AA AA 00 00 00` matches stock; external row kind 4 matches.
- class-17 tracklist: Flash FM uses a class-2 sound-set; 114 stock tracklists use our direct-track
  layout. `+0x44 = 0xFFFFFFFF` and `+0x48 = 2` are correct for that layout.
- class-15 tracks: sound ref kind 2 and metadata ref kind 4 match stock.
- **Found and fixed:** our two class-12 songs, two class-15 tracks and one class-17 tracklist had
  all-zero header flags, while every stock counterpart in the same resource has `AA AA AA AA`
  (class-17 additionally `00 80 …`); our songs also had `FF…FF` at `+0x4C` where stock has zero.
  These stock byte values were copied into `native_author.py`, the graph was rebuilt from the
  original base (`native_author.py readback PASS`, stock objects byte-identical, +7 music/+4 sound
  objects), and installed in v0.6.0. **The silence persisted, so this fix was necessary but not
  sufficient.** No values were invented and no stock object was modified.

`evidence/schedule-report.md`: RadioSim's `GameIndex.cs` builds station -> category -> track -> stream
from the audio-config graph itself; no `radioschedule.zmt` row is needed for track enumeration in
that reading of the format. No schedule row was added. Game-engine acceptance remains unproven.

Next safe step (next session): a **read-only** diagnostic hook on `audRadioStation` track selection
or audio-stream open with an exact signature check, to learn whether the game requests
`budu_tvoim_pesikom.awc` / `rayskiye_tsvety.awc` at all. If requests exist with silence, compare AWC
format/voice routing; if absent, investigate the tracklist/category gate. No WASAPI, no stock edits.

## 5. Bundle contents

- `logs/` — probe logs for v0.6.0 and v0.7.0, both `vicerpf_mods.log`, both `mod reads --all`,
  the DirectStorage-unavailable note, `launcher.log`, bbc logs, install/mod-check logs.
- `locale/` — converted `language_sheets.zmt.xml`, locale listing, active-locale evidence,
  original and patched `global.zldbmt` JSON for Russian and American, plus all 13 small patches.
- `resources/` — final `music_v07.dat86.rel`, `sounds_v07.dat166.rel`, text-table/metadata/packlist/
  BankSizes patches, label and icon read-back, native-author read-back. Our AWC pack is in round4.
- `evidence/` — graph comparison, schedule report, owner-run facts.
- `MANIFEST.sha256.tsv` — every file with byte size and SHA-256.

Installed state at the end: mod `Konchelga FM native demo` **v0.7.0** (20 files), `vicerpf_mods.dll`
v0.1.1, `konchelga_probe.dll` `2984b976…38c3`, `mods.ini` `custom_radio.on = 0`. No executable,
key, whole stock archive, stock AWC or texture store is included in this bundle.
