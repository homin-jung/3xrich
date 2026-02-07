# 3xrich backend - start API server
# Usage: .\run-backend.ps1
# Then open: http://127.0.0.1:8000/app (full UI) or http://127.0.0.1:8000/docs (API docs)

$backend = Join-Path $PSScriptRoot "backend"
Set-Location $backend

$python = $null
foreach ($cmd in @("python", "python3", "py")) {
    try {
        $v = & $cmd --version 2>&1
        if ($LASTEXITCODE -eq 0 -and $v -notmatch "Microsoft Store") {
            $python = $cmd
            break
        }
    } catch {}
}
if (-not $python) {
    Write-Host "Python not found in PATH. Install from https://www.python.org/downloads/"
    exit 1
}

Write-Host "Starting backend at http://127.0.0.1:8000"
Write-Host "Open in browser: http://127.0.0.1:8000/app"
& $python -m pip install -r requirements.txt -q
& $python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
