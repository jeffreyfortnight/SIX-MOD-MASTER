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
| Layer mods folder | `C:\unreal_project\VODKA\mods` | native mods (`.dll` / `.asi`) beside `vodka.exe`; may not exist yet |
| VODKA data | `%LOCALAPPDATA%\app.skuza.vodka` | launcher/runtime data |
| Launcher log | `C:\unreal_project\VODKA\logs\launcher.log` | |
| Scratch (gitignored) | `C:\unreal_project\SIX MOD MASTER\work` | extracted game files, indexes, dumps |

Facts about the game folder (verified by listing on 2026-12-17):

- Executable `game_scarlett_master.exe` (120 MB), `MicrosoftGame.Config`, GDK/Xbox DLLs (`Bink2Scarlett.dll`, `XCurl.dll`, `amd_fidelityfx_*`, `libHttpClient.GDK.dll`, …).
- RPF9 archives: `audio.rpf` 27 GB, `levels.rpf` 71 GB, `movies.rpf` 8.3 GB, `navmeshes.rpf` 6.3 GB, `packs.rpf` 4.5 GB, `anim.rpf` 4.2 GB, `data.rpf` 460 MB, `shaders.rpf` 393 MB, `textures.rpf` 184 MB, `common.rpf` 6.4 MB, `script.rpf` 4.2 MB, `appdata0.rpf` 9 KB.
- Loose folders: `pack/` (30 GB, e.g. `core_restofworld`, `story000`, `core_bvh4`), `data/` (57 GB, `ttdb` texture stores).
- **Launchers change.** Other layers exist (larp, VIctory forks, darner, ProjectReCity) and VODKA itself updates. Treat all paths above as configuration, not constants — see `docs/GAME_ENVIRONMENT.md`.

## Rules (non-negotiable)

1. **Never write into the game folder.** Read from it, copy what you need into `work/` or into a mod's `packs/`.
2. **Never commit game files** (`.rpf`, extracted models/textures/audio, executables, keys). `.gitignore` blocks the main patterns. Only our own code, docs and our own assets (e.g. music/icons the owner dropped into `packs/`) go to git.
3. **Work assets are committed temporarily.** Incoming materials (external AI archives, test files, drafts, intermediate assets) may be pushed while work is in progress; once integrated/processed they are removed and only what is needed for work (code, final mod assets, docs) stays in the repository.
4. **No invented facts.** Keep "verified by running" and "read in code / docs" clearly apart. If something is unknown, write "unknown" and what would verify it. This is the owner's #1 rule.
5. **One repo, clear structure.** New mod → `mods/<mod name>/` with `README.md`, `packs/` (assets), code, `docs/`. New shared tool → `tools/`. Research → `docs/`.
6. **Update state.** Every session updates `PROJECT_STATE.md` (what is done / verified / next) and `CHANGELOG.md`.
7. **Third-party tools** are referenced, not vendored: download scripts put binaries into `tools/bin/` or `work/downloads/` (gitignored). Always pin a version and check SHA-256 from the official release page.

## Repo map

```
README.md            RU overview + quick start
AI_CONTEXT.md        this file (EN, for AI/reviewers)
PROJECT_STATE.md     current status, next steps, open questions
CHANGELOG.md         history
docs/TOOLS.md        verified catalogue of GTA VI tools (2026-12-17)
docs/GAME_ENVIRONMENT.md  game folder, VODKA, layers, mods folders
docs/MODDING_NOTES.md     RPF9, mod loaders, audio/AWC, textures, PSIN
docs/RADIO_RESEARCH.md    how radio works in GTA VI + approaches for new stations
docs/ROADMAP.md      future mods: clothing, cars, props, city with traffic & peds
tools/               fetch-tools.ps1, local tool wrappers
mods/konchelga radio/     first mod (see its README.md)
```

## Current work: `mods/konchelga radio`

Goal: add **new** radio stations (not replace existing ones): station name, playlist, station image;
all authoring through a drag & drop UI (music files and station images dropped into clear zones).

What exists now (see `mods/konchelga radio/README.md` for the honest status):

- `studio/` — local desktop app (Python 3 stdlib HTTP server + browser UI, RU). UI v2 (refactored after an
  external AI design pass, integrated 18.12.2026): three steps (Оформление → Плейлист → Сборка и игра),
  station/track search, readiness panel (3 checks + warnings), autosave with states, drag & drop
  music/cover, upload queue with cancel, preview player, hotkeys (Ctrl+K, `/`, Space, Esc), accessible
  modals, and an explicitly labelled browser demo mode when the Python API is unavailable. No duplicate
  controls (one "Новая станция" button; hidden while the empty-state form is shown).
- `packs/` — station packs: `station.json` + `audio/` + `icon.png` (sources of truth, in git).
  `konchelga-fm` is the starter station with two original synthesized demo tracks (ours);
  `poshlaya-molly` is an empty station created by the owner.
- `runtime/` — `install.py` + backends. The third-party **Custom Radio** runtime (bbc-mods v0.7.52, GPL-3.0,
  only the `custom_radio` plugin) is installed into `C:\unreal_project\VODKA` via
  `tools/install-bbc-runtime.ps1`. Verified in the running game on 18.12.2026 (VODKA v0.7.7): the runtime
  loads, `Konchelga FM` appears in the radio wheel with our icon and name (`VODKA\logs\custom-radio.log`).
  Our patched DLL is installed (see `patches/README.md`): `play_on_foot = 0` (stock value); in a vehicle it
  plays by default and, after leaving a running vehicle, fades with distance instead of cutting out;
  Headphones mode can be switched on from the wheel on foot or in Mod Settings. Two stations are installed: `Konchelga FM` (our demo tracks) and
  `POSHLAYA MOLLY` (owner's tracks, not committed — see `.gitignore`). Note: `bbc_mods.dll` also loads its
  built-in modules (Undress/Character Swap/Wardrobe on; Classic Mode & First Person off; VISF off without
  packs); they can be disabled in `VODKA\mods.ini`. Our own native runtime (`konchelga_radio.dll`) is
  designed, not implemented.

## Environment / tooling available on the owner's machine

- Python 3.13 (also 3.10/3.15 on PATH), Node 22, ffmpeg/ffprobe (`C:\ffmpeg\bin`), git, Rust/cargo, MSVC (VS 18).
- `vicerpf` CLI v0.4.0 can be fetched with `tools/fetch-tools.ps1` into `tools/bin/vicerpf/`; it reads keys
  from the game's own `game_scarlett_master.exe` (nothing game-specific is stored in the repo).
  Useful commands: `vicerpf info <archive>`, `ls -r -l`, `cat`, `extract`, `find`, `search`, `convert`, `mod …`.

## What we want from an external AI

- Deep research / review of the mod architecture and docs (see `PROJECT_STATE.md` → "Open questions").
- Concrete artefacts: docs, specs, code patches, test plans, checklists — placed into the repo structure above.
- If you need game data to answer something, write a precise **request list** (which archive/entry/path,
  what to extract, which vicerpf command) — the owner can run it locally and commit the result (if it is
  not copyrighted game data; hashes/names/metadata are fine).
