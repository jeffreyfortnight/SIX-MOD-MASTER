# KONCHELGA FM / POSHLAYA MOLLY — session 32 report for the reviewer

Date: 18.12.2026. Goal unchanged: a **new** station with native game-engine sound; no WASAPI, no
stock station/track/schedule edits, game folder read-only, extraction into `work/`.
Convention: **verified by running** / **verified offline** / **hypothesis**.

This session built and installed **v0.11.0** with ONE behavioural variable — the class-16 station
descriptor cloned from the minimal visible stock station `0xACBC6409` (100 B) — kept the v0.9.0
sound graph unchanged, installed a read-only VISE hook plugin on the two class-208 constructors,
and performed ONE numbered run (N=1) with the owner's scenario. No fixes beyond the descriptor,
no second run, no stock/schedule/WASAPI edits.

## 0. Answers in brief

1. **Did the visible-shape descriptor produce class-208 for our station? NO.** In run 1 the stock
   Flash FM control has the class-208 vtable (`image_base + 0x61DA2D0`) at `+0x030`/`+0x038` from
   t=14 s through t=90 s (39 / 38 ticks). Our station's `+0x030`/`+0x038` never held a class-208
   vtable object: the raw values are non-pointers (`0x23da0100ecd2ec6d`, `0x4200230180060043`).
   **The hypothesis "the 84-byte descriptor shape alone is the gate for class-208" is REFUTED.**
2. **Did the descriptor clone change anything at runtime? YES (verified by running).** Our station
   object now points at the real stock class-21 `0xEAECC0F3` (`+0x380`; before: 16-byte stub
   `0x52286504`), has the category anchor `0x2BE42A81` (`+0x370`/`+0x378`), and gets a real
   **class-13** object at `+0x1A8` for the whole selection window: t=34 s .. t=70 s (19 ticks,
   ~36 s), then 0 at t=72 s — exactly when the owner selected our station and switched to stock.
   In session 31 launch 7 the probe window ended before selection (`+0x1A8` absent); in session 30
   it was transient (t=32/40 s). So the station now reaches the class-13 selection state, but the
   class-208 stream/voice objects are still not created.
3. **Did the engine read the AWC data? NO.** `vicerpf_mods.log` (1365 lines): 560 audio.rpf reads,
   4 inside our pack range — all at rel `0x0` (`0x6A556F000 +0x1000`, pack TOC); **0 reads at
   AWC data (rel >= 0x9000)**. `data.rpf` 622 reads. The pack is still at `0x6A556F000` (magic
   `9FPR` checked before the run).
4. **What did the read-only class-208 hook show?** Plugin `konchelga_c208_hook.asi` v0.1.0
   registered both hooks with expected prolog bytes: `hook A rva=0x11746d0 status=ok(0)`,
   `hook B rva=0x807d40 status=ok(0)` (`vise.log`: `loaded plugin 'konchelga_c208_hook.asi'`,
   `plugin directory load complete: loaded=1, failed=0`). 164 sampled event lines (250 ms/key
   throttle): **83 A + 81 B**, callers only `0x11742e7` (A) and `0x807c71` (B), time 31.3–146.9 s.
   It captured the stock station's `+0x038` object `0x2930fbbe0` (B at 112.484 s, A at 114.688 s).
   No argument ever pointed at a class-16 descriptor (0 `class16` hints). Our station's
   `+0x030`/`+0x038` never received an object constructed by these two functions: the constructors
   are generic class-208 stream/voice constructors called for other objects; for our station the
   engine does not reach them (or fails before them).
5. **Sound / UI / stock (verified by running + owner report):** game loaded, fps normal (launcher
   stats 34.5–60.9 fps, last 35.2 fps; VISE tracer off), **name and icon present**, **our station
   still silent**, **stock radios normal**. Registration intact: 142 stations, `UI[24] match=true`,
   `GetRadioStationUiData(0xEC536D31)` returned hash + icon `0x0f1bd6be66f3a428`, `STATION MATCH
   index=22 settings=0x10e57e1e3 NameHash=0xec536d31 WheelPosition=24000 flags=0xaaaaa000
   visible=true`. Runtime descriptor prefix `1000a0aaaa000000316d53ecc05d0000000000007d222000`
   (`+0x14` = `0x20227d` = `0x200000 | 8829`; the loader tags external rows with `0x200000`).
