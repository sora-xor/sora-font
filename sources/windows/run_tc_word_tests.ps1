#requires -Version 5.1
# Run this from the unpacked, self-contained Windows test kit.
[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Test-KitFiles {
    param([string]$Directory)
    $seen = @{}
    foreach ($line in Get-Content -LiteralPath (Join-Path $Directory 'SHA256SUMS')) {
        if ($line -notmatch '^([a-f0-9]{64})  ((?:Desktop/)?[a-zA-Z0-9_][a-zA-Z0-9_.-]*)$') {
            throw 'Invalid file manifest.'
        }
        $hash = $Matches[1]
        $name = $Matches[2]
        if ($seen.ContainsKey($name)) { throw "Duplicate manifest entry for $name" }
        $actual = (Get-FileHash -LiteralPath (Join-Path $Directory $name) -Algorithm SHA256).Hash
        if ($actual -ne $hash) { throw "Different file from the reviewed kit: $name" }
        $seen[$name] = $true
    }
    foreach ($item in 'tc-x86_64.exe','tc-aarch64.exe','check_tc_gdi.ps1','check_tc_print.ps1',
        'check_tc_word.ps1','check_tc_word_xps.ps1','tc_word_cases.json','run_tc_word_tests.ps1') {
        if (!$seen.ContainsKey($item)) { throw "Missing manifest entry for $item" }
    }
    $files = @(Get-ChildItem -LiteralPath (Join-Path $Directory 'Desktop') -File -Force -Filter '*.ttf')
    if ($files.Count -ne 8) { throw 'Expected exactly eight static TTFs.' }
    foreach ($file in $files) {
        if (!$seen.ContainsKey("Desktop/$($file.Name)")) { throw "Unlisted font $($file.Name)" }
    }
}

function Invoke-Check {
    param([string]$Name, [scriptblock]$Test)
    Write-Host "Running $Name"
    try {
        & $Test
        $summary.Tests[$Name] = 'PASS'
        Write-Host "PASS $Name"
    } catch {
        $message = $_.Exception.Message.Replace($PSScriptRoot,'[kit]').Replace($HOME,'[home]')
        $summary.Tests[$Name] = "FAILED - $message"
        Write-Host "FAILED $Name - $message"
    }
    Write-Summary
}

function Write-Summary {
    $summary | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $report -Encoding UTF8
}

if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT -or
    $PSVersionTable.PSEdition -ne 'Desktop' -or ![Environment]::UserInteractive -or
    (Test-Path -LiteralPath 'HKCU:\Software\Wine') -or
    [Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') {
    throw 'Use Windows PowerShell 5.1 on an interactive native Windows desktop.'
}
Test-KitFiles $PSScriptRoot
$ttf = Join-Path $PSScriptRoot 'Desktop'
$cases = Join-Path $PSScriptRoot 'tc_word_cases.json'
$arch = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE }
$exe = switch ($arch) {
    'AMD64' { 'tc-x86_64.exe' }
    'ARM64' { 'tc-aarch64.exe' }
    default { throw "The DirectWrite test needs AMD64 or ARM64 Windows. Found $arch." }
}
$build = Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$session = (Get-Process -Id $PID).SessionId
$name = 'Results-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [Guid]::NewGuid().ToString('N').Substring(0,6)
$folder = [IO.Directory]::CreateDirectory((Join-Path $PSScriptRoot $name)).FullName
$report = Join-Path $folder 'Report.json'
$summary = [ordered]@{
    Status = 'INCOMPLETE'
    WindowsBuild = "$($build.CurrentBuildNumber).$($build.UBR)"
    Architecture = $arch
    FontVersion = '2.101'
    FontAccess = 'Not attempted'
    Tests = [ordered]@{}
    PDFOutlineCheck = 'Separate check using check_tc_word_pdf.py'
}
Write-Host "Writing local test results to $folder"
Write-Summary

Invoke-Check 'System DirectWrite' {
    $lines = @(& (Join-Path $PSScriptRoot $exe) static $ttf)
    $result = $LASTEXITCODE
    $lines | Set-Content -LiteralPath (Join-Path $folder 'DirectWrite.txt') -Encoding UTF8
    if ($result -ne 0 -or @($lines -match 'PASS [0-9]+ ink pixels').Count -ne 8) {
        throw "Expected eight successful renderings. Exit code $result."
    }
}
Invoke-Check 'WPF printing' {
    & (Join-Path $PSScriptRoot 'check_tc_print.ps1') -StaticDir $ttf -OutputXps (Join-Path $folder 'WPF.xps')
}

