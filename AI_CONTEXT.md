# AI Context — SIX MOD MASTER

Brief for an external AI (reviewer, researcher or contributor) who gets this repository without the
owner's machine. Read this file first, then the top of [`PROJECT_STATE.md`](PROJECT_STATE.md)
("Сейчас"), [`docs/RADIO_FULL_PICTURE.md`](docs/RADIO_FULL_PICTURE.md) (full picture through run 59 CLOSED VALID + session 115, §15),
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
| Launcher logs | `C:\unreal_project\VODKA\logs\launcher.log`, `VODKA\konchelga_runtime_hooks.log`, `VODKA\logs\konchelga-probe.log` | Analysed runs are committed in `mods/konchelga_radio/evidence/runN/logs/` (through run 59; run 59 raw logs stay in gitignored `work/session113/logs/`; earlier large `hooks.log`/`probe.log` gzipped as deterministic `.log.gz` with `SHA256SUMS*.txt`); fresh logs live in `VODKA` until analysed. Check `hooks.log` presence: in run 48 VISE did not load despite the .asi being installed (run 49 fixed it) |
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
9. **Stock stations stay untouched.** Stock stations are never modified. **Listening to stock stations (Flash FM etc.) is NOT required from the owner in each run** (owner decision 24.12.2026; proven by run 58 = `CLOSED_VALID` with zero Flash FM switches). Run validity rests on: normal launch/close without crash, working instrumentation (probe v0.41.0, hooks 22/22 `ok(0)`, VISE `loaded=2, failed=0`), and clear evidence in our station's logs and the owner's listening report. If the owner notices silent/broken stock audio or game audio glitches, they report it separately. **Owner stop-by-fact rule:** never demand a fixed 10–12 min listen or N repeats of one track — stop once the run's target fact is verified by ear/logs (logs are written to disk continuously from second 1, so waiting for an extra cycle is unnecessary).
10. **Hook safety & RE memory safety:** no per-station per-tick detours (`0x2199c0`, `0x4f22990` caused a 1 fps incident);
    hooks with >4 args need arity proof and a 2-minute stock smoke test; prefer read-only dumps over new detours.
    **Never linearly disassemble the whole `.text` (~99.6 MB) with Python Capstone** (especially parallel scripts
    with `detail=True`): on 24.12.2026 this allocated tens of millions of Python objects, exhausted RAM/swap and
    hung the OS, interrupting the session (`evidence/run58/RUN58_OBSERVATION.md`). Use `bytes.find` + binary search
    over `.pdata` `RUNTIME_FUNCTION` entries in Python, and targeted Ghidra headless decompilation on small RVA
    lists (`-readOnly -noanalysis`, ONE `-postScript` per invocation — two `-postScript` flags crash HeadlessAnalyzer).
11. **Probe reliability gate (session 108, anti-INVALID, D59–D63):** no new probe offset/field may
    reach `prepare` or a game run without (a) synthetic unit tests on EVERY read field (`FakeMem`
    via the `Mem` trait; `rustc --test` on `konchelga_stream_diag.rs`) and (b) an offline offset
    audit (`python mods/konchelga_radio/tools/probe_offset_audit.py`) cross-checking `.rs` constants and
    `+ 0x...` arithmetic against the RE docs. `prepare` is forbidden until both are green.
