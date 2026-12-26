# AI Context — SIX MOD MASTER

Brief for an external AI (reviewer, researcher or contributor) who gets this repository without the
owner's machine. Read this file first, then the top of [`PROJECT_STATE.md`](PROJECT_STATE.md) ("Сейчас"),
[`docs/RADIO_FULL_PICTURE.md`](docs/RADIO_FULL_PICTURE.md) (technical picture), the top of
[`docs/KONCHELGA_ROADMAP.md`](docs/KONCHELGA_ROADMAP.md) (walls + D-registry) and
[`mods/konchelga_radio/evidence/README.md`](mods/konchelga_radio/evidence/README.md) (evidence index).
The repository is the single source of truth; the agent's memory is only a short pointer index.
`python tools/repo_guard.py` and CI enforce the hygiene rules below.

## What this repository is

One public monorepo with **all** GTA VI mods, tools and mod assets of the owner:

- Repo: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (branch `main`)
- Owner: Laskar (GitHub `jeffreyfortnight`, contact `itcypup@outlook.com`)
- Local working copy: `C:\unreal_project\SIX MOD MASTER` (Windows 11 x64, RTX 5070)

Everything we build lives here. External AI output (research, review, patches, new files) is expected
to come back into this repo — as a PR, a patch, or files dropped into the right folder.

## The owner's machine: game and launcher (full local access)

The owner has **full local access to the game files**; never ask for game files to be uploaded.

