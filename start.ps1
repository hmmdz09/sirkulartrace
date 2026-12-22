# SirkularTrace One-Command Launcher (Windows PowerShell)
$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "==========================================================" -ForegroundColor DarkGreen
Write-Host " SirkularTrace - Purwarupa TKT 3-4 Circular Economy Stack " -ForegroundColor DarkGreen
Write-Host "==========================================================" -ForegroundColor DarkGreen

$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Host "[1/4] Membuat virtual environment Python di /backend/.venv..." -ForegroundColor Cyan
    python -m venv (Join-Path $BackendDir ".venv")
    & (Join-Path $BackendDir ".venv\Scripts\pip.exe") install -r (Join-Path $BackendDir "requirements.txt")
} else {
    Write-Host "[1/4] Virtual environment Python terdeteksi." -ForegroundColor Gray
}

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "[2/4] Menginstal paket npm di /frontend..." -ForegroundColor Cyan
    Push-Location $FrontendDir
    npm install
    Pop-Location
} else {
    Write-Host "[2/4] Paket node_modules frontend terdeteksi." -ForegroundColor Gray
}

Write-Host "[3/4] Menjalankan Backend FastAPI pada http://127.0.0.1:8000 ..." -ForegroundColor Green
$BackendProc = Start-Process -FilePath $VenvPython -ArgumentList "-m uvicorn app.main:app --host 127.0.0.1 --port 8000" -WorkingDirectory $BackendDir -PassThru

Start-Sleep -Seconds 2

Write-Host "[4/4] Menjalankan Frontend Next.js pada http://localhost:3000 ..." -ForegroundColor Green
Write-Host "Tekan Ctrl+C untuk menghentikan server." -ForegroundColor Yellow

try {
    Push-Location $FrontendDir
    npm run dev
} finally {
    Pop-Location
    if ($BackendProc -and -not $BackendProc.HasExited) {
        Write-Host "Menghentikan proses Backend FastAPI (PID: $($BackendProc.Id))..." -ForegroundColor Yellow
        Stop-Process -Id $BackendProc.Id -Force -ErrorAction SilentlyContinue
    }
}
