# KONCHELGA FM — native radio research result

Target: GTA VI Xbox Series build **1.0.2.1**, RPF9. This document distinguishes
file evidence, source/documentation evidence, and hypotheses. No game was run and
no RPF was rebuilt while producing this result.

## Decision

**A complete, data-only KONCHELGA FM package cannot be produced responsibly from
the supplied files with vicerpf 0.4.0.** This is a tooling/evidence limitation,
not a claim that RAGE can never load an additional station.

The original schedule investigation exposed only part of the problem. The
station/category/track/sound graph that the radio simulator reads is in the
**audio-config resources near the start of `audio.rpf`**. vicerpf 0.4.0 documents
AWC stream writing and PSIN array editing, but no writer for those native
audio-config objects. A new nested radio archive also needs a proven mount/load
reference. Writing a wheel row and a label without those objects would be an
incomplete and potentially unsafe mod, so this folder intentionally contains no
installable `vicerpf-mod.json`.

## 1. Schedule and track linkage

### Verified from the supplied converted XML

- `/ _0x00D90B2E / _0x09AE5DF2` declares **80** items (the slash spacing here is
  only prose; the actual XPath is in the analyzer).
- `_0x6098A50E` is the top-level ID of each item.
- `_0x6EC9EC5A` is an interleaved event array, not simply a track list.
- A `_0xB4EEC03E` record carries `_0x2989AC41`, `_0x3B53A876`, and
  `_0xA734530E`.
- A `_0x66052325` record carries `_0x2989AC41` and `_0x53A1DF3D`.
- In the first schedule, a start record at `0` is followed by a marker and the
  next start at `222360`; this start/marker/next-start pattern repeats. This is
  direct evidence that `_0xA734530E` belongs to the start/selection record and
  `_0x53A1DF3D` belongs to a different marker record. It is not sound evidence
  to treat all four fields as one flat track structure.
- The first item has `n="1001"` events, consistent with an open final event;
  the analyzer reports pairing anomalies instead of silently assuming every
  start has a stop.

### Read in code / documentation

`CherryXIV/GTA-VI-RadioSimulator` (`AudioConfig.cs`, `GameIndex.cs`) documents and
implements the native linkage:

1. a station object owns category lists;
2. a category owns track-item objects;
3. a track item refers to a sound record;
4. the sound record has `hash_b`, the full AWC stream-name hash, and a duration;
5. the AWC channel/stream ID is `hash_b & 0x1FFFFFFF`;
6. duplicate stream IDs in different banks are disambiguated with the sound
   record duration and compatible AWC header.

The same project resolves station display labels, transition tables, DJ rules,
and the `radio_<station>` 256×256 logo textures. `gta6-explorer` likewise checks
that a recording's full `hash_b` equals `joaat(native_name)` while warning that
research station membership alone is not native authority.

### Strongly evidenced hypothesis requiring the local analyzer run

- `_0xA734530E` is likely the **full sound hash_b**; the corresponding AWC
  channel key is `_0xA734530E & 0x1FFFFFFF`. The supplied
  `mutual_death_warrant.awc` gives a direct test: hash its basename, mask it,
  and search both forms in the schedule. `tools/native_radio.py analyze` does
  exactly this and records every occurrence.
- `_0x3B53A876` is likely a command/category/type identifier shared by start
  records, not a song ID. Its repeated value and the separate item struct type
  support this, but the name must be recovered before assigning semantics.
- `_0x53A1DF3D` is a marker/stop/type identifier, not an AWC stream name.
- `_0x6098A50E` may identify a station, pack, list, or generated timeline
  owner. The analyzer tests station keys, pack names, schedule-name variants,
  full joaat values, and low-29-bit forms against the supplied name index.
  **Until that report yields consistent independent correlations, the mapping
  remains unresolved.** A single WWFM collision is not a mapping.

Most importantly, even a perfect `radioschedule.zmt` mapping would not remove
the need to create native station/category/track/sound objects in audio-config.
Do not append a speculative 81st item to this 14.5 MB file.

## 2. Metadata and icon: resolved with a concrete cross-check

### Verified from supplied metadata plus open-source code

The metadata record layout matches the runtime UI record used by bbc-mods:

| Metadata field | Runtime UI field | Meaning |
|---|---|---|
| `_0x20B11317` | u32 at `+0x00` | station key/hash |
| `_0x93A9CD4C` | u32 at `+0x04` | text label hash |
| `_0xC458D70E` | u64 at `+0x08` | icon texture name hash |
| `_0x706A1287` | u32 at `+0x10` | UI flags |

The Vault provides an independent endianness proof:

- supplied metadata `_0xC458D70E`: `35730312e9c48d71`;
- RadioSim's documented Vault texture hash: `0x718DC4E912037335`;
- `struct.pack("<Q", 0x718DC4E912037335).hex()` is
  `35730312e9c48d71`.

Therefore `_0xC458D70E` is strongly evidenced as the icon name64 and the PSIN
XML displays this u64 in little-endian byte order. This is no longer merely an
"unresolved 8-byte hash" hypothesis. The analyzer repeats the assertion against
the supplied file.

For KONCHELGA FM:

