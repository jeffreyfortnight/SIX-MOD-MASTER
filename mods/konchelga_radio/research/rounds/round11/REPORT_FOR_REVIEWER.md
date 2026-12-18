# KONCHELGA FM / POSHLAYA MOLLY — session 31 report for the reviewer

Date: 18.12.2026. Goal unchanged: a **new** station with native game-engine sound; no WASAPI, no
stock station/track/schedule edits, game folder read-only, extraction into `work/`.
Convention: **verified by running** / **verified offline** / **hypothesis**.

This session installed VISE v0.8.0 as a platform, verified coexistence with the mod, read VISE's
radio implementation, and performed two numbered read-only runs (max 2 allowed): run 1 =
coexistence check, run 2 = station-selection native trace. No mod changes, no hooks on game
functions, no fixes.

## 0. Answers in brief

1. **VISE status:** v0.8.0 installed in `C:\unreal_project\VODKA` from the official release
   (bundle SHA-256 `307b6ffc…84982` matches `SHA256SUMS.txt`), installer `Install-VISE.cmd
   /install … -Menu none`. The bbc proxy `xinput1_4.dll` was replaced by the VISE proxy and is
   kept by the installer as `xinput1_4.dll.pre-vise.bak` (our backup matches, `64098378…0d4b`).
   Optional VISE plugins (menu/luau/mnk/vfs/console/hello) are in `plugins\.disabled`, `scripts\`
   is empty, `vise.ini` has `[tracer] enabled=false`. **Coexistence verified by running** (run 1):
   `vise.log` `matched target image: build='1.0.2.1' … coff_timestamp=0x6AF783D4`; mod name/icon
   present (`m_TotalStations=142`, `UI[24] match=true`, `GetRadioStationUiData(0xEC536D31)`
   returned hash + icon `0x0f1bd6be66f3a428`); `vicerpf_mods.dll` loaded and read the pack TOC
   (`audio.rpf 0x6A556F000 +0x1000` ×4); `konchelga_probe.dll` loaded and dumped stations; owner
   confirmed name/icon, stock plays, our station silent.
2. **Low FPS cause (verified by running, run 2):** VISE core alone runs at **41.45 fps** avg
   (phase 0, 30 s, tracer off); the **VISE native tracer** with `unnamed_only=false` (all script
   native calls) drops it to **4.6–5.2 fps** (~200 ms/frame). It is the tracer, not VISE core and
   not the mod. After run 2 the tracer plugin was removed and `vise.ini` keeps the tracer off.
3. **VISE radio source (read in source, v0.8.0):** documented offsets and publish path in
   `research/vise-0.8.0-docs-ui-radio.md` and `research/vise-0.8.0-core-game_ui.cpp-radio-extract.md`
   (manager global `0x0AB5CDF8`, table `+0x40`, count `+0x840`, unlocked `+0x964`, rebuild byte
   `+0x978`, UI table pointer `+0x8` with 0x18-byte entries, alloc `0x4F97130`, ctor `0x1984410`,
   init `0x242ECB0`, lock `0xAAD44E0`/`0x4B40`, unlock `0x4D9DAB0`, parser hook `0x5B23F90`,
   vtable `0x61DA110`, reader `0x2462970`; station size `0x660`, metadata `+0x360`, class id
   `0x10`, key `+0x8`, category mask `0x3C`). VISE's own `radio.station_add` replaces a stock slot
   and explicitly does not implement audio; it documents ViceRadio as the working reference.
4. **ViceRadio mechanism:** source **NOT FOUND** (`github.com/Ember-ReD/ViceRadio` → 404; no
   public repos; VISE/VODKA trees contain no `radio.rs`/`sound.rs`). What is known is only VISE
   `docs/ui/radio.md`: ViceRadio appends stations after stock (`table[count..]`, `count` raised,
   order key at descriptor `+0xC` 1000 apart, rebuild byte `+0x978 = 1`, own copy of the UI table)
   and "each added station plays one endless track that ViceRadio fills from its own decoder.
   The reference implementation is `src/larp/radio.rs` and `src/larp/sound.rs`". Whether that
   feeds PCM into a game voice/stream buffer or outputs externally is **unknown**.
5. **Live radio entity (probe launch 7, run 2) + offline audio-config analysis:** our station
   never gets the class-208 objects (`+0x030`/`+0x038`/`+0x190`) nor class-13 (`+0x1A8`); stock
   Flash FM gets class-208 at `+0x190` (INITIAL) and `+0x030`/`+0x038` (t=14 s), class-13 from
   t=26 s. Both get class-32 playlist objects (`+0x020`/`+0x028`, t=14 s). **New offline finding:**
   our class-16 station descriptor is an **84-byte copy of the only 84-byte stock template
   `0x23F2399C`** (a **non-visible** object, flags `0xAAA0A012`), while **all 22 visible broadcast
   stock stations are 100–1260 bytes** and reference a class-21 object with its own refs at
   `+0x14`, 20/22 extra class-17 lists (`+0x4C`/`+0x58`/…), 18/22 class-31 (`+0x24`/`+0x28`),
   16/22 class-56 (`+0x1C`) + class-3 (`+0x20`), 20/22 sound-set primary tracklist (class-2).
   Our descriptor uses a 16-byte class-21 stub (`0x52286504`, no refs), shared class-30
   `0x3A273640`, `0xFFFFFFFF` at `+0x1C..+0x2C`, kind-32 `0xC76F5BDA` (not in base music/sounds),
   and a direct-track class-17 tracklist (2 tracks, no sound-set). The "separate wave registration
   in a global streaming registry" hypothesis is **not supported**: the sound graph is
   stock-shaped, and the engine never even builds the class-208 stream object.
6. **Native tracer (run 2):** script-native behaviour is **identical** for our station and a
   playing stock station (selection windows w7 vs w10: `DOES_PLAYER_VEH_HAVE_RADIO` 1,
   `GET_NUM_UNLOCKED_RADIO_STATIONS` 2, `GET_RADIO_STATION_NAME` 46, `_GET_RADIO_STATION_INFO` 23,
   `_IS_RADIO_STATION_TRACK_LIST_UNLOCKED` 21, `_ADD_RADIO_*_CALLBACK` 1 each,
   `_PUSH_ENTITY_RADIO_OVERRIDE` 2). No script native opens a bank/wave/stream; the only radio
   difference is `_FIND_ENTITY_RADIO_SONG_TEXT`/`_ARTIST_TEXT` returning 0 for ours (no metadata)
   and `_GET_VEHICLE_RADIO_STATION_INDEX` 22 vs 7. The gate is inside the engine's audio objects.
7. **Decision (`evidence/audio-path-decision.json`):** recommend **Path A** (native stream-open,
   now with a concrete target: the class-208 stream/voice object and the station descriptor shape;
   next step = byte-guarded read-only `VISE register_hook` on the class-208 constructors
   `0x11746D0`/`0x807D40` + a mod build whose descriptor has a visible-stock shape). **Path B**
   (ViceRadio-style feeding) is the fallback only with the owner's explicit consent: its source is
   closed, its exact mechanism is unknown, and it differs from the original "clean AWC streaming".

## 1. Phase 0 — baseline captured before VISE (verified offline)

`logs/baseline/baseline.json` (+ mod-list, mod-check, verify-deep). Installed mod unchanged
v0.9.0 (20 files); `music_common` `2d65cf22…403b5f3`, `sounds_common` `71a940ca…440fa6ad`,
`BankSizes` `a1dd1fae…b9472c`, `packlist` `7b6fd791…aca98ae`, AWC `3ff9510d…` / `df7a248c…`,
`radiostationmetadata.zmt` 2416 B `bf5482c6…a3dd0` (25 rows, UI baseline restored), locales
`5ce73951…` / `f67caf74…`; `verify --deep` audio 105 archives/7286 entries 0 problems, data 42
archives/23075 entries 0 problems, ttdb 0 problems; `mods.ini` `custom_radio.on = 0`.
Backups: `xinput1_4.dll` (bbc), `mods.ini`, `konchelga_probe.dll` `e5c32e33…c13c`,
`vicerpf_mods.dll` `0d09b392…0ea69`, `custom_radio.dll` `681bc7de…d668f` — in `work/session31/backup`.

## 2. Phase 1 — VISE v0.8.0 install and run 1 (verified by running)

- Download/verify: `VISE-Runner-Bundle-0.8.0-windows-x64.zip` SHA-256 `307b6ffc…84982` ==
  `SHA256SUMS.txt`; installed `xinput1_4.dll` `75fbb1ac…712d`, `vise_core.dll` `422a5fc3…1820`,
  `ViceHook.dll` `9a56c60f…cc50`, `vise.ini` `19b664a8…36e7`; profiles `1.0.2.1.json` +
  `natives.1.0.2.1.json` (6,829 entries). Install log `logs/vise-install.log`.
- Our read-only VISE plugin `konchelga_tracer_ctl.asi` (source `tools/konchelga_tracer_ctl.c`,
  ABI header `tools/vise-sdk-vise.h` from the official SDK, MIT) controls only VISE's tracer
  bridge (`vise_core_get_native_tracer_bridge`); it installs no hooks and writes no game memory.
  Run 1 used v0.1.0, which stayed idle due to a return-code check bug (the export returns 1 on
  success); v0.1.1 fixed it for run 2.
- Run 1 result (`evidence/install-coexistence.json`, `logs/run1/`): VISE matched build 1.0.2.1,
  `script-thread inline hook installed at rva=0x03DE2550`, native registry 6857, plugin loaded;
  probe launch 6 (pid 8080): 142 stations, `m_UIStations` 25, `UI[24] match=true`,
  `GetRadioStationUiData` = hash + icon; `vicerpf_mods.log`: 1367 lines, pack header reads ×4;
  owner: name/icon present, stock normal, our station silent, low fps (4–6 fps).
- **`vise_native_trace.jsonl` was not produced:** the runner ends the title process itself
  (`launcher.log`: `title: ending (did not finish suspending in time)`), VISE shutdown never runs
  (no `vise_core shutdown complete` in `vise.log`). The plugin's windowed output is the trace
  record instead.

## 3. Phase 2 — audio path research

### A. VISE radio source (read in source)
See `research/vise-0.8.0-docs-ui-radio.md` (full doc copy) and
`research/vise-0.8.0-core-game_ui.cpp-radio-extract.md` (constants lines 89–112, symbol table
348–370, publish path 3850–3990). Summary: wheel draws from `audRadioAudioEntity`
(`[image_base+0x0AB5CDF8]`): table `+0x40`, count `+0x840` (stock 141), unlocked `+0x964`
(stock 22); `station_add` replaces a visible stock slot below `unlocked` (index 20 down), builds
the station with `0x14F97130` (alloc), `0x141984410` (ctor), `0x14242ECB0` (init), holds the
title lock (`[0x14AAD44E0]`, `0x140004B40`/`0x144D9DAB0`), copies the 80-byte descriptor from
`station+0x360` (class id `+0` = `0x10`, category bits `flags&0x3C` = 0, key `+0x8` non-zero),
never changes count/unlocked. Audio for a new station is **not implemented** in VISE ("the
decoder does not know its samples"). ViceRadio's documented differences are listed in section 0.4.

### B. ViceRadio (source NOT FOUND) — `evidence/vice-radio-mechanism.json`, `research/vice-radio-NOT_FOUND.md`
All public-source attempts returned nothing (GitHub API 404, no public user repos, unrelated
search hits, no such files in VISE/VODKA trees). Only the VISE doc description is available; the
public VODKA audio module (`crates/larp-hle/src/modules/audio.rs`) emulates the console APU
(AcpHal, XMA decoder, voices; voices needing SHAPE units stay silent; mix leaves via host WASAPI)
and has no radio/sound injection API documented. Therefore the main question (PCM into a game
voice/stream buffer vs external output) stays **unknown** until the source or a ViceRadio binary
is obtained.

### C. Live radio entity — `evidence/radio-entity-live-compare.json`
Probe launch 7 (pid 20584, run 2), INITIAL at InitStations (~22:25:08) + 45×2 s ticks; the
window ends ~22:26:38, ~14 s before the owner's selection (tracer w7 = 22:26:52–22:27:02), so it
covers the idle state; selection-time facts are from sessions 28–30 (`native/evidence/`).
- Ours: class-32 playlists `+0x020`/`+0x028` from t=14 s; never class-208 at `+0x030`/`+0x038`/
  `+0x190`; never class-13 at `+0x1A8`; playlist pointers re-created at t=80 s (still class-32).
- Control (Flash FM 0x89290E4E): class-208 at `+0x190` from INITIAL, at `+0x030`/`+0x038` from
  t=14 s; class-13 at `+0x1A8` from t=26 s; at t=56–60 s `+0x020`/`+0x028`/`+0x030`/`+0x038`
  change (class-32 / class-64 / class-208) — the stock station rebuilds its runtime audio objects.
- INITIAL object diff: 137 differing u32 fields; stock `+0x040..+0x340` holds 0x18-byte
  `{station hash, label hash, icon hash}` wheel entries and hash pairs, ours zeros there.
- Descriptor shape (offline, base `music_common` schema 86): 143 class-16 objects = 22 visible
  broadcast (flags `&0x3C == 0`, sizes 100–1260) + 121 non-visible (mostly 80–116). Ours: 84 B
  built from the only 84-byte stock template `0x23F2399C` (non-visible, flags `0xAAA0A012`) with
  byte1 set to 0x00. All 22 visible stations have a real class-21 at `+0x14`; ours has a 16-byte
  stub `0x52286504`. 20/22 have extra class-17 lists; 18/22 class-31 at `+0x24`/`+0x28`; 16/22
  class-56 at `+0x1C` + class-3 at `+0x20`; 20/22 sound-set primary tracklist (class-2), 2/22
  direct-track (46 and 15 tracks); ours is direct-track with 2 tracks.
- Hypothesis: class-208 stream/voice objects (and class-13) are built at station init from the
  descriptor chain; our 84-byte template lacks the chain, so no stream object → no bank open →
  silence. The "global streaming registry wave row" hypothesis is not supported (see 0.5).
- Pack reads (run 2 `vicerpf_mods.log`): 1184 reads total, 560 audio.rpf, 4 inside our pack range
  (`0x6A556F000 +0x1000` = pack TOC), **0** reads at AWC data (`>= +0x9000`); data.rpf 622.

### D. Run 2 — native tracer (verified by running) — `evidence/tracer-analysis.json`
`vise.ini` `[tracer] enabled=false`; plugin v0.1.1 enables the tracer via the bridge after a 30 s
tracer-off phase and flushes 10 s windows (summary + last 4096 events + `clear_records`).
- Phase 0 (tracer off, VISE core loaded): 1244 ticks / 30015 ms → **41.45 fps**, avg 24.13 ms,
  max 250 ms.
- Phase 1 (tracer on): 15 windows, 27.0–31.4k hits / 10 s, 231–436 unique hashes, **4.57–5.15 fps**,
  max 250 ms. Windows: w0–w6 idle (no station calls yet, end 22:25:48–22:26:51); w7–w9 station
  `0xEC536D31` (ours, end 22:27:02/12/23); w10 `0xF3992334` (stock, end 22:27:34); w11
  `0xCBC02B72` (stock, end 22:27:45); w12–w14 `0x89290E4E` Flash FM (end 22:27:55/22:28:06/16).
- Selection comparison w7 (ours) vs w10 (stock): radio natives identical (see 0.6).
- Steady comparison w8+w9 (ours) vs w13+w14 (stock): no audio-path difference; the only radio
  differences are song/artist text (0 for ours) and station index 22 vs 7; the rest is gameplay
  state (entering/standing vs driving).
- Conclusion: the tracer sees script natives only; the gate is engine-internal.

### E. Decision — `evidence/audio-path-decision.json`
Path A recommended; Path B fallback with owner consent. Owner input needed: approval of the next
session's numbered run (read-only byte-guarded `VISE register_hook` on class-208 ctor
`0x11746D0`/`0x807D40` + visible-shape descriptor build), decision on Path B as fallback, optional
ViceRadio source request in Fluxer.

## 4. Bundle contents
- `logs/baseline/` — baseline.json + mod-list/check/verify-deep.
- `logs/run1/`, `logs/run2/` — `vise.log`, `launcher.log`, `konchelga-probe.log`,
  `vicerpf_mods.log`, `vise.ini`, bbc logs; run 2 also `konchelga_trace/` (47 files: windows.tsv,
  phase0_off_stats.txt, 15×(stats.txt, summary.tsv, w.jsonl)).
- `logs/vise-install.log`, `logs/vise-install-state.json`, `logs/vise.ini.run2`.
- `evidence/` — install-coexistence, tracer-analysis, radio-entity-live-compare,
  audio-path-decision, vice-radio-mechanism, EXPERIMENT_PLAN_run1.md, EXPERIMENT_PLAN_run2.md.
- `research/` — VISE v0.8.0 docs/ui/radio.md, docs/native-tracer.md, core extracts
  (`game_ui.cpp`, `core_dll.cpp`), `vice-radio-NOT_FOUND.md`, `larp-vodka-audio-layer-extract.md`.
- `audio/` — all tracks of both stations (POSHLAYA MOLLY owner mp3 ×2, opus ×2, awc ×2;
  Konchelga FM ogg ×2, opus ×2), duplicated from round10.
- `icons/`, `manifests/` — duplicated from round10.
- `tools/` — native_author.py, make_awc.py, fix_registration.py, decode_registry.py,
  test_native_author.py, konchelga_diag.rs, konchelga_probe.rs, konchelga_stream_diag.rs,
  konchelga_native_register.rs, konchelga_probe.dll + installed_probe_dll.sha256,
  konchelga_tracer_ctl.c + vise-sdk-vise.h + VISE-LICENSE.txt, installed_artifacts.sha256,
  analysis/ (session-31 scripts). VISE binaries are NOT committed.
- `base/` — not duplicated; `base/README.md` lists round4/round5/round10 base paths (still in git).
- `NOT_FOUND.txt` — ViceRadio source, `vise_native_trace.jsonl`, VISE binaries, base, stream hook.

## 5. Verification status
- **Verified by running:** VISE 0.8.0 loads and matches build 1.0.2.1; coexistence with mod,
  `vicerpf_mods.dll`, probe (runs 1 and 2); owner: name/icon present, stock normal, ours silent,
  low fps in run 1 and run 2 phase 1, normal fps in phase 0; phase 0 41.45 fps vs phase 1
  4.6–5.2 fps; script-native selection trace identical for ours vs stock; probe timeline
  (class-208/class-13 for stock only; class-32 playlists for both); pack TOC read ×4, AWC data 0.
- **Verified offline:** baseline hashes; VISE source offsets/publish path; ViceRadio source not
  public; VODKA audio module content; base audio-config descriptor shape (143 class-16 = 22
  visible 100–1260 B + 121 non-visible; ours 84 B from non-visible template); class-21/30/31/56/3
  reference statistics; tracklist variants (20 sound-set / 2 direct-track); run-2 pack read counts.
- **Hypothesis (open):** class-208/class-13 are built from the descriptor chain and fail for our
  84-byte template shape; the exact call that creates class-208 and the exact stream-open call are
  not identified; ViceRadio's feeding mechanism is unknown (source closed).

## 6. Proposed next step (new task, new numbered runs)
1. With owner approval: one numbered read-only run with a byte-guarded `VISE register_hook` on the
   class-208 constructors (`0x11746D0` / `0x807D40`, vtable `0x61DA2D0`) and their callers, to log
   caller/args for stock vs our station (no speculative hooks; signatures must be byte-verified
   first).
2. In parallel offline: author a mod build whose class-16 descriptor has a visible-stock shape
   (clone the minimal visible stock chain, e.g. `0xACBC6409` 100 B with class-21 `0xEAECC0F3` →
   class-98 `0xFE76F01B`, class-30 `0x3A273640`, class-79 `0x5ACDFE63`, class-68 `0xE4BE6330`,
   class-28 `0x2BE42A81`/`0x949F37D0`, class-23 `0xE5297253`/`0x2C638F55`; or a sound-set
   tracklist) reusing only stock objects, and test whether class-208 appears.
3. Decide Path B only if Path A fails, with explicit owner consent and only after obtaining the
   ViceRadio source/binary (Fluxer).

## 7. Commit confirmation
Bundle commit: `467652ecf449aeae0dbe12c0686933421610ca4e`
(Follow-up commits after the bundle commit refresh only this line and `MANIFEST.sha256.tsv`.)
