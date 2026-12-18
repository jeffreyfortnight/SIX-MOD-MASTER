# KONCHELGA FM — status, decoded formats and open questions (round 3)

Everything below is either **verified in game** (mod loader log / `vicerpf mod reads` after a launch by the
owner), **verified offline** (file parsing / byte-level read-back), or marked **hypothesis**.

## 1. In-game evidence (runs A–D)

Game: GTA VI Xbox Series 1.0.2.1 via VODKA v0.7.7; loader `vicerpf_mods.dll` v0.1.1 in `VODKA\mods`.
Custom Radio (`bbc-mods custom_radio.dll`) was disabled for these tests, so the radio wheel contains only
stock stations plus anything our native mod adds. Logs are in `logs/`.

- **Run A** (rebuilt `music_common` + `sounds_common` + new nested pack, no packlist line): loader loaded
  rebuilt `audio.rpf`; game read both changed config entries; new pack not opened (max read offset
  `0x6a54d8000` < pack offset `0x6a5566000`). → config resources are read; pack not found.
- **Run B** (+ line `Core.RadioStation.konchelga_fm` in `config/packlist_rel.txt`): the game read the changed
  packlist entry, still did not open the pack. At boot it reads the header of **all 103 stock packs** (4–7
  reads each).
- **Run C** (+ sorted TOC of rebuilt `audio.rpf`): **new pack opened** — 4 reads at `0x6a5566000 +0x1000`,
  same pattern as stock packs. No station in wheel yet.
- **Run D** (full mod v0.3.0: + 2 BankSizes records, + 25th `radiostationmetadata.zmt` item, + label, + icon;
  rebuilt `audio.rpf`, `data.rpf`, `data/ttdb/ui/ttdb_ui.ttpf`):
  - loader: `3 rebuilt files` (`audio.rpf`, `data\ttdb\ui\ttdb_ui.ttpf`, `data.rpf`), all opens redirected;
  - `audio.rpf`: 561 reads, 13 entries, **4 changed entries read**: `music_common`, `sounds_common`,
    `config/packlist_rel.txt`, BankSizes `85428c98e5b4a8a6`;
  - new pack header read (4 reads at `0x6a556f000 +0x1000`); no bank inside the pack was read;
  - `data.rpf`: 612 reads, 496 entries, **0 changed entries read** — `radiostationmetadata.zmt` (rebuilt
    offset `0x1cb70000`) and `data/lang/american_final.rpf` (offset `0x1c0e8000`) were **not read** in this
    session (max data.rpf read offset `0x1c0e6000`);
  - `data/ttdb/ui/ttdb_ui.ttpf`: 2 reads only (`0x0+0x1000`, `0x1000+0x17000` = store header), 0 textures read;
  - **owner's observation: no new station in the radio wheel.**

## 2. Decoded formats (verified by files / byte-level read-back)

### 2.1 Streamed music AWC bank (`tools/make_awc.py`)
Stock radio songs (`good_4_u.awc`, `angel_of_the_morning.awc`, …) all have: flags `0xFF250001`, 2 streams,
first-tag table `(0, 3)`, extra `u32[3]`, stream words `0x60000000` (stream 0, 3 tags) and channel id (stream 1,
0 tags when no 0xBD markers). Tags of stream 0: `0x48` (music header), `0x55` (data), `0xA3` (block table);
layout: `0xA3` right after the 0x40-byte header, `0x48` after it, `0x55` at the next 16-byte boundary.
`0x48` = `(blocks, block=0x80000, channels=1)` + 16-byte channel record `(cid, units, unk_u16, rate=48000,
codec=11, ch=2, 0xFFFF)`; `units = (last_ogg_granule - 312) * 2` (trims encoder padding of the last frame);
`cid = joaat(stream_name) & 0x1FFFFFFF`. `0x55` = 0x80000-byte blocks: per channel `{ -1, pages, 0, units
(sum of packets, last packet excluded in the channel's last block), 0, 0 }`, per page first-unit offsets,
pad to 0x800, then 2 KiB pages (`u16 len + Opus packet`). `0xA3` = first unit of each block. Round-trip
through `vicerpf convert` gives Ogg Opus whose decoded PCM equals the encoder output.

