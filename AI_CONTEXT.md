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
| Launcher logs | `C:\unreal_project\VODKA\logs\launcher.log`, `VODKA\konchelga_runtime_hooks.log`, `VODKA\logs\konchelga-probe.log` | Analysed runs are committed in `mods/konchelga_radio/evidence/runN/logs/` (through run 48); fresh logs live in `VODKA` until analysed. Check `hooks.log` presence: in run 48 VISE did not load despite the .asi being installed |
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
- Session 96 (offline RE + instrumentation, run 45 done): `H-DURATION` disproved (AWC stream 196.36 s),
  the engine's seek/EOF algorithm predicts 58.58 s remaining from offset 137.7575 s; `FUN_144dde700`
  (destructor, vtable+0x50) is the only observed pool-slot nullifier. Run 45 closed Q1 by caller:
  `release_eval v2` at 84 016 ms logged `caller=0x18370` (`FUN_140018350` → `FUN_140018380` →
  `FUN_144dde700`) for our provider `0x2bb8` (`pool=5, slot=0x33`), 15 ms before `kill(7)`; the
  destructor trigger is still unknown, and `prov_tick` v0.30.0 returned constants. Q2 closed
  (43/43 `4→5` with `caller=0x1272d8`; D47 disproved).
  See `mods/konchelga_radio/evidence/run44/RE/{RUN44_DEEP,AWC_FACTS,SEEK_EOF_PATH,RELEASE_INITIATOR,GATE2}.md`
  and `evidence/run45/{ANALYSIS.md,PROTOCOL.md}`.
- Session 97 (offline RE + run 46 READY, read-only): **bundle anatomy** (`evidence/run46/RE/BUNDLE_ANATOMY.md`):
  the deck handle `deck+0x340` resolves to the **container** provider (factory `0x45F6E0` type 8,
  vtable `0x65F9580`, ctor `0x20D8050`, alloc `0x1D0`, deleting dtor `0x18350` → body `0x18380`) with
  up to 16 child providers (`+0x184` count, `+0xB4[16]` pool-5 slots) and a wave handle at `+0x7C`
  (table `*(u64*)(base+0xA9246E8)`, stride `0x868`). Our run-45 group = parent `slot 51` + 2 leaves
  (type `0x11`, vtable `0x65F7E20`, ctor `0x50C1630`, `0x240` B, `+0x21C` → 16-byte table at
  `base+0x9AED9D8`) + 1 container (type `0x0C`, vtable `0x65F9010`, ctor `0x520FFD0`, `0x138` B).
  `prov_tick` v0.30.0 read the container (its `+0x20/+0x30` are the start offset `114.7325`), while the
  `FUN_144F1E610` remain/status fields live in the leaves. **H-BLOCK (hypothesis):** audible stop matches
  the next A3 block boundary (run41 4.3 s vs heard ~1 s; run44 9.02 s vs ~10 s; run45 7.61 s vs
  "just over 5 s"); bundle death follows ~11–13 s later.
- Current instrumentation: hooks **v0.9.0** (19 read-only hooks; `bundle_dtor` on `FUN_140018350`:
  caller + up to 12 code pointers from the caller's stack) and probe **v0.31.0** (bundle dump:
  `bundle`/`bundle_child`/`bundle_wave`/`bundle_raw`, replacing `prov_tick`), used in run 46.
  Protocol and decision table: [`mods/konchelga_radio/evidence/run46/PROTOCOL.md`](mods/konchelga_radio/evidence/run46/PROTOCOL.md).
  v0.41.0 is **not** installed: no `AWC_DEFECT.md`, no byte-level proof of a data defect (D45).
