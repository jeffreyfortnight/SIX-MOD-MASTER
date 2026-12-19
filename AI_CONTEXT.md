# AI Context — SIX MOD MASTER

Brief for an external AI (reviewer, researcher or contributor) who gets this repository without the
owner's machine. Read this file first, then [`PROJECT_STATE.md`](PROJECT_STATE.md).

## What this repository is

One public monorepo with **all** GTA VI mods, tools and mod assets of the owner:

- Repo: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (branch `main`)
- Owner: Laskar (GitHub `jeffreyfortnight`, contact `itcypup@outlook.com`)
- Local working copy: `C:\unreal_project\SIX MOD MASTER` (Windows 11 x64, RTX 5070)

Everything we build lives here. External AI output (research, review, patches, new files) is expected
to come back into this repo — as a PR, a patch, or files dropped into the right folder.

## The owner's machine: game and launcher (full local access)

The owner has **full local access to the game files**; you do not need to ask for them, and you must
never ask for game files to be uploaded to the repo.

| What | Path | Notes |
|---|---|---|
| Game install (READ-ONLY) | `C:\unreal_project\jeff_alpha_project` | GTA VI Xbox Series build **1.0.2.1** (Scarlett), RAGE 9, RPF9 archives |
| Launcher | `C:\unreal_project\VODKA\vodka-launcher.exe` | VODKA v0.7.7 (portable; `vodka-portable.txt`), layer executable `vodka.exe` |
| Layer mods folder | `C:\unreal_project\VODKA\mods` | native mods (`.dll` / `.asi`) beside `vodka.exe` |
| VISE plugins | `C:\unreal_project\VODKA\plugins` | `.asi` plugins loaded by VISE v0.8.0 |
| VODKA data | `%LOCALAPPDATA%\app.skuza.vodka` | launcher/runtime data |
| Launcher log | `C:\unreal_project\VODKA\logs\launcher.log` | |
| Scratch (gitignored) | `C:\unreal_project\SIX MOD MASTER\work` | extracted game files, indexes, dumps |

Facts about the game folder (verified by listing on 2026-12-17):

- Executable `game_scarlett_master.exe` (120 MB), `MicrosoftGame.Config`, GDK/Xbox DLLs (`Bink2Scarlett.dll`, `XCurl.dll`, `amd_fidelityfx_*`, `libHttpClient.GDK.dll`, …).
- RPF9 archives: `audio.rpf` 27 GB, `levels.rpf` 71 GB, `movies.rpf` 8.3 GB, `navmeshes.rpf` 6.3 GB, `packs.rpf` 4.5 GB, `anim.rpf` 4.2 GB, `data.rpf` 460 MB, `shaders.rpf` 393 MB, `textures.rpf` 184 MB, `common.rpf` 6.4 MB, `script.rpf` 4.2 MB, `appdata0.rpf` 9 KB.
- Loose folders: `pack/` (30 GB, e.g. `core_restofworld`, `story000`, `core_bvh4`), `data/` (57 GB, `ttdb` texture stores).
- **Launchers change.** Other layers exist (larp, VIctory forks, darner, ProjectReCity) and VODKA itself updates. Treat all paths above as configuration, not constants — see `docs/GAME_ENVIRONMENT.md`.

## Rules (non-negotiable)

1. **Never write into the game folder.** Read from it, copy what you need into `work/`.
2. **Never commit game files** (`.rpf`, extracted models/textures/audio, executables, keys). `.gitignore` blocks the main patterns. Only our own code, docs and our own assets go to git.
3. **Work assets are committed temporarily.** Incoming materials (external AI archives, test files, drafts, intermediate assets) may be pushed while work is in progress; once integrated/processed they are removed and only what is needed for work (code, final mod assets, docs) stays in the repository.
4. **No invented facts.** Keep "verified by running" and "read in code / docs" clearly apart. If something is unknown, write "unknown" and what would verify it. This is the owner's #1 rule.
5. **One repo, clear structure.** New mod → `mods/<mod name>/` with `README.md`, code, `docs/`. New shared tool → `tools/`. Research → `docs/`.
6. **Update state.** Every session updates `PROJECT_STATE.md` (what is done / verified / next) and `CHANGELOG.md`.
7. **Third-party tools** are referenced, not vendored: download scripts put binaries into `tools/bin/` or `work/downloads/` (gitignored). Always pin a version and check SHA-256 from the official release page.
8. **Native path only.** The owner requires the game's own audio engine (world emitter, `audRadioStation`, AWC/audio-config). External players, WASAPI emulation and third-party radio runtimes were removed from the repository and VODKA on 18.12.2026 and must not be reintroduced.

## Repo map

