$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$backend = Join-Path $root 'backend'
$venvPython = Join-Path $backend '.venv\Scripts\python.exe'

if (-not (Test-Path $venvPython)) {
    python -m venv (Join-Path $backend '.venv')
}
& $venvPython -m pip install -r (Join-Path $backend 'requirements.txt')
Push-Location $root
npm install
Pop-Location
Write-Host 'Setup complete. Run .\start.ps1 or use the VS Code task “Start Workscope”.' -ForegroundColor Green
