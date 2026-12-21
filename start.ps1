$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$backend = Join-Path $root 'backend'
$venvPython = Join-Path $backend '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    Write-Host 'Backend environment not found. Follow the README setup steps first.' -ForegroundColor Yellow
    exit 1
}
Set-Location $root
$builtIndex = Join-Path $root 'dist\index.html'
$sourceFiles = @(Get-ChildItem (Join-Path $root 'src') -Recurse -File)
$sourceFiles += @(Get-Item (Join-Path $root 'index.html'), (Join-Path $root 'vite.config.ts'), (Join-Path $root 'package.json'), (Join-Path $root 'scripts\build-local.mjs'))
$needsBuild = -not (Test-Path $builtIndex)
if (-not $needsBuild) {
    $builtTime = (Get-Item $builtIndex).LastWriteTimeUtc
    $needsBuild = @($sourceFiles | Where-Object { $_.LastWriteTimeUtc -gt $builtTime }).Count -gt 0
}
if ($needsBuild) {
    Write-Host 'Preparing the Workscope frontend...' -ForegroundColor Cyan
    npm run build:local
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
Start-Process powershell -ArgumentList @('-NoExit','-Command',"Set-Location '$backend'; & '$venvPython' run.py")
npm run preview -- --port 5173 --strictPort
