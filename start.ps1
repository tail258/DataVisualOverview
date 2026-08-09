$ErrorActionPreference = "Stop"
chcp 65001 > $null
$OutputEncoding = [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$virtualEnvironment = Join-Path $projectRoot ".venv"
$pythonPath = Join-Path $virtualEnvironment "Scripts\python.exe"

if (-not (Test-Path -LiteralPath $pythonPath)) {
    Write-Host "First run: creating an isolated Python environment..."
    $pythonLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pythonLauncher) {
        & py -3.11 -m venv $virtualEnvironment
    }
    else {
        & python -m venv $virtualEnvironment
    }
}

Write-Host "Checking Python visualization libraries..."
& $pythonPath -m pip install --disable-pip-version-check -r (Join-Path $projectRoot "backend\requirements.txt")

$frontendPath = Join-Path $projectRoot "frontend"
if (-not (Test-Path -LiteralPath (Join-Path $frontendPath "node_modules"))) {
    Write-Host "First run: installing frontend packages..."
    Push-Location $frontendPath
    try {
        npm install
    }
    finally {
        Pop-Location
    }
}

Write-Host "Building the web interface..."
Push-Location $frontendPath
try {
    npm run build
}
finally {
    Pop-Location
}

Write-Host ""
Write-Host "AI 可视化实验台已就绪：http://127.0.0.1:8000"
Write-Host "Keep this window open. Press Ctrl+C to stop the website."
Set-Location (Join-Path $projectRoot "backend")
& $pythonPath -m uvicorn app.main:app --host 127.0.0.1 --port 8000
