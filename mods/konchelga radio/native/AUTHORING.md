# KONCHELGA FM — native audio-config authoring (round 2)

**Status: object-graph writer + read-back verifier; not yet an installable mount patch.**
No WASAPI/DSP/external playback path is used or proposed. No stock station recording is
used. No game asset is included in this directory.

This document integrates the second external-AI result. The first-round research package
remains in `README.md`, `RESEARCH.md`, `TEST_PLAN.md`, `templates/` and `evidence/`.

## 0. Evidence boundary at integration

The temporary round-two corpus was present during integration and has since been removed from
git. Its verified source pin is preserved in `evidence/g0-corpus.json`:

- blob: 54,143,351 bytes, SHA-256
  `35b55a1d6df41d1c9997145238fb4315b14cb3db80259f358d86d6b053356d87`;
- 835 zlib pages decompress in order to exactly that blob;
- RadioSim export: 23 stock stations, game key
  `v5-6A5528DD0-8DF4B31FBF4A902-1CB3C870-8DF4B31CCC63833`;
- parser source: `CherryXIV/GTA-VI-RadioSimulator` commit
  `a75cf4dd189fb03882015e29bbff918b8be0a359`.

The writer was also exercised against the **real, named** `music_common.dat86.rel` and
`sounds_common.dat166.rel` entries extracted read-only from `audio.rpf/core.metadata.rpf`.
That probe is recorded in `evidence/authoring-real-base-probe.json`. It proves schema parsing,
category-anchor discovery, hash-collision checks, append serialization and graph read-back.
It does **not** prove engine acceptance, pack discovery, radio-wheel registration or playback.

Two authoring-time defects were corrected after verification:

1. AWC tag words use 8-bit kind + 28-bit size + 28-bit offset; the AI's 29-bit stream-ID mask
   was wrongly reused for tag size/offset.
2. Real schema-86/166 object indexes group hashes by low byte before sorting numerically;
   the AI's four candidate orderings did not include this and rejected the real base.

## 1. Concrete deliverables

- `konchelga.json` — station manifest for our two original demo tracks. It references
  `audio/neon_drift.awc` and `audio/midnight_coast.awc`, which must be generated from our own
  Opus originals before `build` can run. No stock recording is referenced.
- `tools/native_author.py` — standard-library JOAAT, ADAT reader, schema-86/166 append writer,
  full graph read-back, original-object preservation check and mount-plan generator.
- `tools/test_native_author.py` — generated-fixture tests; contains no game bytes.
- `AUTHORING_TEST_PLAN.md` — ordered, reversible gates and negative controls.
- `evidence/g0-corpus.json` and `evidence/authoring-real-base-probe.json` — integration
  evidence, hashes and results only; no game bytes.

A successful `build` writes:

```text
<out>/
  config/
    music_common.dat86.rel       # complete rebuilt resource, original objects + additions
    sounds_common.dat166.rel     # complete rebuilt resource, original objects + additions
  pack/
    core.radiostation.konchelga_fm/
      neon_drift.awc             # copied only from our own original input
      midnight_coast.awc         # copied only from our own original input
  bank_sizes_candidates.bin      # 24-byte candidate records; NOT automatically applied
  mount-plan.json                # explicit unresolved registration surfaces
  readback.json                  # hashes, per-track linkages and preservation result
```

The output config resources are **not loose files the game will discover**. They must replace
the corresponding entries inside a copy of `audio.rpf/core.metadata.rpf` through an RPF9
writer. The new pack likewise must become a real nested RPF9 entry, not merely a folder with
an `.rpf` suffix.

## 2. Verified format facts vs. hypotheses

### 2.1 Format facts used by the writer

