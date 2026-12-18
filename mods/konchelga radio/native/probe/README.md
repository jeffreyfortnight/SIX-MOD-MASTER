# KONCHELGA FM read-only runtime probe

Small DllMain-only plugin DLL for VODKA's `mods\*.dll` loader. It exists because VODKA v0.7.7
loads mod DLLs with `LoadLibraryW` only (no `bbc_mod_init` call), and the bbc-mods
`xinput1_4.dll` title hook no longer fires once `vicerpf_mods.dll` has patched the title entry
bytes first. The probe therefore self-initializes from `DllMain`.

What it does:

- in `DllMain`, checks for an already-mapped title image (`GetModuleHandleW(NULL)` ->
  `game_scarlett_master.exe` -> `VirtualQuery` scan for a PE32+ image >= `0x0A000000`); VODKA loads
  mods before mapping the title, so normally it registers `LdrRegisterDllNotification` (resolved from
  `ntdll.dll`, same mechanism as `vicerpf_mods.dll`) and waits for the title image load notification;
- once the title image is mapped, installs one in-memory detour on `InitStations`
  (RVA `0x01DFF060`, verified 14 stock bytes) before the game entry point runs;
- also installs a second detour on `audRadioStationManager::RegisterRadioList`
  (RVA `0x0198_4310`, verified 16 stock bytes) before the game entry point runs;
- for every `RegisterRadioList(manager, list)` call it logs `list+5` (station count) and all
  `list[8 + 4*i]` station hashes, plus whether `0xEC536D31` is in that list — this is the
  registry the game actually uses to create `audRadioStation` objects;
- calls the originals and logs to `C:\unreal_project\VODKA\logs\konchelga-probe.log`:
  - `m_TotalStations` (`+0x840`) and `m_NumWheelStations` (`+0x964`) before/after;
  - every station whose `m_Settings->NameHash == 0xEC536D31` (with `WheelPosition`, flags,
    visibility), plus visible station count and max visible wheel position;
  - `m_UIStations` table pointer, count/capacity and every UI item (looking for
    `0xEC536D31`);
  - a read-only `GetRadioStationUiData(0xEC536D31, &out[24])` call after the original.

It writes no game file, archive, data resource or audio, and has no gameplay or playback code.

## Build and test

```powershell
$Native = "C:\unreal_project\SIX MOD MASTER\mods\konchelga radio\native"
$Work   = "C:\unreal_project\SIX MOD MASTER\work\probe"
New-Item -ItemType Directory -Force $Work | Out-Null
rustc --edition=2021 --crate-type cdylib -O -C panic=abort `
  -o "$Work\konchelga_probe.dll" "$Native\probe\konchelga_probe.rs"
rustc --edition=2021 --test "$Native\probe\konchelga_probe.rs" -o "$Work\probe_tests.exe"
& "$Work\probe_tests.exe"
```

Copy the DLL to `C:\unreal_project\VODKA\mods\konchelga_probe.dll` (never into the game
folder), launch the game once, then read `C:\unreal_project\VODKA\logs\konchelga-probe.log`.
Remove `konchelga_probe.dll` from `VODKA\mods` after collecting the log.

## Session 28 diagnostic build — `konchelga_diag.rs`

`konchelga_diag.rs` is the **same read-only probe plus the session 24 copy-on-write station-list
patch**. The patch is required: without it our station is not in `g_RadioStationManager`, so there
is no `audRadioStation` object to dump. All three exact byte-signature checks (`InitStations` 14 B,
`RegisterRadioList` 16 B, `GetRadioStationUiData` 7 B) and the 141-ID list guard are unchanged;
the original list is never written. The new code only reads memory.

After `InitStations` it logs `INITIAL` full `0x660`-byte hex dumps of our station (`0xEC536D31`)
and the Flash FM control (`0x89290E4E`), validates every aligned qword as a readable pointer with
`VirtualQuery`, and reads 24 bytes of each target. Then a read-only thread logs the same two
objects every 2 s for 90 s, with change detection and pointer traces on change. Known hashes are
labelled (our tracklist `0xF1BFFD1`, tracks `0x29C9079D`/`0x8F405242`, waves `0x1DA1805C`/
`0x177C8C51`, containers `0xCD340973`/`0x7CA79C8F`, Flash FM `0x819ECF49`/`0x4FA36BB9`).

**No speculative stream hook.** A Capstone pass over the station constructor (RVA `0x01984410`)
and its base (`0x01984660`) found no stored vtable (`mov qword ptr [rcx], 0`), so a vtable-derived
track-selection method has no confirmed signature. The optional hook was deliberately not armed.

Build and test:

```powershell
$Src = "C:\unreal_project\SIX MOD MASTER\mods\konchelga radio\native\probe\konchelga_diag.rs"
$Out = "C:\unreal_project\SIX MOD MASTER\work\session28\bin"
rustc --edition=2021 --test $Src -o "$Out\diag_tests.exe"; & "$Out\diag_tests.exe"
rustc --edition=2021 --crate-type cdylib -O -C panic=abort -o "$Out\konchelga_probe.dll" $Src
```

6/6 tests OK (Rust 1.98 MSVC). SHA-256 of the diagnostic DLL built and installed on
18.12.2026 (session 28):
`1ad11875d748a5909f315bc9f972e2a1b9c516f15a630247cc2e8278e0ca5544`.
The previous DLL `2984b976…38c3` and the previous log are in `work/backup/`. Capture after the
single numbered run with `native/runtime/capture-session28.ps1`.
