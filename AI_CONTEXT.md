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
| Launcher logs | `C:\unreal_project\VODKA\logs\launcher.log`, `VODKA\konchelga_runtime_hooks.log`, `VODKA\logs\konchelga-probe.log` | Analysed runs are committed in `mods/konchelga_radio/evidence/runN/logs/` (through run 53); fresh logs live in `VODKA` until analysed. Check `hooks.log` presence: in run 48 VISE did not load despite the .asi being installed (run 49 fixed it) |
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
9. **Stock stations stay untouched.** Control = any audible stock station (2 PHONES is the built-in
   control entry on our station and is enough; Flash FM is optional — run 51 decision). In run 52 the
   debug staging dbg-TL1 removes 2 PHONES from our TL, so the control there is a stock station
   (Flash FM). A run where the control is silent is `INVALID (control failed)`.
10. **Hook safety:** no per-station per-tick detours (`0x2199c0`, `0x4f22990` caused a 1 fps incident);
    hooks with >4 args need arity proof and a 2-minute stock smoke test; prefer read-only dumps over new detours.
11. **Probe reliability gate (session 108, anti-INVALID, D59–D63):** no new probe offset/field may
    reach `prepare` or a game run without (a) synthetic unit tests on EVERY read field (`FakeMem`
    via the `Mem` trait; `rustc --test` on `konchelga_stream_diag.rs`) and (b) an offline offset
    audit (`python work/session108/probe_offset_audit.py`) cross-checking `.rs` constants and
    `+ 0x...` arithmetic against the RE docs. `prepare` is forbidden until both are green.
12. **work/ must not accumulate.** Keep only the working set: the current session + its active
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
  4325856 bytes for our AWC (`0398e53e…`). **Layer v0.40.0 is the baseline; run 52 uses debug staging
  `dbg-TL1` built from it** (our TL only: `count 2→1`, 2 PHONES row removed; stock untouched; `audio.rpf`
  SHA `c7d21510…5d19`; source staging stays `4ba23743…01c4`).
- **Data validated offline:** openRAGE v0.9.0 decoded our AWC banks completely (196.341 s / 138.513 s,
  0 breaks, RMS matches source Opus; 9/6 blocks 48 kHz) and metadata are consistent → **no data defect**;
  `AWC_DEFECT.md` is not written, v0.41.0 is not installed (D45).
- **First run 52 (session 104, 3 launches) = INVALID (instrumental failure, D59/D60):** hooks v0.11.0
  and bridge worked (21/21 `ok(0)`, 36546 `voice_start`, no crash), but probe v0.36.0 had two bugs:
  `dec_vt_ok` checked abs low24 (ASLR base `0x7ffd73eb0000` → `ring`-rows 0, D59) and
  `VOICE_MGR_PTR_RVA=0x1A924088 > SizeOfImage` + extra deref (`gate_mgr=0`/`g1=0`, D60; all
  `g1`/`gate_*` in runs 44–52 invalid). See `evidence/run52/ANALYSIS.md`.
