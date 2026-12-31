# PaisaKavach local development helper (Windows PowerShell)
param(
  [int]$BackendPort = 8000,
  [int]$FrontendPort = 5173
)

$Root = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"

Write-Host "Seeding/checking synthetic demo database..." -ForegroundColor Cyan
& (Join-Path $BackendDir ".venv\Scripts\python.exe") (Join-Path $Root "scripts\reset_demo.py")

Write-Host "Starting FastAPI backend on http://127.0.0.1:$BackendPort ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$BackendDir'; `$env:CORS_ORIGINS='http://127.0.0.1:$FrontendPort,http://localhost:$FrontendPort'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port $BackendPort"

Write-Host "Starting Vite frontend on http://127.0.0.1:$FrontendPort ..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$FrontendDir'; `$env:VITE_API_BASE_URL='http://127.0.0.1:$BackendPort'; npx vite --port $FrontendPort --host 127.0.0.1"
