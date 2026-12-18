# KONCHELGA FM — gated native test plan

**Rule:** a later gate never repairs or excuses a failure in an earlier gate. Stop on the first
failure, preserve logs, and remove the staged mod before changing another variable. Tests are
offline/single-player only. Do not test modified archives online.

## Evidence labels

- **V-CORPUS:** measured directly on the supplied round2 files, with input hash recorded.
- **V-READBACK:** measured by parsing generated output again.
- **V-ARCHIVE:** measured by an independent RPF9 reader and loader read log.
- **V-RUNTIME:** observed in the native game path.
- **H:** hypothesis; never counts as a pass.

## G0 — Corpus identity and source pin (blocking)

1. Restore/provide `game-assets-round2/README.md` and `SOURCE_REF.txt`; read them before parsing.
2. Run `verify-blob`; require exactly 54,143,351 bytes and SHA-256
   `35b55a1d6df41d1c9997145238fb4315b14cb3db80259f358d86d6b053356d87`.
3. Check that `audio_config_report.json` has 835 pages, that page lengths and hashes reconstruct
   the blob exactly, and that page boundaries agree with raw offsets in `audio_config_region.bin`.
4. Parse `radiosim-schedule.json`; record its 23-station labels, all track/sound hashes, stream
   IDs, bank offsets and durations as the pre-change control catalog.
5. Pin the exact RadioSim commit in `AUTHORING.md`. **Integration result: PASS on the
   temporary corpus; see `evidence/g0-corpus.json`.** The corpus was removed from git after
   integration, so a future rerun needs the owner to restore it. Public source inspection is
   not a substitute for this gate.

Pass artifact: `work/g0-corpus.json` containing input hashes, page count, schedule hash and
source commit. No game asset is committed with the artifact.

## G1 — Generated-fixture writer tests

Run:

```bash
python -I tools/test_native_author.py
```

Require all tests to pass, including negative tests for a missing stream and a duration mismatch.
This proves only implementation mechanics (**V-READBACK**), not native loading.

## G2 — Real-base parse and collision audit (blocking)

1. Extract the actual standalone schema-86 Music and schema-166 Sounds entries from the named
   RPF, not by guessing boundaries in the concatenated blob.
2. Parse both with `native_author.py`; require schema 86/166 and the class-28
   `radio_track_category_music` anchor.
3. Require none of the new station, tracklist, track, song, artist, streaming-sound or leaf
   hashes to occur in either base resource or the control catalog.
4. Require every new low-29-bit stream ID to resolve exactly once in its own original AWC.
   Check the full 32-bit `hash_b` as well; low-29-bit uniqueness alone is insufficient.
5. Pin both base SHA-256 values in the build command.

Failure examples that block: missing category, duplicate hash, wrong source build, an AWC with
only a masked ID in metadata, multiple same-ID streams without a unique intended bank, or a
non-Opus stream.

## G3 — Object build and independent read-back

Run the documented `build` and `readback` commands. Require:

- every original indexed object byte-identical at its original data offset;
- one new class-16 station, one class-17 music tracklist, one class-15 item per track;
- every track's kind-2 ref resolves to its own new class-8 sound;
- class-8 duration equals the bank-derived duration in milliseconds;
- every class-8 child resolves to its own class-12 leaf;
- leaf `hash_a = joaat("core.radiostation.konchelga_fm/<bank>")`;
- leaf `hash_b` is the full JOAAT value and `hash_b & 0x1FFFFFFF` equals the AWC stream ID;
- the existing class-28 music category is referenced, not replaced;
- output and base resource hashes are recorded in `readback.json`.

Label the result **V-READBACK only**. Do not install yet.

## G4 — Stock-station non-regression diff (blocking)

Using the pinned RadioSim parser or SixNG as a second reader:

1. Export the rebuilt native graph without playing audio.
2. Require exactly one added station label, `radio_konchelga_fm`, and exactly the authored new
   track hashes. The stock control remains 23 stations if that is what round2 reported.
3. For every stock station, compare label, category membership, ordered track references, sound
   hashes, full wave hashes, durations and transition rules against the control export.
4. Require zero changed or removed stock stations/tracks and zero stock stream IDs referenced by
   KONCHELGA. This last check enforces the no-stock-recording requirement structurally.
5. Separately list UI/text gaps; do not hide them by borrowing a stock station label.

Any difference beyond the reviewed additions blocks archive construction.

## G5 — RPF9 writer and independent archive verification

1. Stage changed files in a new output/mod directory only. Keep the install read-only.
2. Build a real nested `sfx/core.radiostation.konchelga_fm.rpf` with a reviewed RPF9 writer and
   rebuild required parent archives. Do not rename a directory to `.rpf`.
3. Run the writer's `mod check`; then independently run `vicerpf verify --deep` on every changed
   archive and nested archive.
4. Read back both config entries and every new AWC from the rebuilt archive, then rerun G3/G4 on
   those archived bytes, not the staging copies.
5. Require the loader's signature handling to be explicit. A clear/rebuilt TOC with a stale
   signature is not accepted as a valid signed archive.

Pass label: **V-ARCHIVE structural**, still not a mount pass.

## G6 — Prove the new-pack mount rule before playback

Run two controlled launches with identical bytes except registration:

### Negative control A

- New nested RPF and config objects present.
- Candidate new mount/pack registration absent.
- Require no loader read of `core.radiostation.konchelga_fm.rpf` or its banks attributable to
  KONCHELGA. If the game reads/plays it anyway, capture the path and revise the rule rather than
  assuming registration is necessary.

### Positive experiment B

- Add exactly one reviewed registration change at a time: outer TOC entry, mount-list line,
  pack-list line. Do not change three surfaces simultaneously and call the result a rule.
