# Compile the report to report.pdf with Tectonic (installed in DM\_workspace\tools\tectonic).
# Usage, from this folder:   .\build_report.ps1
# Tectonic may print a harmless "Fontconfig error" line on Windows; only its exit code matters.
Set-Location $PSScriptRoot
$tectonic = Join-Path $PSScriptRoot "..\..\..\_workspace\tools\tectonic\tectonic.exe"
if (-not (Test-Path $tectonic)) { $tectonic = "tectonic" }   # fall back to a tectonic on the PATH
& $tectonic main.tex
if ($LASTEXITCODE -ne 0) { Write-Host "Compilation failed (exit code $LASTEXITCODE)"; exit $LASTEXITCODE }
Move-Item -Force main.pdf report.pdf
Write-Host "report.pdf updated"
