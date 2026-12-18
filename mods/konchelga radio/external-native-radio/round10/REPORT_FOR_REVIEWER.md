# KONCHELGA FM / POSHLAYA MOLLY — session 30 report for the reviewer

Date: 18.12.2026. Goal unchanged: a **new** station with native game-engine sound; no WASAPI, no
stock station/track/schedule edits, game folder read-only, extraction into `work/`.
Convention: **verified by running** / **verified offline** / **hypothesis**.

This round is a capture + offline-diagnosis round. One numbered diagnostic run was performed before
this bundle was assembled («Прогон 1 из 1: диагностика (не фикс)», N=1, no fix, no second run).
Nothing was reinstalled or cleaned after it; all logs were captured as-is.

## 0. Answers in brief

1. **What were the two regression runs?** Both are in the same probe log
   (`logs/konchelga-probe.log`, 3 launches appended by the probe DLL):
   - launch 1, pid 14228 — session 28 run, **v0.9.0**, UI working (m_UIStations 25, `UI[24] match=true`,
     `GetRadioStationUiData(0xEC536D31)` returned `0xec536d31` + icon `0x0f1bd6be66f3a428`);
   - launch 2, pid 14468 — session 29 run, **v0.10.0**, UI broken (count 24, item absent,
     `GetRadioStationUiData` = `0xa5a5a5a5`);
   - launch 3, pid 15472 — session 30 run, **v0.9.0 after rollback**, UI **still broken**
     (count 24, item absent, `0xa5a5a5a5`).
   **Verified by running:** the rollback did NOT return the UI. The reviewer's hypothesis is confirmed.
2. **Is the current install the verified v0.9.0?** **Yes, byte-for-byte (verified offline).**
   All 21 installed package files equal `work/backup/konchelga-native-v09-package`; deployed entries
   read out of `VODKA\mods\rpf\audio.rpf` equal v0.9.0 (`music_common` `2d65cf22…403b5f3`,
   `sounds_common` `71a940ca…440fa6ad`, packlist `7b6fd791…aca98ae`, BankSizes `a1dd1fae…b9472c`,
   both AWC entries `3ff9510d…` / `df7a248c…`); `verify --deep` 0 problems. Phase 2 therefore did
   **not** reinstall anything. The UI regression is not explained by a bad install.
3. **Layout?** Unchanged. Pack is at file offset **0x6A556F000** (magic `9FPR`, size 7213184 =
   `0x6E1080`), AWC entries at rel `0x1000` (`d72bb06613dfc763`, 2879616 B) and rel `0x2C1000`
   (`6effc19377dcb13d`, 4325504 B). Sessions 27/28 read the pack header at `0x6A556F000 +0x1000`
   (4 reads) and never the AWC data; sessions 29/30 have **zero** ReadFile inside the pack.
   The session-28 "base 0x6A5566000" was an arithmetic error of 0x9000 (no read ever occurred there).
4. **What survives the rollback?** Outside the mod layer there is a persistent **DirectStorage cache**
   `VODKA\cache\dstorage` (data.bin 11.5 GB + index.bin 5.8 MB, mtime 20:29), written by the VODKA
   layer on every run: entries at startup 80250 (s27) → 80252 (s28) → 80252 (s29) → 80255 (s30).
   Saves were also written at 20:29. **Hypothesis (not proven, nothing cleaned):** this persistent
   state, not the mod files, carries the UI regression across the rollback. Proposed next test:
   with owner approval move `cache\dstorage` aside (backup), launch the unchanged v0.9.0 once and
   compare `m_UIStations` count / `GetRadioStationUiData` / pack-header read.
5. **sref convention (verified offline):** in the base `sounds_common` there are **no** sref rows
   and **no** objects for stock name hashes (`good_4_u` 0x819ecf49/0x4fa36bb9, `angel` 0x435c4f33/
   0xb6df9bd8, `polk` 0x6ca85140/0xe841f640 — all empty). Stock class-12 leaves store the name hashes
   at `+0x02/+0x06` only and point `+0x0D/+0x11` to rows 177187/177188 → shared class-17
   `0xB301223E` / `0x20E07DFF`. 2424 of 2769 base 21-byte class-12 leaves use that pair.
   v0.9.0 added 6 rows: 2 leaf rows (objects exist) + 4 name-hash rows (no objects — violates the
   stock convention). v0.10.0 added only the 2 leaf rows and pointed the leaves at 177187/177188,
   which matches the stock convention; it did not open the stream and coincided with the UI break.
