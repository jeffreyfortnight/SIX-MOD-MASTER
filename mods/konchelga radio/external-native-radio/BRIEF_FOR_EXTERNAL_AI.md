# Task for external AI — native RPF9 radio station for Konchelga Radio

> **Round 3 (18.12.2026):** the current task, status and assets are in [`round3/BRIEF_FOR_EXTERNAL_AI.md`](round3/BRIEF_FOR_EXTERNAL_AI.md) and [`round3/STATUS_AND_FINDINGS.md`](round3/STATUS_AND_FINDINGS.md). This file is kept for history (round 1/2 context).


**Status: round 2, 18.12.2026.** The first result is integrated in `../native/`; it identified the remaining blocker as the native audio-config station/category/track/sound graph and new-pack mounting. Temporary `game-assets/` was removed from git; a new temporary `game-assets-round2/` folder now contains the audio-config region/blob plus RadioSim's exported graph. Follow the new message in the conversation for the exact round-2 task; this brief is kept for context.

You are receiving this repository as the full context. Please work from the repo only; you probably do not have the game installed locally. We have added a **temporary** `game-assets/` folder next to this brief with the raw and converted native radio files you need (station metadata, schedule, language table, one small AWC pack, and the vicerpf name index). It will be removed after your result is integrated. Mark every conclusion as **verified by files/docs** or **hypothesis needing local test**. We will integrate and test your result locally.

## Goal

Create a **brand-new radio station** called **KONCHELGA FM** that is played **natively by the game audio engine**, with the same world positioning, distance falloff, and spatial behaviour as stock GTA VI radio stations.

**Non-goals / hard constraints:**

- Do **not** replace, retune, rename, or modify any existing station or its tracks. That was tried as a test and rolled back completely.
- Do **not** propose panning, low-pass filtering, reverb, or any other DSP on top of an external WASAPI player. That is explicitly rejected by the owner as a fake. The game itself must own the sound source.
- Do **not** commit game files (`.rpf`, `.awc`, extracted audio, textures, executables) to the repository. `.gitignore` blocks them.
- Work inside this repo and return a patch / new files plus clear instructions. Keep the repo structure.

## Confirmed context

Repository: `https://github.com/jeffreyfortnight/SIX-MOD-MASTER` (branch `main`).
Start with `AI_CONTEXT.md`, `PROJECT_STATE.md`, `CHANGELOG.md`, `docs/RADIO_RESEARCH.md`, `docs/TOOLS.md`.

Game: GTA VI, Xbox Series build **1.0.2.1**, RPF9. Local game path on the owner's machine: `C:\unreal_project\jeff_alpha_project` (READ ONLY). Runtime: VODKA v0.7.7 at `C:\unreal_project\VODKA`.

Tools available locally: `vicerpf v0.4.0` (RPF9 read/write, `convert`, `mod check`, `mod pack`, `mod install`, `mod uninstall`), `vicerpf_mods.dll v0.1.1` already installed in `VODKA\mods`. ffmpeg/ffprobe available. Rust/Python available.

### Why the current runtime is not the final solution

`mods/konchelga radio/runtime/` and `bbc-mods Custom Radio` work for authoring and UI, but `custom_radio.dll` decodes audio and outputs it through its own **WASAPI** player. The game does not know about that source, so it cannot position it in the world. This was verified in-game: distance fading worked after our patch, but the owner heard it as "music in my head / Windows background music", not as a world emitter. We need the game's own audio path.

### What we already decoded (verified by converting game files with vicerpf)

1. Station metadata: `data.rpf/data/audio/radiostationmetadata.zmt` → PSIN XML.
   - Root array has **24 items**.
   - Each item has fields:
     - `_0x20B11317` (u32) = `joaat("radio_<station_key>")`. Example: Flash FM = `0x89290E4E`, Worldwide FM = `0xACBC6409`.
     - `_0x93A9CD4C` (u32) equals the same hash in 23/24 records; exception: The Vault = `0x914C61B6` / `0x6C6E7C4A`.
     - `_0xC458D70E` (u64 hex) is not resolved by `vicerpf whatis` or the name list. Likely an icon/asset identifier, not decoded yet.
     - `_0x706A1287` (u32) = `0`.
   - vicerpf XML comments say values can be edited and array items added by copying `<Item>` and incrementing `n`; references cannot change.