| Item | Concrete layout / rule |
|---|---|
| Resource header | Little-endian `u32 schema`, `u32 data_len`, data at `+8`; first data word is `0x045A88EA`. Two length-prefixed tables precede the `(hash, data_offset)` object index. |
| Music schema | `86`. External references are `(u32 hash, u32 kind)`; kind `4` addresses Music objects and kind `2` addresses Sounds objects. External relocation entries are file offsets; subtract 8 for the data offset. |
| Station | Class `16` (`0x10`): own station hash at `+0x08`; tracklist count at `+0x3C`; each 12-byte entry is `(tracklist ref, condition, flags)` at `+0x40`; then category-rule and trailing-rule arrays. The writer creates one list, condition `0xFFFFFFFF`, flags 0, and no extra rules. |
| Tracklist | Class `17` (`0x11`): category ref at `+0x08`, optional class-2 sound-set ref at `+0x44`, direct track count at `+0x48`, direct class-15 refs at `+0x4C`. The writer uses direct refs and sets the optional set to `0xFFFFFFFF`. |
| Music category | The tracklist references the existing class-28 object whose hash is `joaat("radio_track_category_music")`. The builder refuses to invent this class or proceed if the anchor is absent. Reusing category semantics does not reuse a station or recording. |
| Track item | Class `15` (`0x0F`), 20 bytes: own track hash at `+0x08`, external kind-2 sound ref at `+0x0C`, optional class-12 song-metadata ref at `+0x10` (`0xFFFFFFFF` when absent). |
| Song metadata | Class `12`, 108 bytes for one artist: own hash at `+0x08`, 64-byte NUL-padded ASCII title key at `+0x0C`, artist count at `+0x60`, then `(artist ref, flags)`. Class-7 artist records carry a 64-byte key at `+0x05`. |
| Sounds schema | `166`. Object references in sound graphs are indices in **data-offset order**, not hash-index order. Appending preserves every old index. |
| StreamingSound | Class `8`: no-header form `08 00`, `u32 duration_ms`, `0C 01`, `u32 child_index`. This gives the duration immediately before the record view used by RadioSim. |
| SimpleSound / `hash_b` | Class `12`: `0C 00`, `u32 container_hash` (`hash_a`), `u32 wave_hash` (`hash_b`), three zero tail bytes. The writer stores the **full 32-bit** JOAAT wave hash, not a pre-masked value. |
| AWC stream ID | `stream_id = joaat(stream_name) & 0x1FFFFFFF`. The builder requires exactly one stream with that ID in the named input bank. |
| Duration | Class-8 duration is milliseconds. It is derived from the actual AWC format/channel metadata, and an optional manifest duration must agree within 50 ms. It is never copied from another song. |
| Bank/package linkage | Container hash is `joaat("<pack>/<bank>")`, e.g. `joaat("core.radiostation.konchelga_fm/neon_drift")`. This rule is independently documented by vicerpf's bank-table analysis. |
| Preservation | New objects are appended. Existing object bytes and data offsets do not move; existing external rows and sound data-order indices do not change. The read-back compares every original indexed object byte-for-byte. |

### 2.2 Hypotheses / unresolved — do not represent these as proven

1. **Minimal station behavior.** A class-16 station with one music list and no transition or DJ
   rules is structurally valid, but engine acceptance and default scheduling still need a live
   native test. No stock transition object is cloned to hide this uncertainty.
2. **Cross-resource visibility.** New kind-2 refs from the rebuilt common Music resource to the
   rebuilt common Sounds resource should resolve by hash. This is supported by the format, but
   has not been observed in the running game.
3. **Pack registration.** Research identifies an audio mount-list text resource beginning
   `BaseCommon:` and a pack-list resource beginning `core.ambience.` in the early carve, plus
   the outer `audio.rpf` TOC. The exact lines required for a brand-new radio pack must be read
   from round2 and established by a negative/positive mount experiment. A filename convention
   alone is **not** a mount rule.
4. **BankSizes.** vicerpf documents 24-byte records of the form
   `(container, size, loaded, aligned_header, pack, 4)` for one bank class. The build emits
   candidates with real values, but does not patch schema 26. It is unresolved whether the new
   banks can be treated as streamed/unlisted or require new records and accompanying memory
   sizing changes. Blindly adding a record is explicitly blocked.
5. **Radio wheel and text.** A schema-86 station object is not proof that the wheel enumerates
   it or that `KONCHELGA FM` has a localized label/icon. Those are separate registration/UI
   gates, not silently replaced by an external player.

## 3. Commands

Run from `mods/konchelga radio/native/` with Python 3.10+.

### 3.1 Hash and supplied-blob identity

```bash
python tools/native_author.py hash \
  radio_konchelga_fm \
  radio_track_category_music \
  konchelga_fm_neon_drift \
  core.radiostation.konchelga_fm/neon_drift

python tools/native_author.py verify-blob \
  --blob "../external-native-radio/game-assets-round2/converted/audio_config_blob.bin" \
  --out work/blob-identity.json
```

The `verify-blob` path above refers to the temporary corpus that was used during integration
and then removed from git. Its result is preserved in `evidence/g0-corpus.json`; rerun the
command only if the owner restores that corpus. A hash or size mismatch exits nonzero. The
candidate scan is **diagnostic only**; concatenated 64 KiB pages do not by themselves prove
original file boundaries. Use the page report and, preferably, real named RPF entries for
authoritative extraction.

### 3.2 Synthetic unit/read-back tests (no game files)

```bash
python -I tools/test_native_author.py
```

The main test walks station → tracklist → track → StreamingSound → SimpleSound and checks
full `hash_b`, low-29-bit ID, container, duration and original-object preservation.

