# KONCHELGA FM native station registration

This DLL registers our authored `radio_konchelga_fm` station through the game's own
`audRadioStation` constructor. It is **not** a WASAPI player and does not decode or output
audio outside the game: our AWC banks stay inside the game's audio-config graph.

Why it exists: data-only registration failed. The game creates stations from a separate
`RADIO_STATIONS_01/02` list (`RegisterRadioList`, RVA `0x01984310`). Our class-16 object and
its external row are loaded, but that list still has 141 stock IDs only (runtime probe,
18.12.2026). Until the offline resource behind that list is found, this DLL adds one native
station object at runtime using the same game functions the stock path uses.

What it does:

- in `DllMain`, registers `LdrRegisterDllNotification` and waits for the title image;
- detours `InitStations` (RVA `0x01DFF060`) and `RegisterRadioList` (RVA `0x01984310`)
  before the game entry point; logs the same read-only state as `native/probe/`;
- after the original `RegisterRadioList`, scans committed readable memory for the schema-86
  music resource signature (`0x045A88EA` + schema `86`), walks its index, and takes the
  loaded class-16 object with `NameHash == 0xEC536D31` and `WheelPosition == 24000`;
- allocates `0x660` with the game allocator (`RVA 0x04F97130`), calls the game's station
  constructor (`RVA 0x01984410`) with that real metadata pointer, appends the station to
  `g_RadioStationManager` (`+0x40`, count `+0x840`, wheel count `+0x964`, dirty `+0x978`);
- logs `native registration: OK ...` or the exact failure reason to
  `C:\unreal_project\VODKA\logs\konchelga-probe.log`; never writes to game files.

The DLL must be named `konchelga_probe.dll` in `C:\unreal_project\VODKA\mods` because VODKA
loads `mods\*.dll` with `LoadLibraryW` only. Keep the v0.5.0 data mod and `vicerpf_mods.dll`
installed; `custom_radio.on = 0`.

## Build

```powershell
$Src = "C:\unreal_project\SIX MOD MASTER\mods\konchelga radio\native\runtime\konchelga_native_register.rs"
$Out = "C:\unreal_project\SIX MOD MASTER\work\runtime-register"
New-Item -ItemType Directory -Force $Out | Out-Null
rustc --edition=2021 --crate-type cdylib -O -C panic=abort -o "$Out\konchelga_native_register.dll" $Src
rustc --edition=2021 --test $Src -o "$Out\register_tests.exe"
& "$Out\register_tests.exe"
```

**Incident and fix.** The first build (`a8f53492…cb1bb8`) scanned about 25 GB of committed
memory from the loader notification and stalled the title on a black screen twice; no constructor
was ever reached. The current build is bounded to private read/write regions up to 64 MiB each,
256 MiB total, and has `DO_REGISTER = false`: it only finds and logs the metadata pointer.
Expected build SHA-256 (18.12.2026): `ed716c929e7d3e97d8635baca53eac5459ebf2542656131aaceebfa186f32746`.
Only after a clean dry-run log may `DO_REGISTER` be switched to `true` and rebuilt.

## Verification gate

Launch the game once with the installed mod and this DLL. Require all of:

1. `native registration: OK ...` in the log;
2. `konchelga_station=true` and `STATION MATCH` with `WheelPosition=24000`;
3. KONCHELGA FM visible in the wheel;
4. tuning it plays our two owner tracks through the game's audio engine, with native
   distance/vehicle behaviour.

If step 1 fails, the log says which lookup failed; do not replace this with a WASAPI fallback.
Remove the DLL after capturing evidence if a permanent data-only fix is found.