- Run 51 CLOSED (session 102, 3 launches, 23.12.2026, analysis in `evidence/run51/ANALYSIS.md`):
  layer v0.40.0 unchanged; hooks v0.10.0 `1ad9caca…` (60/60 `ok(0)`), probe v0.35.0
  `dedd6fe7…2594` (ungated `pf8`/`p7f`, 26/26 Rust tests). Owner (heard): launch 1 — 2 PHONES
  from 1 s, cut 2:05 → silence; launch 2 — 2 PHONES, lost timing; launch 3 — **our track
  exactly 1 s → 10 s silence → 2 PHONES**, cut 3:45, 2 PHONES to 7:25 → silence. Flash FM
  **not** used by owner's choice; control valid via 2 PHONES, requirement removed from protocol.
  No crashes; full audibility **not** achieved, v0.41.0 still not installed (D45).
  Results (verified by launch): (1) ungated `pf8` on all 6 our parents = only `0x00`/`0x22` —
  **stop bit never rose on our provider** (run50 errata confirmed); `bit10 0→1` ×4 in launch 3
  are ALL control (`prov=0x649c1`) at `f7&0x40` + `t48=0x0006faba` → writer `FUN_144de2a30`
  confirmed on stock voice; our parents still die only via `vtable+0x70==0`. (2) `ring` not
  measured (chain not established); launch 3 target `prov=0x36ca` `s1` froze at 265 ms on
  `u120=183350` (not EOF 196.341 s), wave valid → H-DECODE remains a working hypothesis.
  (3) A2 R1′ **disproved**: our `state=4` deck = `st28` (in station deck array), `d60..d62`
  do not distinguish state 4/5, `state=6` never seen, `state_wr` `3→4` but not `4→5` →
  cause is inside the `4→5` branch (R2/R4, separate RE).
- Run 51 READY (session 102, 23.12.2026, protocol in `evidence/run51/PROTOCOL.md`): layer v0.40.0
  unchanged; hooks v0.10.0 `1ad9caca…` unchanged (arity 20/20, prerun v37 PASS); probe **v0.35.0**
  `dedd6fe7…2594` (26/26 Rust tests) adds ungated `pf8`/`p7f`, `prov_ptr`, `st20`/`st28`,
  `d60..d62` on every leafwatch row; `ring` (3b) NOT added because `VOICE_CHAIN.md` proved the
  deck -> voice -> decoder+0x100 chain is not derivable read-only. `session.py check` → OK
  (`vise: active=True`). Step 1 resolved the run50 discrepancy: joining `state_set` ↔
  `leafwatch` by `(pointer, vtbl class)` (low16 of vtbl, ASLR-invariant) shows all our parents
  (`0x9580`) die only via `0x4ddafd9`/`0x4dda828` (`vtable+0x70==0`), while all `0x4ddafc8
  pf8=0xba` belong to foreign vtbl (`0x82f0`/`0x7e20`); the stop bit never rose on ours.
  Offline RE (`evidence/run51/RE/`): `S1_WRITER.md` disproves `FUN_144e38600 [ptr+4]` (writes
  only `s2.hi`; writer of `s1` still unidentified); `PUMP_STOP.md` (pump `0x4e641f0` return-0
  conditions, ring `decoder+0x100`, H-DECODE remains a working hypothesis);
  `VOICE_CHAIN.md` (voice `0x7fc70` / vtable `0x65F4F10`, decoder `0x65F4730`, chain to voice
  not established); `A2_R1.md` (per-deck dispatcher `0x4fd4020`, stations iterate
  `*(st+0x18)[0..count-1]`, R1 refined to R1′ = our state=4 deck not in station deck array).
  `radio81.py` schema `run51-radio81/3`, +`join_by_pointer` + v0.35.0 fields (144 OK / 4 skip).