- station and American label key: `joaat("radio_konchelga_fm")` =
  `0xEC536D31` (given in the brief and checked by the tool's self-test);
- icon texture name: `radio_konchelga_fm`;
- icon hash: low 64 bits of MurmurHash3 x64_128, seed 0, of that lowercase name;
- metadata XML value: the little-endian bytes of that u64.

Run `python tools/native_radio.py hashes` to obtain the two computed icon forms.
They are deliberately not copied into this document as unexecuted constants.

## 3. Minimal native data set

| Component | Candidate path / value | Status |
|---|---|---|
| Wheel item | Append one `_0x12ABB913` item to `data.rpf/data/audio/radiostationmetadata.zmt` | Template ready; additive only |
| English label | Add only `0xEC536D31: KONCHELGA FM` in `data.rpf/data/lang/american_final.rpf/global.zldbmt.json` | Template ready; converted-table merge |
| Other locales | Add the same key to each shipped locale table used by the owner | Enumerate exact archives locally; English fallback unverified |
| Icon | Add 256×256 `radio_konchelga_fm.png` below `data/ttdb/ui/ttdb_ui.ttpf/` | Name/hash evidenced; local add/read test needed |
| Audio package | `audio.rpf/sfx/core.radiostation.konchelga_fm.rpf` containing only our two AWC music streams | Layout candidate; creating/mounting a new nested RPF not in-game verified |
| Sound records | One per demo track, with full `hash_b`, low-29-bit AWC ID, duration, bank/package linkage | **Missing blocker** |
| Station object | New `radio_konchelga_fm` native station object | **Missing blocker** |
| Music category | New category referencing exactly two new track items | **Missing blocker** |
| Transition/rule table | Minimal music-only behaviour, or a safely cloned independent table | **Missing blocker** |
| Package mount | Reference that makes the game load the new RPF | **Missing blocker** |
| Generated schedule | No edit currently justified | Analyze first; not the authoritative graph |

A music-only category should not need idents, DJ speech, advertisements, or
silent placeholder assets **if** its independent rules permit a music-only loop.
That is a hypothesis until a native station with that minimal graph is inspected
and tested. Do not reference another station's idents to fill the gap: that
would couple KONCHELGA FM to stock content and violate the isolation goal.

The two source streams must be Ogg Opus, 48 kHz stereo, 20 ms frames, pre-skip
312. `verify-opus` parses actual Ogg pages and Opus TOC bytes; it does not infer
validity from a filename or ffprobe summary.

## 4. Smallest alternative that still uses the game's audio engine

If audio-config writing remains unavailable, use a small runtime plugin that
adds **one independent native station and native game-owned sounds**. Do not use
the bbc-mods WASAPI output and do not borrow a stock station's currently playing
recording.

Reuse only the openly documented native-registration research from bbc-mods as
a build-specific starting point, then reverse and implement the missing native
sound path:

1. construct one `audRadioStation` with its own metadata, label, icon, and key;
2. discover how a stock station reaches its own category/track/sound objects,
   without writing into that stock object;
3. instantiate independent native sound/track objects for our AWC streams;
4. let the game's regular radio voice, vehicle/world emitter, mixer, pause,
   occlusion, and distance systems own playback;
5. hook update/timing only for the custom station pointer and call original
   functions for every stock pointer;
6. disable the plugin completely if build-signature checks fail.

Required RE targets are the station-to-category pointer path, native sound
construction/stream-open calls, track timing source, and emitter attachment.
No new offsets are asserted here. Existing runtime offsets from another mod are
source evidence, not independently verified facts, and must be signature-checked
on 1.0.2.1.

The public kunaiss custom-radio documentation is useful evidence that native
world routing exists, but its documented moment of the original song and Back
Country interference indicate reuse of stock recordings. That approach is not
accepted for this task. PCM panning/filtering or a Windows/WASAPI endpoint is
also not an alternative.

## 5. Evidence still needed locally

1. Run the analyzer and retain its JSON report (hashes/names only).
2. Export the native audio-config object/report with RadioSim
   (`--rescan --export schedule.json`) or gta6-explorer config links. These are
   read-only aids, not proof that vicerpf can write the objects.
3. Identify the actual RPF entries/resources holding the new objects and test an
   additive writer in scratch copies only.
4. Prove a new nested pack is mounted without adding it to an existing
   station's package.
5. Build and read back the station, then perform the test plan. Only after all
   gates pass should the example manifest be renamed and used for installation.

## Integration notes (owner's machine, 18.12.2026)

- **Tool bug fixed during integration.** The submitted `name64()` mixed `h1`/`h2` in the wrong order:
  it XOR-ed the rotated product and multiplied the accumulator afterwards, while vicerpf's Rust code
  multiplies the product by the second constant first and then XORs. The submitted `self-test` failed
  two published vectors. After the fix, `self-test` passes all joaat/name64 vectors and agrees with
  `vicerpf hash name64` for `radio_konchelga_fm`.
- Corrected icon values for `radio_konchelga_fm`: `name64 = 0x0F1BD6BE66F3A428`,
  PSIN XML little-endian bytes `28a4f366bed61b0f`. The submitted tool's previous
  `0x8E497DB8B507B88C` was wrong.
- The Vault cross-check proves only that `_0xC458D70E` is a little-endian u64 texture hash. RadioSim
  explicitly lists `radio_the_vault` as a **known hash with unknown texture name**, so the proof does
  not by itself establish that `name64("radio_<key>")` is always the icon name. For our station we can
  still choose that texture name and compute its hash; local add/read test remains required.
- `native_radio.py analyze` was run on the temporary game assets. Result in
  `evidence/schedule-evidence.json`: 80 schedules, 405 track hashes, icon little-endian cross-check
  `true`, **5/80** schedule IDs matched a candidate name (including `radio_wwfm` and several
  `hidden_radio_*`), and both sample AWC basenames had **zero** schedule occurrences. The schedule→station
  mapping and the audio-config graph therefore remain unresolved; no schedule item was appended.
- Verified with `verify-opus`: both supplied demo files are stereo, 48 kHz, pre-skip 312, 20 ms packets.
