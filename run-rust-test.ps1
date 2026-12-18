$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path $PSScriptRoot).Path
$venvPython = Join-Path $repoRoot '.venv/Scripts/python.exe'

if (-not (Test-Path $venvPython)) {
    python -m venv (Join-Path $repoRoot '.venv')
    if ($LASTEXITCODE -ne 0) { throw "Virtual environment creation failed: $LASTEXITCODE" }
}

& $venvPython -m pip install -r (Join-Path $repoRoot 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed: $LASTEXITCODE" }

if (-not $env:OK_WW_RUNTIME) { $env:OK_WW_RUNTIME = 'rust' }
& $venvPython (Join-Path $repoRoot 'main.py') @args
exit $LASTEXITCODE