6. **Deployed install verified (lesson of session 30):** installed with the patched CLI
   `work/vicerpf-src/target/release/vicerpf.exe`, not release 0.4.0. `mod list`: v0.11.0, 20 files.
   Deployed `radiostationmetadata.zmt` = **2416 B, `bf5482c6…`**, separate `patch.json` entry absent
   from `data.rpf`; music `ea3a75dc…` (new), sounds `71a940ca…` (v0.9.0 unchanged), BankSizes
   `a1dd1fae…`, packlist `7b6fd791…`, AWC `3ff9510d…`/`df7a248c…`, locales `5ce73951…`/`f67caf74…`
   all unchanged; `verify --deep` 0 problems (audio 105/7286, data 42/23075, ttdb 0).

## 1. Phase 0 — baseline and backups (verified offline)

`logs/baseline/` (`baseline.json`, mod-list, mod-check, verify-deep). Installed mod v0.9.0 was
byte-identical to `work/backup/konchelga-native-v09-package`; `mod list` showed v0.9.0. Backups in
`work/session32/backup/`: `konchelga_probe.dll` `e5c32e33…c13c`, `mods.ini`, `vise.ini`,
`vicerpf_mods.dll`, `custom_radio.dll`, VISE proxy, and a full copy of the v0.9.0 package for
rollback. Pre-run logs were moved to `work/session32/pre-run-logs/` so run-1 logs are clean.
Rollback was not needed (UI and registration stayed intact).

## 2. Phase 1 — v0.11.0 descriptor clone (verified offline + deployed check)

- `native/tools/native_author.py`: station descriptor is now the **100-byte** visible-stock shape
  cloned from `0xACBC6409`: `+0x00` header `10 00 a0 aa aa 00 00 00`, `+0x08` hash `0xEC536D31`,
  `+0x0C` WheelPosition 24000 (`0x5DC0`), `+0x10` float `0.0`, `+0x14→0xEAECC0F3` (class 21),
  `+0x18→0x3A273640` (class 30), `+0x1C..+0x2C=0xFFFFFFFF`, `+0x30→0xC76F5BDA` (kind 32),
  `+0x34=0`, `+0x38=0`, `+0x3C=1`, `+0x40→0x0F1BFFD1` (our tracklist), `+0x44=0xFFFFFFFF`, `+0x48=0`,
  `+0x4C=2`, `+0x50→0x2BE42A81` (class 28), `+0x54→0xE5297253` (class 23), `+0x58→0x949F37D0`
  (class 28), `+0x5C→0x2C638F55` (class 23), `+0x60=0`. All stock targets reuse existing ext rows;
  no new stock objects authored, no duplicated ext rows.
- **Local re-verification of the reviewer's summary (differences recorded):**
  - `+0x4C` is the **literal value 2 with no relocation marker** in base `ext_rel` (checked on the
    base resource); it is **not** a pointer to class-68 `0xE4BE6330` (row 2 coincidence). Our
    clone keeps the stock literal and does not add a relocation there.
  - `+0x50` raw `0xB2` (=178) with relocation → ext row 178 → `0x2BE42A81`; `+0x54` → row 10384 →
    `0xE5297253`; `+0x58` → row 9049 → `0x949F37D0`; `+0x5C` → row 10274 → `0x2C638F55`.
  - class-21 `0xEAECC0F3` in base `music_common` is 36 B with **5** refs at `+0x10..+0x20`
    (`0x896EB522`, `0x4253A0F1`, `0x53FE388B`, `0xDAB80268`, `0x8C62913F`); hashes
    `0x8B1F9F27`/`0xFE76F01B` are not referenced by this object. The object is reused read-only.
- **Exactness of the clone:** our descriptor differs from stock `0xACBC6409` only at `+0x08..+0x0B`
  (hash), `+0x0C..+0x0D` (WheelPosition) and `+0x40..+0x42` (tracklist row); the set of relocation
  fields is identical (`0x14, 0x18, 0x30, 0x40, 0x50, 0x54, 0x58, 0x5C`).
