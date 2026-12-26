#requires -Version 5.1
<#
Run on an interactive Windows desktop. Missing fonts are loaded for the
current session and unloaded when the test finishes. See Office.md.
#>
[CmdletBinding()]
param(
    [string]$Fonts = (Join-Path $PSScriptRoot '..\dist\Office'),
    [string]$OutputDirectory = (Join-Path $PSScriptRoot '..\.build\office-windows'),
    [string]$Python = 'python',
    [switch]$GdiOnly,
    [switch]$DeferPdfCheck,
    [switch]$Review
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Assert-OfficeIdle {
    param([string]$ProcessName)
    $session = (Get-Process -Id $PID).SessionId
    if (Get-Process -Name $ProcessName -ErrorAction SilentlyContinue |
            Where-Object { $_.SessionId -eq $session }) {
        throw "Another $ProcessName process is running. Leave it untouched and rerun from a clean desktop."
    }
}

function Get-ProofCases {
    foreach ($weight in 'Thin', 'ExtraLight', 'Light', 'Medium') {
        foreach ($style in 'Regular', 'Italic', 'Bold', 'Bold Italic') {
            $family = "Sora $weight Office"
            [pscustomobject]@{
                Family = $family
                Style = $style
                Bold = -[int]($style -like '*Bold*')
                Italic = -[int]($style -like '*Italic*')
                Rows = @(
                    @{ Text = "$family / $style"; Size = 20; Y = 36 }
                    @{ Text = 'Wide windows, Wi-Fi, Illinois, willow, 1111'; Size = 12; Y = 108 }
                    @{ Text = 'AV To WA Yo 0123456789'; Size = 16; Y = 150 }
                    @{ Text = 'Wide windows,'; Size = 48; Y = 202 }
                    @{ Text = 'Wi-Fi, Illinois,'; Size = 48; Y = 292 }
                    @{ Text = 'willow, 1111'; Size = 48; Y = 382 }
                )
            }
        }
    }
}

function Set-ProofFont {
    param($Font, $Case, $Row)
    # Select the family, then use the regular Office style controls. Never
    # request an individual bold face by name or synthesize a heavier outline.
    $Font.Name = $Case.Family
    $Font.Size = $Row.Size
    $Font.Bold = $Case.Bold
    $Font.Italic = $Case.Italic
}

function Assert-ProofText {
    param($Range, $Case, $Row)
    $font = $Range.Font
    if ($Range.Text.TrimEnd([char]13) -cne $Row.Text -or
        $font.Name -ne $Case.Family -or $font.Size -ne $Row.Size -or
        $font.Bold -ne $Case.Bold -or $font.Italic -ne $Case.Italic) {
        throw "After reopening $($Case.Family) $($Case.Style), expected '$($Row.Text)' at $($Row.Size) pt. Found '$($Range.Text)' in $($font.Name) at $($font.Size) pt, Bold=$($font.Bold), Italic=$($font.Italic)."
    }
}

function New-WordProof {
    param($Cases, $Folder)
    Assert-OfficeIdle 'WINWORD'
    $path = Join-Path $Folder 'Sora-Word.docx'
    $pdf = Join-Path $Folder 'Sora-Word.pdf'
    $missing = [Type]::Missing
    $app = $null
    $doc = $null
    $owned = $false
    try {
        $app = New-Object -ComObject Word.Application
        if ($app.Visible -or $app.Documents.Count -ne 0) { throw 'Word is already in use.' }
        $owned = $true
        Write-Host "Word $($app.Version), build $($app.Build)"
        $doc = $app.Documents.Add($missing, $false, 0, $false)
        $setup = $doc.PageSetup
        $setup.PageWidth = 612
        $setup.PageHeight = 792
        $setup.LeftMargin = $setup.RightMargin = 48
        $setup.TopMargin = $setup.BottomMargin = 48
        $lines = foreach ($case in $Cases) { foreach ($row in $case.Rows) { $row.Text } }
        $doc.Content.Text = $lines -join "`r"
        $index = 0
        foreach ($case in $Cases) {
            foreach ($row in $case.Rows) {
                $index++
                $range = $doc.Paragraphs.Item($index).Range
                $format = $range.ParagraphFormat
                $format.KeepWithNext = 0
                $format.SpaceBefore = 0
                $format.SpaceAfter = 10
                $format.LineSpacingRule = 0  # wdLineSpaceSingle
                $format.PageBreakBefore = -[int]($index -gt 1 -and $row -eq $case.Rows[0])
                Set-ProofFont $range.Font $case $row
            }
        }
        # wdFormatDocumentDefault, AddToRecentFiles=False.
        $doc.SaveAs2($path, 16, $false, $missing, $false)
        $doc.Close(0)
        $doc = $null
        $doc = $app.Documents.Open($path, $false, $true, $false, $missing, $missing,
            $false, $missing, $missing, $missing, $missing, $false)
        if ($doc.Paragraphs.Count -ne $lines.Count) { throw 'Unexpected Word paragraph count.' }
        $index = 0
        foreach ($case in $Cases) {
            foreach ($row in $case.Rows) {
                $index++
                $range = $doc.Paragraphs.Item($index).Range
                $range.End = $range.End - 1  # Exclude the paragraph mark.
                Assert-ProofText $range $case $row
            }
        }
        $doc.ExportAsFixedFormat($pdf, 17)  # wdExportFormatPDF
    } finally {
        try {
            if ($null -ne $doc) { $doc.Close(0) }  # wdDoNotSaveChanges
        } finally {
            if ($owned -and -not $app.Visible -and $app.Documents.Count -eq 0 -and
                $app.ProtectedViewWindows.Count -eq 0) { $app.Quit() }
        }
    }
}

function New-PowerPointProof {
    param($Cases, $Folder)
    Assert-OfficeIdle 'POWERPNT'
    $path = Join-Path $Folder 'Sora-PowerPoint.pptx'
    $pdf = Join-Path $Folder 'Sora-PowerPoint.pdf'
    $app = $null
    $deck = $null
    $owned = $false
    try {
        # PowerPoint may return an existing instance, even with New-Object.
        $app = New-Object -ComObject PowerPoint.Application
        if ($app.Visible -or $app.Presentations.Count -ne 0) { throw 'PowerPoint is already in use.' }
        $owned = $true
        Write-Host "PowerPoint $($app.Version), build $($app.Build)"
        $deck = $app.Presentations.Add(0)  # WithWindow = msoFalse
        $deck.PageSetup.SlideWidth = 960
        $deck.PageSetup.SlideHeight = 540
        foreach ($case in $Cases) {
            $slide = $deck.Slides.Add($deck.Slides.Count + 1, 12)  # ppLayoutBlank
            $slide.FollowMasterBackground = 0
            $slide.Background.Fill.Solid()
            $slide.Background.Fill.ForeColor.RGB = 16777215
            foreach ($row in $case.Rows) {
                $height = if ($row.ContainsKey('Height')) { $row.Height } else { $row.Size * 1.5 + 12 }
                $shape = $slide.Shapes.AddTextbox(1, 48, $row.Y, 864, $height)
                $frame = $shape.TextFrame
                $frame.AutoSize = 0
                $frame.WordWrap = 0
                if ($row.ContainsKey('Height')) {
                    $frame.MarginTop = 0
                    $frame.MarginBottom = 0
                }
                $text = $frame.TextRange
                $text.Text = $row.Text
                $text.Font.Color.RGB = 0
                Set-ProofFont $text.Font $case $row
            }
        }
        $deck.SaveAs($path, 24, 0)  # ppSaveAsOpenXMLPresentation
        $deck.Close()
        $deck = $null
        $deck = $app.Presentations.Open($path, -1, 0, 0)  # ReadOnly, no window
        if ($deck.Slides.Count -ne $Cases.Count) { throw 'Unexpected PowerPoint slide count.' }
        for ($i = 0; $i -lt $Cases.Count; $i++) {
            $case = $Cases[$i]
            $slide = $deck.Slides.Item($i + 1)
            if ($slide.Shapes.Count -ne $case.Rows.Count) { throw "Unexpected shapes on slide $($i + 1)." }
            for ($j = 0; $j -lt $case.Rows.Count; $j++) {
                $text = $slide.Shapes.Item($j + 1).TextFrame.TextRange
                Assert-ProofText $text $case $case.Rows[$j]
            }
        }
        $deck.SaveAs($pdf, 32)  # ppSaveAsPDF
    } finally {
        try {
            if ($null -ne $deck) { $deck.Close() }
        } finally {
            if ($owned -and -not $app.Visible -and $app.Presentations.Count -eq 0 -and
                $app.ProtectedViewWindows.Count -eq 0) { $app.Quit() }
        }
    }
}

if ($env:OS -ne 'Windows_NT') { throw 'This test needs Windows.' }
if ($GdiOnly -and $Review) { throw 'The visual review requires both Office applications.' }
$Fonts = (Resolve-Path -LiteralPath $Fonts).Path
$cases = @(Get-ProofCases)
if (-not $GdiOnly) {
    if (-not [Environment]::UserInteractive -or [Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') {
        throw 'Start PowerShell with -STA on an interactive desktop.'
    }
    Assert-OfficeIdle 'WINWORD'
    Assert-OfficeIdle 'POWERPNT'
    if (-not $DeferPdfCheck) {
        $checker = Join-Path $PSScriptRoot 'check_office_pdf.py'
        if (-not (Test-Path -LiteralPath $checker -PathType Leaf)) { throw "Missing $checker" }
        & $Python -c 'import pypdf, fontTools'
        if ($LASTEXITCODE -ne 0) { throw 'Install pypdf and fonttools or use -DeferPdfCheck.' }
    }
}

# Style flags alone do not distinguish simulated bold. Ask the Windows
# font mapper for each family/style pair and compare the underlying font.
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Runtime.InteropServices;

public static class SoraOfficeFonts {
    [DllImport("gdi32.dll", CharSet=CharSet.Unicode)]
    public static extern int AddFontResourceEx(string path, uint flags, IntPtr reserved);
    [DllImport("gdi32.dll", CharSet=CharSet.Unicode)]
    public static extern bool RemoveFontResourceEx(string path, uint flags, IntPtr reserved);
    [DllImport("user32.dll")]
    static extern bool SendNotifyMessage(IntPtr window, uint message, IntPtr w, IntPtr l);
    public static void Notify() {
        SendNotifyMessage(new IntPtr(0xffff), 0x001d, IntPtr.Zero, IntPtr.Zero); // WM_FONTCHANGE
    }
    [DllImport("gdi32.dll")] static extern IntPtr CreateCompatibleDC(IntPtr device);
    [DllImport("gdi32.dll")] static extern bool DeleteDC(IntPtr dc);
    [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr obj);
    [DllImport("gdi32.dll")] static extern IntPtr SelectObject(IntPtr dc, IntPtr obj);
    [DllImport("gdi32.dll", CharSet=CharSet.Unicode)]
    static extern IntPtr CreateFont(int height, int width, int angle, int orientation, int weight,
        uint italic, uint underline, uint strike, uint charset, uint output, uint clip,
        uint quality, uint pitch, string family);
    [DllImport("gdi32.dll")]
    static extern uint GetFontData(IntPtr dc, uint table, uint offset, [Out] byte[] data, uint count);

    public static void Check(string file, string family, bool bold, bool italic) {
        IntPtr dc = CreateCompatibleDC(IntPtr.Zero);
        if (dc == IntPtr.Zero) throw new Exception("Cannot create a device context");
        IntPtr font = CreateFont(-48,0,0,0,bold ? 700 : 400,italic ? 1u : 0u,0,0,1,4,0,5,0,family);
        IntPtr old = IntPtr.Zero;
        try {
            if (font == IntPtr.Zero) throw new Exception("Cannot create font for " + family);
            old = SelectObject(dc, font);
            if (old == IntPtr.Zero || old == new IntPtr(-1))
                throw new Exception("Cannot select font for " + family);
            var expected = File.ReadAllBytes(file);
            var actual = new byte[expected.Length];
            if (GetFontData(dc,0,0,null,0) != expected.Length ||
                GetFontData(dc,0,0,actual,(uint)actual.Length) != actual.Length)
                throw new Exception("Unexpected face length for " + file);
            for (int i=0; i<actual.Length; i++)
                if (actual[i] != expected[i]) throw new Exception("Wrong face for " + file);
        } finally {
            if (old != IntPtr.Zero && old != new IntPtr(-1)) SelectObject(dc,old);
            if (font != IntPtr.Zero) DeleteObject(font);
            DeleteDC(dc);
        }
    }
}
'@

# FR_PRIVATE is sufficient on CI. Office runs in separate processes and
# must see the faces in the current logon session. Don't replace user fonts.
$flags = if ($GdiOnly) { 16 } else { 0 }
$added = [Collections.Generic.List[string]]::new()
$references = @{}
$installed = [Drawing.Text.InstalledFontCollection]::new()
try { $existing = @($installed.Families | ForEach-Object { $_.GetName(1033) }) }
finally { $installed.Dispose() }
try {
    foreach ($case in $cases) {
        $filename = ($case.Family + '-' + $case.Style).Replace(' ', '') + '.ttf'
        $path = Join-Path (Join-Path $Fonts $case.Family) $filename
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing $path" }
        $references[$case] = $path
        if (-not $GdiOnly -and $case.Family -in $existing) { continue }
        if ([SoraOfficeFonts]::AddFontResourceEx($path, $flags, [IntPtr]::Zero) -lt 1) {
            throw "Cannot temporarily load $filename"
        }
        $added.Add($path)
    }
    if ($added.Count -and -not $GdiOnly) { [SoraOfficeFonts]::Notify() }
    foreach ($case in $cases) {
        [SoraOfficeFonts]::Check($references[$case], $case.Family, [bool]$case.Bold, [bool]$case.Italic)
        Write-Host "GDI matched $($case.Family) $($case.Style)"
    }
    if ($GdiOnly) { Write-Host 'GDI only. No Office applications tested.'; return }

    $run = 'Sora-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N')
    $folder = (New-Item -ItemType Directory -Path (Join-Path $OutputDirectory $run)).FullName
    Write-Host "Proofs in $folder"
    $report = Join-Path $folder 'Results.txt'
    $os = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
    "Windows build $($os.CurrentBuildNumber).$($os.UBR)" | Set-Content $report
    'GDI matched all 16 Sora Office font files.' | Add-Content $report
    foreach ($proof in 'New-WordProof', 'New-PowerPointProof') {
        & $proof $cases $folder 6>&1 | ForEach-Object {
            Write-Host "$_"
            "$_" | Add-Content $report
        }
        "$proof saved, reopened and exported." | Add-Content $report
    }
    if ($DeferPdfCheck) {
        Write-Host 'Run check_office_pdf.py on both saved PDFs before accepting this build.'
    } else {
        & $Python $checker --fonts $Fonts (Join-Path $folder 'Sora-Word.pdf') (Join-Path $folder 'Sora-PowerPoint.pdf')
        if ($LASTEXITCODE -ne 0) { throw 'An exported Office proof failed validation.' }
    }
    if ($Review) {
        Invoke-Item -LiteralPath $folder
        Write-Host 'Keep this window open. Open the DOCX in Word and the PPTX in PowerPoint.'
        Write-Host 'On pages and slides 1, 5, 9 and 13 select the sample at 12 and 48 pt.'
        Write-Host 'Press Ctrl+B. Check the w joins and i dots. Compare with 3, 7, 11 and 15.'
        Write-Host 'Press Ctrl+B again to restore the light text. Close both apps without saving.'
        foreach ($app in 'Word', 'PowerPoint') {
            $answer = Read-Host "$app Ctrl+B at both sizes in all four families (PASS, SKIP or describe the failure)"
            if (-not $answer.Trim()) { $answer = 'SKIP' }
            "$app visual check by tester - $answer" | Add-Content $report
        }
        Write-Host "Results saved in $report"
    } else {
        Write-Host 'The documents reopened. Verify Ctrl+B on screen in both applications separately.'
    }
} finally {
    $left = @()
    foreach ($file in $added) {
        if (-not [SoraOfficeFonts]::RemoveFontResourceEx($file, $flags, [IntPtr]::Zero)) { $left += $file }
    }
    if ($added.Count -and -not $GdiOnly) { [SoraOfficeFonts]::Notify() }
    if ($left.Count) { throw "Sign out to unload the remaining fonts: $left" }
}
