# Starts the SkillScope API and the web app, each in its own window.
# Run from the project root:   .\scripts\dev.ps1
# Close a window (or press Ctrl+C in it) to stop that part.

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
$frontend = Join-Path $root "frontend"

if (-not (Test-Path $python)) {
    Write-Host "Python virtual environment not found at $python" -ForegroundColor Red
    exit 1
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Host "npm was not found. Install Node.js (LTS) and reopen VS Code." -ForegroundColor Red
    exit 1
}
if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
    Write-Host "Frontend libraries are missing. Run: cd frontend; npm install" -ForegroundColor Red
    exit 1
}

Write-Host "Starting the API on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root'; & '$python' -m uvicorn backend.main:app --reload --port 8000"

Write-Host "Starting the web app on http://localhost:5173 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$frontend'; npm run dev"

Start-Sleep -Seconds 6
Start-Process "http://localhost:5173"
Write-Host "Done. Two windows are running. Close them to stop the app." -ForegroundColor Green