6. **BankSizes (verified offline):** our two records are stock-shaped in every field — 24-byte
   records, `size == size2 == AWC file size` (0x420080 / 0x2BF080), `flags 0x800`, `group 0x2df83b87`,
   `kind 2`; the changed object 0xdb84788c (class 27) grew 142932→142980 B, count 5955→5957.
   No difference from stock radio records was found.

## 1. Phase 0 — capture as-is (verified offline)

All files in `logs/`, `evidence/current-state.json`, `evidence/install-layout-compare.json`.

- Mod: `Konchelga FM native demo 0.9.0` (game 1.0.2.1, 20 files). `mod check`: 20 files, 0 errors,
  2 warnings. `verify --deep`: audio.rpf 105 archives / 7286 entries / 0 problems / 3 notes;
  data.rpf 42 archives / 23076 entries / 0 problems / 14 notes; ttdb_ui.ttpf 1 store / 0 problems.
- DLLs: `vicerpf_mods.dll` `0d09b392…0ea69` (225280 B), `konchelga_probe.dll` `e5c32e33…c13c`
  (205312 B — the session-30 read-only diagnostic DLL, source `konchelga_stream_diag.rs`,
  previous DLL `work/backup/konchelga_probe-session28-v0.9.dll` `1ad11875…5544`),
  `custom_radio.dll` `681bc7de…d668f` (5106176 B). `mods.ini` has `custom_radio.on = 0`.
- Logs: `launcher.log`, `vicerpf_mods.log`, `konchelga-probe.log` (whole, 1 719 280 B),
  `custom-radio.log`, `bbc-mods.log`, `bbc-loader.log` — sha256 in `MANIFEST.sha256.tsv`.
- `konchelga-probe.log` structure: first 6239 lines are byte-identical to round9's log
  (`1d22a767…acccb`, launches 1+2); lines 6240+ are the session-30 launch 3.
- `launcher.log` play blocks (UTC): 09:50 s27, 10:15 s28, 17:49 s29, 18:28 s30 (local = UTC+2).
- Installed package == `work/backup/konchelga-native-v09-package` (21/21 files identical).
  Deployed locale tables contain `POSHLAYA MOLLY`; `radiostationmetadata.zmt` equals the base table
  `4205b874…fb8b` (our 25th row comes from the installed patch.json `3dc8fe3d…809e1`).
- TTDb store contains our texture name64 `0x0f1bd6be66f3a428` once at `0x3F8B0`.
- Owner report: last two runs = empty slot (no name/icon, toggle works, no sound, stock normal).
  Identified by logs as session 29 (v0.10.0) and session 30 (v0.9.0 after rollback).

## 2. Phase 1 — offline diagnosis

### A. UI regression / rollback (`evidence/install-layout-compare.json`)
- Installed resources vs reference v0.9.0 and vs `round7/resources/{music_v09,sounds_v09}`:
  all equal (hashes above). `audio.rpf` diff against the base game: 3 added + 5 changed entries only
  (`core.metadata.rpf`, music, BankSizes, packlist, sounds, nested pack). `data.rpf` diff: 1 added
  patch.json + 13 locale tables only. No stock entry damaged.
- Layout compare: current pack offset `0x6A556F000`; sessions 27/28 read `0x6A556F000` 4×4 KB
  (pack header/TOC); sessions 29/30 read nothing in the pack (see D). Layout is identical — the
  lead "rollback did not reproduce layout" is **not confirmed**; what changed is that the game no
  longer issues a ReadFile for the pack header at all.
