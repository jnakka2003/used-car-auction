# Rebuild the database named in .env (DATABASE_URL) with the schema and demo data,
# then set the demo passwords from DEMO_PASSWORD.
# WARNING: this deletes every table and row in that database.
#
# Usage (from the project folder, with the venv active):
#   .\scripts\reset_db.ps1          asks before deleting
#   .\scripts\reset_db.ps1 -Yes     no question (for scripts)

param([switch]$Yes)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$initArgs = @("--app", "wsgi", "init-db", "--seed")
if ($Yes) { $initArgs += "--yes" }

flask @initArgs
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

flask --app wsgi set-demo-passwords
exit $LASTEXITCODE
