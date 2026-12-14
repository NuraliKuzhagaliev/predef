# Prototype demo: flow events -> detection -> alerts (uses models\pretrained and the 100-row sample).
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
.\.venv\Scripts\python.exe -m nids demo @args
