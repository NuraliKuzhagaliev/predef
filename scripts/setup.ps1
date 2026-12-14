# Create a virtual environment and install the pinned dependencies.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
Write-Host "Setup complete. Put the UNSW-NB15 CSV files into datasets\unsw-nb15 (see its README)."