- Run 50 CLOSED (session 101, 3 launches, 23.12.2026, analysis in `evidence/run50/ANALYSIS.md`):
  layer v0.40.0 unchanged (`archive_unchanged=true`); hooks v0.10.0 `1ad9caca…` (**60/60
  `ok(0)`**) + probe **v0.34.0** `f366eba9…` (`bitflip`, `t48/nowtbl`, `wavevt`; cadence max
  266/250/281 ms, 0 gaps >400 ms). Owner (heard): launch 1 — 2 PHONES from 1 s, cut at 2:40 →
  silence, Flash FM ~1 min at 4 min; launch 2 — 2 PHONES, cut 2:10, silence 2:20; launch 3 —
  **our track exactly 1 s → 10 s silence → 2 PHONES**, ad 3:35–5:20 → silence. Control alive,
  no crashes; full audibility **not** achieved, v0.41.0 still not installed (D45).
  Offline RE (read in code): stop bit is **`provider+0xF8 & 0x10`** (decompiler printed
  `param_1 + 0x1f` on `longlong*` = +0xF8; disasm `test byte [rsi+0xf8],0x10`); its only writer
  is `FUN_144de2a30` (`p[+0x48]=DAT_14aa31a7c[(p[+0x7F]&0x1F)*0x20]; p[+0xF8]|=0x10`) called
  when `f7&0x40` (release) and `FUN_144de1120()==0` and `(f9&8)==0`; wait marker (60 001 ms
  timeout + live child via `FUN_144de2290`), not an external stop. Caller table fixed (errata to
  run49): `state_set caller=0x4ddafd9` = `vtable+0x70 == 0` (510 173 in run50); `0x4ddafc8` =
  bit/timeout branch (28 287). **Run 50 results (verified by launch):** `bitflip` logged **0/40
  `bit10 0→1`**, `t48=0x00000000` and `expired=0` in all 40 → the 220 ms ordering of
  "s1 stall → bit" was **not** established (launch 3 target `prov=0x3bb2`, `s1` froze at
  `0x00834be4` for ~9.7 s, while `state_set` on that slot gave `caller=0x4ddafc8 pf8=0xba` vs
  `f8=0x22` in leafwatch — unresolved discrepancy, needs ungated `pf8` log). **`wavevt` (3/3)
  disproved the packed/encrypted `0x60645A0` hypothesis**: all 8 wave-object methods are `rva=`
  in the normal image (`0x43a63e0, 0x2eac50, 0x4f6f700, 0x110730, 0x4380, 0x4380, 0x21b9c40,
  0x5f40510`); writer of `s1` still not identified in `.text`. kunaiss decoder contract
  (GPL-3.0, facts only): voice start `0x7FC70`, decoder `0x65F4730`, pump `0x4E641F0`, ring
  `decoder+0x100`, ring write `0x4E64F00`, voice ends at `voice+0xAC == total`. A2 confirmed
  (launches 1–2); `GATE2_PLAN.md` (R1 = deck not ticked by dispatcher, read-only plan) ready,
  no hot hooks. `radio81.py` +2 tests (142 OK / 4 skip), errata `STATE3_BRANCH` fixed.
- Run 49 (session 100 CLOSED, 4 launches, 22.12.2026, analysis in `evidence/run49/ANALYSIS.md`):
  VISE restored (owner had disabled `xinput1_4.dll` manually after run 47); `session.py` now
  guards it (`ensure_vise`, `check` → NOT READY when hooks active but proxy off). Hooks v0.10.0
  `1ad9caca…` **actually loaded**: 80/80 `# hook … status=ok(0)` across 4 launches including
  `# hook 19 state_set`; probe v0.33.0 `a3ae0312…` (20/20 Rust tests) logged 30154 leafwatch
  rows + 3987 `wave` rows, cadence max 266 ms / 0 gaps >400 ms. Launch 2 (our track ~1 s →
  10 s silence → 2 PHONES): `s1` (position counter in slot16 record `h12e`) froze at
  `0x006cd2e2` and `u120` at 74290 ms **250 ms after `f94=2`**, 42 samples to end of window;
  `s1*1000/(48000*2)=74282 ms` matches. None of the 4 `FUN_140017050` zero-conditions fired;
  wave fields stayed valid/constant (`d0+0x10=18848696` → 196341 ms). **Target 1 ANSWERED:**
  first `state_set 2→3` for our provider `0x2c35` (pool 5 slot 27) has `caller=0x4ddafd9`
  = bit `+0x1F & 0x10` in `FUN_144ddab50`, then `bundle_dtor caller=0x42e96a`, `kill(7)`
  ~6 s later; steal-check did NOT dominate. Target 2 localised to counter feed into slot16
  (writer of `s1` not found in `.text`; H-DECODE at wave-config level not confirmed).
  Target 3 (A2, launches 1/3/4): `state=4`, `u120=d20=d30=0`, `s4_gate g1=1 v=w=limit=0`,
  `state_wr` shows only `3→4` for those handles while another deck of the same station promotes;
  no new read-only distinguishing field found. `radio78.py` honestly reports
  `HOOKS_UNAVAILABLE` (inner `radio73.py` requires v0.5.5 / one launch); analysis uses the
  extended `radio81.py` (`+2` tests, 140 OK / 4 skip). v0.41.0 still not installed (D45).
