@echo off
setlocal
rem Run from a Visual Studio developer prompt with the Python test environment active.
rem Use a new folder so that no existing document or proof can be overwritten.
if "%~1"=="" goto usage
if "%~2"=="" goto usage
if not exist "%~f1" goto usage
if exist "%~f2" (
  echo Choose a new output directory.
  exit /b 2
)
set "archive=%~f1"
set "test=%~dp0"
set "driver=%~dp0..\..\..\check_thaana_directwrite.py"
mkdir "%~f2" || exit /b 1
pushd "%~f2" || exit /b 1
call :check
set "status=%errorlevel%"
popd
exit /b %status%

:usage
echo Usage: test-release.cmd Sora-Multilingual.zip NEW_OUTPUT_DIRECTORY
exit /b 2

:check
ver > system.txt
echo Architecture %PROCESSOR_ARCHITECTURE% >> system.txt
python -m zipfile -e "%archive%" . || exit /b 1
python -c "import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest(), ' Sora-Multilingual.zip')" "%archive%" > release.sha256 || exit /b 1
cl /nologo /utf-8 /std:c++17 /EHsc /O2 /MT "%test%directwrite.cpp" || exit /b 1
cl /nologo /utf-8 /std:c++17 /EHsc /O2 /MT "%test%edit.cpp" user32.lib gdi32.lib || exit /b 1
cl /nologo /utf-8 /std:c++17 /EHsc /O2 /MT "%test%paragraph.cpp" user32.lib gdi32.lib || exit /b 1
python "%driver%" --fonts fonts --prepare samples.tsv || exit /b 1
directwrite.exe samples.tsv > positions.txt 2> result.txt || exit /b 1
python "%driver%" --fonts fonts --verify positions.txt --log result.txt || exit /b 1
edit.exe > edit.txt 2>&1 || exit /b 1
type edit.txt
paragraph.exe > paragraph.txt 2>&1 || exit /b 1
type paragraph.txt
exit /b 0
