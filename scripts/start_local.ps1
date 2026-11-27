$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location -LiteralPath $projectRoot
$projectPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
$projectVite = Join-Path $projectRoot 'frontend\node_modules\vite\bin\vite.js'
if (!(Test-Path -LiteralPath $projectPython) -or !(Test-Path -LiteralPath $projectVite) -or !(Test-Path -LiteralPath (Join-Path $projectRoot '.env'))) { throw 'Chay setup.bat truoc.' }
$nodeCommand = Get-Command node.exe -ErrorAction Stop
New-Item -ItemType Directory -Force -Path (Join-Path $projectRoot '.runtime') | Out-Null
foreach ($appPort in @(8000,5173)) {
    if (Get-NetTCPConnection -LocalPort $appPort -State Listen -ErrorAction SilentlyContinue) { throw "Cong $appPort dang duoc su dung. Khong dung tien trinh khac; chay stop_all.bat neu la VaultGuard." }
}
& $projectPython -X utf8 -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw 'Migration that bai.' }
$backendProcess = Start-Process -FilePath $projectPython -ArgumentList @('-X','utf8','-m','uvicorn','backend.app.main:app','--host','127.0.0.1','--port','8000') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $projectRoot '.runtime\backend.log') -RedirectStandardError (Join-Path $projectRoot '.runtime\backend-error.log')
$frontendProcess = Start-Process -FilePath $nodeCommand.Source -ArgumentList @(('"' + $projectVite + '"'),'--host','127.0.0.1','--port','5173','--strictPort') -WorkingDirectory (Join-Path $projectRoot 'frontend') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $projectRoot '.runtime\frontend.log') -RedirectStandardError (Join-Path $projectRoot '.runtime\frontend-error.log')
@{backend=$backendProcess.Id;frontend=$frontendProcess.Id;root=$projectRoot} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $projectRoot '.runtime\servers.json') -Encoding UTF8
$ready = $false
for ($attempt=0; $attempt -lt 30; $attempt++) {
    try {
        $apiHealth = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 2
        $frontendHealth = Invoke-WebRequest -Uri 'http://127.0.0.1:5173' -UseBasicParsing -TimeoutSec 2
        if ($frontendHealth.StatusCode -eq 200 -and $apiHealth.database -eq 'ok') { $ready=$true; break }
    } catch { Start-Sleep -Milliseconds 500 }
}
if (!$ready) { throw 'Khoi dong chua thanh cong. Xem log trong .runtime; dung stop_all.bat de dung tien trinh cua du an.' }
Write-Host 'VaultGuard: http://127.0.0.1:5173'
Write-Host 'Tai khoan: xem .runtime/local-account.txt. Dung: stop_all.bat'
if (!$apiHealth.model_loaded) { Write-Warning 'Mo hinh chua nap. Can chay notebook va seed.' }
