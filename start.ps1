$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = '.\.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Run .\setup.ps1 first.' }
Write-Host 'KYC portal: http://127.0.0.1:8001/'
Write-Host 'Field crops: http://127.0.0.1:8001/field-crops'
Write-Host 'Home garden: http://127.0.0.1:8001/home-garden'
Write-Host 'Dashboard: http://127.0.0.1:8001/dashboard'
Write-Host 'API docs: http://127.0.0.1:8001/docs'
& $python -m uvicorn main:app --host 127.0.0.1 --port 8001
if ($LASTEXITCODE) { throw 'Startup failed. Check the diagnostic above and port 8001. Run .\train.ps1 if artifacts are missing or incompatible.' }
