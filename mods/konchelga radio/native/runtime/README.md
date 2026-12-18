# KONCHELGA FM native station registration

This DLL registers our authored `radio_konchelga_fm` station through the game's own
`audRadioStation` constructor. It is **not** a WASAPI player and does not decode or output
audio outside the game: our AWC banks stay inside the game's audio-config graph.

Why it exists: data-only registration failed. The game creates stations from a separate
`RADIO_STATIONS_01/02` list (`RegisterRadioList`, RVA `0x01984310`). The runtime dump proved
that list holds **packed external-reference row indices**, not joaat hashes: stock Flash FM
is ext row `0x263D` and the first list ID is exactly `0x0020263D`; the next nine IDs likewise
resolve to class-16 station rows. Our v0.5.0 station owns ext row `98222 = 0x17FAE`.

What it does now (no memory scan, no manual constructor):

- in `DllMain`, registers `LdrRegisterDllNotification` and waits for the title image;
- detours `RegisterRadioList` (RVA `0x01984310`) before the game entry point;
- before the original function iterates the list, appends `0x00017FAE` at `list+8+141*4`
  and increments the u8 count at `list+5` from 141 to 142;
- the game's **own** `RegisterRadioList` then resolves that row to our class-16 object,
  calls its own constructor and adds the station to the manager;
- logs `list patch: OK ...` plus the existing read-only probe state to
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
memory from the loader notification and stalled the title on a black screen twice. The bounded
dry-run (`ed716c92…f32746`) loaded normally but exhausted its 256 MiB budget without finding a
contiguous resource — the resource is not kept in memory as one blob. The current build drops
the scan entirely and patches the already-located runtime list in place.
Expected build SHA-256 (18.12.2026): `2b142bda76c929b5595387771359bad14dde926ffd50e945b38dc93916104edc`.

## Verification gate

Launch the game once with the installed mod and this DLL. Require all of:

1. `list patch: OK appended ID=0x00017fae at index 141; count 141 -> 142` in the log;
2. `konchelga_station=true` and `STATION MATCH` with `WheelPosition=24000`;
3. KONCHELGA FM visible in the wheel;
4. tuning it plays our two owner tracks through the game's audio engine, with native
   distance/vehicle behaviour.

If step 1 fails, the log says which lookup failed; do not replace this with a WASAPI fallback.
Remove the DLL after capturing evidence if a permanent data-only fix is found.