12. **work/ must not accumulate.** Keep only the working set: the current session + its active
    staging, ONE rollback backup (staging + its session), the active probe, the patched vicerpf,
    and an RE project only while its task is open. Prune everything else (superseded stagings,
    old sessions, prior/, old backups, downloads, prep, extracted files) at the end of every
    session via tools/work_hygiene.py (dry-run first, then apply; in the WorkBuddy sandbox Python
    `shutil.rmtree` under `work/` is intercepted by a trash shim that restores multi-MB files — apply the
    reviewed dry-run path list via the PowerShell tool's .NET `FileInfo.Delete()` instead; see
    `docs/WORK_HYGIENE.md` session 112 fact). Exactly one archival backup.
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
  the provider is created; v0.39.0 adds 10 AWC section markers; v0.40.0 syncs BankSizes size/loaded;
  v0.41.0 (run 55, D67): both owner AWCs rebuilt from Opus CBR 128k / 20 ms (320 B packets <= 640 B gate),
  bank 3 379 664 B, full track verified.
  **Layer v0.45.0 is installed and verified by run 59 (CLOSED VALID, session 115; clean — not dbg-TL1):** built on v0.44.0
  (music-only program via `cls16+0x18` → class-30 `0xEB1CEDD0` → class-31 `0x08316417`, 1 music entry 178 w=1.0,
  **confirmed live in runs 57 and 58**; rayskiye AWC inside `core.radiostation.flash_fm.rpf` `d72bb06613dfc763`
  with container key `0x5AD782C9`, **bank loaded**; both AWCs Opus CBR 256k/20 ms 640 B at **−10.3 LUFS = stock**).
  v0.45.0 applies **three independent data fixes requested together by the owner** (each has its own distinct
  log/screen marker; stock objects untouched):
  (1) **D72:** `sounds_common` **section 1** (`leaf.bank` key relocations, `count` 51 814 → 51 815, file +4 B)
  gains `0x922EC0` so container key `0x5AD782C9` relocates to dense container ID **4991** (`0x137F`) instead of
  staying raw hash; all existing IDs `0..4990` (stock + budu `0x137E`) unchanged, v0.44.0 `ext_rel` kept
  (`sounds_common` SHA `1ea57fa6…d580`).
  (2) **D73:** our `class-16` ten `+0x12C+8*i` pair targets change `10361 → 10485` = stock **silent `class-22`
  `0xE8110925`** (points to sound marker `0xE38FCF16`: engine creates no voice, all 7 envelope handle slots are
  `0xFFFFFFFF` → no music ducking/filters, `+0x1C=0` ms clock shift; all 10 offsets already in `music_common`
  `ext_rel`, shared class-23/class-3/stinger objects untouched; `music_common` SHA `5840656f…0a34`).
  (3) **D26:** HUD title/artist come from RTT `"RTT_%08X"` (`trackid` list) → `joaat(f"{trackid}S")`/`"{trackid}A"`
  in **`trackid.zldbmt`** (not `global.zldbmt`). budu stays `trackid=1003`, rayskiye becomes **`1005`** (RTT
  `0x0A554F83` + AWC `MK_TRACKID` float; both free in stock in all 13 locales, 1004 is taken); 4 keys added to
  full stock `trackid.zldbmt.json` (1 703 + 4 = **1 707**) and backup `global.zldbmt.json` in all 13 locales.
  Staging `work/session113/staging-v0.45.0`, installed `VODKA\mods\rpf\audio.rpf` SHA
  `0916eca3f1df402c6993d24235be8ea6b3ae03391aa29dcf81736dce3e97e9cd`, `work/session113/session.json` `state=CLOSED`
  (closed 2026-12-24T06:36:55+02:00). **All three fixes confirmed live by run 59.**
  Evidence: `evidence/run59/{PROTOCOL.md,ANALYSIS.md,summary.json,build-v0.45.0.json,post-install-verify.json}`,
  `evidence/run58/{ANALYSIS.md,RUN58_OBSERVATION.md,summary.json,logs/}`, `docs/RADIO_FULL_PICTURE.md` §15.
  **Layer v0.46.0 is installed and READY for run 60 (session 116; game not launched after install):** built on
  v0.45.0 (`tools/build_v0460.py` → `work/session116/staging-v0.46.0`, 34 manifest files): third track
  `beamer_boy` (`trackid 1006`, RTT `0xC5EC0C89`, RTB `0x6CA04A1D`, class-8 `0x575808A4` + leaf `0x42B453EF`,
  container `0xB1FA7D86` → bank ID **4992 = 0x1380**, BankSizes row 5957 6 195 696 B, table1 4993, AWC
  6 195 696 B CBR 256k 640 B ×9006 / 180.094 s / −10.3 LUFS in `flash_fm.rpf` entry `25dfd3838644e746`), TL
  order 1 budu → 2 rayskiye → 3 beamer (count 3, row3 `+0x54`), `flags_byte 2→3` at class-16 `+0x184`
  (bit1 random first track, bit0 sequential `list[(i+1)%N]` in `0x245E880` bypassing `track_select`), class-7
  tags split (`0x2EEBD017` budu / `0xE53E38CB` rayskiye / `0x95E3B5A7` beamer, text `POSHLAYA MOLLY`), labels
  13 locales `trackid.zldbmt` 1707→1709 (`1006S` `0x3A9C04A7` «Beamer Boy», `1006A` `0x479B9EAA` `POSHLAYA MOLLY`)
  + global `0xB417AB3E` «Beamer Boy». `music_common` `f3ab51b2…0213` (11 033 040 B, +464), `sounds_common`
  `21b40066…fc32` (15 574 865 B, +130), `BankSizes` `8b720067…420c` (399 612 B, +24). Installed
  `VODKA\mods\rpf\audio.rpf` SHA `f5960d59e7e8b655cad58a3458c2168b09ad88267444f0b485455bee44a5cac6`,
  `work/session116/session.json` `state=READY`; post-install read-back **`ALL_PASS: true`**; gates: 16 new tests
  OK, `session.py tests` 224 OK, `prerun_verify --profile v46` PASS (staging + installed), v45/v46 negatives FAIL,
  `vicerpf mod check` 0 errors, `probe_offset_audit` 89/89, Rust probe 34/34. Protocol:
  `evidence/run60/PROTOCOL.md`; report `evidence/run60/build-v0.46.0.json`; read-back
  `evidence/run60/post-install-verify.json`; rollback `work/session113/staging-v0.45.0`.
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
- **Last run: 55 CLOSED — VALID** (session 109, 1 launch, 23.12.2026; `evidence/run55/ANALYSIS.md`).
  Owner heard: our track from s 1 (not from the start) ~2.5 min → DJ break → full track from 0 to the
  end (196.341 s) → break → third play (cut at 74.4 s). 1 attach, 22/22 `ok(0)`, no crashes. **A1 fixed
  by the data lever (D67 confirmed):** `decseek` 5525 stock rows — 0 `vta8_len`, `seek0 max=320`.
  **A2 (D66) did not hang:** 4 windows `r1_before=2` (4.4–5.6 s) closed by a later `v_writer r1 1→0`.
  Probe coverage gap: our 3 decoders were not in `VOICE_WATCH` (0 `decseek`/`ring`, 459 `cache`
  `wave_not_found`). **DJ breaks = stock program categories:** program `0x002000b2` has 6 categories;
  our class-16 keeps 10 category→wrapper pairs (9 stock Flash FM TLs); run 55 aired `dj_banter`
  (`q1c0=0x00000a1f`, 6.869 s) and `ident` (`q1c0=0x00000a51`, 10.693 s). `docs/RADIO_FULL_PICTURE.md`.