Our banks:
| bank | stream name | stream id | wave hash (full joaat) | container hash `joaat("core.radiostation.konchelga_fm/<bank>")` | duration | bytes | sha256 |
|---|---|---|---|---|---|---|---|
| `budu_tvoim_pesikom.awc` | `konchelga_fm_budu_tvoim_pesikom` | `0x1da1805c` | `0x1da1805c` | `0xcd340973` | 196 341 ms | 4 325 504 | `df7a248c…58b7` |
| `rayskiye_tsvety.awc` | `konchelga_fm_rayskiye_tsvety` | `0x177c8c51` | `0x977c8c51` | `0x7ca79c8f` | 138 513 ms | 2 879 616 | `3ff9510d…c0d2` |

Unknown fields set to 0: extra `u32[0]` (`0`; stock values are ~0x043xxxxx–0x045xxxxx, unknown) and channel
record `+8 u16` (`0`; stock values −200..450, unknown). **Hypothesis:** both are non-critical (not read by
vicerpf or RadioSim); unverified in game.

### 2.2 Audio-config graph (schemas 86 / 166, `tools/native_author.py`)
Base resources from `audio.rpf/core.metadata.rpf` (read-only):
`721304c4e3b39fd6` = `music_common` schema 86 (sha256 `2400fd0e…ae08`, 86 715 objects);
`eea904bacae41bbe` = `sounds_common` schema 166 (sha256 `6ee6638a…6a7d`, 241 999 objects).
Append writer adds objects at the end, preserves every original object byte-for-byte, updates data length and
object index; independent read-back walks station → tracklist → tracks → StreamingSound → SimpleSound leaf
and checks full `hash_b` / low-29-bit AWC ID / duration / container hash.

Our objects (music +7): class-16 station `radio_konchelga_fm` (`joaat("radio_konchelga_fm") = 0xEC536D31`),
class-17 music tracklist, 2 class-15 track items, 2 class-12 song-metadata (title keys `BUDU TVOIM PESIKOM`,
`RAYSKIYE TSVETY`, artist `POSHLAYA MOLLY`), class-7 artist record. Category anchor: existing class-28
`joaat("radio_track_category_music") = 0x2be42a81`. No transition/DJ/ident rules.
Sounds +4: 2 class-8 StreamingSound (duration ms) + 2 class-12 SimpleSound (`hash_a` = container hash,
`hash_b` = full wave hash).
Outputs: `music_common` sha256 `3b4cc801…3826` (11 031 455 B), `sounds_common` sha256 `85f36cfb…ceac`
(15 574 545 B).

### 2.3 New nested pack and mounting
`sfx/core.radiostation.konchelga_fm.rpf` — 7 213 184 bytes, sha256 `fd043a7a…5c38`. Built from the column
layout of a stock radio pack (template entries deleted; only our 2 AWC added). Entries:
`name64("budu_tvoim_pesikom.awc") = 6effc19377dcb13d` (joaat `ec406d91`) and
`name64("rayskiye_tsvety.awc") = d72bb06613dfc763` (joaat `e9df0ab4`); inner TOC sorted by joaat.
Outer `audio.rpf` entry hash `name64("sfx/core.radiostation.konchelga_fm") = 0x854b3f0cd21c8679`, type rpf,
offset in rebuilt archive `0x6a556f000` (index 42 of 104, name64-sorted).

**TOC sort rule (verified):** original `audio.rpf` TOC is strictly sorted by name64 (103 entries, 0
inversions); inner packs and `core.metadata.rpf` are strictly sorted by joaat (column `b7076b6245d35fb5`).
A `vicerpf`-written archive with an added entry appended at the end is not findable by the game (run B) —
inserting it in sorted position fixes it (run C). Our patch: `tools/vicerpf-core-toc-sort.patch`.