- Persistent caches found (read-only inventory, nothing cleaned): `VODKA\cache\dstorage` (11.5 GB,
  written every run, 80250→80252→80252→80255 entries), `VODKA\7952987A\saves` (written 20:29),
  `VODKA\7952987A\storage` (untouched since 15.12), `cache\shaders|pipelines|images`,
  `%LOCALAPPDATA%\app.skuza.vodka` (only empty lock files). **Hypothesis:** persistent dstorage
  cache/state is the remaining explanation for identical files behaving differently across runs.

### B. sref (`evidence/sref-name-hash-convention.json`)
- Base `sounds_common` (241 999 objects, 198 193 sref rows): stock name hashes have 0 rows and 0
  objects. Their 21-byte class-12 leaves (`good_4_u` 0x915cb173, `angel` 0xf700dc8f,
  `polk` 0x4aa82be7) carry the name hashes at +0x02/+0x06 and point to rows 177187
  (`0xB301223E`, kind 2, class-17 18 B `111100400100…`) and 177188 (`0x20E07DFF`, kind 2,
  class-17 `111100400201…`). 1019 base rows have no object in the index, mostly kind 256.
- v0.9.0 added 6 rows at 198193–198198: leaf hashes 0x3A80D69F / 0x70AF47E1 (objects exist) and
  bank/wave name hashes 0xCD340973 / 0x1DA1805C / 0x7CA79C8F / 0x977C8C51 (**no objects** — the
  leaf rows point to nothing, deviating from the stock convention).
- v0.10.0 added only rows 198193/198194 (leaf hashes) and pointed both leaves at 177187/177188.
  This matches the stock convention, yet the stream still did not open and the UI broke.
- **Required by the convention:** the writer must NOT create sref rows for bank/wave name hashes;
  it must add only the leaf-hash rows and point the leaf `+0x0D/+0x11` at the shared rows
  177187/177188 (or resolve them by hash 0xB301223E/0x20E07DFF, fail-closed if absent).

### C. BankSizes (`evidence/banksizes-compare.json`)
- Object 0xdb84788c (class 27), entries 5955→5957 (+48 B = 2 × 24 B), added records:
  `0xCD340973` size `0x420080` (4325504 = budu AWC), `0x7CA79C8F` size `0x2BF080`
  (2879616 = rayskiye AWC), both `size==size2`, `flags 0x800`, `group 0x2df83b87`, `kind 2`.
- Stock good_4_u record `0x819ECF49` size `0x2C6240` has the same flags/group/kind and size==size2;
  no padding or alignment difference (sizes are not 0x800-aligned in stock either).

### D. Pack-region reads with the real layout (`evidence/pack-region-reads-current.json`)
| session | log | header reads (0x6A556F000 +0x1000) | AWC header reads | AWC data reads |
|---|---|---|---|---|
| 27 | round7/logs/vicerpf_mods.log | 4 | 0 | 0 |
| 28 | round8/logs/vicerpf_mods.log | 4 | 0 | 0 |
| 29 | round9/logs/vicerpf_mods.log | 0 | 0 | 0 |
| 30 | logs/vicerpf_mods.log | 0 | 0 | 0 |

Reads at `0x6A556A000/0x6A556B000` are 0x4000/0x5000 **before** the pack and occur in all four
sessions; they are not ours. Caveat (reviewer note 3): ReadFile logging cannot see DirectStorage
cache hits, so "0 header reads" is consistent with either "pack never opened" or "open served from
cache"; no stronger claim is made.

### E. Station dumps (`evidence/station-dumps-analysis.json`, all three launches parsed)
- Launch 1 (s28, v0.9.0): ours 36 ticks — no class-208 at +0x030/+0x038/+0x040; class-13 at +0x1A8
  transient on t=38–42 and t=46–54 s (8 ticks); region +0x040..+0x330 nonzero 66→208 B.
  Control: class-208 at +0x030/+0x038 from t=14 s (plus +0x190 at init); class-13 at +0x1A8 on
  t=24–38 and 42–72 s; region 422→485 B.
- Launch 2 (s29, v0.10.0): ours 30 ticks — no class-208; class-13 at +0x1A8 on t=46 and t=56–60 s;
  region 382→445 B. Control class-208 at +0x038 from t=14 s.
