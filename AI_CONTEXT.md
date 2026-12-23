# AI Context — SIX MOD MASTER

Brief for an external AI (reviewer, researcher or contributor) who gets this repository without the
owner's machine. Read this file first, then the top of [`PROJECT_STATE.md`](PROJECT_STATE.md)
("Сейчас"), [`docs/RADIO_FULL_PICTURE.md`](docs/RADIO_FULL_PICTURE.md) (full picture after run 55),
the top of [`docs/KONCHELGA_ROADMAP.md`](docs/KONCHELGA_ROADMAP.md) (walls + D-registry) and
[`mods/konchelga_radio/evidence/README.md`](mods/konchelga_radio/evidence/README.md) (evidence index).
The repository is the single source of truth; the agent's own memory (`MEMORY.md`) is only a short
pointer index (see rule 13).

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
| Launcher logs | `C:\unreal_project\VODKA\logs\launcher.log`, `VODKA\konchelga_runtime_hooks.log`, `VODKA\logs\konchelga-probe.log` | Analysed runs are committed in `mods/konchelga_radio/evidence/runN/logs/` (through run 55); fresh logs live in `VODKA` until analysed. Check `hooks.log` presence: in run 48 VISE did not load despite the .asi being installed (run 49 fixed it) |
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
13. **Agent memory is bounded — the repo is the source of truth (owner decision, 23.12.2026).** The
    WorkBuddy memory files have hard per-session limits (workspace `MEMORY.md` 3000 chars, user
    profile 4000 chars). Never try to keep the project history in agent memory: `MEMORY.md` is a
    short index (<= 3000 chars) pointing to this repo. Durable facts go to `PROJECT_STATE.md`
    (snapshot), `CHANGELOG.md` (history), `docs/KONCHELGA_ROADMAP.md` (D-registry), `evidence/README.md`
    (evidence index). At session start read the 4 places listed at the top of this file; at session
    end update STATE + CHANGELOG, commit + push, and refresh the memory index only if pointers changed.

## Current work: `mods/konchelga_radio` (POSHLAYA MOLLY, `0xEC536D31`)

Goal: a **new** radio station (not replacing stock ones) whose two owner tracks play through the game's
audio engine. Full status in [`PROJECT_STATE.md`](PROJECT_STATE.md), history in [`CHANGELOG.md`](CHANGELOG.md),
the mod's own [`README.md`](mods/konchelga_radio/README.md) and [`docs/KONCHELGA_ROADMAP.md`](docs/KONCHELGA_ROADMAP.md).

- Verified by running: station registration, wheel UI, playlist, scheduler, class-208 voice stream,
  stock entry 1 (2 PHONES) playing audibly on our station, and **our own track played in full** (run 55:
  196.341 s to the end, 3 plays in a row, `evidence/run55/ANALYSIS.md`). Control = any audible stock
  station (2 PHONES is enough; Flash FM is optional).
- Data-level chain (v0.37.0+): our 4991st container name makes `keys[4990]=0x4309E344`, `leaf.bank=0x137e`,
  the provider is created; v0.39.0 adds 10 AWC section markers; v0.40.0 syncs BankSizes size/loaded to
  4325856 bytes for our AWC (`0398e53e…`). **Layer v0.41.0 is the baseline (session 108 data lever, D67):**
  both owner AWCs rebuilt from Opus CBR 128k / 20 ms / 48 kHz stereo (`-application audio`, `pre_skip=312`,
  320 B per packet; budu 3 379 664 B `965e0d93…2161a`, 7 blocks / 1637 pages / 9818 packets; rayskiye
  2 384 336 B `a4c9e447…2751e`, 5 blocks / 1155 pages / 6926 packets; 0 packets > 640 B; cid/ns/markers(21)/
  durations 196341/138513 ms identical to v0.40.0); BankSizes `0x4309e344` size/loaded 4325856 → 3379664
  (note: the rayskiye row in BankSizes actually exists under its container key `0x7ca79c8f` with the
  stale v0.40.0 value 2879776; v0.41.0 did not update it because it looked for `0x5ad782c9` — to fix
  together with track 2); manifest `0.41.0`. Clean staging
  `work/session108/staging-v0.41.0`; **debug staging `dbg-TL1-v0.41.0`** (`audio.rpf` SHA `a37cadbf…52de`)
  is installed for run 55 (same dbg-TL1: our TL `0x0F1BFFD1` count 2→1, 2 PHONES removed from our station
  only, music `395982c0…3e72` = run 54; stock untouched; rollback staging `work/session92/staging-v0.40.0`,
  SHA `4ba23743…01c4`). Evidence: `evidence/AWC_DEFECT.md`, `evidence/run55/build-v0.41.0.json`.
