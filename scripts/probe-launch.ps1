#Requires -Version 5.1
<#
  probe-launch.ps1 - answer "app khulte hi band" with evidence, not guesses.

  Installs (optional), launches, and captures exactly what Android did:

    * is the process still alive 6s after launch
    * which activity is on top
    * the crash buffer (FATAL EXCEPTION + stack)
    * the main log filtered to this package
    * installed microG version / enabled state
    * a screenshot of whatever the phone ended up showing

  Usage:
    .\scripts\probe-launch.ps1
    .\scripts\probe-launch.ps1 -ApkPath .\build\v2.0-lts\T-YouTube-Zversion.apk
    .\scripts\probe-launch.ps1 -NoInstall
#>

[CmdletBinding()]
param(
    [string]$ApkPath = "",
    [switch]$NoInstall,
    [int]$WaitSeconds = 6,
    [string]$OutDir = ""
)

$ErrorActionPreference = "Continue"

$adb = "C:\Users\pocot\AppData\Local\Android\Sdk\platform-tools\adb.exe"
if (-not (Test-Path $adb)) {
    $adb = (Get-Command adb -ErrorAction SilentlyContinue).Source
    if (-not $adb) { Write-Host "adb not found" -ForegroundColor Red; exit 1 }
}

$PKG = "com.gold.android.youtube"
$MICROG = "app.revanced.android.gms"
$LAUNCH_ALIAS = 'com.gold.android.youtube/com.google.android.youtube.app.honeycomb.Shell$HomeActivity'