- Launch 3 (s30, v0.9.0 after rollback): ours 24 ticks — no class-208 (+0x030/+0x038 stay 0/0,
  not the 0x100000000 sentinel of s28); class-13 at +0x1A8 only on t=32 and t=40 s (2 ticks);
  region 72→214 B. Control class-208 at +0x038 and +0x040 from t=14 s; counters advance for both
  (ours +0x600/+0x60C reach 0x18c by t=48 s), playlist objects at +0x020/+0x028 created at t=14 s.

## 3. Phase 2 — rollback decision
Current install is identical to the verified v0.9.0 (21/21 files, deployed entries, verify deep).
No reinstall was performed. Statement recorded: the install is identical to the verified v0.9.0;
the UI regression is not explained by a bad install; the cause remains open (persistent-cache /
persistent-state hypothesis).

## 4. Phase 3 — the one numbered run (already performed before this bundle)
- Run: «Прогон 1 из 1: диагностика (не фикс)», N=1, no second run requested.
- DLL: `konchelga_probe.dll` `e5c32e33cfec0133dd283234bcca25ca237e70f827544174a9e9e70d52f9c13c`
  (source `konchelga_stream_diag.rs` `641c9142…102b`), installed 20:27, `rustc --test` **7/7 OK**.
- What it added: read-only dump of the class-32 playlist objects at station +0x020/+0x028 (0x180 B
  each, scan for known sound/leaf/container/wave hashes, pointer trace) — fallback because no
  stream-open signature with wave/bank arguments was found (`evidence/stream-open-target.json`).
- Result (verified by running): UI broken (count 24, absent, `0xa5a5a5a5`); playlist objects exist
  for both stations from t=14 s but `named_hashes=0` for ours **and** for the control, so the
  fallback did not reveal the selected sound/leaf/wave hash; ours never gets class-208; class-13 at
  +0x1A8 appears only at t=32 and t=40 s; no pack read; counters advance. Third stock station dump
  was not collected (N=1 used by the fallback).

## 5. Base artefacts (not duplicated here)
- `mods/konchelga radio/external-native-radio/round4/resources/music_common-base.dat86.rel`
- `mods/konchelga radio/external-native-radio/round4/resources/sounds_common-base.dat166.rel`
- `mods/konchelga radio/external-native-radio/round4/resources/banksizes-85428c98e5b4a8a6-original.bin`
- `mods/konchelga radio/external-native-radio/round4/metadata/audio-toc-original.jsonl` and
  `audio-toc-rebuilt-mod.jsonl`, `core.metadata.rpf-toc.jsonl`
- `mods/konchelga radio/external-native-radio/round4/metadata/radioschedule.zmt.xml`
- `mods/konchelga radio/external-native-radio/round4/metadata/global.zldbmt-full.json`
- `mods/konchelga radio/external-native-radio/round4/metadata/registry-decode.json`
- `mods/konchelga radio/external-native-radio/round5/locale/global.zldbmt-{american,russian}-patched.json`
All verified still tracked in git at the time of this commit.

## 6. Bundle contents
- `logs/` — six VODKA logs as-is, mod-list, mod-check, verify-deep ×3, mod-reads-all,
  pack-region-reads-current.json.
- `evidence/` — current-state, install-layout-compare, sref-name-hash-convention, banksizes-compare,
  pack-region-reads-current, station-dumps-analysis, EXPERIMENT_PLAN (sessions 27–30),
  stream-open-target.
- `resources/` — current installed changed resources: `music_common.dat86.rel`,
  `sounds_common.dat166.rel`, `packlist_rel.txt`, `BankSizes-85428c98e5b4a8a6.bin`,
  `radiostationmetadata.zmt.patch.json` + `radiostationmetadata-patched.xml`,
  `core.radiostation.konchelga_fm.rpf`, icon + `icon-readback.json`,
  `native-author-readback.json`, full patched `global.zldbmt-{russian,american}-patched.bin`,
  `language_sheets.zmt.xml`.