- **Container integrity vs framing defect:** openRAGE v0.9.0 decoded the v0.40.0 AWC banks completely
  (196.341 s / 138.513 s, 0 breaks, RMS matches source Opus; 9/6 blocks 48 kHz) and metadata are consistent
  → no container/data defect (D58). The A1 root cause was **framing** (D65): VBR packets up to 796 B exceed
  the engine's 640 B XApu packet slot at the pump gate `FUN_144e64710`; fixed by the data lever (D67) —
  `AWC_DEFECT.md` documents code + bytes + predicted lifetime.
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
  `prov=0x2551` from 25 s = the audible break). **Data lever (applied in session 108, D67):** both tracks
  re-encoded to CBR 128k/20 ms (320 B), AWC rebuilt, BankSizes 4325856 → 3379664, `AWC_DEFECT.md`
  written, layer v0.41.0 built and staged for run 55. **A2 = D66:** the normal
  path works (all 17 our-deck `4→5` transitions had a preceding `v_writer r1 1→0` writing
  `v=param_4`, `w=param_3`; launch 1 ran 13 provider cycles ~10 s → `state5_eval ret=1` →
  `kill(7)`); intermittent hang: release with `r1_before=2` on a fresh slot carrying freed
  sentinel `w=0x7fff, v=0` (launch 2 `h=0x00c3`, launch 3 `h=0x0115`) → `FUN_140035c50` writes
  nothing (`r1_after=1`), gate closed, sweep skips (`r1=1`) → deck stuck in `state=4` forever.
  Source of the extra ref unknown (hypothesis: duplicate `take_ref` in the ~16–23 ms window).
  Instrumentation for run 54 / run 55 (unchanged): hooks **v0.12.0**
  (`44783a5d…df3a`, **22** read-only, new `detour21 v_writer` on `FUN_140035c50` `0x35C50` +
  shared-memory bridge `Local\KonchelgaVWriterBridge.v1`), probe **v0.40.0** (`c7b3ec42…44ef`,
  **33/33** Rust tests: D63 deref of `DAT_14a924088` in `handle`/`s4_gate`, `decseek` adds
  `ring_cap/fill/free`, `blkq`, `free_xapu`, `len_ok`, derived `stop_branch`, `handle` adds `vw_*`
  and one-shot `v_writer` rows), c208 `68cb67ce…`, loader active. Parser `tools/radio81.py`
  (schema `run54-radio81/6`); Python tests **156 OK / 4 skip** (`build_v0410.py` + `test_build_v0410.py`
  +8). Anti-INVALID gate: synthetic
  unit tests on every probe field + `tools/probe_offset_audit.py` (89 checks PASS) before `prepare`.
  Session 108 RE: `evidence/run54/RE/A1_TRANSFER.md` — the pump stops at the packet-size gate
  `FUN_144e64710` (`len <= 640 B`, XApu slot `0x280`); our VBR packets reach 796 B (310/9818 > 640),
  stock is 320 B → data lever (re-encode <= 640 B, CBR 128k/20 ms; `AWC_DEFECT.md` = D67);
  blkq consumer is the per-frame `FUN_144f20630 → FUN_144f20950/990 → FUN_144f20a60/20ad0`.
  `A2_VINIT.md` + **D63** — `DAT_14a924088` is a POINTER to the heap dev (`mgr=dev+0x1660`,
  `limit=u32[dev+0x1548]`); probe v0.37–v0.39 read static BSS, so **all A2 numbers of runs 52–53
  are invalid**; `v` is written only by `FUN_140035c50` when `r1→0` and `param_4>=limit`; gate
  `FUN_144da4540` = `(w&0x7fff)!=0x7fff && v<=limit`; sweep `FUN_144ecea30` frees on `r2=0 && r1=0`
  three visits. Protocol/decision table: `evidence/run55/PROTOCOL.md` (run 54: `evidence/run54/PROTOCOL.md`);
  staging recipe: `evidence/run52/DBG_TL1.md`. Option B (decoder replacement) is a document only:
  [`docs/PLAN_B_DECODER.md`](docs/PLAN_B_DECODER.md) — owner's decision, not implemented.
