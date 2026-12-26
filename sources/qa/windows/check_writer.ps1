# Run only in an isolated Windows test desktop without any Sora fonts installed.
# The four static fonts are loaded into the current session only and removed on exit.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Program,
    [Parameter(Mandatory=$true)][string]$Fonts,
    [Parameter(Mandatory=$true)][string]$Proof
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$Proof = (Resolve-Path -LiteralPath $Proof).Path
$Program = (Resolve-Path -LiteralPath $Program).Path
$Fonts = (Resolve-Path -LiteralPath $Fonts).Path
if (!(Test-Path -LiteralPath "$Proof\Sora.fodt")) { throw 'Create the test with writer_proof.py first.' }
foreach ($artifact in 'Sora.odt','Sora.pdf','odt.json','fodt.json','session.json') {
    if (Test-Path -LiteralPath (Join-Path $Proof $artifact)) { throw "Use a fresh folder for this run. Found $artifact" }
}
Add-Type -AssemblyName System.Drawing
$installed = New-Object System.Drawing.Text.InstalledFontCollection
if ($installed.Families.Name -contains 'Sora') { throw 'Use a clean Windows test desktop with no installed Sora family.' }
$installed.Dispose()
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class SoraSession {
    [DllImport("gdi32.dll",CharSet=CharSet.Unicode)]
    public static extern int AddFontResource(string path);
    [DllImport("gdi32.dll",CharSet=CharSet.Unicode)]
    public static extern bool RemoveFontResource(string path);
}
'@
$loaded = @()
try {
    $digests = [ordered]@{}
    foreach ($style in 'Regular','Italic','Bold','BoldItalic') {
        $path = Join-Path $Fonts "ttf\Sora-$style.ttf"
        $digests[$style] = (Get-FileHash -LiteralPath $path).Hash
        if ([SoraSession]::AddFontResource($path) -ne 1) { throw "Could not load $path" }
        $loaded += $path
    }
    $version = (Get-Item -LiteralPath "$Program\soffice.exe").VersionInfo.ProductVersion
    $os = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
    [ordered]@{
        Build = "$($os.CurrentBuildNumber).$($os.UBR)"
        Architecture = $env:PROCESSOR_ARCHITECTURE
        Writer = $version
        SHA256 = $digests
    } | ConvertTo-Json | Set-Content -LiteralPath "$Proof\session.json" -Encoding UTF8
    Write-Host "Starting LibreOffice Writer $version"
    & "$Program\python.exe" "$PSScriptRoot\writer_roundtrip.py" $Program $Proof
    if ($LASTEXITCODE -ne 0) { throw "Writer exited with status $LASTEXITCODE" }
    if (!(Test-Path -LiteralPath "$Proof\Sora.pdf")) { throw 'Writer did not create the PDF.' }
} finally {
    foreach ($file in $loaded) {
        if (![SoraSession]::RemoveFontResource($file)) { Write-Warning "Unable to unload $file" }
    }
}
