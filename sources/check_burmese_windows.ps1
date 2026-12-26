#requires -Version 5.1
# Run in Windows PowerShell with -STA. Use -FamilyName Sora to inspect the
# multilingual family. Both editions keep the same on-disk filenames.
[CmdletBinding()]
param(
    [string]$Fonts,
    [string]$OutputDirectory = (Join-Path $PSScriptRoot '..\.build\burmese-windows'),
    [ValidateSet('Sora Burmese', 'Sora')]
    [string]$FamilyName = 'Sora Burmese'
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or $PSVersionTable.PSEdition -ne 'Desktop') {
    throw 'Run this check with Windows PowerShell 5.1.'
}
if ([Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') { throw 'Start PowerShell with -STA.' }
if (-not $Fonts) {
    $directory = if ($FamilyName -eq 'Sora') { '..\fonts' } else { '..\output\Sora-Burmese' }
    $Fonts = Join-Path $PSScriptRoot $directory
}

# Support testing both families in the same Windows PowerShell process.
if (-not ('SoraBurmeseProof' -as [type])) {
    Add-Type -AssemblyName WindowsBase, PresentationCore, PresentationFramework, System.Xaml
    $references = @(
        [System.Uri].Assembly.Location
        [System.Windows.Point].Assembly.Location
        [System.Windows.Media.DrawingGroup].Assembly.Location
        [System.Windows.FrameworkElement].Assembly.Location
        [System.Xaml.XamlReader].Assembly.Location
    )
    $source = Join-Path $PSScriptRoot 'qa\burmese\windows\WpfProof.cs'
    Add-Type -ReferencedAssemblies $references -TypeDefinition (Get-Content -Raw -Encoding UTF8 -LiteralPath $source)
}

$inputFolder = (Get-Item -LiteralPath $Fonts).FullName
$outputFolder = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if ([SoraBurmeseProof]::Run($FamilyName, $inputFolder, $outputFolder) -ne 0) {
    throw "WPF checks failed for $FamilyName. See the log in $outputFolder."
}
