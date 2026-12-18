# KONCHELGA FM — native station candidate

**Status: run E2 read-only probe isolated a registration gate; v0.5.0 fixes it offline and
awaits one owner launch.** The probe found the wheel UI item at index 24
(`GetRadioStationUiData(0xEC536D31)` succeeded), but no `audRadioStation` slot with
`NameHash == 0xEC536D31` (`m_TotalStations=141`, `m_NumWheelStations=22`). Every stock
class-16 station has a `(hash, 4)` row in the schema-86 external reference table; our
appended station did not. `tools/fix_registration.py` inserts exactly that one row
and stages v0.5.0 (`music_common` sha256 `049dc7c8…3ddcf3b`); `VODKA/mods` now holds
"Konchelga FM native demo" v0.5.0 and the read-only probe for one verification launch.
Native wheel enumeration, bank acceptance and playback remain **not tested in game**.
Read [RESEARCH.md](RESEARCH.md), [AUTHORING.md](AUTHORING.md) and
[round3-result/REPORT.md](round3-result/REPORT.md) before running anything. The icon field is
strongly decoded. The object-graph writer builds and reads back a KONCHELGA graph against
the real named base resources from two real AWC banks (`tools/make_awc.py`); v0.4.0 added a
nonzero wheel position (class-16 `+0x0C`, 24000) and the missing title/artist CText labels.
Run E also revealed that the bbc-mods `xinput1_4.dll` loader stopped arming after
`vicerpf_mods.dll` was installed, so `custom_radio.bbc_mod_init` no longer runs; the read-only
probe in `probe/` does not depend on bbc-mods.
This folder therefore has no installable `vicerpf-mod.json`; the `.example` file cannot be
consumed accidentally by `vicerpf mod install`.

No existing station or track is replaced, renamed, retuned, or used as an audio
output. No WASAPI/DSP fallback is included. No game-derived binary is included.

## Contents

```text
native/
  station.json                         original station/track configuration
  RESEARCH.md                          verified facts, source evidence, hypotheses
  TEST_PLAN.md                         round-one in-game/rollback checklist
  AUTHORING.md                         round-two object-graph writer status and commands
  AUTHORING_TEST_PLAN.md               round-two gated G0-G10 acceptance plan
  round3-result/                       round-three report, staging tool, patches, browser workbench
  probe/                               read-only runtime probe source and build/run notes
  konchelga.json                       round-two manifest for the two owner demo tracks
  templates/
    radiostationmetadata.zmt.patch.json additive wheel-record template
    global.zldbmt.json                 one American label
    vicerpf-mod.json.example           intentionally non-installable manifest
    native-audio-gates.example.json    evidence checklist, not proof
  tools/native_radio.py                round-one hashes, schedule analysis, Opus validation
  tools/native_author.py               schema-86/166 append writer and read-back; now writes the station's root external row
  tools/test_native_author.py          generated-fixture tests (station registration included)
  tools/fix_registration.py            v0.4.0 -> v0.5.0 one-row registration fix and verifier
  tools/make_awc.py                    Ogg Opus -> streamed music AWC bank builder
  audio/                               generated AWC banks (owner audio; ignored by git)
  evidence/g0-corpus.json              round-two corpus/source pin and integrity result
  evidence/authoring-real-base-probe.json  real-base mechanics probe result
  evidence/authoring-demo-build.json   session 12 demo build, pack and install evidence
  evidence/round3-e0-verification.json session 17 offline E0 staging verification
  evidence/registration-fix-e2.json    session 19 probe diagnosis and v0.5.0 offline gates
  integration/                       PROJECT_STATE and CHANGELOG append snippets
  dist/                                generated locally; ignored
```

## Quick local reproduction

Open PowerShell at the repository root and set these paths once. Adjust only the
vicerpf executable variable if your pinned tool is elsewhere.

```powershell
$Repo   = "C:\unreal_project\SIX MOD MASTER"
$Game   = "C:\unreal_project\jeff_alpha_project"  # READ ONLY
$Vodka  = "C:\unreal_project\VODKA"
$Mods   = Join-Path $Vodka "mods"
$Native = Join-Path $Repo "mods\konchelga radio\native"
$Refs   = Join-Path $Repo "mods\konchelga radio\external-native-radio"
$Work   = Join-Path $Repo "work\konchelga-native"
$GameAssets = Join-Path $Work "game-assets"
$ViceRpf = Join-Path $Repo "tools\bin\vicerpf\vicerpf-v0.4.0-windows-x64\vicerpf.exe"
Set-Location $Native
& $ViceRpf --version
python --version
```

### 1. Compute deterministic identifiers

```powershell
python tools\native_radio.py self-test
python tools\native_radio.py hashes
python tools\native_radio.py verify-opus `
  (Join-Path $Refs "assets\neon-drift-demo.opus") `
  (Join-Path $Refs "assets\midnight-coast-demo.opus")
```

The self-test checks three joaat vectors, four MurmurHash3 vectors, and the Vault
endianness proof against independent vicerpf source constants; it must print
`"ok": true`. Expected station hash: `0xEC536D31`. Both tracks must report
`valid_native_source: true`. The hashes command also prints each track's full
joaat and low-29-bit AWC stream ID, plus the icon's numeric name64 and the exact
little-endian value for `_0xC458D70E`.

If a track must be re-encoded from our original source, use:

```powershell
ffmpeg -i "INPUT.ogg" -ar 48000 -ac 2 -c:a libopus -b:a 128k `
  -frame_duration 20 -application audio "OUTPUT.opus"