- `audio/` — POSHLAYA MOLLY owner-mp3 (2), opus (2), awc (2); Konchelga FM demo ogg (2) + opus (2).
- `icons/` — `radio_konchelga_fm.png`, `icon-poshlaya-molly.png`.
- `manifests/` — native konchelga.json / station.json, packs konchelga-fm / poshlaya-molly station.json.
- `tools/` — native_author.py, make_awc.py, fix_registration.py, decode_registry.py,
  test_native_author.py, konchelga_diag.rs, konchelga_probe.rs, konchelga_stream_diag.rs,
  konchelga_native_register.rs, konchelga_probe.dll + `installed_probe_dll.sha256`, `analysis/`.
- `NOT_FOUND.txt` — items not in this folder and why.

## 7. Verification status
- **Verified by running:** session 29 (v0.10.0) and session 30 (v0.9.0 after rollback) both show
  the UI-data lookup failing; session 28 (v0.9.0) had it working; the rollback did not restore UI;
  ours never gets class-208; no pack ReadFile in s29/s30; diagnostic DLL ran 24 ticks, 7/7 tests.
- **Verified offline:** installed files byte-identical to v0.9.0; layout unchanged; base sref
  convention and v0.9/v0.10 deviations; BankSizes records stock-shaped; pack-region read counts;
  station dump analysis; persistent cache inventory.
- **Hypothesis (open):** persistent DirectStorage cache / save state is what keeps the UI broken
  after a byte-exact rollback; exact mechanism not tested (no cache was cleaned). The exact
  stream-open reject call is still not identified; the playlist fallback did not capture it.

## 8. Proposed next step
1. With owner approval, back up (move aside) `C:/unreal_project/VODKA/cache/dstorage` and launch
   the **unchanged** v0.9.0 install once (no mod change): check `m_UIStations` count, `UI[24]`,
   `GetRadioStationUiData`, pack-header ReadFile. This tests the persistent-cache hypothesis
   directly; if UI returns, the cause is the stale cache, not the mod.
2. Only after the UI baseline is restored: return to the sound gate (the sref convention from B is
   already stock-shaped in v0.10.0; the next candidate is a signature-verified read-only hook on
   the stream-open path, as a separate task).

## 9. Commit confirmation
Bundle commit (round10 files + evidence + docs): `97058d7708cc9689aeddd595c285a70fef53ff9b`
Follow-up commits after the bundle commit only refresh this report's commit line and `MANIFEST.sha256.tsv` (see `git log -- mods/konchelga radio/external-native-radio/round10/REPORT_FOR_REVIEWER.md`).

## 10. Follow-up (after the bundle was pushed): UI regression root cause found

The owner deleted `C:/unreal_project/VODKA/cache` entirely and ran the game once. The cache was
rebuilt from scratch; the UI was still broken (probe launch 4: `m_UIStations` 24, absent,
`0xa5a5a5a5`). **The persistent-cache hypothesis is refuted.**

**Root cause (verified offline, `followup-cache-cleared/evidence/ui-regression-root-cause.json`):**
the installed `data.rpf` contained the **unpatched** `radiostationmetadata.zmt` (1808 bytes, 24 rows;
sha256 `4205b874…fb8b` == base game). The session-29 v0.10.0 install and the rollback to v0.9.0 were
done with the release `vicerpf 0.4.0`, which has no `.patch.json` support: its logs show
`warning: data.rpf/data/audio/radiostationmetadata.zmt.patch.json: no such entry, so it is added`
and it wrote the patch file as an ordinary entry the game ignores. The working session-27 install
(log `work/session27/install-v09.log`) shows the patch being applied:
`note: data.rpf: entry 17c04d5d27d5ae28 is 1808 bytes, the new contents 2416`.
So the UI regression was an install-tool mistake, not a game/cache/state effect.

**Fix applied:** reinstalled the same v0.9.0 package with the patched CLI
`work/vicerpf-src/target/release/vicerpf.exe`. Installed `radiostationmetadata.zmt` is now 2416
bytes (`bf5482c6…a3dd0`), 25 items incl. `0xEC536D31`, patch.json no longer a separate entry;
music/sounds/packlist/BankSizes/AWC/locales unchanged; pack offset `0x6A556F000`; `verify --deep`
0 problems. Expected in game: name/icon return; sound still absent.
