@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "cpu=%PROCESSOR_ARCHITECTURE%"
if defined PROCESSOR_ARCHITEW6432 set "cpu=%PROCESSOR_ARCHITEW6432%"
set "launcher="
if /i "%cpu%"=="AMD64" set "launcher=launch-x64.exe"
if /i "%cpu%"=="ARM64" set "launcher=launch-arm64.exe"
if not defined launcher (
  echo Please run on 64-bit Intel, AMD or ARM Windows.
  popd
  pause
  exit /b 1
)
:choose
set "report=Results-%RANDOM%-%RANDOM%"
if exist "%report%" goto choose
mkdir "%report%" || (
  echo Please extract the entire ZIP to a writable folder.
  popd
  pause
  exit /b 1
)
echo Checking Sora SC in Windows DirectWrite. This can take a few minutes.
"%~dp0%launcher%" "%report%"
set "rc=%ERRORLEVEL%"
if exist "%report%\RESULT.TXT" type "%report%\RESULT.TXT"
if not "%rc%"=="0" goto failed
if not exist "%report%\DONE.TXT" goto failed
"%SystemRoot%\System32\findstr.exe" /X /C:"PASS 0" "%report%\DONE.TXT" >nul || goto failed
echo.
echo PASS - All 16 faces passed with Windows DirectWrite.
goto finish
:failed
if "%rc%"=="0" set "rc=1"
echo.
echo CHECK INCOMPLETE OR FAILED - Exit code %rc%.
:finish
echo Results folder: "%CD%\%report%"
popd
pause
exit /b %rc%
