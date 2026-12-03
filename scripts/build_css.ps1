# Build app/static/css/app.css with the Tailwind standalone CLI (no Node needed).
#
# Get the CLI once: download tailwindcss-windows-x64.exe v3.4.19 from
# https://github.com/tailwindlabs/tailwindcss/releases and save it as
# tailwindcss.exe in the project folder (git ignores it).
#
# Usage:
#   .\scripts\build_css.ps1            build once (minified, the version to commit)
#   .\scripts\build_css.ps1 -Watch     rebuild on every template change while developing

param([switch]$Watch)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not (Test-Path .\tailwindcss.exe)) {
    Write-Error "tailwindcss.exe not found in the project folder. See the comment at the top of this script."
}

# The CLI bundles its own browser list; hide its "caniuse-lite is outdated" notice,
# which Windows PowerShell would otherwise treat as an error.
$env:BROWSERSLIST_IGNORE_OLD_DATA = "1"
$ErrorActionPreference = "Continue"

$cliArgs = @("-c", "tailwind.config.js", "-i", "app/static/src/input.css", "-o", "app/static/css/app.css")
if ($Watch) { $cliArgs += "--watch" } else { $cliArgs += "--minify" }

& .\tailwindcss.exe @cliArgs
exit $LASTEXITCODE
