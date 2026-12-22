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
| Launcher | `C:\unreal_project\VODKA\vodka-launcher.exe` | VODKA **0.9.0-rc.1** (portable; `vodka-portable.txt`), layer executable `vodka.exe` |
| Layer mods folder | `C:\unreal_project\VODKA\mods` | native mods (`.dll` / `.asi`) beside `vodka.exe` |
| VISE plugins | `C:\unreal_project\VODKA\plugins` | `.asi` plugins loaded by VISE v0.8.0; disabled ones in `.disabled` |
| Launcher logs | `C:\unreal_project\VODKA\logs\launcher.log`, `VODKA\konchelga_runtime_hooks.log`, `VODKA\logs\konchelga-probe.log` | Run 44 logs are committed in `mods/konchelga_radio/evidence/run44/logs/`; run 45 logs go to `work/session96/logs/` until analysed |
| Scratch (gitignored) | `C:\unreal_project\SIX MOD MASTER\work` | extracted game files, stagings, dumps |

Facts about the game folder (verified by listing):

- Executable `game_scarlett_master.exe` (120 MB, ~299k functions), GDK/Xbox DLLs, RPF9 archives:
  `audio.rpf` 27 GB, `levels.rpf` 71 GB, `movies.rpf` 8.3 GB, `navmeshes.rpf` 6.3 GB, `packs.rpf` 4.5 GB,
  `anim.rpf` 4.2 GB, `data.rpf` 460 MB, `shaders.rpf` 393 MB, `textures.rpf` 184 MB, `common.rpf` 6.4 MB,
  `script.rpf` 4.2 MB, `appdata0.rpf` 9 KB.
- Audio metadata lives in `audio.rpf/core.metadata.rpf/` (16 metadata chunks + `config/chunklist.txt`,
  `config/packlist_rel.txt`); radio AWC banks live in `audio.rpf/sfx/core.radiostation.<pack>.rpf/`.
- **Launchers change.** Treat all paths above as configuration, not constants — see `docs/GAME_ENVIRONMENT.md`.

## Rules (non-negotiable)

1. **Never write into the game folder.** Read from it, copy what you need into `work/`.
2. **Never commit game files** (`.rpf`, extracted models/textures/audio, executables, keys). Only our own
   code, docs and our own assets go to git.
3. **Work assets are committed temporarily**; once integrated they are removed.
4. **No invented facts.** Keep "verified by running" and "read in code / data" clearly apart. If something
   is unknown, write "unknown" and what would verify it. This is the owner's #1 rule.
5. **One repo, clear structure.** New mod → `mods/<mod name>/` with `README.md`, code, `evidence/`.
6. **Update state.** Every session updates `PROJECT_STATE.md` (living snapshot) and `CHANGELOG.md` (history).
7. **Third-party tools** are referenced, not vendored: download scripts put binaries into `tools/bin/` or
   `work/downloads/` (gitignored); pin versions and SHA-256.
8. **Native path only.** The owner requires the game's own audio engine (world emitter, `audRadioStation`,
   AWC/audio-config). External players, WASAPI emulation and third-party radio runtimes were removed and
   must not be reintroduced.
9. **Stock stations stay untouched** (Flash FM is the control in every run; 2 PHONES is the built-in control
   entry on our station). A run where the control is silent is `INVALID (control failed)`.
10. **Hook safety:** no per-station per-tick detours (`0x2199c0`, `0x4f22990` caused a 1 fps incident);
    hooks with >4 args need arity proof and a 2-minute stock smoke test; prefer read-only dumps over new detours.
11. **work/ must not accumulate.** Keep only the working set: the current session + its active
    staging, ONE rollback backup (staging + its session), the active probe, the patched vicerpf,
    and an RE project only while its task is open. Prune everything else (superseded stagings,
    old sessions, prior/, old backups, downloads, prep, extracted files) at the end of every
    session via tools/work_hygiene.py (dry-run first, then --apply). Exactly one archival backup.
    Never touch the game folder, VODKA, git-tracked files or owner assets/. See docs/WORK_HYGIENE.md.

## Current work: `mods/konchelga_radio` (POSHLAYA MOLLY, `0xEC536D31`)

Goal: a **new** radio station (not replacing stock ones) whose two owner tracks play through the game's
audio engine. Full status in [`PROJECT_STATE.md`](PROJECT_STATE.md), history in [`CHANGELOG.md`](CHANGELOG.md),
the mod's own [`README.md`](mods/konchelga_radio/README.md) and [`docs/KONCHELGA_ROADMAP.md`](docs/KONCHELGA_ROADMAP.md).

- Verified by running: station registration, wheel UI, playlist, scheduler, class-208 voice stream, and
  stock entry 1 (2 PHONES) playing audibly on our station. Flash FM is the control in every run.
- Data-level chain (v0.37.0+): our 4991st container name makes `keys[4990]=0x4309E344`, `leaf.bank=0x137e`,
  the provider is created; v0.39.0 adds 10 AWC section markers; v0.40.0 syncs BankSizes size/loaded to
  4325856 bytes for our AWC (`0398e53e…`). **Layer v0.40.0 is the current, unchanged baseline.**
