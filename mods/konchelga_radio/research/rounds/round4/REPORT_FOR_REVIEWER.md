# KONCHELGA FM — session 24 report for the reviewer

Date: 18.12.2026. Goal unchanged: **new** station KONCHELGA FM, native sound through the
game's own audio engine, no changes to stock stations/tracks/schedules, no WASAPI or external
player. Game folder was **never written**; only `work/` and this repository were.

Honesty convention: **verified offline** / **verified by running** / **hypothesis** are kept apart.
The in-game control run has **not** happened yet — see §5.

## 1. Stage 0 audit (verified offline, no changes made)

| Item | Result |
|---|---|
| `VODKA\mods\konchelga_probe.dll` | `2b142bda76c929b5595387771359bad14dde926ffd50e945b38dc93916104edc` (expected `2b142bda…edc`) |
| `VODKA\mods\vicerpf_mods.dll` | `0d09b392b65ce32cadcd727a5a9a7bc158ed28572deb2f0e100a0cea0310ea69` |
| `VODKA\mods\custom_radio.dll` | `681bc7dee48b71497cd64a742ad62f85ce6fa9bd750144864784dddb5d4d668f` |
| `VODKA\mods.ini` | `custom_radio.on = 0` |
| `vicerpf mod list` | `Konchelga FM native demo 0.5.0 (game 1.0.2.1, 8 files)` |
| Installed `music_common` (entry `core.metadata.rpf/721304c4e3b39fd6`) | `049dc7c85209fccc08f288a778f488a6a4f3e95fce75a6654463238fa3ddcf3b`, 11 031 463 bytes |
| `fix_registration.py check` | station ext row **98222** (0-based), 144/144 class-16 registered, `WheelPosition=24000`, flags `0xaaaaa000`; **external rows total 98 223** |

The resource was extracted directly from the installed `VODKA\mods\rpf\audio.rpf`
(`vicerpf extract` of the nested `core.metadata.rpf`, then `vicerpf cat`). Note: `vicerpf cat
--layer vodka` alone returned the stock resource `2400fd0e…`, so the layer override is not
applied to `cat` here — this is recorded in `work/session24/audit.json`.

## 2. Stage 1 — ID registry decode (verified offline, 141/141)

Tool: `native/tools/decode_registry.py`; full report: `native/evidence/registry-decode.json`
(copy in `metadata/`). Input: the 141 IDs from `RegisterRadioList #1` in
`work/backup/konchelga-probe-register-list.log`, checked against the external-reference table
of the installed v0.5.0 `music_common`.