```
README.md            RU overview + current state
AI_CONTEXT.md        this file (EN, for AI/reviewers)
PROJECT_STATE.md     current status, next steps, open questions
CHANGELOG.md         history
docs/TOOLS.md        verified catalogue of GTA VI tools (2026-12-17)
docs/GAME_ENVIRONMENT.md  game folder, VODKA, layers, mods folders
docs/MODDING_NOTES.md     RPF9, mod loaders, audio/AWC, textures, PSIN
docs/RADIO_RESEARCH.md    how radio works in GTA VI + native approach
docs/ROADMAP.md      future mods: clothing, cars, props, city with traffic & peds
tools/               fetch-tools.ps1, local tool wrappers
mods/konchelga_radio/     first mod (see its README.md)
```

## Current work: `mods/konchelga_radio`

Goal: add a **new** radio station (not replace existing ones) with sound through the game's own audio
engine — world emitter, `audRadioStation`, AWC/audio-config. No external player, no WASAPI.

What exists now (see `mods/konchelga_radio/README.md` for the honest status):

- `tools/` — `native_author.py` (audio-config graph writer schema 86/166; `patch-v0190`, `patch-v0220`),
  `make_awc.py` (Ogg Opus -> stock-shaped streamed music AWC), `author_track_meta.py` (class-19
  `RTT_/RTB_`), `build_v0240.py`, `prerun_verify.py` (mandatory pre-run gate), `decode_registry.py`,
  `test_native_author.py`, `patches/vicerpf-core-toc-sort.patch`.
- `vise/` — read-only VISE hooks: `konchelga_runtime_hooks.c` v0.3.1 (9 hooks: registration/wrapper/
  category/playlist + `stream_pick 0x245e150` + `stream_setup 0x11b0a90`), `konchelga_c208_hook.c`
  (class-208 constructors), `build-runtime-hooks.cmd`, SDK.
- `probe/` — read-only Rust probe (`konchelga_stream_diag.rs`, `STATION_LIST_ID = 0x00217FAE`).
- `evidence/` — run logs/analyses `run8`..`run14`, `run*-result.json`, `SESSION42_RESEARCH.md`
  (class-16 / category / playlist static RE), `SESSION50_STATIC_RE.md` (station-tick stream branches,
  class-208 gate), `playlist-population-re.json`, `track-meta-report.json`, etc.
- `assets/` — owner assets (`audio/*.awc`, `*.opus`, `*.mp3`; `icons/`).
- Installed in VODKA: mod **«Konchelga FM native demo» v0.24.0** (patched `vicerpf` CLI, rebuilt
  `audio.rpf`/`data.rpf`/`ttdb_ui.ttpf`), `vicerpf_mods.dll` v0.1.1, read-only probe
  `konchelga_probe.dll` (`29e4eae6…775e50f`), VISE v0.8.0 with `konchelga_runtime_hooks.asi` v0.3.1
  (`bed7f59b…bb9ab5`) and `konchelga_c208_hook.asi` v0.1.0.
- Status (run 14, 2026-12-19): station registers in the radio wheel (142 stations, `UI[24] match=true`,
  name POSHLAYA MOLLY, icon), category music and both tracks are enumerated, the scheduler creates a
  class-32 type-1 stream and ticks its clock. **Sound is not open yet**: the class-208 voice stream is
  never created, AWC data is never read. Session 50 static RE (no game runs): class-208 is produced
  only by tick branch 4 (`0x4eddac0`, type=3, pool case 3 -> ctor `0x11746d0`); for "program" stations
  like our Flash FM class-16 clone it needs two type-1 stream objects and `[first+0x3a4]==0`,
  `[second+0x3a3]==0`, i.e. an entry with `w44=0x0000` built from a non-music category (e.g.
  `0x68dcf72c`). Our `category_select` (`0x1cb250`) returned music `0x2be42a81` 460/460 times and
  `program_select` the default program `0x002000b2` 467/467 times. Why is not proven yet; next step:
  offline RE of `0x1cb910`/`0x1cb9c0`/class-30 `0x230acf1d`, and (only with the owner's agreement) one
  short run with cold hooks on `0x1cb250`/`0x1cb630`.

## Environment / tooling available on the owner's machine

- Python 3.13 (also 3.10/3.15 on PATH), Node 22, ffmpeg/ffprobe (`C:\ffmpeg\bin`), git, Rust/cargo, MSVC (VS 18).
- `vicerpf` CLI v0.4.0 can be fetched with `tools/fetch-tools.ps1` into `tools/bin/vicerpf/`; it reads keys
  from the game's own `game_scarlett_master.exe` (nothing game-specific is stored in the repo).
  Useful commands: `vicerpf info <archive>`, `ls -r -l`, `cat`, `extract`, `find`, `search`, `convert`, `mod …`.
- Patched `vicerpf` CLI (supports `.patch.json` and TOC sorting): `work/vicerpf-src/target/release/vicerpf.exe`.

## What we want from an external AI

- Deep research / review of the mod architecture and docs (see `PROJECT_STATE.md` → "Open questions").
- Concrete artefacts: docs, specs, code patches, test plans, checklists — placed into the repo structure above.
- If you need game data to answer something, write a precise **request list** (which archive/entry/path,
  what to extract, which vicerpf command) — the owner can run it locally and commit the result (if it is
  not copyrighted game data; hashes/names/metadata are fine).
