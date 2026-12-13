param([ValidateRange(1,10000000)][int]$Rows=5000000,[ValidateRange(1,10)][int]$Repeats=3,[ValidateRange(1,16)][int]$Threads=4,[ValidateRange(1,16)][int]$MemoryGB=4)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) { throw "Run INSTALL.ps1 first." }
& $python -m sales_lab.cli benchmark --rows $Rows --repeats $Repeats --threads $Threads --memory-gb $MemoryGB
if ($LASTEXITCODE -ne 0) { throw "Benchmark failed: exit $LASTEXITCODE" }
