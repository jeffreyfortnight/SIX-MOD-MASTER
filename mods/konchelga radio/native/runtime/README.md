# KONCHELGA FM native station registration

This DLL registers our authored `radio_konchelga_fm` station through the game's own
`audRadioStation` constructor. It is **not** a WASAPI player and does not decode or output
audio outside the game: our AWC banks stay inside the game's audio-config graph.

## Evidence for the ID (session 24)

Data-only registration failed. The game creates stations from a separate
`RADIO_STATIONS_01/02` list (`RegisterRadioList`, RVA `0x01984310`). The runtime dump
(`work/backup/konchelga-probe-register-list.log`) has 141 IDs. Offline decoding against the
installed v0.5.0 `music_common.dat86.rel`
(`native/evidence/registry-decode.json`, `native/tools/decode_registry.py`) proved:

- the format is `0x00200000 | external row index` (row **0-based**), not `(bank<<24)|row`
  and not joaat: shifts 16/20/21 resolve **141/141** to class-16 stations, 1-based resolves
  136/141, shift 24 resolves 0/141;
- the raw list header bytes are `0e aa aa aa aa 8d 00 00 3d 26 20 00 44 26 20 00`
  (count 141 at `+5`, first ID `0x0020263d` at `+8`);
- our station owns external row `98222 = 0x17FAE`, so its ID is `0x00217FAE`;
- `list=0x10ded7b4c` lies **outside** the game image (`base 0x7fffc5630000`,
  `SizeOfImage 0xb06d000`), so this is a heap allocation, not a static resource in the exe;
  a search for a `RADIO_STATIONS_*` resource found nothing (`evidence/radio-stations-search.json`).

## What the DLL does now

- in `DllMain`, registers `LdrRegisterDllNotification` and waits for the title image;
- detours `RegisterRadioList` (RVA `0x01984310`) before the game entry point;
- logs `list info:` with `list_ptr`, `game_base`, `inside_image`, raw header bytes and the
  `VirtualQuery` region (capacity is reported as unknown);
- verifies **all 141 IDs** against the offline-dumped, class-16-verified array before doing
  anything; any foreign list (including `RADIO_STATIONS_02`) is skipped with a logged reason;
- allocates a private copy with `VirtualAlloc` (`header + 142 entries`), copies the original
  bytes, appends `0x00217FAE`, increments the count **in the copy only**, and passes the copy
  to the original function. The original list resource is never written, so an unknown
  capacity can no longer be overrun;
- the game's own `RegisterRadioList` then creates the station and adds it to the manager;
- keeps the read-only probe logs (`m_TotalStations`, `STATION MATCH`, UI table,
  `GetRadioStationUiData`) in `C:\unreal_project\VODKA\logs\konchelga-probe.log`;
  never writes to game files.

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

Rust 1.98 MSVC; **4/4 tests OK** (copy-on-write, guard, both stub tests).
SHA-256 of the DLL built and installed on 18.12.2026 (session 24):
`2984b9762245170974b5e6409ed570a6b014adc91e2e52d5e122d2616ecd38c3`.

**Incident history.** The first build (`a8f53492…cb1bb8`) scanned about 25 GB of committed
memory from `DllMain` and stalled the title on a black screen twice. The bounded dry-run
(`ed716c92…f32746`) loaded normally but exhausted its 256 MiB budget without finding a
contiguous resource. Session 23's in-place patch (`2b142bda…04edc`) fixed the ID prefix
question but wrote past an unknown list capacity; session 24 replaces that write with a
copy-on-write buffer and verifies the list with the decoded ID array.

## Verification gate

Launch the game once with the installed mod and this DLL. Require all of:

1. `list info: list_ptr=… game_base=… inside_image=false … capacity=unknown`;
2. `list patch: OK appended ID=0x00217fae at index 141; count 141 -> 142; buffer=… copied=568 bytes; original list at … untouched`;
3. `RegisterRadioList #1: original returned; list_used=… replaced=true`;
4. `post#1: m_TotalStations=142`, `konchelga_station=true`, `STATION MATCH` with `WheelPosition=24000`;
5. KONCHELGA FM visible in the wheel, and tuning it plays our two owner tracks through the
   game's audio engine with native distance/vehicle behaviour.

If a `SKIP` or `FAILED` line appears, the log says which guard rejected the list; stop and
report it. Do not replace this with a WASAPI fallback. Remove the DLL after capturing
evidence if a permanent data-only fix is found.