- After each single change, inspect `vicerpf_mods.log` / `vicerpf mod reads` (or the equivalent
  loader log) for an open/read of the new nested archive and exact new bank paths.
- Require the stock archive reads and stock station graph to remain unchanged.

A mount rule is **proven** only when the minimal registration delta reproducibly changes "not
opened" to "opened/read", and removing that delta reverses the result. Record exact text lines,
entry path, loader version and logs (with game bytes excluded). Until then it remains **H**.

## G7 — BankSizes / native duration-link gate

1. First test the new banks without adding BankSizes records. Require a logged native bank read
   and correct duration resolution; absence of a crash is not enough.
2. If the native loader requires a record, add only one computed candidate for one short original
   test bank. Validate its six u32 fields against an independent reader and preserve every old
   BankSizes record.
3. If startup hangs or memory sizing fails, roll back. Do not try arbitrary `loaded`, `header`,
   pack or tail values. Investigate the separate memory-sizing surface identified by vicerpf.
4. Require native duration/bank matching for every track before enabling a multi-track build.

No BankSizes candidate is authorized by the object-graph build alone.

## G8 — Native graph and wheel gate

1. Re-export from the archive actually being loaded. Require the independent native parser to
   enumerate KONCHELGA with the expected track count and no stock-track references.
2. Establish how the radio wheel enumerates a new station. If a separate station-list/text/UI
   entry is required, author only new entries and rerun the stock non-regression diff.
3. Require the display label `KONCHELGA FM` to resolve natively. A fallback to another station's
   name, logo or recording is a failure.

No external audio process, WASAPI path, DSP substitute, browser player or stock recording is
permitted as a workaround.

## G9 — Minimal native playback and isolation

Only after G0–G8 pass:

1. Use one short, original, distinctly recognizable test signal in one new bank.
2. Enter a fresh offline test save, tune natively to KONCHELGA FM, and verify the signal follows
   native radio volume, tuning, vehicle entry/exit and station-change behavior.
3. Verify measured playback duration against class-8 duration and AWC metadata (allow the documented
   codec priming tolerance; do not extend the metadata to hide truncation).
4. Tune to every stock station in the control set and spot-check native identity/audio. Require
   no stock song, DJ line, advert or ident to originate from a KONCHELGA bank.
5. Add remaining original tracks only after the one-track test passes; repeat G3/G4/G9.

## G10 — Removal and repeatability

1. Remove/uninstall the staged mod; require stock behavior and loader reads to return to baseline.
2. Rebuild from the same pinned inputs; require identical config output SHA-256 values and AWC
   copies. RPF container bytes may differ only for documented writer nondeterminism.
3. Confirm no file under `external-native-radio/` is required by the installed result, then remove
   those temporary assets from git as planned. Keep only original user audio and authored code/
   metadata in the final mod.

## Current stop point

**Integration status (18.12.2026, session 11):** G0 and G1 pass. G2 partially passes: the real
named schema-86/166 base resources were parsed, the class-28 anchor was found, and all manifest
object hashes were checked for collisions, but real KONCHELGA AWCs did not exist yet. A
G3-style build/read-back probe passed against the real base using a synthetic AWC.

**Session 12 update:** real AWC banks for the two owner demo tracks were built with
`tools/make_awc.py` (music layout, flags 0xFF250001) and round-tripped through `vicerpf convert`
(PCM identical). G2 and G3 now pass on the real station: `build` and independent `readback`
report PASS for two tracks (full `hash_b`, low-29-bit stream IDs, durations, category anchor,
original-object preservation; see `evidence/authoring-demo-build.json`). The new nested pack
was built from a stock radio pack's column layout with all template entries removed and deep
verified, `vicerpf mod check` reported 0 errors, and a mod (variant A: rebuilt
`core.metadata.rpf` entries + new nested pack, **no** packlist registration) was installed into
`VODKA/mods` (rebuilt `audio.rpf`; `vicerpf verify`: 0 problems). Stock radio banks were found
listed in the BankSizes resource, so G7 is expected to be required.

**Sessions 13–16 update (in-game runs A–D):**
- A (variant A): loader loaded rebuilt `audio.rpf`; game read rebuilt `music_common` and
  `sounds_common`; new pack not opened (max audio read `0x6a54d8000` < pack `0x6a5566000`).
- B (+ `Core.RadioStation.konchelga_fm` in `config/packlist_rel.txt`): packlist read; pack still
  not opened. Cause found: `vicerpf` appends added entries at the end of the TOC, while game TOCs
  are sorted (outer `audio.rpf` by name64, nested archives by joaat), so the hash lookup misses.
  Fixed locally in `vicerpf-core` (`plan_edits` inserts added entries in sorted position).
- C (B + sorted TOC): the game **opened the new pack** (4 header reads at `0x6a5566000`).
  Mount rule verified: sorted TOC entry + packlist line.
- D (full mod v0.3.0: + 2 BankSizes records, + 25th `radiostationmetadata.zmt` item, + label in
  `global.zldbmt`, + 256×256 icon in loose store `data/ttdb/ui/ttdb_ui.ttpf`; rebuilt `audio.rpf`,
  `data.rpf`, `ttdb_ui.ttpf`): game read `music_common`, `sounds_common`, `packlist_rel.txt`,
  BankSizes and the new pack header, **but the station still did not appear in the radio wheel**;
  the log shows `radiostationmetadata.zmt`, `american_final.rpf` and icon textures were not read.
  G4, G8 (wheel registration), G9 (playback), G10 are not achieved; the open question of how the
  native wheel enumerates stations is handed to external AI in
  `../external-native-radio/round3/BRIEF_FOR_EXTERNAL_AI.md` (temporary folder).
