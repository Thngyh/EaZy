#Requires -Version 5.1
[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$eazyRoot = Split-Path -Parent $PSScriptRoot
$eazyApp = Join-Path $eazyRoot 'apps/flutter'
$eazyGenerated = $null

function Invoke-EaZyFlutter {
    param([Parameter(Mandatory = $true)][string[]]$FlutterArguments)
    & flutter @FlutterArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Flutter command failed with exit code $LASTEXITCODE. Bootstrap stopped."
    }
}

if (-not (Get-Command flutter -ErrorAction SilentlyContinue)) {
    throw 'Flutter SDK 3.47.8 (Dart 3.13.7) is required; flutter is not on PATH.'
}
$eazyVersionOutput = & flutter --version --machine
if ($LASTEXITCODE -ne 0) {
    throw 'Could not read the installed Flutter SDK version.'
}
$eazyVersion = ($eazyVersionOutput -join "`n") | ConvertFrom-Json
if ($eazyVersion.frameworkVersion -ne '3.47.8' -or ($eazyVersion.dartSdkVersion -split '\s+')[0] -ne '3.13.7') {
    throw 'Use the pinned Flutter SDK 3.47.8 (Dart 3.13.7) before generating platform files.'
}
Write-Output 'Using Flutter 3.47.8 / Dart 3.13.7.'

try {
    $eazyAndroid = Join-Path $eazyApp 'android'
    if (-not (Test-Path (Join-Path $eazyAndroid 'settings.gradle.kts'))) {
        $eazyGenerated = Join-Path ([IO.Path]::GetTempPath()) ('eazy-flutter-' + [Guid]::NewGuid().ToString('N'))
        Invoke-EaZyFlutter -FlutterArguments @(
            'create', '--no-pub', '--platforms=android,web', '--project-name', 'eazy',
            '--org', 'my.eazy.fyp2', $eazyGenerated
        )
        New-Item -ItemType Directory -Force -Path $eazyAndroid | Out-Null
        Get-ChildItem -LiteralPath (Join-Path $eazyGenerated 'android') -Force |
            Copy-Item -Destination $eazyAndroid -Recurse -Force
    }
    $eazyDebug = Join-Path $eazyAndroid 'app/src/debug'
    $eazyXml = Join-Path $eazyDebug 'res/xml'
    New-Item -ItemType Directory -Force -Path $eazyXml | Out-Null
    Copy-Item -LiteralPath (Join-Path $eazyApp 'platform_templates/AndroidManifest.debug.xml') -Destination (Join-Path $eazyDebug 'AndroidManifest.xml') -Force
    Copy-Item -LiteralPath (Join-Path $eazyApp 'platform_templates/eazy_local_network.xml') -Destination (Join-Path $eazyXml 'eazy_local_network.xml') -Force
    Push-Location $eazyApp
    try {
        if (Test-Path 'pubspec.lock') {
            Invoke-EaZyFlutter -FlutterArguments @('pub', 'get', '--enforce-lockfile')
        } else {
            Invoke-EaZyFlutter -FlutterArguments @('pub', 'get')
        }
    } finally {
        Pop-Location
    }
} finally {
    if ($eazyGenerated -and (Test-Path -LiteralPath $eazyGenerated)) {
        Remove-Item -LiteralPath $eazyGenerated -Recurse -Force
    }
}
Write-Output 'Native Android template and package lock prepared. Review generated files before committing.'
