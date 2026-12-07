$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$projectPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $projectPython)) {
    Write-Host "Chua co .venv. Chay: python -m venv .venv"
    Write-Host ".\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt"
    exit 1
}
Write-Host "Dong Hanh: http://127.0.0.1:8000"
& $projectPython -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
