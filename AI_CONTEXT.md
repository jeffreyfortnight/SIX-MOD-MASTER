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
| Launcher logs | `C:\unreal_project\VODKA\logs\launcher.log`, `VODKA\konchelga_runtime_hooks.log`, `VODKA\logs\konchelga-probe.log` | Analysed runs are committed in `mods/konchelga_radio/evidence/runN/logs/` (through run 51); fresh logs live in `VODKA` until analysed. Check `hooks.log` presence: in run 48 VISE did not load despite the .asi being installed (run 49 fixed it) |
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
   code, docs and our own assets go to git. Exception: the owner's audio assets under
   `mods/konchelga_radio/assets/` (AWC/opus/mp3, icons) are tracked on purpose — the mod's `.gitignore`
   explicitly re-includes `assets/**` (`!assets/`, `!assets/**`); any other `*.awc` stays ignored.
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
9. **Stock stations stay untouched.** Control = any audible stock station: 2 PHONES is the built-in
   control entry on our station and is enough; Flash FM is optional (run 51 decision). A run where the
   control is silent is `INVALID (control failed)`.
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

- Verified by running: station registration, wheel UI, playlist, scheduler, class-208 voice stream,
  stock entry 1 (2 PHONES) playing audibly on our station, and our own track heard briefly (1–15 s in
  runs 37–51). Control = any audible stock station (2 PHONES is enough; Flash FM is optional).
- Data-level chain (v0.37.0+): our 4991st container name makes `keys[4990]=0x4309E344`, `leaf.bank=0x137e`,
  the provider is created; v0.39.0 adds 10 AWC section markers; v0.40.0 syncs BankSizes size/loaded to
  4325856 bytes for our AWC (`0398e53e…`). **Layer v0.40.0 is the current, unchanged baseline.**
- Instrumentation: hooks **v0.10.0** (20 read-only hooks, `.asi` `1ad9caca…`; `detour19 state_set` on
  `FUN_144de1600`, `bundle_dtor`, `release_eval v2`, `state_wr`, …) and probe **v0.35.0**
  (`dedd6fe7…2594`, 26/26 Rust tests; leaf-watch 220 ms with ungated `pf8`/`p7f`, `prov_ptr`,
  `st20`/`st28`, `d60..d62`, `wave`, `bitflip`, `wavevt`). Parser `tools/radio81.py` (schema
  `run51-radio81/3`); Python tests 144 OK / 4 skip.
- **Last run: 51 CLOSED** (session 102, 3 launches, 23.12.2026; `evidence/run51/ANALYSIS.md`).
  Owner (heard): launches 1–2 2 PHONES from 1 s (A2); launch 3 **our track 1 s → 10 s silence →
  2 PHONES**. No crashes. Flash FM was not used by the owner's choice; control valid via 2 PHONES.
  Results: (1) ungated `pf8` on all our parents is only `0x00`/`0x22` — the stop bit `+0xF8 & 0x10`
  never rose on our provider (its only writer `FUN_144de2a30` was confirmed on a stock voice); our
  provider still dies only via `vtable+0x70==0`. (2) `s1` froze after 265 ms at `u120=183350`
  (not EOF 196.341 s) with valid wave fields → H-DECODE remains the working hypothesis; the writer
  of `s1` is not identified in `.text` (D53). (3) A2 R1′ **disproved** (D55): our `state=4` deck is
  in the station deck array (`st28`), `state_wr` logs `3→4` but not `4→5` → the cause is inside the
  `4→5` branch (`FUN_140127220`, `g2=FUN_1451cca70` after `vtable+0x48`, R4 `FUN_140279ff0`).
  Full audibility is **not** achieved; v0.41.0 is **not** installed (no `AWC_DEFECT.md`, D45).
- Key artifacts: `evidence/run51/{ANALYSIS.md,RUN51_OBSERVATION.md,PROTOCOL.md,RE/*.md,logs/}`,
  `evidence/run50/RE/{BIT1F_WRITERS,SLOT16_WRITER,DECODER_CONTRACT,GATE2_PLAN}.md`,
  `evidence/run46/RE/{BUNDLE_ANATOMY,RELEASE_CHAIN}.md`, `evidence/run44/RE/`, `evidence/README.md`.
- Rules: native audio engine only; never write into the game folder; stock stations untouched; one
  behaviour variable per run; read-only hooks (no per-station per-tick detours); caller/arity proof for
  every new hook; keep «verified by running» separate from «read in code» and «hypothesis».

## Tooling on the owner's machine

- Python 3.13 (capstone, pefile, PIL), Rust 1.98, MSVC, ffmpeg/ffprobe (`C:\ffmpeg\bin`), git.
- Patched `vicerpf` CLI: `work/vicerpf-src/target/release/vicerpf.exe` (supports `.patch.json` and TOC
  sorting; stock v0.4.0 from `tools/fetch-tools.ps1` cannot install our mod). Useful:
  `mod list|install|check|verify|reads`, `ls -r -l`, `extract`, `cat`, `verify --deep`.
