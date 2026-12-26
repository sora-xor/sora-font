# Functions for the portable Word and PowerPoint test.
# The kit builder prefixes the shared proof functions from check_office_windows.ps1.

function Get-SoraCases {
    $linked = @(Get-ProofCases)
    $linked
    foreach ($style in 'Regular', 'Italic', 'Bold', 'Bold Italic') {
        $rows = @(
            @{Text="Sora / $style"; Size=20; Y=8}
            @{Text='Башҡорт теле'; Size=16; Y=50}
            @{Text='Әә Ғғ Ҙҙ Ҡҡ Ңң Өө Ҫҫ Үү Һһ'; Size=16; Y=84}
            @{Text='₺ ₽ ₸ ₮ ₴ ₹ ₩ ₿'; Size=16; Y=118}
        )
        $positions = @(152,179,214,312,410)
        for ($i=1; $i -le 5; $i++) {
            $base = $linked[0].Rows[$i]
            $rows += @{Text=$base.Text; Size=$base.Size; Y=$positions[$i - 1]}
        }
        # The multilingual line height is 1.84 em, including room for stacked marks.
        foreach ($row in $rows) { $row.Height = [math]::Ceiling($row.Size * 1.84 + 3) }
        [pscustomobject]@{
            Family = 'Sora'
            Style = $style
            Bold = -[int]($style -like '*Bold*')
            Italic = -[int]($style -like '*Italic*')
            Rows = $rows
        }
    }
}

function Get-SoraReferences {
    param([string]$Root)
    $seen = @{}
    foreach ($line in [IO.File]::ReadAllLines((Join-Path $Root 'SHA256SUMS'))) {
        if ($line -notmatch '^([a-f0-9]{64})  ((?:Office/|fonts/ttf/)[A-Za-z0-9 /-]+\.ttf)$') { continue }
        $digest, $name = $Matches[1], $Matches[2]
        if ($seen.ContainsKey($name)) { throw "Duplicate font $name" }
        $seen[$name] = $true
        $path = Join-Path $Root $name
        if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $digest) {
            throw "Unexpected content in $name. Extract the entire test kit again."
        }
        [pscustomobject]@{ Path=$path; Name=$name; Line=$line }
    }
    if ($seen.Count -ne 20) { throw 'The kit needs 20 matching font files.' }
}

function Initialize-SoraFontApi {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class SoraSessionFonts {
    [DllImport("gdi32.dll", CharSet=CharSet.Unicode, ExactSpelling=true)]
    public static extern int AddFontResourceExW(string path, uint flags, IntPtr reserved);
    [DllImport("gdi32.dll", CharSet=CharSet.Unicode, ExactSpelling=true)]
    public static extern bool RemoveFontResourceExW(string path, uint flags, IntPtr reserved);
    [DllImport("user32.dll", CharSet=CharSet.Unicode, ExactSpelling=true)]
    static extern IntPtr SendMessageTimeoutW(IntPtr window, uint message, IntPtr wp, IntPtr lp,
        uint flags, uint timeout, out UIntPtr result);
    public static void Notify() {
        UIntPtr result;
        SendMessageTimeoutW(new IntPtr(0xffff), 0x1d, IntPtr.Zero, IntPtr.Zero, 2, 500, out result);
    }
}
'@
}

function Invoke-SoraApp {
    param([string]$Application, $Cases, [string]$Folder, $Report)
    $test = if ($Application -eq 'Word') { 'New-WordProof' } else { 'New-PowerPointProof' }
    $doc = if ($Application -eq 'Word') { 'docx' } else { 'pptx' }
    Write-Host "Running $Application. Please leave it closed until the test finishes."
    & $test $Cases $Folder 6>&1 | ForEach-Object {
        if ("$_" -match "^$Application (.+)$") { $Report[$Application.ToLowerInvariant()] = $Matches[1] }
        Write-Host "$_"
    }
    foreach ($ext in $doc, 'pdf') {
        $file = Get-Item -LiteralPath (Join-Path $Folder "Sora-$Application.$ext")
        if ($file.Length -lt 1024) { throw "Empty $Application export." }
    }
    if (-not $Report[$Application.ToLowerInvariant()]) { throw "Missing $Application version." }
}

