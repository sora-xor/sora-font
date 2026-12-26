#requires -Version 5.1
# Run in a fresh Windows PowerShell process so WPF has no cached private fonts.
[CmdletBinding()]
param(
    [string]$Fonts = (Join-Path $PSScriptRoot '..\fonts'),
    [string]$OutputDirectory = (Join-Path $PSScriptRoot '..\.build\multilingual-windows'),
    [switch]$Lightweight
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or $PSVersionTable.PSEdition -ne 'Desktop') {
    throw 'Run with powershell.exe -NoProfile -STA -File .\sources\check_multilingual_windows.ps1 on Windows.'
}
if ([Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') { throw 'Start PowerShell with -STA.' }
Add-Type -AssemblyName WindowsBase, PresentationCore, PresentationFramework, System.Xaml, System.Windows.Forms, System.Drawing
$references = @(
    [System.Uri].Assembly.Location
    [System.Windows.Point].Assembly.Location
    [System.Windows.Media.DrawingGroup].Assembly.Location
    [System.Windows.FrameworkElement].Assembly.Location
    [System.Xaml.XamlReader].Assembly.Location
    [System.Windows.Forms.TextBox].Assembly.Location
    [System.Drawing.Bitmap].Assembly.Location
)
$code = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'check_multilingual_windows.cs') -Raw -Encoding UTF8
Add-Type -ReferencedAssemblies $references -TypeDefinition $code

if ($Lightweight) {
    if (-not $PSBoundParameters.ContainsKey('Fonts')) {
        $Fonts = Join-Path $PSScriptRoot '..\lightweight'
    }
    if (-not $PSBoundParameters.ContainsKey('OutputDirectory')) {
        $OutputDirectory = Join-Path $PSScriptRoot '..\.build\lightweight-windows'
    }
}
$root = (Get-Item -LiteralPath $Fonts).FullName
# A checkout with a mix of builds can have the right filename and family name.
# The lightweight package carries its own manifest, including for explicit -Fonts paths.
$expected = @{}
if ($Lightweight) {
    foreach ($line in (Get-Content -LiteralPath (Join-Path $root 'SHA256SUMS') -Encoding UTF8)) {
        if ($line -match '^([0-9a-f]{64})  (otf/(?:SoraText|SoraInnerAsia)/[^/]+\.otf)$') {
            $expected.Add($Matches[2], $Matches[1])
        }
    }
    if ($expected.Count -ne 32) { throw 'Expected 32 lightweight desktop fonts in SHA256SUMS.' }
} elseif (-not $PSBoundParameters.ContainsKey('Fonts')) {
    $manifest = Join-Path $root '..\documentation\Multilingual.sha256'
    foreach ($line in (Get-Content -LiteralPath $manifest -Encoding UTF8)) {
        if ($line -match '^([0-9a-f]{64})  fonts/((?:ttf|otf|variable)/.+)$') {
            $expected.Add($Matches[2], $Matches[1])
        }
    }
    if ($expected.Count -ne 34) { throw 'Expected 34 desktop fonts in Multilingual.sha256.' }
}
$folder = [IO.Directory]::CreateDirectory($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory))
[SoraWindows]::SampleRows() | Set-Content -LiteralPath (Join-Path $folder.FullName 'samples.txt') -Encoding UTF8
$weights = 'Thin', 'ExtraLight', 'Light', 'Regular', 'Medium', 'SemiBold', 'Bold', 'ExtraBold'
$formats = if ($Lightweight) { 'pair' } else { 'variable', 'ttf', 'otf' }
$results = foreach ($format in $formats) {
    foreach ($weight in 100, 200, 300, 400, 500, 600, 700, 800) {
        # WPF exposes these variable faces at their default weight.
        if ($format -eq 'variable' -and $weight -ne 400) { continue }
        foreach ($italic in $false, $true) {
            $style = $weights[$weight / 100 - 1]
            if ($italic) { $style = if ($weight -eq 400) { 'Italic' } else { "${style}Italic" } }
            if ($format -eq 'pair') {
                $pair = @("otf/SoraText/SoraText-$style.otf", "otf/SoraInnerAsia/SoraInnerAsia-$style.otf")
                $files = @($pair | ForEach-Object { Join-Path $root $_ })
                $png = Join-Path $folder.FullName "WPF-pair-$style.png"
                $hashes = @{}
                $detail = ''
                try {
                    for ($i = 0; $i -lt 2; $i++) {
                        $hash = (Get-FileHash -LiteralPath $files[$i] -Algorithm SHA256).Hash
                        $hashes[$pair[$i]] = $hash
                        if ($expected[$pair[$i]] -ne $hash) { throw "Checksum mismatch for $($pair[$i])." }
                    }
                    [SoraWindows]::DrawProof($files[0], $files[1], $png, $weight, $italic)
                    Write-Host "PASS WPF pair $style"
                } catch {
                    $detail = $_.Exception.GetBaseException().Message
                    Write-Warning "FAIL WPF pair $style $detail"
                }
                foreach ($member in $pair) {
                    [pscustomobject]@{
                        App = 'WPF'
                        File = $member
                        SHA256 = $hashes[$member]
                        Result = if ($detail) { 'FAIL' } else { 'PASS' }
                        Detail = $detail
                        Proof = if (-not $detail) { [IO.Path]::GetFileName($png) }
                    }
                }
                continue
            }
            $name = if ($format -ne 'variable') { "Sora-$style.$format" }
                    elseif ($italic) { 'Sora-Italic[wght].ttf' } else { 'Sora[wght].ttf' }
            $file = Join-Path (Join-Path $root $format) $name
            $legacy = if ($weight -in 400, 700) { 'Sora' } else { 'Sora ' + $weights[$weight / 100 - 1] }
            foreach ($app in 'WPF', 'Win32') {
                if ($app -eq 'Win32' -and $format -ne 'ttf') { continue }
                $png = Join-Path $folder.FullName "$app-$format-$style.png"
                $hash = ''
                $detail = ''
                try {
                    $hash = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
                    if ($expected.Count -and $expected["$format/$name"] -ne $hash) {
                        throw "Checksum mismatch for $format/$name. Check the font and manifest revisions."
                    }
                    if ($app -eq 'WPF') { [SoraWindows]::Wpf($file, $png, $weight, $italic) }
                    else { [SoraWindows]::Win32($file, $png, $weight, $italic, $legacy) }
                    Write-Host "PASS $app $format $style"
                } catch {
                    $detail = $_.Exception.GetBaseException().Message
                    Write-Warning "FAIL $app $format $style $detail"
                }
                [pscustomobject]@{
                    App = $app
                    File = "$format/$name"
                    SHA256 = $hash
                    Result = if ($detail) { 'FAIL' } else { 'PASS' }
                    Detail = $detail
                    Proof = if (-not $detail) { [IO.Path]::GetFileName($png) }
                }
            }
        }
    }
}
$results | Export-Csv -LiteralPath (Join-Path $folder.FullName 'results.csv') -NoTypeInformation -Encoding UTF8
$failed = @($results | Where-Object Result -eq 'FAIL').Count
$summary = @(
    "Sora multilingual desktop checks, $([DateTime]::UtcNow.ToString('u'))"
    "OS $([Environment]::OSVersion.VersionString), Windows PowerShell $($PSVersionTable.PSVersion)"
    "WPF $(@($results | Where-Object App -eq 'WPF').Count) faces, Win32 Edit $(@($results | Where-Object App -eq 'Win32').Count) faces"
    "$([SoraWindows]::SampleCount) samples per proof, $failed failed face checks"
    'WPF validates actual glyph runs.'
    if (-not $Lightweight) { 'Edit validates the selected GDI font and visible ink.' }
    'Inspect rows 24-27 in each proof for marks touching parentheses. See samples.txt and TODO.md.'
)
$summary | Set-Content -LiteralPath (Join-Path $folder.FullName 'summary.txt') -Encoding UTF8
$summary | Write-Host
$expectedRows = if ($Lightweight) { 32 } else { 50 }
if ($failed -or $results.Count -ne $expectedRows) { throw "Inspect results.csv in $($folder.FullName)" }