### 3.3 Obtain authoritative base resources

Using a current vicerpf and your own game installation (paths shown as separate arguments for
clarity):

```bash
vicerpf cat "audio.rpf/core.metadata.rpf/721304c4e3b39fd6" --layer vodka > work/base/music_common.dat86.rel
vicerpf cat "audio.rpf/core.metadata.rpf/eea904bacae41bbe" --layer vodka > work/base/sounds_common.dat166.rel
```

Confirm the extracted schemas and category anchor by running the build. Pin the expected
source hashes after inspecting them:

```bash
python tools/native_author.py build \
  --manifest konchelga.json \
  --music work/base/music_common.dat86.rel \
  --music-sha256 2400fd0e19b1638d4762c53d0869b1c071c1356586077810979b19f81862ae08 \
  --sounds work/base/sounds_common.dat166.rel \
  --sounds-sha256 6ee6638ac7f5b1ad308a6f6971500434b1f03272a02cf14daa3efe2ebd236a7d \
  --out work/build
```

You may omit the two hash arguments for the first exploratory parse; use them for every actual
patch build. Input resources and input AWCs are never modified. The output directory must be
empty unless `--force` is explicitly given.

To author several tracks, add individually named entries to `tracks`. Each entry needs an
original AWC, unique `id`, unique wave `stream`, bank name, and optional title/artist keys.
Title and artist keys are limited to 63 ASCII bytes. The builder rejects duplicate hashes,
missing streams, ambiguous duplicate stream matches, non-Opus streams and duration mismatches.

### 3.4 Independent read-back

```bash
python tools/native_author.py readback \
  --manifest konchelga.json \
  --music work/build/config/music_common.dat86.rel \
  --music-base work/base/config/music_common.dat86.rel \
  --sounds work/build/config/sounds_common.dat166.rel \
  --sounds-base work/base/config/sounds_common.dat166.rel
```

Expected result: `PASS`, the number of tracks, and `mount_status: not tested by this command`.
This command does not inspect an RPF and must not be cited as an in-game result.

## 4. Precise integration structure (gated, not yet authorized)

Only after `AUTHORING_TEST_PLAN.md` gates G0–G4 pass:

```text
mod staging/
  audio.rpf/
    core.metadata.rpf/
      config/
        music_common.dat86.rel       # rebuilt output; all old objects preserved
        sounds_common.dat166.rel     # rebuilt output; all old objects preserved
    sfx/
      core.radiostation.konchelga_fm.rpf/
        neon_drift.awc                 # our original audio, full hash_b matches its stream ID
        midnight_coast.awc             # our original audio, full hash_b matches its stream ID
```

Use an RPF9 writer such as a reviewed current vicerpf to construct the nested archive and
rebuild changed parents. Run its `mod check` and `verify --deep`; do not hand-roll a TOC patch
from the concatenated carve. Mount-list/pack-list edits and BankSizes remain blocked until
their gates in `AUTHORING_TEST_PLAN.md` produce concrete evidence. Never install `bank_sizes_candidates.bin`
as a standalone file; it is a review artifact containing proposed records only.

## 5. Sources

These are source-layout evidence; the corpus/source pin and real-base probe are recorded in
`evidence/` and are not substitutes for an engine/mount test:

- RadioSim, `RadioSim/Game/AudioConfig.cs`, `Awc.cs`, `GameIndex.cs`; public repository
  `CherryXIV/GTA-VI-RadioSimulator`. It documents the record view
  `[0c 01][id][0c 00 or 0c 11 00 40 03][hash_a][hash_b]`, duration immediately before it,
  low-29-bit IDs, and bank selection by matching duration.
- SixNG, `crates/sixng-core/src/radio.rs` and `audiometa.rs`, including the schema-86 synthetic
  writer test and schema-166 class-8/class-12 tests; public repository `holdmysocks/SixNG`,
  radio parser PR #657. This is the basis for the append writer and relocation handling.
- vicerpf, `docs/FORMAT.md` and `docs/REFERENCE.md`; public repository `0x000NULL/vicerpf`.
  It documents ADAT layout, `joaat("<pack>/<bank>")`, BankSizes records, nested RPF9 writing,
  read-back verification, signature-check requirements and loader read logs.
- PercyStar `src/dat.rs`; public repository `rpatty-dev/PercyStar`. It identifies the early
  audio mount-list and pack-list resource prefixes used as leads for the mount experiment.

The exact RadioSim commit and key source files are pinned in `evidence/g0-corpus.json`; they came
from the supplied round-two `SOURCE_REF.txt`, not from an assumed current public checkout.