if (-not $OutDir) {
    $OutDir = Join-Path $PSScriptRoot ("..\proof\launch-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
}
$OutDir = [System.IO.Path]::GetFullPath($OutDir)
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function Say([string]$m) { Write-Host $m -ForegroundColor Cyan }
function Ok([string]$m) { Write-Host "  OK   $m" -ForegroundColor Green }
function Bad([string]$m) { Write-Host "  FAIL $m" -ForegroundColor Red }
function Note([string]$m) { Write-Host "  ..   $m" -ForegroundColor DarkGray }

# No param() block on purpose: -d, -W, -n and friends must reach adb untouched.
function Adb {
    (& $adb @args 2>&1 | Out-String).TrimEnd()
}

function Save([string]$name, [string]$text) {
    $text | Set-Content -Path (Join-Path $OutDir $name) -Encoding UTF8
}

# ------------------------------------------------------------------ device --
Adb start-server | Out-Null

if ($env:ANDROID_SERIAL) {
    Note "using ANDROID_SERIAL=$env:ANDROID_SERIAL"
}

$devices = Adb devices
$serial = (($devices -split "`n") | Where-Object { $_ -match "^\S+\s+device$" } |
    Select-Object -First 1)
if (-not $serial) {
    Write-Host ""
    Write-Host "NO PHONE CONNECTED" -ForegroundColor Red
    Write-Host ""
    Write-Host "USB:" -ForegroundColor Yellow
    Write-Host "  1. Settings > About phone > tap Build number 7x"
    Write-Host "  2. Settings > Developer options > USB debugging ON"
    Write-Host "  3. Plug the cable, accept 'Allow USB debugging'"
    Write-Host ""
    Write-Host "Wi-Fi (no cable):" -ForegroundColor Yellow
    Write-Host "  1. Settings > Developer options > Wireless debugging ON"
    Write-Host "  2. 'Pair device with pairing code' -> note IP:port + 6-digit code"
    Write-Host "  3. adb pair <ip:port> <code>"
    Write-Host "  4. adb connect <ip:port>   (the port on the Wireless debugging screen)"
    Write-Host ""
    Adb devices
    exit 3
}
$serial = ($serial -split "\s+")[0]
Say "device: $serial"

$model = (Adb shell getprop ro.product.model).Trim()
$release = (Adb shell getprop ro.build.version.release).Trim()
$sdk = (Adb shell getprop ro.build.version.sdk).Trim()
$a = (Adb shell getprop ro.product.cpu.abi).Trim()
Say "phone: $model  Android $release (API $sdk)  $a"
$info = @(
    "serial=$serial",
    "model=$model",
    "android=$release",
    "sdk=$sdk",
    "abi=$a"
) -join "`n"
Save "device.txt" $info

# ----------------------------------------------------------------- install --
if ($ApkPath -and -not $NoInstall) {
    if (-not (Test-Path $ApkPath)) { Bad "apk not found: $ApkPath"; exit 4 }
    $apkFull = (Resolve-Path $ApkPath).Path
    Say "installing: $apkFull"
    $res = Adb install -r -d $apkFull
    Save "install.txt" $res
    if ($res -match "Success") { Ok "install: Success" } else { Bad "install: $res" }
}

# ------------------------------------------------------------- microG state --
$mg = Adb shell dumpsys package $MICROG
Save "microg-dumpsys.txt" $mg
if ($mg -match "Unable to find package") {
    Bad "microG ($MICROG) not installed"
} else {
    $mgVer = if ($mg -match "versionName=(\S+)") { $Matches[1] } else { "?" }
    $mgCode = if ($mg -match "versionCode=(\d+)") { $Matches[1] } else { "?" }
    $mgEnabled = if ($mg -match "enabled=(\w+)") { $Matches[1] } else { "?" }
    $mgSigner = if ($mg -match "signatures=PackageSignatures\{[^}]*\[([0-9a-f]+)\]") { $Matches[1] } else { "?" }
    Say "microG: $mgVer ($mgCode) enabled=$mgEnabled signer=$mgSigner"
}

# ------------------------------------------------------------------ launch --
$app = Adb shell dumpsys package $PKG
Save "app-dumpsys.txt" $app
$vName = if ($app -match "versionName=(\S+)") { $Matches[1] } else { "?" }
$vCode = if ($app -match "versionCode=(\d+)") { $Matches[1] } else { "?" }
Say "T YouTube: $vName ($vCode)"

Adb shell am force-stop $PKG | Out-Null
Adb logcat -c | Out-Null
Start-Sleep -Milliseconds 500

Say "launching..."
$start = Adb shell am start -W -n $LAUNCH_ALIAS
Save "am-start.txt" $start
if ($start -match "Error|Exception") {
    Note "alias start failed, falling back to monkey"
    $start = Adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1
    Save "monkey.txt" $start
}

Start-Sleep -Seconds $WaitSeconds

# ----------------------------------------------------------------- verdict --
$appPid = (Adb shell pidof $PKG).Trim()
$alive = [bool]($appPid -and $appPid -notmatch "^\s*$")
Save "pid.txt" "pid=$appPid"

$top = Adb shell "dumpsys activity activities | grep -E 'mResumedActivity|topResumedActivity|ResumedActivity'"
Save "top-activity.txt" $top

if ($alive) { Ok "process alive after ${WaitSeconds}s (pid $appPid)" }
else { Bad "process is GONE after ${WaitSeconds}s - it crashed or finished" }

if ($top -match "com\.gold\.android\.youtube") { Ok "T YouTube is on top" }
else { Bad "something else is on top: $($top -split "`n" | Select-Object -First 1)" }

# ------------------------------------------------------------------- crash --
$crash = Adb logcat -d -b crash -t 400
Save "logcat-crash.txt" $crash
$fatal = $crash -split "`n" | Where-Object { $_ -match "FATAL EXCEPTION|Process: com\.gold|Caused by|at com\.gold|at com\.google\.android\.apps\.youtube" }
if ($fatal) {
    Bad "crash buffer has an exception:"
    $fatal | Select-Object -First 40 | ForEach-Object { Write-Host "      $_" -ForegroundColor DarkYellow }
} else {
    Note "no FATAL in crash buffer"
}

$main = Adb logcat -d -t 2000 |
    Select-String -Pattern "AndroidRuntime|FATAL|$PKG|TytSetup|MicroG|app\.revanced|ActivityManager.*$PKG" |
    ForEach-Object { $_.Line }
Save "logcat-main.txt" ($main -join "`n")

$tyt = $main | Where-Object { $_ -match "TytSetup|MicroG" }
if ($tyt) {
    Note "setup activity log:"
    $tyt | Select-Object -First 25 | ForEach-Object { Write-Host "      $_" -ForegroundColor DarkGray }
}

# -------------------------------------------------------------- screenshot --
$shot = Join-Path $OutDir "screen.png"
Adb shell screencap -p /sdcard/tyt-probe.png | Out-Null
Adb pull /sdcard/tyt-probe.png $shot | Out-Null
Adb shell rm -f /sdcard/tyt-probe.png | Out-Null
if (Test-Path $shot) { Note "screenshot: $shot" }

# ----------------------------------------------------------------- summary --
Say ""
Say "evidence folder: $OutDir"
if (-not $alive) {
    Write-Host "NEXT: open logcat-crash.txt - the first 'FATAL EXCEPTION' block names the class that died." -ForegroundColor Yellow
}
