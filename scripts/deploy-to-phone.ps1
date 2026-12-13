#Requires -Version 5.1
<#
  deploy-to-phone.ps1 - push an APK to the phone over the hotspot SSH link,
  open the system installer, launch the app, and pull the crash reports the
  app writes to /sdcard/Download/T-YouTube.

  Phone side (Termux, keep it in the foreground):
      termux-wake-lock
      pkill sshd; sshd

  PC side:
      .\scripts\deploy-to-phone.ps1
      .\scripts\deploy-to-phone.ps1 -ApkPath build\v1.2.1\T-YouTube-Zversion.apk
      .\scripts\deploy-to-phone.ps1 -PullOnly
#>

[CmdletBinding()]
param(
    [string]$ApkPath = "build\v2.0-lts-2\T-YouTube-Zversion.apk",
    [string]$PhoneHost = "10.25.153.253",
    [string]$PhoneUser = "u0_a359",
    [int]$Port = 8022,
    [string]$KeyPath = "build\keys\termux_pc",
    [switch]$PullOnly,
    [switch]$NoLaunch
)

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$key = if ([System.IO.Path]::IsPathRooted($KeyPath)) { $KeyPath } else { Join-Path $root $KeyPath }
if (-not (Test-Path $key)) { throw "SSH key not found: $key" }

$remote = "$PhoneUser@$PhoneHost"
$sshArgs = @("-i", $key, "-p", "$Port", "-o", "BatchMode=yes",
    "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=NUL",
    "-o", "ConnectTimeout=10")
$scpArgs = @("-i", $key, "-P", "$Port", "-o", "BatchMode=yes",
    "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=NUL")

function Say($m) { Write-Host $m -ForegroundColor Cyan }
function Ok($m) { Write-Host "  OK   $m" -ForegroundColor Green }
function Bad($m) { Write-Host "  FAIL $m" -ForegroundColor Red }

Say "phone: $remote port $Port"
if (-not (Test-NetConnection -ComputerName $PhoneHost -Port $Port -WarningAction SilentlyContinue).TcpTestSucceeded) {
    Bad "port $Port is closed - open Termux and run: termux-wake-lock; pkill sshd; sshd"
    exit 2
}

& ssh @sshArgs $remote "echo CONNECTED; whoami" 2>&1
if ($LASTEXITCODE -ne 0) {
    Bad "ssh refused - authorized_keys missing? Run the 4-line fix in Termux."
    exit 3
}

$isApk = $false
if (-not $PullOnly) {
    if (-not [System.IO.Path]::IsPathRooted($ApkPath)) { $ApkPath = Join-Path $root $ApkPath }
    if (-not (Test-Path $ApkPath)) { throw "APK not found: $ApkPath" }
    $isApk = $true
    $name = Split-Path $ApkPath -Leaf
    $size = (Get-Item $ApkPath).Length
    $sha = (Get-FileHash $ApkPath -Algorithm SHA256).Hash.ToLower()
    Say "uploading $name ($([math]::Round($size / 1MB, 1)) MB)"
    & scp @scpArgs $ApkPath "${remote}:/storage/emulated/0/Download/$name" 2>&1 | Select-Object -Last 2
    if ($LASTEXITCODE -ne 0) { Bad "scp failed"; exit 4 }
    $remoteSha = (& ssh @sshArgs $remote "sha256sum /storage/emulated/0/Download/$name 2>/dev/null | cut -d' ' -f1" 2>&1 | Select-Object -Last 1).Trim()
    if ($remoteSha -ne $sha) {
        Bad "checksum mismatch on phone: $remoteSha vs $sha"
        exit 5
    }
    Ok "uploaded and verified ($sha)"
}

Say "opening the installer on the phone"
& ssh @sshArgs $remote "cd /storage/emulated/0/Download; (command -v termux-open >/dev/null && termux-open '$name') || am start -a android.intent.action.VIEW -d 'file:///storage/emulated/0/Download/$name' -t application/vnd.android.package-archive" 2>&1 | Select-Object -Last 3
Ok "installer intent sent - tap Install/Update on the phone"

if (-not $NoLaunch -and $isApk) {
    Start-Sleep -Seconds 25
    Say "launching T YouTube"
    & ssh @sshArgs $remote "am start -n com.gold.android.youtube/com.gold.youtube.MicroG.MicroGActivity" 2>&1 | Select-Object -Last 2
    Start-Sleep -Seconds 12
}

$proof = Join-Path $root ("proof\phone-crash-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
New-Item -ItemType Directory -Force $proof | Out-Null
Say "pulling crash reports"
& scp @scpArgs -r "${remote}:/storage/emulated/0/Download/T-YouTube/*" $proof 2>&1 | Select-Object -Last 3
$files = Get-ChildItem $proof -File -ErrorAction SilentlyContinue
if (-not $files) {
    Bad "no reports on the phone (app never reached the crash recorder)"
    exit 6
}
$files | Sort-Object LastWriteTime -Descending | Select-Object -First 8 Name, Length | Format-Table -AutoSize | Out-String | Write-Host
$latest = $files | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Say "latest: $($latest.FullName)"
Get-Content $latest.FullName | Select-Object -First 120
