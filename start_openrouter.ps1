param(
    [string]$ZhipuApiKey,
    [string]$UbuntuDistro = "Ubuntu-20.04",
    [switch]$SkipInstall
)

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$LinuxProjectRoot = "/mnt/" + $ProjectRoot.Substring(0,1).ToLower() + $ProjectRoot.Substring(2).Replace('\\','/')
$EnvFile = Join-Path $ProjectRoot ".env.local"

if ([string]::IsNullOrWhiteSpace($ZhipuApiKey) -and (Test-Path $EnvFile)) {
    $line = Get-Content $EnvFile | Where-Object { $_ -match '^ZHIPU_API_KEY=' } | Select-Object -First 1
    if ($line) { $ZhipuApiKey = ($line -replace '^ZHIPU_API_KEY=', '').Trim() }
}

if ([string]::IsNullOrWhiteSpace($ZhipuApiKey)) {
    $ZhipuApiKey = Read-Host "Please input ZHIPU_API_KEY"
}

if ([string]::IsNullOrWhiteSpace($ZhipuApiKey)) {
    throw "ZHIPU_API_KEY is required"
}

$installCmd = ""
if (-not $SkipInstall) {
    $installCmd = "bash '$LinuxProjectRoot/install_wsl_deps.sh' '$LinuxProjectRoot' && "
}

$bashCmd = @"
set -e
export ZHIPU_API_KEY='$ZhipuApiKey'
$installCmd bash '$LinuxProjectRoot/start_backend.sh' '$LinuxProjectRoot'
"@

Write-Host "[1/3] Check WSL distro: $UbuntuDistro"
wsl -d $UbuntuDistro -- bash -lc "echo ok" | Out-Null

Write-Host "[2/3] Start backend service"
wsl -d $UbuntuDistro -- bash -lc $bashCmd

Write-Host "[3/3] Open browser"
Start-Process "http://127.0.0.1:5000/"
Write-Host "Started: http://127.0.0.1:5000/"
