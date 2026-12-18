# Task for external AI — round 3: make KONCHELGA FM appear in the native radio wheel and play natively

**Date:** 18.12.2026. **Repository:** `https://github.com/jeffreyfortnight/SIX-MOD-MASTER` (branch `main`),
this brief and all assets are in `mods/konchelga radio/external-native-radio/round3/`.
You probably do not have the game installed: work from the files in this folder. Mark every conclusion as
**verified by files** or **hypothesis needing an in-game test** — we will integrate and test locally.

## Goal

A brand-new radio station **KONCHELGA FM** (`radio_konchelga_fm`) played **natively by the game audio engine**
(world emitter, distance falloff, tuning, radio wheel), built from two owner-provided tracks
(«Буду твоим пёсиком», «Райские цветы»). Game: GTA VI Xbox Series build **1.0.2.1**, RPF9, launched through
VODKA v0.7.7 with the vicerpf mod loader (`vicerpf_mods.dll` v0.1.1).

**Hard constraints**

- Do **not** replace, retune, rename or modify any stock station or stock recording. Only our two tracks and
  new objects/entries may be used.
- No WASAPI/DSP/external-player imitation. The game must own the sound.
- Do not rely on `radioschedule.zmt` edits for stock stations; do not edit stock station objects.
- Keep the repo structure; put your result in a new folder `round3-result/` (or return files mirroring the
  paths below) with a short report. Do not commit game files yourself; we integrate and remove temporary
  assets after integration.

## What changed since round 2 (short version)

Round 2 gave us an offline **append writer + read-back** for the audio-config graph (schemas 86/166) and a
verified format for a new streamed music AWC bank. Since then we:

1. Built real AWC banks for the two owner tracks (`tools/make_awc.py`), built the station graph with
   `tools/native_author.py` against the real base resources (read-back PASS, original objects preserved
   byte-for-byte).
2. Built a new nested pack `sfx/core.radiostation.konchelga_fm.rpf` (2 AWC entries, columns from a stock radio
   pack template, template entries deleted) and a mod that replaces `music_common`/`sounds_common` in
   `audio.rpf/core.metadata.rpf`.
3. Ran it **in the game** (runs A–D, see `logs/`):
   - Run A: loader loaded rebuilt `audio.rpf`; game read our rebuilt `music_common` and `sounds_common`;
     new pack not opened.
   - Run B: added `Core.RadioStation.konchelga_fm` to `core.metadata.rpf/config/packlist_rel.txt`; game read
     it, still did not open the pack.
   - Run C: found and fixed a `vicerpf` writer bug — it appends new entries at the end of the TOC, but the
     game's TOCs are sorted (outer `audio.rpf` by name64, nested packs and `core.metadata.rpf` by joaat), so
     binary search missed our entry. With a sorted TOC the game **opened our new pack** (header read at boot
     like all 103 stock packs).
   - Run D: added the remaining pieces we believed were needed: 2 BankSizes records, a 25th item in
     `data.rpf/data/audio/radiostationmetadata.zmt`, a `KONCHELGA FM` label in `global.zldbmt`, a 256×256
     icon in `data/ttdb/ui/ttdb_ui.ttpf`. The game loaded all three rebuilt files, read our configs and
     BankSizes, opened our pack header — **but the station still does not appear in the radio wheel**, and the
     loader log shows the game never read `radiostationmetadata.zmt`, `american_final.rpf` or the icon
     texture in that session.

Details, exact formats and evidence: **`STATUS_AND_FINDINGS.md`** (read it before anything else).
Asset inventory: **`README.md`** in this folder.

## What we need from you

1. **Find how the native radio wheel actually enumerates stations and how a station becomes selectable.**
   Our run-D evidence suggests `radiostationmetadata.zmt` (and `global.zldbmt`, `ttdb_ui.ttpf`) may be read
   only for other UI paths (e.g. the bbc-mods overlay), or later, or from another place — or our record is
   wrong. Candidates to check: `radioschedule.zmt` (`levels.rpf/levels/americas/audio/radioschedule.rpf`),
   station lists/objects in `audio.rpf/core.metadata.rpf` resources (`audioconfig_common`,
   `categories_common`, `music_common`, …), `data.rpf/data/audio/*`, the executable's strings/tables.
   Deliver the exact registration change(s) (new objects / patch / entries) needed for KONCHELGA FM to be
   listed and tunable, or a precise diagnosis of what blocks it.
2. **Validate our station graph and bank linkage.** Is a class-16 station with one class-17 music tracklist
   referencing class-28 `radio_track_category_music`, two class-15 track items → class-8 StreamingSound →
   class-12 SimpleSound leaves (`hash_a = joaat("core.radiostation.konchelga_fm/<bank>")`, full `hash_b =
   joaat(stream_name)`, duration) sufficient for native radio playback? Check whether transition/DJ rules,
   schedule links, song-metadata/artist records, a station-list reference, or other fields are required, and
   correct our objects if needed.