- **Last run: 56 CLOSED** (session 110, v0.42.0, 2 launches, `evidence/run56/ANALYSIS.md`): `budu` plays in
  full on Opus CBR 256k (640 B, 0 `vta8_len`, `stop_pass` 3256 — A1/D67 holds at 256k); A2 60/60 windows
  `r1_before=2` closed `2→1`; 4/5 non-music categories `ret=0`, **but `news 0xf2e0deb8` stayed `ret=1` and
  aired once for 196 s** (`weighted_list prog_entries=6`, `list_count=2` with news). `rayskiye` was selected
  (`d350=138.5130`, deck ran 138.5 s) **with no provider and no audio** (`p340` low32=0). Owner also noted
  music is louder than stock. UI track title absent (D26 placeholder `0x3EB`).
- **Last run: 57 CLOSED — VALID** (session 111, layer **v0.43.0**, 1 launch 13 min 18 s,
  `evidence/run57/ANALYSIS.md`, `RUN57_OBSERVATION.md`, `summary.json`, `logs/` with `.log.gz` and
  SHA256SUMS): **loudness equal to stock** (owner confirmed); **music-only program won 100% (D70)**:
  72/72 `category_select` and 72/72 `program_select` = `0x2be42a81`, 81/81 `weighted_list`
  `prog_entries=1 list_count=1` (`[music w=1.0]`), `category_avail` queried only music (11/11 `ret=1`);
  0 news (`73.566 s`) or dj/ident (`6.87/10.69 s`) durations on our decks. **budu played 4 full
  uninterrupted cycles** (`state=5` durations 196.375/196.375/196.406 s, all `kill reason=7` EOF).
  **rayskiye stayed silent despite D71 working:** bank loaded in memory (`bankmap_key: ray key=0x5ad782c9
  found size=loaded=4768224`), `track_select` picked rayskiye 191 times, 367 `stream_setup` on rayskiye
  (364 NEXT + 3 MAIN), but NEXT did 363 `1->2` → `2->6` with 363 `kill reason=2` in ~15 ms and **0
  `bundle p1c0=0x137f` rows** → root cause **D72**: the 3 field offsets `0x922EBA` (`198194`), `0x922ECB`
  (`177187`), `0x922ECF` (`177188`) of the appended rayskiye class-8 were **missing from `sounds_common`
  `ext_rel`**. The loader relocation pass (`0x43D3210`) only rewrites offsets listed in `ext_rel`; raw
  `198194` is read as `(store 0, row 198194)` while store 0 has `112077` rows → bounds check `0x4E662D0`
  fails → provider factory `0x245BA80` returns 2 → `kill(2)`. Census over all 2,836 class-8 and 2,756 leaf
  objects: this pair is the only one missing its `ext_rel` trio. **Breaks between tracks are NOT program
  categories (D73):** 5 `stream_pick type=3` → `THIRD` (`class-208 type=3`), 5 `stream_setup type=3`
  (`track=MAIN`, `out20=NEXT`, class-22 `cat`, `out00` `140.76 + n*~196.4`), preceded by 2 `type=2` picks
  (`cat=0`, `ret=0`); 4 `THIRD state=5` windows start 1.08–1.45 s before MAIN `kill(7)` and end 3.1–4.9 s
  after next budu `4->5`, ending via `kill(7)` themselves. UI track title still absent (D26, planned
  v0.45.0).
