param(
    [switch]$Backend,
    [switch]$Prototype,
    [switch]$SandboxDemo,
    [switch]$ConfigureGmail,
    [ValidateRange(1, 65535)][int]$Port = 8000
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$demoPath = Join-Path $PSScriptRoot '.moc-payment-demo.json'
$gmailPath = Join-Path $PSScriptRoot '.moc-gmail.xml'
if (-not ($Backend -or $Prototype -or $PSBoundParameters.ContainsKey('SandboxDemo')) -and (Test-Path -LiteralPath $demoPath)) {
    $SandboxDemo = $true
}
if ($SandboxDemo -and -not $PSBoundParameters.ContainsKey('Port')) {
    $Port = 8001
}
$projectPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $projectPython)) {
    $projectPython = 'python'
}

. (Join-Path $PSScriptRoot 'deploy\gmail-environment.ps1')

if ($ConfigureGmail) {
    if ($Prototype) { throw 'Gmail requires the Django backend.' }
    Write-Host 'Use the Gmail account you want MOC Fashion to send from.'
    $sender = (Read-Host 'Gmail sender address').Trim()
    if ($sender -notmatch '^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$') { throw 'Enter a valid email address.' }
    $appPassword = Read-Host 'Google App Password (hidden)' -AsSecureString
    $gmail = [PSCredential]::new($sender, $appPassword)
    Set-MocGmailEnvironment $gmail
    if ($env:MOC_SMTP_PASSWORD -notmatch '^[A-Za-z0-9]{16}$') { throw 'Google App Password must contain 16 characters.' }
    $smtpCheck = 'from django.core.mail import get_connection; connection = get_connection(); connection.open(); connection.close()'
    & $projectPython -X utf8 manage.py shell --settings=config.settings_sqlserver --command $smtpCheck
    if ($LASTEXITCODE -ne 0) { throw 'Gmail authentication failed. The previous server is still available.' }
    # Export-Clixml uses Windows DPAPI for the SecureString, tied to this Windows user and machine.
    $gmail | Export-Clixml -LiteralPath $gmailPath
    Write-Host 'Gmail SMTP authenticated and saved for this Windows user.'
    $owners = @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique)
    foreach ($ownerId in $owners) {
        $runningProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$ownerId"
        if ($runningProcess.CommandLine -notlike "*$projectPython*" -or
            $runningProcess.CommandLine -notmatch "manage\.py\s+runserver\s+127\.0\.0\.1:$Port(?:\s|$)") {
            throw "Port $Port is in use by a different process."
        }
        Stop-Process -Id $ownerId
        Wait-Process -Id $ownerId -Timeout 8 -ErrorAction SilentlyContinue
    }
} elseif (-not $Prototype -and -not $env:MOC_SMTP_USER -and -not $env:MOC_EMAIL_BACKEND -and
          (Test-Path -LiteralPath $gmailPath)) {
    Set-MocGmailEnvironment (Import-Clixml -LiteralPath $gmailPath)
}

$serverOptions = @('manage.py', 'runserver', "127.0.0.1:$Port")
if ($Prototype -and ($Backend -or $SandboxDemo)) { throw 'Chọn một chế độ chạy duy nhất.' }
if ($SandboxDemo) {
    if (-not (Test-Path -LiteralPath $demoPath)) { throw 'Thiếu tệp .moc-payment-demo.json.' }
    try {
        $running = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/v1/payment-methods/" -TimeoutSec 2
    } catch {
        $running = $null
    }
    $enabled = @($running.data | Where-Object sandbox_cuc_bo | Select-Object -ExpandProperty nha_cung_cap)
    if (-not $ConfigureGmail -and $enabled -contains 'MOMO' -and $enabled -contains 'ZALOPAY') {
        Write-Host "Moc Fashion: http://127.0.0.1:$Port/"
        exit 0
    }
    $demo = Get-Content -LiteralPath $demoPath -Raw -Encoding UTF8 | ConvertFrom-Json
    foreach ($setting in @(
        'MOC_MOMO_PARTNER_CODE', 'MOC_MOMO_ACCESS_KEY', 'MOC_MOMO_SECRET_KEY',
        'MOC_ZALOPAY_APP_ID', 'MOC_ZALOPAY_KEY1'
    )) {
        if (-not $demo.$setting) { throw "Thiếu thiết lập $setting trong tệp demo." }
        [Environment]::SetEnvironmentVariable($setting, [string]$demo.$setting, 'Process')
    }
    $env:MOC_DEBUG = '1'
    $env:MOC_ALLOWED_HOSTS = '127.0.0.1,localhost,[::1]'
    $env:MOC_PAYMENT_PUBLIC_ORIGIN = ''
    $env:MOC_PAYMENT_LOCAL_DEMO_ORIGIN = "http://127.0.0.1:$Port"
    $env:MOC_ZALOPAY_KEY2 = [string]$demo.MOC_ZALOPAY_KEY2
    $serverOptions += '--noreload'
}
if ($Prototype) { $serverOptions += '--settings=config.settings' }
else { $serverOptions += '--settings=config.settings_sqlserver' }
Write-Host "Moc Fashion: http://127.0.0.1:$Port/"
& $projectPython @serverOptions
exit $LASTEXITCODE
