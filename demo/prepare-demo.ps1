$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$codePath = Join-Path $projectRoot "demo\sales-trend\code.py"
$parametersPath = Join-Path $projectRoot "demo\sales-trend\parameters.json"
$apiBase = "http://127.0.0.1:8000/api/projects"
$title = -join (0x79bb, 0x7ebf, 0x6f14, 0x793a, 0xff5c, 0x9500, 0x552e, 0x8d8b, 0x52bf, 0x5b9e, 0x9a8c | ForEach-Object { [char]$_ })

try {
    $webClient = New-Object System.Net.WebClient
    $webClient.Encoding = [System.Text.Encoding]::UTF8
    $projectListJson = $webClient.DownloadString($apiBase)
}
catch {
    Write-Error "Cannot connect to the local service. Run the launcher first."
    exit 1
}

if ($projectListJson.Contains($title)) {
    Write-Host "Offline demo already exists."
    exit 0
}

$code = [System.IO.File]::ReadAllText($codePath, [System.Text.Encoding]::UTF8)
$parametersJson = [System.IO.File]::ReadAllText($parametersPath, [System.Text.Encoding]::UTF8)
$payload = '{"title":' + ($title | ConvertTo-Json -Compress) + ',"code":' + ($code | ConvertTo-Json -Compress) + ',"parameters":' + $parametersJson + '}'

try {
    $created = Invoke-RestMethod `
        -Uri $apiBase `
        -Method Post `
        -ContentType "application/json; charset=utf-8" `
        -Body ([System.Text.Encoding]::UTF8.GetBytes($payload))
    Write-Host "Offline demo created: $($created.id)"
}
catch {
    Write-Error "Failed to create the offline demo: $($_.Exception.Message)"
    exit 1
}