- **Run 58 CLOSED — VALID** (session 112, layer **v0.44.0**, closed in session 113 via `finish --closed --id 112`,
  `evidence/run58/{ANALYSIS.md,RUN58_OBSERVATION.md,summary.json,logs/}`): 1 launch ~9:30 on POSHLAYA MOLLY, **no
  Flash FM switch** — valid because clocks match owner report to **< 1 s** (breaks at `1:55`/`5:11`/`8:28` =
  `THIRD B state=5` windows `4.125`/`6.406`/`4.890 s`; close `9:30` matches last hook `t=674.05 s`), 22/22 hooks
  `ok(0)`, probe v0.41.0, VISE `loaded=2 failed=0`, clean `TerminateProcess` exit, loudness = stock, program
  100 % music (48/48, 47/47, 53/53). Entry into air started mid-track (`pos=52.44 s`). `track_select` picked
  **rayskiye 75 times vs budu 4** (scheduler was NOT stuck on budu), but rayskiye died in ~15 ms (`2->6`,
  `kill reason=2` `caller=0x12775c` **137 times**, `p1c0=0x137f` = 0). Root causes fully solved: **D72** — `ext_rel`
  fix worked, but `leaf.bank` `+2` at file offset **`0x922EC0`** was missing from **`sounds_common` section 1**
  (`leaf.bank` container-key list) → `leaf+2` stayed raw key `0x5AD782C9` instead of ID `4991` (`0x137F`); **D73**
  — `type=3` path `0x12DEC30` → `0x12DF1A0` (`+4=0xFFFFFFFF` → `0xFFFFFFFF`) → `0x12DF000` over 10 pairs at
  `+0x128` `(178, 10361)` → class-23 `0x27E7EF58` pair 0 → class-3 `0x292FC1F6` → 6 Flash FM DJ stingers (class-22,
  durations `4858/6360/4117/3341/4222/3522 ms`, recency ring 4); **D26** — both tracks had `trackid=1003` and keys
  `0x6AFEAE2D` (`1003S`) / `0xF0FBBA4D` (`1003A`) were absent from `trackid.zldbmt` (1 703 stock keys/locale).
  Archive note: session 112 was interrupted by an OS hang caused by two parallel Python scripts linearly
  disassembling all of `.text` with Capstone (`detail=True`) — RAM/swap exhaustion; rule 10 now forbids this.
