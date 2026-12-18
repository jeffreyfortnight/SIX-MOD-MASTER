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
