#Requires -Version 5.1
<#
  fetch-phone-logs.ps1 - pull the log zip off the phone over the hotspot and
  print the crash that killed T YouTube.

  Phone side (Termux):
      cd /sdcard/MIUI/debug_log     # or wherever the zip landed
      python -m http.server 8000

  PC side:
      .\scripts\fetch-phone-logs.ps1
      .\scripts\fetch-phone-logs.ps1 -BaseUrl http://10.25.153.253:8000

  The zip is downloaded, every .txt/.log entry is streamed line by line, and
  each "FATAL EXCEPTION" block that mentions the package is printed in full.
#>

[CmdletBinding()]
param(
    [string]$BaseUrl = "http://10.25.153.253:8000",
    [string]$OutDir = "",
    [string]$Package = "com.gold.android.youtube",
    [int]$BlockLines = 45
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.IO.Compression.FileSystem

if (-not $OutDir) {
    $OutDir = Join-Path $PSScriptRoot ("..\proof\phone-logs-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
}
$OutDir = [System.IO.Path]::GetFullPath($OutDir)
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function Say([string]$m) { Write-Host $m -ForegroundColor Cyan }
function Ok([string]$m) { Write-Host "  OK   $m" -ForegroundColor Green }
function Bad([string]$m) { Write-Host "  FAIL $m" -ForegroundColor Red }

$BaseUrl = $BaseUrl.TrimEnd("/")

Say "index: $BaseUrl/"
try {
    $index = Invoke-WebRequest -Uri "$BaseUrl/" -UseBasicParsing -TimeoutSec 20
} catch {
    Bad "phone server not reachable: $($_.Exception.Message)"
    Write-Host "Check: Termux server chal raha hai? Phone aur PC same hotspot par hain?" -ForegroundColor Yellow
    exit 2
}

$links = @()
if ($index.Links) {
    $links = $index.Links | ForEach-Object { $_.href } |
        Where-Object { $_ -and $_ -match '\.(zip|txt|log)$' } |
        ForEach-Object { [System.Uri]::UnescapeDataString(($_ -split '\?')[0]) } |
        Select-Object -Unique
}
if (-not $links) {
    Bad "no .zip/.txt/.log files listed at $BaseUrl/"
    Write-Host "Server kis folder mein chalu hai? Us folder mein zip hona chahiye." -ForegroundColor Yellow
    exit 3
}

Say "files on phone:"
$links | ForEach-Object { Write-Host "  - $_" }

$downloaded = @()
foreach ($name in $links) {
    $safe = ($name -replace '[\\/:*?"<>|]', '_')
    $dest = Join-Path $OutDir $safe
    try {
        Invoke-WebRequest -Uri "$BaseUrl/$([System.Uri]::EscapeDataString($name))" `
            -OutFile $dest -UseBasicParsing -TimeoutSec 600
        $mb = [math]::Round((Get-Item $dest).Length / 1MB, 1)
        Ok "downloaded $name ($mb MB)"
        $downloaded += $dest
    } catch {
        Bad "download failed for $name : $($_.Exception.Message)"
    }
}

# --------------------------------------------------------------- scan -----
$allBlocks = New-Object System.Collections.ArrayList

function Scan-Text([string]$label, [System.IO.TextReader]$reader) {
    $lineNo = 0
    $capture = 0
    $buf = New-Object System.Collections.ArrayList
    while ($null -ne ($line = $reader.ReadLine())) {
        $lineNo++
        if ($capture -eq 0 -and $line -match 'FATAL EXCEPTION|ANR in |Process: ') {
            if ($line -match 'FATAL EXCEPTION|ANR in ') { $capture = $BlockLines; $buf.Clear() }
        }
        if ($capture -gt 0) {
            [void]$buf.Add($line)
            $capture--
            if ($capture -eq 0) {
                $block = ($buf -join "`n")
                if ($block -match [regex]::Escape($Package) -or $block -match 'com\.gold\.') {
                    [void]$allBlocks.Add("[source: $label line ~$lineNo]`n$block")
                }
            }
        }
    }
}

foreach ($file in $downloaded) {
    if ($file -match '\.zip$') {
        try { $zip = [System.IO.Compression.ZipFile]::OpenRead($file) }
        catch { Bad "zip open failed: $file"; continue }
        foreach ($entry in $zip.Entries) {
            if ($entry.FullName -notmatch '\.(txt|log)$') { continue }
            if ($entry.Length -eq 0 -or $entry.Length -gt 200MB) { continue }
            Say "scanning: $($entry.FullName) ($([math]::Round($entry.Length/1MB,1)) MB)"
            $stream = $entry.Open()
            $reader = New-Object System.IO.StreamReader($stream)
            try { Scan-Text $entry.FullName $reader } finally { $reader.Dispose(); $stream.Dispose() }
        }
        $zip.Dispose()
    } else {
        Say "scanning: $file"
        $reader = [System.IO.File]::OpenText($file)
        try { Scan-Text (Split-Path $file -Leaf) $reader } finally { $reader.Dispose() }
    }
}

# -------------------------------------------------------------- report -----
$report = Join-Path $OutDir "crash-blocks.txt"
$allBlocks -join "`n`n====================`n`n" | Set-Content -Path $report -Encoding UTF8

Say ""
if ($allBlocks.Count -eq 0) {
    Bad "no crash block for $Package found"
    Write-Host "Possible: log zip purana hai, ya app ne crash nahi kiya (finish hua)." -ForegroundColor Yellow
    Write-Host "Evidence folder: $OutDir" -ForegroundColor Yellow
    exit 1
}

Ok "$($allBlocks.Count) crash block(s) found"
Write-Host ""
$allBlocks | Select-Object -First 1 | ForEach-Object { Write-Host $_ -ForegroundColor DarkYellow }
Write-Host ""
Say "full: $report"