- **Run 59 CLOSED — VALID** (layer **v0.45.0**, 3 launches by the owner under the stop-by-fact protocol, no Flash FM;
  closed in session 115 via `finish --closed --id 113`, `evidence/run59/{ANALYSIS.md,summary.json}`; raw logs stay
  in gitignored `work/session113/logs/`): no rerun needed. 3 clean launches/closes, hooks v0.12.0 **22/22 `ok(0)`**
  each, probe v0.41.0 (3 attach, `bankmap_key: ray key=0x5ad782c9 … loaded=4768224` in every `INITIAL`), VISE
  `loaded=2, failed=0`; our station only `kill(7)` (1/1/3), **`kill(2)` = 0**; program 100 % music
  (584/609/616 `weighted_list`, all `prog_entries=1 list_count=1`). Owner report vs logs: L1 heard ~1 s of
  rayskiye then silence (~2:00 close; rayskiye selected twice, provider only at 82656, `kill(7)` 84672 EOF, then
  **123 s silence**); L2 budu from mid-track, title visible (screenshot `061953`), ended ~1:25, **43 s silence**
  (provider 63678, `kill(7)` 157407); L3 budu → at ~1:20–1:25 **clean normal transition with no DJ break** into
  rayskiye, which played **fully 0.18 → 138.73 s** (title/artist screenshot `062439`), closed ~4:00, then
  **25 s silence** (budu `kill(7)` 149344; rayskiye on NEXT deck `0x93116A20`, `4→5` 149156, provider `0xE446`,
  `kill(7)` 287875; `type=3` deck had `4→5` and `5→6` in one ms — no `state=5` window). **Fixes confirmed by
  run:** D72 (rayskiye provider ok, full 138.5 s, no `kill(2)`), D73 (single silent type-3 cat, no break/ducking),
  D26 (both HUD titles + `POSHLAYA MOLLY` visible). **Open observations (D76):** **O1** — after the healthy
  `kill(7)` of the last scheduled stream the engine never requested a new stream until game close (L1 123 s,
  L2 43 s, L3 25 s of silence; `stream_pick type=1` → `ret=0`, `category/program/weighted` keep polling, only
  2/2/3 real `track_select` at start, the rest 82/86/86 logged calls are `entries=0` idle polls) → continuous
  2-track rotation NOT demonstrated (run 57/58 loops happened only because rayskiye died instantly); **O2** — in
  L1/L2 both start-time `track_select` calls picked the same track while the station was not yet "current" (code
  `0x1140970` compares against `[current+0x2F8]+8`; no current → exclusion off; L3 alternated and created a NEXT
  deck); **O3** — provider starts at actual tune-in (L1 82656 ≈ pos 136 s, L2 63678, L3 62109), not at the
  preliminary `stream_setup`.
- **RE session 115 (Ghidra; `work/re/scripts/out/s116_initstations.txt`, `s116_ui_table.txt`):**
  `InitStations 0x1DFF060` reads `RADIO_STATIONS_%02u` 1..16 (`0x1984310` creates stations from a set, `0x242EA80`
  adds categories to existing ones), `0x133A950` builds category/history maps (`station+0x848`; `+0x860` from the
  class-34 list) for categories with `+0x18 & 2`; `0x242ECB0` per-station init; `track_select 0x1140970`
  exclusion compares current stream `[0x740630(station)+0x2F8]+8` hash vs candidate, history depth
  `min(entries−2, history_count)`; UI wheel table is `atArray {ptr, count u16, cap u16}` at `mgr+0x08/+0x10/+0x12`
  = 25/25 (m_NumWheelStations 23, m_TotalStations 142), growth with station #26 untested; class-14 station
  counter is a byte (max 255 → formally up to 113 more stations).
- **Owner Q&A (session 115, full text `docs/RADIO_FULL_PICTURE.md` §15.3–15.4, §15.6):** (1) own stations — yes,
  1 proven; formal max 255 (byte counter) but wheel UI table is full at 25/25, capacity must be measured by a
  second-station pilot; (2) tracks per station — TL word counter ≤ 65 535; practical walls: AWC size (6.75 MB per
  3:16 at 256k), 28.5 GB `audio.rpf` rebuild per install, memory/banks, one HUD `trackid` + 2 keys × 13 locales
  per track; N > 2 ordering via `flags_byte = 3`; **UI timing:** UI/adapter/validator work can start now, but
  "build a mod in the editor" needs (a) RE O1, (b) v0.46.0 pilot with 3–4 tracks + `flags_byte=3` → run 60,
  (c) second station → run 61.
