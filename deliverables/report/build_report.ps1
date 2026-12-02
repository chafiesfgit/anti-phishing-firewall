# Compile the report to report.pdf with Tectonic (https://tectonic-typesetting.github.io).
# Usage, from this folder:   .\build_report.ps1
# Uses $env:TECTONIC if set, otherwise a tectonic executable on the PATH.
# Tectonic may print a harmless "Fontconfig error" line on Windows; only its exit code matters.
Set-Location $PSScriptRoot
$tectonic = if ($env:TECTONIC) { $env:TECTONIC } else { "tectonic" }
& $tectonic main.tex
if ($LASTEXITCODE -ne 0) { Write-Host "Compilation failed (exit code $LASTEXITCODE)"; exit $LASTEXITCODE }
Move-Item -Force main.pdf report.pdf
Write-Host "report.pdf updated"
