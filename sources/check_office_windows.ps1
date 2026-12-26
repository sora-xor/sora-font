#requires -Version 5.1
<#
Use an interactive Windows desktop with all sixteen Sora Office faces installed.
See documentation/Office.md. This script does not install fonts or modify Office settings.
#>
[CmdletBinding()]
param(
    [string]$Fonts = (Join-Path $PSScriptRoot '..\dist\Office'),
    [string]$OutputDirectory = (Join-Path $PSScriptRoot '..\.build\office-windows'),
    [string]$Python = 'python'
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

if ($env:OS -ne 'Windows_NT') { throw 'Run this test on a Windows desktop with Word and PowerPoint.' }
if ([Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') { throw 'Start PowerShell with -STA.' }
Assert-OfficeIdle 'WINWORD'
Assert-OfficeIdle 'POWERPNT'
$checker = Join-Path $PSScriptRoot 'check_office_pdf.py'
if (-not (Test-Path -LiteralPath $checker -PathType Leaf)) { throw "Missing $checker" }
& $Python -c 'import pypdf, fontTools'
if ($LASTEXITCODE -ne 0) { throw 'Install pypdf and fonttools in the selected Python environment.' }

$cases = @(Get-ProofCases)
Add-Type -AssemblyName System.Drawing
$installed = New-Object System.Drawing.Text.InstalledFontCollection
try {
    $names = @($installed.Families | ForEach-Object { $_.Name })
    foreach ($case in $cases) {
        if ($case.Family -notin $names) { throw "Install all four faces of $($case.Family) before testing." }
        $file = ($case.Family + '-' + $case.Style).Replace(' ', '') + '.ttf'
        $reference = Join-Path (Join-Path $Fonts $case.Family) $file
        if (-not (Test-Path -LiteralPath $reference -PathType Leaf)) { throw "Missing reference $reference" }
    }
} finally { $installed.Dispose() }

# A fresh random subdirectory prevents subsequent runs from overwriting proofs.
$run = 'Sora-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N')
$folder = (New-Item -ItemType Directory -Path (Join-Path $OutputDirectory $run)).FullName
Write-Host "Proofs in $folder"
New-WordProof $cases $folder
New-PowerPointProof $cases $folder
& $Python $checker --fonts $Fonts (Join-Path $folder 'Sora-Word.pdf') (Join-Path $folder 'Sora-PowerPoint.pdf')
if ($LASTEXITCODE -ne 0) { throw 'An exported Office proof failed validation.' }
Write-Host 'Both files reopened with the requested styles. Review the PDFs at 100% and enlarged.'