- **Playlist order & live-air principle (owner decision 24.12.2026 — recorded in `docs/KONCHELGA_ROADMAP.md`):**
  tuning into our station joins an **already running live broadcast** (entry on any track, not necessarily at
  0:00, not forced track #1). **For playlists of N tracks (especially N > 2), cyclic playlist order must hold
  after entry:** if the radio happens to be on song #4 when switched on, **song #5 must come next**, then #6 …
  wrapping around. RE of `0x245E880` / `0xF3D4F0` / `0x1BE0D70` / `0x245F090` / `0x1D29560` shows a **native
  data-only switch for exactly this**: the `flags` byte (`+8`) of the category record for music `178` in the
  **3rd inline table of our `class-16`** (parsed by `0xF3D620`: 12 B records from `+0x40` count `[+0x3C]`, align 4,
  8 B records, align 4, then 3rd table of 12 B `{cat_ref, arg, flags}`) currently equals `2`. Bit 0 (`& 1`,
  checked by `0xF3D4F0`) enables sequential `list[(i+1) % count]` after last played (per-category history
  `0xD6AEB0`/`0x1CC3E0` required); bit 1 (`& 2`, checked by `0x1BE0D70`) makes the **first track when history
  is empty chosen randomly** via `0x1140970` instead of `list[0]`. `list` is built in TL order without
  shuffling (skipping only bitmask-disabled slots). Setting **`flags_byte = 3`** (`2 | 1`, our `class-16` only,
  no hot hooks) therefore gives free live entry + strict cyclic playlist order. **Run 59 note (O1/O2/D76):** the flag was NOT changed in run 59; continuous rotation did not occur (engine
  did not request a new stream after healthy EOF, O1) and start-time picks duplicated while the station was not
  yet current (O2). `flags_byte = 3` stays the candidate for the 3–4 track pilot; without the flag, 2-track
  alternation relies on `0x1140970` current-track exclusion (`entries−2 = 0` history depth), which only works
  once a "current" stream exists.
- **Open next (after v0.46.0 READY, session 116):**
  - **Run 60 by the owner (by-fact protocol, `evidence/run60/PROTOCOL.md`):** 3 tracks (`budu` 196.341 s →
    `rayskiye` 138.513 s → `beamer_boy` 180.094 s → `budu`), live entry on any track then strict cyclic order
    via `flags_byte=3` (`0x245E880` sequential path without `track_select`), no stall after `kill(7)`, beamer
    `p1c0=0x1380`, HUD «Beamer Boy» / `POSHLAYA MOLLY`, no breaks, program 100 % music. After close:
    `session.py finish --closed --id 116`, analyse with `radio81.py`.
  - **O1 closed by code (session 116):** `flags_byte=3` (bit 1 random first track via `0x1BE0D70`, bit 0
    `0xF3D4F0` → sequential `list[(i+1)%N]` from `ring[head]` track, commit `0x1733E70` in `state5_eval`);
    tags split so the pointer tag filter cannot reject our own tracks. Live confirmation = run 60.
  - **Second station → run 61:** own station record + its own class-16/TL/music-only program; measure wheel UI
    table growth (currently 25/25 full) and class-14 byte counter; gives the exact answer "how many stations".
  - **UI / SIX Radio Editor:** UI, `station.json` (`six.radio.source/1`) adapter and validator can start now;
    "build a mod in the editor" only after run 60 (N=3 + rotation live) + second station.
  - Optional own jingles/idents; move AWC out of the temporary `flash_fm.rpf` host into a final own package;
    probe `VOICE_WATCH` bridge ring coverage (note: probe v0.41.0 `BANKMAP_KEYS` has budu/rayskiye only, not
    beamer `0xB1FA7D86`); A2 (D66) if it recurs; per-locale translation of our title strings (currently Russian
    in all 13 locales, Latin `POSHLAYA MOLLY` artist). Limits summary: `docs/RADIO_FULL_PICTURE.md` §3–4, §10,
    §15.3–15.4, §16.
- Key artifacts: `evidence/run59/{PROTOCOL.md,ANALYSIS.md,summary.json,build-v0.45.0.json,post-install-verify.json}`,
  `evidence/run58/{PROTOCOL.md,ANALYSIS.md,RUN58_OBSERVATION.md,summary.json,build-v0.44.0.json,logs/}`,
  `evidence/run57/{ANALYSIS.md,RUN57_OBSERVATION.md,summary.json,PROTOCOL.md,build-v0.43.0.json,logs/,RE/BREAKS_TYPE3.md,RE/ghidra_scripts/}`,
  `evidence/run56/{PROTOCOL.md,ANALYSIS.md,build-v0.42.0.json,logs/}`, `evidence/run55/{PROTOCOL.md,ANALYSIS.md,RUN55_OBSERVATION.md,logs/,build-v0.41.0.json}`,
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
  `v_writer`, schema `run54-radio81/6`); full Python suite: 224 tests, 0 fail (number of skips depends on
  optional `work/` staging/audio archives; v0.46.0 build tests use `work/session113/staging-v0.45.0`, the rollback
  staging, which is kept; older v0.35–v0.45 staging-dependent tests skip after hygiene);
  `radio80.py` — memory-scan analysis (`keys[]` / pair map / rows / raw leaf classification);
  `radio78.py` — legacy report: its inner `radio73.py` expects hooks v0.5.5 / one launch and honestly
  prints `HOOKS_UNAVAILABLE` (known debt, not fixed in the cleanup session).
