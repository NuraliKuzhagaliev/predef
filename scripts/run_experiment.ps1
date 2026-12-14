# Full experiment: audit, original protocol, frozen budget, end-to-end pipeline. Writes results\.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
.\.venv\Scripts\python.exe -m nids experiment @args
Write-Host "See results\experiment-results.md"