- Run 48 (session 99 CLOSED, 4 launches, 22.12.2026, analysis in `evidence/run48/ANALYSIS.md`):
  probe **v0.32.0** `7678a193…` leafwatch worked 4/4 launches (38285 rows, max gap 266 ms,
  0 gaps >400 ms). **Hooks v0.10.0 did NOT load** — VISE v0.8.0 never started
  (`xinput1_4.dll.off`, `vise.log` stale, no `hooks.log`), so `detour19 state_set` never ran and
  the author of `state 3` (target 1) is UNANSWERED. Target 2 (leaf dynamics, launch 2, our track
  `0x2f76` / `q1c0=0x137e`, 16.44 s life): none of the 4 `FUN_140017050` zero-conditions fired
  (`h21c=0x008b`, `slot16` valid and ticking, `slot16+8=0x58cb0000`, `r40/r4c/u84=0`), but
  container `u120` froze at 56993 ms and the `slot16` counter stopped ~6.4 s after `f94=2`,
  ~10 s before provider death; H-BLOCK refuted (22.29 s to next A3 boundary). Target 3 (A2,
  launches 1/3/4): our deck `state=4`, `f94=2`, `u120=d20=d30=0` from birth, `4→5` never happens
  while `h21c`/`slot16` are valid → promotion defect (second gate `FUN_1451cca70`), not a missing
  voice slot. Parser `tools/radio81.py` (+5 tests). Next: restore VISE (`xinput1_4.dll`), verify
  `# hook 19 state_set status=ok(0)`, run 49 for the state-3 author.
- Run 47 (22.12.2026, 3 launches, **no diagnostics installed**; logs in `evidence/run47/logs/`,
  analysis in `evidence/run47/ANALYSIS.md`): session 98 was interrupted after preparing hooks v0.10.0
  (`detour19 state_set` on `FUN_144de1600`, `.asi` `1ad9caca…`, 20/20 arity + prologue PASS) but
  **never installed them or ran `session.py prepare`**; probe v0.32.0 was not written. So the run
  was bare layer v0.40.0 (`vise.log` → `loaded=0`) and gives **no** objective data for Q1/Q2/H-BLOCK.
  Owner: launches 1–2 2 PHONES from 1st s → DJ cut ~2:30/~1:35 → silence (A2 recurrence); launch 3
  our track **~10–15 s** → short silence → 2 PHONES. Control alive, no crashes. Post-launch play
  sessions (mod disabled) excluded per owner. Next: install v0.10.0 + write probe v0.32.0 →
  diagnostic run 48 per new owner spec.
- Run 46 (session 97 CLOSED, 3 launches, logs in `evidence/run46/logs/`, analysis in
  `evidence/run46/ANALYSIS.md`, RE in `evidence/run46/RE/RELEASE_CHAIN.md`): owner heard our track for
  **~1 s** (launches 2–3), then ~9–12 s silence, then 2 PHONES; launch 1: 2 PHONES to its natural end
  at 2:15, then silence (our track never promoted). **Release initiator proven:** `bundle_dtor` 334
  events, caller `0x42e96a` 331/334 = return address of `call FUN_144dda430` in `FUN_14042e750`
  (voice pool walk); `FUN_144dda430` tail-jumps (`jmp rax` @0x4dda72b) to `(*vtable+0x50)(p,1)` when
  `(p+0xFE & 3)==3` and (`p+0xD4==0xffff` or `dbase_pool[0x63A+d4*stride] >= 0`). State 3 is set by
  `FUN_144de1600(p,3)` from `FUN_144ddab50` (voice tick: `vtable+0x70` returned 0 / steal-check /
  bit `0x1F&0x10`) and `FUN_144de2690`. Chain: leaf `+0x70 = FUN_140017050` returns 0 (h21c==-1,
  voice-slot alloc fails, `slot16+8==-1`, slot flag 0) → container `+0x70 = FUN_145595a30`
  (`done==count` → 0) → parent `+0x70 = FUN_145181c40` (OR) → parent state 3 → deleted next pool tick.
  Our provider: L2 `0x1e9c` created 63265/ready 63375/released 73765 (position 85.56 of 196.341,
  10.50 s); L3 `0x23d5` created 63047/ready 63157/released 75329 (position 111.47, 12.28 s) — **not
  EOF**; 2 PHONES and Flash FM reach EOF and are killed normally. The audible stop (~64.3 s) happens
  **earlier** than provider death; at 65.16 s the probe still sees a "playing" bundle (position
  advancing, state 2, same fields as Flash FM); leaves are not dumped by the probe and the full-dump
  tick took 2.6–10.7 s (1 sample per provider life). **H-BLOCK is numerically not supported**
  (21.9/23.2 s to the next A3 boundary vs ~1 s heard). Launch 1: after the 2 PHONES EOF the deck of
  our track (`1166F0`, provider `0x25534`) entered `state=4` and was **not promoted 4→5** — 83
  `s4_gate` samples: state 4, provider alive, `f94=2`, `g1=1`, `v/w/limit=0`, bundle frozen
  (`d20=d30=0`, `+0x170=0`) — recurrence of A2 (run 44).
