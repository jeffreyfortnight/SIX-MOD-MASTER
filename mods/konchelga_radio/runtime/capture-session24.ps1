# Read-only log capture for the session 24 control run.
# Run AFTER the owner has launched the game, heard both tracks and closed it.
# Nothing in the game folder is changed; output goes to work/session24/logs.
param(
    [string] $OutDir = "C:\unreal_project\SIX MOD MASTER\work\session24\logs"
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
    @{ Src = "$logs\launcher.log"; Name = "launcher.log" },
    @{ Src = "$logs\bbc-loader.log"; Name = "bbc-loader.log" },
    @{ Src = "$logs\bbc-mods.log"; Name = "bbc-mods.log" },
    @{ Src = "$logs\custom-radio.log"; Name = "custom-radio.log" }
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

& $vicerpf --exe "$game\game_scarlett_master.exe" --layer vodka mod list --mods $mods 2>&1 |
    Out-File -FilePath (Join-Path $OutDir "vicerpf-mod-list.txt") -Encoding utf8
& $vicerpf --exe "$game\game_scarlett_master.exe" --layer vodka mod reads $game --mods $mods --all 2>&1 |
    Out-File -FilePath (Join-Path $OutDir "vicerpf-mod-reads-all.txt") -Encoding utf8

$ds = $env:VICTORY_DSTORAGE_LOG
if ($ds -and (Test-Path $ds)) {
    & $vicerpf --exe "$game\game_scarlett_master.exe" --layer vodka mod reads $game --mods $mods --all --dstorage $ds 2>&1 |
        Out-File -FilePath (Join-Path $OutDir "vicerpf-mod-reads-dstorage.txt") -Encoding utf8
} else {
    "DirectStorage log not available (VICTORY_DSTORAGE_LOG unset or file missing)" |
        Out-File -FilePath (Join-Path $OutDir "vicerpf-mod-reads-dstorage.txt") -Encoding utf8
}

$summary | Out-File -FilePath (Join-Path $OutDir "MANIFEST.tsv") -Encoding utf8
Write-Output "Captured to $OutDir"
Get-Content (Join-Path $OutDir "MANIFEST.tsv")