function Invoke-SoraSession {
    param([string]$Root)
    $utf8 = [Text.UTF8Encoding]::new($false)
    $run = 'Sora-Results-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0,6)
    $folder = [IO.Directory]::CreateDirectory((Join-Path $Root $run)).FullName
    $entry = [ordered]@{
        status='FAILED'; windows=[Environment]::OSVersion.VersionString; word=''; powerpoint=''
        cases=0; errors=@(); utc=[datetime]::UtcNow.ToString('o')
    }
    $loaded = [Collections.Generic.List[string]]::new()
    try {
        if ($env:OS -ne 'Windows_NT' -or [Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') {
            throw 'Use Run.cmd in a signed-in Windows desktop session.'
        }
        Assert-OfficeIdle 'WINWORD'
        Assert-OfficeIdle 'POWERPNT'
        $os = Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
        $entry.windows = "Windows build $($os.CurrentBuildNumber).$($os.UBR)"
        $refs = @(Get-SoraReferences $Root)
        [IO.File]::WriteAllLines((Join-Path $folder 'fonts.sha256'), [string[]]$refs.Line, $utf8)
        $cases = @(Get-SoraCases)
        if ($cases.Count -ne 20) { throw 'Wrong number of test cases.' }
        $entry.cases = $cases.Count
        Initialize-SoraFontApi
        # Office runs in separate processes. Register fonts in this session only.
        # Always balance each successful registration with exactly one removal.
        foreach ($ref in $refs) {
            if ([SoraSessionFonts]::AddFontResourceExW($ref.Path, 0, [IntPtr]::Zero) -lt 1) {
                throw "Windows could not load $($ref.Name). Extract the ZIP to a local folder."
            }
            $loaded.Add($ref.Path)
        }
        [SoraSessionFonts]::Notify()
        foreach ($app in 'Word','PowerPoint') {
            try { Invoke-SoraApp $app $cases $folder $entry }
            catch { $entry.errors += "$app - $($_.Exception.Message)" }
        }
    } catch {
        $entry.errors += $_.Exception.Message
    } finally {
        if ($loaded.Count -gt 0) {
            foreach ($path in $loaded) {
                if (-not [SoraSessionFonts]::RemoveFontResourceExW($path, 0, [IntPtr]::Zero)) {
                    $entry.errors += "Windows did not release $([IO.Path]::GetFileName($path)). Sign out to clear the temporary font."
                }
            }
            [SoraSessionFonts]::Notify()
        }
        if ($entry.errors.Count -eq 0) { $entry.status = 'EXPORTED' }
        [IO.File]::WriteAllText((Join-Path $folder 'run.json'), ($entry | ConvertTo-Json), $utf8)
        # Include only these six test outputs. Do not collect other documents or Office lock files.
        Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
        $zip = [IO.Compression.ZipFile]::Open("$folder.zip", [IO.Compression.ZipArchiveMode]::Create)
        try {
            foreach ($name in 'run.json','fonts.sha256','Sora-Word.docx','Sora-Word.pdf','Sora-PowerPoint.pptx','Sora-PowerPoint.pdf') {
                $file = Join-Path $folder $name
                if (Test-Path -LiteralPath $file -PathType Leaf) {
                    [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,$file,$name)
                }
            }
        } finally { $zip.Dispose() }
        Write-Host "Result ZIP: $folder.zip"
    }
    if ($entry.errors.Count) { throw ($entry.errors -join [Environment]::NewLine) }
    Write-Host 'Exports complete. Return the results ZIP for PDF and font verification.'
}

Invoke-SoraSession $PSScriptRoot