- Next (session 98, run 47): hooks v0.10.0 add `detour19` on `FUN_144de1600` (0x4de1600, 2 args,
  10-byte prologue) logging provider/pool/slot, old/new state and caller RVA; probe v0.32.0 adds a
  light high-rate "leaf watch" (200–250 ms, absolute `GetTickCount64`): parent, container, both leaves
  from container `+0xB4`, `slot16` via `h21c`, and the `+0x12E` record.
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
- `mods/konchelga_radio/probe/konchelga_stream_diag.rs` — read-only Rust probe (**v0.31.0**, 14/14 tests):
  `bundle` dump (`bundle`, `bundle_child`, `bundle_wave`, `bundle_raw`), plus `s4_gate`, `state_trace`,
  `trigger`, `readpath`. Built with `rustc --edition=2021 --crate-type cdylib -O -C panic=abort`.
- `mods/konchelga_radio/vise/konchelga_runtime_hooks.c` — VISE hooks **v0.9.0** (19 read-only hooks,
  `/W4 /WX`; new `bundle_dtor`; `release_eval v2`, `state_wr`).
- RE tooling: Ghidra 12.2 headless (`C:\Users\ItcyP\Tools\mcp\ghidra_12.2_PUBLIC`), project
  `work/re/ghidra_projects/game87`, read-only copy `work/re/game_scarlett_master.exe`, JDK 25 in
  `work/jdk/jdk-25.0.5.1+2`. Session 96/97 scripts/outputs are in `work/session96/re/` and
  `work/session97/re/`. Knowledge: `f88` is the provider's start offset; `FUN_144f1e610` computes the
  remaining time (leaf providers); `FUN_144dde700` nulls the pool-slot tables; `vtable+0x48` =
  `FUN_144f22a30`; the music provider is a parent container (type 8) owning leaf/container children.

## What we want from an external AI

- From run 46 logs (done, `evidence/run46/ANALYSIS.md`): the release initiator is `FUN_14042e750 →
  FUN_144dda430` (state 3). Open question for run 48 (run 47 had no diagnostics): why the leaves return 0 / get state 3 at
  10.5–12.3 s while the sound stops after ~1 s (is the silence outside the leaves?), and why the
  deck of our track is not promoted 4→5 after a natural EOF (launch 1). The next instrumentation
  (state-setter hook + fast leaf dump) is described in `evidence/run46/ANALYSIS.md` §6.
- If H-BLOCK is supported, read the AWC block-transition code (reader behind `0x4A7AD0` / the wave
  object) before proposing any data change; `AWC_DEFECT.md` requires code + bytes + predicted lifetime.
- Do not hook hot `0x127220` / `0x4FD4020` (D6); stock stations stay untouched.
- Prior art review is in [`docs/RADIO_PRIOR_ART.md`](docs/RADIO_PRIOR_ART.md); no data-level new-station
  project was found publicly.
- Concrete artefacts: docs, log analysis, code patches and test plans — placed into the repo structure
  above. Never invent a data defect: `AWC_DEFECT.md` requires code + bytes + predicted lifetime.
- If you need game data, write a precise request list (archive/entry/command); the owner can run it locally
  and commit hashes/names/metadata (not copyrighted game data).
