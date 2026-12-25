# Local GTA VI tools (binaries are NOT committed; see .gitignore -> tools/bin/).
# Downloads the official vicerpf release and verifies its SHA-256.
# Note: SIX Radio Editor bundles and installs its own vicerpf v0.13.0 automatically;
# session.py uses work/vicerpf-src/target/release/vicerpf.exe (official source + tracked TOC patch).
# This script is only for manual CLI runs against archives.

param(
    [ValidateSet("vicerpf", "all")]
    [string]$Tool = "all"
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$bin = Join-Path $PSScriptRoot "bin"

function Get-Vicerpf {
    $version = "0.13.0"
    $name = "vicerpf-v$version-windows-x64.zip"
    $url = "https://github.com/0x000NULL/vicerpf/releases/download/v$version/$name"
    $sha256 = "9ba3f8a6313f943589366c3df5107cd8bef8e7ff44d7a54f8a5495ea0129df28"
    $dir = Join-Path $bin "vicerpf"
    $zip = Join-Path $dir $name
    $exe = Join-Path $dir "vicerpf.exe"

    if (Test-Path $exe) {
        Write-Host "vicerpf v$version already present: $exe"
        return
    }

    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Write-Host "Downloading $url"
    Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing

    $actual = (Get-FileHash -Algorithm SHA256 $zip).Hash.ToLowerInvariant()
    if ($actual -ne $sha256) {
        [System.IO.File]::Delete($zip)
        throw "SHA-256 mismatch for $name. Expected $sha256, got $actual. Download aborted."
    }
    Write-Host "SHA-256 OK"

    $stage = Join-Path $dir "_extract"
    if (Test-Path $stage) { [System.IO.Directory]::Delete($stage, $true) }
    Expand-Archive -Path $zip -DestinationPath $stage -Force
    Get-ChildItem -Path $stage -Recurse -File | Where-Object {
        @("vicerpf.exe", "LICENSE", "THIRD_PARTY_NOTICES.md") -contains $_.Name
    } | ForEach-Object {
        [System.IO.File]::Copy($_.FullName, (Join-Path $dir $_.Name), $true)
    }
    [System.IO.Directory]::Delete($stage, $true)
    [System.IO.File]::Delete($zip)
    Write-Host "Installed: $exe"
}

if ($Tool -eq "vicerpf" -or $Tool -eq "all") { Get-Vicerpf }