2. Station labels: `data.rpf/data/lang/american_final.rpf/global.zldbmt` → JSON via `vicerpf convert`.
   - Example entry: `"0x89290E4E": "Flash FM"` — the key is the same station joaat hash. So a label for a new station can be added to this text table (and probably other locale tables if needed).

3. Radio schedule: `levels.rpf/levels/americas/audio/radioschedule.rpf/radioschedule.zmt` → PSIN XML (14.5 MB).
   - 79–80 top-level items under `_0x09AE5DF2`.
   - Each item has `_0x6098A50E` (u32 id), then nested arrays with fields such as `_0x2989AC41` (time), `_0x3B53A876`, `_0xA734530E`, `_0x53A1DF3D`.
   - The `_0x6098A50E` IDs **do not match** station hashes from `radiostationmetadata.zmt` (only WWFM happens to match). They are also not resolved by `vicerpf whatis`.
   - This mapping is the **main blocker**: we cannot yet tell which schedule item belongs to which station, nor how track ids relate to AWC stream names.

4. Station audio packages: `audio.rpf/sfx/core.radiostation.<name>.rpf` contain `.awc` files: songs, idents, DJ banter, ads. `vicerpf convert` extracts each AWC sound/music stream as `<name>.awc.opus` (48 kHz stereo Ogg Opus for music streams).

5. Temporary test (already rolled back): we replaced 20 Flash FM song streams with our demo tracks using vicerpf `mod install`; `mod check` passed and the rebuilt archive contained our audio. We then uninstalled it; original `good_4_u.awc` is back to 169.597 s. Do not repeat this approach.

## Assets provided in this folder

`assets/` contains only our own material (safe to commit):

- `neon-drift-demo.opus` — Ogg Opus, 48 kHz, stereo, 20 ms frames, ~20 s.
- `midnight-coast-demo.opus` — same format, ~25 s.
- `konchelga-fm-icon.png` — station icon.

Source OGG versions are also in `mods/konchelga radio/packs/konchelga-fm/audio/` and are already tracked in git.

Proposed station key: `radio_konchelga_fm`.
`joaat("radio_konchelga_fm") = 0xEC536D31` (computed with `vicerpf hash joaat`).
Display name: `KONCHELGA FM`. Verify whether the label hash should be this same value or a separate joaat of the display string.

Audio replacement requirement documented by vicerpf: Ogg Opus, 48 kHz, stereo as source, **20 ms frames**, pre-skip 312. Example command used successfully:

```bash
ffmpeg -i in.ogg -ar 48000 -ac 2 -c:a libopus -b:a 128k -frame_duration 20 -application audio out.opus
```

## What we need from you

Please return a concrete, reviewable proposal with files. At minimum:

1. **Decode the schedule linkage.** Determine how `radioschedule.zmt` items map to station metadata entries and how `_0x3B53A876` / `_0xA734530E` / `_0x53A1DF3D` relate to AWC stream ids or track hashes. Use public sources, repo docs, pattern analysis, and careful inference. Clearly mark what is proven vs assumed.

2. **Define the minimal data set for a new station.** List every file that must be added/replaced in the RPF9 mod:
   - new `radiostationmetadata.zmt` item values for `KONCHELGA FM`,
   - label entries (and which locale files),
   - new AWC package layout and how to create a *new* package (not replace an existing one),
   - icon placement / `_0xC458D70E` value if you can determine it,
   - schedule item for our two tracks (including idents/jingles if the game requires them).

3. **Produce a candidate mod folder layout** under `mods/konchelga radio/native/` (or clearly describe it if you cannot create binary AWC files): manifest, converted forms, XML/JSON edits, and a `README.md` with build/verify commands.

4. **Give us an exact local test plan** for the owner's machine: vicerpf commands, expected log lines, and how to uninstall/rollback.

5. If a pure data-only mod is impossible, say so explicitly and propose the smallest alternative that still uses the **game's audio engine** (not a separate WASAPI output), with the RE targets and risks.

## Rules for your reply

- Separate **verified**, **read in docs/code**, and **hypothesis**. We will not ship guesses as facts.
- Do not invent hashes, offsets, or file formats. If unknown, say what evidence would resolve it.
- Do not include copyrighted game data in files you add to the repo.
- Keep changes minimal and focused on the new station. Do not touch existing stations/tracks.
- Write the final answer in English; code/docs comments may be English.

When you send the result back, we will integrate it, build/install the mod locally, and verify in-game that KONCHELGA FM appears as a new station and its audio behaves like native world radio.
