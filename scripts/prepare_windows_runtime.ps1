$ErrorActionPreference = 'Stop'
$destination = Join-Path $PSScriptRoot '..\build_out\cache\MicrosoftEdgeWebview2Setup.exe'
New-Item -ItemType Directory -Force (Split-Path $destination) | Out-Null
if (!(Test-Path $destination)) {
    Invoke-WebRequest 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' -OutFile $destination
}
$signature = Get-AuthenticodeSignature $destination
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation') {
    throw 'The WebView2 bootstrapper must have a valid Microsoft publisher signature.'
}
Write-Output 'Verified the Microsoft-signed WebView2 runtime bootstrapper.'