- `mods/konchelga_radio/tools/session.py` — run lifecycle: `check`, `tests`, `prepare --closed`, `finish --closed`.
- `mods/konchelga_radio/tools/radio81.py` — main run analysis (leafwatch / wave / state_set / bitflip /
  `join_by_pointer`, schema `run51-radio81/3`, 144 OK / 4 skip with the rest of the suite);
  `radio80.py` — memory-scan analysis (`keys[]` / pair map / rows / raw leaf classification);
  `radio78.py` — legacy report: its inner `radio73.py` expects hooks v0.5.5 / one launch and honestly
  prints `HOOKS_UNAVAILABLE` (known debt, not fixed in the cleanup session).
- Build chain: `staging-v0.35.0 → build_v0360 → build_v0370 → build_v0380 → (make_awc +
  scale_section_markers) → build_v0400`; generator `native_author.py`, `author_track_meta.py`.
  `build_v0360.py` (pre-index table 1 count 4990 → 4991) **crashes the game at startup 6/6 (D45) — do not install.**
- `mods/konchelga_radio/probe/konchelga_stream_diag.rs` — read-only Rust probe (**v0.35.0**, 26/26 tests):
  leaf-watch 220 ms (`parent`/`cont`/`leaf`), `wave`, `slot16` (`s0..s3`), `bitflip`, `wavevt`,
  ungated `pf8`/`p7f`, `prov_ptr`, `st20`/`st28`, `d60..d62`, plus `s4_gate`, `state_trace`, `trigger`,
  `readpath`. Built with `rustc --edition=2021 --crate-type cdylib -O -C panic=abort`.
- `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` — VISE hooks **v0.10.0** (20 read-only hooks,
  `/W4 /WX`; `detour19 state_set` on `FUN_144de1600`, `bundle_dtor`, `release_eval v2`, `state_wr`).
- RE tooling: Ghidra 12.2 headless (`C:\Users\ItcyP\Tools\mcp\ghidra_12.2_PUBLIC`), project
  `work/re/ghidra_projects/game87`, read-only copy `work/re/game_scarlett_master.exe`, JDK 25 in
  `work/jdk/jdk-25.0.5.1+2`. Latest RE scripts/outputs are in `work/session102/re/` (earlier:
  `session96/re`, `session97/re`). Knowledge: `f88` is the provider's start offset; `FUN_144f1e610` computes the
  remaining time (leaf providers); `FUN_144dde700` nulls the pool-slot tables; `vtable+0x48` =
  `FUN_144f22a30`; the music provider is a parent container (type 8) owning leaf/container children.

## What we want from an external AI

Current open questions (state after run 51, see `PROJECT_STATE.md`):

- **(A1) The `s1` stall / H-DECODE.** Why does the position counter `s1` (slot16+4, `h12e`) freeze
  ~250–265 ms after `f94=2` while all wave fields stay valid and the provider is still alive? The stop
  bit `+0xF8 & 0x10` never rises on our provider, and our provider dies later only through
  `vtable+0x70==0`. The writer of `s1` is not identified in `.text` (D53; `FUN_144e38600` only writes
  `s2.hi`). Needed: a read-only path from `deck+0x340` to the voice (`0x7fc70`, vtable `0x65F4F10`)
  and decoder (`0x65F4730`) to the ring at `decoder+0x100` (`cap=u32[+0xC]`, `fill=i32[*(arr)+8]`)
  so the ring can be measured directly (`run51/RE/VOICE_CHAIN.md`, `PUMP_STOP.md`).
- **(A2) The `4→5` branch.** Our `state=4` deck is in the station deck array (`st28`) and is ticked
  (R1′ disproved, D55), `g1=1`, `v=w=limit=0`, yet it never reaches state 5: inspect `FUN_140127220`
  (second `g2=FUN_1451cca70` after `vtable+0x48` = `FUN_144f22a30`, and R4 `FUN_140279ff0`).
- Optional owner-assisted check: openRAGE playback/export of our AWC bank — `evidence/run50/OPENRAGE_CHECK.md`.
- Do not hook hot `0x127220` / `0x4FD4020` (D6); hooks stay read-only; v0.41.0 is not installed
  without a byte-level defect proof (D45; `AWC_DEFECT.md` requires code + bytes + predicted lifetime).
- Prior art review is in [`docs/RADIO_PRIOR_ART.md`](docs/RADIO_PRIOR_ART.md); no data-level new-station
  project was found publicly.
- Concrete artefacts: docs, log analysis, code patches and test plans — placed into the repo structure
  above. Never invent a data defect.
- If you need game data, write a precise request list (archive/entry/command); the owner can run it locally
  and commit hashes/names/metadata (not copyrighted game data).