- Build chain: `staging-v0.35.0 → build_v0360 → build_v0370 → build_v0380 → (make_awc +
  scale_section_markers) → build_v0400 → build_v0410` (CBR AWC + BankSizes 3379664, `build_v0410.py`)
  `→ build_dbg_tl1.py`; generator `native_author.py`, `author_track_meta.py`.
  `build_v0360.py` (pre-index table 1 count 4990 → 4991) **crashes the game at startup 6/6 (D45) — do not install.**
- `mods/konchelga_radio/probe/konchelga_stream_diag.rs` — read-only Rust probe (**v0.41.0**, 34/34 tests,
  adds `("ray", 0x5AD782C9)` to `BANKMAP_KEYS`):
  leaf-watch 220 ms (`parent`/`cont`/`leaf`), `wave`, `slot16` (`s0..s3`), `bitflip`, `wavevt`,
  ungated `pf8`/`p7f`, `prov_ptr`, `st20`/`st28`, `d60..d62`, plus `s4_gate`/`state_trace` with
  `gate_r1/r2/ep`, `trigger`, `readpath`, and new `voice`/`ring` rows fed from the shared bridge.
  Built with `rustc --edition=2021 --crate-type cdylib -O -C panic=abort`.
- `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` — VISE hooks **v0.12.0** (22 read-only hooks,
  `/W4 /WX`; `detour20` on `voice_start FUN_14007fc70` → `Local\KonchelgaVoiceBridge.v1`; new
  `detour21` on `v`-writer `FUN_140035c50` → `Local\KonchelgaVWriterBridge.v1`).
- RE tooling: Ghidra 12.2 headless (`C:\Users\ItcyP\Tools\mcp\ghidra_12.2_PUBLIC`), project
  `work/re/ghidra_projects/game87`, read-only copy `work/re/game_scarlett_master.exe`. JDK 25 is
  `C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2` (outside `work/`; the duplicate `work/jdk` was removed by session
  112 hygiene). Machine `JAVA_HOME` points to non-existent `C:\Program Files\Java\jdk-25.0.2` — always
  set `$env:JAVA_HOME = "C:\Users\ItcyP\.jdks\jdk-25.0.5.1+2"` per process before `analyzeHeadless.bat`.
  Decompile scripts for store/sref/`ext_rel` (`0x43D3210` pass, `0x4E662D0` bounds check) and class-22
  resolution are committed in `mods/konchelga_radio/evidence/run57/RE/ghidra_scripts/` (copies in
  `work/re/scripts/session111_v043/`, outputs to `work/re/scripts/out/`). Do NOT manually delete
  `db.110.gbf` next to `db.111.gbf` inside `game87.rep` — they are generations of the same buffer file.
  Knowledge: `f88` is the provider's start offset;
  `FUN_144f1e610` computes the remaining time (leaf providers); `FUN_144dde700` nulls the pool-slot
  tables; deck vtable is `0x61DA120` and `vtable+0x48` there = `FUN_14080ea80` (provider vtables
  `+0x48` = `FUN_144f22a30`, 4 args); the music provider is a parent container (type 8) owning
  leaf/container children.

## What we want from an external AI

Current state (session 116: **v0.46.0 built, gated and installed — `session 116 READY` for run 60**, game not
launched after install: 3 tracks `budu` → `rayskiye` → `beamer_boy` (trackid 1006), tags split, `flags_byte=3`
for live entry + cyclic `list[(i+1)%N]`; run 59 on v0.45.0 stays CLOSED VALID — both tracks played fully,
transition clean, HUD titles/artist show, music-only program (D70), loudness (stock −10.3 LUFS) and bank loading
(D71) proven; open: live confirmation of O1/flags=3 and beamer in run 60 — see `docs/RADIO_FULL_PICTURE.md`
§15–§16, `evidence/run59/ANALYSIS.md`, `evidence/run60/PROTOCOL.md`):

