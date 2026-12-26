#requires -Version 5.1
# Run in an interactive desktop with the eight static faces available to Word.
# The calling script supplies an empty directory and verifies the exported fonts.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$OutputDirectory,
    [Parameter(Mandatory=$true)][string]$Cases
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT -or
    ![Environment]::UserInteractive -or (Test-Path -LiteralPath 'HKCU:\Software\Wine')) {
    throw 'This check requires a native Windows desktop with Microsoft Word.'
}

$directory = Get-Item -LiteralPath $OutputDirectory -Force
if ($directory -isnot [IO.DirectoryInfo] -or (Get-ChildItem -LiteralPath $directory.FullName -Force)) {
    throw 'Supply a new, empty output directory.'
}
$docx = Join-Path $directory.FullName 'SoraTC-Word.docx'
$pdf = Join-Path $directory.FullName 'SoraTC-Word.pdf'
$xps = Join-Path $directory.FullName 'SoraTC-Word.xps'

$rows = Get-Content -LiteralPath $Cases -Encoding UTF8 -Raw | ConvertFrom-Json
if ($rows -isnot [array] -or $rows.Count -ne 8) { throw 'Expected an array of eight Word cases.' }
$seen = @{}
foreach ($row in $rows) {
    $expected = ($row.Family + '-' + $row.Style).Replace(' ', '') + '.ttf'
    if ($row.Family -cnotin 'Sora TC', 'Sora TC Ext' -or
        $row.Style -cnotin 'Regular', 'Bold', 'Italic', 'Bold Italic' -or
        $row.File -cne $expected -or $seen.ContainsKey($expected) -or
        ($row.Language -isnot [int] -and $row.Language -isnot [long]) -or
        $row.Language -lt 1 -or $row.Language -gt 65535 -or
        $row.Text -isnot [string] -or [string]::IsNullOrWhiteSpace($row.Text) -or
        $row.Text -match '[\p{Cc}\p{Zl}\p{Zp}]') {
        throw "Invalid or duplicate Word case for $expected."
    }
    $seen[$expected] = $true
}

function Get-SessionWord {
    $session = (Get-Process -Id $PID).SessionId
    Get-Process -Name WINWORD -ErrorAction SilentlyContinue | Where-Object { $_.SessionId -eq $session }
}

function New-WordProof {
    if (Get-SessionWord) { throw 'Word is already running in this session. Close it before testing.' }
    $missing = [Type]::Missing
    $app = $null
    $doc = $null
    $owned = $false
    try {
        $app = New-Object -ComObject Word.Application
        if ($app.Visible -or $app.Documents.Count -or $app.ProtectedViewWindows.Count) {
            throw 'Word is already in use.'
        }
        $owned = $true
        if (@(Get-SessionWord).Count -ne 1) { throw 'Expected one local WINWORD process.' }
        Write-Host "Microsoft Word $($app.Version), build $($app.Build)"
        $doc = $app.Documents.Add($missing, $false, 0, $false)
        $page = $doc.PageSetup
        $page.PageWidth = 612
        $page.PageHeight = 792
        $page.LeftMargin = $page.RightMargin = 48
        $page.TopMargin = $page.BottomMargin = 48
        $doc.Content.Text = $rows.Text -join "`r"
        for ($i = 0; $i -lt $rows.Count; $i++) {
            $row = $rows[$i]
            $range = $doc.Paragraphs.Item($i + 1).Range
            $format = $range.ParagraphFormat
            $format.KeepWithNext = 0
            $format.PageBreakBefore = -[int]($i -gt 0)
            $range.LanguageIDFarEast = [int]$row.Language
            $font = $range.Font
            $font.Name = $row.Family
            $font.NameAscii = $row.Family
            $font.NameFarEast = $row.Family
            $font.Size = 16
            $font.Bold = -[int]($row.Style -like '*Bold*')
            $font.Italic = -[int]($row.Style -like '*Italic*')
        }

        # wdFormatDocumentDefault. Keep the proof out of Recent Files both times.
        $doc.SaveAs2($docx, 16, $false, $missing, $false)
        $doc.Close(0)
        $doc = $null
        $doc = $app.Documents.Open($docx, $false, $true, $false, $missing, $missing,
            $false, $missing, $missing, $missing, $missing, $false)
        $doc.Repaginate()
        # wdStatisticPages = 2, wdStatisticLines = 1.
        if ($doc.Paragraphs.Count -ne 8 -or $doc.ComputeStatistics(2) -ne 8 -or
            $doc.ComputeStatistics(1) -ne 8) { throw 'Expected eight pages of one line each.' }
        for ($i = 0; $i -lt $rows.Count; $i++) {
            $row = $rows[$i]
            $range = $doc.Paragraphs.Item($i + 1).Range
            $range.End = $range.End - 1  # Exclude the paragraph mark.
            $font = $range.Font
            if ($range.Text -cne $row.Text -or $range.LanguageIDFarEast -ne $row.Language -or
                $font.NameAscii -cne $row.Family -or $font.NameFarEast -cne $row.Family -or
                $font.Size -ne 16 -or $font.Bold -ne -[int]($row.Style -like '*Bold*') -or
                $font.Italic -ne -[int]($row.Style -like '*Italic*')) {
                throw "Page $($i + 1) changed after reopening. Expected $($row.File), found ASCII=$($font.NameAscii), FarEast=$($font.NameFarEast), Language=$($range.LanguageIDFarEast), Size=$($font.Size), Bold=$($font.Bold), Italic=$($font.Italic), Text='$($range.Text)'."
            }
        }
        $doc.ExportAsFixedFormat($pdf, 17)  # wdExportFormatPDF
        $doc.ExportAsFixedFormat($xps, 18)  # wdExportFormatXPS
    } finally {
        try {
            if ($null -ne $doc) { $doc.Close(0) }  # wdDoNotSaveChanges
        } finally {
            if ($owned -and !$app.Visible -and !$app.Documents.Count -and !$app.ProtectedViewWindows.Count) {
                $app.Quit(0)
            }
        }
    }
}

try { New-WordProof } finally {
    # Release the now out-of-scope COM references before the caller removes fonts.
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
foreach ($path in $docx, $pdf, $xps) {
    if (!(Get-Item -LiteralPath $path).Length) { throw "Empty Word output at $path." }
}
Write-Host 'Word saved, reopened and exported all eight pages to PDF and XPS.'