# A process-private registration cannot reach WINWORD. Load missing families
# for this logon session only. Never replace or unregister an existing family.
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class SoraTCSession {
    [DllImport("gdi32.dll", CharSet=CharSet.Unicode)]
    public static extern int AddFontResourceEx(string path, uint flags, IntPtr reserved);
    [DllImport("gdi32.dll", CharSet=CharSet.Unicode)]
    public static extern bool RemoveFontResourceEx(string path, uint flags, IntPtr reserved);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)]
    static extern bool SendNotifyMessage(IntPtr window, uint message, IntPtr w, IntPtr l);
    public static void Notify() {
        SendNotifyMessage(new IntPtr(0xffff), 0x001d, IntPtr.Zero, IntPtr.Zero);
    }
}
'@
$added = [Collections.Generic.List[string]]::new()
try {
    Invoke-Check 'Session fonts' {
        $collection = [Drawing.Text.InstalledFontCollection]::new()
        try { $existing = @($collection.Families | ForEach-Object { $_.GetName(1033) }) }
        finally { $collection.Dispose() }
        foreach ($row in (Get-Content -LiteralPath $cases -Encoding UTF8 -Raw | ConvertFrom-Json)) {
            if ($existing -contains $row.Family) { continue }
            $path = Join-Path $ttf $row.File
            if ([SoraTCSession]::AddFontResourceEx($path, 0, [IntPtr]::Zero) -lt 1) {
                throw "Could not register $($row.File) temporarily."
            }
            $added.Add($path)
        }
        if ($added.Count) { [SoraTCSession]::Notify() }
        $summary.FontAccess = "$($added.Count) temporary faces, $(8 - $added.Count) preinstalled"
    }
    if ($summary.Tests['Session fonts'] -eq 'PASS') {
        Invoke-Check 'GDI face selection' {
            & (Join-Path $PSScriptRoot 'check_tc_gdi.ps1') -StaticDir $ttf -UseInstalled
        }
    }
    if ($summary.Tests['GDI face selection'] -eq 'PASS') {
        Invoke-Check 'Word save, reopen and export' {
            $word = [IO.Directory]::CreateDirectory((Join-Path $folder 'Word')).FullName
            & (Join-Path $PSScriptRoot 'check_tc_word.ps1') -Cases $cases -OutputDirectory $word 6>&1 |
                ForEach-Object {
                    $text = [string]$_
                    Write-Host $text
                    if ($text -match '^Microsoft Word [0-9]') { $summary['WordVersion'] = $text }
                }
        }
    } else {
        $summary.Tests['Word save, reopen and export'] = 'SKIPPED - exact system font match required'
    }
} finally {
    $left = @()
    foreach ($path in $added) {
        if (![SoraTCSession]::RemoveFontResourceEx($path, 0, [IntPtr]::Zero)) {
            $left += [IO.Path]::GetFileName($path)
        }
    }
    if ($added.Count) { [SoraTCSession]::Notify() }
    if ($left.Count) {
        $summary.Tests['Cleanup'] = "FAILED - sign out to unload: $($left -join ', ')"
    } else { $summary.Tests['Cleanup'] = 'PASS' }
    Write-Summary
}

if ($summary.Tests['Word save, reopen and export'] -eq 'PASS') {
    Invoke-Check 'Word XPS embedded glyphs' {
        & (Join-Path $PSScriptRoot 'check_tc_word_xps.ps1') -Path (Join-Path $folder 'Word\SoraTC-Word.xps') -Cases $cases -StaticDir $ttf
    }
} else { $summary.Tests['Word XPS embedded glyphs'] = 'SKIPPED - Word export required' }

$summary.Status = if ($summary.Tests.Count -eq 7 -and !@($summary.Tests.Values | Where-Object { $_ -ne 'PASS' }).Count) {
    'PASS'
} else { 'CHECK REQUIRED' }
Write-Summary
Write-Host "Report saved to $report"
if ($summary.Status -ne 'PASS') { throw 'At least one Windows or Word test did not pass. See Report.json.' }
Write-Host 'PASS Windows and desktop Word. PDF outline validation is a separate step.'
