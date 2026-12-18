$ErrorActionPreference = 'Stop'

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$manifest = Join-Path $PSScriptRoot 'ok-script-runtime/Cargo.toml'
$target = if ($env:CARGO_TARGET_DIR) { $env:CARGO_TARGET_DIR } else { Join-Path $PSScriptRoot 'ok-script-runtime/target' }
$artifact = Join-Path $target 'release/ok_script_runtime.dll'
$destination = Join-Path $repoRoot 'ok_script_runtime.pyd'
$venvPython = Join-Path $repoRoot '.venv/Scripts/python.exe'
if (-not $env:PYO3_PYTHON -and (Test-Path $venvPython)) {
    $env:PYO3_PYTHON = $venvPython
}

cargo build --locked --release --manifest-path $manifest --target-dir $target
if ($LASTEXITCODE -ne 0) {
    throw "Cargo build failed with exit code $LASTEXITCODE"
}
if (-not (Test-Path $artifact)) {
    throw "Rust extension artifact was not created: $artifact"
}
Copy-Item -LiteralPath $artifact -Destination $destination -Force
Write-Host "Installed Rust runtime extension at $destination"