| What | Path | Notes |
|---|---|---|
| Game install (READ-ONLY) | `C:\unreal_project\jeff_alpha_project` | GTA VI Xbox Series build **1.0.2.1** (Scarlett), RAGE 9, RPF9 archives |
| Launcher | `C:\unreal_project\VODKA\vodka-launcher.exe` | VODKA **0.9.0-rc.1** (portable, `vodka-portable.txt`), layer `vodka.exe`; launcher outbound/inbound blocked by Windows firewall rules |
| Layer mods folder | `C:\unreal_project\VODKA\mods` | native mods (`.dll` / `.asi`), `vicerpf_mods.dll`, `rpf\` |
| VISE plugins | `C:\unreal_project\VODKA\plugins` | `.asi` plugins (VISE); disabled ones in `.disabled` |
| Launcher logs | `C:\unreal_project\VODKA\logs\launcher.log`, `VODKA\konchelga_runtime_hooks.log`, `VODKA\logs\konchelga-probe.log` | analysed runs are archived under `mods/konchelga_radio/evidence/runN/logs/` (gzipped with SHA256SUMS) |
| Scratch (gitignored) | `C:\unreal_project\SIX MOD MASTER\work` | base layer, stagings, dumps, `re/` (Ghidra project), `probe/`, `vicerpf-src/`, `stock-base/` |

Facts about the game folder (verified by listing): `game_scarlett_master.exe` (120 MB, ~299k functions),
GDK/Xbox DLLs, RPF9 archives `audio.rpf` 27 GB, `levels.rpf` 71 GB, `movies.rpf` 8.3 GB,
`navmeshes.rpf` 6.3 GB, `packs.rpf` 4.5 GB, `anim.rpf` 4.2 GB, `data.rpf` 460 MB, `shaders.rpf`
393 MB, `textures.rpf` 184 MB, `common.rpf` 6.4 MB, `script.rpf` 4.2 MB, `appdata0.rpf` 9 KB.
Audio metadata lives in `audio.rpf/core.metadata.rpf/`; radio AWC banks live in
`audio.rpf/sfx/core.radiostation.<pack>.rpf/`. **Launchers change** — treat all paths as configuration
(see [`docs/GAME_ENVIRONMENT.md`](docs/GAME_ENVIRONMENT.md)).

## Rules (non-negotiable)

1. **Never write into the game folder.** Read from it, copy what you need into `work/`.
2. **Never commit game files or binaries** (`.rpf`, extracted audio/models, `.awc`, `.opus`, `.mp3`,
   `.exe`, `.dll`, `.asi`, `.log`, `.zip`). Audio assets are local-only
   (`mods/konchelga_radio/assets/audio/` is gitignored); git tracks only our code, docs, icons and
   `assets/data/radiostationmetadata.zmt`. The clean stock base layer (built from the game by
   `stock_base_layer.py`) lives in `work/base-layer-stock` and is bundled into the editor runtime at
   packaging time, not committed.
3. **Work assets are committed temporarily**; once integrated they are removed.
4. **No invented facts.** Keep "verified by running" and "read in code / data" clearly apart. If
   something is unknown, write "unknown" and what would verify it. This is the owner's #1 rule.
5. **One repo, clear structure.** New mod → `mods/<mod name>/` with `README.md`, code, `evidence/`.
6. **Update state.** Every session updates `PROJECT_STATE.md` (snapshot) and `CHANGELOG.md` (history),
   commits and pushes.
7. **Third-party tools** are referenced, not vendored: `tools/fetch-tools.ps1` downloads official
   `vicerpf` v0.13.0 into `tools/bin/vicerpf/` (SHA-256 pinned `9ba3f8a6…9df28`); binaries stay
   gitignored.
8. **Native path only.** The game's own audio engine (world emitter, `audRadioStation`, AWC/audio-config)
   is used. External players, WASAPI emulation and third-party radio runtimes were removed and must not
   be reintroduced.
9. **Stock stations stay untouched.** Stock stations are never modified. Listening to stock stations is
   NOT required in each run (owner decision 24.12.2026). Run validity rests on: normal launch/close
   without crash, working instrumentation, and clear evidence in our station's logs and the owner's
   listening report. **Stop-by-fact rule:** never demand a fixed 10–12 min listen — stop once the run's
   target fact is verified by ear/logs.
10. **Hook safety & RE memory safety:** no per-station per-tick detours (`0x2199c0`, `0x4f22990` caused
    a 1 fps incident); hooks with >4 args need arity proof and a 2-minute stock smoke test; prefer
    read-only dumps over new detours. **Never linearly disassemble the whole `.text` (~99.6 MB) with
    Python Capstone** (RAM/swap exhaustion on 24.12.2026). Use `bytes.find` + binary search over
    `.pdata`, and targeted Ghidra headless decompilation on small RVA lists (`-readOnly -noanalysis`,
    ONE `-postScript` per invocation). The only intentional write path is hooks v0.15.0 (early history
    commit, opt-out `KONCHELGA_NO_FIX=1`), scoped to our stations only (built-in + scope file).
11. **Probe reliability gate (session 108, D59–D63):** no new probe offset/field may reach `prepare` or
    a game run without (a) synthetic unit tests on EVERY read field (`FakeMem` via `Mem` trait;
    `rustc --test` on `konchelga_stream_diag.rs`) and (b) `python mods/konchelga_radio/tools/probe_offset_audit.py`
    cross-checking `.rs` constants against RE docs. Both must be green.
12. **work/ must not accumulate.** Keep only the working set: base layer, current session + its active
    staging, ONE rollback backup, the active probe, patched vicerpf, RE project while its task is open.
    Prune via `tools/work_hygiene.py` (dry-run first; in the WorkBuddy sandbox apply the reviewed list
    via PowerShell/.NET `FileInfo.Delete()` — see [`docs/WORK_HYGIENE.md`](docs/WORK_HYGIENE.md)).
13. **Agent memory is bounded — the repo is the source of truth** (owner decision, 23.12.2026).
    Workspace `MEMORY.md` (≤3000 chars) is only a pointer index. Durable facts go to `PROJECT_STATE.md`
    (snapshot), `CHANGELOG.md` (history; sessions 1–129 archived in `CHANGELOG_ARCHIVE.md`),
    `docs/KONCHELGA_ROADMAP.md` (D-registry), `evidence/README.md` (evidence index).
14. **Documents are size-limited and link-checked.** `tools/repo_guard.py` enforces limits (AI_CONTEXT
    15 KiB, PROJECT_STATE 25 KiB, README 16 KiB, CHANGELOG 64 KiB, per-README limits, docs/*.md ≤45 KiB
    except KONCHELGA_ROADMAP 120 KiB) and forbids references to deleted scripts, removed `work/sessionNN`
    staging dirs and removed docs. Never add new `docs/*.md` files (the exact set is fixed in the guard).

## Current work: `mods/konchelga_radio` (POSHLAYA MOLLY `0xEC536D31`, MOBLAND `0x657C50D8`)

Goal: **new** radio stations (not replacing stock ones) whose owner tracks play through the game's audio
engine. Full status in [`PROJECT_STATE.md`](PROJECT_STATE.md), history in [`CHANGELOG.md`](CHANGELOG.md),
the mod's [`README.md`](mods/konchelga_radio/README.md) and [`docs/KONCHELGA_ROADMAP.md`](docs/KONCHELGA_ROADMAP.md).

**Verified by running (runs 55–63):**

- Our own track plays in full through the native engine (run 55, 196.341 s to EOF); own music-only
  program (D70, run 57, 100 % music, zero news/ads); loudness equal to stock (−10.3 LUFS, D71).
- Layer v0.45.0 fixes confirmed live by run 59: D72 (container ID 4991 / `0x137F`), D73 (silent
  `class-22` transition, no break/ducking), D26 (HUD title/artist from `trackid.zldbmt`).
- Run 60 (v0.46.0, 3 tracks, `flags_byte=3`): live entry + strict cyclic order via `0x245E880`
  `list[(i+1)%3]` without `track_select`; no stall after `kill(7)`; one start duplicate found.
- Run 61 (v0.47.0): second station MOBLAND on the wheel — wheel UI table grew 25/25 → **26/26**
  (`m_TotalStations` 143, `max_visible_wheel_pos` 25000), PM played all tracks to EOF without breaks;
  pre-selection race still produced duplicates (4/9) and MOBLAND was out of instrumentation filters.
- Run 62 (hooks v0.13.0 with MOBLAND + race observers, probe v0.42.0): race proven — `0x11B0BD0`
  (`stream_setup`) sets `+0x308/+0x310`; `state5_eval 0x126F60` commits `0x1733E70` (history head) only
  late (`f94==2`, `[S+0x61c]==stream+0x9c`, live provider); `seq_pick 0x245E880` reads the stale head
  16–265 ms after `4→5` → duplicate; 10/16 duplicates.
- **Run 63 (hooks v0.14.0, layer v0.47.0 unchanged) — CLOSED VALID: duplicates defeated.** 11/11
  `fix_commit` (PM 6, MOB 5) moved the history head to the started track before `seq_pick`; successor
  matched TL 11/11, duplicates 0, `kill(2)=0`, no double commit (`p310=0` → no-op). Owner: "Мы победили
  дубли. Картина выглядит идеальной". D81 closed.

**Installed in VODKA:** clean-stock layer `0.48.360030440` (36 files: stock 1.0.2 + KONCHELGA 5 tracks,
station `0x14F52D80`; read-back `ALL_PASS`, rollback point `0.48.359212013`). Hooks **v0.15.0** are
active permanently in `VODKA\plugins` with scope `0x14f52d80` — deployed by `editor_build.py install`
on every VODKA install (fail-closed); c208/probe stay disabled. Not yet run in game (duplicates on
26.12: hooks were disabled and v0.14.0 lacked KONCHELGA).

**SIX Radio Editor 0.2.0** (`ui/six-radio-editor/`, self-contained `SIX RADIO EDITOR` folder):
`editor_adapter.py` (stage 1: `six.radio.source/1`, `six.radio.project/1`, `validate`/`plan`,
collisions) + `editor_build.py` (AWC Opus 256k/20 ms −10.3 LUFS or original, objects, `BankSizes`,
ZMT, icon 768→512, 13 locales, fail-closed gates, install/rollback `vodka`/`custom`; clean-stock
builds, PM-free `class-16`, `import-layer`, `awc-preview`) + `stock_base_layer.py` (clean stock base
layer 1.0.2 + 24-station library) + Electron bridge + React UI (RU/EN, setup wizard, editable project
stations with import/order/toggle, stock reference list, Release, storage cleanup). Details:
[`docs/EDITOR_ADAPTER.md`](docs/EDITOR_ADAPTER.md), [`ui/README.md`](ui/README.md).

**Stage 3 (sessions 128–130):** `work/base-layer-stock` (30 stock files, `class-14` 141, 24 wheel
stations, zero AWC/PNG) replaces v0.47.0; every build starts from it; `import-layer` copies custom
stations with ready AWCs (retargeted, zero re-encoding); `awc-preview` plays them. Session 129 fixed
class-16 4-byte alignment (crash 0.48.360022722); session 130 added hooks v0.15.0 + fail-closed
hook/scope deployment in `install_layer`. **Next:** owner's in-game check of the layer.

## Tooling on the owner's machine

- Python 3.10 with Pillow/capstone (`C:\Users\ItcyP\AppData\Local\Programs\Python\Python310\python.exe`)
  — use it for `session.py tests` (PIL needed); default `python` 3.13 lacks Pillow. Rust 1.98, MSVC,
  ffmpeg/ffprobe (`C:\ffmpeg\bin`), Node 22 for the UI, git.
- `vicerpf` CLI: official **v0.13.0** (`tools/bin/vicerpf/vicerpf.exe` after `tools/fetch-tools.ps1`,
  or bundled in the editor runtime). Patched `vicerpf` with `.patch.json` + TOC sorting:
  `work/vicerpf-src/target/release/vicerpf.exe` (patch in `mods/konchelga_radio/tools/patches/`).
  Useful: `mod list|install|check|verify|reads`, `ls -r -l`, `extract`, `cat`, `names build --json`.
- `mods/konchelga_radio/tools/session.py` — run lifecycle: `check`, `tests`, `prepare --closed`,
  `finish --closed`. `prerun_verify.py --profile v47` checks hook prologues/arity and layer signatures;
  `probe_offset_audit.py` audits probe offsets; `stock_integrity.py` checks stock-base invariants.
- Build chain (all scripts require `--src`, default `--dst work/build/staging-vX`, report under
  `work/build/`): `build_v0410.py` (CBR AWC + BankSizes) → `build_v0430.py` → `build_v0440.py` →
  `build_v0450.py` → `build_v0460.py` → `build_v0470.py`; generators `native_author.py` (now with
  `intern_ids`/`reloc_keys`), `make_awc.py`, `loudness_measure.py`, `codec_recovered.py`. Tests
  `test_build_v0*.py` skip staging-dependent cases when local assets are absent.
- `mods/konchelga_radio/probe/konchelga_stream_diag.rs` — read-only Rust probe **v0.42.0** (35 Rust
  tests, `-D warnings` clean): leaf-watch targets PM/Flash/MOBLAND, `bankmap_key` for 14 keys, `wave`,
  `slot16`, `bitflip`, `prov_ptr`, `s4_gate`, `state_trace`, `voice`/`ring` rows from shared bridges.
  Built with `rustc --edition=2021 --crate-type cdylib -O -C panic=abort`; DLLs in `work/probe/`.
- `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` — VISE hooks **v0.15.0** (26 hooks, `/W4 /WX`):
  read-only detours + `fix_commit` early history commit (scoped to OUR/MOBLAND/KONCHELGA + scope-file
  station hashes, `type==1`, `cat==0x2BE42A81`); the editor ships it as `runtime/hooks/` and installs
  it into `VODKA\plugins` on every install. `konchelga_c208_hook.c` — class-208 hook v0.1.0.
- RE tooling: Ghidra 12.2 headless (`C:\Users\ItcyP\Tools\mcp\ghidra_12.2_PUBLIC`), project
  `work/re/ghidra_projects/game87`, read-only exe copy `work/re/game_scarlett_master.exe`. JDK 25 is
  `C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2` — set `$env:JAVA_HOME` per process before `analyzeHeadless.bat`
  (machine `JAVA_HOME` points to a non-existent path). Decompile scripts are committed under
  `mods/konchelga_radio/evidence/run57/RE/ghidra_scripts/` and `evidence/re_session116/`. Do NOT delete
  `db.110.gbf` next to `db.111.gbf` inside `game87.rep` (generations of the same buffer file).
  Knowledge: `f88` is the provider's start offset; deck vtable `0x61DA120` (`+0x48` = `FUN_14080ea80`);
  provider vtable `+0x48` = `FUN_144f22a30`; the music provider is a parent container (type 8).
- WorkBuddy environment gotchas: unset `ELECTRON_RUN_AS_NODE` and `NODE_OPTIONS` before node/Electron;
  `rm -rf` in Git Bash may hit the safe-delete shim; Git Bash `tar` cannot make zip — use
  `C:\Windows\System32\tar.exe`; isolate Playwright smokes with `SIX_EDITOR_HOME` in `%TEMP%`.

## What we want from an external AI

- Concrete artefacts: docs, log analysis, code patches and test plans placed into the repo structure
  above. Never invent a data defect; separate verified facts from hypotheses.
- Do not propose external players/WASAPI, per-tick detours, whole-`.text` Capstone scans, or changes to
  stock stations; do not touch the game folder.
- If you need game data, write a precise request list (archive/entry/command); the owner can run it
  locally and commit hashes/names/metadata (not copyrighted game data).
- Keep the guard green: run `python tools/repo_guard.py` and the unit tests before proposing a patch.
