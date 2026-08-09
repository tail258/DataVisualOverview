$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$apiBase = "http://127.0.0.1:8000/api/projects"
$utf8 = New-Object System.Text.UTF8Encoding($false)

$demos = @(
    @{
        Directory = "sales-trend"
        TitlePoints = @(0x79bb, 0x7ebf, 0x6f14, 0x793a, 0xff5c, 0x9500, 0x552e, 0x8d8b, 0x52bf, 0x5b9e, 0x9a8c)
    },
    @{
        Directory = "urban-night-pulse"
        TitlePoints = @(0x516c, 0x7f51, 0x6f14, 0x793a, 0xff5c, 0x57ce, 0x5e02, 0x591c, 0x95f4, 0x8109, 0x51b2)
    },
    @{
        Directory = "coastal-ecology"
        TitlePoints = @(0x516c, 0x7f51, 0x6f14, 0x793a, 0xff5c, 0x8fd1, 0x6d77, 0x751f, 0x6001, 0x5256, 0x9762)
    }
)

try {
    $webClient = New-Object System.Net.WebClient
    $webClient.Encoding = [System.Text.Encoding]::UTF8
    $webClient.Proxy = [System.Net.GlobalProxySelection]::GetEmptyWebProxy()
    $projectListJson = $webClient.DownloadString($apiBase)
    $existingTitles = @($projectListJson | ConvertFrom-Json | ForEach-Object { $_.title })
}
catch {
    Write-Error "Cannot connect to the local service. Run the launcher first."
    exit 1
}

foreach ($demo in $demos) {
    $title = -join ($demo.TitlePoints | ForEach-Object { [char]$_ })
    if ($existingTitles -contains $title) {
        Write-Host "Offline demo already exists: $title"
        continue
    }

    $directory = Join-Path $projectRoot ("demo\" + $demo.Directory)
    $codePath = Join-Path $directory "code.py"
    $parametersPath = Join-Path $directory "parameters.json"
    $code = [System.IO.File]::ReadAllText($codePath, [System.Text.Encoding]::UTF8)
    $parametersJson = [System.IO.File]::ReadAllText($parametersPath, [System.Text.Encoding]::UTF8)
    $payload = '{"title":' + ($title | ConvertTo-Json -Compress) + ',"code":' + ($code | ConvertTo-Json -Compress) + ',"parameters":' + $parametersJson + '}'

    try {
        $webClient.Headers[[System.Net.HttpRequestHeader]::ContentType] = "application/json; charset=utf-8"
        $responseBytes = $webClient.UploadData($apiBase, "POST", $utf8.GetBytes($payload))
        $created = $utf8.GetString($responseBytes) | ConvertFrom-Json
        $existingTitles += $title
        Write-Host "Offline demo created: $title ($($created.id))"
    }
    catch {
        Write-Error "Failed to create offline demo ${title}: $($_.Exception.Message)"
        exit 1
    }
}
