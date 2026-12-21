# Start the complete project on this machine using Docker Desktop.
$ErrorActionPreference = 'Stop'

function New-RandomValue {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
    } finally {
        $rng.Dispose()
    }
    return [BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
}

Push-Location $PSScriptRoot
try {
    docker info --format '{{.ServerVersion}}' 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw 'Open Docker Desktop and wait until the Docker engine is running.'
    }
    if (-not (Test-Path -LiteralPath '.env.local')) {
        $settings = Get-Content -LiteralPath '.env.local.example' -Raw
        $settings = $settings -replace '(?m)^MOC_SECRET_KEY=(?=\r?$)', ('MOC_SECRET_KEY=' + (New-RandomValue))
        $settings = $settings -replace '(?m)^MOC_SA_PASSWORD=(?=\r?$)', ('MOC_SA_PASSWORD=Moc!9' + (New-RandomValue))
        $settings = $settings -replace '(?m)^MOC_DB_PASSWORD=(?=\r?$)', ('MOC_DB_PASSWORD=Moc!9' + (New-RandomValue))
        Set-Content -LiteralPath '.env.local' -Value $settings -Encoding ascii
    }
    docker compose --env-file .env.local -f compose.local.yaml up --build -d
    if ($LASTEXITCODE -ne 0) {
        throw 'Compose could not start the site. See the Docker output above.'
    }
} finally {
    Pop-Location
}
