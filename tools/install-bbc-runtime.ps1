# Installs the third-party Custom Radio runtime (bbc-mods, GPL-3.0) into VODKA.
#
# Installs ONLY what Konchelga Radio needs (no other bbc-mods modules):
#   <VODKA>\xinput1_4.dll        loader (universal DLL loader, placed beside vodka.exe)
#   <VODKA>\bbc_mods.dll         payload (Mod Settings host)
#   <VODKA>\mods\custom_radio.dll  Custom Radio plugin (reads custom-radios\<Station>\*.ogg + icon.png)
#   <VODKA>\custom-radios\       docs + the bbc station editor (optional, ours is the studio)
#   <VODKA>\mods.ini             created/updated with "custom_radio.on = 1"
#
# Every file is verified against the SHA-256 from the release catalog.json.
# Source: https://github.com/fxceless/bbc-mods/releases/tag/v0.7.52
#
# NOTE: this script installs the STOCK release plugin. Konchelga Radio runs a patched custom_radio.dll
# (see "mods\konchelga radio\runtime\patches\README.md"): after re-running this script, rebuild and copy
# the patched plugin over <VODKA>\mods\custom_radio.dll again.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File tools\install-bbc-runtime.ps1
#   powershell -ExecutionPolicy Bypass -File tools\install-bbc-runtime.ps1 -DryRun
#   powershell -ExecutionPolicy Bypass -File tools\install-bbc-runtime.ps1 -Uninstall

param(
    [string]$VodkaDir = "C:\unreal_project\VODKA",
    [switch]$DryRun,
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$Version   = "0.7.52"
$ZipUrl    = "https://github.com/fxceless/bbc-mods/releases/download/v$Version/bbc-mods-universal-$Version.zip"
# Hashes from catalog.json of fxceless/bbc-mods v0.7.52 (checked 2026-12-18)
$ZipSha     = "4b8deaf7d89402823e4da7c3335fca6419c7800a62cc752d80e2bef33fea7176"
$LoaderSha  = "64098378020f31dc41067b7abd2858a6524dbbdc6a4b82fc3d6ee19457a80d4b"
$PayloadSha = "c939e09e66cd2a3254be34cad775d29939ee7db16b45e8867c8689d03b06a683"
$PluginSha  = "9a07772136a62680a8dc919c7dc33d31dcb3971be319ca08054f734322672362"

if (-not (Test-Path (Join-Path $VodkaDir "vodka.exe"))) {
    throw "vodka.exe not found in '$VodkaDir'. Pass -VodkaDir <path>."
}

if ($Uninstall) {
    $targets = @("xinput1_4.dll", "bbc_mods.dll", "mods\custom_radio.dll")
    foreach ($rel in $targets) {
        $p = Join-Path $VodkaDir $rel
        if (Test-Path $p) {
            if ($DryRun) { Write-Host "(dry run) would remove $p" }
            else { Remove-Item -LiteralPath $p -Force; Write-Host "removed $p" }
        }
    }
    Write-Host "custom-radios\ and mods.ini are left untouched (your stations stay)."
    exit 0
}

$repoRoot = Split-Path -Parent $PSScriptRoot
$work = Join-Path $repoRoot "work\downloads"
New-Item -ItemType Directory -Force -Path $work | Out-Null
$zip = Join-Path $work "bbc-mods-universal-$Version.zip"

if (-not (Test-Path $zip)) {
    Write-Host "Downloading $ZipUrl"
    Invoke-WebRequest -Uri $ZipUrl -OutFile $zip -UseBasicParsing
}
$actualZip = (Get-FileHash -Algorithm SHA256 $zip).Hash.ToLowerInvariant()
if ($actualZip -ne $ZipSha) {
    throw "SHA-256 mismatch for $zip. Expected $ZipSha, got $actualZip. Aborting."
}
Write-Host "ZIP SHA-256 OK ($Version)"

Add-Type -AssemblyName System.IO.Compression.FileSystem
$archive = [System.IO.Compression.ZipFile]::OpenRead($zip)

function Install-Entry {
    param([string]$EntryName, [string]$DestPath, [string]$ExpectedSha)
    $entry = $archive.GetEntry($EntryName)
    if (-not $entry) { throw "Entry '$EntryName' not found in zip" }
    $stream = $entry.Open()
    $ms = New-Object System.IO.MemoryStream
    $stream.CopyTo($ms)
    $stream.Close()
    $bytes = $ms.ToArray()
    $sha = [System.Security.Cryptography.SHA256]::Create().ComputeHash($bytes)
    $hex = ($sha | ForEach-Object { $_.ToString("x2") }) -join ""
    if ($ExpectedSha -and $hex -ne $ExpectedSha) {
        throw "SHA-256 mismatch for '$EntryName'. Expected $ExpectedSha, got $hex. Aborting."
    }
    if (-not $DryRun) {
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $DestPath) | Out-Null
        [System.IO.File]::WriteAllBytes($DestPath, $bytes)
    }
    Write-Host ("OK  {0} -> {1} ({2} bytes)" -f $EntryName, $DestPath, $bytes.Length)
}

Install-Entry "bin/xinput1_4.dll"        (Join-Path $VodkaDir "xinput1_4.dll")        $LoaderSha
Install-Entry "bin/bbc_mods.dll"         (Join-Path $VodkaDir "bbc_mods.dll")         $PayloadSha
Install-Entry "bin/mods/custom_radio.dll" (Join-Path $VodkaDir "mods\custom_radio.dll") $PluginSha

foreach ($doc in @("custom-radios/HOW-TO-ADD-MUSIC.txt", "custom-radios/Edit-Radio-Stations.cmd", "custom-radios/tools/radio-editor.ps1")) {
    $dest = Join-Path $VodkaDir ($doc -replace "/", "\")
    Install-Entry $doc $dest ""
}
$archive.Dispose()

$ini = Join-Path $VodkaDir "mods.ini"
if ($DryRun) {
    Write-Host "(dry run) mods.ini would ensure: custom_radio.on = 1 ($ini)"
} elseif (-not (Test-Path $ini)) {
    $content = "; BBC Mods settings (VODKA). 1 = on, 0 = off.`r`n; Installed for Konchelga Radio: only Custom Radio is enabled.`r`n; Other modules are not installed.`r`ncustom_radio.on = 1`r`n"
    Set-Content -LiteralPath $ini -Value $content -Encoding ASCII -NoNewline
    Write-Host "Created $ini (custom_radio.on = 1)"
} else {
    $text = Get-Content -Raw -LiteralPath $ini
    if ($text -match "(?m)^\s*custom_radio\.on\s*=") {
        $text = $text -replace "(?m)^\s*custom_radio\.on\s*=.*$", "custom_radio.on = 1"
    } else {
        $text = $text.TrimEnd() + "`r`ncustom_radio.on = 1`r`n"
    }
    Set-Content -LiteralPath $ini -Value $text -Encoding ASCII -NoNewline
    Write-Host "Updated $ini (custom_radio.on = 1)"
}

Write-Host ""
Write-Host "Done. Custom Radio runtime (bbc-mods v$Version) is installed into $VodkaDir"
Write-Host "Stations are read from: $(Join-Path $VodkaDir 'custom-radios')\<Station Name>\ (*.ogg + icon.png)"