**Packlist (verified):** `audio.rpf/core.metadata.rpf/config/packlist_rel.txt` (plain text, CRLF, 102 lines,
3169 bytes). We inserted `Core.RadioStation.konchelga_fm` after `Core.RadioStation.kaleidoscope_fm`
(3201 bytes, sha256 `7b6fd791…98ae`). With the sorted TOC the game then opens our pack header.

### 2.4 BankSizes resource (`audio.rpf/core.metadata.rpf/85428c98e5b4a8a6`, schema 26)
File: `schema=26`, `data_len=325444`, data starts at +8 with `0x045A88EA`; two 8-byte tables, object index
(4543 objects), tail (37724 bytes: sections of offsets/pairs; no reference to the objects we shifted).
Object `0xdb84788c` at data offset `0x2a878`, size 142 932: 12-byte header (`0x02fb3c1b`, `0xAAAAAAAA`,
count `5955`) + 5955 records of 24 bytes:
`(container_hash, size, loaded, header_aligned, group_hash, flag)`.
Stock radio banks (flash_fm, emotion, …): `group_hash = 0x2df83b87 = joaat("radio.stream")`, `flag = 2`,
`header_aligned = 0x800` (header end 0x80–0x240 rounded to 2 KiB), `loaded = size` for all flash_fm records.
(For comparison `0x8856f65a = joaat("props")`, `0xe7a8cdf1 = joaat("script")`.) Records are not sorted by
container; field 5 takes 0/1/2/4.
Our patch (`game-assets/bank_sizes.patched.bin`, sha256 `a1dd1fae…472c`): appended 2 records at the end of
the array (data offset `0x4d6cc`, which is also the end of object `0xdb84788c`):
`(0xcd340973, 0x420080, 0x420080, 0x800, 0x2df83b87, 2)` and `(0x7ca79c8f, 0x2bf080, 0x2bf080, 0x800,
0x2df83b87, 2)`; count 5955→5957; `data_len` 325444→325492; the two objects after the array
(`0xa45a8aba` at 0x4d6cc, `0x4001f310` at 0x4deb8) shifted +48 bytes with their index offsets updated; all
old records, tables and tail unchanged. Verified by re-parsing with `native_author.Meta`; **in-game the game
read this entry (run D) but we cannot tell whether it accepted the records** (no station selected).

### 2.5 Wheel metadata, label, icon
- `data.rpf/data/audio/radiostationmetadata.zmt`: PSIN, root `_0x3370F46B`, array `_0x161DDBB0` of 24 items
  `_0x12ABB913` with `_0x20B11317` (station hash), `_0x93A9CD4C` (label hash), `_0xC458D70E` (u64 hex, LE
  bytes of `name64("radio_<key>")` — proven on Flash FM: `name64("radio_flash_fm") = 0x3deba55f48dff63c`
  → `3cf6df485fa5eb3d`), `_0x706A1287` (0). Our patch (`mod/data.rpf/data/audio/radiostationmetadata.zmt.patch.json`)
  adds a 25th item: `0xEC536D31`, `0xEC536D31`, `28a4f366bed61b0f`, `0` (verified in rebuilt resource, 2416 B).
- `data.rpf/data/lang/american_final.rpf/global.zldbmt` (entry `0691181643bace08`, 3 866 624 B, 36 888
  labels): added `"0xEC536D31": "KONCHELGA FM"` (36 889 labels). Note `joaat("radio_konchelga_fm") = 0xEC536D31`.
- Icon: `data/ttdb/ui/ttdb_ui.ttpf` is a **loose texture store file** in the game folder (845 MB), not an
  entry of `data.rpf`. Stock radio icons are 256×256 RGBA textures named `radio_<key>`
  (`radio_flash_fm` example in `game-assets/data.rpf/data/ttdb/ui/`). We added `radio_konchelga_fm.png`
  (256×256 RGBA, 14 421 B), recognised by vicerpf as texture hash `0f1bd6be66f3a428`.