3. **Validate our new pack / BankSizes / packlist.** Check the BankSizes record layout we inferred
   (`game-assets/audio.rpf/core.metadata.rpf/85428c98e5b4a8a6.bin` original vs `bank_sizes.patched.bin`),
   the group hash `joaat("radio.stream")`, flag 2, `header = 0x800`, `size/loaded` values, the nested archive
   entry name hash `name64("sfx/core.radiostation.konchelga_fm") = 0x854b3f0cd21c8679`, and the
   `packlist_rel.txt` line. Say what is wrong or missing.
4. **Wheel UI (label + icon).** We added label `0xEC536D31 -> "KONCHELGA FM"` to `global.zldbmt` and icon
   `radio_konchelga_fm` (name64 `0x0F1BD6BE66F3A428`, LE hex `28a4f366bed61b0f`, 256×256 RGBA) to the loose
   store `data/ttdb/ui/ttdb_ui.ttpf`. If the native wheel uses a different texture/store/name/table, give the
   exact requirement.
5. **Deliver a concrete, testable result**: corrected files/patches (new objects in schema 86/166 resources,
   BankSizes, packlist, wheel/registration resources, etc.), scripts if useful, and a report that separates
   proven facts from hypotheses. We will apply it to a rebuilt `audio.rpf` / `data.rpf` / store, install with
   the patched `vicerpf`, and test in game.

## What is in this folder

- `STATUS_AND_FINDINGS.md` — verified in-game results, all decoded formats, our tools and how they were used.
- `README.md` — inventory of every asset here and what it is.
- `mod/` — our full mod v0.3.0 exactly as installed in run D (8 files + `vicerpf-mod.json`): rebuilt
  `music_common` / `sounds_common` / patched BankSizes / `packlist_rel.txt`, the new nested pack with our two
  AWC banks, `radiostationmetadata.zmt.patch.json`, `global.zldbmt.json` label, `radio_konchelga_fm.png`.
- `audio/` — the two owner tracks as mp3, Ogg Opus (48 kHz stereo, libopus 160k, 20 ms frames, pre-skip 312)
  and the AWC banks built from them.
- `game-assets/` — original game files needed to reason offline (read-only reference, temporary):
  - `audio.rpf/core.metadata.rpf/*.bin` — all 18 entries of the original `core.metadata.rpf` (audio config
    resources, incl. `music_common` 721304c4e3b39fd6, `sounds_common` eea904bacae41bbe, BankSizes
    85428c98e5b4a8a6, `config/packlist_rel.txt`, `config/chunklist.txt`, and the other resources);
  - `audio.rpf/audio-toc-original.jsonl` and `audio-toc-rebuilt-mod.jsonl` — TOC listings (hash, offset,
    size, type) of the original and our rebuilt `audio.rpf`;
  - `data.rpf/data/audio/radiostationmetadata.zmt` (+ `.xml` original, `.patched.zmt.xml` after our patch);
  - `data.rpf/data/lang/american_final.rpf/global.zldbmt` (+ converted `.json`);
  - `data.rpf/data/ttdb/ui/radio_flash_fm.png` — one stock radio icon extracted from `ttdb_ui.ttpf` for
    reference (the store itself is 845 MB, not included);
  - `stock-samples/` — four stock AWC banks for header/layout comparison (one radio song `good_4_u.awc`,
    two idents, one DJ banter);
  - `bank_sizes.patched.bin` — our patched BankSizes resource (5957 records).
- `tools/` — `native_author.py`, `make_awc.py`, `native_radio.py`, `test_native_author.py`, `mkrpf.rs` +
  `mkrpf.Cargo.toml` (our RPF9 rebuild helper on vicerpf-core), `vicerpf-core-toc-sort.patch` (our fix to the
  vicerpf writer that inserts added entries in sorted TOC position).
- `logs/` — `runs_summary.md` and the four mod-loader logs from the in-game runs.

## Environment facts (for context)

- Game folder: `C:\unreal_project\jeff_alpha_project` (read-only). VODKA: `C:\unreal_project\VODKA`
  (layer `vodka.exe` v0.7.7). Mods: `VODKA\mods` (`vicerpf_mods.dll` v0.1.1, rebuilt files under
  `VODKA\mods\rpf\`). Custom Radio (`bbc-mods`) is disabled during these tests (`custom_radio.on = 0`).
- `vicerpf` 0.4.0 **release** lacks `.patch.json` support and appends added TOC entries out of order; we built
  the CLI from the upstream master source with our TOC patch (`work/vicerpf-src/target/release/vicerpf.exe`
  locally). Your result should be files/objects, not commands depending on a specific binary.
- Game files must not be committed to the repo; this `round3/` folder is temporary and will be removed from
  git after your result is integrated (as was done for rounds 1 and 2).