- **Last run: 55 CLOSED — VALID** (session 109, 1 launch, 23.12.2026, ~7 min 51 s; `evidence/run55/ANALYSIS.md`,
  `RUN55_OBSERVATION.md`, `logs/`). Owner heard: our track from s 1 (not from the start) ~2.5 min →
  DJ break → full track from 0 to the end (196.341 s) → break → third play (cut at 74.4 s). One probe
  attach, hooks 22/22 `ok(0)`, no crashes. **A1 is fixed by the data lever (D67 confirmed):** `decseek`
  5525 stock-decoder rows — **0 `vta8_len`**, `seek0 max=320` (`len_ok=1` 4790 / `0` 735; `vta8_custom`
  = decoders with another `vtable+0xa8`). Our 3 voices (`total=18848696`: dec `0x109e97520` sid `0x01c5`
  @68.157 s pos 6991846, `0x109ecab80` sid `0x01c7` @187.422 s pos 0, `0x109d3af40` sid `0x01c4`
  @396.875 s pos 0) were not in `VOICE_WATCH` (16-slot bridge ring overwritten by 59k `voice_start`),
  so 0 `decseek`/`ring` rows for our decks and 459 `cache` rows `wave_not_found` — a probe coverage gap.
  **A2 (D66) did not hang:** 4 release windows `r1_before=2→1` (`h=0x00be`, `0x0113`, `0x00cb`, `0x00f2`)
  stayed 4.4–5.6 s in `state=4` (`v=0, w=0x7fff`) and each was closed by a later `v_writer r1 1→0`
  write (`v=param_4`, `w=param_3`, `gate_ok=1`) → `4→5`; in run 54 the follow-up write never came.
  **New (DJ breaks):** they are **stock program categories** — program `0x002000b2` has 6 categories
  (music `0x2be42a81`, advert `0x949f37d0`, news `0xf2e0deb8`, dj_banter `0x68dcf72c`, ident `0xaca2a0c4`,
  dj_banter_story `0x2bcbae7c` unavailable); our class-16 descriptor (408 B, clone of Flash FM `0x89290e4e`)
  keeps 10 category→wrapper pairs at `+0x124`, 9 of them point to stock Flash FM TLs. `weighted_list`
  weights: music 1.0 vs advert 3.0, news 1.0, dj_banter 4.5, ident 1.0 → ~90 % chance of a non-music
  pick after each track. Run 55 aired `dj_banter` (`q1c0=0x00000a1f`, 2591, `d350=6.8690` s, prov `0x5110b`,
  picked t=192.375) and `ident` (`q1c0=0x00000a51`, 2641, `d350=10.6930` s, prov `0x52842`, picked t=388.750).
  `decseek` for our own decks and the 2nd track: see `docs/RADIO_FULL_PICTURE.md`.
- **Next: v0.42.0 — own station program (only our content):** in the class-16 tail set all 10 category
  pairs to music (and/or clear the class-30 ref `+0x18`; `native_author.patch_class14_register_and_content`
  has the TZ2 logic, not proven in the v0.37+ architecture); then **v0.43.0 — second track** (`rayskiye_tsvety`:
  TL count 1→2 + ref 98220, table1 4992nd name `Core.RadioStation.konchelga_fm\rayskiye_tsvety` →
  key `0x7ca79c8f`, BankSizes row `0x7ca79c8f` 2879776 → 2384336); **v0.44.0 — quality:** Opus CBR
  256k/20 ms = 640 B payload (gate allows `<= 640`; source mp3s are ~254–267 kbps, current 128k is
  a lossy re-encode like stock); **v0.45.0 — track title in UI:** on-screen title comes from
  `trackid`/RTT key → title table (D26), our id is placeholder `0x3EB`; the table is not found yet.
  Second station: station list 142 (141 stock + ours), wheel UI table 25/25 full (`ui_cap=25`) — needs
  a capacity check. UI prototype: `C://unreal_project//UI//arcane-style-radio-builder (2)` (SIX Radio
  Editor 0.1.0, `station.json` schema `six.radio.source/1`). Full picture + open questions:
  [`docs/RADIO_FULL_PICTURE.md`](docs/RADIO_FULL_PICTURE.md). A2 (D66) — RE `FUN_14007b2c0`/`0x7b300`
  if it recurs; probe coverage debt — enlarge the `detour20` bridge ring.
- Key artifacts: `evidence/run55/{PROTOCOL.md,ANALYSIS.md,RUN55_OBSERVATION.md,logs/,build-v0.41.0.json}`,
  `docs/RADIO_FULL_PICTURE.md`, `evidence/AWC_DEFECT.md`,
  `evidence/run54/{PROTOCOL.md,ANALYSIS.md,RUN54_OBSERVATION.md,RE/*.md,logs/}`,
  `evidence/run52/{PROTOCOL.md,ANALYSIS.md,RUN52_OBSERVATION.md,DBG_TL1.md,VOICE_BRIDGE_DESIGN.md,RE/*.md,logs/}`,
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
  `v_writer`, schema `run54-radio81/6`, 156 OK / 4 skip with the rest of the suite);
  `radio80.py` — memory-scan analysis (`keys[]` / pair map / rows / raw leaf classification);
  `radio78.py` — legacy report: its inner `radio73.py` expects hooks v0.5.5 / one launch and honestly
  prints `HOOKS_UNAVAILABLE` (known debt, not fixed in the cleanup session).
