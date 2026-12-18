# Read-only log capture for session 28, single numbered diagnostic run (not a fix).
# Run AFTER the owner has completed the one in-game pass and closed the game.
param(
    [string] $OutDir = "C:\unreal_project\SIX MOD MASTER\work\session28\control-run-logs"
)

$ErrorActionPreference = "Continue"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$logs = "C:\unreal_project\VODKA\logs"
$mods = "C:\unreal_project\VODKA\mods"
$game = "C:\unreal_project\jeff_alpha_project"
$vicerpf = "C:\unreal_project\SIX MOD MASTER\work\vicerpf-src\target\release\vicerpf.exe"

$files = @(
    @{ Src = "$logs\konchelga-probe.log"; Name = "konchelga-probe.log" },
    @{ Src = "$mods\vicerpf_mods.log"; Name = "vicerpf_mods.log" },
    @{ Src = "$logs\launcher.log"; Name = "launcher.log" }
)
$summary = @()
foreach ($f in $files) {
    if (Test-Path $f.Src) {
        $dst = Join-Path $OutDir $f.Name
        Copy-Item -LiteralPath $f.Src -Destination $dst -Force
        $hash = (Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash.ToLowerInvariant()
        $summary += "{0}`t{1}`t{2}" -f $f.Name, (Get-Item $dst).Length, $hash
    } else {
        $summary += "{0}`tMISSING`t" -f $f.Name
    }
}

# AWC data reads inside our nested radio pack region (base 0x6A5566000 in v0.8.0+):
# offsets above base+0xA000 are track data, not the pack header.
if (Test-Path "$mods\vicerpf_mods.log") {
    Select-String -LiteralPath "$mods\vicerpf_mods.log" -Pattern 'audio\.rpf 0x6A55[0-9A-F]{5}' |
        ForEach-Object { $_.Line } |
        Out-File -FilePath (Join-Path $OutDir "pack-region-reads.txt") -Encoding utf8
}

& $vicerpf --exe "$game\game_scarlett_master.exe" --layer vodka mod list --mods $mods 2>&1 |
    Out-File -FilePath (Join-Path $OutDir "vicerpf-mod-list.txt") -Encoding utf8
& $vicerpf --exe "$game\game_scarlett_master.exe" --layer vodka mod reads $game --mods $mods --all 2>&1 |
    Out-File -FilePath (Join-Path $OutDir "vicerpf-mod-reads-all.txt") -Encoding utf8

$summary | Out-File -FilePath (Join-Path $OutDir "MANIFEST.tsv") -Encoding utf8
Write-Output "Captured to $OutDir"
Get-Content (Join-Path $OutDir "MANIFEST.tsv")