- Run 44 (session 95, verified by running): the owner heard our track ~10 s in launch 3, then silence and
  2 PHONES. Provider `0x3756` (`d350=196.3410`, start position 137.7575) was killed at position 159.9175
  (22.16 s of life) because the pool-slot table was already zero; `kill(7)` is a getter result, not a
  trigger. Flash FM and 2 PHONES controls were valid; no crash.
- Session 96 (offline RE + instrumentation, run 45 READY): `H-DURATION` disproved (AWC stream 196.36 s),
  the engine's seek/EOF algorithm predicts 58.58 s remaining from offset 137.7575 s; `FUN_144dde700`
  (destructor, vtable+0x50) is the only observed pool-slot nullifier; the caller for our slot is still
  unknown. `vtable+0x48` resolves to `FUN_144f22a30`, D47 («deck cannot go 4→5») is disproved.
  See `mods/konchelga_radio/evidence/run44/RE/{RUN44_DEEP,AWC_FACTS,SEEK_EOF_PATH,RELEASE_INITIATOR,GATE2}.md`.
- Current instrumentation: hooks **v0.8.0** (18 read-only hooks; `release_eval v2` + `state_wr`) and
  probe **v0.30.0** (`prov_tick`), installed for run 45; protocol and decision table in
  [`mods/konchelga_radio/evidence/run45/PROTOCOL.md`](mods/konchelga_radio/evidence/run45/PROTOCOL.md).
  v0.41.0 is **not** installed: no `AWC_DEFECT.md`, no byte-level proof of a data defect (D45).
- Rules: native audio engine only; never write into the game folder; stock stations untouched; one
  behaviour variable per run; read-only hooks (no per-station per-tick detours); caller/arity proof for
  every new hook; keep «verified by running» separate from «read in code» and «hypothesis».

## Tooling on the owner's machine

- Python 3.13 (capstone, pefile, PIL), Rust 1.98, MSVC, ffmpeg/ffprobe (`C:\ffmpeg\bin`), git.
- Patched `vicerpf` CLI: `work/vicerpf-src/target/release/vicerpf.exe` (supports `.patch.json` and TOC
  sorting; stock v0.4.0 from `tools/fetch-tools.ps1` cannot install our mod). Useful:
  `mod list|install|check|verify|reads`, `ls -r -l`, `extract`, `cat`, `verify --deep`.
- `mods/konchelga_radio/tools/session.py` — run lifecycle: `check`, `tests`, `prepare --closed`, `finish --closed`.
- `mods/konchelga_radio/tools/radio78.py` — run 31+ analysis (bank map, windows, provider verdict, bank-id model);
  `tools/radio80.py` — run 34+ scan analysis (`keys[]` / pair map / rows / raw leaf classification).
- `mods/konchelga_radio/tools/build_v0360.py` — builds the v0.36.0 staging (pre-index table 1 count 4990 → 4991);
  **crashes the game at startup 6/6 (D45) — do not install.**
- `mods/konchelga_radio/probe/konchelga_stream_diag.rs` — read-only Rust probe (**v0.30.0**, 13/13 tests):
  `s4_gate`, `state_trace`, `trigger`, `readpath`, `prov_tick`. Built with
  `rustc --edition=2021 --crate-type cdylib -O -C panic=abort`.
- `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` — VISE hooks **v0.8.0** (18 read-only hooks,
  `/W4 /WX`; `release_eval v2`, `state_wr`).
- RE tooling: Ghidra 12.2 headless (`C:\Users\ItcyP\Tools\mcp\ghidra_12.2_PUBLIC`), project
  `work/re/ghidra_projects/game87`, read-only copy `work/re/game_scarlett_master.exe`, JDK 25 in
  `work/jdk/jdk-25.0.5.1+2`. Session 96 scripts/outputs are in `work/session96/re/`.
  Knowledge: `f88` is the provider's start offset; `FUN_144f1e610` computes the remaining time;
  `FUN_144dde700` nulls the pool-slot tables; `vtable+0x48` = `FUN_144f22a30`.

## What we want from an external AI

- From run 45 logs: identify the caller of `FUN_144dde700` for our `(pool=5, slot=0x3c)` provider and
  decide whether the early silence is EOF/decode error (`prov_tick`) or an external destructor.
- Classify the second `FUN_1451cca70` gate / `FUN_144f22a30` step after `vtable+0x48` using `state_wr`;
  do not hook hot `0x127220` / `0x4FD4020` (D6).
- Prior art review is in [`docs/RADIO_PRIOR_ART.md`](docs/RADIO_PRIOR_ART.md); no data-level new-station
  project was found publicly.
- Concrete artefacts: docs, log analysis, code patches and test plans — placed into the repo structure
  above. Never invent a data defect: `AWC_DEFECT.md` requires code + bytes + predicted lifetime.
- If you need game data, write a precise request list (archive/entry/command); the owner can run it locally
  and commit hashes/names/metadata (not copyrighted game data).
