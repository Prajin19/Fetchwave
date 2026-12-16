# ── Create Desktop & Start Menu Shortcuts for Media Downloader ──
$ErrorActionPreference = "Stop"

$scriptDir = $PSScriptRoot
$vbsPath = Join-Path $scriptDir "launch_silent.vbs"
$icoPath = Join-Path $scriptDir "logo.ico"
$wscriptPath = Join-Path $env:SystemRoot "System32\wscript.exe"

if (-not (Test-Path $vbsPath)) {
    Write-Error "Launcher script not found: $vbsPath"
    exit 1
}

$wsh = New-Object -ComObject WScript.Shell
$destinations = @(
    [Environment]::GetFolderPath('Desktop'),
    [Environment]::GetFolderPath('Programs')
)

$shortcutName = "Media Downloader.lnk"
$createdCount = 0

foreach ($dest in $destinations) {
    if (Test-Path $dest) {
        $linkPath = Join-Path $dest $shortcutName
        $shortcut = $wsh.CreateShortcut($linkPath)
        $shortcut.TargetPath = $wscriptPath
        $shortcut.Arguments = "`"$vbsPath`""
        $shortcut.WorkingDirectory = $scriptDir
        $shortcut.Description = "Fetchwave Media Downloader - High Speed YouTube and Audio Downloader"
        if (Test-Path $icoPath) {
            $shortcut.IconLocation = "$icoPath,0"
        }
        $shortcut.Save()
        Write-Host "Created shortcut: $linkPath" -ForegroundColor Green
        $createdCount++
    }
}

Write-Host "`nSuccessfully created $createdCount shortcut(s) for Media Downloader!" -ForegroundColor Cyan
