param([ValidateRange(1024,65535)][int]$Port = 8080)

$ErrorActionPreference = 'Stop'
$ProjectDir = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectDir
$DemoDir = Join-Path $ProjectDir '.qa\cloudflare-demo'
[void](New-Item -ItemType Directory -Force -Path $DemoDir)

. (Join-Path $PSScriptRoot 'gmail-environment.ps1')
$GmailFile = Join-Path $ProjectDir '.moc-gmail.xml'
if (-not $env:MOC_SMTP_USER -and -not $env:MOC_SMTP_PASSWORD -and (Test-Path -LiteralPath $GmailFile)) {
    Set-MocGmailEnvironment (Import-Clixml -LiteralPath $GmailFile)
}
if (-not $env:MOC_SMTP_USER -or -not $env:MOC_SMTP_PASSWORD) {
    Write-Warning 'Configure Gmail or supply SMTP credentials to send verification codes.'
}

$PaymentFile = Join-Path $ProjectDir '.moc-payment-demo.json'
if (Test-Path -LiteralPath $PaymentFile) {
    $Sandbox = Get-Content -LiteralPath $PaymentFile -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($Setting in @('MOC_MOMO_PARTNER_CODE', 'MOC_MOMO_ACCESS_KEY', 'MOC_MOMO_SECRET_KEY',
                           'MOC_ZALOPAY_APP_ID', 'MOC_ZALOPAY_KEY1', 'MOC_ZALOPAY_KEY2')) {
        if ($Sandbox.$Setting -and -not [Environment]::GetEnvironmentVariable($Setting, 'Process')) {
            [Environment]::SetEnvironmentVariable($Setting, [string]$Sandbox.$Setting, 'Process')
        }
    }
}

$Docker = (Get-Command docker.exe -ErrorAction SilentlyContinue).Source
if (-not $Docker) { $Docker = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\resources\bin\docker.exe' }
if (-not (Test-Path -LiteralPath $Docker)) { throw 'Docker Desktop CLI is missing.' }
$Engine = & $Docker info --format '{{.OSType}}'
if ($LASTEXITCODE -ne 0 -or $Engine -ne 'linux') { throw 'Start the Docker Desktop Linux engine first.' }

$Cloudflared = (Get-Command cloudflared.exe -ErrorAction SilentlyContinue).Source
if (-not $Cloudflared) { $Cloudflared = Join-Path $ProjectDir '.qa\cloudflared.exe' }
if (-not (Test-Path -LiteralPath $Cloudflared)) { throw 'cloudflared.exe is missing.' }

function New-DemoSecret {
    $Bytes = [byte[]]::new(24)
    $Generator = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $Generator.GetBytes($Bytes) } finally { $Generator.Dispose() }
    [Convert]::ToBase64String($Bytes).TrimEnd('=').Replace('+','-').Replace('/','_')
}