## 3. Open questions for you

1. **Wheel enumeration / station registration.** Run D: game did not read `radiostationmetadata.zmt`,
   `american_final.rpf` or the icon store textures. How does the native wheel list/tune stations? What
   resource(s) must name our station (e.g. `radioschedule.zmt` in
   `levels.rpf/levels/americas/audio/radioschedule.rpf`, a station list in `audioconfig_common` /
   `categories_common` / `music_common`, a `data.rpf` table, …)? What exact edit adds KONCHELGA FM without
   touching stock stations?
2. **Is our schema-86/166 graph sufficient** for native playback (minimal station with one music tracklist,
   no transition/DJ rules, no schedule entry)? If not, which objects/fields/rules must be added or changed?
3. **BankSizes / packlist / pack entry**: is our record layout, group hash, flag, header value and pack name
   correct for the engine to load `budu_tvoim_pesikom.awc` and `rayskiye_tsvety.awc` from our pack?
4. **UI**: if the wheel needs a different label key/table, icon name/store/format, or flags, say which.

## 4. Local toolchain (how our current mod was produced)

- `tools/make_awc.py` — Ogg Opus → streamed music AWC bank (stdlib; `--stream` gives the stream name).
- `tools/native_author.py build|readback|hash` — appends the graph to `music_common`/`sounds_common` from
  `konchelga.json`-like manifest; read-back verifies every reference and preservation.
- `tools/mkrpf.rs` (+ `mkrpf.Cargo.toml`) — small Rust helper on `vicerpf-core` (patched): modes
  `new` (delete all entries of a template pack, add files), `mod` (replace/add entries keeping the rest),
  `cat` (read an entry of an archive, e.g. a nested archive). It was used to build the new pack archive and
  rebuilt `audio.rpf` / `core.metadata.rpf` with sorted TOC.
- `tools/vicerpf-core-toc-sort.patch` — patch for `core/src/write.rs` (`plan_edits`): added entries are
  inserted at their sorted TOC position (key: joaat column if the archive has one, else name64; only when
  the archive has no array columns).
- `tools/native_radio.py`, `tools/test_native_author.py` — round-1 analysis tool and generated-fixture tests.
- Mod assembly: a mod folder laid out like the package (`audio.rpf/...`, `data.rpf/...`,
  `data/ttdb/ui/ttdb_ui.ttpf/...`) + `vicerpf-mod.json`; `vicerpf mod check` validates; `vicerpf mod install
  --layer vodka --mods C:\unreal_project\VODKA\mods` rebuilds `audio.rpf`, `data.rpf`, `ttdb_ui.ttpf` into
  `VODKA\mods\rpf\`. Rebuilt sizes in run D: `audio.rpf` 28 550 955 136 B, `data.rpf` 481 756 656 B,
  `ttdb_ui.ttpf` 845 135 872 B.

## 5. What is verified vs not

| Item | Status |
|---|---|
| AWC banks decode to the original Opus PCM (round-trip) | verified offline |
| Graph build + read-back, original objects preserved byte-for-byte | verified offline |
| Loader loads rebuilt `audio.rpf` / `data.rpf` / `ttdb_ui.ttpf` | verified in game (runs A–D) |
| Game reads rebuilt `music_common`, `sounds_common`, `packlist_rel.txt`, BankSizes | verified in game (runs A–D) |
| Game opens the new nested pack header when TOC is sorted + packlist line present | verified in game (runs C, D) |
| New station appears in radio wheel / plays natively | **not achieved** (run D: not in wheel) |
| BankSizes records accepted / banks loaded from our pack | unknown (no station selected; no bank read logged) |
| Wheel metadata / label / icon effective | unknown (none of them was read in run D) |
