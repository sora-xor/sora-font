@echo off
setlocal
cd /d "%~dp0"
echo Close Word and PowerPoint before continuing.
echo This test loads Sora Office for this session and writes local proofs to Results.
echo It does not upload your files.
pause
powershell.exe -NoProfile -STA -File ".\sources\check_office_windows.ps1" -Fonts "." -OutputDirectory ".\Results" -DeferPdfCheck -Review
set "result=%ERRORLEVEL%"
if not "%result%"=="0" echo Test incomplete. See Office.md for the manual steps.
pause
exit /b %result%
