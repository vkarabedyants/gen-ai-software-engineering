# Single-command entry point for the 4-agent pipeline (Windows PowerShell).
#   .\run-pipeline.ps1            # offline check + tests (default)
#   .\run-pipeline.ps1 --live     # invoke Claude Code per stage
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
python run_pipeline.py @args
exit $LASTEXITCODE
