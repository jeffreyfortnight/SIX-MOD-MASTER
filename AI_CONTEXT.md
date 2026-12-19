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

- `tools/` — `native_author.py` (audio-config graph writer schema 86/166), `build_c.py` (offline build
  of candidate C), `build_ab.py` (archived Round 13 A/B), `make_awc.py` (Ogg Opus → streamed music AWC),
  `test_native_author.py`, `fix_registration.py`, `decode_registry.py`.
- `vise/` — read-only hook `konchelga_c208_hook.c`, `konchelga_tracer_ctl.c`, SDK.
- `probe/` — read-only runtime probe (Rust); `runtime/konchelga_native_register.rs`.
- `evidence/` — JSON facts (`build-c-offline.json`, `SESSION35_CANDIDATE_C.md`), `AUTHORING.md`,
  `RESEARCH.md`, `round3-result/`.
- `assets/` — temporary owner assets for `build_c.py` (`audio/*.awc`, `icons/`, `demo/`).
- Installed in VODKA: mod **«Konchelga FM native demo» v0.13.0** (candidate C; patched `vicerpf` CLI,
  rebuilt `audio.rpf`/`data.rpf`/`ttdb_ui.ttpf`), `vicerpf_mods.dll` v0.1.1, read-only probe
  `konchelga_probe.dll` (`4728cf60…`, `STATION_LIST_ID = 0x00217FAF`), VISE v0.8.0 with
  `konchelga_c208_hook.asi` v0.1.0.
- Status: station registers in the radio wheel (142 stations, `UI[24] match=true`, name, icon,
  category, tracklist; class-13 appears on selection). **Sound is not open yet**: class-208 stream/voice
  objects are not created and AWC data is never read. Run C (v0.13.0: Round 13 sound-set music +
  stock-shaped sounds with shared class-17 definitions) was performed on 2026-12-19 01:46–01:48 and hit
  the same gate: class-13 on `+0x1A8` present (t=34–58 s, 9 samples), no class-208 on `+0x030/+0x038`,
  0 AWC data reads (only 4 TOC reads of the pack). Raw logs and summary for the external reviewer:
  `mods/konchelga_radio/evidence/run-c/` (`konchelga-probe.log`, `vicerpf_mods.log`,
  `konchelga_c208_hook.log`, `vise.log`, `run-c-summary.json`, plus `launcher.log`, `vise.ini`,
  `mods.json`, `install/`). Pivot: read-only playback-path diagnosis — see `evidence/NEXT_DIAGNOSTIC.md`.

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
