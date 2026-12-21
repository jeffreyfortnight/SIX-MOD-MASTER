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
| Launcher logs | `C:\unreal_project\VODKA\logs\launcher.log`, `VODKA\konchelga_runtime_hooks.log`, `VODKA\logs\konchelga-probe.log` (`konchelga_names.bin` after run 36) | |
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
- **Run 35 (rollback to v0.35.0 + probe v0.25.0 + hooks v0.5.5) is valid by control (1 launch, ~3 min):**
  owner heard ~2 min of silence → jingle/ad → **2 PHONES** with a valid provider (`next_bank=0xfdf`,
  116+31 samples); our entry 0 reached state 5 with empty provider (`leaf.bank=0xffffffff`, 147 samples,
  model `0x137e`); our key `0x4309e344` is present in the runtime `BankSizes` map (`handle 0x1b310`) but
  absent from the container table (`keys[4990]=0`, 4990 stock keys; 12 GiB scan: `hits_sig=1, hits_new=2,
  hits_good4u=7, hits_2phones=7`, `keys_array_head` at `0x10a1db4b0`). Analysis:
  [`mods/konchelga_radio/evidence/run35/ANALYSIS.md`](mods/konchelga_radio/evidence/run35/ANALYSIS.md),
  `run35/report.json`, `run35/scan.json`.
- **Why the container is not resolved:** the table is built by `0x1b4b3d0` as `keys[i] = joaat(name_i)` from
  `sounds_common`'s **pre-index table 1** (in memory `[u32 len][u32 count][u32 offsets[count]][strings]`,
  4990 stock names, first `core.script/cooking`). On disk the name block is encoded (250744 B, entropy
  7.9992, length preserved; not zlib/lzma/bz2 or short XOR); codec/encoder is still unknown. Need to add
  the 4991st name `core.radiostation.flash_fm/budu_tvoim_pesikom` to the decoded block and re-encode it
  → `keys[4990]=0x4309e344`, `leaf.bank=0x137e`, provider.
- **Next run (36 prepared, session 84, READY):** v0.35.0 layer + **probe v0.26.1** (`6811950e…5295`,
  installed) + hooks v0.5.5. On ticks 3–5 the probe searches memory for `core.script/cooking`, validates
  the preceding 4990 offsets + printable NUL-terminated names, and writes the decoded 250744-byte block to
  `VODKA\logs\konchelga_names.bin` (`names_hit`/`names_head`, or `names: not_found`). Rust tests 12/12,
  Python 120 OK. Protocol:
  [`mods/konchelga_radio/evidence/run36/PROTOCOL.md`](mods/konchelga_radio/evidence/run36/PROTOCOL.md).
  After the run copy `konchelga_names.bin` manually (`session.py finish` copies only 5 logs), compare with
  the on-disk block (`sounds_common` table1 at offset 9588019: `len=250748`, `count=4990`, payload
  250744 B from 9588027), identify the codec (Ghidra/GhidraMCP if needed), then build v0.37.0.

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
- `mods/konchelga_radio/probe/konchelga_stream_diag.rs` — read-only Rust probe (**v0.26.1**); built with
  `rustc --edition=2021 --crate-type cdylib -O -C panic=abort`; Rust tests 12/12.
- `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` — VISE hooks v0.5.5 (16 read-only hooks).
- RE tooling present on the owner's machine (checked by file existence, not yet used for this task):
  Ghidra 12.1.4 / 12.2 (`C:\Users\ItcyP\Tools\mcp\ghidra_12.1.4_PUBLIC`, `ghidra_12.2_PUBLIC`),
  GhidraMCP 2.0 (`GhidraMCP-2.0.zip`, `ghidra_mcp_whl`, `C:\Users\ItcyP\.local\bin\ghidra-mcp.exe`),
  Ghidra projects (`ghidra_projects`), JDK Temurin 17. Useful if static RE of `0x1b4b3d0` / the resource
  codec is needed after run 36.

## What we want from an external AI

- Ideas on how GTA VI / RAGE9 resolves an audio **container** hash (`leaf+0x02`) to a runtime bank id
  (`0x9de`/`0xfdf`) and why a newly added container gives `0xffffffff`. Prior art review (who else built
  GTA VI radio mods and how) is in [`docs/RADIO_PRIOR_ART.md`](docs/RADIO_PRIOR_ART.md): public mods use
  runtime hooks/cloning or swap songs inside stock stations; no data-level new-station project was found.
- Concrete artefacts: docs, analysis of logs/JSON we commit, code patches, test plans — placed into the
  repo structure above.
- If you need game data, write a precise request list (archive/entry/command); the owner can run it locally
  and commit hashes/names/metadata (not copyrighted game data).
