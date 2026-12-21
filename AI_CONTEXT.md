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
| VISE plugins | `C:\unreal_project\VODKA\plugins` | `.asi` plugins loaded by VISE v0.8.0; disabled ones in `.disabled` |
| Launcher logs | `C:\unreal_project\VODKA\logs\launcher.log`, `VODKA\konchelga_runtime_hooks.log`, `VODKA\logs\konchelga-probe.log` | |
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

## Current work: `mods/konchelga_radio` (POSHLAYA MOLLY, `0xEC536D31`)

Goal: a **new** radio station (not replacing stock ones) whose two owner tracks play through the game's
audio engine. Full status in [`PROJECT_STATE.md`](PROJECT_STATE.md) and the mod's
[`README.md`](mods/konchelga_radio/README.md). Short version:

- Station registration, wheel UI, playlist, track selection, scheduler, class-208 voice stream: **work**
  (verified in game). Stock entry 1 (2 PHONES) plays audibly on our station; stock Flash FM is fine.
- Our own chain (entry 0: class-15 `0x29C9079D` → class-8 `0x852BF263` → sref row 198193 → leaf
  `0x3A80D69F` → bank `0xCD340973` / wave `0xD7082B91`) reaches state 5 but **the provider is never
  created**. In runtime memory `sref`, `defA`, `defB` are rewritten to runtime ids (`0x100000|row`), but
  `leaf.bank` becomes `0xffffffff` (stock controls: `good4u=0x9de`, `2phones=0xfdf`).
- Alias control (run 27, v0.32.0): pointing entry 0 to the stock good_4_u chain **plays GOOD 4 U**, so
  our class-15 and ext-id registry entry are valid; the defect is in our class-8/leaf/bank environment.
- Data facts (read in code/data): `sounds_common` schema 166 tail has relocation arrays; appended
  objects need their field offsets appended to those arrays (v0.33.0 did this for `sref`/`defA`/`defB`/`bank`);
  `BankSizes` (schema 26, obj `0xdb84788c`, 5957 rows `{key,size,loaded,header,group,flag}`) is loaded into
  a runtime SwissTable-like map by `0x1D28790` (8192 buckets, 0x190-byte buckets); lookup `0x8EAD80`
  returns `header`.
- **Run 34 (probe v0.25.0, 12 GiB memory scan) found the runtime container table:** a dense `keys[4990]`
  array (id → container key, allocation `0x4e00` = 8 + 4990×4, head = `sig_first3`) plus a global
  `(key → id)` hash map. Ids 0..4989 are the `sounds_common` containers (`good4u=0x9de`, `2phones=0xfdf`);
  later ids belong to other audio metadata resources (up to `0x116f0`+). Our key `0x4309e344` is
  **absent** (`keys[4990]=0`), which is why relocation writes `0xffffffff`.
- **Run 35 attempt (v0.36.0, `count` 4990 → 4991 alone) crashed the game at startup 6/6** (`0xC0000005` in
  `joaat`, RVA `0x4fc21f5`): the loader (`0x1b4b3d0`, loop over `count`) reads `keys[i] = joaat(strings +
  offsets[i])` from `sounds_common`'s pre-index table 1, whose decoded layout is
  `[u32 len][u32 count][u32 offsets[count]][strings]` (names like `core…`); entry #4990 read `"core"` as an
  offset. So the container table is built from **container name strings** in pre-index table 1 (4990 stock
  names), not from `tail+4`; the block is encoded in the file (length-preserving, entropy 7.999, codec not
  yet identified). Details: [`mods/konchelga_radio/evidence/run35/CRASH.md`](mods/konchelga_radio/evidence/run35/CRASH.md).
- **Next run (35 re-prepared, session 83, READY):** rollback to v0.35.0 (`work/session76/staging-v0.35.0`)
  + probe v0.25.0 + hooks v0.5.5; `session.py` now moves `.disabled` files instead of copying so the VODKA
  0.9 launcher shows no duplicate "file conflict" rows. Protocol:
  [`mods/konchelga_radio/evidence/run35/PROTOCOL.md`](mods/konchelga_radio/evidence/run35/PROTOCOL.md);
  run 34 analysis: [`mods/konchelga_radio/evidence/run34/ANALYSIS.md`](mods/konchelga_radio/evidence/run34/ANALYSIS.md).
  After the rollback is confirmed: add the container name `core.radiostation.flash_fm/budu_tvoim_pesikom`
  to the decoded pre-index block (count 4991, new offset = strings length) and re-encode it (codec TBD).

## Tooling on the owner's machine

- Python 3.13 (capstone, pefile, PIL), Rust 1.98, MSVC, ffmpeg/ffprobe (`C:\ffmpeg\bin`), git.
- Patched `vicerpf` CLI: `work/vicerpf-src/target/release/vicerpf.exe` (supports `.patch.json` and TOC
  sorting; stock v0.4.0 from `tools/fetch-tools.ps1` cannot install our mod). Useful:
  `mod list|install|check|verify|reads`, `ls -r -l`, `extract`, `cat`, `verify --deep`.
- `mods/konchelga_radio/tools/session.py` — run lifecycle: `check`, `tests`, `prepare --closed`, `finish --closed`.
- `mods/konchelga_radio/tools/radio78.py` — run 31+ analysis (bank map, windows, provider verdict, bank-id model);
  `tools/radio80.py` — run 34 scan analysis (`keys[]` / pair map / rows / raw leaf classification).
- `mods/konchelga_radio/tools/build_v0360.py` — builds the v0.36.0 staging (pre-index table 1 count 4990 → 4991).
- `mods/konchelga_radio/probe/konchelga_stream_diag.rs` — read-only Rust probe (v0.25.0); built with
  `rustc --edition=2021 --crate-type cdylib -O -C panic=abort`.
- `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` — VISE hooks v0.5.5 (16 read-only hooks).

## What we want from an external AI

- Ideas on how GTA VI / RAGE9 resolves an audio **container** hash (`leaf+0x02`) to a runtime bank id
  (`0x9de`/`0xfdf`) and why a newly added container gives `0xffffffff`. Prior art review (who else built
  GTA VI radio mods and how) is in [`docs/RADIO_PRIOR_ART.md`](docs/RADIO_PRIOR_ART.md): public mods use
  runtime hooks/cloning or swap songs inside stock stations; no data-level new-station project was found.
- Concrete artefacts: docs, analysis of logs/JSON we commit, code patches, test plans — placed into the
  repo structure above.
- If you need game data, write a precise request list (archive/entry/command); the owner can run it locally
  and commit hashes/names/metadata (not copyrighted game data).
