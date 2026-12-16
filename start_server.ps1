# ── Media Downloader Local Startup Script ──
# High-speed instant launcher: immediate browser feedback (< 0.2s) via loading.html
$ErrorActionPreference = "SilentlyContinue"

$ProjectDir = $PSScriptRoot
Set-Location $ProjectDir

$Port = if ($env:PORT) { [int]$env:PORT } else { 5000 }
$Url = "http://127.0.0.1:$Port"
$HealthUrl = "$Url/api/health"
$LoadingHtml = Join-Path $ProjectDir "loading.html"
$StartupLog = Join-Path $ProjectDir "startup_error.log"

function Test-PortOpen([string]$server, [int]$p) {
    $tcp = New-Object System.Net.Sockets.TcpClient
    try {
        $connect = $tcp.BeginConnect($server, $p, $null, $null)
        $wait = $connect.AsyncWaitHandle.WaitOne(80, $false)
        if ($wait -and $tcp.Connected) {
            $tcp.EndConnect($connect)
            return $true
        }
        return $false
    } catch {
        return $false
    } finally {
        $tcp.Close()
    }
}

# ── 1. Warm check: if already running, open app directly ──
if (Test-PortOpen "127.0.0.1" $Port) {
    Start-Process $Url
    exit 0
}

# ── 2. Cold start: open loading.html immediately (< 0.2s) ──
Start-Process $LoadingHtml

# ── 3. Detect Python Environment ──
$pythonw = $null
$candidates = @(
    (Join-Path $ProjectDir ".venv\Scripts\pythonw.exe"),
    (Join-Path $ProjectDir "venv\Scripts\pythonw.exe"),
    (Join-Path $ProjectDir "env\Scripts\pythonw.exe"),
    "C:\Users\admin\Anaconda3\pythonw.exe",
    "C:\Users\admin\AppData\Local\Programs\Python\Python313\pythonw.exe"
)

foreach ($c in $candidates) {
    if (Test-Path $c) {
        $pythonw = $c
        break
    }
}

if (-not $pythonw) {
    $sysPy = (Get-Command python -ErrorAction SilentlyContinue).Source
    if ($sysPy) {
        $pywCandidate = Join-Path (Split-Path $sysPy) "pythonw.exe"
        if (Test-Path $pywCandidate) {
            $pythonw = $pywCandidate
        } else {
            $pythonw = $sysPy
        }
    }
}

# Ensure Anaconda Library/bin and Scripts are in PATH so C extensions load properly
if ($pythonw) {
    $condaDir = Split-Path $pythonw
    $extraPaths = @(
        $condaDir,
        (Join-Path $condaDir "Scripts"),
        (Join-Path $condaDir "Library\bin"),
        (Join-Path $condaDir "Library\usr\bin"),
        (Join-Path $condaDir "Library\mingw-w64\bin")
    )
    foreach ($p in $extraPaths) {
        if ((Test-Path $p) -and ($env:PATH -notlike "*$p*")) {
            $env:PATH = "$p;$env:PATH"
        }
    }
}

# Clean any existing previous startup error log
if (Test-Path $StartupLog) {
    Remove-Item $StartupLog -Force -ErrorAction SilentlyContinue
}

# ── 4. Start Background Server Silently (zero console window) ──
$appPy = Join-Path $ProjectDir "app.py"
Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"`"$pythonw`" `"$appPy`" 2>`"$StartupLog`"`"" -WorkingDirectory $ProjectDir -WindowStyle Hidden

# Exit script immediately; loading.html handles rapid polling and auto-redirect
exit 0
