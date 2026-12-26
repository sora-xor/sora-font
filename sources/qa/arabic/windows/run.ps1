# Run from a Developer PowerShell with the Windows SDK and MSVC on PATH.
param(
    [Parameter(Mandatory = $true)][string]$Fonts,
    [Parameter(Mandatory = $true)][string]$OutputDirectory
)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
python "$PSScriptRoot\prepare.py" "$Fonts" "$OutputDirectory"
if ($LASTEXITCODE -ne 0) { throw 'Font preparation failed' }
Push-Location -LiteralPath "$OutputDirectory"
try {
    & cl.exe /nologo /utf-8 /std:c++17 /EHsc /O2 /MT /Fe:Arabic.exe "$PSScriptRoot\Arabic.cpp"
    if ($LASTEXITCODE -ne 0) { throw 'Probe compilation failed' }
    # cmd redirects the original bytes even on Windows PowerShell 5.1.
    & cmd.exe /d /c '.\Arabic.exe runs.tsv > positions.txt'
    if ($LASTEXITCODE -ne 0) { throw 'DirectWrite probe failed' }
    python "$PSScriptRoot\validate.py" . | Tee-Object -FilePath check.txt
    if ($LASTEXITCODE -ne 0) { throw 'DirectWrite validation failed' }
}
finally {
    Pop-Location
}