- Build chain: `staging-v0.35.0 → build_v0360 → build_v0370 → build_v0380 → (make_awc +
  scale_section_markers) → build_v0400 → build_v0410` (CBR AWC + BankSizes 3379664, `build_v0410.py`)
  `→ build_dbg_tl1.py`; generator `native_author.py`, `author_track_meta.py`.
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

Current open questions (state after run 55, session 109: **run 55 CLOSED — VALID, A1 fixed by the
v0.41.0 data lever**; next: own station program v0.42.0, second track v0.43.0, 256k CBR v0.44.0,
track title in UI v0.45.0 — see `docs/RADIO_FULL_PICTURE.md`; evidence: `evidence/run55/ANALYSIS.md`):

- **(A1) Packet-size gate — fixed and verified (D65 → D67, run 55).** The pump `FUN_144e641f0` returned 0
  at `FUN_144e64710` whenever the Opus payload exceeded 640 B (XApu slot `0x280`). Fix: both tracks
  re-encoded to Opus CBR 128k / 20 ms = 320 B, AWCs rebuilt (`AWC_DEFECT.md`), BankSizes synced, layer
  v0.41.0. Run 55: our track played to the end (196.341 s), repeated from 0, third play cut at 74.4 s;
  `decseek` 5525 rows — 0 `vta8_len`, `seek0 max=320`. Closed.
- **(A2) `4→5` branch / voice handle — intermittent 5 s window (D66, not a blocker in run 55).** Normal
  path: all our `4→5` transitions have a preceding `v_writer r1 1→0` writing `v=param_4`, `w=param_3`.
  When a release arrives with `r1_before=2` on a fresh slot (`w=0x7fff, v=0`) the writer writes nothing
  (`r1_after=1`) and the deck waits. Run 55: 4 such windows (`h=0x00be/0x0113/0x00cb/0x00f2`, 4.4–5.6 s)
  were each closed by a later `v_writer r1 1→0` write → `4→5`; run 54 never got the follow-up write
  (deck stuck in `state=4` forever). Open: who takes the extra ref (`r1` 1→2) and what decides whether
  the follow-up write arrives (hypothesis: `FUN_14007b2c0`/`FUN_14007b300`; read-only detour, arity/prologue PASS).
- **(New, v0.42.0) Own station program.** DJ breaks/idents/ads are stock categories of program
  `0x002000b2`: our class-16 tail `+0x124` has 10 category→wrapper pairs, 9 point to stock Flash FM TLs
  (`dj_banter` weight 4.5, `advert` 3.0, `news` 1.0, `ident` 1.0 vs music 1.0 → ~90 % insert). Data lever:
  set pairs to music / our TL. See `docs/RADIO_FULL_PICTURE.md` §2.
- **(New, v0.43.0) Second track.** `rayskiye_tsvety` objects/AWC exist but: not in TL (count 1 → 2, ref 98220),
  its container name is missing in sounds table1 (4992nd name → key `0x7ca79c8f`), and its BankSizes row
  `0x7ca79c8f` is stale (2879776 → 2384336). `docs/RADIO_FULL_PICTURE.md` §3.
- **(New, v0.44.0/v0.45.0)** Quality: current 128k CBR is a lossy re-encode like stock; gate allows
  640 B = CBR 256k (≈ source mp3 254–267 kbps). Track title in UI: comes from `trackid`/RTT key → title
  table (D26); our id `0x3EB` is a placeholder, the table is not found yet.
- Do not hook hot `0x127220` / `0x4FD4020` / `0x4F22A30` / `0x80EA80` (D6); hooks stay read-only.
  v0.41.0 was built only after `AWC_DEFECT.md` (code + bytes + predicted lifetime, D45/D67) — the
  gate is satisfied for the framing fix; the container integrity note (D58) still holds.
  Option B decoder replacement: [`docs/PLAN_B_DECODER.md`](docs/PLAN_B_DECODER.md)
  (document only, owner's decision; deferred until run 100).
- Prior art review is in [`docs/RADIO_PRIOR_ART.md`](docs/RADIO_PRIOR_ART.md); no data-level new-station
  project was found publicly.
- Concrete artefacts: docs, log analysis, code patches and test plans — placed into the repo structure
  above. Never invent a data defect.
- If you need game data, write a precise request list (archive/entry/command); the owner can run it locally
  and commit hashes/names/metadata (not copyrighted game data).
