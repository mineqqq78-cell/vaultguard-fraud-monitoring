$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$statePath = Join-Path $projectRoot '.runtime\servers.json'
if (!(Test-Path -LiteralPath $statePath)) { Write-Host 'Khong co tien trinh VaultGuard duoc ghi nhan.'; exit 0 }
$appState = Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
if ($appState.root -ne $projectRoot) { throw 'Thu muc tien trinh khong khop workspace.' }
foreach ($appProcessId in @($appState.backend,$appState.frontend)) {
    $appProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $appProcessId" -ErrorAction SilentlyContinue
    if ($appProcess -and $appProcess.CommandLine -and $appProcess.CommandLine.Contains($projectRoot)) {
        Stop-Process -Id $appProcessId -ErrorAction Stop
        Write-Host "Da dung tien trinh du an: $appProcessId"
    }
}
