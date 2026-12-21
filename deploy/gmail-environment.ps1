function Set-MocGmailEnvironment([PSCredential]$Credential) {
    $env:MOC_EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    $env:MOC_SMTP_HOST = 'smtp.gmail.com'
    $env:MOC_SMTP_PORT = '587'
    $env:MOC_SMTP_TLS = '1'
    $env:MOC_SMTP_USER = $Credential.UserName
    $env:MOC_EMAIL_FROM = "Moc Fashion <$($Credential.UserName)>"
    $env:MOC_SMTP_PASSWORD = $Credential.GetNetworkCredential().Password -replace '\s', ''
}
