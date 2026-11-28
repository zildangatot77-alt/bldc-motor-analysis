param(
    [ValidateSet('cloud','local')]
    [string]$Mode = 'cloud',
    [ValidateRange(1024,65535)]
    [int]$Port = 8501
)
$ErrorActionPreference = 'Stop'
$projectDirectory = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectDirectory
$interpreterPath = Join-Path $projectDirectory '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $interpreterPath)) {
    throw 'Virtual environment belum tersedia. Ikuti README.md untuk membuat .venv dan memasang requirements.txt.'
}
$env:BLDC_MODE = $Mode
if ($Mode -eq 'cloud') { $env:BLDC_ENABLE_HARDWARE = '0' }
& $interpreterPath -m streamlit run app.py --server.address 127.0.0.1 --server.port $Port
exit $LASTEXITCODE