- **Sounds kept v0.9.0:** `build --sounds-from work/konchelga-native/rebuild-v09/config/sounds_common.dat166.rel
  --sounds-layout v09`; output sounds sha `71a940ca…440fa6ad` identical to v0.9.0. `music_common`
  `ea3a75dc…a8976a14` (11031507 B; +32 B vs v0.9.0 = +16 B object + 4 relocation entries × 4 B).
  Diff v0.9.0 → v0.11.0: only object `0xec536d31` changed; 0 objects added/removed.
- **Gates:** `test_native_author.py` 7/7 OK; `readback` PASS (2 tracks, music/sounds hashes above);
  `mod check` 20 files, 0 errors, 2 expected warnings; `verify --deep` 0 problems before and after
  install. Staging `work/konchelga-native/staging-v0.11.0` → installed with patched CLI
  (`logs/install-v11.log`). Deployed check in `logs/deployed-hashes.json`; pack magic `9FPR` at
  `0x6A556F000` in deployed `VODKA/mods/rpf/audio.rpf`.
- Full evidence: `evidence/descriptor-clone-build.json`.

## 3. Phase 2 — read-only class-208 hook via VISE (verified offline + by running)

- Prologs re-verified bytewise in the game image (read-only):
  - A `0x11746D0` (function 0x11746D0..0x117483D): first 16 bytes
    `56 57 53 48 83 ec 30 c5 f8 29 74 24 20 48 89 ce`;
  - B `0x807D40` (0x807D40..0x807DE1): first 16 bytes
    `56 57 48 83 ec 28 48 8d 05 83 25 9d 05 48 89 ce`;
  - vtable `0x61DA2D0` xrefs in `.text`: only `0x807d46` (inside B) and `0x11746e5` (inside A).
- Plugin `native/vise/konchelga_c208_hook.c` (compiled `work/session32/build/konchelga_c208_hook.asi`,
  sha256 in `tools/installed_artifacts.sha256`, installed in `VODKA/plugins/`): uses
  `host->register_hook` with `expected` first-16 bytes (VISE itself refuses on mismatch; status
  `ok(0)` for both). Detours log `time_ms`, tid, ctor, caller RVA, `rcx/rdx/r8/r9` and a safe
  `class16:0x<hash>` hint when an argument points at a readable class-16 descriptor; then call the
  original with the same arguments and return its result. Throttle 250 ms per (ctor, caller, hint).
  No game-memory writes, no value changes. `vise.ini` `[tracer] enabled=false` (tracer stays off;
  fps normal).
- Evidence: `evidence/class208-hook-log.json`.

## 4. Phase 3 — run 1 of 1 (N=1): results (verified by running)

Plan: `evidence/EXPERIMENT_PLAN.md`. Owner scenario: load world → car → our station ~30 s → stock
~30 s → exit/re-enter the car → exit. One launch (probe pid 23664, 45×2 s window).
- Owner report: game loaded, fps normal, name/icon present, **our station still silent**, stock
  radios normal.
- Probe timeline (`evidence/run-result.json`):
  - control Flash FM: class-208 vtable at `+0x030`/`+0x038` from t=14 s to t=90 s (39 / 38 ticks);
  - ours: **no** class-208 vtable at `+0x030`/`+0x038` at any tick (fields are non-pointers);
  - ours `+0x1A8`: class-13 object `0x108e718f0` present t=34..70 s (19 ticks), 0 again at t=72 s;
  - ours `+0x358`: object `0x13a741e80` from t=34 s; its first qword is `0x29346a3d0` (heap, not the
    image vtable) — the probe's `class=208` label there is a first-byte heuristic false positive
    (same for control `+0x190`, whose first qword is `0xc5f0175e7adb39d0`);
  - ours `+0x380` → class-21 `0xEAECC0F3`; `+0x370`/`+0x378` → class-28 `0x2BE42A81`;
  - counters `+0x604`/`+0x610` advance throughout (e.g. 0x331 at t=90 s).
- Pack reads (`evidence/pack-reads.json`): 4 reads at pack rel `0x0` size `0x1000`; 0 at rel >= 0x9000.
- Hook log: 164 events (A 83, B 81), callers `0x11742e7`/`0x807c71`, 0 class16 hints, stock
  `+0x038` object `0x2930fbbe0` captured. No shutdown summary line (runner ends the title without a
  clean VISE shutdown — same as session 31); event lines are flushed immediately and complete.
