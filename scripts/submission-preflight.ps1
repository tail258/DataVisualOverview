$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
$frontend = Join-Path $root "frontend"
$localNoProxy = "127.0.0.1,localhost"
if ([string]::IsNullOrWhiteSpace($env:NO_PROXY)) {
    $env:NO_PROXY = $localNoProxy
}
elseif (-not $env:NO_PROXY.Contains("127.0.0.1")) {
    $env:NO_PROXY = $env:NO_PROXY + "," + $localNoProxy
}

function Invoke-CheckedStep {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][string]$WorkingDirectory,
        [Parameter(Mandatory = $true)][scriptblock]$Command
    )

    Write-Host "== $Name =="
    Push-Location $WorkingDirectory
    try {
        & $Command
        if ($LASTEXITCODE -ne 0) {
            throw "$Name failed with exit code $LASTEXITCODE"
        }
    }
    finally {
        Pop-Location
    }
}

if (-not (Test-Path -LiteralPath $python)) {
    throw "Missing backend Python: $python"
}

Invoke-CheckedStep -Name "Backend pytest" -WorkingDirectory (Join-Path $root "backend") -Command {
    & $python -m pytest -q
}

Invoke-CheckedStep -Name "Frontend build" -WorkingDirectory $root -Command {
    & npm --prefix $frontend run build
}

Invoke-CheckedStep -Name "Frontend Playwright" -WorkingDirectory $root -Command {
    & npm --prefix $frontend run test:e2e
}

Invoke-CheckedStep -Name "React Doctor" -WorkingDirectory $root -Command {
    & npm --prefix $frontend run doctor
}

$requiredFiles = @(
    "demo\README.md",
    "demo\prepare-demo.ps1",
    "demo\sales-trend\sample.csv",
    "demo\sales-trend\ai-input.md",
    "demo\sales-trend\code.py",
    "demo\sales-trend\parameters.json",
    "demo\urban-night-pulse\data.csv",
    "demo\urban-night-pulse\metadata.json",
    "demo\urban-night-pulse\code.py",
    "demo\urban-night-pulse\parameters.json",
    "demo\coastal-ecology\data.csv",
    "demo\coastal-ecology\metadata.json",
    "demo\coastal-ecology\code.py",
    "demo\coastal-ecology\parameters.json",
    "scripts\generate_showcase_data.py",
    "docs\assets\home.png",
    "docs\assets\workspace.png",
    "submission\demo-fallback.webm",
    "submission-kit\README.md",
    "README.md"
)

foreach ($relativePath in $requiredFiles) {
    $absolutePath = Join-Path $root $relativePath
    if (-not (Test-Path -LiteralPath $absolutePath -PathType Leaf)) {
        throw "Missing submission asset: $relativePath"
    }
}
Write-Host ("Required assets: {0}" -f $requiredFiles.Count)

$submissionKitPath = Join-Path $root "submission-kit"
$submissionDocs = @(Get-ChildItem -LiteralPath $submissionKitPath -File -Filter "*.md")
if ($submissionDocs.Count -lt 5) {
    throw "Submission kit must contain at least 5 Markdown files"
}
Write-Host ("Submission kit documents: {0}" -f $submissionDocs.Count)

$scanRoots = @(
    "README.md",
    "demo",
    "docs",
    "submission-kit",
    "scripts",
    "backend\app",
    "backend\tests",
    "frontend\src",
    "frontend\tests",
    "frontend\package.json"
)
$scanFiles = @()
foreach ($scanRoot in $scanRoots) {
    $scanPath = Join-Path $root $scanRoot
    if (Test-Path -LiteralPath $scanPath -PathType Leaf) {
        $scanFiles += Get-Item -LiteralPath $scanPath
    }
    elseif (Test-Path -LiteralPath $scanPath -PathType Container) {
        $scanFiles += Get-ChildItem -LiteralPath $scanPath -File -Recurse
    }
}

$secretPatterns = @(
    "sk-[A-Za-z0-9_-]{20,}",
    "(?i)(AI_API_KEY|DASHSCOPE_API_KEY)\s*=\s*(?!your|你的|placeholder|changeme|example|replace-with|<|\$\{)[^\s#]{8,}"
)
$secretHits = @()
foreach ($file in $scanFiles) {
    foreach ($pattern in $secretPatterns) {
        $secretHits += @(Select-String -LiteralPath $file.FullName -Pattern $pattern -ErrorAction SilentlyContinue)
    }
}
if ($secretHits.Count -gt 0) {
    foreach ($hit in $secretHits) {
        Write-Error ("Suspicious credential at {0}:{1}" -f $hit.Path, $hit.LineNumber)
    }
    throw "Credential scan failed"
}
Write-Host ("Credential scan: no suspicious matches across {0} files" -f $scanFiles.Count)
Write-Host "SUBMISSION PREFLIGHT PASSED"