- **(A1) Packet-size gate — fixed and verified (D65 → D67, run 55).** The pump `FUN_144e641f0` returned 0
  at `FUN_144e64710` whenever the Opus payload exceeded 640 B (XApu slot `0x280`). Fix: both tracks
  re-encoded to Opus CBR 128k / 20 ms = 320 B, AWCs rebuilt (`AWC_DEFECT.md`), BankSizes synced, layer
  v0.41.0. Run 55: our track played to the end (196.341 s), repeated from 0, third play cut at 74.4 s;
  `decseek` 5525 rows — 0 `vta8_len`, `seek0 max=320`. Closed.
- **(A2) `4→5` branch / voice handle — intermittent 5 s window (D66, not a blocker in runs 55–58).** Normal
  path: all our `4→5` transitions have a preceding `v_writer r1 1→0` writing `v=param_4`, `w=param_3`.
  When a release arrives with `r1_before=2` on a fresh slot (`w=0x7fff, v=0`) the writer writes nothing
  (`r1_after=1`) and the deck waits. Run 55: 4 such windows (`h=0x00be/0x0113/0x00cb/0x00f2`, 4.4–5.6 s)
  were each closed by a later `v_writer r1 1→0` write → `4→5`; run 54 never got the follow-up write
  (deck stuck in `state=4` forever). Open: who takes the extra ref (`r1` 1→2) and what decides whether
  the follow-up write arrives (hypothesis: `FUN_14007b2c0`/`FUN_14007b300`; read-only detour, arity/prologue PASS).
- **(Program — CLOSED in run 57, D70) Own music-only program.** Achieved in v0.43.0 via `cls16+0x18` →
  class-30 `0xEB1CEDD0` (row 98224) → class-31 `0x08316417` (row 98223, 1 music entry cat 178 weight 1.0f).
  Verified live in runs 57 and 58: 100% `0x2be42a81` selection (`48/48` category_select, `47/47` program_select
  in run 58), `prog_entries=1`, zero news/dj/advert airings.
- **(D72 — CLOSED by run 59) Second track `rayskiye_tsvety`.** Run 58 proved bank placement alone was not
  enough: raw key `0x5AD782C9` at file offset `0x922EC0` had to be listed in `sounds_common` **section 1** so the
  loader relocates it to container ID **4991 (`0x137F`)**. Run 59: bank loaded (`0x5ad782c9`, 4 768 224 B) in all
  3 launches, rayskiye got its provider (`0xE446` in L3), played fully `0.18 → 138.73 s` in L3 and to EOF in L1,
  zero `kill(2)`.
- **(D73 — CLOSED by run 59) Transition breaks / ducking on `THIRD`.** Our `class-16` ten `type=3` pair targets
  now point to stock silent `class-22` `0xE8110925` (marker `0xE38FCF16`: no voice, envelope slots `0xFFFFFFFF`,
  `+0x1C=0` ms). Run 59 L3: engine still issued one `type=3` stream (single `cat` `0x0DE3B6F4`), but the deck went
  `4→5` and `5→6` in the same millisecond with `kill(7)` at once — no `state=5` window, no audible break or
  ducking; the budu → rayskiye transition was clean.
- **(D26 — CLOSED by run 59) Track title / artist in HUD.** budu `trackid=1003`, rayskiye `trackid=1005`, 4 keys
  (`1003S/A`, `1005S/A`) in full stock `trackid.zldbmt` + backup `global.zldbmt` of all 13 locales (1 707 keys
  each). Run 59: owner saw «Буду твоим пёсиком» and «Райские цветы» with `POSHLAYA MOLLY` (screenshots `061953`,
  `062439`).
- **Open after run 59 (D76):** O1 — no new `stream_pick`/`stream_setup` after the final healthy `kill(7)`
  (123/43/25 s silence) → scheduler RE needed before continuous rotation; O2 — start-time duplicate picks while
  the station is not yet "current" (`0x1140970` exclusion needs a current stream); O3 — provider/audio starts at
  actual tune-in. Next: RE O1; then v0.46.0 pilot with 3–4 tracks + `flags_byte=3` → run 60; second station →
  run 61; UI/adapter/validator work may start in parallel.
- **Open questions / limits for the owner:** own stations — 1 proven; formal counter byte ≤ 255, wheel UI table
  full at 25/25 (growth untested until a second-station pilot). Tracks per station — TL word counter
  ≤ 65 535; practical walls = AWC size (6.75 MB per 3:16 at 256k), 28.5 GB `audio.rpf` rebuild per install,
  memory/banks, one HUD `trackid` + 2 keys × 13 locales per track. Full text `docs/RADIO_FULL_PICTURE.md`
  §15.3–15.4, §15.6.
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
