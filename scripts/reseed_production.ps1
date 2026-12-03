# Re-seed the PRODUCTION database (used_car_auction, decision D-8) for a demo:
# back it up first, then load the schema and fresh demo data, then set the demo
# passwords from DEMO_PASSWORD in .env. Seeded times are relative to now, so
# auction #2 closes 10 minutes after this runs.
#
# WARNING: this deletes every live row (registrations, bids) in production.
# The backup lands in dumps/ (git-ignored).
#
# Usage (from the project folder, with the venv active):
#   .\scripts\reseed_production.ps1          asks before deleting
#   .\scripts\reseed_production.ps1 -Yes     no question

param([switch]$Yes)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

# Build the production URL from DATABASE_URL in .env (the development database
# `railway` on the same server) by swapping the database name. Never printed.
$line = Get-Content .env | Where-Object { $_ -match '^\s*DATABASE_URL\s*=' } | Select-Object -First 1
if (-not $line) { Write-Error "DATABASE_URL is not set in .env" }
$devUrl = ($line -split '=', 2)[1].Trim().Trim('"')
$prodUrl = $devUrl -replace '/[^/?]+(\?.*)?$', '/used_car_auction$1'
if ($prodUrl -eq $devUrl -or $prodUrl -notmatch '/used_car_auction') { Write-Error "Could not build the production URL." }

if (-not $Yes) {
    $answer = Read-Host "This DELETES all live data in the production database used_car_auction (after a backup). Type yes to continue"
    if ($answer -ne "yes") { Write-Host "Stopped. Nothing changed."; exit 1 }
}

$env:DATABASE_URL = $prodUrl
$env:SCHEDULER_ENABLED = "0"
try {
    flask --app wsgi backup-db
    if ($LASTEXITCODE -ne 0) { throw "Backup failed; nothing was deleted." }
    flask --app wsgi init-db --seed --yes
    if ($LASTEXITCODE -ne 0) { throw "init-db failed." }
    flask --app wsgi set-demo-passwords
    if ($LASTEXITCODE -ne 0) { throw "set-demo-passwords failed." }
    Write-Host "Production re-seeded. Auction #2 closes in 10 minutes."
}
finally {
    Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
    Remove-Item Env:SCHEDULER_ENABLED -ErrorAction SilentlyContinue
}