- **Interpretation:** the visible-shape descriptor is necessary but **not sufficient**: it changed
  the runtime station object and enabled the class-13 selection state (`+0x1A8` for the full
  selection window), yet the class-208 stream/voice objects (`+0x030`/`+0x038`) are still not
  created and the AWC data is never read. The remaining gate is between the class-13 state and
  class-208 construction (or class-208 creation depends on something else still missing, e.g.
  another descriptor/sound-set/tracklist dependency). Exact failing call remains **not identified**.

## 5. Proposed next step (new task, new numbered run; no run requested now)

1. Offline: compare the stock Flash FM descriptor chain (class-16 → class-21 → class-98 etc.,
   class-56/3/31, sound-set tracklist) against our now-visible-shape chain; identify which
   referenced object/field our station still lacks (e.g. class-98/89/79/68/28/23 chain vs our
   direct-track class-17 tracklist). The reviewer's session-31 statistics: 20/22 visible stock
   stations use the sound-set primary tracklist (class-2); ours uses direct-track.
2. If a candidate is found: one new numbered run with a single change (e.g. sound-set tracklist or
   the missing class-21 chain), keeping the class-208 hook and probe in place.
3. The hook plugin can be extended (still read-only) to log callers of the helper that calls ctor A
   (`0x11742E2` inside `0x1174200..`) and to check whether any call is attempted with a pointer near
   our station's `+0x030`/`+0x038`; signatures must be byte-verified first.

## 6. Bundle contents
- `logs/baseline/` — baseline.json, mod-list, mod-check, verify-deep-*.
- `logs/` — `build-v11.log`, `readback-v11.log`, `mod-check-v11.txt`, `install-v11.log`,
  `deployed-hashes.json`.
- `logs/run1/` — `launcher.log`, `konchelga-probe.log`, `vicerpf_mods.log`, `vise.log`, `vise.ini`,
  `konchelga_c208_hook.log`.
- `evidence/` — `descriptor-clone-build.json`, `class208-hook-log.json`, `pack-reads.json`,
  `run-result.json`, `EXPERIMENT_PLAN.md`.
- `tools/` — `native_author.py`, `test_native_author.py`, `konchelga_c208_hook.c`,
  `konchelga_c208_hook.asi`, `build-c208-hook.cmd`, `vise-sdk-vise.h`, `VISE-LICENSE.txt`,
  `konchelga_probe.dll`, `installed_artifacts.sha256`, `analysis/` (session-32 scripts).
  VISE binaries are NOT committed.
- `audio/`, `icons/`, `manifests/` — duplicated from round11 (all tracks of both stations).
- `base/README.md` — round4/round5/round10/round11 paths, not duplicated.
- `NOT_FOUND.txt` — missing bbc logs (VISE proxy), shutdown summary line, VISE binaries, base,
  unidentified stream-open call.

## 7. Verification status
- **Verified by running:** v0.11.0 installed and registered (142 stations, `UI[24] match=true`,
  `GetRadioStationUiData` hash+icon, `STATION MATCH index=22`, visible=true); owner: game loaded,
  fps normal, name/icon present, our station silent, stock normal; probe: control class-208
  vtable at +0x030/+0x038, ours none; ours class-13 at +0x1A8 t=34..70 s; pack TOC read ×4, AWC
  data 0; hook A/B registered ok, 164 events, stock +0x038 object captured, 0 class16 hints;
  `verify --deep` 0 problems after install.
- **Verified offline:** baseline hashes; v0.11.0 build/readback/tests/mod check; descriptor
  byte-diff vs stock `0xACBC6409`; prolog bytes and vtable xrefs; deployed entries and absence of
  a separate patch.json entry; pack magic at `0x6A556F000`.
- **Hypothesis (open):** descriptor shape alone is not the class-208 gate (refuted by run 1); the
  remaining missing dependency between the class-13 state and class-208 construction is unknown;
  the exact stream-open call is still not identified.

## 8. Commit confirmation
Bundle commit: `884450fe1558c9ee1f8099b60114703fe9d8f918`
(Follow-up commits after the bundle commit refresh only this line and `MANIFEST.sha256.tsv`.)