- **Run 54 (session 108, CLOSED — VALID, 3 launches, `evidence/run54/ANALYSIS.md`):** owner heard
  ~5 s / ~3 s / silence with a break at 25 s. **A1 = D65 (confirmed by run):** our decoder's
  `decseek` shows `stop_branch=vta8_len`, `seek0=762 > 640`, `len_ok=0` (launch 1: 13 rows
  `song=4990` + 12 `song=?` on our decks; launch 2: 126/126 `vta8_len`); pages starting with a
  packet <= 640 B (`seek0=73/68`) pass (`space`/`pass`) and the ring fills (`fill` up to 9954,
  `pos` grows) — exact match to `FUN_144e64710`. Stock: `seek0 max=320`, 0 rows > 640
  (1660/2581/1594 rows). Launch 3 is a probe coverage gap (16-slot voice bridge ring, bursts up
  to 61 `voice_start`/ms), but `leafwatch`/`cache` confirm our wave (`song=4990`, `loaded=1`,
  `prov=0x2551` from 25 s = the audible break). **Data lever:** re-encode both tracks to CBR
  128k/20 ms (320 B), rebuild AWC, write `AWC_DEFECT.md`, build v0.41.0. **A2 = D66:** the normal
  path works (all 17 our-deck `4→5` transitions had a preceding `v_writer r1 1→0` writing
  `v=param_4`, `w=param_3`; launch 1 ran 13 provider cycles ~10 s → `state5_eval ret=1` →
  `kill(7)`); intermittent hang: release with `r1_before=2` on a fresh slot carrying freed
  sentinel `w=0x7fff, v=0` (launch 2 `h=0x00c3`, launch 3 `h=0x0115`) → `FUN_140035c50` writes
  nothing (`r1_after=1`), gate closed, sweep skips (`r1=1`) → deck stuck in `state=4` forever.
  Source of the extra ref unknown (hypothesis: duplicate `take_ref` in the ~16–23 ms window).
  Instrumentation for run 54: hooks **v0.12.0**
  (`44783a5d…df3a`, **22** read-only, new `detour21 v_writer` on `FUN_140035c50` `0x35C50` +
  shared-memory bridge `Local\KonchelgaVWriterBridge.v1`), probe **v0.40.0** (`c7b3ec42…44ef`,
  **33/33** Rust tests: D63 deref of `DAT_14a924088` in `handle`/`s4_gate`, `decseek` adds
  `ring_cap/fill/free`, `blkq`, `free_xapu`, `len_ok`, derived `stop_branch`, `handle` adds `vw_*`
  and one-shot `v_writer` rows), c208 `68cb67ce…`, loader active. Parser `tools/radio81.py`
  (schema `run54-radio81/6`); Python tests **148 OK / 4 skip**. Anti-INVALID gate: synthetic
  unit tests on every probe field + `tools/probe_offset_audit.py` (89 checks PASS) before `prepare`.
  Session 108 RE: `evidence/run54/RE/A1_TRANSFER.md` — the pump stops at the packet-size gate
  `FUN_144e64710` (`len <= 640 B`, XApu slot `0x280`); our VBR packets reach 796 B (310/9818 > 640),
  stock is 320 B → data lever (re-encode <= 640 B, CBR 128k/20 ms), v0.41.0 not installed (D45/D58);
  blkq consumer is the per-frame `FUN_144f20630 → FUN_144f20950/990 → FUN_144f20a60/20ad0`.
  `A2_VINIT.md` + **D63** — `DAT_14a924088` is a POINTER to the heap dev (`mgr=dev+0x1660`,
  `limit=u32[dev+0x1548]`); probe v0.37–v0.39 read static BSS, so **all A2 numbers of runs 52–53
  are invalid**; `v` is written only by `FUN_140035c50` when `r1→0` and `param_4>=limit`; gate
  `FUN_144da4540` = `(w&0x7fff)!=0x7fff && v<=limit`; sweep `FUN_144ecea30` frees on `r2=0 && r1=0`
  three visits. Protocol/decision table: `evidence/run54/PROTOCOL.md`; staging recipe:
  `evidence/run52/DBG_TL1.md`. Option B (decoder replacement) is a document only:
  [`docs/PLAN_B_DECODER.md`](docs/PLAN_B_DECODER.md) — owner's decision, not implemented.
- **Last run: 54 CLOSED — VALID** (session 108, 3 launches, 23.12.2026; `evidence/run54/ANALYSIS.md`).
  Owner (heard): launch 1 our track ~5 s → silence; launch 2 ~3 s → silence; launch 3 silence,
  a station break at 25 s → silence. No crashes; 22/22 hooks `ok(0)` ×3; 3 probe attaches.
  A1 = D65 (gate `FUN_144e64710`, `stop_branch=vta8_len`, `seek0=762`; stock max 320; launch 3 =
  bridge-ring coverage gap) → data lever. A2 = D66 (17/17 `4→5` after `v_writer r1 1→0`; launch 2
  `h=0x00c3` and launch 3 `h=0x0115` stuck in `state=4` because the release came with
  `r1_before=2` on a fresh slot with freed sentinel `w=0x7fff, v=0`). Full audibility is **not**
  achieved; `AWC_DEFECT.md` + v0.41.0 are next (D65 is the framing-defect basis; container
  integrity holds, D58).
- Key artifacts: `evidence/run52/{PROTOCOL.md,ANALYSIS.md,RUN52_OBSERVATION.md,DBG_TL1.md,VOICE_BRIDGE_DESIGN.md,RE/*.md,logs/}`,
  `evidence/run51/{ANALYSIS.md,RUN51_OBSERVATION.md,PROTOCOL.md,RE/*.md,logs/}`,
  `evidence/run50/RE/{BIT1F_WRITERS,SLOT16_WRITER,DECODER_CONTRACT,GATE2_PLAN}.md`,
  `evidence/run46/RE/{BUNDLE_ANATOMY,RELEASE_CHAIN}.md`, `evidence/run44/RE/`, `evidence/README.md`,
  `docs/PLAN_B_DECODER.md`.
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
  `voice` / `ring` / A2 discriminators / `join_by_pointer` / `cache` / `decseek` / `handle` /
  `v_writer`, schema `run54-radio81/6`, 148 OK / 4 skip with the rest of the suite);
  `radio80.py` — memory-scan analysis (`keys[]` / pair map / rows / raw leaf classification);
  `radio78.py` — legacy report: its inner `radio73.py` expects hooks v0.5.5 / one launch and honestly
  prints `HOOKS_UNAVAILABLE` (known debt, not fixed in the cleanup session).
- Build chain: `staging-v0.35.0 → build_v0360 → build_v0370 → build_v0380 → (make_awc +
  scale_section_markers) → build_v0400`; generator `native_author.py`, `author_track_meta.py`.
  `build_v0360.py` (pre-index table 1 count 4990 → 4991) **crashes the game at startup 6/6 (D45) — do not install.**