python tools\native_radio.py verify-opus "OUTPUT.opus"
```

### 2. Analyze the temporary reference files

This reads but never changes the reference files. It produces a JSON report with
start/marker pairing, schedule-ID candidates, sample-AWC correlations, metadata
labels, and the Vault icon assertion.

```powershell
New-Item -ItemType Directory -Force $Work | Out-Null
python tools\native_radio.py analyze `
  --schedule (Join-Path $GameAssets "converted\metadata\radioschedule.zmt.xml") `
  --metadata (Join-Path $GameAssets "converted\metadata\radiostationmetadata.zmt.xml") `
  --labels   (Join-Path $GameAssets "converted\metadata\global.zldbmt.json") `
  --names    (Join-Path $GameAssets "raw\vicerpf-names.txt") `
  --sample-awc-dir (Join-Path $GameAssets "raw\station-pack\audio.rpf\sfx\core.radiostation.the_chamber_unlockables.rpf") `
  --out      (Join-Path $Work "schedule-evidence.json")
```

The temporary game-derived assets have been removed from git after integration, but a local copy is kept in `work/konchelga-native/game-assets/` (gitignored) so this command can be reproduced on the owner's machine. A saved hashes/names-only report is committed in `evidence/schedule-evidence.json`.

Do not add a schedule item from intuition. Read `sample_awc_correlations` and
`limits` in the report. The native authority to resolve next is the audio-config
station/category/track/sound graph, not just this generated-looking timeline.

Optional independent read-only cross-check with the public radio simulator:

```powershell
RadioSim.exe --game $Game --rescan --export (Join-Path $Work "radiosim-schedule.json")
```

That export is research evidence, not a writable mod format.

### 3. Generate the non-installable candidate tree

```powershell
python tools\native_radio.py prepare `
  --game $Game `
  --icon (Join-Path $Refs "assets\konchelga-fm-icon.png") `
  --out  (Join-Path $Native "dist\konchelga-fm-native-research")
```

For the station-logo experiment, make a 256×256 original PNG first (the native
logo survey found 256×256 textures), then pass that file to `prepare`:

```powershell
ffmpeg -i (Join-Path $Refs "assets\konchelga-fm-icon.png") `
  -vf "scale=256:256:flags=lanczos" -frames:v 1 (Join-Path $Work "radio_konchelga_fm.png")
```

The generated metadata patch is additive. The JSON text-table fragment merges
one label. The example manifest also shows the intended own-audio-pack path,
but that RPF is **not generated**: there is not yet a verified native config or
mount rule that would make it a station.

## Exact vicerpf build / verify / install commands — gated

**Do not run these against the research output.** They are the exact commands to
use only after a native-audio implementation has supplied the missing files and
all offline gates in `TEST_PLAN.md` pass. At that point `$Package` must be a new
folder containing the complete additive file set, not an existing station pack.

```powershell
$Package = Join-Path $Native "dist\konchelga-fm-native-complete"
$Packed  = Join-Path $Work "packed-rpf"

# Writes the manifest from actual files in the complete folder.
& $ViceRpf mod init $Package `
  --name "konchelga-fm-native" `
  --version "0.1.0" `
  --author "Konchelga Radio" `
  --description "Adds KONCHELGA FM without changing stock stations or tracks" `
  --game $Game

# Offline validation; no game file or installed mod is changed.
& $ViceRpf mod check $Game $Package --mods $Mods
& $ViceRpf mod pack $Game $Package --out $Packed
& $ViceRpf verify $Packed --deep

# All-or-nothing install into VODKA's mod area, never the game folder.
& $ViceRpf mod install $Game $Package --mods $Mods
& $ViceRpf mod list --mods $Mods --game $Game

# After launch: inspect actual loader reads, including unchanged entries if needed.
& $ViceRpf mod reads $Game --mods $Mods --all
```

If `mod check` says an entry is unknown, an archive cannot accept an added file,
or a bank loaded whole would change size, stop. A successful archive rebuild is
not proof that the radio manager recognizes the new objects.

## Rollback

Close the game first:

```powershell
& $ViceRpf mod uninstall $Game "konchelga-fm-native" --mods $Mods
& $ViceRpf mod list --mods $Mods --game $Game
```

This removes only KONCHELGA FM and rebuilds affected archives from the remaining
mods. Do not delete other packages or uninstall every mod. Follow the read-back
and in-game checks in `TEST_PLAN.md`.

## Repository state updates

After reviewing the integration, append the supplied session notes once (do not
append them repeatedly):

```powershell
Get-Content (Join-Path $Native "integration\PROJECT_STATE.append.md") | Add-Content (Join-Path $Repo "PROJECT_STATE.md")
Get-Content (Join-Path $Native "integration\CHANGELOG.append.md") | Add-Content (Join-Path $Repo "CHANGELOG.md")
```

## Source boundaries

- File evidence: the owner's temporary converted XML/JSON and sample pack names.
- Code/doc evidence: vicerpf 0.4.0 CLI/hash/mod source; RadioSim audio-config,
  AWC, and logo readers; gta6-explorer radio catalog validation; bbc-mods native
  UI registration layout.
- Hypotheses: schedule ID ownership, full schedule-to-sound mapping until the
  analyzer finds independent correlations, minimal music-only rule behaviour,
  new-pack mounting, all in-game behaviour.

Third-party tools remain external references; none is vendored here. After the
result is integrated, remove the temporary `game-assets/` directory as described
in `TEST_PLAN.md`.
