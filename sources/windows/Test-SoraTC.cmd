@echo off
setlocal
cd /d "%~dp0"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -STA -ExecutionPolicy RemoteSigned -File "%~dp0run_tc_word_tests.ps1"
set "result=%errorlevel%"
echo.
if not "%result%"=="0" echo Tests did not complete successfully. See the message above.
pause
exit /b %result%