- `mods/konchelga_radio/probe/konchelga_stream_diag.rs` — read-only Rust probe (**v0.40.0**, 33/33 tests):
  leaf-watch 220 ms (`parent`/`cont`/`leaf`), `wave`, `slot16` (`s0..s3`), `bitflip`, `wavevt`,
  ungated `pf8`/`p7f`, `prov_ptr`, `st20`/`st28`, `d60..d62`, plus `s4_gate`/`state_trace` with
  `gate_r1/r2/ep`, `trigger`, `readpath`, and new `voice`/`ring` rows fed from the shared bridge.
  Built with `rustc --edition=2021 --crate-type cdylib -O -C panic=abort`.
- `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` — VISE hooks **v0.12.0** (22 read-only hooks,
  `/W4 /WX`; `detour20` on `voice_start FUN_14007fc70` → `Local\KonchelgaVoiceBridge.v1`; new
  `detour21` on `v`-writer `FUN_140035c50` → `Local\KonchelgaVWriterBridge.v1`).
- RE tooling: Ghidra 12.2 headless (`C:\Users\ItcyP\Tools\mcp\ghidra_12.2_PUBLIC`), project
  `work/re/ghidra_projects/game87`, read-only copy `work/re/game_scarlett_master.exe`, JDK 25 in
  `work/jdk/jdk-25.0.5.1+2`. Latest RE scripts/outputs are in `work/session108/re/` (earlier:
  `session104/re`, `session102/re`, `session96/re`, `session97/re`). Knowledge: `f88` is the provider's start offset;
  `FUN_144f1e610` computes the remaining time (leaf providers); `FUN_144dde700` nulls the pool-slot
  tables; deck vtable is `0x61DA120` and `vtable+0x48` there = `FUN_14080ea80` (provider vtables
  `+0x48` = `FUN_144f22a30`, 4 args); the music provider is a parent container (type 8) owning
  leaf/container children.

## What we want from an external AI

Current open questions (state after session 108, run 54 CLOSED — VALID; see `PROJECT_STATE.md`,
`evidence/run54/ANALYSIS.md` and `evidence/run54/PROTOCOL.md`):

- **(A1) Packet-size gate — confirmed at runtime (D65).** The pump `FUN_144e641f0` returns 0 at
  `FUN_144e64710` whenever `bytes-2 >= 0x281` (len > 640 B, XApu slot `0x280` B) and never advances
  `block+0x10`, so a single large packet stops the decoder forever. Run 54: our decoder shows
  `stop_branch=vta8_len`, `seek0=762`, `len_ok=0`; pages starting with a packet <= 640 B (`seek0=73/68`)
  pass and the ring fills; stock never exceeds 320 B (control 1660/2581/1594 rows, 0 > 640). The
  data lever (in progress): re-encode both tracks to <= 640 B (CBR 128k / 20 ms = 320 B), rebuild AWC,
  file `AWC_DEFECT.md`, build layer v0.41.0. The old H-DECODE ("decoder stops draining") is
  superseded as the cause: the ring drains because the pump no longer enqueues requests.
- **(A2) `4→5` branch / voice handle — intermittent hang (D66).** Normal path confirmed by run 54:
  all 17 our-deck `4→5` transitions had a preceding `v_writer` with `r1 1→0` writing `v=param_4`,
  `w=param_3`; launch 1 ran 13 provider cycles ~10 s each → `state5_eval ret=1` → `kill(7)`.
  Intermittent blocker: when the release arrives with `r1_before=2` on a freshly allocated slot
  still carrying freed sentinel `w=0x7fff, v=0` (launch 2 `h=0x00c3` @76422, launch 3 `h=0x0115`
  @86344), `FUN_140035c50` writes nothing (`r1_after=1`), the gate `(w&0x7fff)!=0x7fff` stays
  closed, sweep skips (`r1=1`) and the deck stays in `state=4` forever (`r2` 5↔6, `ep=0`). Open:
  who takes the extra ref (`r1` 1→2) in the ~16–23 ms window after `state 3→4` (hypothesis:
  duplicate `take_ref` via `FUN_14007b2c0`/`FUN_14007b300`; a read-only detour needs a non-hot
  function, arity/prologue PASS and a 2-min stock smoke).
- Do not hook hot `0x127220` / `0x4FD4020` / `0x4F22A30` / `0x80EA80` (D6); hooks stay read-only;
  v0.41.0 is not installed without a byte-level defect proof (D45; `AWC_DEFECT.md` requires code +
  bytes + predicted lifetime). Option B decoder replacement: [`docs/PLAN_B_DECODER.md`](docs/PLAN_B_DECODER.md)
  (document only, owner's decision).
- Prior art review is in [`docs/RADIO_PRIOR_ART.md`](docs/RADIO_PRIOR_ART.md); no data-level new-station
  project was found publicly.
- Concrete artefacts: docs, log analysis, code patches and test plans — placed into the repo structure
  above. Never invent a data defect.
- If you need game data, write a precise request list (archive/entry/command); the owner can run it locally
  and commit hashes/names/metadata (not copyrighted game data).
