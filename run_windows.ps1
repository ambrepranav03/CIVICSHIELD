$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw 'Python 3.10+ is required. Install from https://www.python.org/downloads/' }
if (-not (Test-Path '.venv')) { python -m venv .venv }
& .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed. Check internet connectivity.' }
Start-Process 'http://127.0.0.1:8000'
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