$StateFile = Join-Path $DemoDir 'docker-tunnel.json'
$State = if (Test-Path -LiteralPath $StateFile) { Get-Content -LiteralPath $StateFile -Raw -Encoding UTF8 | ConvertFrom-Json }
$ActiveTunnel = if ($State -and $State.Port -eq $Port) { Get-Process -Id $State.ProcessId -ErrorAction SilentlyContinue }
if (-not $ActiveTunnel -or $ActiveTunnel.Path -ne $Cloudflared) {
    if (Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue) {
        $Proxy = & $Docker ps --filter 'label=com.docker.compose.project=mocfashion-tunnel' --filter 'label=com.docker.compose.service=proxy' --format '{{.ID}}'
        $Bindings = if ($LASTEXITCODE -eq 0 -and $Proxy -is [string]) { & $Docker port $Proxy 80/tcp }
        if ($Bindings -ne "127.0.0.1:$Port" -or $Bindings -isnot [string]) {
            throw "Port $Port already serves another origin. Choose a free port with -Port."
        }
    }
    $Log = Join-Path $DemoDir 'docker-tunnel.stderr.log'
    $Out = Join-Path $DemoDir 'docker-tunnel.stdout.log'
    $Process = Start-Process -FilePath $Cloudflared -ArgumentList 'tunnel','--no-autoupdate','--protocol','http2','--url',"http://127.0.0.1:$Port" -WorkingDirectory $DemoDir -WindowStyle Hidden -RedirectStandardOutput $Out -RedirectStandardError $Log -PassThru
    $Deadline = (Get-Date).AddSeconds(60)
    do {
        $LogText = [string](Get-Content -LiteralPath $Log -Raw -ErrorAction SilentlyContinue)
        $Address = [regex]::Match($LogText,'https://[a-z0-9-]+\.trycloudflare\.com').Value
        if ($Address -and $LogText -match 'Registered tunnel connection') { break }
        if ($Process.HasExited) { throw "cloudflared stopped. Check $Log." }
        Start-Sleep -Milliseconds 700
    } until ((Get-Date) -gt $Deadline)
    if (-not $Address -or $LogText -notmatch 'Registered tunnel connection') { throw "Quick Tunnel did not connect. Check $Log." }
    $State = [pscustomobject]@{ ProcessId = $Process.Id; Port = $Port; Url = $Address }
    $State | ConvertTo-Json | Set-Content -LiteralPath $StateFile -Encoding UTF8
}
$Domain = ([uri]$State.Url).Host
if ($Domain -notmatch '^[a-z0-9-]+\.trycloudflare\.com$') { throw 'Invalid quick tunnel hostname.' }

$SecretsFile = Join-Path $DemoDir '.compose-secrets'
if (-not (Test-Path -LiteralPath $SecretsFile)) {
    @("MOC_SECRET_KEY=$((New-DemoSecret)+(New-DemoSecret))","MOC_SA_PASSWORD=Aa1_$(New-DemoSecret)","MOC_DB_PASSWORD=Aa1_$(New-DemoSecret)") |
        Set-Content -LiteralPath $SecretsFile -Encoding ASCII
}
$EnvFile = Join-Path $DemoDir '.env.tunnel'
@("MOC_DOMAIN=$Domain","MOC_TUNNEL_PORT=$Port") + @(Get-Content -LiteralPath $SecretsFile) |
    Set-Content -LiteralPath $EnvFile -Encoding ASCII

$CredentialsPath = Join-Path $DemoDir 'test-accounts.json'
if (-not (Test-Path -LiteralPath $CredentialsPath)) {
    $Credentials = [ordered]@{}
    foreach ($RoleAccount in @('khach001','khach002','khach003','nv001','ql001','admin001')) {
        $Credentials["$RoleAccount@mocfashion-demo.example"] = 'Moc1!' + (New-DemoSecret)
    }
    $Credentials | ConvertTo-Json | Set-Content -LiteralPath $CredentialsPath -Encoding ASCII
}

$Compose = @('compose','--project-name','mocfashion-tunnel','--env-file',$EnvFile,'-f','compose.yaml','-f','compose.tunnel.yaml')
& $Docker @Compose up --build --wait --wait-timeout 300 -d
if ($LASTEXITCODE -ne 0) { throw 'Could not start the Docker demo.' }
Get-Content -LiteralPath $CredentialsPath -Raw -Encoding UTF8 | & $Docker @Compose exec -T web python -m deploy.prepare_tunnel_demo
if ($LASTEXITCODE -ne 0) { throw 'Could not prepare the synthetic demo data.' }
$StoreResponse = Invoke-WebRequest -UseBasicParsing -Uri $State.Url -TimeoutSec 20
if ($StoreResponse.StatusCode -ne 200 -or $StoreResponse.Content -notmatch 'js/shop/site\.js') { throw 'The public URL did not serve the storefront.' }
Write-Output $State.Url
Write-Output "Demo accounts: $CredentialsPath"
