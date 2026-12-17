# Local GTA VI tools (binaries are NOT committed; see .gitignore -> tools/bin/)

param(
    [ValidateSet("vicerpf", "all")]
    [string]$Tool = "all"
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$root = Split-Path -Parent $PSScriptRoot
$bin = Join-Path $PSScriptRoot "bin"

function Get-Vicerpf {
    $version = "0.4.0"
    $name = "vicerpf-v$version-windows-x64.zip"
    $url = "https://github.com/0x000NULL/vicerpf/releases/download/v$version/$name"
    $sha256 = "6a3161dfe80466b796e583e94589dca2a98610c4bb42ef494fcf3df600ca86fa"
    $dir = Join-Path $bin "vicerpf"
    $zip = Join-Path $dir $name
    $exe = Join-Path $dir "vicerpf-v$version-windows-x64\vicerpf.exe"

    if (Test-Path $exe) {
        Write-Host "vicerpf v$version already present: $exe"
        return
    }

    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Write-Host "Downloading $url"
    Invoke-WebRequest -Uri $url -OutFile $zip -UseBasicParsing

    $actual = (Get-FileHash -Algorithm SHA256 $zip).Hash.ToLowerInvariant()
    if ($actual -ne $sha256) {
        Remove-Item $zip -Force
        throw "SHA-256 mismatch for $name. Expected $sha256, got $actual. Download aborted."
    }
    Write-Host "SHA-256 OK"

    Expand-Archive -Path $zip -DestinationPath $dir -Force
    Remove-Item $zip -Force
    Write-Host "Installed: $exe"
    Write-Host "Try:  & '$exe' info 'C:\unreal_project\jeff_alpha_project\audio.rpf'"
}

if ($Tool -eq "vicerpf" -or $Tool -eq "all") { Get-Vicerpf }