| Hypothesis | Resolved / 141 |
|---|---|
| shift 16, row = id & 0xFFFF, **0-based** | **141** |
| shift 20, 0-based | **141** |
| shift 21, 0-based | **141** |
| shift 24, 0-based (`(bank<<24)|row`, the reviewer's suspicion) | **0** |
| any shift, 1-based row | 136 |

All IDs are `0x0020xxxx`, so shifts 16/20/21 give the same rows and the same prefix.
Canonical byte-level reading: raw header bytes at `+8` are `3d 26 20 00`, i.e.
`[row u16 = 0x263D][prefix byte 0x20]`. Encoding: **`0x00200000 | row` (row 0-based)**.
The reviewer's `(bank<<24)|row` reading is disproved by the data.

Header bytes: `0e aa aa aa aa 8d 00 00 3d 26 20 00 44 26 20 00` (count `0x8d` = 141 at `+5`).

First 10 IDs with their class-16 hashes and known labels:

| ID | ext row | class-16 hash | label |
|---|---:|---|---|
| `0x0020263d` | 9789 | `0x89290e4e` | Flash FM |
| `0x00202644` | 9796 | `0xf7aa5da0` | Vice City FM |
| `0x00202659` | 9817 | `0x13302f6d` | unknown (hash only) |
| `0x0020279e` | 10142 | `0xf990f970` | unknown (hash only) |
| `0x0020267e` | 9854 | `0xa4957f6f` | unknown (hash only) |
| `0x0020279f` | 10143 | `0x8fb1ebd3` | unknown (hash only) |
| `0x0020266a` | 9834 | `0xc774fde1` | unknown (hash only) |
| `0x002027a0` | 10144 | `0x12533170` | unknown (hash only) |
| `0x002027a1` | 10145 | `0x5cb42e44` | unknown (hash only) |
| `0x00202632` | 9778 | `0xf05a4d1c` | unknown (hash only) |
| **ours: `0x00217fae`** | **98222** | `0xec536d31` | **KONCHELGA FM** |

`0x00200000 | 0x17FAE = 0x00217FAE` (row is 17 bits; no bit overlap with the prefix).
Decoder result **agrees with the reviewer's candidate**; the old constant `0x00017FAE` was wrong.

Image check: `list=0x10ded7b4c`, game base `0x7fffc5630000`, `SizeOfImage=0xb06d000`
(base + size = `0x7fffd069d000`) → `inside_image=false`. The list is a **heap allocation**;
the resource region size is **unknown** (the log has no VirtualQuery record), which is why the
old in-place write was unsafe.

## 3. Stage 2 — RADIO_STATIONS resource search (verified offline: NOT FOUND)

`vicerpf hash joaat` confirms `radio_stations_01 = 0x14DA885C`, `02 = 0xE39425D0`.
Zero results from: names index (`radio_stations`), `vicerpf find` over all archives including
`levels.rpf`, TOC byte scans of 7 top-level archives, `vicerpf refs`, `vicerpf grep` on
`levels.rpf`, byte scans of the 120 MB executable, `radioschedule.zmt` and 57 extracted files.
Three incidental 4-byte joaat matches in unrelated blobs are not followed by the packed-ID
sequence and are coincidences. Details: `metadata/radio-stations-search.json`,
`metadata/radio_stations_name_search.txt`, `found/NOT_FOUND.txt`.

**Conclusion:** no data-only additive patch is available; keep the runtime path.

## 4. Stage 3 — DLL rewrite (verified: build + 4/4 Rust tests; in-game not tested)

Source: `native/runtime/konchelga_native_register.rs`; README: `native/runtime/README.md`.

1. `STATION_LIST_ID` corrected to `0x0021_7FAE` with the proof comment from §2.
2. **No write past the end of the original resource.** Instead of writing at
   `list+8+141*4`, the hook allocates a private buffer (`VirtualAlloc`, header + 142 IDs),
   copies the original `8 + count*4` bytes, appends our ID, increments the count **in the
   copy**, and passes the copy to the original `RegisterRadioList`. The original bytes are
   never modified. Unit test checks byte-for-byte that the source buffer stays unchanged.
3. **Guard:** all 141 IDs must match the offline-verified array (and carry the `0x00200000`
   prefix) before anything is patched; foreign lists are skipped with a logged reason.
4. Extended log: `list info:` (`list_ptr`, `game_base`, `inside_image`, raw header,
   `VirtualQuery` region, `capacity=unknown`), `list patch: OK … buffer=… copied=568 bytes`,
   `RegisterRadioList #N: original returned; list_used=… replaced=true`. Existing probe logs
   (`m_TotalStations`, `STATION MATCH`, UI table, `GetRadioStationUiData`) are preserved.
5. The uncommitted, unverified `diag_lookup` experiment (guessed RVAs calling game functions
   from the loader thread) was **removed** as unsafe; it is not part of this build.

Build: Rust 1.98 MSVC, `rustc --edition=2021 --crate-type cdylib -O -C panic=abort`;
`rustc --test` → **4 passed, 0 failed** (new tests: copy-on-write and guard).

**New DLL SHA-256: `2984b9762245170974b5e6409ed570a6b014adc91e2e52d5e122d2616ecd38c3`**
(installed as `VODKA\mods\konchelga_probe.dll`; previous DLL and live log backed up in
`work/backup/`, live log cleared). Old DLL SHA: `2b142bda…04edc`.

## 5. Stage 4 — control run (NOT PERFORMED)

The agent prepared `native/runtime/SESSION24_CONTROL_RUN.md` and the read-only capture script
`native/runtime/capture-session24.ps1`. The owner has **not** launched the game with this DLL,
so **no in-game result is claimed**. `logs/konchelga-probe-live-empty.log` is the empty log
before the run; `logs/CONTROL_RUN_PENDING.txt` says the same. Expected gate strings are in
`native/runtime/README.md`: `list patch: OK …`, `m_TotalStations=142`, `konchelga_station=true`,
`STATION MATCH … WheelPosition=24000`, station in the wheel, two owner tracks playing natively.
Playback gates F1–F3 were **not reached**. If a run fails, stop and send the logs; do not touch
stock schedules/stations or add WASAPI.

## 6. Round4 manifest

All files below are in `external-native-radio/round4/` and are **temporary** (owner-approved),
to be removed after the reviewer's answer. No whole `.rpf`, `.ttpf`, executable, keys, stock
AWC or stock music are included. Byte-exact rules for `.rel/.bin/.awc/.rpf/.dll/.mp3/.opus/.png`
are pinned in `.gitattributes`.

| Path | Bytes | SHA-256 |
|---|---:|---|
| `audio/awc/budu_tvoim_pesikom.awc` | 4325504 | `df7a248c9d81c9f7e696cd96efa353da0ca378ed823437f75ee5fc085cbf58b7` |
| `audio/awc/rayskiye_tsvety.awc` | 2879616 | `3ff9510d77f70e3c8761890783a52231e790ec9b792a81576567222d3c11c0d2` |
| `audio/opus/budu_tvoim_pesikom.opus` | 3861317 | `e4336050837389c9a07bf89599919a18df5405a78c9104856c8c1d50063135e7` |
| `audio/opus/rayskiye_tsvety.opus` | 2561305 | `7601d0e64e9e8f43e6cb35dea5c697c8705e03378b30fa53953c28ab55df1fde` |
| `audio/owner-mp3/tb561d47a7e - Райские цветы.mp3` | 4395256 | `462e319ea4b0e0ac99a69565d510c212d9d37143ca22c02b0eedb9b886d3f33a` |
| `audio/owner-mp3/tfdf4b3e57a - Буду твоим пёсиком.mp3` | 6567190 | `8e07797424c132969dddce32845177f4bd7705330153ad27526880ab6a88e46e` |
| `bin/konchelga_native_register-2984b976.dll` | 159232 | `2984b9762245170974b5e6409ed570a6b014adc91e2e52d5e122d2616ecd38c3` |
| `bin/konchelga_probe-2b142bda-session23.dll` | 153600 | `2b142bda76c929b5595387771359bad14dde926ffd50e945b38dc93916104edc` |
| `found/NOT_FOUND.txt` | 667 | `6e5818f7f8d4ee22fcf9ce599c2e832f48ba35743f3ea120d1ca8108d753880d` |
| `icons/icon-poshlaya-molly.png` | 38595 | `21e1e254a0c84a9e2c62fdb8ce552e3342bc51c8c093f5fc59f72d67bc5a80d6` |
| `icons/radio_konchelga_fm.png` | 14421 | `5a15e4cc3443fa1e757799107188b04ed0ad08445f6f3ab3bb0f7c648044228d` |
| `logs/bbc-loader.log` | 1268 | `b961d80d019368cbf0aab3c972e749e2b47cfb36ff6a8383ac0d0de59da3de2a` |
| `logs/bbc-mods.log` | 6363 | `6c09802a988c47aed062c18a555a9e6b7ca272cb4995e5967b7acd7c3fe537f5` |
| `logs/CONTROL_RUN_PENDING.txt` | 412 | `9b4b4c86a20906d0306da7e777ec5a814fa021457c7c112ede119f19aa2c9000` |
| `logs/custom-radio.log` | 5359 | `df94a024d2a775389eb6b74117425d6c0d5a9b1ab4173aef07d327ab57899479` |
| `logs/install-v0.5.0.log` | 1590 | `1d5ebc9e13dca7821983c36a252340a4931c80667722003b63ad7ee3c68c8b97` |
| `logs/konchelga-probe-before-session24.log` | 5966 | `e990404c5dec24819cdc3c7b46c06090e1b84efd29b2520c02d44d5dae699881` |
| `logs/konchelga-probe-dryrun.log` | 6099 | `488850c3e8981b7eea24b64fd163773075818643b98d974955bf1a6c2f72af8d` |
| `logs/konchelga-probe-live-empty.log` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `logs/konchelga-probe-register-list.log` | 5898 | `95e71b7dc0cf4857e99fb51c17c07669667b3e80565c37ebcf0a88b630b0c1be` |
| `logs/konchelga-probe-runE2-v05.log` | 8281 | `d6a0addb1449e20eb66ea046337104a13812a4f76567b0090f70e1ef591628e8` |
| `logs/konchelga-probe-runE2.log` | 4140 | `0f0800947dc54c0fe63d0d01b0c096a25747b0f075a1c2728334112bc02ac0e0` |
| `logs/konchelga-probe-runtime-register-hang.log` | 5054 | `71ec6e36aea6c3fa61324f8571fb5b0655721c555a5b8067964c810e150ad452` |
| `logs/launcher.log` | 14185564 | `2e61774ddb4832a1fa8546dfa215129619677ac74533f6c133e114cbdd444ccf` |
| `logs/vicerpf-mod-list.txt` | 62 | `60b266c1ee83f50d51fdf8b672754cf3f007b58e05189dc460188da7daf19491` |
| `logs/vicerpf-mod-reads-all.txt` | 27248 | `15c29631a1c581a88c5695be2f90eb8fbf84bd21fc7e0ad090feec07f10f8871` |
| `logs/vicerpf_mods-current.log` | 88495 | `163b5a7f68e09ba7b06a074ccf9dc6171f59604e17b7e7debd27a1cf4df81b7c` |
| `logs/vicerpf_mods-runA.log` | 46167 | `b358743b2ae79c61051d0504e0d93b62b12dd9273741b82f01bf831b31d84b50` |
| `logs/vicerpf_mods-runB.log` | 46100 | `0b3a7cf126fc603bcf3bf05e03b833c972898dcbb2e743b650ac743ce4898fe9` |
| `logs/vicerpf_mods-runC.log` | 46781 | `b805eebfc949cfe63cf6705121c913722a4288dd6157e37d77f9a70a9d74099d` |
| `logs/vicerpf_mods-runD.log` | 88424 | `c54e14051eec8b3528c2f591f4179b3f735547a906eb542551617b4b06b8d3ea` |
| `logs/vicerpf_mods-runE.log` | 88357 | `fe296a1532f3d3ad8e13c96f48b1f8e93038173c4a605fd126c9c95c739de72d` |
| `metadata/audio-toc-original.jsonl` | 35115 | `80e1e1618ea137d5446e55a9368257a120baf0beb890982c857683c4259f7f5e` |
| `metadata/audio-toc-rebuilt-mod.jsonl` | 35383 | `c6e76fdb3c49a4a7e6b939340f389f5ebe54a129fa8259cb7d59b8241f23723f` |
| `metadata/core.metadata.rpf-toc.jsonl` | 20487 | `a0c51468892c550a9ad94e2a87c1cae333fcc2f80271da71f385e1e3d2eeb856` |
| `metadata/global.zldbmt-fragment.json` | 168 | `0d5130c8742c700d4ff61d451c3372d7dcd10db0a573b2c7039dfe62a0de7cea` |
| `metadata/global.zldbmt-full.json` | 2853244 | `4ef12715333157c0f57da947b9305fd07568c6dffe097ff55e36d3ea177e6681` |
| `metadata/levels.rpf-audio-subtree-toc.jsonl` | 1542 | `15a1e6e3ffcf0099f3745c1866971c3d8b038c0874cf650c28f19a7e7b4e1149` |
| `metadata/radio-stations-search.json` | 3281 | `a6617f7bde2a29f7c9657c6f76b161669be4f1982a878e21f6b7845c406a37c0` |
| `metadata/radio_stations_name_search.txt` | 1599 | `9f1f0b81a2d7c48a6fddcdd79cd62cebe777a6fb5a2e3321873379f368c7620b` |
| `metadata/radioschedule.zmt.xml` | 14555032 | `4543ea464a7c375fd2c90fb6153ff44e668313973a2ab542bd0a4ff8de6b549e` |
| `metadata/radiostationmetadata-original.xml` | 5828 | `e2da0e9b0d00fcc2b1cf5c0afc273c928183b5fbef9bb1e76995478f4fe838ba` |
| `metadata/radiostationmetadata-patched.xml` | 6089 | `aa344a6607bd85431d71cb4498f74a2940026fb824dad5eae95eb52b20bb0ccd` |
| `metadata/radiostationmetadata.zmt.patch.json` | 292 | `3dc8fe3d3d702aa1dcdffc1a5ec1f2c11f75f7388f9937432fe9ae7af8f809e1` |
| `metadata/registry-decode.json` | 68656 | `008889779329966cd861ba3bc0aab998ffe930b7ccf84af21509f034414d3c45` |
| `resources/banksizes-85428c98e5b4a8a6-original.bin` | 399540 | `bacbfd62d30ee136e0ce3d3bffeb14cc68379eaeb399da38c3716ab8c510c5e4` |
| `resources/banksizes-85428c98e5b4a8a6-patched.bin` | 399588 | `a1dd1faed9eb94cc6e7b04dd0f5f1b0a6b5d8f7718de996e545a6e8de1b9472c` |
| `resources/core.radiostation.konchelga_fm.rpf` | 7213184 | `fd043a7a95b3a855467e70b3e1cb1e98b4abf798c58792418edaac2397475c38` |
| `resources/music_common-base.dat86.rel` | 11030779 | `2400fd0e19b1638d4762c53d0869b1c071c1356586077810979b19f81862ae08` |
| `resources/music_v05.dat86.rel` | 11031463 | `049dc7c85209fccc08f288a778f488a6a4f3e95fce75a6654463238fa3ddcf3b` |
| `resources/packlist_rel-original.txt` | 3169 | `2d39123d7ec9b01da15bfb958fbaf99132ed795122ef594db9b6f198fb77067c` |
| `resources/packlist_rel-patched.txt` | 3201 | `7b6fd7915237cb6be31c85c4e21a3f444f6e0ec180ffda64decd7cea3aca98ae` |
| `resources/sounds_common-base.dat166.rel` | 15574463 | `6ee6638ac7f5b1ad308a6f6971500434b1f03272a02cf14daa3efe2ebd236a7d` |
| `resources/sounds_common-rebuilt.dat166.rel` | 15574545 | `85f36cfbaf72d1e576cee9d3cf06403bb272f8e44327aa870b0552e12e5bceac` |

## 7. What we need from the reviewer

1. Confirm or refute the ID encoding (`0x00200000 | 0-based row`) and the derived `0x00217FAE`.
2. Is there a static `RADIO_STATIONS_01/02` resource we missed, or a documented way to make the
   copy-on-write list patch permanent in data? The in-memory approach must stay diagnostic.
3. Find a concrete reason why the game would reject `0x00217FAE` if the control run fails;
   do not suggest stock-station replacement, schedule edits or an external player.

Repository: <https://github.com/jeffreyfortnight/SIX-MOD-MASTER> (branch `main`).
